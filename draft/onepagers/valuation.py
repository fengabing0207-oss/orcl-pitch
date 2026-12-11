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
HUM_DIV = 3.54              # $0.885 quarterly
HUM_SHARES_M = 121.8        # market cap 51.8B / price (Dec-2026)
HUM_TAX = 0.23              # our assumption for adjusted effective tax rate

# Individual MA revenue for FY28 = average members x 12 x PMPM
# Source for the starting point: Humana Q3-26 SEC exhibit 99.2 "Premiums and Services
# Revenue Detail": individual MA premiums Q3-26 $28.619B, 9M-26 $85.746B, Q3 PMPM $1,477,
# members 6,456.9k at 9/30/26. Group MA is excluded.
MA_MEMBERS_2028_M = 6.5     # assumption: roughly flat (2027 bids priced for margin)
PMPM_Q3_2026 = 1477.0
PMPM_GROWTH = 0.045         # assumption: ~4.5%/yr benchmark + risk-score growth
YEARS_TO_2028_MID = 1.5     # model convention for the growth exponent, not the actual calendar span
pmpm_2028 = PMPM_Q3_2026 * (1 + PMPM_GROWTH) ** YEARS_TO_2028_MID
HUM_MA_REV_2028_B = MA_MEMBERS_2028_M * 12 * pmpm_2028 / 1000

def eps_per_100bp_for(revenue_b):
    """EPS effect of 100bp of individual-MA pretax margin for a given revenue base."""
    return revenue_b * 0.01 * (1 - HUM_TAX) * 1000 / HUM_SHARES_M

eps_per_100bp = eps_per_100bp_for(HUM_MA_REV_2028_B)

# Bridge items for our Base. These are SCENARIO choices, not evidence.
hum_bridge = [
    ("Company FY28 target (excl. BY2028 Stars outperformance)", 42.00,
     "Investor Update 2026-12-10, slide 45"),
    ("Scenario: individual-MA margin 2.5% instead of 3%+ (medical-cost / rate risk)",
     -0.5 * eps_per_100bp, "scenario; 50bp x EPS-per-100bp"),
    ("Medicaid delay", 0.00,
     "already disclosed at the same Investor Update (slide 32), assumed inside the $42 target"),
    ("Stars outperformance (excluded from target; we also exclude it)", 0.00,
     "company: one-time, for investments and shareholder returns (slide 25)"),
    ("Share count: buybacks only offset dilution", 0.00, "slides 42-43"),
]
hum_base_eps = 0.0
for label, value, source in hum_bridge:
    hum_base_eps += value
hum_base_eps_alt = hum_base_eps - 1.00     # alternative: extra -$1 for slower Medicaid/CenterWell

# Bear: bridged part (MA margin 1.5%) plus an explicitly separate stress
hum_bear_bridged = 42.00 - 1.5 * eps_per_100bp
HUM_STRESS_EPS = 25.0       # stress test only: adds policy / risk-adjustment shock on top

# ---------------------------------------------------------------------------
# 2. Scenario table for all four names (FY28 EPS, P/E at end-2027, reason)
# ---------------------------------------------------------------------------
STOCKS = [
    {"ticker": "HUM", "price": HUM_PRICE, "dividend_12m": HUM_DIV, "scenarios": {
        "Bear": (round(hum_bear_bridged, 2), 10.0, "MA margin 1.5% (bridged from $42); de-rated to 10x"),
        "Base": (round(hum_base_eps, 2), 14.0, "company $42 less 50bp MA-margin scenario; 14x = below HMO industry ~16x"),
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
    # total-return convention: value needed in 1 year = price x 1.10 minus the dividend received
    implied[pe] = (HUM_PRICE * (1 + COST_OF_EQUITY) - HUM_DIV) / pe

sens_eps = [HUM_STRESS_EPS, round(hum_bear_bridged, 2), round(implied[14.0], 2),
            round(hum_base_eps_alt, 2), round(hum_base_eps, 2), 42.0, 44.0]
sens_pe = [10.0, 12.0, 14.0, 16.0]
with open(os.path.join(HERE, "hum_bridge_and_sensitivity.csv"), "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["HUM bridge: company FY28 target -> our Base", "EPS $", "source / reason"])
    for label, value, source in hum_bridge:
        writer.writerow([label, round(value, 2), source])
    writer.writerow(["= Our Base FY28 adj. EPS", round(hum_base_eps, 2), "scenario, not evidence"])
    writer.writerow(["Alternative Base with extra -$1 Medicaid/CenterWell", round(hum_base_eps_alt, 2), "shown side by side"])
    writer.writerow(["Bear (bridged): MA margin 1.5%", round(hum_bear_bridged, 2), "42 - 1.5 x EPS-per-100bp"])
    writer.writerow(["Stress test (not weighted)", HUM_STRESS_EPS, "adds a policy / risk-adjustment shock"])
    writer.writerow([])
    writer.writerow(["FY28 individual-MA revenue ($B)", round(HUM_MA_REV_2028_B, 1),
                     f"{MA_MEMBERS_2028_M}M members (conservative scenario, not company guidance) x 12 x FY28 PMPM ${pmpm_2028:,.0f} "
                     f"(FY28 scenario assumption anchored on Q3-26 $1,477: {PMPM_GROWTH:.1%}/yr with a {YEARS_TO_2028_MID}-yr model-convention exponent, not a calendar span; "
                     f"two full years would give ${PMPM_Q3_2026 * (1 + PMPM_GROWTH) ** 2:,.0f})"])
    writer.writerow(["EPS per 100bp of individual-MA margin", round(eps_per_100bp, 2),
                     f"x (1-{HUM_TAX}) / {HUM_SHARES_M}M shares"])
    writer.writerow([])
    writer.writerow(["Revenue-base sensitivity ($B)", "EPS per 100bp", "Base EPS (-50bp)"])
    for rev in [115.0, round(HUM_MA_REV_2028_B, 1), 130.0]:
        per = eps_per_100bp_for(rev)
        writer.writerow([rev, round(per, 2), round(42.0 - 0.5 * per, 2)])
    writer.writerow([])
    writer.writerow(["Medical-cost / margin shortfall (bp)", "FY28 EPS", ""])
    for bp in [25, 50, 75]:
        writer.writerow([bp, round(42.0 - bp / 100 * eps_per_100bp, 2), ""])
    writer.writerow([])
    writer.writerow(["Price-implied FY28 EPS (12m, 10% total return, net of $3.54 dividend) at P/E", "EPS $", "vs company $42"])
    for pe, eps in implied.items():
        writer.writerow([f"{pe:.0f}x", round(eps, 2), f"{eps / 42 - 1:+.0%}"])
    writer.writerow([])
    # Hurdle: P/E on our Base FY28 EPS needed for a given 12-month total return
    # P/E needed = (price x (1 + hurdle) - dividend) / Base EPS
    writer.writerow(["Hurdle P/E on Base EPS", "P/E needed", "formula"])
    for hurdle in [0.0, 0.10, 0.15]:
        pe_needed = (HUM_PRICE * (1 + hurdle) - HUM_DIV) / hum_base_eps
        writer.writerow([f"{hurdle:.0%} total return", round(pe_needed, 1),
                         f"({HUM_PRICE} x {1 + hurdle:.2f} - {HUM_DIV}) / {hum_base_eps:.2f}"])
    writer.writerow([])
    writer.writerow(["Total return 12m (incl. $3.54 div): FY28 EPS down / P/E across"] + [f"{p:.0f}x" for p in sens_pe])
    for eps in sens_eps:
        line = [f"${eps:.2f}"]
        for pe in sens_pe:
            line.append(f"{(eps * pe + HUM_DIV) / HUM_PRICE - 1:+.0%}")
        writer.writerow(line)

# ---------------------------------------------------------------------------
# 4. FTNT: split EPS revision from multiple compression
# ---------------------------------------------------------------------------
FTNT_PRICE = 171.39
FTNT_PE_NOW = round(FTNT_PRICE / 3.90, 1)     # ~44x FY27 consensus EPS $3.90
with open(os.path.join(HERE, "ftnt_decomposition.csv"), "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["FTNT scenario", "FY28 EPS", f"value at constant ~{FTNT_PE_NOW}x (rolling FY27 fwd multiple)", "return (constant multiple)",
                     "scenario P/E", "value", "return (EPS + multiple)"])
    for name in ["Bear", "Base", "Bull"]:
        eps, pe, reason = STOCKS[3]["scenarios"][name]
        v_const = eps * FTNT_PE_NOW
        v_scen = eps * pe
        writer.writerow([name, eps, round(v_const, 1), f"{v_const / FTNT_PRICE - 1:+.0%}", pe,
                         round(v_scen, 1), f"{v_scen / FTNT_PRICE - 1:+.0%}"])

# Console summary
for hurdle in [0.0, 0.10, 0.15]:
    print(f"HUM P/E needed on Base EPS for {hurdle:.0%} total return: {(HUM_PRICE * (1 + hurdle) - HUM_DIV) / hum_base_eps:.2f}x")
print(f"MA rev 2028 ${HUM_MA_REV_2028_B:.1f}B | EPS/100bp {eps_per_100bp:.2f} | Base {hum_base_eps:.2f} (alt {hum_base_eps_alt:.2f}) | Bear bridged {hum_bear_bridged:.2f}")
for pe, eps in implied.items():
    print(f"HUM implied FY28 EPS at {pe:.0f}x: {eps:.2f} ({eps / 42 - 1:+.0%} vs $42)")
for r in rows:
    print(r[0], r[1][:12], r[2], r[3], r[4], f"{r[5]:+.1%}")
