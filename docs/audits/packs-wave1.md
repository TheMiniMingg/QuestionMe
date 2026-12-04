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

## Pass 2: depth, the traps each topic was missing

Pass 2 asked, for each pack, which mistakes an experienced practitioner would look for
that the pack could not yet recognise. Each addition follows the pass 1 rules: at least
two independent sources per claim, and a stated basis for every new trigger. Market rules
were read on the regulator's or exchange's own pages in December 2026; classic papers and
books were checked against their bibliographic records.

### What was added

| Pack | New knowledge | New checks |
| --- | --- | --- |
| core_reasoning | A new note, `judgement_traps`: outcome bias, hindsight bias, the conjunction fallacy (five steps at 80% each come to about 33%), regression to the mean, Goodhart's law, sunk cost and escalation, anchoring, confounding, survivorship in evidence, and overconfident ranges. | FIN-CR-007: a thesis needs three or more conditions to hold and states no joint probability. |
| execution | The short-sale price test (Rule 201: a 10% fall from the prior close restricts short sales at or below the bid for the rest of that day and the next, and the restriction carries into extended hours); T+1 settlement since May 28, 2024; extended-hours risks (FINRA Rule 2265) and 23-hour exchange trading, where a trade after 8:00 p.m. generally carries the next day's trade date; the 2024 half-cent tick and lower access-fee cap, deferred again in June 2026 to November 2027. | FIN-EX-013: short sales with no handling of the price test. FIN-EX-014: orders outside regular hours with regular-hours rules. |
| derivatives | AM settlement of standard SPX options (last trade the day before, settlement on the opening quotation, which can fall outside the day's range) and Cboe's new AM-settled weeklies; European exercise and cash settlement of index options; put-call parity for hard-to-borrow stocks; sticky strike against sticky delta; the variance risk premium. | FIN-DV-015: AM-settled index options held into settlement with no plan for the gap. |
| backtesting | Same-bar fills (a signal from a bar's close cannot trade at that close); borrowing fees, locates and recalls for short positions; price against total return; variance drain and leveraged-fund decay. | FIN-BT-011: fills at the price the signal was computed from. FIN-BT-012: strategy and benchmark count dividends differently. FIN-BT-013: short positions with free, always-available borrow. |
| data_integrity | Ticker changes and reuse, joins on permanent identifiers, and vendor errors around delistings; event time against processing time for late data. | FIN-DI-012: late records counted in the period they arrived. |
| math_numerical | Cancellation in the one-pass variance formula (Welford); log-sum-exp overflow; summation error growth with Kahan and pairwise summation; seeds and independent parallel random streams; randomised quasi-Monte Carlo for an error estimate. | None: these are knowledge for existing checks and exams. |
| probability | Choices made after seeing the data inflate false positives as multiple tests do (forking paths). The block bootstrap was already covered. | None. |

FIN-DI-005's basis cited the data validation paper (Breck et al. 2019) for corporate
actions, which it does not discuss; it now cites Ince and Porter (2006) on vendor data
errors around such events (check 0.1.1).

### Precision notes

* The overnight trade-date rule (a trade after 8:00 p.m. Eastern generally carries the
  next calendar day's trade date) is stated only on FINRA's investor page; the rest of
  that bullet is corroborated by NYSE Arca's memo.
* Rule 201's trigger counts only regular-hours trades, but the restriction applies
  whenever quotes are disseminated, including extended hours (SEC staff FAQ 2.1).
* The new AM-settled weekly SPX series (SPXO) was read from a Cboe notice whose text was
  partly summarised by the fetch tool; the bullet names the series without its dates.
* Cboe's SPX specification page refuses automated reads, so SPX settlement rests on
  Cboe's index options guide and SOQ methodology and CME's AM/PM explainer.
* Pass 2 did not add a check for the ordinary bootstrap on dependent data: FIN-PS-003
  and the existing block-bootstrap note cover it.

### Provenance by pack (after pass 2)

| Pack | Claims (pass 1 → 2) | Claims with 2+ independent sources | Sources | Checks |
| --- | --- | --- | --- | --- |
| core_reasoning | 15 → 25 | 25 | 18 → 37 | 6 → 7 |
| probability | 89 → 90 | 90 | 108 → 110 | 25 |
| derivatives | 41 → 46 | 46 | 37 → 47 | 14 → 15 |
| backtesting | 27 → 31 | 31 | 36 → 43 | 10 → 13 |
| data_integrity | 17 → 19 | 19 | 28 → 30 | 11 → 12 |
| execution | 26 → 31 | 31 | 41 → 51 | 12 → 14 |
| math_numerical | 46 → 50 | 50 | 43 → 51 | 13 |

Pack versions: probability 0.4.0, the other six 0.3.0.

## Pass 3: does QuestionMe understand what it is questioning

Every wave 1 check (99) was read with its facts, trigger, finding and question side by
side, asking four things: does the question ask about what the trigger actually found;
can the trigger fire on a system that is fine (a false alarm); can it miss the problem it
is named for; and would a model filling in the facts read each description the same way.
The exam families were read for whether an item can be answered from its wording without
understanding the idea.

### Questions that asked about something else

| Check | Problem | Now |
| --- | --- | --- |
| FIN-CR-004 | Fires when either the alternatives or the outside view are missing, but asked only about alternatives. | Asks what makes the decision worth doing against doing nothing, a simpler expression of the view, and how similar past decisions turned out. |
| FIN-PS-006 | Fires when calibration was never checked, but asked as if it were already known to be off. | Asks what should happen if the scored calls show the probabilities run high or low. |
| FIN-MN-008 | Fires on float equality tests too, but asked only about totals reconciling. | Asks which amounts must match the broker to the cent or the tick, kept in decimals or compared with a tolerance. |
| FIN-MN-011 | The finding is a convention mismatch; the question asked whether the rate was a convenient proxy. | Asks whether every rate should be converted to one convention where it enters the system, and which. |
| FIN-MN-012 | The finding is the approximation error; the question asked whether larger stress moves should be added. | Asks whether an estimate that misses full revaluation by this much is close enough for the moves that matter. |
| FIN-MN-013 | Asked which option quotes to trust, though the density can come from a kernel estimate or a model. | Asks which probabilities drive decisions and whether they lean on the tails, where the data says least. |

### False alarms removed

| Check | Problem | Now |
| --- | --- | --- |
| FIN-BT-005 | Fired on every new strategy, because there are no fills yet to check the cost model against. | New fact `real_fills_available`: costs must still be modelled, but the fill check is asked only once fills exist (0.2.0). |
| FIN-DI-001 | A review run at the weekend would find a feed days "stale". | When the market is closed, the age is measured at the last time the feed was due to update (the freshness calculation's `now`), so closed hours do not count. |
| FIN-DI-004 | Treated UTC timestamps as wrong (UTC is a fixed offset) and demanded an exchange calendar from code with no session logic. | UTC or an IANA zone is fine; only a fixed local offset or a naive time fires. The calendar is required only where `session_logic_present` (0.2.0). |
| FIN-DI-011 | Fired on any code that does not declare units, which is nearly all code. | Fires on a mismatch, or on an undeclared field whose values fit two readings (0.05 as 5% or 0.05%) (0.2.0). |
| FIN-EX-004 | Applied to orders near the close, though the trigger is about the open only. | Applies to the open only. |
| FIN-PS-018 | Compared an effect "per trade or per period" with a cost per trade, and an effect already net of costs would be charged twice. | The effect is per trade and before costs. |

### Problems the checks could miss

* **FIN-EX-003** fired on market orders only. A stop order becomes a market order once its
  stop price is reached, so a stop on an option fills at whatever the quote allows. Stops
  now fire too; a stop-limit does not (0.2.0).
* **FIN-DV-008** checked the option quote's age and spread but not whether the underlying
  price came from the same moment. An option quote at 4:15 p.m. against a 4:00 p.m. close
  is a common case. New fact `underlying_time_gap_seconds`; design choice 60 seconds.
  Wallmeier (2024) finds that a one-minute gap (OptionMetrics records option prices at
  3:59 p.m.) already adds artificial variation to implied volatility spreads, and Boyle,
  Byoun and Park (2002) find a significant implied volatility bias from the lead-lag
  between the S&P 500 and its options. Hentschel (2003) adds that small price errors
  become large implied volatility errors, most of all far from the money (0.2.0).

### A claim corrected

The premortem bullet in `core_reasoning` cited Mitchell, Russo and Pennington (1989) for
"surfaces risks that ordinary review misses". The wave 2 audit read the paper's abstract,
which does not say that: certainty framing changed the explanations people gave, and
setting the event in the past or the future made little difference. The bullet is now
two: the technique (Klein 2007; Kahneman 2011, ch. 24), and the disagreement between
Klein's popular "30% more reasons" and what the cited experiment reports.

### Exams

* **CR-EX-01** (find the linchpin): the linchpin was the only requirement written without
  an "or", so it could be found from the wording alone. Every requirement now has a
  fallback in the same shape; the linchpin's fallback is ruled out by another listed
  premise, and some conditions are restated in other words, so neither "the one without
  an or" nor "the fallback that is not a listed premise" gives the answer.
* **CR-EX-04** (is the call falsifiable): the words "wrong if" and "judged" gave the
  answer. Some calls now carry vague stand-ins ("wrong if it falls a long way", "judged in
  due course") that use the same words but name no level or date.
* The other wave 1 families present a claim and ask for the calculation that tests it;
  none could be answered from the wording, and they were left as they are.

### Read and left as they are

* FIN-PS-010 asks only above a lie factor of 1.5 or below 0.67, wider than Tufte's 0.95
  to 1.05; the basis already says this is a design choice and why.
* FIN-PS-022 picks stress days by the market, and `tail_risk` already notes that
  correlation measured on extreme days is biased even when nothing changed.
* FIN-PS-016 divides by the number of predictors; the trigger engine returns
  "insufficient context" for a zero denominator rather than failing.
* FIN-MN-008's scan counts an exact comparison with 0.0 used as a guard: kept, because a
  computed value can miss zero by a rounding error.

### Audit of the pass 3 fixes

Each changed fact was traced to the calculation that fills it. FIN-DI-001's
`data_age_minutes` is read straight from the freshness calculation, which measures
wall-clock age from its `now` input, so the first wording (count only the minutes the
feed was due to update) could not take effect. The description now says to measure at
the last time the feed was due to update when the market is closed. FIN-PS-018's
`effect_per_trade` comes from the effect-size calculation, which takes per-trade returns
and subtracts the cost itself, consistent with "before trading costs".

### Provenance by pack (after pass 3)

| Pack | Claims (pass 2 → 3) | Claims with 2+ independent sources | Sources | Checks |
| --- | --- | --- | --- | --- |
| core_reasoning | 25 → 26 | 26 | 37 | 7 |
| probability | 90 | 90 | 110 | 25 |
| derivatives | 46 → 47 | 47 | 47 → 50 | 15 |
| backtesting | 31 | 31 | 43 | 13 |
| data_integrity | 19 | 19 | 30 | 12 |
| execution | 31 | 31 | 51 | 14 |
| math_numerical | 50 | 50 | 51 | 13 |

Pack versions: probability 0.5.0, the other six 0.4.0.

## Pass 4: consistency with the calculations and the other packs

### Facts traced to the calculations that fill them

The review loop fills a check's fact from any calculation result whose output field has the
same name, and that value wins over the model's reading. Every wave 1 fact was traced to
the calculations its check names, and each match was read against the calculation's code
for units and definitions.

* **FIN-EX-004** asked for `spread_vs_midday`, which no calculation outputs, so it could
  be filled only by the model writing its own code. The intraday spread profile already
  outputs `opening_vs_rest_ratio` (the first 15 minutes against the rest of the session);
  the check now reads that (0.2.0).
* **FIN-PS-009** told the model to use absolute values for the largest observation's
  share, but the contribution breakdown that fills the fact divides the largest value by
  the plain total. The description now states the calculation's definition (0.1.1).
* **FIN-DI-001**'s age is measured from the freshness calculation's `now` (found while
  auditing pass 3; fixed in PR 69).
* **FIN-DV-002** and **FIN-DV-013** now say how the calculation measures them: the nearest
  short strike in one-standard-deviation moves to the expiry close, and strike distance
  from the forward rather than spot (0.1.1 each).
* Units agree everywhere else: spreads are fractions of mid in both the calculations and
  the thresholds (0.2, 0.05); Expected Shortfall over VaR is computed at 99%, the level
  FIN-PS-020's basis uses; stress days are the market's worst 5%, as FIN-PS-022 says;
  recent volatility uses 20 periods (FIN-PS-014); weights are resampled 200 times
  (FIN-MN-003); solvers start from 10 points (FIN-MN-004); Greeks are bumped by 1e-2 to
  1e-4 (FIN-MN-007); a losing streak is extended by two losses (FIN-PS-025).
* New test `tests/packs/test_wave1_calc_facts.py` lists the 104 facts in 60 checks that
  calculations fill, and fails if a name changes on either side or a new calculation-filled
  fact appears without being listed.

### Overlaps with wave 2 and 3 checks

* **FIN-DI-012** (added in pass 2) duplicated `data_engineering`'s FIN-DE-006: both fire on
  late records counted in the wrong window and ask nearly the same question. FIN-DI-012 is
  removed; the knowledge bullet on event time against processing time stays.
* **FIN-BT-010** and `market_regimes`' FIN-MR-010 had the same trigger (short a tail, no
  stress period in the history) and both asked whether the loss could be survived.
  FIN-BT-010 is now about what its title says: it fires only when the returns are credited
  as skill or edge, and asks whether, with the stress loss counted as the price of the
  return, it should be judged against a plain way of selling the same risk (0.2.0).
  Sizing stays with FIN-MR-010.
* Read and kept, because each needs different evidence and asks a different question:
  FIN-DI-004 (time zones and calendar in the code) with FIN-IO-002 (runs observed on
  closed days) and FIN-EX-006 (early closes); FIN-DI-006 (duplicates in the store) with
  FIN-IO-004 (a job run twice); FIN-EX-005 (halts) with FIN-MR-011 (stops assumed to fill at
  the stop); FIN-PS-006 (forecasts never scored) with FIN-ML-007 (scores measured as
  miscalibrated); FIN-PS-024 (growth and loss-limit risk at the planned size) with
  FIN-OM-007 (a stake above Kelly).

### Earlier fixes rechecked

* The wave 1 provenance tests pass: every claim has two independent sources, every check
  has a basis, and every trigger number appears in its basis. Every source in each pack is
  cited at least once, and every citation resolves to the pack or one it depends on.
* Overnight trading was re-read two days before launch. The SEC's approval of LULD Plan
  Amendment 27 (Release 34-106042, August 5, 2026) sets the overnight bands as the
  execution notes state (9:00 p.m. to 4:00 a.m. Sunday to Thursday nights; 20% beyond the
  lower and higher of the official close and an evening last sale; $1.00 and $3.00
  minimum widths; scaled by leverage; no pause, trades and quotes outside the band
  blocked; a halted stock does not reopen overnight), and law-firm and industry notes
  from November 2026 confirm the December 6, 2026 start. The evening reference sale moved
  from 7:45 to 7:30 p.m. in October; the note says "an evening last sale" and stays right
  either way.
* Two trade-date conventions apply after 8:00 p.m.: exchanges date trades from 9:00 p.m.
  to midnight as the next day, and trade reporting facilities roll at 8:00 p.m. The note's
  "generally carries the next calendar day's trade date" covers both.
* The options disclosure document was listed as the 2022 edition. OCC's page says the
  current edition took effect on June 3, 2024 (the June 2024 ODD, with a one-page
  supplement for holders of the March 2023 edition), so the source now names that
  edition. The bullets that cite it make claims every edition has carried.
* Two exercise notes gained a second readable source. The OIC exercise FAQ says the
  chance of call assignment rises as an ex-dividend date nears, so it now sits beside
  Hull and Merton on the early-exercise note. The pin-risk note now also cites FINRA's
  5:30 p.m. exercise cut-off, the rule that lets holders decide after the close.

### After four passes

| Pack | Version | Claims | Claims with 2+ independent sources (before the audits) | Sources (before → now) | Checks (before → now) | Exam families |
| --- | --- | --- | --- | --- | --- | --- |
| core_reasoning | 0.4.0 | 26 | 26 (2 of 15) | 8 → 37 | 6 → 7 | 4 |
| probability | 0.6.0 | 90 | 90 (22 of 89) | 68 → 110 | 25 | 19 |
| derivatives | 0.5.0 | 47 | 47 (20 of 41) | 27 → 50 | 14 → 15 | 8 |
| backtesting | 0.5.0 | 31 | 31 (9 of 27) | 22 → 43 | 10 → 13 | 5 |
| data_integrity | 0.5.0 | 19 | 19 (4 of 17) | 14 → 30 | 11 | 5 |
| execution | 0.5.0 | 31 | 31 (7 of 26) | 19 → 51 | 12 → 14 | 5 |
| math_numerical | 0.4.0 | 50 | 50 (18 of 46) | 32 → 51 | 13 | 13 |
