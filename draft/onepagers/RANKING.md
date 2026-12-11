# Candidate ranking (Round 4, draft for GPT review) — as of 2026-12-10 close

**Bottom line: the evidence supports one pitch-worthy name, and only conditionally.** HUM is the best idea, but at $425 it is a Watch with a defined Long trigger, not a buy today. FTNT is the second-best document, as a low-conviction short that partly fails our own "not just the multiple" rule. GILD and CSX are Pass at current prices.

| Rank | Ticker | Call | Prob-weighted 12m | Bull / Bear | Variant in one line | Dated test |
|---|---|---|---|---|---|---|
| 1 | **HUM** | Watch → Long on trigger | +7% | +44% / −42% | Price discounts ~14% of the 2028 Stars-driven recovery; the debate is how much of the formula-driven bonus passes through to EPS | 2028 Advance Notice (Jan–Feb 2027); Q4 call + 2027 guide (Feb 2027) |
| 2 | **FTNT** | Short, low conviction | −16% (stock) | +13% / −43% | Price implies ~19%/yr FCF growth for a decade; consensus models ~11.5% 2027 revenue growth, with price-driven billings and a maturing refresh cycle | Q4 / FY27 guide (~3 Feb 2027) |
| 3 | GILD | Watch / Pass | −5% | +19% / −33% | No variant: growth is real but already priced (~17.6x FY27, +47% in a year) | FY27 guide (Feb 2027) |
| 4 | CSX | Pass | −2% | +29% / −33% | No variant: ~half of Q3 revenue growth was fuel; price implies ~2x historical growth | FY27 guide (Jan 2027) |

## Why these two
- **HUM** has the only variant that rests on an operating driver we can check, not on a multiple. The Stars uplift is formula-driven (95% of members in ≥4-star plans for bonus year 2028, vs 20%). The open question, pass-through, gets answered in public within about three months.
- **FTNT** has the best payoff shape on our numbers for a short (bear −43% vs bull +13%), and a hard, dated test in the FY27 guide.

## Why #1 beats #2
1. **Kind of disagreement:** HUM's debate is about earnings (how much of a known bonus reaches EPS). FTNT's is mostly about the multiple: consensus already expects deceleration, and the price has ignored that for a year. Our process rule is to stop when the disagreement reduces to the multiple. HUM passes that rule; FTNT only partly does.
2. **Evidence quality:** HUM's key input (Star ratings) is already published by CMS. FTNT's key input (post-refresh demand) is a forecast.
3. **Fighting the tape:** FTNT sits in the 90th momentum percentile, and momentum was the one signal our backtest found consistently positive (though not significant). A short fights that.
4. **Against HUM:** its payoff is symmetric at today's price (±43%), so it needs a trigger. FTNT's asymmetry is better. Ranking HUM first is a judgement that **evidence quality beats payoff shape**. GPT: please challenge this.

## Weakest assumption of each finalist
- **HUM:** that the 2027 cost trend of the ~25% new-member cohort normalises (adverse selection), so that a ≥2.5% MA margin in 2028 is reachable. Secondary: FY28 consensus ($37.8) is from a single secondary source.
- **FTNT:** that the multiple compresses even though consensus growth is already modest. The stock roughly doubled in 2026 while estimates moved little.

## Why the other two are out
- **GILD:** best business of the four, but no gap between our view and the price. The $1.5B 2028 Biktarvy cut is disclosed and modelled; prevention growth is visible; ~17.6x FY27 after +47%. Base −4%. Revisit if the FY27 guide puts Yeztugo at ≥ $2B, or near ~$135.
- **CSX:** the screen read "accelerating fundamentals", but management attributes about half of Q3 revenue growth to fuel surcharges. The price already implies about twice the 5-year growth rate. Merger optionality is not a thesis.

## Link to the quant work (appendix only)
All four came from a screen whose only robust finding was negative ("price looks too pessimistic" earned nothing). Two of the four leads (GILD, CSX) turn out to be priced for their fundamentals; one (FTNT) flips from a long lead to a short idea. This is consistent with the screen being a lead generator, not a signal. That point goes in the appendix, not in the thesis.

**Files:** `en/*.md` (source), `pdf/*.pdf` (one page each), `valuation.py` → `valuation_scenarios.csv`.
