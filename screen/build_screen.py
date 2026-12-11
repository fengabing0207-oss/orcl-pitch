# -*- coding: utf-8 -*-
"""
Nasdaq-100 "expectations gap" screen + point-in-time backtest.

PRE-REGISTERED DESIGN (written before looking at any results; do not tune):
  Primary factor  GAP  = realised 3-year revenue CAGR  -  implied 10-year owner-FCF growth
                          (implied growth = the growth rate that makes a 2-stage DCF of
                           owner FCF equal today's market cap; r = 9%, terminal g = 3%).
                          Owner FCF = operating cash flow - capex - stock-based comp (TTM).
                          Names with owner FCF <= 0 cannot be scored and get the worst GAP rank.
  Quality factor  QUAL = average rank of (low SBC / revenue) and (low accruals = (NI - OCF) / assets)
  Momentum        MOM  = 12-1 month price return
  Composite            = 0.50 * GAP rank + 0.25 * QUAL rank + 0.25 * MOM rank   (percentile ranks)

Point-in-time rule: at each month-end only use XBRL facts whose 'filed' date is on or
before that month-end. Original (first-filed) values are used, not later restatements.

Known bias (must be disclosed): the universe is TODAY's constituents, so the backtest
contains survivorship bias. Long-short spreads are less affected than long-only returns.

Outputs (screen/output/):
  current_ranking.csv   - today's scores for every name
  backtest_monthly.csv  - monthly returns of each portfolio
  backtest_summary.csv  - headline statistics
  base_rates.csv        - 12-month hit rates by GAP bucket (the 'outside view')
"""
import csv
import json
import math
import os
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)

R_DISC = 0.09        # discount rate for the reverse DCF
G_TERM = 0.03        # terminal growth after year 10
YEARS = 10           # explicit forecast years
COST_BP = 10         # one-way trading cost in basis points per unit of turnover
START_MONTH = "2013-01"
NON_USD_EXCLUDE = []  # filled automatically: filers whose cash-flow unit is not USD


# ---------------------------------------------------------------------------
# Small date helpers
# ---------------------------------------------------------------------------
def to_date(text):
    parts = text.split("-")
    return date(int(parts[0]), int(parts[1]), int(parts[2]))


def month_end(month_key):
    """'2020-03' -> date(2020, 3, 31)"""
    year = int(month_key[:4])
    month = int(month_key[5:7])
    if month == 12:
        first_next = date(year + 1, 1, 1)
    else:
        first_next = date(year, month + 1, 1)
    return first_next - timedelta(days=1)


def add_months(month_key, n):
    year = int(month_key[:4])
    month = int(month_key[5:7]) + n
    while month > 12:
        month -= 12
        year += 1
    while month < 1:
        month += 12
        year -= 1
    return f"{year:04d}-{month:02d}"


# ---------------------------------------------------------------------------
# 1. Load prices (monthly) and splits
# ---------------------------------------------------------------------------
def load_prices(sym):
    """Return dict month -> (close_split_adjusted, adjclose). Last bar of a month wins."""
    path = os.path.join(DATA, "prices", sym + ".csv")
    out = {}
    if not os.path.exists(path):
        return out
    with open(path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            month = row["date"][:7]
            out[month] = (float(row["close"]), float(row["adjclose"]))
    return out


def load_splits(sym):
    path = os.path.join(DATA, "prices", sym + "_splits.csv")
    events = []
    if not os.path.exists(path):
        return events
    with open(path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            events.append((to_date(row["date"]), float(row["ratio"])))
    return events


def split_factor_after(splits, as_of):
    """Product of split ratios for splits strictly after 'as_of'.
    Multiply an as-reported share count by this to put it on today's split basis."""
    factor = 1.0
    for day, ratio in splits:
        if day > as_of:
            factor = factor * ratio
    return factor


# ---------------------------------------------------------------------------
# 2. Turn XBRL facts into point-in-time TTM series
# ---------------------------------------------------------------------------
def pick_entries(item_list, want_unit_prefix):
    """Merge entries across alternative tags; for the same period the earliest
    filing wins. Keep only the unit we want. Returns list of dicts."""
    chosen = {}
    for block in item_list:
        unit = block["unit"]
        if not unit.startswith(want_unit_prefix):
            continue
        for e in block["entries"]:
            key = (e.get("start", ""), e["end"])
            filed = e["filed"]
            if key in chosen:
                # Point-in-time rule: for the same period keep the EARLIEST filing,
                # whichever tag it used (companies switch tags, e.g. ASC 606 in 2018,
                # and later filings re-tag old periods as comparatives).
                if filed < chosen[key]["filed"]:
                    chosen[key] = {"start": e.get("start"), "end": e["end"], "val": e["val"],
                                   "filed": filed, "tag": block["tag"]}
                continue
            chosen[key] = {"start": e.get("start"), "end": e["end"], "val": e["val"],
                           "filed": filed, "tag": block["tag"]}
    return list(chosen.values())


def quarterly_from_durations(entries):
    """Build discrete quarterly values keyed by quarter-end date.
    Uses 3-month entries directly, otherwise differences of year-to-date entries
    that share the same start date. Returns dict end_date -> (value, filed_date)."""
    quarters = {}
    by_start = {}
    for e in entries:
        if not e["start"]:
            continue
        start = to_date(e["start"])
        end = to_date(e["end"])
        days = (end - start).days
        filed = to_date(e["filed"])
        if 80 <= days <= 100:
            # direct quarter; keep earliest filing for that end date
            if end not in quarters or filed < quarters[end][1]:
                quarters[end] = (e["val"], filed)
        if 80 <= days <= 380:
            by_start.setdefault(start, []).append((end, e["val"], filed, days))

    # Year-to-date differences: Q = YTD(this) - YTD(previous) with the same start
    derived = {}
    for start, items in by_start.items():
        items.sort()
        for i in range(1, len(items)):
            end, val, filed, days = items[i]
            prev_end, prev_val, prev_filed, prev_days = items[i - 1]
            gap_days = (end - prev_end).days
            if 60 <= gap_days <= 130:
                q_val = val - prev_val
                q_filed = max(filed, prev_filed)
                if end not in derived:
                    derived[end] = (q_val, q_filed)
    for end, (q_val, q_filed) in derived.items():
        if end not in quarters:
            quarters[end] = (q_val, q_filed)
        else:
            # Data-quality check: filers occasionally tag a full-year number with a
            # 3-month context (e.g. Oracle FY21 revenue). If the direct quarter and the
            # YTD-derived quarter disagree by more than 10%, trust the derived one.
            direct = quarters[end][0]
            if q_val != 0 and abs(direct - q_val) / abs(q_val) > 0.10:
                quarters[end] = (q_val, q_filed)
    return quarters


def ttm_series(quarters):
    """TTM value at every quarter-end: the quarter plus the 3 quarters before it.
    Each step back takes the latest earlier quarter-end 60-130 days earlier, which
    handles 52/53-week calendars with 12- and 16-week quarters (COST, PEP).
    The 4 quarters must span 350-380 days in total.
    Returns list of (end_date, ttm_value, filed_date) sorted by end."""
    ends = sorted(quarters.keys())
    result = []
    for i in range(len(ends)):
        chain = [ends[i]]
        ok = True
        for step in range(3):
            match = None
            for candidate in ends:
                gap_days = (chain[-1] - candidate).days
                if 60 <= gap_days <= 130:
                    if match is None or candidate > match:
                        match = candidate
            if match is None:
                ok = False
                break
            chain.append(match)
        if not ok:
            continue
        # span = from the start of the oldest quarter to the newest end; approximate
        # the oldest quarter's length by the gap to the quarter before it (~91 days)
        span = (chain[0] - chain[-1]).days + 91
        if not (330 <= span <= 400):
            continue
        total = 0.0
        filed = None
        for end in chain:
            total += quarters[end][0]
            if filed is None or quarters[end][1] > filed:
                filed = quarters[end][1]
        result.append((ends[i], total, filed))
    return result


def ttm_from_ytd(entries):
    """TTM = last fiscal year + current year-to-date - prior year's same year-to-date.
    A full-year entry is itself a TTM point. Used to fill gaps where single quarters
    are missing from XBRL. Returns dict end_date -> (value, filed)."""
    parsed = []
    for e in entries:
        if not e["start"]:
            continue
        start = to_date(e["start"])
        end = to_date(e["end"])
        parsed.append((start, end, (end - start).days, e["val"], to_date(e["filed"])))
    out = {}
    # Full years
    for start, end, days, val, filed in parsed:
        if 350 <= days <= 380:
            if end not in out or filed < out[end][1]:
                out[end] = (val, filed)
    # Partial years
    for start, end, days, val, filed in parsed:
        if not (80 <= days <= 300):
            continue
        prior = None
        fiscal = None
        for s2, e2, d2, v2, f2 in parsed:
            if abs(d2 - days) <= 10 and abs((end - e2).days - 364) <= 10:
                prior = (v2, f2)
            if 350 <= d2 <= 380 and abs((start - e2).days) <= 10:
                fiscal = (v2, f2)
        if prior and fiscal and end not in out:
            out[end] = (fiscal[0] + val - prior[0], max(filed, prior[1], fiscal[1]))
    return out


def merged_ttm(entries):
    """Quarter-chain TTM where possible, filled in with the year-to-date method."""
    chain = ttm_series(quarterly_from_durations(entries))
    by_end = {}
    for end, value, filed in chain:
        by_end[end] = (value, filed)
    for end, (value, filed) in ttm_from_ytd(entries).items():
        if end not in by_end:
            by_end[end] = (value, filed)
    out = []
    for end in sorted(by_end):
        out.append((end, by_end[end][0], by_end[end][1]))
    return out


def latest_as_of(series, as_of):
    """Most recent (end, value, filed) whose filed date <= as_of."""
    best = None
    for end, value, filed in series:
        if filed <= as_of:
            if best is None or end > best[0]:
                best = (end, value, filed)
    return best


def value_near(series, target_end, as_of, tolerance_days=45):
    """Value of a series at an end date near target_end, known by as_of."""
    best = None
    for end, value, filed in series:
        if filed <= as_of and abs((end - target_end).days) <= tolerance_days:
            best = (end, value, filed)
    return best


def instant_series(entries):
    """For balance-sheet items: list of (end, value, filed), earliest filing per end."""
    by_end = {}
    for e in entries:
        end = to_date(e["end"])
        filed = to_date(e["filed"])
        if end not in by_end or filed < by_end[end][1]:
            by_end[end] = (e["val"], filed)
    out = []
    for end in sorted(by_end):
        out.append((end, by_end[end][0], by_end[end][1]))
    return out


def share_series(facts):
    """Diluted weighted shares by quarter (preferred) else dei shares outstanding
    (summed across share classes within one filing)."""
    dil_entries = pick_entries(facts["items"].get("shares_dil", []), "shares")
    quarters = {}
    for e in dil_entries:
        if not e["start"]:
            continue
        days = (to_date(e["end"]) - to_date(e["start"])).days
        if 80 <= days <= 100:
            end = to_date(e["end"])
            filed = to_date(e["filed"])
            if end not in quarters or filed < quarters[end][1]:
                quarters[end] = (e["val"], filed)
    out = []
    for end in sorted(quarters):
        out.append((end, quarters[end][0], quarters[end][1]))
    if len(out) >= 4:
        return out

    # Fallback: dei shares outstanding, sum classes reported in the same filing
    sums = {}
    for block in facts["items"].get("shares_dei", []):
        for e in block["entries"]:
            key = (e["end"], e.get("accn", ""))
            filed = to_date(e["filed"])
            if key not in sums:
                sums[key] = [0.0, filed]
            sums[key][0] += e["val"]
    by_end = {}
    for (end_text, accn), (total, filed) in sums.items():
        end = to_date(end_text)
        if end not in by_end or filed < by_end[end][1]:
            by_end[end] = (total, filed)
    out = []
    for end in sorted(by_end):
        out.append((end, by_end[end][0], by_end[end][1]))
    return out


# ---------------------------------------------------------------------------
# 3. Reverse DCF: implied 10-year growth of owner FCF
# ---------------------------------------------------------------------------
def dcf_value(fcf0, g):
    """PV of FCF growing at g for YEARS years, then terminal growth G_TERM."""
    pv = 0.0
    fcf = fcf0
    for year in range(1, YEARS + 1):
        fcf = fcf * (1 + g)
        pv += fcf / (1 + R_DISC) ** year
    terminal = fcf * (1 + G_TERM) / (R_DISC - G_TERM)
    pv += terminal / (1 + R_DISC) ** YEARS
    return pv


def implied_growth(fcf0, market_cap):
    """Bisection for g in [-30%, +80%] so that dcf_value(fcf0, g) = market_cap."""
    if fcf0 <= 0 or market_cap <= 0:
        return None
    low = -0.30
    high = 0.80
    if dcf_value(fcf0, high) < market_cap:
        return high          # market wants even more than 80%/yr: cap it
    if dcf_value(fcf0, low) > market_cap:
        return low
    for _ in range(80):
        mid = (low + high) / 2
        if dcf_value(fcf0, mid) > market_cap:
            high = mid
        else:
            low = mid
    return (low + high) / 2


# ---------------------------------------------------------------------------
# 4. Build per-symbol monthly factor records
# ---------------------------------------------------------------------------
symbols = []
with open(os.path.join(HERE, "cik_map.csv")) as f:
    reader = csv.DictReader(f)
    for row in reader:
        symbols.append(row["symbol"])

# GOOG duplicates GOOGL's company; keep one share class to avoid double counting
if "GOOG" in symbols:
    symbols.remove("GOOG")
# ORCL trades on NYSE: not an index member. Keep it out of the backtest universe,
# but compute its metrics so it can be compared with today's cross-section.
OUT_OF_INDEX = ["ORCL"]
for extra in OUT_OF_INDEX:
    if extra in symbols:
        symbols.remove(extra)

prices = {}
splits = {}
for sym in symbols + ["QQQ", "ORCL"]:
    prices[sym] = load_prices(sym)
    splits[sym] = load_splits(sym)

all_months = sorted(prices["QQQ"].keys())
current_month = all_months[-1]               # partial month (latest quote)
last_full = add_months(current_month, -1)    # last complete month for the backtest

records = {}       # (sym, month) -> dict of raw metrics
coverage_notes = {}

for sym in symbols + OUT_OF_INDEX:
    path = os.path.join(DATA, "facts", sym + ".json")
    if not os.path.exists(path):
        coverage_notes[sym] = "no SEC data"
        continue
    with open(path) as f:
        facts = json.load(f)

    # Decide reporting unit: USD if cash-flow data exists in USD, else skip
    ocf_usd = pick_entries(facts["items"].get("ocf", []), "USD")
    if len(ocf_usd) == 0:
        coverage_notes[sym] = "non-USD reporter (excluded from value factors)"
        NON_USD_EXCLUDE.append(sym)
        continue

    series = {}
    for item in ["ocf", "capex", "sbc", "revenue", "net_income"]:
        entries = pick_entries(facts["items"].get(item, []), "USD")
        series[item] = merged_ttm(entries)
    assets = instant_series(pick_entries(facts["items"].get("assets", []), "USD"))
    shares = share_series(facts)

    for month in all_months:
        if month < "2012-01":
            continue
        as_of = month_end(month)
        if month == current_month:
            as_of = date.today()
        if month not in prices[sym]:
            continue
        close_adj, _ = prices[sym][month]

        ocf = latest_as_of(series["ocf"], as_of)
        rev = latest_as_of(series["revenue"], as_of)
        sh = latest_as_of(shares, as_of)
        if ocf is None or rev is None or sh is None:
            continue
        # Point-in-time hygiene: skip if the latest cash-flow data is > 9 months old
        if (as_of - ocf[0]).days > 270:
            continue
        capex = value_near(series["capex"], ocf[0], as_of, 10)
        sbc = value_near(series["sbc"], ocf[0], as_of, 10)
        ni = value_near(series["net_income"], ocf[0], as_of, 10)
        asset = value_near(assets, ocf[0], as_of, 10)
        rev_old = value_near(series["revenue"], rev[0] - timedelta(days=3 * 365), as_of, 45)

        capex_val = capex[1] if capex else 0.0
        sbc_val = sbc[1] if sbc else 0.0
        owner_fcf = ocf[1] - capex_val - sbc_val

        # Market cap on today's split basis: shares x split factor after the share date
        shares_now_basis = sh[1] * split_factor_after(splits[sym], sh[0])
        mcap = shares_now_basis * close_adj

        rec = {
            "owner_fcf": owner_fcf,
            "mcap": mcap,
            "fcf_yield": owner_fcf / mcap if mcap > 0 else None,
            "revenue": rev[1],
            "sbc_rev": sbc_val / rev[1] if rev[1] > 0 else None,
            "accruals": (ni[1] - ocf[1]) / asset[1] if (ni and asset and asset[1] > 0) else None,
            "rev_cagr3": None,
            "g_implied": implied_growth(owner_fcf, mcap),
            "data_end": ocf[0].isoformat(),
        }
        if rev_old and rev_old[1] > 0 and rev[1] > 0:
            rec["rev_cagr3"] = (rev[1] / rev_old[1]) ** (1 / 3) - 1
        records[(sym, month)] = rec


# ---------------------------------------------------------------------------
# 5. Monthly cross-sectional ranks and composite
# ---------------------------------------------------------------------------
def pct_rank(values_by_sym, higher_is_better=True):
    """Percentile rank in [0,1]; None values are excluded (caller decides how to treat)."""
    items = []
    for sym, v in values_by_sym.items():
        if v is not None:
            items.append((v, sym))
    items.sort()
    n = len(items)
    ranks = {}
    for i, (v, sym) in enumerate(items):
        r = i / (n - 1) if n > 1 else 0.5
        ranks[sym] = r if higher_is_better else 1 - r
    return ranks


def momentum(sym, month):
    """12-1 month return using dividend-adjusted prices."""
    t1 = add_months(month, -1)
    t12 = add_months(month, -12)
    p = prices[sym]
    if t1 in p and t12 in p and p[t12][1] > 0:
        return p[t1][1] / p[t12][1] - 1
    return None


def score_month(month, sym_list):
    syms_here = []
    for sym in sym_list:
        if (sym, month) in records:
            syms_here.append(sym)
    if len(syms_here) < 20:
        return None

    gap_raw = {}
    sbc_raw = {}
    acc_raw = {}
    mom_raw = {}
    for sym in syms_here:
        rec = records[(sym, month)]
        if rec["g_implied"] is not None and rec["rev_cagr3"] is not None:
            gap_raw[sym] = max(-0.5, min(0.5, rec["rev_cagr3"])) - rec["g_implied"]
        else:
            gap_raw[sym] = None
        sbc_raw[sym] = rec["sbc_rev"]
        acc_raw[sym] = rec["accruals"]
        mom_raw[sym] = momentum(sym, month)

    gap_rank = pct_rank(gap_raw, True)
    sbc_rank = pct_rank(sbc_raw, False)
    acc_rank = pct_rank(acc_raw, False)
    mom_rank = pct_rank(mom_raw, True)

    month_scores = {}
    for sym in syms_here:
        g = gap_rank.get(sym, 0.0)                   # unscoreable GAP = worst
        q_parts = []
        if sym in sbc_rank:
            q_parts.append(sbc_rank[sym])
        if sym in acc_rank:
            q_parts.append(acc_rank[sym])
        q = sum(q_parts) / len(q_parts) if q_parts else 0.5
        m = mom_rank.get(sym, 0.5)
        month_scores[sym] = {
            "gap_raw": gap_raw[sym], "gap": g, "qual": q, "mom": m,
            "composite": 0.5 * g + 0.25 * q + 0.25 * m,
        }
    return month_scores


scores = {}   # month -> {sym: dict}
for month in all_months:
    if month < START_MONTH:
        continue
    result = score_month(month, symbols)
    if result is not None:
        scores[month] = result


# ---------------------------------------------------------------------------
# 6. Backtest: top-quintile portfolios, monthly rebalance
# ---------------------------------------------------------------------------
def next_return(sym, month):
    nxt = add_months(month, 1)
    p = prices[sym]
    if month in p and nxt in p and p[month][1] > 0:
        return p[nxt][1] / p[month][1] - 1
    return None


def spearman(xs, ys):
    """Rank correlation of two equal-length lists."""
    n = len(xs)
    if n < 5:
        return None

    def ranks(values):
        order = sorted(range(n), key=lambda i: values[i])
        r = [0.0] * n
        for position, index in enumerate(order):
            r[index] = position
        return r

    rx = ranks(xs)
    ry = ranks(ys)
    mx = sum(rx) / n
    my = sum(ry) / n
    cov = 0.0
    vx = 0.0
    vy = 0.0
    for i in range(n):
        cov += (rx[i] - mx) * (ry[i] - my)
        vx += (rx[i] - mx) ** 2
        vy += (ry[i] - my) ** 2
    return cov / math.sqrt(vx * vy) if vx > 0 and vy > 0 else None


FACTORS = ["composite", "gap", "qual", "mom"]
monthly_rows = []
prev_holdings = {f: set() for f in FACTORS}
ic_values = {f: [] for f in FACTORS}

for month in sorted(scores):
    if month >= last_full:
        continue                                   # need next month's return
    month_scores = scores[month]
    rets = {}
    for sym in month_scores:
        r = next_return(sym, month)
        if r is not None:
            rets[sym] = r
    if len(rets) < 20:
        continue

    # Equal-weight universe benchmark
    ew = sum(rets.values()) / len(rets)
    qqq = next_return("QQQ", month)
    row = {"month": month, "n": len(rets), "ew_universe": ew, "qqq": qqq}

    for factor in FACTORS:
        ranked = sorted(rets.keys(), key=lambda s: month_scores[s][factor], reverse=True)
        k = max(1, len(ranked) // 5)
        top = ranked[:k]
        bottom = ranked[-k:]
        top_ret = sum(rets[s] for s in top) / k
        bottom_ret = sum(rets[s] for s in bottom) / k

        # Turnover = share of the top basket replaced this month
        new_set = set(top)
        if prev_holdings[factor]:
            changed = len(new_set - prev_holdings[factor]) / k
        else:
            changed = 1.0
        prev_holdings[factor] = new_set
        cost = 2 * changed * COST_BP / 10000      # sell old + buy new

        row[f"{factor}_top"] = top_ret - cost
        row[f"{factor}_bottom"] = bottom_ret
        row[f"{factor}_spread"] = top_ret - bottom_ret
        row[f"{factor}_turnover"] = changed

        xs = []
        ys = []
        for s in rets:
            xs.append(month_scores[s][factor])
            ys.append(rets[s])
        ic = spearman(xs, ys)
        if ic is not None:
            ic_values[factor].append(ic)
    monthly_rows.append(row)

with open(os.path.join(OUT, "backtest_monthly.csv"), "w", newline="") as out:
    writer = csv.DictWriter(out, fieldnames=list(monthly_rows[0].keys()))
    writer.writeheader()
    for row in monthly_rows:
        writer.writerow(row)


def annual_stats(returns):
    n = len(returns)
    growth = 1.0
    for r in returns:
        growth *= (1 + r)
    cagr = growth ** (12 / n) - 1
    mean = sum(returns) / n
    var = sum((r - mean) ** 2 for r in returns) / (n - 1)
    vol = math.sqrt(var) * math.sqrt(12)
    return cagr, vol


summary = []
ew_list = [r["ew_universe"] for r in monthly_rows]
qqq_list = [r["qqq"] for r in monthly_rows if r["qqq"] is not None]
ew_cagr, ew_vol = annual_stats(ew_list)
qqq_cagr, qqq_vol = annual_stats(qqq_list)
summary.append(["Equal-weight universe", f"{ew_cagr:.4f}", f"{ew_vol:.4f}", "", "", "", ""])
summary.append(["QQQ", f"{qqq_cagr:.4f}", f"{qqq_vol:.4f}", "", "", "", ""])
for factor in FACTORS:
    top = [r[f"{factor}_top"] for r in monthly_rows]
    spread = [r[f"{factor}_spread"] for r in monthly_rows]
    excess = [r[f"{factor}_top"] - r["ew_universe"] for r in monthly_rows]
    t_cagr, t_vol = annual_stats(top)
    ex_mean = sum(excess) / len(excess)
    ex_sd = math.sqrt(sum((e - ex_mean) ** 2 for e in excess) / (len(excess) - 1))
    info_ratio = ex_mean / ex_sd * math.sqrt(12) if ex_sd > 0 else 0
    t_stat = ex_mean / (ex_sd / math.sqrt(len(excess))) if ex_sd > 0 else 0
    ics = ic_values[factor]
    ic_mean = sum(ics) / len(ics)
    ic_sd = math.sqrt(sum((x - ic_mean) ** 2 for x in ics) / (len(ics) - 1))
    turnover = sum(r[f"{factor}_turnover"] for r in monthly_rows) / len(monthly_rows)
    summary.append([f"Top quintile: {factor}", f"{t_cagr:.4f}", f"{t_vol:.4f}",
                    f"{ex_mean * 12:.4f}", f"{info_ratio:.3f}", f"{t_stat:.2f}",
                    f"IC {ic_mean:.4f} (t {ic_mean / (ic_sd / math.sqrt(len(ics))):.2f}); turnover {turnover:.2f}"])

with open(os.path.join(OUT, "backtest_summary.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["portfolio", "CAGR", "vol", "excess vs EW (ann.)", "info ratio", "t-stat excess", "notes"])
    for row in summary:
        writer.writerow(row)
    writer.writerow([])
    writer.writerow([f"Period {monthly_rows[0]['month']} to {monthly_rows[-1]['month']}, "
                     f"{len(monthly_rows)} months; costs {COST_BP}bp one-way; survivorship bias: today's constituents."])


# ---------------------------------------------------------------------------
# 7. Base rates: 12-month forward excess return by GAP quintile
#    (the 'outside view' for a pitch that says 'the price is too pessimistic')
# ---------------------------------------------------------------------------
def fwd_12m(sym, month):
    end = add_months(month, 12)
    p = prices[sym]
    if month in p and end in p and p[month][1] > 0:
        return p[end][1] / p[month][1] - 1
    return None


bucket_stats = {b: {"n": 0, "wins": 0, "sum_excess": 0.0, "losses_30": 0} for b in range(1, 6)}
unscored = {"n": 0, "wins": 0, "sum_excess": 0.0, "losses_30": 0}
for month in sorted(scores):
    if add_months(month, 12) > last_full:
        continue
    fwd = {}
    for sym in scores[month]:
        r = fwd_12m(sym, month)
        if r is not None:
            fwd[sym] = r
    if len(fwd) < 20:
        continue
    universe_avg = sum(fwd.values()) / len(fwd)
    scored = [s for s in fwd if scores[month][s]["gap_raw"] is not None]
    scored.sort(key=lambda s: scores[month][s]["gap_raw"])
    n = len(scored)
    for i, sym in enumerate(scored):
        bucket = min(5, 1 + (i * 5) // n)       # 1 = lowest gap (expensive), 5 = highest gap
        stat = bucket_stats[bucket]
        excess = fwd[sym] - universe_avg
        stat["n"] += 1
        stat["sum_excess"] += excess
        if excess > 0:
            stat["wins"] += 1
        if fwd[sym] < -0.30:
            stat["losses_30"] += 1
    for sym in fwd:
        if scores[month][sym]["gap_raw"] is None:
            excess = fwd[sym] - universe_avg
            unscored["n"] += 1
            unscored["sum_excess"] += excess
            if excess > 0:
                unscored["wins"] += 1
            if fwd[sym] < -0.30:
                unscored["losses_30"] += 1

with open(os.path.join(OUT, "base_rates.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["GAP bucket (5 = price most pessimistic vs delivered growth)", "stock-months",
                     "hit rate (beat EW universe over 12m)", "avg 12m excess", "share losing >30% in 12m"])
    for b in range(1, 6):
        s = bucket_stats[b]
        writer.writerow([b, s["n"], f"{s['wins'] / s['n']:.3f}", f"{s['sum_excess'] / s['n']:.4f}",
                         f"{s['losses_30'] / s['n']:.3f}"])
    s = unscored
    if s["n"] > 0:
        writer.writerow(["unscoreable (owner FCF <= 0)", s["n"], f"{s['wins'] / s['n']:.3f}",
                         f"{s['sum_excess'] / s['n']:.4f}", f"{s['losses_30'] / s['n']:.3f}"])


# ---------------------------------------------------------------------------
# 8. Current ranking (latest month)
# ---------------------------------------------------------------------------
latest = scores[current_month]
ranked_now = sorted(latest.keys(), key=lambda s: latest[s]["composite"], reverse=True)
with open(os.path.join(OUT, "current_ranking.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["rank", "symbol", "composite", "gap_rank", "qual_rank", "mom_rank",
                     "rev_cagr3", "implied_10y_growth", "gap_raw", "owner_fcf_yield",
                     "sbc_to_rev", "accruals", "mcap_$B", "owner_fcf_$B", "data_through"])
    for i, sym in enumerate(ranked_now, start=1):
        rec = records[(sym, current_month)]
        sc = latest[sym]

        def fmt(x, digits=4):
            return "" if x is None else f"{x:.{digits}f}"

        writer.writerow([i, sym, fmt(sc["composite"], 3), fmt(sc["gap"], 3), fmt(sc["qual"], 3),
                         fmt(sc["mom"], 3), fmt(rec["rev_cagr3"]), fmt(rec["g_implied"]),
                         fmt(sc["gap_raw"]), fmt(rec["fcf_yield"]), fmt(rec["sbc_rev"]),
                         fmt(rec["accruals"]), fmt(rec["mcap"] / 1e9, 1),
                         fmt(rec["owner_fcf"] / 1e9, 2), rec["data_end"]])

with open(os.path.join(OUT, "coverage_notes.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["symbol", "note"])
    for sym in symbols:
        if sym in coverage_notes:
            writer.writerow([sym, coverage_notes[sym]])
        elif (sym, current_month) not in records:
            writer.writerow([sym, "insufficient history for current month"])

# ORCL against today's cross-section (index members + ORCL)
with_orcl = score_month(current_month, symbols + OUT_OF_INDEX)
if with_orcl and "ORCL" in with_orcl:
    order = sorted(with_orcl.keys(), key=lambda s: with_orcl[s]["composite"], reverse=True)
    rec = records[("ORCL", current_month)]
    sc = with_orcl["ORCL"]
    with open(os.path.join(OUT, "orcl_vs_index.csv"), "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["item", "value"])
        writer.writerow(["composite rank (1 = best)", f"{order.index('ORCL') + 1} of {len(order)}"])
        for key in ["composite", "gap", "qual", "mom", "gap_raw"]:
            writer.writerow([key, sc[key]])
        for key in ["rev_cagr3", "g_implied", "fcf_yield", "owner_fcf", "mcap", "sbc_rev", "accruals", "data_end"]:
            writer.writerow([key, rec[key]])

print("current month:", current_month, "| backtest months:", len(monthly_rows))
print("excluded:", coverage_notes)
