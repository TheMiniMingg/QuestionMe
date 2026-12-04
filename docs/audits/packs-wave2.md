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
