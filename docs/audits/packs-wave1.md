# Wave 1 pack audits (2026-12-04)

MiniMe asked for four audits of every pack, done by three threads (one per wave), so that
QuestionMe understands what it is supposed to question before it questions anyone else.
This log covers the seven wave 1 packs: core reasoning (0), probability (1), derivatives
(2), backtesting (3), data integrity (4), execution (17) and math and numerical methods
(30). Each pass reads the previous passes and re-checks their fixes.

Rules MiniMe set during the audit, and how they are enforced:

* **Two independent sources per claim.** Every knowledge bullet cites at least two
  sources that agree. `under_corroborated()` (PR #55) counts sources that share an author
  once, even through a chain of co-authors; `tests/packs/test_wave1_provenance.py` fails
  on any wave 1 bullet below two. The allow-list for single-source primary law is empty.
* **Where every number comes from.** Every check's `[trigger] basis` (PR #52) cites the
  sources for its rule and states every threshold in the trigger. A threshold that is
  QuestionMe's own judgement says `Design choice:` and gives the reasoning. The wave 1 test
  fails when a number in a trigger (other than 0 and 1) is missing from its basis.
* **Disagreement is written down**, with the authoritative source followed.

Sources were found and read for the claim each supports (web search, December 2026).
Book chapters are cited with a locator, such as `[@hull-2021, Volatility smiles chapter,
appendix]`, where the chapter could be confirmed; otherwise the book is cited without one.

## Pass 1: accuracy against primary sources

### Errors found and fixed

| # | Pack | What was wrong | Fix |
| --- | --- | --- | --- |
| 1 | backtesting | McLean and Pontiff (2016) was misread. | Restated: 97 predictors; returns about 26% lower out of sample before publication (an upper bound on data mining) and about 58% lower after publication. Later work confirms the US decline; outside the US it is weaker (Jacobs and Müller 2020). |
| 2 | backtesting | Filing deadlines listed only the 10-K. | Added 10-Q deadlines (40 or 45 days) and that the acceptance time, not the period end, is when data becomes usable. Added the SEC's May 2026 proposal for optional semiannual Form 10-S (still a proposal), which would leave some fundamentals updated twice a year. |
| 3 | execution | The Limit Up-Limit Down bullet said the price can "stay outside the band" and omitted tiers and hours. | Rewritten from the LULD Plan: bands around the 5-minute average, no trades outside the band, a 5-minute pause after 15 seconds at the band, doubled bands in the last 25 minutes for Tier 1 and Tier 2 stocks at or below $3.00 and no doubling at the open since Amendment 18 (February 24, 2020; Cboe and Nasdaq notices). |
| 4 | probability | Longin and Solnik (2001) was cited for a claim the paper does not make. | Trimmed to what it shows (correlation rises in bear markets, not bull markets), plus Ang and Chen (2002); added that correlations conditioned on high volatility are biased upward (Boyer, Gibson and Loretan 1999; Forbes and Rigobon 2002), so FIN-PS-022 asks about the conditioning too. |
| 5 | probability | FIN-PS-021 fixtures used Kupiec p-values that did not match their exceedance counts. | Recomputed: 14 vs 5 expected gives 0.0009; 5 vs 1 in 100 days 0.004; 0 vs 5 0.0015. Check 0.1.1. |
| 6 | data integrity | FIN-DI-006's finding read "{ingest_idempotent} means idempotent", which rendered as nonsense. | Reworded. Check 0.1.1. |
| 7 | derivatives | FIN-DV-001 compared the dividend with the option's whole time value before the ex-date, so it flagged early assignment that would not happen (and missed the real condition). | Rebuilt on the calculation `options.dividend_early_exercise`: it triggers only when exercise before an ex-date is optimal, that is when the dividend exceeds the time value left after the ex-date. Added Hull's bound: never optimal while the dividend is below K(1 - e^(-r t)). Check 0.2.0. |
| 8 | derivatives, execution | The early-close exercise deadline was stated as a one-off date. | Stated as the rule: FINRA Rule 2360(b)(23)(A)(viii) moves the deadline to 1 hour 30 minutes after an announced early close (2:30 p.m. Eastern on November 27, 2026), corroborated by Regulatory Notice 10-36. |
| 9 | math | "Python's decimal module does exact decimal arithmetic" overstated it. | Decimals such as 0.10 are exact, but results round to a set precision (28 significant digits by default) under a chosen rule. |
| 10 | probability | The MGF bullet implied heavy-tailed distributions lack finite moments in general. | Precise version: the Student-t with v degrees of freedom has infinite moments of order v and above; the lognormal has all moments finite but no MGF, so matched moments do not pin down a heavy-tailed distribution. |
| 11 | execution | "LULD applies only during regular trading hours" goes out of date on December 6, 2026. | The SEC approved the plan's 27th amendment on August 5, 2026 (Release 34-106042): static overnight price bands from 9:00 p.m. to 4:00 a.m. Eastern, 20% beyond the official close or an early-evening last sale (minimum $1.00 or $3.00, scaled for leveraged products), no automatic pause, trades and quotes outside the band blocked. NYSE Arca's memo RM-26-08 (November 10, 2026) agrees and gives the start date. Pre-market and after-hours sessions still have no bands. The reference-sale time moved from 7:45 to 7:30 p.m. under a temporary 29th amendment, so the bullet does not state it. |
| 12 | execution | The Rule 605 bullet gave no dates or threshold. | Added: brokers with 100,000 or more customer accounts; compliance moved from December 14, 2025 to August 1, 2026 (Release 34-104147), first reports for August 2026 data due by the end of September 2026. The threshold is verbatim in the April 2026 exemptive order (34-105136); the adopting release (34-99679) was read only in part, through a summary that gives the same figure. |
| 13 | data integrity | "Data validation for machine learning" (SysML 2019) was keyed and listed with Polyzotis first. | The paper lists Eric Breck first: renamed `breck-et-al-2019` with the paper's author order and a link to the paper (reported by the wave 2 audit). Wave 2's data engineering and ML packs cite it through their dependency, so their two references were renamed in the same change. Breck co-wrote `breck-et-al-2017`, and the shared-author rule already counted the two papers as one source. |

### Claims made more precise or given the other side

* Trading costs: estimates differ by trader; large institutions measure costs well below
  academic estimates (Frazzini, Israel and Moskowitz 2018), so the cost model should match
  who trades.
* Factor hurdles: Harvey, Liu and Zhu's t of about 3.0 is now beside Chordia, Goyal and
  Saretto (2020), and the disagreement from Jensen, Kelly and Pedersen (2023), who find
  most factors replicate. The hurdle prompts a question about how many variants were tried;
  it does not prove a strategy false.
* Five-factor model: restated as what matters for a backtest (profitability and
  investment factors explain alpha that a three-factor check leaves), with the q-factor
  model as the second source.
* Correlation: also depends on the marginal distributions and changes under monotone
  transformations, unlike rank correlations and copulas.
* Nearest correlation matrix: Higham's alternating projections or Rebonato and Jäckel's
  angle parametrisation.
* Exchange holidays: early closes are typically 1:00 p.m. Eastern; time zone rules
  themselves change, so the tz database has to be current; EDGAR may block clients that
  exceed 10 requests per second.

### Thresholds that are judgement calls

Every trigger now says which of its numbers are published and which are QuestionMe's
choice. Notable ones:

* FIN-PS-010 (chart distortion) asks only for a lie factor above 1.5 or below 0.67. Tufte
  calls anything outside 0.95 to 1.05 substantial; the wider band keeps chart-reading
  noise from triggering it. To revisit in pass 3.
* FIN-PS-016 keeps Peduzzi's 10 events per predictor; Vittinghoff and McCulloch (2007)
  find 5 to 9 often adequate, so the check clears when the model is validated out of
  sample.
* FIN-PS-005 flags excess kurtosis above 1.0 or absolute skew above 0.5: about three
  sampling standard errors from normal with 250 daily returns.
* FIN-PS-020 flags ES/VaR above 1.3; a normal distribution gives about 1.15 at 99%.
* FIN-DV-012 flags hedge correlation below 0.8: such a hedge removes under 64% of variance.

### Provenance by pack (after pass 1)

| Pack | Claims | Claims with 2+ independent sources | Sources (before → after) | Source types after | Checks | Checks with a numeric threshold | Bases with a design choice |
| --- | --- | --- | --- | --- | --- | --- | --- |
| core_reasoning | 15 | 15 (was 2) | 8 → 18 | 9 papers, 6 books, 3 guides and standards | 6 | 0 | 4 |
| probability | 89 | 89 (was 22) | 68 → 108 | 70 papers, 35 books, 2 regulator, 1 guide | 25 | 20 | 17 |
| derivatives | 41 | 41 (was 20) | 27 → 37 | 24 papers, 7 books, 3 regulator, 2 exchange, 1 guide | 14 | 5 | 5 |
| backtesting | 27 | 27 (was 9) | 22 → 36 | 25 papers, 5 data docs, 3 regulator, 2 books, 1 guide | 10 | 1 | 1 |
| data_integrity | 17 | 17 (was 4) | 14 → 28 | 11 papers, 7 docs, 3 books, 3 regulator, 2 exchange, 2 standards | 11 | 0 | 0 |
| execution | 26 | 26 (was 7) | 19 → 41 | 17 papers, 12 regulator, 8 exchange, 4 books | 12 | 5 | 5 |
| math_numerical | 46 | 46 (was 18) | 32 → 43 | 21 papers, 18 books, 2 docs, 2 standards | 13 | 9 | 9 |

Nothing was removed for lack of a source: every claim found a second independent source
once it was stated precisely. Eight claims were reworded to what the sources support, and two market rules that
changed in 2025 and 2026 were brought up to date (rows 11 and 12).
Pack versions: core_reasoning, derivatives, backtesting, data_integrity, execution and
math_numerical 0.2.0; probability 0.3.0.
