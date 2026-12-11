# -*- coding: utf-8 -*-
"""Shared helpers for the screen: dates, prices/splits, point-in-time XBRL TTM series,
share counts, and the reverse DCF. Extracted unchanged from build_screen.py (Round 1)."""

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


