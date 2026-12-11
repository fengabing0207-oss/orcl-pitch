# -*- coding: utf-8 -*-
"""
Build ORCL_model.xlsx: a formula-driven, pre-earnings (Q2 FY27) model for Oracle.

Design rules (agreed for this pitch):
  * Every hardcoded number lives on the Inputs sheet in blue, with its source.
  * Company guidance, sell-side consensus and OUR forecasts are kept in separate,
    labelled places. Nothing called "market expectation" is our own number.
  * Owner FCF = non-GAAP operating income - SBC + depreciation - cash tax
                - net interest - capex.   (SBC treated as a real cost.)
  * Customer prepayments are cash today but revenue later with no cash, so they
    move net debt but are NOT counted in owner FCF.

Run:  python3 build_model.py   ->  writes ORCL_model.xlsx next to this script.
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ORCL_model.xlsx")

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
FONT = "Arial"
BLUE = Font(name=FONT, color="0000FF")            # hardcoded input
BLACK = Font(name=FONT, color="000000")           # formula
GREEN = Font(name=FONT, color="008000")           # link to another sheet
BOLD = Font(name=FONT, bold=True)
TITLE = Font(name=FONT, bold=True, size=13)
NOTE = Font(name=FONT, italic=True, color="666666", size=9)
WHITE_BOLD = Font(name=FONT, bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
SECTION_FILL = PatternFill("solid", fgColor="D9E1F2")
KEY_FILL = PatternFill("solid", fgColor="FFFF00")
THIN = Side(style="thin", color="999999")

FMT_B = '#,##0.0;(#,##0.0);"-"'          # $ billions, 1 decimal
FMT_PCT = '0.0%;(0.0%);"-"'
FMT_X = '0.0"x";(0.0"x");"-"'
FMT_EPS = '$#,##0.00;($#,##0.00);"-"'
FMT_PX = '$#,##0.00;($#,##0.00);"-"'
FMT_SH = '#,##0.000'

wb = Workbook()


def put(ws, ref, value, font=BLACK, fmt=None, fill=None, bold=False):
    """Write one cell with font/format. Strings starting with '=' are formulas."""
    cell = ws[ref]
    cell.value = value
    cell.font = Font(name=FONT, bold=bold or font.bold, italic=font.italic,
                     color=font.color, size=font.size)
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill = fill
    return cell


def section(ws, row, text, last_col="I"):
    """Shaded section header across A..last_col."""
    for col_letter in "ABCDEFGHIJKL":
        ws[f"{col_letter}{row}"].fill = SECTION_FILL
        if col_letter == last_col:
            break
    put(ws, f"A{row}", text, font=BOLD, fill=SECTION_FILL)


def header_row(ws, row, labels, start_col=1):
    """Dark header row with white bold text."""
    for i, label in enumerate(labels):
        cell = ws.cell(row=row, column=start_col + i, value=label)
        cell.font = WHITE_BOLD
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(horizontal="center")


# Fiscal years: Oracle FY ends May 31. FY27 = Jun-2026 .. May-2027.
YEARS = ["FY26A", "FY27E", "FY28E", "FY29E", "FY30E", "FY31E"]
YCOL = {"FY26A": "C", "FY27E": "D", "FY28E": "E", "FY29E": "F", "FY30E": "G", "FY31E": "H"}
PROJ = ["FY27E", "FY28E", "FY29E", "FY30E", "FY31E"]

# Scenario columns on the Inputs lever table
SCEN = ["Bear", "Base", "Bull", "Mgmt"]
SCOL = {"Bear": "C", "Base": "D", "Bull": "E", "Mgmt": "F"}

# ===========================================================================
# Sheet 1: README
# ===========================================================================
rd = wb.active
rd.title = "README"
rd.column_dimensions["A"].width = 110
readme_lines = [
    ("ORCL pre-earnings model (before Q2 FY27 report on 2026-12-14 after close)", TITLE),
    ("Valuation date: 2026-12-10 close, $96.76 (last completed trading day before this draft).", BLACK),
    ("Status: DRAFT v0 by Claude. To be red-teamed by GPT; see review/ folder in the repo.", BLACK),
    ("", BLACK),
    ("Colour code", BOLD),
    ("Blue text = hardcoded input (source in the column next to it). Black = formula. Green = link to another sheet.", BLACK),
    ("Yellow fill = key judgement call that drives the answer. Change these first when stress-testing.", BLACK),
    ("", BLACK),
    ("Three kinds of numbers, never mixed", BOLD),
    ("1. Company: reported actuals and company guidance/targets (Inputs section A, Expectations sheet column C).", BLACK),
    ("2. Consensus: sell-side averages as shown on Yahoo Finance / Simply Wall St on the dates noted (Expectations column D).", BLACK),
    ("3. Ours: Bear / Base / Bull forecasts (Inputs section C). 'Mgmt' column = company targets run through the same engine, NOT our view.", BLACK),
    ("", BLACK),
    ("Sheets", BOLD),
    ("Inputs - every hardcoded number and every scenario lever.", BLACK),
    ("Model - one identical block per scenario: revenue -> operating income -> EPS -> owner FCF -> net debt.", BLACK),
    ("RPO - how much of each year's revenue the Aug-2026 backlog already covers, using the 10-Q conversion schedule.", BLACK),
    ("Valuation - 12-18 month targets, probability-weighted value, what the price implies, legacy-only floor, sensitivity.", BLACK),
    ("Expectations - company guidance vs consensus vs our Base, side by side.", BLACK),
    ("", BLACK),
    ("Known simplifications (reviewers: attack these)", BOLD),
    ("a. Revenue split into OCI (cloud infrastructure, IaaS) and 'Legacy' (SaaS + license/support + services + hardware).", BLACK),
    ("b. All modelled depreciation is charged to OCI; Legacy margin is an operating margin. Depreciation = opening PP&E x rate.", BLACK),
    ("c. Data-center rent (incl. the $288B of leases not yet commenced) sits inside the OCI EBITDA margin, not modelled line by line.", BLACK),
    ("d. Interest = opening net debt x rate (no circularity). Capitalised interest during construction is ignored.", BLACK),
    ("e. Customer prepayment timing is one shared input row; it moves net debt only, never owner FCF.", BLACK),
    ("f. Non-GAAP EPS here excludes SBC (company definition). Owner FCF subtracts SBC.", BLACK),
]
for i, (text, font) in enumerate(readme_lines, start=1):
    put(rd, f"A{i}", text, font=font)

# ===========================================================================
# Sheet 2: Inputs
# ===========================================================================
inp = wb.create_sheet("Inputs")
inp.column_dimensions["A"].width = 46
for col_letter in "BCDEFG":
    inp.column_dimensions[col_letter].width = 12
inp.column_dimensions["H"].width = 90
put(inp, "A1", "Inputs - every hardcoded number lives here (blue). Units: $ billions unless noted.", font=TITLE)

IN = {}   # key -> absolute cell reference like Inputs!$B$5

# ---- Section A: market & balance sheet facts (single value in column B) ----
r = 3
section(inp, r, "A. Market data and reported facts (company filings / market data)", last_col="H")
r += 1
header_row(inp, r, ["Item", "Value", "", "", "", "", "", "Source / note"])
r += 1
facts = [
    # key, label, value, fmt, source
    ("price", "Share price, 2026-12-10 close ($)", 96.76, FMT_PX,
     "Yahoo Finance / Google Finance quote page, close 12/10/2026 4:00pm ET."),
    ("shares", "Shares outstanding (B)", 3.11, FMT_SH,
     "Google Finance, 12/10/2026 (includes Q1 FY27 ATM 141M sh + Nov-2026 $10B stock at $116)."),
    ("notes_aug", "Notes payable & borrowings, 8/31/2026", 125.3, FMT_B,
     "Q1 FY27 10-Q: $7,625M current + $117,712M non-current."),
    ("notes_nov", "New notes issued Nov-2026", 10.0, FMT_B,
     "Nov-2026 capital raise ~$10B debt + ~$10B equity (Oracle 11/20/2026 statement; press)."),
    ("cash_aug", "Cash & short-term investments, 8/31/2026", 37.077, FMT_B,
     "Q1 FY27 10-Q via CSIMarket (cash 36.369 + current AFS 0.708)."),
    ("equity_nov", "New equity issued Nov-2026", 10.0, FMT_B,
     "~$10B common at $116 (press reports of Nov-2026 raise)."),
    ("oplease", "Operating lease liabilities on balance sheet, 8/31/2026", 34.621, FMT_B,
     "Q1 FY27 10-Q (as reported by r40.io)."),
    ("finlease", "Finance lease liabilities, 8/31/2026", 9.185, FMT_B,
     "Q1 FY27 10-Q (as reported by r40.io)."),
    ("lease_nc", "Lease commitments not yet commenced", 288.0, FMT_B,
     "Q1 FY27 10-Q; start FQ2-27 to FY29, terms 15-19 years. Rent assumed inside OCI EBITDA margin."),
    ("rpo", "Remaining performance obligations (RPO), 8/31/2026", 664.0, FMT_B,
     "Q1 FY27 10-Q."),
    ("rpo_y1", "RPO share recognised months 1-12", 0.13, FMT_PCT, "Q1 FY27 10-Q."),
    ("rpo_y23", "RPO share recognised months 13-36", 0.37, FMT_PCT, "Q1 FY27 10-Q."),
    ("rpo_y45", "RPO share recognised months 37-60", 0.34, FMT_PCT, "Q1 FY27 10-Q; remainder after month 60."),
    ("openai_share", "OpenAI share of RPO (approx.)", 0.48, FMT_PCT,
     "Reuters (Aug-2026): 'almost half of the RPOs' are OpenAI contracts. Not company-disclosed; approximate."),
    ("dps", "Annual dividend per share ($)", 2.00, FMT_EPS, "$0.50 quarterly (Q1 FY27 release)."),
    ("fy26_rev", "FY26 total revenue (reported)", 67.4, FMT_B, "Q4 FY26 release (6/10/2026)."),
    ("fy26_oci", "FY26 cloud infrastructure (IaaS) revenue", 18.1, FMT_B, "Q4 FY26 release."),
    ("fy26_oi", "FY26 non-GAAP operating income", 28.9, FMT_B, "Q4 FY26 release."),
    ("fy26_eps", "FY26 non-GAAP EPS ($)", 7.63, FMT_EPS, "Q4 FY26 release."),
    ("fy26_capex", "FY26 capex", 55.663, FMT_B, "StockAnalysis cash flow statement (from 10-K)."),
    ("fy26_fcf", "FY26 free cash flow (company definition)", -23.7, FMT_B, "Q4 FY26 release."),
    ("fy26_sbc", "FY26 stock-based compensation", 4.811, FMT_B, "StockAnalysis cash flow statement (from 10-K)."),
    ("q1_rev", "Q1 FY27 revenue", 19.3, FMT_B, "Q1 FY27 release (9/10/2026)."),
    ("q1_oci", "Q1 FY27 IaaS revenue (+121% y/y)", 7.4, FMT_B, "Q1 FY27 release."),
    ("q1_ocf", "Q1 FY27 operating cash flow (incl. $11.4B customer prepayment)", 23.1, FMT_B,
     "Q1 FY27 10-Q / Convexity analysis of the prepayment note."),
    ("q1_capex", "Q1 FY27 capex", 28.5, FMT_B, "Q1 FY27 10-Q (call said ~$28B)."),
]
for key, label, value, fmt, source in facts:
    put(inp, f"A{r}", label)
    put(inp, f"B{r}", value, font=BLUE, fmt=fmt)
    put(inp, f"H{r}", source, font=NOTE)
    IN[key] = f"Inputs!$B${r}"
    r += 1

# A few derived market numbers (formulas, black)
derived = [
    ("mcap", "Market cap (B)", f"={IN['price'].replace('Inputs!', '')}*{IN['shares'].replace('Inputs!', '')}", FMT_B,
     "Price x shares."),
    ("net_debt_now", "Net debt pro forma for Nov-2026 raise (B)",
     f"={IN['notes_aug'].replace('Inputs!', '')}+{IN['notes_nov'].replace('Inputs!', '')}"
     f"-{IN['cash_aug'].replace('Inputs!', '')}-{IN['notes_nov'].replace('Inputs!', '')}"
     f"-{IN['equity_nov'].replace('Inputs!', '')}", FMT_B,
     "Notes + new notes - cash - cash raised in Nov. Excludes Q2 operating burn (unknown until 12/14) and leases."),
]
for key, label, formula, fmt, source in derived:
    put(inp, f"A{r}", label)
    put(inp, f"B{r}", formula, fmt=fmt)
    put(inp, f"H{r}", source, font=NOTE)
    IN[key] = f"Inputs!$B${r}"
    r += 1

# ---- Section B: company guidance / targets (kept separate from our forecasts) ----
r += 1
section(inp, r, "B. Company guidance and targets (management's numbers, NOT ours)", last_col="H")
r += 1
header_row(inp, r, ["Item", "Value", "", "", "", "", "", "Source / note"])
r += 1
guidance = [
    ("g_fy27_rev", "FY27 total revenue guide (at least)", 90.0, FMT_B, "Q1 FY27 release; reaffirmed at Investor Day 10/28/2026."),
    ("g_fy27_eps", "FY27 non-GAAP EPS guide ($)", 8.10, FMT_EPS, "Q1 FY27 release; reaffirmed 10/28/2026."),
    ("g_fy27_capex_lo", "FY27 capex guide, low", 90.0, FMT_B, "Q1 FY27 call."),
    ("g_fy27_capex_hi", "FY27 capex guide, high", 95.0, FMT_B, "Q1 FY27 call."),
    ("g_fy27_netcapex", "FY27 net cash capex (net of prepayments), max", 70.0, FMT_B, "Q1 FY27 call."),
    ("g_q2_rev_lo", "Q2 FY27 revenue growth guide, low", 0.30, FMT_PCT, "Q1 FY27 release."),
    ("g_q2_rev_hi", "Q2 FY27 revenue growth guide, high", 0.34, FMT_PCT, "Q1 FY27 release."),
    ("q2_fy26_rev", "Q2 FY26 revenue (base for Q2 guide)", 16.06, FMT_B, "Q2 FY26 results (24/7 Wall St via AOL, 12/10/2025)."),
    ("g_q2_eps_lo", "Q2 FY27 non-GAAP EPS guide, low ($, USD)", 1.85, FMT_EPS, "Q1 FY27 release."),
    ("g_q2_eps_hi", "Q2 FY27 non-GAAP EPS guide, high ($, USD)", 1.93, FMT_EPS, "Q1 FY27 release."),
    ("g_fy29_fcf", "FY29 free cash flow target (at least)", 30.0, FMT_B, "Investor Day 10/28/2026. Company FCF = OCF - capex (SBC not deducted)."),
    ("g_fy30_rev", "FY30 total revenue target (at least)", 225.0, FMT_B, "Investor Day 10/28/2026."),
    ("g_fy30_oci", "FY30 OCI revenue target", 166.0, FMT_B, "Set Oct-2025 (Reuters 10/16/2025); not restated in the 2026 Investor Day release."),
    ("g_fy30_om", "FY30 non-GAAP operating margin target (at least)", 0.40, FMT_PCT, "Investor Day 10/28/2026."),
    ("g_fy30_eps", "FY30 non-GAAP EPS target (at least, $)", 21.0, FMT_EPS, "Investor Day 10/28/2026."),
    ("g_raise_cap", "Additional capital raises FY27-FY30 cap", 20.0, FMT_B, "Investor Day: $10B equity + $10B gross debt; done in Nov-2026."),
    ("g_lev_fy29", "Net debt / adj. EBITDA target FY29 (below)", 3.5, FMT_X, "Investor Day 10/28/2026."),
]
for key, label, value, fmt, source in guidance:
    put(inp, f"A{r}", label)
    put(inp, f"B{r}", value, font=BLUE, fmt=fmt)
    put(inp, f"H{r}", source, font=NOTE)
    IN[key] = f"Inputs!$B${r}"
    r += 1

# ---- Section B2: common modelling assumptions (ours, same in every scenario) ----
r += 1
section(inp, r, "B2. Common modelling assumptions (ours; same in all scenarios)", last_col="H")
r += 1
header_row(inp, r, ["Assumption", "Value", "", "", "", "", "", "Why"])
r += 1
common = [
    ("tax", "Non-GAAP tax rate", 0.19, FMT_PCT, "Approx. Oracle non-GAAP effective rate."),
    ("int_rate", "Interest rate on net debt", 0.055, FMT_PCT, "Bonds yielding 7-8% (Reuters Aug-2026) on new issues; blended book coupon lower."),
    ("dep_rate", "Depreciation = opening PP&E x rate", 0.10, FMT_PCT,
     "Blend of 6-yr GPUs, 30-yr buildings and undepreciated construction-in-progress. Key uncertainty."),
    ("ppe_fy26", "PP&E net, 5/31/2026 (FY26 10-K)", 99.957, FMT_B,
     "FY26 10-K: net PP&E $99.957B, of which construction in progress $39.973B (not yet depreciated) and ~$7.5B finance-lease ROU. "
     "Depreciation = opening PP&E x rate therefore OVERSTATES FY27 D&A base composition; bridge not yet built (open item). "
     "Replaced the earlier $127.6B estimate after GPT review (issue #1); verified via SEC XBRL."),
    ("nd_fy26", "Net debt, 5/31/2026 (FY26 10-K, ex-leases)", 97.647, FMT_B,
     "Notes current $7.199B + non-current $122.342B - cash $31.289B - marketable securities $0.605B (FY26 10-K). "
     "Simple reported-borrowings definition, not the rating-agency definition. Replaced earlier $101.7B estimate."),
    ("sbc_g", "SBC growth per year", 0.05, FMT_PCT, "FY24-FY26 SBC 4.0 -> 4.8."),
    ("dil", "Net share dilution per year (no buybacks)", 0.01, FMT_PCT, "Buybacks effectively paused while capex peaks."),
    ("sh_fy27", "FY27 average diluted shares (B)", 3.08, FMT_SH, "~2.91B FY26 + 141M ATM (Q1) + ~86M Nov-2026 (part-year)."),
    ("eq_fy27", "Equity issued FY27 ($B)", 29.9, FMT_B, "$19.9B net ATM (Q1) + ~$10B Nov-2026."),
    ("disc", "Cost of equity for reverse-engineering", 0.10, FMT_PCT, "Beta ~1.8 (Google Finance); 10% is if anything generous."),
    ("exit_pe", "Exit P/E used to read what the price implies", 15.0, FMT_X, "Mid-point of 10x bear and ~20x software average."),
    ("yrs_fy30", "Years from 12/10/2026 to FY30 report (~Jun-2030)", 3.5, '0.00', "Calendar arithmetic."),
    ("yrs_tgt", "Years from 12/10/2026 to target date (end FY28, 5/31/2028)", 1.47, '0.00', "Calendar arithmetic; inside the 12-18 month window."),
    ("legacy_pe", "P/E for legacy-only floor", 14.0, FMT_X, "Mature software with low growth; below software average."),
]
for key, label, value, fmt, why in common:
    put(inp, f"A{r}", label)
    put(inp, f"B{r}", value, font=BLUE, fmt=fmt)
    put(inp, f"H{r}", why, font=NOTE)
    IN[key] = f"Inputs!$B${r}"
    r += 1

# Customer prepayment cash flows by year (shared row, sums to zero over the period)
put(inp, f"A{r}", "Customer prepayment cash in (+) / unwind (-), by year")
prepay = {"FY27E": 22.5, "FY28E": 10.0, "FY29E": -10.0, "FY30E": -12.0, "FY31E": -10.5}
put(inp, f"H{r}", "FY27 = gross capex mid 92.5 - net cash capex 70 (company). Later unwind is our assumption; nets to zero.", font=NOTE)
PREPAY_ROW = r
# Put the five years in columns B..F of this row
prepay_cols = {"FY27E": "B", "FY28E": "C", "FY29E": "D", "FY30E": "E", "FY31E": "F"}
for y in PROJ:
    put(inp, f"{prepay_cols[y]}{r}", prepay[y], font=BLUE, fmt=FMT_B)
r += 1
put(inp, f"A{r}", "  check: sum of prepayment flows (should be 0)")
put(inp, f"B{r}", f"=SUM(B{PREPAY_ROW}:F{PREPAY_ROW})", fmt=FMT_B)
r += 1

# ---- Section C: scenario levers ----
r += 1
section(inp, r, "C. Scenario levers (OURS for Bear/Base/Bull; 'Mgmt' = company targets through the same engine)", last_col="H")
r += 1
header_row(inp, r, ["Lever", "Unit", "Bear", "Base", "Bull", "Mgmt", "", "Rationale"])
r += 1

LEV = {}   # (lever_key, scenario) -> absolute ref ; for year levers key = f"{name}_{year}"

# Year-by-year levers: values per scenario for FY27..FY31
year_levers = [
    ("oci_rev", "OCI revenue", FMT_B, {
        "Bear": [38.5, 58.0, 72.0, 80.0, 85.0],
        "Base": [39.5, 70.0, 98.0, 118.0, 132.0],
        "Bull": [40.5, 80.0, 118.0, 150.0, 168.0],
        "Mgmt": [39.5, 84.0, 131.0, 166.0, 180.0],
    }, "FY27 ~ total guide minus Legacy. Mgmt FY28-29 = Oct-2025 path (73/114) scaled to FY30 166 (our interpolation). "
       "Bear: OpenAI shortfall + power/permit delays."),
    ("oci_m", "OCI EBITDA margin (after rent, before depreciation)", FMT_PCT, {
        "Bear": [0.55, 0.46, 0.40, 0.38, 0.38],
        "Base": [0.565, 0.51, 0.48, 0.47, 0.47],
        "Bull": [0.55, 0.54, 0.53, 0.53, 0.53],
        "Mgmt": [0.55, 0.55, 0.55, 0.55, 0.55],
    }, "FY27 calibrated to $8.10 EPS guide. Mgmt FY30 40% total OM implies ~55% OCI EBITDA margin. "
       "Bear: fixed rent on $288B leases with under-used capacity."),
    ("capex", "Capex (gross, incl. prepaid GPUs)", FMT_B, {
        "Bear": [92.5, 105.0, 70.0, 45.0, 40.0],
        "Base": [92.5, 100.0, 65.0, 55.0, 55.0],
        "Bull": [92.5, 95.0, 55.0, 50.0, 50.0],
        "Mgmt": [92.5, 95.0, 50.0, 45.0, 45.0],
    }, "FY27 mid of $90-95B guide. Company: peak FY27-28, step-down FY29. Bear: overruns then cuts."),
]
for name, label, fmt, vals, why in year_levers:
    for idx, y in enumerate(PROJ):
        put(inp, f"A{r}", f"{label} {y}")
        put(inp, f"B{r}", "$B" if fmt == FMT_B else "%")
        for s in SCEN:
            cell = put(inp, f"{SCOL[s]}{r}", vals[s][idx], font=BLUE, fmt=fmt)
            # Key judgement cells get yellow fill
            if name in ("oci_rev", "oci_m") and y in ("FY29E", "FY30E") and s != "Mgmt":
                cell.fill = KEY_FILL
            LEV[(f"{name}_{y}", s)] = f"Inputs!${SCOL[s]}${r}"
        if idx == 0:
            put(inp, f"H{r}", why, font=NOTE)
        r += 1

single_levers = [
    ("leg_g", "Legacy revenue growth per year", "%", FMT_PCT,
     {"Bear": 0.01, "Base": 0.03, "Bull": 0.04, "Mgmt": 0.05},
     "Legacy = SaaS (+10%) + license/support (-1 to -3%) + services + hardware. FY26 base 49.3. Mgmt: 225-166=59 in FY30."),
    ("leg_m", "Legacy operating margin", "%", FMT_PCT,
     {"Bear": 0.50, "Base": 0.53, "Bull": 0.53, "Mgmt": 0.53},
     "FY26: non-GAAP OM 42.9% overall with low-margin OCI => legacy ~50-55%."),
    ("eq_extra", "Extra equity raised in FY28 ($B)", "$B", FMT_B,
     {"Bear": 20.0, "Base": 0.0, "Bull": 0.0, "Mgmt": 0.0},
     "Bear: the $20B raise cap breaks (leverage > S&P 4.5x trigger)."),
    ("eq_px", "Issue price for extra equity ($)", "$", FMT_PX,
     {"Bear": 70.0, "Base": 96.76, "Bull": 96.76, "Mgmt": 96.76},
     "Bear raise done at a discount to today."),
    ("tgt_pe", "Target P/E on FY29E EPS at end-FY28", "x", FMT_X,
     {"Bear": 9.0, "Base": 14.0, "Bull": 18.0, "Mgmt": 18.0},
     "Today: 8.7x consensus FY28 EPS. Software average ~19.5x (Barchart). Bear stays distressed."),
    ("fcf_yld", "Owner FCF yield for cash cross-check", "%", FMT_PCT,
     {"Bear": 0.08, "Base": 0.06, "Bull": 0.05, "Mgmt": 0.05},
     "Applied to FY31E steady-state owner FCF (capex set equal to depreciation)."),
    ("prob", "Probability weight", "%", FMT_PCT,
     {"Bear": 0.35, "Base": 0.45, "Bull": 0.20, "Mgmt": 0.0},
     "Ours. Mgmt case gets zero weight: it is the company's target, not a forecast."),
]
for name, label, unit, fmt, vals, why in single_levers:
    put(inp, f"A{r}", label)
    put(inp, f"B{r}", unit)
    for s in SCEN:
        cell = put(inp, f"{SCOL[s]}{r}", vals[s], font=BLUE, fmt=fmt)
        if name in ("tgt_pe", "prob") and s != "Mgmt":
            cell.fill = KEY_FILL
        LEV[(name, s)] = f"Inputs!${SCOL[s]}${r}"
    put(inp, f"H{r}", why, font=NOTE)
    r += 1
put(inp, f"A{r}", "  check: probabilities sum to 100%")
put(inp, f"C{r}", f"=SUM(C{r-1}:F{r-1})", fmt=FMT_PCT)
PROB_CHECK = f"Inputs!$C${r}"
r += 1

# ===========================================================================
# Sheet 3: Model (one identical block per scenario)
# ===========================================================================
md = wb.create_sheet("Model")
md.column_dimensions["A"].width = 48
md.column_dimensions["B"].width = 8
for y in YEARS:
    md.column_dimensions[YCOL[y]].width = 11
md.column_dimensions["I"].width = 60
put(md, "A1", "Model - $ billions except per-share. FY ends May 31. One block per scenario, identical formulas.", font=TITLE)

# Row layout inside each block (offsets from the block start)
LINES = [
    "header",
    "oci_rev", "leg_rev", "tot_rev", "tot_g",
    "oci_ebitda", "leg_oi", "dep", "oi", "om",
    "interest", "pretax", "tax", "ni", "shares", "eps", "eps_g",
    "sbc", "capex", "ofcf", "ofcf_ps", "co_fcf",
    "prepay", "div", "eq", "cash_chg",
    "ppe_b", "ppe_e", "nd_b", "nd_e", "ebitda", "lev",
    "blank",
]
LABELS = {
    "oci_rev": "OCI (IaaS) revenue",
    "leg_rev": "Legacy revenue (SaaS, license/support, services, hardware)",
    "tot_rev": "Total revenue",
    "tot_g": "  growth y/y",
    "oci_ebitda": "OCI EBITDA (after data-center rent)",
    "leg_oi": "Legacy operating income",
    "dep": "Less: depreciation (opening PP&E x rate)",
    "oi": "Non-GAAP operating income",
    "om": "  operating margin",
    "interest": "Less: net interest (opening net debt x rate)",
    "pretax": "Pre-tax income",
    "tax": "Less: tax",
    "ni": "Non-GAAP net income",
    "shares": "Diluted shares (B)",
    "eps": "Non-GAAP EPS ($)",
    "eps_g": "  EPS growth y/y",
    "sbc": "Stock-based compensation",
    "capex": "Capex (gross)",
    "ofcf": "OWNER FCF (OI - SBC + dep - tax - interest - capex)",
    "ofcf_ps": "Owner FCF per share ($)",
    "co_fcf": "Memo: company-style FCF (owner FCF + SBC + prepayments)",
    "prepay": "Customer prepayment in / (unwind)",
    "div": "Dividends paid",
    "eq": "Equity issued",
    "cash_chg": "Change in net cash (owner FCF + SBC + prepay - div + equity)",
    "ppe_b": "PP&E, opening",
    "ppe_e": "PP&E, closing (opening + capex - depreciation)",
    "nd_b": "Net debt, opening (ex-leases)",
    "nd_e": "Net debt, closing",
    "ebitda": "EBITDA (OI + depreciation)",
    "lev": "Net debt / EBITDA (ex-leases)",
}
FMTS = {
    "tot_g": FMT_PCT, "om": FMT_PCT, "eps_g": FMT_PCT, "lev": FMT_X,
    "eps": FMT_EPS, "ofcf_ps": FMT_EPS, "shares": FMT_SH,
}
BOLD_LINES = {"tot_rev", "oi", "eps", "ofcf", "nd_e"}

ROW = {}   # (scenario, line) -> row number on Model sheet

start = 3
for s in SCEN:
    # Assign row numbers for this block
    for offset, line in enumerate(LINES):
        ROW[(s, line)] = start + offset
    start += len(LINES)

prepay_col_for = {"FY27E": "B", "FY28E": "C", "FY29E": "D", "FY30E": "E", "FY31E": "F"}


def ref(s, line, y):
    """Cell address on Model sheet for scenario s, line, year y."""
    return f"{YCOL[y]}{ROW[(s, line)]}"


for s in SCEN:
    hr = ROW[(s, "header")]
    title = f"{s.upper()} CASE" if s != "Mgmt" else "MGMT CASE (company targets through our engine - not our view)"
    header_row(md, hr, [title, ""] + YEARS + ["Notes"])
    md[f"A{hr}"].alignment = Alignment(horizontal="left")

    # Labels and formats
    for line in LINES:
        if line in ("header", "blank"):
            continue
        rr = ROW[(s, line)]
        put(md, f"A{rr}", LABELS[line], font=BOLD if line in BOLD_LINES else BLACK)

    # ---- FY26 actual column (links to Inputs, green) ----
    c = "C"
    put(md, f"{c}{ROW[(s,'oci_rev')]}", f"={IN['fy26_oci']}", font=GREEN, fmt=FMT_B)
    put(md, f"{c}{ROW[(s,'tot_rev')]}", f"={IN['fy26_rev']}", font=GREEN, fmt=FMT_B)
    put(md, f"{c}{ROW[(s,'leg_rev')]}", f"={c}{ROW[(s,'tot_rev')]}-{c}{ROW[(s,'oci_rev')]}", fmt=FMT_B)
    put(md, f"{c}{ROW[(s,'oi')]}", f"={IN['fy26_oi']}", font=GREEN, fmt=FMT_B)
    put(md, f"{c}{ROW[(s,'om')]}", f"={c}{ROW[(s,'oi')]}/{c}{ROW[(s,'tot_rev')]}", fmt=FMT_PCT)
    put(md, f"{c}{ROW[(s,'eps')]}", f"={IN['fy26_eps']}", font=GREEN, fmt=FMT_EPS)
    put(md, f"{c}{ROW[(s,'sbc')]}", f"={IN['fy26_sbc']}", font=GREEN, fmt=FMT_B)
    put(md, f"{c}{ROW[(s,'capex')]}", f"={IN['fy26_capex']}", font=GREEN, fmt=FMT_B)
    put(md, f"{c}{ROW[(s,'co_fcf')]}", f"={IN['fy26_fcf']}", font=GREEN, fmt=FMT_B)
    put(md, f"{c}{ROW[(s,'ppe_e')]}", f"={IN['ppe_fy26']}", font=GREEN, fmt=FMT_B)
    put(md, f"{c}{ROW[(s,'nd_e')]}", f"={IN['nd_fy26']}", font=GREEN, fmt=FMT_B)

    # ---- Projection columns ----
    for i, y in enumerate(PROJ):
        col = YCOL[y]
        prev = YEARS[YEARS.index(y) - 1]
        pc = YCOL[prev]

        def R(line):
            return f"{col}{ROW[(s, line)]}"

        def P(line):
            return f"{pc}{ROW[(s, line)]}"

        put(md, R("oci_rev"), f"={LEV[(f'oci_rev_{y}', s)]}", font=GREEN, fmt=FMT_B)
        put(md, R("leg_rev"), f"={P('leg_rev')}*(1+{LEV[('leg_g', s)]})", fmt=FMT_B)
        put(md, R("tot_rev"), f"={R('oci_rev')}+{R('leg_rev')}", fmt=FMT_B)
        put(md, R("tot_g"), f"={R('tot_rev')}/{P('tot_rev')}-1", fmt=FMT_PCT)
        put(md, R("oci_ebitda"), f"={R('oci_rev')}*{LEV[(f'oci_m_{y}', s)]}", fmt=FMT_B)
        put(md, R("leg_oi"), f"={R('leg_rev')}*{LEV[('leg_m', s)]}", fmt=FMT_B)
        put(md, R("ppe_b"), f"={P('ppe_e')}", fmt=FMT_B)
        put(md, R("dep"), f"={R('ppe_b')}*{IN['dep_rate']}", fmt=FMT_B)
        put(md, R("oi"), f"={R('oci_ebitda')}+{R('leg_oi')}-{R('dep')}", fmt=FMT_B)
        put(md, R("om"), f"={R('oi')}/{R('tot_rev')}", fmt=FMT_PCT)
        put(md, R("nd_b"), f"={P('nd_e')}", fmt=FMT_B)
        put(md, R("interest"), f"=MAX(0,{R('nd_b')})*{IN['int_rate']}", fmt=FMT_B)
        put(md, R("pretax"), f"={R('oi')}-{R('interest')}", fmt=FMT_B)
        put(md, R("tax"), f"=MAX(0,{R('pretax')})*{IN['tax']}", fmt=FMT_B)
        put(md, R("ni"), f"={R('pretax')}-{R('tax')}", fmt=FMT_B)

        # Shares: FY27 = input average; FY28 = shares outstanding grown + extra equity; later = grown
        if y == "FY27E":
            put(md, R("shares"), f"={IN['sh_fy27']}", font=GREEN, fmt=FMT_SH)
        elif y == "FY28E":
            put(md, R("shares"),
                f"={IN['shares']}*(1+{IN['dil']})+{LEV[('eq_extra', s)]}/{LEV[('eq_px', s)]}", fmt=FMT_SH)
        else:
            put(md, R("shares"), f"={P('shares')}*(1+{IN['dil']})", fmt=FMT_SH)

        put(md, R("eps"), f"={R('ni')}/{R('shares')}", fmt=FMT_EPS)
        put(md, R("eps_g"), f"={R('eps')}/{P('eps')}-1", fmt=FMT_PCT)
        put(md, R("sbc"), f"={P('sbc')}*(1+{IN['sbc_g']})", fmt=FMT_B)
        put(md, R("capex"), f"={LEV[(f'capex_{y}', s)]}", font=GREEN, fmt=FMT_B)
        put(md, R("ofcf"),
            f"={R('oi')}-{R('sbc')}+{R('dep')}-{R('tax')}-{R('interest')}-{R('capex')}", fmt=FMT_B)
        put(md, R("ofcf_ps"), f"={R('ofcf')}/{R('shares')}", fmt=FMT_EPS)
        put(md, R("prepay"), f"=Inputs!${prepay_col_for[y]}${PREPAY_ROW}", font=GREEN, fmt=FMT_B)
        put(md, R("co_fcf"), f"={R('ofcf')}+{R('sbc')}+{R('prepay')}", fmt=FMT_B)
        put(md, R("div"), f"={R('shares')}*{IN['dps']}", fmt=FMT_B)
        if y == "FY27E":
            put(md, R("eq"), f"={IN['eq_fy27']}", font=GREEN, fmt=FMT_B)
        elif y == "FY28E":
            put(md, R("eq"), f"={LEV[('eq_extra', s)]}", font=GREEN, fmt=FMT_B)
        else:
            put(md, R("eq"), 0, font=BLUE, fmt=FMT_B)
        put(md, R("cash_chg"),
            f"={R('ofcf')}+{R('sbc')}+{R('prepay')}-{R('div')}+{R('eq')}", fmt=FMT_B)
        put(md, R("ppe_e"), f"={R('ppe_b')}+{R('capex')}-{R('dep')}", fmt=FMT_B)
        put(md, R("nd_e"), f"={R('nd_b')}-{R('cash_chg')}", fmt=FMT_B)
        put(md, R("ebitda"), f"={R('oi')}+{R('dep')}", fmt=FMT_B)
        put(md, R("lev"), f"=IF({R('ebitda')}>0,{R('nd_e')}/{R('ebitda')},0)", fmt=FMT_X)

    # Notes column
    put(md, f"I{ROW[(s,'eps')]}", "FY27 check vs company guide $8.10 is on the Valuation sheet.", font=NOTE)
    put(md, f"I{ROW[(s,'co_fcf')]}", "Comparable to the company's FY29 '$30B+' FCF target (company does not deduct SBC).", font=NOTE)
    put(md, f"I{ROW[(s,'lev')]}", "Excludes leases. S&P said it could downgrade if leverage stays > 4.5x (Reuters, Aug-2026).", font=NOTE)

# ===========================================================================
# Sheet 4: RPO coverage
# ===========================================================================
rp = wb.create_sheet("RPO")
rp.column_dimensions["A"].width = 62
for col_letter in "BCDEFG":
    rp.column_dimensions[col_letter].width = 12
rp.column_dimensions["H"].width = 60
put(rp, "A1", "How much of future revenue the Aug-2026 backlog already covers ($B per year)", font=TITLE)
put(rp, "A2", "Columns are ROLLING 12-month windows starting 2026-09-01 (10-Q schedule), NOT fiscal years: "
             "window 1 = Sep-26..Aug-27 = FY27 Q2-Q4 + FY28 Q1. Rows below compare them with the NEAREST fiscal year only "
             "as a rough indication; RPO converts to revenue, not necessarily to cash in the same period.", font=NOTE)
header_row(rp, 4, ["Item", "Sep26-Aug27", "Sep27-Aug28", "Sep28-Aug29", "Sep29-Aug30", "Sep30-Aug31", "", "Note"])
RP_COL = {"FY27E": "B", "FY28E": "C", "FY29E": "D", "FY30E": "E", "FY31E": "F"}
# Row 5: revenue per year from existing RPO (even spread inside each bucket)
put(rp, "A5", "Revenue per year from Aug-2026 RPO (even spread inside 10-Q buckets)", font=BOLD)
put(rp, "B5", f"={IN['rpo']}*{IN['rpo_y1']}", fmt=FMT_B)
put(rp, "C5", f"={IN['rpo']}*{IN['rpo_y23']}/2", fmt=FMT_B)
put(rp, "D5", f"={IN['rpo']}*{IN['rpo_y23']}/2", fmt=FMT_B)
put(rp, "E5", f"={IN['rpo']}*{IN['rpo_y45']}/2", fmt=FMT_B)
put(rp, "F5", f"={IN['rpo']}*{IN['rpo_y45']}/2", fmt=FMT_B)
put(rp, "H5", "RPO includes SaaS/support contracts too, so this covers more than OCI.", font=NOTE)
put(rp, "A6", "  of which OpenAI (approx. share of RPO)")
for y in PROJ:
    put(rp, f"{RP_COL[y]}6", f"={RP_COL[y]}5*{IN['openai_share']}", fmt=FMT_B)
put(rp, "H6", "Assumes OpenAI's share is spread like the rest of the book. Not disclosed.", font=NOTE)

rrow = 8
RPO_GAP_ROW = {}
for s in SCEN:
    put(rp, f"A{rrow}", f"{s}: total revenue, nearest fiscal year (Model) - rough match only", font=BOLD)
    for y in PROJ:
        put(rp, f"{RP_COL[y]}{rrow}", f"=Model!{YCOL[y]}{ROW[(s,'tot_rev')]}", font=GREEN, fmt=FMT_B)
    put(rp, f"A{rrow+1}", f"{s}: revenue NOT covered by Aug-2026 RPO")
    for y in PROJ:
        put(rp, f"{RP_COL[y]}{rrow+1}", f"={RP_COL[y]}{rrow}-{RP_COL[y]}5", fmt=FMT_B)
    put(rp, f"A{rrow+2}", f"{s}: share of revenue already contracted")
    for y in PROJ:
        put(rp, f"{RP_COL[y]}{rrow+2}", f"={RP_COL[y]}5/{RP_COL[y]}{rrow}", fmt=FMT_PCT)
    RPO_GAP_ROW[s] = rrow + 1
    rrow += 4
put(rp, f"A{rrow}", "Reading: the gap must come from new bookings, usage-based revenue or license sales not in RPO.", font=NOTE)

# ===========================================================================
# Sheet 5: Valuation
# ===========================================================================
va = wb.create_sheet("Valuation")
va.column_dimensions["A"].width = 60
for col_letter in "BCDEFG":
    va.column_dimensions[col_letter].width = 13
va.column_dimensions["H"].width = 70
put(va, "A1", "Valuation - price $96.76 at 2026-12-10 close; horizon = end FY28 (5/31/2028), ~17.6 months", font=TITLE)

PRICE = IN["price"]
VCOL = {"Bear": "C", "Base": "D", "Bull": "E", "Mgmt": "F"}
V = {}

va_r = 3
section(va, va_r, "1. Scenario targets (FY29E EPS x target P/E at end-FY28) + dividends", last_col="H")
va_r += 1
header_row(va, va_r, ["Metric", "", "Bear", "Base", "Bull", "Mgmt", "", "Note"])
va_r += 1
val_lines = [
    ("eps29", "FY29E non-GAAP EPS ($)", lambda s: f"=Model!F{ROW[(s,'eps')]}", FMT_EPS, GREEN, ""),
    ("pe", "Target P/E", lambda s: f"={LEV[('tgt_pe', s)]}", FMT_X, GREEN, "Inputs section C."),
    ("tp", "Target price at end-FY28 ($)", lambda s: f"={{c}}{{eps29}}*{{c}}{{pe}}", FMT_PX, BLACK, ""),
    ("divs", "Dividends received to target date ($)", lambda s: f"={IN['dps']}*{IN['yrs_tgt']}", FMT_PX, BLACK, ""),
    ("ret", "Total return vs $96.76", lambda s: f"=({{c}}{{tp}}+{{c}}{{divs}})/{PRICE}-1", FMT_PCT, BLACK, ""),
    ("prob", "Probability", lambda s: f"={LEV[('prob', s)]}", FMT_PCT, GREEN, ""),
    ("ofps29", "FY29E owner FCF per share ($)", lambda s: f"=Model!F{ROW[(s,'ofcf_ps')]}", FMT_EPS, GREEN,
     "If this is far below EPS, the EPS multiple flatters the stock."),
    ("ofy", "FY29E owner FCF yield at target price", lambda s: f"=IF({{c}}{{tp}}>0,{{c}}{{ofps29}}/{{c}}{{tp}},0)", FMT_PCT, BLACK, ""),
    ("lev29", "FY29E net debt / EBITDA (ex-leases)", lambda s: f"=Model!F{ROW[(s,'lev')]}", FMT_X, GREEN,
     "Company target: below 3.5x in FY29 (adj. EBITDA; definition may differ)."),
    ("cofcf29", "FY29E company-style FCF ($B)", lambda s: f"=Model!F{ROW[(s,'co_fcf')]}", FMT_B, GREEN,
     "Company target: at least $30B."),
    ("pe_now", "Today's P/E on this scenario's FY29E EPS", lambda s: f"=IF({{c}}{{eps29}}>0,{PRICE}/{{c}}{{eps29}},0)", FMT_X, BLACK,
     "Compare with target P/E: the gap is the re-rating the target needs."),
    ("ss_fcf", "FY31E steady-state owner FCF per share ($): capex = depreciation",
     lambda s: f"=(Model!H{ROW[(s,'ofcf')]}+Model!H{ROW[(s,'capex')]}-Model!H{ROW[(s,'dep')]})/Model!H{ROW[(s,'shares')]}",
     FMT_EPS, GREEN, "Removes growth capex. Depreciation as a proxy for maintenance capex is generous for 6-year GPUs."),
    ("fcf_val", "Cash cross-check value at end-FY28 ($)",
     lambda s: f"={{c}}{{ss_fcf}}/{LEV[('fcf_yld', s)]}/(1+{IN['disc']})^3", FMT_PX, BLACK,
     "FY31E steady-state FCF / yield, discounted 3 years to end-FY28. Ignores dividends in between."),
    ("eps27", "FY27E EPS (calibration check vs $8.10 guide)", lambda s: f"=Model!D{ROW[(s,'eps')]}", FMT_EPS, GREEN, ""),
    ("eps30", "FY30E EPS (vs $21 company target)", lambda s: f"=Model!G{ROW[(s,'eps')]}", FMT_EPS, GREEN, ""),
]
for key, label, fn, fmt, font, note in val_lines:
    V[key] = va_r
    va_r += 1
for key, label, fn, fmt, font, note in val_lines:
    rr = V[key]
    put(va, f"A{rr}", label, font=BOLD if key in ("tp", "ret") else BLACK)
    for s in SCEN:
        c = VCOL[s]
        formula = fn(s)
        # Fill the {c} and row placeholders for in-sheet references
        formula = formula.replace("{c}", c)
        for k2, r2 in V.items():
            formula = formula.replace("{" + k2 + "}", str(r2))
        put(va, f"{c}{rr}", formula, font=font, fmt=fmt)
    put(va, f"H{rr}", note, font=NOTE)

# Probability-weighted value (Bear/Base/Bull only; Mgmt has 0 weight anyway)
va_r += 1
EV_ROW = va_r
put(va, f"A{va_r}", "Probability-weighted target incl. dividends ($)", font=BOLD)
put(va, f"C{va_r}",
    f"=SUMPRODUCT(C{V['tp']}:F{V['tp']},C{V['prob']}:F{V['prob']})"
    f"+SUMPRODUCT(C{V['divs']}:F{V['divs']},C{V['prob']}:F{V['prob']})", fmt=FMT_PX, fill=KEY_FILL)
va_r += 1
put(va, f"A{va_r}", "Expected return vs $96.76", font=BOLD)
put(va, f"C{va_r}", f"=C{EV_ROW}/{PRICE}-1", fmt=FMT_PCT, fill=KEY_FILL)
EXP_RET_ROW = va_r
va_r += 1
put(va, f"A{va_r}", "Probability-weighted CASH cross-check value ($)", font=BOLD)
put(va, f"C{va_r}", f"=SUMPRODUCT(C{V['fcf_val']}:F{V['fcf_val']},C{V['prob']}:F{V['prob']})", fmt=FMT_PX)
put(va, f"H{va_r}", "If far below the EPS-based value, the long case leans on multiples, not cash.", font=NOTE)
va_r += 1
put(va, f"A{va_r}", "Upside (Bull) / downside (Bear) ratio")
put(va, f"C{va_r}", f"=IF(C{V['ret']}<0,E{V['ret']}/-C{V['ret']},0)", fmt=FMT_X)
put(va, f"H{va_r}", "Bull return divided by Bear loss.", font=NOTE)
va_r += 1
put(va, f"A{va_r}", "check: probabilities sum to 100%")
put(va, f"C{va_r}", f"={PROB_CHECK}", font=GREEN, fmt=FMT_PCT)

# ---- 2. What the price implies ----
va_r += 2
section(va, va_r, "2. What $96.76 implies", last_col="H")
va_r += 1
put(va, f"A{va_r}", "FY30 EPS needed to justify today's price (cost of equity, exit P/E)")
put(va, f"C{va_r}", f"={PRICE}*(1+{IN['disc']})^{IN['yrs_fy30']}/{IN['exit_pe']}", fmt=FMT_EPS)
IMPL_EPS = va_r
put(va, f"H{va_r}", "Price grown at cost of equity to FY30, divided by exit P/E. Ignores dividends (conservative).", font=NOTE)
va_r += 1
put(va, f"A{va_r}", "  as % of company FY30 EPS target ($21+)")
put(va, f"C{va_r}", f"=C{IMPL_EPS}/{IN['g_fy30_eps']}", fmt=FMT_PCT)
va_r += 1
put(va, f"A{va_r}", "  as % of company FY27 EPS guide ($8.10) - i.e. growth priced from FY27 to FY30")
put(va, f"C{va_r}", f"=C{IMPL_EPS}/{IN['g_fy27_eps']}-1", fmt=FMT_PCT)
va_r += 1
put(va, f"A{va_r}", "P/E on company FY27 guide")
put(va, f"C{va_r}", f"={PRICE}/{IN['g_fy27_eps']}", fmt=FMT_X)
va_r += 1
put(va, f"A{va_r}", "P/E on company FY30 target")
put(va, f"C{va_r}", f"={PRICE}/{IN['g_fy30_eps']}", fmt=FMT_X)
va_r += 1
put(va, f"A{va_r}", "Market cap / company FY29 FCF target")
put(va, f"C{va_r}", f"={IN['mcap']}/{IN['g_fy29_fcf']}", fmt=FMT_X)
va_r += 1

# ---- 3. Legacy-only floor ----
va_r += 1
section(va, va_r, "3. Legacy-only floor: value Legacy, charge ALL net debt to it, give OCI zero", last_col="H")
va_r += 1
header_row(va, va_r, ["Metric", "", "Bear", "Base", "Bull", "", "", "Note"])
va_r += 1
FL = {}
floor_lines = [
    ("leg_oi28", "FY28E legacy operating income", lambda s: f"=Model!E{ROW[(s,'leg_oi')]}", FMT_B, GREEN),
    ("leg_val", "Legacy value = OI x (1 - tax) x legacy P/E", lambda s: f"={{c}}{{leg_oi28}}*(1-{IN['tax']})*{IN['legacy_pe']}", FMT_B, BLACK),
    ("nd28", "Less: FY28E closing net debt (ex-leases)", lambda s: f"=Model!E{ROW[(s,'nd_e')]}", FMT_B, GREEN),
    ("floor_eq", "Equity value if OCI = 0", lambda s: f"={{c}}{{leg_val}}-{{c}}{{nd28}}", FMT_B, BLACK),
    ("floor_ps", "Per share ($)", lambda s: f"={{c}}{{floor_eq}}/Model!E{ROW[(s,'shares')]}", FMT_PX, BLACK),
    ("oci_implied", "Value the market gives OCI today = market cap - floor equity", lambda s: f"={IN['mcap']}-{{c}}{{floor_eq}}", FMT_B, BLACK),
    ("oci_ppe", "vs FY28E opening PP&E (capital sunk, mostly OCI)", lambda s: f"=Model!E{ROW[(s,'ppe_b')]}", FMT_B, GREEN),
]
for key, *_ in floor_lines:
    FL[key] = va_r
    va_r += 1
for key, label, fn, fmt, font in floor_lines:
    rr = FL[key]
    put(va, f"A{rr}", label, font=BOLD if key in ("floor_ps", "oci_implied") else BLACK)
    for s in ("Bear", "Base", "Bull"):
        c = VCOL[s]
        formula = fn(s).replace("{c}", c)
        for k2, r2 in FL.items():
            formula = formula.replace("{" + k2 + "}", str(r2))
        put(va, f"{c}{rr}", formula, font=font, fmt=fmt)
put(va, f"H{FL['floor_ps']}", "Not a true floor: unused leases could make OCI worth LESS than zero.", font=NOTE)

# ---- 4. Sensitivity: Base FY29 EPS vs OCI revenue and OCI EBITDA margin ----
va_r += 1
section(va, va_r, "4. Sensitivity - FY29E EPS (Base case everything else) vs OCI FY29 revenue and OCI EBITDA margin", last_col="H")
va_r += 1
rev_grid = [70, 85, 100, 115, 130]
m_grid = [0.40, 0.45, 0.50, 0.55]
put(va, f"A{va_r}", "OCI FY29 revenue ($B) down / OCI EBITDA margin across", font=BOLD)
grid_cols = ["C", "D", "E", "F"]
for j, m in enumerate(m_grid):
    put(va, f"{grid_cols[j]}{va_r}", m, font=BLUE, fmt=FMT_PCT)
head_r = va_r
va_r += 1
base = "Base"
for rev in rev_grid:
    put(va, f"B{va_r}", rev, font=BLUE, fmt=FMT_B)
    for j in range(len(m_grid)):
        gc = grid_cols[j]
        # EPS = (rev*m + legacy OI - dep - interest) * (1 - tax) / shares, using Base FY29 lines
        formula = (f"=($B{va_r}*{gc}${head_r}+Model!F{ROW[(base,'leg_oi')]}-Model!F{ROW[(base,'dep')]}"
                   f"-Model!F{ROW[(base,'interest')]})*(1-{IN['tax']})/Model!F{ROW[(base,'shares')]}")
        put(va, f"{gc}{va_r}", formula, fmt=FMT_EPS)
    va_r += 1
put(va, f"A{va_r}", "Holds Base depreciation, interest and shares fixed (they do not react to revenue here).", font=NOTE)
va_r += 1

# ===========================================================================
# Sheet 6: Expectations (company vs consensus vs ours)
# ===========================================================================
ex = wb.create_sheet("Expectations")
ex.column_dimensions["A"].width = 40
for col_letter in "BCDEF":
    ex.column_dimensions[col_letter].width = 14
ex.column_dimensions["G"].width = 80
put(ex, "A1", "Expectation gap - company vs consensus vs our Base (labels matter: only column E is ours)", font=TITLE)
header_row(ex, 3, ["Metric", "Unit", "Company", "Consensus", "Our Base", "Base - Consensus", "Sources / definitions"])
q2_lo = f"{IN['q2_fy26_rev']}*(1+{IN['g_q2_rev_lo']})"
q2_hi = f"{IN['q2_fy26_rev']}*(1+{IN['g_q2_rev_hi']})"
ex_rows = [
    # label, unit, company (formula or value or text), consensus value, our base formula, fmt, source
    ("Q2 FY27 revenue (mid of guide)", "$B", f"=({q2_lo}+{q2_hi})/2", 21.33, None, FMT_B,
     "Company: 30-34% growth on Q2 FY26 $16.06B. Consensus: Yahoo Finance analysis page, 29 analysts (Dec-2026)."),
    ("Q2 FY27 non-GAAP EPS (mid of guide)", "$", f"=({IN['g_q2_eps_lo']}+{IN['g_q2_eps_hi']})/2", 1.89, None, FMT_EPS,
     "Consensus: Yahoo (33 analysts) 1.89; Earnings Whispers cites 1.88 consensus and 1.97 whisper."),
    ("FY27 revenue", "$B", f"={IN['g_fy27_rev']}", 90.46, f"=Model!D{ROW[('Base','tot_rev')]}", FMT_B,
     "Company: 'at least $90B'. Consensus: Yahoo, 38 analysts."),
    ("FY27 non-GAAP EPS", "$", f"={IN['g_fy27_eps']}", 8.15, f"=Model!D{ROW[('Base','eps')]}", FMT_EPS,
     "Consensus: Yahoo, 39 analysts."),
    ("FY28 revenue", "$B", "n/a", 131.82, f"=Model!E{ROW[('Base','tot_rev')]}", FMT_B,
     "Company gives no FY28 number. Consensus: Yahoo, 38 analysts (range 122-140)."),
    ("FY28 non-GAAP EPS", "$", "n/a", 11.06, f"=Model!E{ROW[('Base','eps')]}", FMT_EPS,
     "Consensus: Yahoo, 40 analysts (range 9.00-12.77)."),
    ("FY29 revenue", "$B", "n/a", 182.0, f"=Model!F{ROW[('Base','tot_rev')]}", FMT_B,
     "Consensus: Simply Wall St, ~24 analysts (182.0). Thin coverage - verify on Bloomberg/FactSet."),
    ("FY29 free cash flow (company definition)", "$B", f"={IN['g_fy29_fcf']}", 13.8, f"=Model!F{ROW[('Base','co_fcf')]}", FMT_B,
     "Company: 'at least $30B'. Consensus: Simply Wall St 13.8. Ours = owner FCF + SBC + prepayment timing."),
    ("FY30 revenue", "$B", f"={IN['g_fy30_rev']}", "n/a", f"=Model!G{ROW[('Base','tot_rev')]}", FMT_B,
     "Company: '$225B or more' (Investor Day 10/28/2026)."),
    ("FY30 non-GAAP EPS", "$", f"={IN['g_fy30_eps']}", "n/a", f"=Model!G{ROW[('Base','eps')]}", FMT_EPS,
     "Company: '$21+'."),
    ("FY30 OCI revenue", "$B", f"={IN['g_fy30_oci']}", "n/a", f"=Model!G{ROW[('Base','oci_rev')]}", FMT_B,
     "Company target set Oct-2025; check whether still current."),
    ("12-month price target (mean)", "$", "n/a", 226.03, f"=Valuation!D{V['tp']}", FMT_PX,
     "Consensus: Yahoo 1y target 226.03 (finviz 230.19). Ours: Base end-FY28 target (17.6 months, not 12)."),
]
er = 4
for label, unit, comp, cons, ours, fmt, src in ex_rows:
    put(ex, f"A{er}", label)
    put(ex, f"B{er}", unit)
    if isinstance(comp, str) and comp.startswith("="):
        put(ex, f"C{er}", comp, fmt=fmt)
    elif isinstance(comp, str):
        put(ex, f"C{er}", comp)
    else:
        put(ex, f"C{er}", comp, font=BLUE, fmt=fmt)
    if isinstance(cons, str):
        put(ex, f"D{er}", cons)
    else:
        put(ex, f"D{er}", cons, font=BLUE, fmt=fmt)
    if ours:
        put(ex, f"E{er}", ours, font=GREEN, fmt=fmt)
        if not isinstance(cons, str):
            put(ex, f"F{er}", f"=E{er}/D{er}-1", fmt=FMT_PCT)
    put(ex, f"G{er}", src, font=NOTE)
    er += 1
put(ex, f"A{er+1}", "Consensus figures are as displayed on public aggregator pages in Dec-2026; replace with Bloomberg/FactSet before sending.", font=NOTE)

# Freeze panes for readability
md.freeze_panes = "C3"
inp.freeze_panes = "B3"

wb.save(OUT)
print("wrote", OUT)
