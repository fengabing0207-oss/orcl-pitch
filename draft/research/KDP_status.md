# KDP: reverse sum-of-the-parts from primary documents (2026-12-11, research only, not a submission report)

The user approved reading primary documents. Sources: Q3-26 Ex. 99.1 (SEC), 424B5 dated 11/12/26 (SEC), KDP's Oct-2025 Apollo/KKR release, the KDP transaction fact sheet, and the Q4-25 release / FY25 10-K. Code and output: `kdp_sotp.py`, `kdp_sotp_output.txt`.

## What is now pinned down
- **Claims, each counted once**
  - Equity at $33.09: $47.24B. Shares are the 11/5 cover count plus the 57.971M base shares and 8.696M greenshoe shares sold in November.
  - Net debt: $26.10B. That is the 424B5 as-adjusted $25.99B, less the greenshoe proceeds, plus $0.40B of deferred JDE consideration.
  - Preferred: $4.5B. Its conversion price of $37.25 is above the share price, so it is treated as a claim and the share count excludes conversion.
  - NCI: $4.21B at book. It is mainly the Pod JV, whose all-in cost of capital is about 7.3–7.4%, so it is treated as debt-like and assigned to Coffee.
  - **EV ≈ $82.0B, or 12.2x clean LTM pro forma adjusted EBITDA of $6.723B** (the $6.822B 424B5 figure less the $99M tariff refund).
- **LTM segment adjusted operating income, $M**
  - US Refreshment Beverages (USRB) 3,338
  - US Coffee 1,141, of which $99M is the tariff refund
  - International 565
  - Corporate −767
  - JDE, implied residual on a pro forma basis: ~1,622
- **Beverage Co EBITDA is narrowed to $3.6–3.7B by two independent cross-checks:**
  1. The fact sheet's $3.3B (LTM to Jun-25), rolled forward at USRB adjusted operating income growth of +10.0%, gives $3.63B.
  2. A bottom-up build gives $3.73B: USRB, plus 80% of International, plus a D&A share, less 55% of corporate costs.
  - The company's net leverage targets (Beverage 3.5–4.0x, Coffee 3.75–4.25x) can absorb the $26.0B of net debt at any split in this range. They are consistent with it but cannot discriminate between splits.
- **Coffee EBITDA is roughly flat:** about $3.1B before standalone costs, against the fact sheet's $3.1B at Jun-25. This is consistent with JDE's FY25 EBITDA growth of +0.3% and with US Coffee's −4.2% net price in Q3.

## Reverse SOTP
After an illustrative $200M of standalone costs, the multiple of Coffee EBITDA implied by today's EV:

| Beverage EBITDA \ Beverage multiple | 13x | 14x | 15x | 16x | 17x |
|---|---|---|---|---|---|
| $3.6B | 12.1x | 10.8x | 9.6x | 8.4x | 7.1x |

A 15% 12-month total return needs an exit EV of $87.8B, which is +$5.8B. On $3.6B of Beverage EBITDA, the Coffee multiple required is:
- 14.0x if Beverage is valued at 13x
- 11.6x if Beverage is valued at 15x
- 9.1x if Beverage is valued at 17x

## Verdict: Watch (not a Long, not a Short, not a second submission)
- The case would need **either** a Beverage multiple of ≥17x, **or** Coffee re-rating from ~9.6x to ~11.6x at a 15x Beverage multiple, **or** incremental earnings not yet in LTM.
- The only identified lever of that last kind is the $400M synergy target, plus deleveraging. Whether consensus already credits the synergies can't be checked from public sources.
- The evidence cuts against a Coffee re-rating: Coffee EBITDA has been flat since Jun-25, US Coffee net price is negative, and legacy EPS guidance was cut to +3–5%.
- KeyBanc-style "the spin unlocks value" would be a narrative, not evidence.
- **What would reopen it:**
  - Form 10 / spin terms that put Coffee's standalone costs and synergy phasing on the record.
  - US Coffee net price turning positive.
  - A verified consensus showing synergies are not in estimates.
