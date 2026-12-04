# Wave 2 pack audits (2026-12-04)

MiniMe asked for four audits of every knowledge pack ("Make sure everything in the packs is
accurate, advanced, and everything is verified properly. The scary part is QuestionMe not
understanding what it's suppose to be questioning"), then added three rules the same
morning: every claim needs **at least two independent sources that agree**, each actually
read, with nothing resting on model memory; every threshold says where it comes from; and
the topic areas must be extensive and accurate at their core, with the model filling in the
rest. This log covers the 15 wave 2 packs (171 checks, 272 knowledge claims at the start):

| Pack | Prefix | Domain |
| --- | --- | --- |
| portfolio_risk | FIN-PR | 5 |
| own_process | FIN-OP | 6 |
| earnings_events | FIN-EE | 7 |
| options_flow | FIN-OF | 8 |
| fixed_income | FIN-FI | 9 |
| macro | FIN-MA | 10 |
| game_theory_behavior | FIN-GB | 11 |
| politics_policy | FIN-PP | 15 |
| market_regimes | FIN-MR | 17 |
| software_security | FIN-SW | 21 |
| ai_llm_engineering | FIN-AI | 22 |
| data_engineering | FIN-DE | 23 |
| system_design | FIN-SD | 25 |
| ml_data_science | FIN-ML | 28 |
| modeling_model_risk | FIN-MO | 29 |

The four passes, each with a fresh angle and each re-checking the fixes before it:

1. **Accuracy and provenance**: every fact, formula, threshold and regulatory claim against
   primary sources read on 2026-12-04; two independent sources per claim.
2. **Depth**: is it advanced enough for an expert; which traps are missing.
3. **Understanding**: do triggers, questions and exams test comprehension rather than
   keywords; where do they misfire on legitimate cases or miss real ones.
4. **Consistency**: calc registry, other packs, and every earlier fix re-verified.

Only the mock model was used. No private or Mingstreet data is in any pack.

## Pass 1: accuracy and provenance

### 1a. Thresholds, calc-fed facts and dated claims

**Where thresholds come from.** Before the audit, nothing recorded whether a trigger's
numbers came from a source or were a judgement call. The format now has `[trigger] basis`
(PR #52, shared with the wave 1 and 3 audits). All 171 wave 2 triggers have one. Six cite
the source that gives the number, each read for this audit:

| Check | Threshold | Source read |
| --- | --- | --- |
| FIN-MA-005 | curve signal needs a 24-month horizon | Bauer and Mertens, FRBSF Economic Letter 2018-20: inversions came "about a year or two before the onset of a recession" (added as a source) |
| FIN-MA-013 | a 6-month expected policy lag is too short | Havranek and Rusnak (2013): "The average transmission lag is 29 months" |
| FIN-MR-008 | bear state = market down over the past 24 months | Daniel and Moskowitz (2016): the bear indicator "equals 1 if the cumulative CRSP VW index return in the past 24 months is negative" |
| FIN-MR-009 | post-publication edge under half | McLean and Pontiff (2016): returns 58% lower after publication than in sample (read by the math audit) |
| FIN-PR-003 | leveraged ETF held past a few days | FINRA Notice 09-31: "typically are unsuitable for retail investors who plan to hold them for longer than one trading session" |
| FIN-SD-011 | over 1% of fanned-out runs late | Dean and Barroso (2013): with 100 servers at a one-second 99th percentile, "63% of user requests will take more than one second" |

The other 165 are labelled `Design choice:` with the reasoning, so a judgement call is never
presented as a sourced fact. Most are "one case is enough to ask" (a count above zero);
the numeric ones (for example 25% richer than history, 10% of the float, 50 scored outcomes)
say why that size matters. A new test (`tests/packs/test_wave2_provenance.py`) requires a
basis on every wave 2 check.

**Facts named after their calculation's output.** The review takes a fact straight from a
calculation only when the output key has exactly the fact's name; otherwise a model reads
the number out of evidence text cut to 600 characters. The math audit listed checks whose
own calculation already outputs the number under another name. Renamed (fact, trigger,
finding, reopen rules and fixtures together):

| Check | Was | Now (calculation output) |
| --- | --- | --- |
| FIN-EE-005 | rebalance_days_of_volume | days_of_volume (events.supply_demand_shock) |
| FIN-EE-006 | unlock_share_of_float | shock_share_of_float (events.supply_demand_shock) |
| FIN-PR-005 | replayed_max_drawdown | max_drawdown (risk.drawdown, positive decimal) |
| FIN-MA-009 | inflation_over_period | inflation (macro.fisher) |
| FIN-MR-005 | vol_ratio_now_to_calibration | recent_to_longrun_vol (timeseries.realised_volatility with the sizing volatility as vol_in_use) |
| FIN-OP-008 | calls_needed | n_needed (stats.power_analysis) |
| FIN-OP-011 | calls_scored, hit_rate | n (stats.calibration_table), base_rate (stats.brier_score) |
| FIN-ML-007 | calibration_error | expected_calibration_error (stats.calibration_table) |
| FIN-AI-012 | calibration_error, scored_outcomes | expected_calibration_error, n (stats.calibration_table) |

Left as they are, because the calculation outputs a different quantity: FIN-GB-008
`trades_counted` (risk_after_outcomes counts only trades in drawdown), FIN-EE-008
`max_oi_strike_share` (dealer_gamma_exposure's largest_strike_share is a share of gamma, not
of open interest), FIN-PR-003 `longest_holding_days`, FIN-GB-005 `independent_confirmations`
(effective_sample_size measures autocorrelation, not shared inputs). The provenance test
now pins 30 market and engineering checks' calc-fed facts to their calculation outputs, as
`test_wave2_fixed_income_macro.py` already did for the other four packs (plus MA-009 and
MR-005).

**Dated or wrong statements fixed so far.**

| Check | Finding | Fix |
| --- | --- | --- |
| FIN-MA-006 | The trigger text said 15bp was "less than a quarter of a typical move"; 15bp is 60% of a standard 25bp step. | "less than 15bp, well under one standard 25bp policy step". |
| FIN-MA-004 | The investigation projected "the Fed's balance sheet runoff". Runoff is no longer the plan: in December 2025 the FOMC judged reserves ample and the New York Fed has bought Treasury bills ("reserve management purchases", $40 billion a month from mid-December) to keep them there (New York Fed Teller Window, 2026-03-31). | Projects "the Fed's balance sheet plan: runoff, or reserve management purchases of bills". |

### 1b. Two independent sources per claim, each one read

**How the sources were checked.** Read-only research helpers looked up each claim's cited
sources and, where a claim had only one, looked for a second. Every report gives the page
that was opened and the exact passage that supports (or contradicts) the claim; nothing
was accepted from memory, and a source that could not be opened is marked that way. The
thread then checked each passage against the claim's current wording before recording
it. Where a source said less than the claim, the claim was cut back to what was read.
Primary sources were preferred: the paper itself (or its abstract page), the regulator,
the exchange, the official documentation.

**What "independent" means.** `under_corroborated()` (PR #55) counts sources that share
an author once, including through a chain of co-authors among the sources a claim cites;
authorless official pages count separately. Two papers from one research group are one
source. Two examples that mattered: Zinkevich's "Rules of ML" is not independent of the
data validation paper (Breck et al. 2019), and the Copeland, Duffie and Yang paper is
cited with the Fed's own note on September 2019, not with another Duffie paper.

**Result.** Every wave 2 claim and every check now cites at least two independent sources,
and at least two independent groups among them were read; the allow-lists in
`tests/packs/test_wave2_corroboration.py` are empty. "2+ read" counts only sources a helper
or this thread actually opened and quoted for this audit. The claim counts include the
pass 2 additions, and one claim was merged into another (see pass 4).

| Pack | Claims before | 2+ sources before | Claims after | 2+ sources after | 2+ read after | Checks (start -> end) | 2+ sources before | 2+ sources after | 2+ read after | Sources |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `portfolio_risk` | 17 | 11 | 17 | 17 | 17 | 11 -> 11 | 9 | 11 | 11 | 17 -> 33 |
| `own_process` | 16 | 7 | 17 | 17 | 17 | 11 -> 11 | 10 | 11 | 11 | 13 -> 28 |
| `earnings_events` | 15 | 9 | 16 | 16 | 16 | 10 -> 10 | 8 | 10 | 10 | 13 -> 37 |
| `options_flow` | 17 | 2 | 17 | 17 | 17 | 9 -> 9 | 8 | 9 | 9 | 13 -> 29 |
| `fixed_income` | 29 | 10 | 30 | 30 | 30 | 15 -> 15 | 15 | 15 | 15 | 26 -> 69 |
| `macro` | 24 | 5 | 26 | 26 | 26 | 13 -> 13 | 12 | 13 | 13 | 25 -> 53 |
| `game_theory_behavior` | 17 | 5 | 20 | 20 | 20 | 11 -> 11 | 10 | 11 | 11 | 16 -> 35 |
| `politics_policy` | 21 | 2 | 22 | 22 | 22 | 12 -> 12 | 10 | 12 | 12 | 20 -> 46 |
| `market_regimes` | 23 | 4 | 24 | 24 | 24 | 11 -> 11 | 10 | 11 | 11 | 23 -> 52 |
| `software_security` | 16 | 4 | 16 | 16 | 16 | 12 -> 12 | 9 | 12 | 12 | 14 -> 30 |
| `ai_llm_engineering` | 18 | 2 | 19 | 19 | 19 | 12 -> 13 | 7 | 13 | 13 | 16 -> 38 |
| `data_engineering` | 13 | 5 | 13 | 13 | 13 | 11 -> 11 | 9 | 11 | 11 | 11 -> 24 |
| `system_design` | 18 | 8 | 19 | 19 | 19 | 11 -> 11 | 9 | 11 | 11 | 13 -> 30 |
| `ml_data_science` | 14 | 5 | 15 | 15 | 15 | 11 -> 12 | 7 | 12 | 12 | 16 -> 30 |
| `modeling_model_risk` | 14 | 5 | 15 | 15 | 15 | 11 -> 11 | 10 | 11 | 11 | 11 -> 24 |
| **Total** | **272** | **84** | **286** | **286** | **286** | **171 -> 173** | **143** | **173** | **173** | **247 -> 558** |

Source types after the audit: 373 papers, 74 regulator and central-bank publications, 59
documentation pages, 29 practitioner guides, 20 textbooks and 3 exchange publications.

**Wrong, out of date or overstated, and fixed.** The main corrections (each now rests on
the sources named):

| Pack | What was wrong | Now |
| --- | --- | --- |
| fixed_income | "Investment-grade and high-yield bond ETFs traded at discounts of several percent in March 2020 because their holdings were marked from models." High yield did not; the discounts were not only stale prices. | Treasury, municipal and investment-grade ETFs: discounts peaking around 5% on average, up to 10%, none in high yield; the discounts reflected selling pressure (Haddad, Moreira and Muir; SEC staff report, October 2020). FIN-FI-013's reason follows. |
| fixed_income | A constant-duration fund "gets back to where it started after about D x rise / new yield years". | True for a single rise on a flat curve; repeated rises push both horizons out (CFA 2026 reading; Leibowitz, Bova and Kogelman 2014). |
| fixed_income | "A bond fund has no maturity date." | Most bond funds (Fidelity; FINRA). |
| macro | Copeland, Duffie and Yang cited as a 2021 working paper for "reserves were less ample than assumed". | Published in the QJE (2025); the September 2019 facts (SOFR above 5%, reserves down about $120 billion in two days on tax payments) come from the Fed's FEDS Note, and "less ample" is stated as the paper's argument. |
| macro | Revisions are "biased and predictable". | For many series; US GDP revisions were found largely unpredictable (Faust, Rogers and Wright 2005). |
| macro | ALFRED recovers a series "as known on any date". | Back to the earliest vintage it holds for that series. |
| macro | The Taylor rule bullet omitted that inflation also enters one for one. | The prescribed rate rises 1.5 points per point of inflation (Atlanta Fed; Board of Governors). |
| earnings_events | "Past announcement-day moves give a base rate" cited to a paper about the announcement return premium. | Announcement days carry far more information and volatility (Savor and Wilson; Beaver, McNichols and Wang 2018). |
| earnings_events | FIN-EE-002 (estimated event dates) cited Savor and Wilson, which is not about dates. | Johnson and So (2018): late-scheduled announcements bring worse news; Bagnoli, Kross and Watts (2002): prices fall at a missed expected date. |
| earnings_events | Related companies' news "is priced slowly". | True for customers and supplier industries; a same-industry peer's earnings move a stock at once and the market tends to overreact, then correct (Thomas and Zhang 2008). FIN-EE-009 follows. |
| earnings_events | Index inclusion premium stated without its decline. | Inclusion returns fell from 7.6% in the 1990s to 0.8% in the following decade (Greenwood and Sammon 2022). |
| earnings_events | Index-expiry volatility. | In the last hour, not over the whole day (Edwards 1988; Feinstein and Goetzmann 1988). |
| portfolio_risk | The 2009 SEC-FINRA leveraged ETF alert. | The SEC's 2023 updated bulletin (the old address redirects to it). |
| politics_policy | Section 301 China tariffs, the Entity List, Medicare drug negotiation, the 2011 debt-limit episode and merger waiting periods were stated as of 2024 or earlier. | Section 301 continued after the 2026 review; the Entity List affiliates rule is stayed to 10 January 2027; the first negotiated drug prices took effect on 1 January 2026; GAO's $1.3 billion cost and the 4-8bp yield rise in 2011 and 2013; 2026 HSR thresholds and the 15-day cash tender period. A new bullet gives the status of US tariff authorities as of December 2026. |
| politics_policy | Prediction markets are biased because they are "thin". | Long shots were overpriced in long-dated markets, and low-volume markets were less accurate (Berg, Forsythe, Nelson and Rietz; Page and Clemen). |
| game_theory_behavior | "Risk seeking in losses and risk averse in gains" as a general rule. | The fourfold pattern by probability, clearest in stated prices (Tversky and Kahneman 1992; Harbaugh, Krause and Vesterlund). |
| game_theory_behavior | Stop clusters "speed up trends". | Evidence from one bank's 1999-2000 order book and the October 2016 sterling flash crash (BIS), stated as a few cases. |
| options_flow | Dealer positioning and put/call evidence stated as current. | Most of the dealer-gamma evidence is from before 2020; unsigned put/call ratios predict only briefly. |
| software_security | Test coverage "predicts" fault detection. | The studies disagree (Inozemtseva and Holmes; Gopinath, Jensen and Groce; Kochhar, Thung and Lo), and assertion strength matters (Zhang and Mesbah). |
| system_design | "Logical clocks or a single sequencer give a safe order." | They give an order consistent with the messages exchanged, not the true order of events linked outside the system; the other option is to wait out a known clock-error bound (Lamport 1978; Spanner, 2012). |
| system_design | Feedback loops need "damping, a cap or a delay". | A delay is not a limit and can make feedback oscillate (Meadows; Astrom and Murray). |
| data_engineering | Feeds from one provider "share its errors", cited to a paper that does not discuss it. | Common-cause failure (IEC Electropedia, IEV 192-03-18) and the value of dependent information sources (Clemen and Winkler 1985). |
| ml_data_science | Shuffled vs blocked cross-validation and the value of ML in asset pricing. | Blocked CV is fine for stationary series only (Bergmeir and Benitez; Cerqueira, Torgo and Mozetic); the US out-of-sample R-squared is 0.40% at best, and gains shrink after costs (Gu, Kelly and Xiu; Avramov, Cheng and Metzker). "Purge" and "embargo" are named as Lopez de Prado's terms. |
| market_regimes | "A high-volatility regime and a calm one; regimes change the best allocation." | At least two regimes (four in one stock-bond study), and the allocation gain is large in some settings and small for all-equity portfolios. |
| own_process | "Across many fields... largely because experts are inconsistent." | Mostly health and human behaviour, partly because of inconsistency and poor integration (Grove et al.; Dawes). Algorithm aversion now sits beside algorithm appreciation (Logg, Minson and Moore). |
| modeling_model_risk | SR 11-7 as current US guidance. | SR 26-2 (17 April 2026) superseded it; the PRA's SS1/23 was updated in April 2026. |
| portfolio_risk | "The expected maximum drawdown grows with the length of the track record and with volatility relative to drift." | Depth scales roughly with one over the Sharpe ratio; it can only grow with the horizon, but slowly with positive drift (Rej, Seager and Bouchaud 2017; Landolfi 2026, a preprint). |
| portfolio_risk | FIN-PR-011: opposite bets "pay costs on both sides". | Only when they are held and traded separately; netting the trades avoids it (Devanathan, Bell, Rueter and Boyd 2026). |
| earnings_events | The index inclusion bullet rested on two 1986 papers nobody could open beside one read study. | Adds a Canadian reweighting that carried no information yet lifted prices 2.3% with no reversal (Kaul, Mehrotra and Morck 2000). |
| earnings_events | Comparing the implied event move with past moves, cited to a paper and a textbook. | Adds the evidence that straddles bought before announcements earned positive returns, most where past surprises were volatile (Gao, Xing and Zhang 2018). |
| options_flow | Option trade-signing accuracy (59% to 83%) rested on one study. | Stated as that study's result, inside the bullet on classification error that two other sources support. |
| fixed_income | Three factors explain "Treasury returns". | Treasury yield changes: 95% to 98% since 1978 in one Fed study (Bliss 1997). |
| fixed_income | Structural credit model: default "when asset value falls below the debt", cited to Merton and a textbook. | Adds that applied versions use the first time asset value falls below a default point (RBA 2015; Bank of England, Tudela and Young 2003). |
| fixed_income | Callable bonds, MBS, effective duration, barbells, carry, real against nominal, debt rollover, the term premium and bond funds rested on textbooks nobody could open. | Each now rests on read sources (Dunetz and Mahoney 1988; Mattey 2000; the OCC handbook; Ilmanen 1995 with the CFA reading; OMB M-26-09; the Fed's 2024 debt-servicing note; Cochrane and Piazzesi 2002; Leibowitz, Bova and Kogelman 2014). The carry break-even is stated as a first-order approximation. |
| ml_data_science | Blocked cross-validation gave "robust error estimates". | The study found more robust model selection; "stationary" is the later study's distinction. |

**Disagreements written down** rather than smoothed over: coverage against fault detection
(software_security), the drivers of the stock-bond correlation (market_regimes), algorithm
aversion against appreciation (own_process), whether factor returns survive costs and
publication (market_regimes, game_theory_behavior), the size of the Treasury
liquidity premium (fixed_income, macro), and how much information a beat of the consensus
estimate carries (earnings_events).

**Sources removed or replaced:** owasp-top10-2021 and owasp-llm-top10-2025 (superseded by
the 2025 and 2026 editions), sr-11-7 (superseded), aghajani-et-al-2019 (only the abstract
was readable and it did not support the claim), sec-finra-2009-leveraged-etfs (replaced
by the SEC's 2023 bulletin), and copeland-duffie-yang-2021 (now the published 2025 paper).
Shared entries were made identical to the copy in the pack that defines them first (for
example Amershi et al. 2019 and the SQS documentation now come from data_integrity).

**Sources not read.** 34 cited sources were not read for this audit, mostly textbooks (Fabozzi;
Tuckman and Serrat; Brealey, Myers and Allen; Hull; Grinold and Kahn; Hamilton; Hastie,
Tibshirani and Friedman; Casella and Berger; Sterman; Leveson) and older journal papers that
are paywalled or only scanned (for example Shleifer 1986, Harris and Gurel 1986, Merton 1974,
Litterman and Scheinkman 1991, Fama and Bliss 1987). They stay cited where they are the
standard reference, but every claim or check that cites one also cites at least two
independent sources that were read. Textbook citations were dropped from four fixed-income
checks and five bullets once read sources replaced them.

**New tests.** `tests/packs/test_wave2_provenance.py` now also requires that every number
in a trigger (other than 0 and 1) appears in its basis, and that every citation in a basis
is one of the check's sources. 57 bases were rewritten so that the trigger's numbers appear
as written (for example "more than 1 in 20 re-runs (a rate above 0.05)").

## Pass 2: depth

Is each pack advanced enough to question an expert, and which traps are missing? Each pack
was read against the failure cases an experienced practitioner would raise. Most were
already there (for example margin calls and forced selling, Kelly sizing, overlong context,
retry storms, lookahead in features). Twelve were missing. Each was added only after a helper
read at least two independent sources for it and quoted them, and the wording was cut back
wherever the sources said less:

| Pack | Trap added | Sources read |
| --- | --- | --- |
| own_process | Self-attribution: wins credited to skill and losses to outside causes, so confidence and trading rise after good returns. | Hoffmann and Post (2014); Gervais and Odean (2001); Statman, Thorley and Vorkink (2006) |
| earnings_events | Beating the consensus estimate is the norm (78% of S&P 500 companies on FactSet's five-year average, November 2026), partly because forecasts are walked down to beatable levels; judge a beat against the usual beat. | FactSet; Richardson, Teoh and Wysocki (2004); Matsumoto (2002); Bartov, Givoly and Hayn (2002) |
| options_flow | Same-day-expiry (0DTE) options are over half of SPX option volume (over 50% in 2023, a record 62.4% in August 2025), so a volume spike may be gone by the close. | ECB Financial Stability Review (November 2023); Cboe (2025) |
| fixed_income | Treasuries were illiquid in March 2020: the 10-year yield rose 64bp from 9 to 18 March while stocks fell, dealers could not absorb the selling, and the Fed bought about $1 trillion. | Vissing-Jorgensen (2021); He, Nagel and Song (2021); Duffie (2020); Federal Reserve FSR (May 2020) |
| macro | The payroll birth-death model can err badly when the trend turns; the benchmark corrects it later. | BLS (model page and FAQ); Pinheiro and Quinlan (2026) |
| macro | Appropriations lapses: in the 2025 lapse the October household survey was never collected, no October CPI headline was published and the advance Q3 GDP estimate was cancelled; a short 2026 lapse moved releases by two to five days. | BLS; BEA; FRED Blog (2026) |
| game_theory_behavior | The winner's curse, in auctions and in IPO allocations (Rock's model). | Thaler (1988); Kagel and Levin (1986); Beatty and Ritter (1986); Koh and Walter (1989) |
| system_design | Metastable failures: overload that persists after the trigger, held by retries or a cold cache; recovery needs load shed well below normal. | Huang et al. (2022, OSDI); Ulrich (2016, Google SRE) |
| ml_data_science | Seed noise: a single-run improvement may not be meaningful; compare over several seeds or splits. | Bouthillier et al. (2021); Henderson et al. (2018); Picard (2021) |
| modeling_model_risk | Many models fit about equally well yet disagree (Rashomon effect, equifinality, predictive multiplicity), so one fitted model understates model uncertainty. | Breiman (2001); Beven and Freer (2001); Marx, Calmon and Ustun (2020) |
| market_regimes | 5 February 2018: the VIX's largest one-day rise since 1987, a rebalancing feedback loop in volatility products, and an 84% loss in XIV. | BIS Quarterly Review (March 2018); Augustin, Cheng and Van den Bergen (2021) |
| ai_llm_engineering | Sycophancy: models tuned on human feedback tend to agree with a view the user states. | Sharma et al. (2023); Wei et al. (2023) |

**Cut back from the first draft.** The beat bullet does not say a beat carries no news,
because Bartov, Givoly and Hayn find meeting or beating is still rewarded, a little less
when it was likely managed, and that the reward predicts later performance. The 0DTE share
is of SPX volume only. The shutdown bullet says some data are missing for good, not just
late. The seed bullet says a single-run gain "may not be meaningful" rather than that
rankings reverse, which no source read here showed. Miller and Ross (1975) was not cited,
because it found little evidence for the failure side of self-attribution. Five of the
passages behind numbers (BIS, BLS, Cboe, NBER, FactSet) were re-read in a separate fetch and
matched word for word.

**Two new checks.** Two of the traps are things QuestionMe should ask about, not only know:

| Check | Fires when | Basis |
| --- | --- | --- |
| FIN-AI-013 A model reviews work while the prompt states the author's view | An acted-on model review is told, beyond the work itself, what the author believes or hopes the verdict will be, and nobody has re-run it with that view removed or reversed. | Design choice: one case is enough to ask, given the sycophancy evidence (Sharma et al.; Wei et al.). |
| FIN-ML-012 One model is preferred to another on a single training run | Fewer than 2 training runs per model, or a lead under 2 standard deviations of the chosen model's run-to-run spread. | Design choice, with the seed-noise evidence (Bouthillier et al.; Henderson et al.). |

Each has fixtures for firing, staying clear and missing context. FIN-ML-012 is distinct from
FIN-ML-008 (a score reported on the data used to choose) and FIN-MO-009 (re-runs that should
match exactly); FIN-AI-013 is distinct from FIN-AI-006 (a judge never checked against people).

Earlier rounds of pass 1b also deepened existing bullets where the sources showed more than
the bullet said: the fourfold pattern of risk attitudes, round-number reference points and
stop-loss cascades as separate claims, and the status of US tariff authorities as of
December 2026.

## Pass 3: understanding

Does each check test what it means to test? For every check, the question was where it
fires on a legitimate case, where it stays quiet on a real one, and whether the facts it
reads mean what the trigger assumes. Fixes, with a fixture for each case that used to go
wrong:

| Check | What went wrong | Fix |
| --- | --- | --- |
| FIN-ML-007 | Fired on perfectly calibrated models. Expected calibration error is biased upward on small samples: simulated with the `calibration_table` calculation (400 runs, 10 equal-width bins), a calibrated model averages 0.10 at 100 outcomes and 0.046 at 500, so "error above 0.05" fired on most calibrated models scored on a few hundred outcomes. | Also requires the error to exceed sampling noise: error squared times n above 3.6 (that is, error above 0.6 times the square root of 10/n, above the simulated 95th percentile at every n from 30 to 1,000). Reads `n` from the calibration table; investigation fixes 10 equal-width bins. |
| FIN-AI-012 | Same problem with a 0.1 cut: at 50 outcomes a calibrated model averages 0.14 when forecasts spread across the range, and 0.09 when they cluster at a few values as stated confidences do (95th percentile 0.14). | Same noise condition on the calibration branch; the "fewer than 50 outcomes" branch stays. |
| FIN-OP-011 | "Ten points above the hit rate over 20 calls" fired on noise (at 20 calls the hit rate's 95% interval is about ±20 points) and missed a real 8-point gap over 200 calls. | Fires when stated confidence is more than 5 points above the hit rate and above the upper end of the hit rate's 95% Wilson interval (`upper` from `wilson_interval`). |
| FIN-EE-003 | The ratio is only right if the implied move is an expected absolute move. Passing the event's standard deviation (also an output of `implied_event_move`) inflates it by about 1.25, exactly the trigger. It also fired on two or three past events. | The fact and steps say to use `event_move_expected_abs` (or the straddle price over spot), not the standard deviation; requires at least 8 past events (`n` from `historical_event_moves`); the basis says the gap is a prompt, not proof, since the mean of 8 to 12 moves has a standard error of about a quarter of itself. |
| FIN-FI-009 | "Bond price under 80" flags low-coupon bonds that trade below par because rates rose, with no credit stress. | Uses the spread over Treasuries (yield to worst for callables), distressed at 1,000bp or more, the definition in Altman and Jha (2003, NYU working paper, read; source added). |
| FIN-PR-007 | "Crash loss in months of average profit" goes negative when average profit is zero or negative, so a losing short-premium book came out clear. | Uses the crash P&L (`worst_pnl` from `stress_replay`) and average monthly profit directly, and treats zero or negative average profit as a fire, with no division. |
| FIN-MO-008 | Compared each parameter's change with one fit's standard error (the change between two independent fits has about 1.4 times that error; overlapping windows less), and fired on one crossing among dozens of parameters, which chance gives. | Describes the error of the change, and fires only when more than 5% of the parameters tested cross. |
| FIN-MA-003 | Fired when revisions were larger than the surprise in the same direction, which only strengthens the reading. | Fires only when revisions run against the headline (or the headline was in line). |
| FIN-PP-010 | Market evidence (the asset moving with the outcome's odds) was held to the five-episode count, though one election night gives many observations. | The count applies to studies only. |
| FIN-GB-002 | Long puts counted as a short, though their loss is capped at the premium, so a squeeze cannot run them over a stop. | Counts only short stock and short uncovered calls. |
| FIN-GB-006, FIN-GB-008 | Risk compared in money: a fixed-fraction sizing rule risks more money after wins (looks like house money) and less in drawdowns (hides a larger fraction). | Steps compare risk as a share of equity before each trade. |
| FIN-GB-011 | The payoff probability could come from option prices; under the risk-neutral measure a fairly priced option's expected value is about zero by construction, so the check could only ever see the spread. | Uses a real-world probability from history, compared with the option-implied one, net of spread and fees. |
| FIN-GB-003 | Asked "what rule decides when a losing position is closed?", which a rule-based engine with deliberately asymmetric exits answers trivially. | Asks whether the asymmetry is a deliberate, tested part of the rule; resolved by a test against a symmetric alternative. |

FIN-OP-004 gated on all reviews, so one graded disagreeing review out of twenty gave a share
of 1.0 and fired. The math audit added `reviews_disagreeing` to `process.decision_quality`
(the graded calls whose expected value and outcome have opposite signs); the check now needs
at least 5 of them, with fixtures for 3 and for a missing share (done in pass 1b's branch).

## Pass 4: consistency

Pass 4 compared the wave 2 packs with the calculation registry and with the other packs,
and re-checked the earlier fixes.

**Facts filled from calculations.** The review fills a fact straight from any calculation
output with the same name, so the calculation's definition wins over the fact's
description. All 98 wave 2 facts whose name matches a calculation output were compared
with that output's definition. One was wrong:

| Check | Problem | Fix |
| --- | --- | --- |
| FIN-MR-006 | `break_p_value` comes from `chow_test`, whose p-value is valid only for a break date fixed in advance. When the date was searched for, which the steps allow, the Chow p-value is far too small and the check would fire on noise. The same calculation also returns the searched-date (sup-F) p-value, but the check never read it. | New facts `break_date_fixed` and `sup_f_p_value`; the trigger uses the Chow p-value for a fixed date and the sup-F p-value for a searched one, with fixtures for both. |

Every other match agrees with its calculation (for example `decay_vs_target` is fund
return minus the multiple of the index return, and the trigger takes its absolute value).
Five fact names are also outputs of a different calculation (`n`, `upper`,
`base_rate`, `implied_to_historical_ratio`, `days_of_volume`); each check runs only its
own calculations, so the right one fills them. A new test,
`tests/packs/test_wave2_calc_facts.py`, lists all 98 pairings (66 checks), as wave 1 does,
so a rename on either side now fails CI.

**Checks that overlap with other packs.** Two checks that fire on the same evidence and
ask the same thing produce two near-identical questions, since the review only drops
word-for-word repeats.

| Checks | Overlap | Resolution |
| --- | --- | --- |
| FIN-MR-010 and FIN-PR-007 | Both fire on a short-volatility book and both asked whether the crash loss is acceptable. | FIN-MR-010 now asks about the evidence (the size rests on a history with no volatility spike: what does the sizing rule give with one replayed into it?); FIN-PR-007 keeps the cap-or-hedge question. |
| FIN-FI-010 and FIN-VA-004 (wave 3) | Both fire on a DCF that mixes real and nominal. | FIN-FI-010 now applies to bonds, loans and return comparisons; company DCFs are left to FIN-VA-004. |
| FIN-MR-005 and FIN-PS-014 (wave 1) | Same evidence (volatility far from the figure used for sizing). | Kept: FIN-PS-014 asks whether the method should follow current volatility and needs ARCH evidence; FIN-MR-005 asks whether this position is meant to carry its changed risk. |
| FIN-MR-010 and FIN-BT-010 (wave 1) | Same trigger. | Resolved on the wave 1 side: FIN-BT-010 now fires only when the returns are credited as skill. |
| FIN-DE-006 and FIN-DI-012 (wave 1) | Late records. | Wave 1 removed FIN-DI-012. |

**Shared sources.** A source key used by several packs now has the same entry everywhere;
wave 2 copies were aligned to the pack that defines the key first (seven entries).
Duplicates of entries that a dependency pack already defines were removed.

**Shared entries outside wave 2.** Two shared keys still differ in wave 3 packs:
`cheng-madhavan-2009` in flows_sentiment and `mclean-pontiff-2016` in fundamentals do not
match the backtesting entries. The wave 2 copies match backtesting, so nothing changes here.

**Merged and new claims.** The option trade-signing claim, which rested on one study, now
sits inside the bullet on classification error that two other sources support, as that
study's result. The two new checks were compared with their neighbours (see pass 2).

**Earlier fixes re-checked.** The pass 1a renames still match their calculations (the
pin test now includes `sup_f_p_value`), every pass 3 fixture still passes, and every
changed check has a new version.

## Final summary by pack

Every wave 2 knowledge claim (286) and every check (173) now cites at least two independent
source groups that a helper or this thread opened and quoted for this audit; a co-author
chain counts as one group. The allow-lists in `tests/packs/test_wave2_corroboration.py` are
empty, so a claim that loses its second source fails CI. Every trigger has a `basis`: 6
lead with the source of their number, and 167 are labelled `Design choice:` (many of those
cite the evidence behind the choice). The 98 calculation-filled facts are pinned by
`tests/packs/test_wave2_calc_facts.py`. All 15 packs are now version 0.2.0.

| Pack | Claims | Checks | Sources | Main changes |
| --- | --- | --- | --- | --- |
| portfolio_risk | 17 | 11 | 17 -> 33 | Leveraged ETF warning now the SEC's 2023 bulletin; FIN-PR-007 no longer divides by average profit; drawdown depth tied to the Sharpe ratio; opposite bets cost both sides only when not netted. |
| own_process | 16 -> 17 | 11 | 13 -> 28 | Rules beat judgement mostly in health and behaviour; algorithm aversion beside appreciation; FIN-OP-011 uses a Wilson interval; FIN-OP-004 needs 5 disagreeing reviews; self-attribution added. |
| earnings_events | 15 -> 16 | 10 | 13 -> 37 | Event-date check re-sourced; a same-industry peer's news is overreacted to, then corrected; index premium down from 7.6% to 0.8%; FIN-EE-003 uses the expected absolute move and 8 or more past events; beat rate added. |
| options_flow | 17 | 9 | 13 -> 29 | Dealer-gamma evidence dated; put/call signals short-lived; option trade-signing accuracy stated as one study's result; 0DTE share added. |
| fixed_income | 29 -> 30 | 15 | 26 -> 69 | March 2020 ETF discounts corrected (none in high yield); FIN-FI-009 uses a 1,000bp spread; textbook-only claims re-sourced; Treasury illiquidity in March 2020 added. |
| macro | 24 -> 26 | 13 | 25 -> 53 | Taylor rule coefficients; September 2019 repo facts from the Fed; US GDP revisions largely unpredictable; FIN-MA-004 follows reserve management purchases; FIN-MA-003 fires only on contrary revisions; birth-death model and shutdown gaps added. |
| game_theory_behavior | 17 -> 20 | 11 | 16 -> 35 | Fourfold pattern; stop cascades stated as a few cases; FIN-GB-002 counts only short stock and uncovered calls; FIN-GB-011 uses real-world probabilities; winner's curse added. |
| politics_policy | 21 -> 22 | 12 | 20 -> 46 | Tariffs, Entity List, drug prices, debt limit and merger rules brought to December 2026; prediction-market biases restated; FIN-PP-010's count applies to studies only. |
| market_regimes | 23 -> 24 | 11 | 23 -> 52 | FIN-MR-006 uses the sup-F test for searched break dates; regime counts and allocation effects restated; FIN-MR-010 asks about replaying a spike; February 2018 added. |
| software_security | 16 | 12 | 14 -> 30 | OWASP Top 10 2025 and LLM Top 10 2026; coverage against fault detection recorded as disputed. |
| ai_llm_engineering | 18 -> 19 | 12 -> 13 | 16 -> 38 | FIN-AI-012 allows for calibration noise; prompt injection per LLM01:2026; sycophancy added, with FIN-AI-013. |
| data_engineering | 13 | 11 | 11 -> 24 | Shared-provider errors re-sourced to common-cause failure; overlap with wave 1 resolved (FIN-DI-012 removed there). |
| system_design | 18 -> 19 | 11 | 13 -> 30 | Logical clocks give a consistent order, not the true one; delays can cause oscillation; metastable failures added. |
| ml_data_science | 14 -> 15 | 11 -> 12 | 16 -> 30 | Time-ordered evaluation for non-stationary series; ML asset-pricing gains small and cost-sensitive; FIN-ML-007 allows for calibration noise; seed noise added, with FIN-ML-012. |
| modeling_model_risk | 14 -> 15 | 11 | 11 -> 24 | SR 11-7 superseded by SR 26-2; FIN-MO-008 uses the error of the change and 5% of parameters; Rashomon effect added. |

**Where the knowledge comes from.** The 558 wave 2 source entries are 373 papers (journal
articles and working papers from universities, central banks and research groups), 74
regulator and central-bank publications (SEC, FINRA, the Federal Reserve, BLS, BEA, BIS,
ECB, OCC, OMB and others), 59 documentation pages, 29 practitioner guides, 20 textbooks and
3 exchange publications. Textbooks stay cited as the standard references where they are, but
none is the only support for anything. The one source read from a repost (Ilmanen 1995) is a
practitioner classic, cited beside the CFA reading that says the same.
