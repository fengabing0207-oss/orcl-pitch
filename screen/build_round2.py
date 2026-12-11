# -*- coding: utf-8 -*-
"""
Round 2.1: proxy point-in-time universe + pre-registered factors (see plan/round2_preregistration.md).
Changes vs Round 2 after GPT review (issue #1) and Claude's own bug find:
  - portfolios and benchmark are formed from information known at the rebalance date;
    a held name with no next-month price earns 0% (assumption, coverage reported)
  - SEC data must be filed at least 1 day before the month-end used
  - missing capex / SBC is treated as MISSING (no zero-fill); universe membership
    depends on market cap only, factor values may be missing
  - the 2020-2026 split is a time-split robustness check, not a blind out-of-sample test

Universe each month = the 100 largest (by market cap) among
    current members (Nov-2026)  +  former members removed 2012-2026 that still trade.
Factors: N-GAP (cycle-normalised expectations gap), FACC (fundamental acceleration),
         MOM (12-1 momentum), QM = equal-weight composite.
Test: dev 2013-01..2019-12, test 2020-01..2026-10. A factor is 'supported' only if
excess > 0 in BOTH periods AND full-sample t-stat > 1.5.

Out-of-index names (large-cap healthcare, ORCL) are scored against today's
cross-section only; they never enter the backtest.
"""
import csv
import json
import math
import os
import statistics
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from screen_lib import (to_date, month_end, add_months, load_prices, load_splits,
                        split_factor_after, pick_entries, merged_ttm, latest_as_of,
                        value_near, instant_series, share_series, implied_growth)

DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "output", "round2")
os.makedirs(OUT, exist_ok=True)

DEV_END = "2019-12"
START = "2013-01"
COST_BP = 10
UNIVERSE_SIZE = 100

# Listing switchers: not Nasdaq-listed (so not eligible) before these months
ELIGIBLE_FROM = {"WMT": "2025-12", "DASH": "2023-10", "ROP": "2023-08"}

# ---------------------------------------------------------------------------
# 1. Symbol groups
# ---------------------------------------------------------------------------
current_members = []
with open(os.path.join(HERE, "cik_map.csv")) as f:
    for row in csv.DictReader(f):
        current_members.append(row["symbol"])
for drop in ["GOOG", "ORCL"]:          # GOOG duplicates GOOGL; ORCL is NYSE-listed
    if drop in current_members:
        current_members.remove(drop)

former_members = []
healthcare = []
with open(os.path.join(HERE, "cik_map_ext.csv")) as f:
    for row in csv.DictReader(f):
        if row["group"] == "former":
            former_members.append(row["symbol"])
        else:
            healthcare.append(row["symbol"])

candidates = current_members + former_members          # backtest pool
outside = healthcare + ["ORCL"]                          # scored today only
all_symbols = candidates + outside

prices = {}
splits = {}
for sym in all_symbols + ["QQQ"]:
    prices[sym] = load_prices(sym)
    splits[sym] = load_splits(sym)
all_months = sorted(prices["QQQ"].keys())
current_month = all_months[-1]
last_full = add_months(current_month, -1)

# ---------------------------------------------------------------------------
# 2. Per-symbol point-in-time series
# ---------------------------------------------------------------------------
def owner_fcf_series(series):
    """Owner FCF TTM and revenue TTM aligned on the same quarter-end.
    Returns list of (end, owner_fcf, revenue, filed) with filed = latest of the inputs."""
    out = []
    for end, ocf_val, ocf_filed in series["ocf"]:
        rev = None
        capex = None
        sbc = None
        for e2, v2, f2 in series["revenue"]:
            if abs((e2 - end).days) <= 10:
                rev = (v2, f2)
        for e2, v2, f2 in series["capex"]:
            if abs((e2 - end).days) <= 10:
                capex = (v2, f2)
        for e2, v2, f2 in series["sbc"]:
            if abs((e2 - end).days) <= 10:
                sbc = (v2, f2)
        if rev is None or rev[0] <= 0:
            continue
        # Missing capex or SBC is NOT zero: skip the point instead of filling 0
        if capex is None or sbc is None:
            continue
        filed = max(ocf_filed, capex[1], sbc[1], rev[1])
        out.append((end, ocf_val - capex[0] - sbc[0], rev[0], filed))
    return out


symbol_data = {}
excluded = {}
for sym in all_symbols:
    path = os.path.join(DATA, "facts", sym + ".json")
    if not os.path.exists(path):
        excluded[sym] = "no SEC data"
        continue
    with open(path) as f:
        facts = json.load(f)
    if len(pick_entries(facts["items"].get("ocf", []), "USD")) == 0:
        excluded[sym] = "non-USD reporter"
        continue
    series = {}
    for item in ["ocf", "capex", "sbc", "revenue"]:
        series[item] = merged_ttm(pick_entries(facts["items"].get(item, []), "USD"))
    symbol_data[sym] = {
        "ofcf": owner_fcf_series(series),
        "revenue": series["revenue"],
        "shares": share_series(facts),
    }


def metrics(sym, month):
    """Raw inputs for one stock at one month-end. Market cap is required (universe
    membership); every factor input may be None. SEC data must be filed at least one
    day before the month-end (we have no reliable intraday acceptance time)."""
    if sym not in symbol_data or month not in prices[sym]:
        return None
    as_of = month_end(month) if month != current_month else date.today()
    info_cutoff = as_of - timedelta(days=1)
    d = symbol_data[sym]

    sh = latest_as_of(d["shares"], info_cutoff)
    if sh is None or (info_cutoff - sh[0]).days > 270:
        return None
    close = prices[sym][month][0]
    mcap = sh[1] * split_factor_after(splits[sym], sh[0]) * close
    if mcap <= 0:
        return None
    rec = {"mcap": mcap, "ngap": None, "g_imp": None, "rev_cagr": None,
           "facc_growth": None, "facc_margin": None, "norm_ofcf": None,
           "ofcf": None, "rev": None, "data_end": None}

    # Revenue-based items (need only revenue)
    rev_latest = latest_as_of(d["revenue"], info_cutoff)
    if rev_latest and (info_cutoff - rev_latest[0]).days <= 270 and rev_latest[1] > 0:
        r_end, rev, _ = rev_latest
        rec["rev"] = rev
        for years in (5, 3):
            old = value_near(d["revenue"], r_end - timedelta(days=int(365.25 * years)), info_cutoff, 45)
            if old and old[1] > 0:
                rec["rev_cagr"] = (rev / old[1]) ** (1 / years) - 1
                break
        rev_1y = value_near(d["revenue"], r_end - timedelta(days=365), info_cutoff, 45)
        rev_2y = value_near(d["revenue"], r_end - timedelta(days=730), info_cutoff, 45)
        if rev_1y and rev_2y and rev_1y[1] > 0 and rev_2y[1] > 0:
            rec["facc_growth"] = (rev / rev_1y[1] - 1) - (rev_1y[1] / rev_2y[1] - 1)

    # Owner-FCF items (need OCF, capex, SBC and revenue for the same period)
    known = [x for x in d["ofcf"] if x[3] <= info_cutoff]
    if known:
        latest = max(known, key=lambda x: x[0])
        end, ofcf, rev_f, filed = latest
        if (info_cutoff - end).days <= 270:
            rec["ofcf"] = ofcf
            rec["data_end"] = end.isoformat()
            window = [x for x in known if (end - x[0]).days <= 5 * 365 + 30]
            if len(window) >= 12:
                margins = [x[1] / x[2] for x in window]
                rec["norm_ofcf"] = statistics.median(margins) * rev_f
            prior = [x for x in known if abs((x[0] - (end - timedelta(days=365))).days) <= 45]
            if prior:
                p = max(prior, key=lambda x: x[0])
                rec["facc_margin"] = ofcf / rev_f - p[1] / p[2]

    if rec["norm_ofcf"] is not None:
        rec["g_imp"] = implied_growth(rec["norm_ofcf"], mcap)
    if rec["g_imp"] is not None and rec["rev_cagr"] is not None:
        rec["ngap"] = max(-0.5, min(0.5, rec["rev_cagr"])) - rec["g_imp"]
    return rec


def momentum(sym, month):
    t1 = add_months(month, -1)
    t12 = add_months(month, -12)
    p = prices[sym]
    if t1 in p and t12 in p and p[t12][1] > 0:
        return p[t1][1] / p[t12][1] - 1
    return None


def pct_of(value, population):
    """Percentile of value inside a population list (0..1)."""
    if value is None or not population:
        return None
    below = 0
    for v in population:
        if v < value:
            below += 1
    return below / len(population)


def score_cross_section(raw):
    """raw: sym -> dict with ngap, facc_growth, facc_margin, mom.
    Returns sym -> {ngap, facc, mom, qm} percentile scores within this cross-section."""
    pops = {}
    for key in ["ngap", "facc_growth", "facc_margin", "mom"]:
        pops[key] = [r[key] for r in raw.values() if r[key] is not None]
    scores = {}
    for sym, r in raw.items():
        s_ngap = pct_of(r["ngap"], pops["ngap"])
        parts = []
        for key in ["facc_growth", "facc_margin"]:
            p = pct_of(r[key], pops[key])
            if p is not None:
                parts.append(p)
        s_facc = sum(parts) / len(parts) if parts else None
        s_mom = pct_of(r["mom"], pops["mom"])
        qm_parts = []
        for v in [s_ngap, s_facc, s_mom]:
            qm_parts.append(v if v is not None else 0.5)
        scores[sym] = {"ngap": s_ngap, "facc": s_facc, "mom": s_mom,
                       "qm": sum(qm_parts) / 3}
    return scores


# ---------------------------------------------------------------------------
# 3. Monthly universes and scores
# ---------------------------------------------------------------------------
universe_by_month = {}
scores_by_month = {}
raw_by_month = {}
for month in all_months:
    if month < START:
        continue
    raw = {}
    for sym in candidates:
        if sym in ELIGIBLE_FROM and month < ELIGIBLE_FROM[sym]:
            continue
        m = metrics(sym, month)
        if m is None:
            continue
        m["mom"] = momentum(sym, month)
        raw[sym] = m
    ranked = sorted(raw.keys(), key=lambda s: raw[s]["mcap"], reverse=True)
    universe = ranked[:UNIVERSE_SIZE]
    if len(universe) < 50:
        continue
    raw_u = {s: raw[s] for s in universe}
    universe_by_month[month] = universe
    raw_by_month[month] = raw_u
    scores_by_month[month] = score_cross_section(raw_u)

# ---------------------------------------------------------------------------
# 4. Backtest
# ---------------------------------------------------------------------------
def next_return(sym, month):
    nxt = add_months(month, 1)
    p = prices[sym]
    if month in p and nxt in p and p[month][1] > 0:
        return p[nxt][1] / p[month][1] - 1
    return None


FACTORS = ["ngap", "facc", "mom", "qm"]
# Exploratory side-by-side requested in review (NOT part of the pre-registered verdict)
COMBOS = {"mom+facc": ["mom", "facc"], "mom+ngap": ["mom", "ngap"]}


def held_return(sym, month):
    """Next-month return for a name chosen at 'month'. If no next-month price exists
    (delisted / acquired / data gap) the position earns 0%: a stated assumption."""
    r = next_return(sym, month)
    return (r, True) if r is not None else (0.0, False)


rows = []
prev = {f: set() for f in list(FACTORS) + list(COMBOS)}
for month in sorted(scores_by_month):
    if month > add_months(last_full, -1):
        continue
    sc = scores_by_month[month]
    universe = universe_by_month[month]

    # Benchmark: every universe name, equal weight, decided at the rebalance date
    total = 0.0
    priced = 0
    for sym in universe:
        r, ok = held_return(sym, month)
        total += r
        if ok:
            priced += 1
    ew = total / len(universe)
    row = {"month": month, "n_universe": len(universe), "n_priced_next": priced,
           "ew": ew, "qqq": next_return("QQQ", month)}
    row["n_former_in_universe"] = sum(1 for s2 in universe if s2 in former_members)
    row["n_with_owner_fcf"] = sum(1 for s2 in universe if raw_by_month[month][s2]["ofcf"] is not None)

    # Combined scores for the exploratory combos
    combo_scores = {}
    for name, parts in COMBOS.items():
        combo_scores[name] = {}
        for s2 in universe:
            vals = [sc[s2][p] for p in parts if sc[s2][p] is not None]
            combo_scores[name][s2] = sum(vals) / len(vals) if len(vals) == len(parts) else None

    for factor in list(FACTORS) + list(COMBOS):
        if factor in FACTORS:
            score_of = {s2: sc[s2][factor] for s2 in universe}
        else:
            score_of = combo_scores[factor]
        scored = [s2 for s2 in universe if score_of[s2] is not None]
        scored.sort(key=lambda s2: score_of[s2], reverse=True)
        k = max(1, len(scored) // 5)
        top = scored[:k]
        top_ret = 0.0
        for s2 in top:
            r, ok = held_return(s2, month)
            top_ret += r
        top_ret = top_ret / k
        changed = len(set(top) - prev[factor]) / k if prev[factor] else 1.0
        prev[factor] = set(top)
        row[f"{factor}_top"] = top_ret - 2 * changed * COST_BP / 10000
        row[f"{factor}_n"] = len(scored)
    rows.append(row)

with open(os.path.join(OUT, "backtest_monthly.csv"), "w", newline="") as out:
    writer = csv.DictWriter(out, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    for r in rows:
        writer.writerow(r)


def stats(excess):
    n = len(excess)
    mean = sum(excess) / n
    sd = math.sqrt(sum((e - mean) ** 2 for e in excess) / (n - 1))
    return mean * 12, (mean / (sd / math.sqrt(n)) if sd > 0 else 0.0), n


def cagr(returns):
    g = 1.0
    for r in returns:
        g *= 1 + r
    return g ** (12 / len(returns)) - 1


summary_rows = []
verdicts = {}
for factor in list(FACTORS) + list(COMBOS):
    line = {"factor": factor}
    for label, cond in [("dev", lambda m: m <= DEV_END), ("test", lambda m: m > DEV_END), ("full", lambda m: True)]:
        sub = [r for r in rows if cond(r["month"])]
        excess = [r[f"{factor}_top"] - r["ew"] for r in sub]
        ann, t, n = stats(excess)
        line[f"{label}_excess_ann"] = round(ann, 4)
        line[f"{label}_t"] = round(t, 2)
        line[f"{label}_months"] = n
        line[f"{label}_top_cagr"] = round(cagr([r[f"{factor}_top"] for r in sub]), 4)
        line[f"{label}_ew_cagr"] = round(cagr([r["ew"] for r in sub]), 4)
    supported = line["dev_excess_ann"] > 0 and line["test_excess_ann"] > 0 and line["full_t"] > 1.5
    if factor in COMBOS:
        line["supported"] = "exploratory (not pre-registered)"
    else:
        line["supported"] = "YES" if supported else "no"
    verdicts[factor] = supported
    summary_rows.append(line)

with open(os.path.join(OUT, "backtest_summary.csv"), "w", newline="") as out:
    writer = csv.DictWriter(out, fieldnames=list(summary_rows[0].keys()))
    writer.writeheader()
    for r in summary_rows:
        writer.writerow(r)

# Universe diagnostics: how much did the bias fix change things?
qqq_rows = [r for r in rows if r["qqq"] is not None]
with open(os.path.join(OUT, "universe_diagnostics.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["item", "value"])
    writer.writerow(["months", len(rows)])
    writer.writerow(["EW universe CAGR", round(cagr([r["ew"] for r in rows]), 4)])
    writer.writerow(["QQQ CAGR same months", round(cagr([r["qqq"] for r in qqq_rows]), 4)])
    writer.writerow(["avg former members in universe", round(sum(r["n_former_in_universe"] for r in rows) / len(rows), 1)])
    writer.writerow(["avg universe size", round(sum(r["n_universe"] for r in rows) / len(rows), 1)])
    writer.writerow(["avg share with owner FCF available", round(sum(r["n_with_owner_fcf"] / r["n_universe"] for r in rows) / len(rows), 3)])
    writer.writerow(["avg share with next-month price", round(sum(r["n_priced_next"] / r["n_universe"] for r in rows) / len(rows), 4)])
    writer.writerow(["min universe size", min(r["n_universe"] for r in rows)])
    writer.writerow(["excluded symbols", "; ".join(f"{k}: {v}" for k, v in excluded.items())])

# ---------------------------------------------------------------------------
# 5. Base rates: 12-month forward excess by N-GAP quintile (bias-reduced universe)
# ---------------------------------------------------------------------------
def fwd12(sym, month):
    end = add_months(month, 12)
    p = prices[sym]
    if month in p and end in p and p[month][1] > 0:
        return p[end][1] / p[month][1] - 1
    return None


buckets = {b: [] for b in range(1, 6)}
unscored = []
for month in sorted(scores_by_month):
    if add_months(month, 12) > last_full:
        continue
    fwd = {}
    for s in universe_by_month[month]:
        r = fwd12(s, month)
        if r is not None:
            fwd[s] = r          # names without a 12m-forward price are excluded here (coverage in diagnostics)
    if not fwd:
        continue
    avg = sum(fwd.values()) / len(fwd)
    scored = [s for s in fwd if scores_by_month[month][s]["ngap"] is not None]
    scored.sort(key=lambda s: raw_by_month[month][s]["ngap"])
    for i, s in enumerate(scored):
        b = min(5, 1 + (i * 5) // len(scored))
        buckets[b].append((fwd[s] - avg, fwd[s]))
    for s in fwd:
        if scores_by_month[month][s]["ngap"] is None:
            unscored.append((fwd[s] - avg, fwd[s]))

with open(os.path.join(OUT, "base_rates.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["N-GAP bucket (5 = price most pessimistic)", "stock-months", "hit rate",
                     "avg 12m excess", "median 12m excess", "share losing >30%"])
    groups = [(str(b), buckets[b]) for b in range(1, 6)] + [("unscoreable", unscored)]
    for name, items in groups:
        if not items:
            continue
        ex = [x[0] for x in items]
        writer.writerow([name, len(items), round(sum(1 for e in ex if e > 0) / len(ex), 3),
                         round(sum(ex) / len(ex), 4), round(statistics.median(ex), 4),
                         round(sum(1 for x in items if x[1] < -0.30) / len(items), 3)])

# ---------------------------------------------------------------------------
# 6. Today's ranking: index universe + outside names scored against it
# ---------------------------------------------------------------------------
month = current_month
raw_now = dict(raw_by_month[month])
pops = {}
for key in ["ngap", "facc_growth", "facc_margin", "mom"]:
    pops[key] = [r[key] for r in raw_now.values() if r[key] is not None]

outside_raw = {}
for sym in outside:
    m = metrics(sym, month)
    if m is None:
        continue
    m["mom"] = momentum(sym, month)
    outside_raw[sym] = m

final_rows = []
for group, source in [("index", raw_now), ("outside", outside_raw)]:
    for sym, r in source.items():
        s_ngap = pct_of(r["ngap"], pops["ngap"])
        parts = []
        for key in ["facc_growth", "facc_margin"]:
            p = pct_of(r[key], pops[key])
            if p is not None:
                parts.append(p)
        s_facc = sum(parts) / len(parts) if parts else None
        s_mom = pct_of(r["mom"], pops["mom"])
        qm = sum(v if v is not None else 0.5 for v in [s_ngap, s_facc, s_mom]) / 3
        tag = group
        if sym in healthcare:
            tag = "healthcare (not in index)"
        if sym == "ORCL":
            tag = "ORCL (NYSE, comparison)"
        final_rows.append({
            "symbol": sym, "group": tag, "qm": qm, "ngap_pct": s_ngap, "facc_pct": s_facc,
            "mom_pct": s_mom, "rev_cagr": r["rev_cagr"], "implied_growth": r["g_imp"],
            "ngap_raw": r["ngap"], "facc_growth": r["facc_growth"], "facc_margin": r["facc_margin"],
            "mom_raw": r["mom"], "mcap_B": r["mcap"] / 1e9, "owner_fcf_B": (r["ofcf"] / 1e9) if r["ofcf"] is not None else None,
            "norm_owner_fcf_B": (r["norm_ofcf"] / 1e9) if r["norm_ofcf"] is not None else None,
            "data_end": r["data_end"],
        })

final_rows.sort(key=lambda x: x["qm"], reverse=True)
with open(os.path.join(OUT, "current_ranking.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    keys = list(final_rows[0].keys())
    writer.writerow(["rank"] + keys)
    for i, r in enumerate(final_rows, start=1):
        line = [i]
        for k in keys:
            v = r[k]
            line.append(f"{v:.4f}" if isinstance(v, float) else ("" if v is None else v))
        writer.writerow(line)

print("months:", len(rows), "| verdicts:", verdicts)
print("excluded:", excluded)
