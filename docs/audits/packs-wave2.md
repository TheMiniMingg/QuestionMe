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
