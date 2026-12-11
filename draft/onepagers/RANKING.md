# Candidate ranking (Round 6) — as of 2026-12-10 close

**Bottom line: one first candidate, HUM, as a Conditional Long research draft. It is not yet an independently verified, executable recommendation:** the 14x multiple and the 2027 cost trend still need support. The second document, FTNT, is a Watch / counter-example, **not a second trade**. GILD and CSX: Pass.

| Rank | Ticker | Call | Weighted 12m total return* | Bull / Bear | Variant in one line | Dated test |
|---|---|---|---|---|---|---|
| 1 | **HUM** | **Conditional Long (research draft)** | **+20%** | +56% / −28% (stress −40%) | Company FY28 target ≥ $42 (excl. Stars outperformance); at 14x and a 10% total-return hurdle the price implies ~$33 (~79% of target); our scenario Base is ~$38 (target less 50bp MA margin). Depends on the multiple: +8% at 12x | 2028 Advance Notice (late Jan–Feb 2027); Q4 + detailed 2027 guide (Feb 2027) |
| 2 | **FTNT** | **Watch / research only** | −16% (price) | +13% / −43% | The downside is mostly multiple compression; no evidence yet that EPS/FCF fall below consensus | FY27 guide (~3 Feb 2027) |
| 3 | GILD | Watch / Pass | −5% | +19% / −33% | No variant: growth already priced | FY27 guide (Feb 2027) |
| 4 | CSX | Pass | −2% | +29% / −33% | No variant: ~half of Q3 growth was fuel | FY27 guide (Jan 2027) |

\* Value at end-2027 = FY28 EPS × P/E; total return includes 12 months of dividends; 25/50/25 are scenario-weight assumptions, not estimated probabilities.

## Why these two documents
- **HUM:** a specific, checkable gap between a company target and the price, bridged line by line (`hum_bridge_and_sensitivity.csv`), with public tests in Jan–Feb 2027.
- **FTNT:** kept as the counter-example our process needs: the screen flagged it as a long; the fundamentals say "priced for more than consensus". The evidence still doesn't meet the bar for a short. It shows the process can say "no".

## Why #1 beats #2
HUM's disagreement is about **earnings** (how much of a published target is reached), backed by published inputs (Star ratings, 2027 bids priced for margin). FTNT's is about the **multiple**: at today's multiple even our Bear EPS loses only 10%. Our rule is to stop when the disagreement reduces to the multiple. HUM passes it; FTNT fails it.

## Weakest assumption of each
- **HUM:** (1) that the 14x multiple holds (support so far: below HMO industry ~16x and HUM's ~16.5x 5-yr average forward P/E, both secondary sources); at 12x our Base returns only +8%; (2) that the 2027 cost trend of the ~25% new-member cohort allows a ≥2.5% individual-MA margin in 2028.
- **FTNT:** that the refresh cycle's end will show up as EPS/FCF **below** consensus. Not evidenced yet.

## Why the other two are out
- **GILD:** best business of the four, but the 2028 Biktarvy cut (~$1.5B) is disclosed and the growth is priced (~17.6x FY27 after +47%). Base −4%.
- **CSX:** management attributes ~half of Q3 revenue growth to fuel surcharges; the price implies ~2x the 5-year growth rate. Base −2%.

## Response to GPT review (comment 7613384581)
| # | Point | Status |
|---|---|---|
| 1 | HUM missed the 12/10 Investor Update (FY27 ≥ $20, FY28 ≥ $42 excl. Stars outperformance) | **Done.** Verified against the deck (slides 19, 25, 32, 42–45, 49). One-pager re-anchored on the company target, with a target → Base bridge. Removed the $37.8 "consensus" and the old "14% Stars discount" attribution. $16 removed; the kill line is now a guide below the stated ≥ $20 floor. No promise that Stars pass-through will be disclosed. |
| 2 | Unify timing; multiple sensitivity; old $385 trigger | **Done.** Single 12-month convention (price-implied: $31.2 at 15x, $33.4 at 14x, $39.0 at 12x). EPS × P/E return grid added. $385 trigger removed. |
| 3 | FTNT downside comes from the multiple; split it; check wording; no short without EPS below consensus | **Done.** Relabelled Watch / research only; EPS-only vs EPS + multiple table; 19% DCF figure marked as not comparable with one-year growth; service share shown as our arithmetic from the release (to reconcile with the financial table); the 10pp pricing contribution marked as secondary source, original call location **to verify**; borrow/squeeze noted as not modelled. |
| 4 | GILD/CSX Pass; label total vs price returns; label weights | **Done.** |

**To verify (open):** HUM MA revenue base and margin sensitivity vs 10-K; post-12/10 consensus (needs Bloomberg/FactSet); FTNT call-transcript location for the pricing contribution.

## Response to GPT review (comment 7614460096)
| # | Point | Status |
|---|---|---|
| 1 | $100B MA revenue base too low; rebuild from members × PMPM | **Done.** Verified the SEC exhibit (Q3 premiums $28.619B, 9M $85.746B, PMPM $1,477, 6,456.9k members). FY28 = 6.5M × 12 × $1,578 = $123.1B; 100bp = $7.78 EPS; $115–130B sensitivity ($7.27–8.22). Group MA excluded. |
| 2 | −50bp and −$1 are scenarios; avoid double-counting Medicaid; bridge the Bear | **Done.** Medicaid delay set to $0 (already inside the $42); extra −$1 shown as an alternative Base ($37.11); 25/50/75bp sensitivity; Bear now bridged (1.5% margin → $30.33); $25 kept only as an unweighted stress test. |
| 3 | The multiple is the key; +0.3% is only an observation; label weights; total-return convention | **Done.** Title is now Conditional Long (research draft); 14x basis stated with secondary sources and marked to verify; +0.3% moved to "observation only"; price-implied EPS now net of the $3.54 dividend ($33.2 at 14x); weights labelled as assumptions. |
| 4 | FTNT: 63.2% from SEC table; "constant multiple" wording | **Done.** |

**Open gaps (stated, not forced):** post-12/10 consensus; same-basis historical and peer forward P/E for the 14x; 2027–28 members × PMPM path.

## Response to GPT review (comment 7614783087)
| # | Point | Status |
|---|---|---|
| 1 | State the PMPM growth period; 6.5M is a conservative scenario | **Done.** $1,578 = Q3-26 $1,477 × 1.045^1.5 (Q3-26 to FY28 mid-year), labelled a scenario assumption; two full years would give $1,613. 6.5M labelled conservative, not company guidance (one-pager, CSV, valuation.py). |
| 2 | Show the hurdle multiple up front | **Done.** On Base $38.11, $3.54 dividend and $425.25: 10% total return needs ~12.2x, 15% ~12.7x (0%: ~11.1x). Now in the HUM recommendation and in hum_bridge_and_sensitivity.csv. Recommendation says explicitly that we do not claim mispricing while 14x and post-12/10 consensus are unverified. |
| 3 | ThesisBoard pre-commitment records | **Done.** thesisboard_precommit.md: HUM (rates/medical cost, valuation gate) and FTNT (valuation alone is not a short; wait for quantifiable FY27/28 earnings below consensus). Outcomes Pending; no screenshot or Page marked final. |

## Response to GPT review (comment 7615165977)
| # | Point | Status |
|---|---|---|
| 1 | "Q3-26 to FY28 mid-year" is not exactly 1.5 years | **Done.** One-pager now says only that FY28 PMPM $1,578 is a scenario assumption anchored on Q3-26 $1,477; in valuation.py and the CSV the 1.5 is labelled a model-convention exponent, not a calendar span. Numbers unchanged. |
| 2 | ThesisBoard records are repo drafts, not entered in the app | **Done.** Stated at the top of thesisboard_precommit.md. |
