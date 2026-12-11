# -*- coding: utf-8 -*-
"""
Round 2: survivorship-reduced universe + pre-registered factors (see plan/round2_preregistration.md).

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
        filed = ocf_filed
        capex_val = 0.0
        sbc_val = 0.0
        if capex:
            capex_val = capex[0]
            filed = max(filed, capex[1])
        if sbc:
            sbc_val = sbc[0]
            filed = max(filed, sbc[1])
        filed = max(filed, rev[1])
        out.append((end, ocf_val - capex_val - sbc_val, rev[0], filed))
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
    """All raw inputs for one stock at one month-end, using only filed data."""
    if sym not in symbol_data or month not in prices[sym]:
        return None
    as_of = month_end(month) if month != current_month else date.today()
    d = symbol_data[sym]
    known = [x for x in d["ofcf"] if x[3] <= as_of]
    if not known:
        return None
    latest = max(known, key=lambda x: x[0])
    end, ofcf, rev, filed = latest
    if (as_of - end).days > 270:                     # stale data: skip
        return None
    sh = latest_as_of(d["shares"], as_of)
    if sh is None:
        return None
    close = prices[sym][month][0]
    mcap = sh[1] * split_factor_after(splits[sym], sh[0]) * close
    if mcap <= 0:
        return None

    # Normalised owner-FCF margin: median over the last 5 years (need >= 12 quarter-ends = 3 years)
    window = [x for x in known if (end - x[0]).days <= 5 * 365 + 30]
    norm_ofcf = None
    if len(window) >= 12:
        margins = [x[1] / x[2] for x in window]
        norm_ofcf = statistics.median(margins) * rev

    # Revenue growth: 5-year CAGR, else 3-year
    rev_cagr = None
    for years in (5, 3):
        old = value_near(d["revenue"], end - timedelta(days=int(365.25 * years)), as_of, 45)
        if old and old[1] > 0:
            rev_cagr = (rev / old[1]) ** (1 / years) - 1
            break

    # Fundamental acceleration: change in y/y revenue growth and in owner-FCF margin
    facc_growth = None
    facc_margin = None
    rev_1y = value_near(d["revenue"], end - timedelta(days=365), as_of, 45)
    rev_2y = value_near(d["revenue"], end - timedelta(days=730), as_of, 45)
    if rev_1y and rev_2y and rev_1y[1] > 0 and rev_2y[1] > 0:
        facc_growth = (rev / rev_1y[1] - 1) - (rev_1y[1] / rev_2y[1] - 1)
    prior = [x for x in known if abs((x[0] - (end - timedelta(days=365))).days) <= 45]
    if prior:
        p = max(prior, key=lambda x: x[0])
        facc_margin = ofcf / rev - p[1] / p[2]

    g_imp = implied_growth(norm_ofcf, mcap) if norm_ofcf is not None else None
    ngap = None
    if g_imp is not None and rev_cagr is not None:
        ngap = max(-0.5, min(0.5, rev_cagr)) - g_imp

    return {"mcap": mcap, "ngap": ngap, "g_imp": g_imp, "rev_cagr": rev_cagr,
            "facc_growth": facc_growth, "facc_margin": facc_margin,
            "norm_ofcf": norm_ofcf, "ofcf": ofcf, "rev": rev, "data_end": end.isoformat()}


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
rows = []
prev = {f: set() for f in FACTORS}
for month in sorted(scores_by_month):
    if month > add_months(last_full, -1):
        continue
    sc = scores_by_month[month]
    rets = {}
    for sym in universe_by_month[month]:
        r = next_return(sym, month)
        if r is not None:
            rets[sym] = r
    ew = sum(rets.values()) / len(rets)
    row = {"month": month, "n_universe": len(rets), "ew": ew, "qqq": next_return("QQQ", month)}
    former_count = 0
    for s in universe_by_month[month]:
        if s in former_members:
            former_count += 1
    row["n_former_in_universe"] = former_count
    for factor in FACTORS:
        scored = [s for s in rets if sc[s][factor] is not None]
        scored.sort(key=lambda s: sc[s][factor], reverse=True)
        k = max(1, len(scored) // 5)
        top = scored[:k]
        top_ret = sum(rets[s] for s in top) / k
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
for factor in FACTORS:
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
            fwd[s] = r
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
            "mom_raw": r["mom"], "mcap_B": r["mcap"] / 1e9, "owner_fcf_B": r["ofcf"] / 1e9,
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
