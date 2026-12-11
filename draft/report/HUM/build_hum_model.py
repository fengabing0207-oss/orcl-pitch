"""
Build HUM_model.xlsx: a formula-driven model for the HUM submission report.
Every number in the report traces to a cell here. Inputs are blue (hardcoded,
with a source column); everything else is a formula.
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.comments import Comment

BLUE = Font(name="Arial", color="0000FF")
BLACK = Font(name="Arial", color="000000")
BOLD = Font(name="Arial", bold=True)
HEAD = Font(name="Arial", bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="0B2E59")
KEY_FILL = PatternFill("solid", fgColor="FFFF00")

wb = Workbook()

# ---------------------------------------------------------------------------
# Sheet 1: Inputs (every hardcoded number lives here, with its source)
# ---------------------------------------------------------------------------
ins = wb.active
ins.title = "Inputs"
ins["A1"] = "HUM model inputs (blue = hardcoded; source in column D)"
ins["A1"].font = BOLD
headers = ["Item", "Value", "Unit", "Source / note"]
for col, text in enumerate(headers, start=1):
    cell = ins.cell(row=2, column=col, value=text)
    cell.font = HEAD
    cell.fill = HEAD_FILL

# (row label, value, unit, source, number format)
inputs = [
    ("Share price (close 2026-12-10)", 425.25, "$", "Yahoo Finance daily close, 2026-12-10", "$#,##0.00"),
    ("Dividend, next 12 months", 3.54, "$", "Current quarterly $0.885 x 4 (company dividend history)", "$#,##0.00"),
    ("Diluted shares", 121.8, "M", "Market cap ~$51.8B / price (Dec-2026)", "#,##0.0"),
    ("Adjusted tax rate", 0.23, "%", "Our assumption", "0.0%"),
    ("Company FY28 adj. EPS target (floor)", 42.00, "$", "Humana Investor Update 2026-12-10 (excl. BY2028 Stars outperformance)", "$#,##0.00"),
    ("Company individual-MA pretax margin target 2028", 0.03, "%", "Investor Update 2026-12-10: 3%+ reaffirmed for 2028", "0.0%"),
    ("Individual-MA members, 9/30/26", 6.4569, "M", "Q3-26 SEC exhibit 99.2, Premiums and Services Revenue Detail", "#,##0.000"),
    ("Individual-MA members, FY28 scenario", 6.5, "M", "Scenario: roughly flat, conservative; not company guidance", "#,##0.0"),
    ("Individual-MA PMPM, Q3-26", 1477, "$", "Q3-26 SEC exhibit 99.2", "$#,##0"),
    ("PMPM growth per year (scenario)", 0.045, "%", "Scenario; CMS 2027 final +4.98% incl. risk-score trend (+2.48% net)", "0.0%"),
    ("PMPM growth exponent (model convention)", 1.5, "yrs", "Model convention, not a calendar span", "0.0"),
    ("Cost of equity / hurdle used for price-implied EPS", 0.10, "%", "Our convention", "0.0%"),
    ("Pre-12/10 consensus FY28 EPS", 37.80, "$", "TIKR article 2026-12-03 (pre-update; post-12/10 consensus not available to us)", "$#,##0.00"),
    ("Post-12/10 analyst aggregate FY28 EPS (mean)", 42.15, "$", "Humana IR analyst estimates page, snapshot price date 12/11/26; live, basis not defined", "$#,##0.00"),
    ("HUM 5-yr average non-GAAP forward P/E", 18.34, "x", "Seeking Alpha valuation page, snapshot 2026-03-27; dated reference only, not independently reproduced", "0.0x"),
    ("Healthcare sector median non-GAAP forward P/E", 16.50, "x", "Seeking Alpha valuation page, snapshot 2026-03-27; reference only", "0.0x"),
    ("CMS 2027 final MA rate, net", 0.0248, "%", "CMS press release 2026-04-06; industry average, not HUM-specific", "0.00%"),
    ("CMS 2027 final MA rate incl. risk-score trend", 0.0498, "%", "CMS / Georgetown CHIR summary of 2026-04-06 announcement", "0.00%"),
    ("Bear individual-MA margin 2028", 0.015, "%", "Scenario: 150bp unrecovered cost trend vs target", "0.0%"),
    ("Base individual-MA margin 2028", 0.025, "%", "Scenario: 50bp miss (new-member cohort dilution persists)", "0.0%"),
    ("Bull FY28 EPS", 44.00, "$", "Scenario: target met plus part of Stars outperformance", "$#,##0.00"),
    ("Bear P/E", 10, "x", "Scenario: policy-risk trough", "0.0x"),
    ("Base P/E", 13, "x", "Our judgment (Medicare policy risk); not a measured fair value", "0.0x"),
    ("Bull P/E", 14, "x", "Scenario: still below sector median", "0.0x"),
    ("Scenario weight Bear", 0.25, "%", "Assumption, not a probability estimate", "0%"),
    ("Scenario weight Base", 0.50, "%", "Assumption", "0%"),
    ("Scenario weight Bull", 0.25, "%", "Assumption", "0%"),
]
ROW = {}
for i, (label, value, unit, source, fmt) in enumerate(inputs, start=3):
    ins.cell(row=i, column=1, value=label).font = BLACK
    value_cell = ins.cell(row=i, column=2, value=value)
    value_cell.font = BLUE
    value_cell.number_format = fmt
    ins.cell(row=i, column=3, value=unit).font = BLACK
    ins.cell(row=i, column=4, value=source).font = BLACK
    ROW[label] = f"Inputs!$B${i}"
for key in ["Base individual-MA margin 2028", "Base P/E"]:
    ins[ROW[key].split("!")[1].replace("$", "")].fill = KEY_FILL
ins.column_dimensions["A"].width = 48
ins.column_dimensions["B"].width = 12
ins.column_dimensions["C"].width = 6
ins.column_dimensions["D"].width = 80

def ref(label):
    return ROW[label]

# ---------------------------------------------------------------------------
# Sheet 2: Model (all formulas)
# ---------------------------------------------------------------------------
m = wb.create_sheet("Model")
m["A1"] = "HUM bridge, hurdle and scenarios (all formulas)"
m["A1"].font = BOLD
rows = [
    # (label, formula, format)
    ("FY28 PMPM ($)", f"={ref('Individual-MA PMPM, Q3-26')}*(1+{ref('PMPM growth per year (scenario)')})^{ref('PMPM growth exponent (model convention)')}", "$#,##0"),
    ("FY28 individual-MA revenue ($B)", f"={ref('Individual-MA members, FY28 scenario')}*12*B3/1000", "$#,##0.0"),
    ("EPS per 100bp of individual-MA margin ($)", f"=B4*0.01*(1-{ref('Adjusted tax rate')})*1000/{ref('Diluted shares')}", "$#,##0.00"),
    ("", None, None),
    ("Price-implied FY28 EPS at 12x, 10% total return", f"=({ref('Share price (close 2026-12-10)')}*(1+{ref('Cost of equity / hurdle used for price-implied EPS')})-{ref('Dividend, next 12 months')})/12", "$#,##0.00"),
    ("Price-implied FY28 EPS at 12x, 15% total return", f"=({ref('Share price (close 2026-12-10)')}*1.15-{ref('Dividend, next 12 months')})/12", "$#,##0.00"),
    ("Margin needed at 12x for 10% (other items unchanged)", f"={ref('Company individual-MA pretax margin target 2028')}-({ref('Company FY28 adj. EPS target (floor)')}-B7)/B5/100", "0.00%"),
    ("Margin needed at 12x for 15%", f"={ref('Company individual-MA pretax margin target 2028')}-({ref('Company FY28 adj. EPS target (floor)')}-B8)/B5/100", "0.00%"),
    ("", None, None),
    ("Bear FY28 EPS", f"={ref('Company FY28 adj. EPS target (floor)')}-({ref('Company individual-MA pretax margin target 2028')}-{ref('Bear individual-MA margin 2028')})*100*B5", "$#,##0.00"),
    ("Base FY28 EPS", f"={ref('Company FY28 adj. EPS target (floor)')}-({ref('Company individual-MA pretax margin target 2028')}-{ref('Base individual-MA margin 2028')})*100*B5", "$#,##0.00"),
    ("Bull FY28 EPS", f"={ref('Bull FY28 EPS')}", "$#,##0.00"),
    ("P/E on Base EPS needed for 0% total return", f"=({ref('Share price (close 2026-12-10)')}-{ref('Dividend, next 12 months')})/B13", "0.0x"),
    ("P/E on Base EPS needed for 10%", f"=({ref('Share price (close 2026-12-10)')}*1.10-{ref('Dividend, next 12 months')})/B13", "0.0x"),
    ("P/E on Base EPS needed for 15%", f"=({ref('Share price (close 2026-12-10)')}*1.15-{ref('Dividend, next 12 months')})/B13", "0.0x"),
    ("10% hurdle P/E vs dated 5-yr avg reference (not same-basis verified)", f"=B16/{ref('HUM 5-yr average non-GAAP forward P/E')}-1", "0.0%"),
    ("Current price / pre-12/10 consensus FY28 EPS", f"={ref('Share price (close 2026-12-10)')}/{ref('Pre-12/10 consensus FY28 EPS')}", "0.0x"),
    ("", None, None),
    ("Bear value (end-2027)", f"=B12*{ref('Bear P/E')}", "$#,##0"),
    ("Base value (end-2027) = target price", f"=B13*{ref('Base P/E')}", "$#,##0"),
    ("Bull value (end-2027)", f"=B14*{ref('Bull P/E')}", "$#,##0"),
    ("Bear 12m total return", f"=(B21+{ref('Dividend, next 12 months')})/{ref('Share price (close 2026-12-10)')}-1", "0.0%"),
    ("Base 12m total return", f"=(B22+{ref('Dividend, next 12 months')})/{ref('Share price (close 2026-12-10)')}-1", "0.0%"),
    ("Bull 12m total return", f"=(B23+{ref('Dividend, next 12 months')})/{ref('Share price (close 2026-12-10)')}-1", "0.0%"),
    ("Weighted value (assumed weights)", f"=B21*{ref('Scenario weight Bear')}+B22*{ref('Scenario weight Base')}+B23*{ref('Scenario weight Bull')}", "$#,##0"),
    ("Weighted 12m total return", f"=(B27+{ref('Dividend, next 12 months')})/{ref('Share price (close 2026-12-10)')}-1", "0.0%"),
    ("Current price / post-12/10 aggregate FY28 EPS", f"={ref('Share price (close 2026-12-10)')}/{ref('Post-12/10 analyst aggregate FY28 EPS (mean)')}", "0.0x"),
    ("Base EPS vs post-12/10 aggregate", f"=B13/{ref('Post-12/10 analyst aggregate FY28 EPS (mean)')}-1", "0.0%"),
    ("Price-implied FY28 EPS at 13x, 10% total return", f"=({ref('Share price (close 2026-12-10)')}*1.10-{ref('Dividend, next 12 months')})/13", "$#,##0.00"),
    ("Margin needed at 13x for 10%", f"={ref('Company individual-MA pretax margin target 2028')}-({ref('Company FY28 adj. EPS target (floor)')}-B31)/B5/100", "0.00%"),
]
for i, (label, formula, fmt) in enumerate(rows, start=3):
    if not label:
        continue
    m.cell(row=i, column=1, value=label).font = BLACK
    c = m.cell(row=i, column=2, value=formula)
    c.font = BLACK
    c.number_format = fmt
m.column_dimensions["A"].width = 52
m.column_dimensions["B"].width = 14

# ---------------------------------------------------------------------------
# Sheet 3: Grid - 12m total return by 2028 individual-MA margin x end-2027 P/E
# ---------------------------------------------------------------------------
g = wb.create_sheet("Grid")
g["A1"] = "12m total return: rows = 2028 individual-MA margin; columns = end-2027 P/E (formulas)"
g["A1"].font = BOLD
g["A2"] = "Margin \\ P/E"
g["A2"].font = HEAD
g["A2"].fill = HEAD_FILL
pe_list = [10, 11, 12, 13, 14, 16]
margins = [0.015, 0.02, 0.025, 0.0257, 0.0275, 0.03]
for j, pe in enumerate(pe_list, start=2):
    c = g.cell(row=2, column=j, value=pe)
    c.font = HEAD
    c.fill = HEAD_FILL
    c.number_format = "0x"
g.cell(row=2, column=len(pe_list) + 2, value="FY28 EPS").font = HEAD
g.cell(row=2, column=len(pe_list) + 2).fill = HEAD_FILL
for i, mg in enumerate(margins, start=3):
    mc = g.cell(row=i, column=1, value=mg)
    mc.font = BLUE
    mc.number_format = "0.00%"
    eps_col = len(pe_list) + 2
    eps_formula = (f"={ref('Company FY28 adj. EPS target (floor)')}-({ref('Company individual-MA pretax margin target 2028')}-$A{i})*100*Model!$B$5")
    ec = g.cell(row=i, column=eps_col, value=eps_formula)
    ec.number_format = "$#,##0.00"
    for j in range(2, len(pe_list) + 2):
        col_letter = g.cell(row=2, column=j).column_letter
        eps_letter = g.cell(row=i, column=eps_col).column_letter
        f = (f"=(${eps_letter}{i}*{col_letter}$2+{ref('Dividend, next 12 months')})/{ref('Share price (close 2026-12-10)')}-1")
        c = g.cell(row=i, column=j, value=f)
        c.number_format = "0%;-0%;0%"
g.column_dimensions["A"].width = 14

wb.save("HUM_model.xlsx")
print("saved")
