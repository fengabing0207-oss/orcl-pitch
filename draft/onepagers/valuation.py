# -*- coding: utf-8 -*-
"""
Scenario valuation for the four one-pagers (HUM, GILD, CSX, FTNT).

Method (same for all four, so the pages are comparable):
  value at end of 2027 (~12 months) = scenario FY2028 EPS x scenario P/E
  12-month total return = (value + dividends over 12 months) / price - 1
  probability-weighted value uses 25% Bear / 50% Base / 25% Bull

Every number below is a stated assumption with its reason. Prices are the
2026-12-10 close. Consensus figures come from public aggregators and are
marked 'to verify' where stale.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))

PROBS = {"Bear": 0.25, "Base": 0.50, "Bull": 0.25}

STOCKS = [
    {
        "ticker": "HUM",
        "price": 425.25,
        "dividend_12m": 3.54,          # $0.885 quarterly
        "scenarios": {
            # (FY2028 EPS, P/E at end-2027, reason)
            "Bear": (22.0, 11.0, "MA margin stuck ~1.5%: policy cut or Stars bonus mostly reinvested in benefits"),
            "Base": (32.0, 15.0, "MA margin ~2.5% (partial Stars pass-through); 15x = managed-care norm"),
            "Bull": (38.0, 16.0, "company path to >=3% MA margin; ~= public FY28 consensus $37.8"),
        },
    },
    {
        "ticker": "GILD",
        "price": 169.39,
        "dividend_12m": 3.28,          # $0.82 quarterly
        "scenarios": {
            "Bear": (8.5, 13.0, "IRA spillover > $1.5B; Yeztugo stalls; M&A dilutes"),
            "Base": (10.0, 16.0, "FY27 consensus ~$9.6 plus modest FY28 growth (company guides EPS up in 2028)"),
            "Bull": (11.0, 18.0, "prevention franchise compounds; Yeztugo well above $2B"),
        },
    },
    {
        "ticker": "CSX",
        "price": 48.21,
        "dividend_12m": 0.52,          # $0.13 quarterly
        "scenarios": {
            "Bear": (2.00, 16.0, "fuel-surcharge tailwind reverses; volumes flat"),
            "Base": (2.45, 19.0, "FY27 consensus ~$2.25 (+9% into FY28); rail sector ~17-19x"),
            "Bull": (2.80, 22.0, "best-in-class margin reached plus deal optionality"),
        },
    },
    {
        "ticker": "FTNT",
        "price": 171.39,
        "dividend_12m": 0.0,
        "scenarios": {
            "Bear": (3.50, 28.0, "refresh hangover: 2027 low-end cohort, pricing tailwind fades"),
            "Base": (4.10, 35.0, "~7%/yr EPS growth from FY26 guide $3.56; 35x quality security software"),
            "Bull": (4.60, 42.0, "AI data-center / SASE re-accelerate billings"),
        },
    },
]

rows = []
for stock in STOCKS:
    price = stock["price"]
    expected_value = 0.0
    for name in ["Bear", "Base", "Bull"]:
        eps, pe, reason = stock["scenarios"][name]
        value = eps * pe
        total_return = (value + stock["dividend_12m"]) / price - 1
        expected_value += PROBS[name] * value
        rows.append([stock["ticker"], name, eps, pe, round(value, 2), round(total_return, 4), reason])
    ev_return = (expected_value + stock["dividend_12m"]) / price - 1
    bear_value = stock["scenarios"]["Bear"][0] * stock["scenarios"]["Bear"][1]
    bull_value = stock["scenarios"]["Bull"][0] * stock["scenarios"]["Bull"][1]
    upside = bull_value / price - 1
    downside = bear_value / price - 1
    rows.append([stock["ticker"], "Prob-weighted", "", "", round(expected_value, 2), round(ev_return, 4),
                 f"bull {upside:+.0%} / bear {downside:+.0%}"])

out_path = os.path.join(HERE, "valuation_scenarios.csv")
with open(out_path, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["ticker", "scenario", "FY28_EPS", "PE_end2027", "value", "12m_total_return", "reason"])
    for r in rows:
        writer.writerow(r)

for r in rows:
    print(r[0], r[1], r[2], r[3], r[4], f"{r[5]:+.1%}", r[6][:60])
