# -*- coding: utf-8 -*-
"""
Scenario valuation for the four one-pagers (HUM, GILD, CSX, FTNT) - Round 5.

Changes after GPT review (issue #1, comment 7613384581):
  * ONE timing convention everywhere: value at end-2027 (~12 months) = FY2028 EPS x P/E.
    Price-implied EPS uses the same 12 months: price x (1 + 10%) / P/E.
  * HUM is anchored on the company's 2026-12-10 Investor Update (FY27 adj EPS >= $20,
    FY28 target >= $42 EXCLUDING BY2028 Stars outperformance), with an explicit bridge
    from the company target to our Base.
  * FTNT splits EPS revisions from multiple compression.
  * Returns are TOTAL returns (price + 12 months of dividends). The 25/50/25 weights
    are scenario-weight ASSUMPTIONS, not estimated probabilities.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
WEIGHTS = {"Bear": 0.25, "Base": 0.50, "Bull": 0.25}   # scenario-weight assumption
COST_OF_EQUITY = 0.10

# ---------------------------------------------------------------------------
# 1. HUM bridge: company FY28 target -> our Base
# ---------------------------------------------------------------------------
HUM_PRICE = 425.25
HUM_SHARES_M = 121.8        # market cap 51.8B / price (Dec-2026)
HUM_TAX = 0.23              # our assumption for adjusted effective tax rate
HUM_MA_REV_2028_B = 100.0   # our estimate: ~6.5-7.0M individual MA members x ~$15k/yr

# EPS impact of 100bp of individual-MA pretax margin
eps_per_100bp = HUM_MA_REV_2028_B * 0.01 * (1 - HUM_TAX) * 1000 / HUM_SHARES_M

# Bridge items for our Base (each is a stated judgement, in EPS $)
hum_bridge = [
    ("Company FY28 target (excl. BY2028 Stars outperformance)", 42.00,
     "Investor Update 2026-12-10, slide 45"),
    ("Individual MA margin 2.5% instead of 3%+ (new-member cost trend, 2028 rate notice)",
     -0.5 * eps_per_100bp, "our judgement; 50bp x EPS-per-100bp"),
    ("Medicaid / CenterWell ramp slower than plan", -1.00,
     "our judgement; Medicaid margin plan already 'slightly delayed' (slide 32)"),
    ("Stars outperformance: excluded from target; we also exclude it", 0.00,
     "company: one-time, for investments and shareholder returns (slide 25)"),
    ("Share count: buybacks only offset dilution", 0.00, "slides 42-43"),
]
hum_base_eps = 0.0
for label, value, source in hum_bridge:
    hum_base_eps += value

# ---------------------------------------------------------------------------
# 2. Scenario table for all four names (FY28 EPS, P/E at end-2027, reason)
# ---------------------------------------------------------------------------
STOCKS = [
    {"ticker": "HUM", "price": HUM_PRICE, "dividend_12m": 3.54, "scenarios": {
        "Bear": (25.0, 10.0, "MA margin ~1.5% (adverse selection / policy cut); market keeps distrusting targets"),
        "Base": (round(hum_base_eps, 2), 14.0, "bridge below: company $42 less MA-margin and Medicaid/CenterWell haircuts"),
        "Bull": (44.0, 15.0, "company target met plus some Stars outperformance"),
    }},
    {"ticker": "GILD", "price": 169.39, "dividend_12m": 3.28, "scenarios": {
        "Bear": (8.5, 13.0, "IRA spillover > $1.5B; Yeztugo stalls; M&A dilutes"),
        "Base": (10.0, 16.0, "FY27 consensus ~$9.6 plus modest FY28 growth (company guides EPS up in 2028)"),
        "Bull": (11.0, 18.0, "prevention franchise compounds; Yeztugo well above $2B"),
    }},
    {"ticker": "CSX", "price": 48.21, "dividend_12m": 0.52, "scenarios": {
        "Bear": (2.00, 16.0, "fuel-surcharge tailwind reverses; volumes flat"),
        "Base": (2.45, 19.0, "FY27 consensus ~$2.25 (+9% into FY28); rail sector ~17-19x"),
        "Bull": (2.80, 22.0, "best-in-class margin plus deal optionality"),
    }},
    {"ticker": "FTNT", "price": 171.39, "dividend_12m": 0.0, "scenarios": {
        "Bear": (3.50, 28.0, "refresh hangover; pricing tailwind fades"),
        "Base": (4.10, 35.0, "~7%/yr EPS growth from FY26 guide $3.56"),
        "Bull": (4.60, 42.0, "AI data-center / SASE re-accelerate billings"),
    }},
]

rows = []
for stock in STOCKS:
    price = stock["price"]
    weighted_value = 0.0
    for name in ["Bear", "Base", "Bull"]:
        eps, pe, reason = stock["scenarios"][name]
        value = eps * pe
        total_return = (value + stock["dividend_12m"]) / price - 1
        weighted_value += WEIGHTS[name] * value
        rows.append([stock["ticker"], name, eps, pe, round(value, 2), round(total_return, 4), reason])
    weighted_return = (weighted_value + stock["dividend_12m"]) / price - 1
    rows.append([stock["ticker"], "Weighted (25/50/25 assumption)", "", "", round(weighted_value, 2),
                 round(weighted_return, 4), "total return incl. 12m dividends"])

with open(os.path.join(HERE, "valuation_scenarios.csv"), "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["ticker", "scenario", "FY28_EPS", "PE_end2027", "value_end2027", "total_return_12m", "reason"])
    for r in rows:
        writer.writerow(r)

# ---------------------------------------------------------------------------
# 3. HUM: price-implied EPS (12-month convention) and multiple sensitivity
# ---------------------------------------------------------------------------
implied = {}
for pe in [12.0, 14.0, 15.0, 16.0]:
    implied[pe] = HUM_PRICE * (1 + COST_OF_EQUITY) / pe

sens_eps = [25.0, 31.2, 35.0, round(hum_base_eps, 2), 42.0, 44.0]
sens_pe = [10.0, 12.0, 14.0, 16.0]
with open(os.path.join(HERE, "hum_bridge_and_sensitivity.csv"), "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["HUM bridge: company FY28 target -> our Base", "EPS $", "source / reason"])
    for label, value, source in hum_bridge:
        writer.writerow([label, round(value, 2), source])
    writer.writerow(["= Our Base FY28 adj. EPS", round(hum_base_eps, 2), ""])
    writer.writerow([])
    writer.writerow(["Input: EPS per 100bp of individual-MA margin", round(eps_per_100bp, 2),
                     f"MA revenue ${HUM_MA_REV_2028_B}B x 1% x (1-{HUM_TAX}) / {HUM_SHARES_M}M shares"])
    writer.writerow([])
    writer.writerow(["Price-implied FY28 EPS (12m, 10% cost of equity) at P/E", "EPS $", "vs company $42"])
    for pe, eps in implied.items():
        writer.writerow([f"{pe:.0f}x", round(eps, 2), f"{eps / 42 - 1:+.0%}"])
    writer.writerow([])
    writer.writerow(["Total return 12m (incl. $3.54 div): FY28 EPS down / P/E across"] + [f"{p:.0f}x" for p in sens_pe])
    for eps in sens_eps:
        line = [f"${eps:.2f}"]
        for pe in sens_pe:
            line.append(f"{(eps * pe + 3.54) / HUM_PRICE - 1:+.0%}")
        writer.writerow(line)

# ---------------------------------------------------------------------------
# 4. FTNT: split EPS revision from multiple compression
# ---------------------------------------------------------------------------
FTNT_PRICE = 171.39
FTNT_PE_NOW = round(FTNT_PRICE / 3.90, 1)     # ~44x FY27 consensus EPS $3.90
with open(os.path.join(HERE, "ftnt_decomposition.csv"), "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["FTNT scenario", "FY28 EPS", f"value at today's ~{FTNT_PE_NOW}x", "return (EPS only)",
                     "scenario P/E", "value", "return (EPS + multiple)"])
    for name in ["Bear", "Base", "Bull"]:
        eps, pe, reason = STOCKS[3]["scenarios"][name]
        v_const = eps * FTNT_PE_NOW
        v_scen = eps * pe
        writer.writerow([name, eps, round(v_const, 1), f"{v_const / FTNT_PRICE - 1:+.0%}", pe,
                         round(v_scen, 1), f"{v_scen / FTNT_PRICE - 1:+.0%}"])

# Console summary
print(f"EPS per 100bp MA margin: {eps_per_100bp:.2f} | HUM Base EPS: {hum_base_eps:.2f}")
for pe, eps in implied.items():
    print(f"HUM implied FY28 EPS at {pe:.0f}x: {eps:.2f} ({eps / 42 - 1:+.0%} vs $42)")
for r in rows:
    print(r[0], r[1][:12], r[2], r[3], r[4], f"{r[5]:+.1%}")
