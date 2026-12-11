"""
KDP consolidated claims bridge (research working paper, NOT a submission report).
Each claim is counted exactly once. Sources are in the comments; items marked
'per GPT EDGAR read' were read by GPT from the filing and not yet re-read by Claude.
"""

# --- Equity ---
price = 33.09                      # close 2026-12-10 (Yahoo)
shares_nov5_m = 1360.948350        # 10-Q cover, shares outstanding 2026-11-05 (SEC XBRL dei) - verified
new_shares_m = 66.667              # Nov-16 8-K Item 8.01, incl. greenshoe (per GPT EDGAR read)
shares_m = shares_nov5_m + new_shares_m
equity_b = shares_m * price / 1000

# --- Debt-like claims ---
principal_debt_net_cash_b = 27.945  # Q3 Ex.99.1 p.A-21, before November proceeds (per GPT EDGAR read)
nov_net_proceeds_b = 2.25           # Nov-16 8-K, net of underwriting; ASSUMED applied to debt after 9/30
deferred_jde_consideration_b = 0.399  # accrued for untendered JDE shares; counted here as debt-like (not also in cash)
preferred_b = 4.5                   # convertible preferred liquidation preference (SEC XBRL); share count excludes conversion
nci_total_b = 4.205                 # total NCI 9/30 (SEC XBRL), mostly the consolidated 49% Pod JV interest; at book

net_debt_b = principal_debt_net_cash_b - nov_net_proceeds_b + deferred_jde_consideration_b
ev_b = equity_b + net_debt_b + preferred_b + nci_total_b

# --- EBITDA ---
ltm_pf_adj_ebitda_b = 6.822         # Q3 Ex.99.1 p.A-21 (per GPT EDGAR read)
tariff_refund_b = 0.099             # Q3 release; one-off
ebitda_clean_b = ltm_pf_adj_ebitda_b - tariff_refund_b

print(f"Shares {shares_m:,.1f}M -> equity ${equity_b:.2f}B")
print(f"Net debt (after Nov proceeds, incl. deferred consideration) ${net_debt_b:.2f}B")
print(f"EV ${ev_b:.2f}B  |  EV / LTM PF adj. EBITDA ex refund ({ebitda_clean_b:.3f}B) = {ev_b / ebitda_clean_b:.1f}x")

# Reverse SOTP: given a Beverage EV, what does the market imply for Coffee EV?
# Beverage EBITDA share is NOT disclosed on a standalone basis; shown as a range.
print("\nImplied Coffee EV ($B) = consolidated EV - Beverage EBITDA x multiple")
print("Bev EBITDA ($B) \\ Bev multiple:  12x     14x     16x")
for bev_ebitda in [3.4, 3.8, 4.2]:
    row = []
    for multiple in [12, 14, 16]:
        coffee_ev = ev_b - bev_ebitda * multiple
        coffee_ebitda = ebitda_clean_b - bev_ebitda
        row.append(f"{coffee_ev:6.1f} ({coffee_ev / coffee_ebitda:4.1f}x)")
    print(f"{bev_ebitda:>15.1f}   " + "  ".join(row))
print("(in brackets: implied Coffee EV / residual Coffee EBITDA; corporate costs not allocated)")
