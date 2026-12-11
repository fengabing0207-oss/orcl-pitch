"""
KDP reverse sum-of-the-parts (research working paper; NOT a submission report).

Sources (all primary unless noted):
  [ER]  Q3-26 earnings exhibit 99.1 (SEC): segment adj. OI, pro forma adj. EBITDA bridge (A-22)
  [PS]  424B5 dated 2026-11-12 (SEC): capitalization, as-adjusted net debt, preferred terms
  [AP]  KDP press release Oct-2025 (Apollo/KKR investments): target net leverage per company
  [FS]  KDP transaction fact sheet (Oct-2025): LTM Jun-25 adj. EBITDA Beverage $3.3B / Coffee $3.1B
  [Q4]  Q4-25 release / FY25 10-K: FY25 segment adj. OI
"""

# ---------------------------------------------------------------------------
# 1) LTM (Q4-25 + 9M-26) segment adjusted operating income, $M
#    Q4-25 = FY25 adjusted OI minus 9M-25 adjusted OI
# ---------------------------------------------------------------------------
fy25_adj_oi = {
    "USRB": 10439 * 0.298,       # [Q4] FY25 USRB adj. OI = 29.8% of $10,439M net sales
    "US Coffee": 1233,           # [Q4] FY25 U.S. Coffee adj. OI
    "International": 393 + 163,  # [ER] 9M-25 $393M + [Q4] Q4-25 $163M
}
nine_m_25 = {"USRB": 2273, "US Coffee": 869, "International": 393}   # [ER]
nine_m_26 = {"USRB": 2500, "US Coffee": 777, "International": 402}   # [ER]

ltm_adj_oi = {}
for seg in fy25_adj_oi:
    q4_25 = fy25_adj_oi[seg] - nine_m_25[seg]
    ltm_adj_oi[seg] = q4_25 + nine_m_26[seg]

corporate_ltm = -180 + -587      # Q4-25 (FY total less segments) + 9M-26 [ER], $M
tariff_refund = 99               # [ER] one-off, tied to U.S. Coffee

# ---------------------------------------------------------------------------
# 2) Consolidated pro forma adj. EBITDA and implied JDE contribution
# ---------------------------------------------------------------------------
pf_adj_ebitda = 6822             # [ER]/[PS] LTM pro forma adjusted EBITDA
pf_dep_other_amort = 755 + 168   # [ER] pro forma depreciation + other amortization
pf_adj_oi = pf_adj_ebitda - pf_dep_other_amort
legacy_adj_oi = sum(ltm_adj_oi.values()) + corporate_ltm
jde_pf_adj_oi = pf_adj_oi - legacy_adj_oi

print("LTM segment adjusted OI ($M):")
for seg, val in ltm_adj_oi.items():
    print(f"  {seg:14s} {val:8,.0f}")
print(f"  {'Corporate':14s} {corporate_ltm:8,.0f}")
print(f"  {'JDE (implied)':14s} {jde_pf_adj_oi:8,.0f}   (pro forma, residual)")

# ---------------------------------------------------------------------------
# 3) Beverage Co EBITDA range (scenario, three cross-checks)
#    a) Fact sheet $3.3B (Jun-25) rolled forward by USRB adj. OI growth
#    b) Bottom-up: USRB + ~80% of International + D&A share - corporate share
#    c) Leverage targets: total as-adjusted net debt must fit both ranges
# ---------------------------------------------------------------------------
usrb_growth = nine_m_26["USRB"] / nine_m_25["USRB"] - 1
bev_a = 3300 * (1 + usrb_growth)
bev_b = ltm_adj_oi["USRB"] + 0.8 * ltm_adj_oi["International"] + 360 - 0.55 * (-corporate_ltm)
print(f"\nBeverage EBITDA cross-checks: roll-forward {bev_a:,.0f}; bottom-up {bev_b:,.0f}  ($M)")

ebitda_clean = pf_adj_ebitda - tariff_refund   # $6,723M
net_debt_as_adj = 25992                        # [PS] as adjusted for the Nov equity offering
for bev in [3500, 3600, 3700, 3800]:
    coffee = ebitda_clean - bev
    lo = 3.5 * bev + 3.75 * coffee
    hi = 4.0 * bev + 4.25 * coffee
    print(f"  Bev {bev:,} / Coffee {coffee:,}: debt capacity at targets {lo/1000:.1f}-{hi/1000:.1f}B vs net debt {net_debt_as_adj/1000:.1f}B")

# ---------------------------------------------------------------------------
# 4) Claims (each counted once) and reverse SOTP
# ---------------------------------------------------------------------------
price = 33.09
shares_m = 1360.948 + 57.971 + 8.696     # 11/5 cover count + base offering + greenshoe (Nov-16 8-K)
equity = shares_m * price                 # $M
greenshoe_net = 8.696 * 33.72375          # greenshoe proceeds not in the 424B5 'as adjusted' column
net_debt = net_debt_as_adj - greenshoe_net + 399   # + deferred JDE consideration (debt-like), once
preferred = 4500                          # liquidation pref.; conversion price $37.25 > $33.09, so a claim
pod_jv_nci = 4205                         # total NCI at book; mainly Pod JV (~7.3-7.4% all-in cost per [AP]) -> Coffee
ev = equity + net_debt + preferred + pod_jv_nci
print(f"\nEquity {equity/1000:.2f}B + net debt {net_debt/1000:.2f}B + preferred 4.50B + NCI 4.21B = EV {ev/1000:.2f}B "
      f"= {ev/ebitda_clean:.1f}x clean LTM EBITDA")

standalone_cost = 200     # illustrative incremental standalone public-company cost, charged to Coffee
print("\nImplied Coffee EV / Coffee EBITDA (after $200M standalone cost), by Beverage EBITDA x multiple")
print("Bev EBITDA   13x     14x     15x     16x     17x")
for bev in [3500, 3600, 3700]:
    coffee_ebitda = ebitda_clean - bev - standalone_cost
    cells = []
    for m in [13, 14, 15, 16, 17]:
        coffee_ev = ev - bev * m
        cells.append(f"{coffee_ev / coffee_ebitda:5.1f}x")
    print(f"{bev:>9,}   " + "  ".join(cells))

# 15% total-return hurdle (12 months, four $0.23 dividends as an assumption, claims static)
dividend = 0.92
target_equity = (price * 1.15 - dividend) * shares_m
ev_needed = target_equity + net_debt + preferred + pod_jv_nci
print(f"\n15% total return needs exit EV {ev_needed/1000:.1f}B (+{(ev_needed-ev)/1000:.1f}B)")
for bev in [3500, 3600, 3700]:
    coffee_ebitda = ebitda_clean - bev - standalone_cost
    row = []
    for m in [13, 15, 17]:
        row.append(f"{(ev_needed - bev * m) / coffee_ebitda:5.1f}x")
    print(f"  Bev {bev:,}: Coffee multiple needed at Bev 13x/15x/17x = " + " / ".join(row))
