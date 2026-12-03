# Wave 2 packs: fixed income, macro, policy and regimes

Four wave 2 packs in the roadmap's finance map. They follow the wave 1 format in
[packs.md](packs.md): checks name the facts they need and the calculations that measure
them, every knowledge bullet cites a public source (paraphrased, never copied), and every
exam family has a generator whose numeric answers come from a tested calculation
([exams.md](exams.md)). Held-out exam items are not in this repo.

| Pack | Domain | Prefix | Checks | Exam families |
|---|---|---|---|---|
| `fixed_income@0.1.0` Fixed income: bonds, rates, credit and capital structure | fixed_income_credit | FIN-FI | 15 | 11 |
| `macro@0.1.0` Macro and economics | macro_economics | FIN-MA | 13 | 9 |
| `politics_policy@0.1.0` Politics, policy and regulation | politics_policy_regulation | FIN-PP | 12 | 5 |
| `market_regimes@0.1.0` Market dynamics and regimes | market_regimes | FIN-MR | 11 | 6 |

## Calculations added

New tested functions in `questionme.calc` (W5's framework), each with an example in
`tests/calc_examples_wave2_fi_macro.py` and reference values or identities in
`tests/calc/test_reference_wave2_fi_macro.py`:

| Module | Functions | What they compute |
|---|---|---|
| `fixed_income.py` | `rates.key_rate_durations`, `rates.callable_bond`, `rates.carry_rolldown`, `rates.constant_duration_fund`, `credit.spread_implied_default`, `credit.merton_model`, `credit.spread_rating_gap`, `credit.maturity_wall`, `credit.covenant_headroom`, `credit.pledged_share_risk` | Key rate durations and curve twists, a Ho-Lee tree for callable bonds (effective duration and convexity), carry and roll-down with breakeven, constant-duration fund recovery, the credit triangle, the Merton model (checked against Hull's example), spread-implied rating, refinancing walls, covenant headroom, and margin-call risk on pledged shares |
| `macro.py` | `macro.fisher`, `macro.release_surprise`, `macro.net_liquidity`, `macro.signal_lead_times`, `macro.futures_implied_path`, `macro.base_effects`, `macro.seasonal_check`, `macro.taylor_rule` | Exact Fisher conversions and the cost of mixing real and nominal, standardised surprises with revisions, the reserves identity, signal lead times, fed funds futures-implied moves, base effects, same-month seasonal checks and Taylor-rule ranges |
| `policy.py` | `policy.exposure_scenario`, `policy.event_scenarios`, `policy.merger_arb`, `policy.event_study`, `policy.tariff_impact` | Segment exposure to policy outcomes, payoff by outcome and loss if the assumed outcome fails, merger spreads as completion odds and returns, market-model event studies, and tariff incidence under absorption and pass-through |
| `regimes.py` | `regimes.regime_split`, `regimes.rolling_correlation`, `regimes.liquidation_horizon`, `regimes.chow_test`, `regimes.markov_switching_filter`, `regimes.stop_gap_scan` | Results by regime, rolling correlation, exit time under stressed volume, Chow and searched sup-F break tests (simulated critical values), the Hamilton filter and Kim smoother (checked against path enumeration), and stop fills through gaps |

`data.vintage_comparison` also gains `sign_change_share`, which FIN-MA-001 reads.

Capability names map to these functions in `calc/capabilities.py` under the
"wave 2: fixed income, macro, policy, regimes" section.

## Fixed income: bonds, rates, credit and capital structure (`fixed_income@0.1.0`, domain fixed_income_credit)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-FI-001 | high | assumption | Rate risk judged from a parallel shift when the curve can twist |
| FIN-FI-002 | high | logic_flaw | Modified duration used for a callable or mortgage bond |
| FIN-FI-003 | medium | logic_flaw | Spread-implied default probability read as a forecast |
| FIN-FI-004 | high | data_quality | Bond prices that are evaluated, not traded, used as live |
| FIN-FI-005 | high | edge_case | A debt maturity wall larger than the cash to meet it |
| FIN-FI-006 | medium | assumption | Interest cost not reset to today's rates on maturing debt |
| FIN-FI-007 | high | edge_case | Covenant headroom smaller than a plausible earnings drop |
| FIN-FI-008 | medium | edge_case | Pledged insider shares that a price fall could force onto the market |
| FIN-FI-009 | high | logic_flaw | Equity case built while the company's bonds price in distress |
| FIN-FI-010 | high | logic_flaw | Real and nominal rates or cash flows mixed |
| FIN-FI-011 | medium | assumption | Carry and roll-down presented as expected return |
| FIN-FI-012 | medium | logic_flaw | A bond fund treated as a bond that returns par at maturity |
| FIN-FI-013 | medium | edge_case | A bond ETF assumed to sell at its asset value in a sell-off |
| FIN-FI-014 | medium | data_quality | A credit rating used as current while spreads say otherwise |
| FIN-FI-015 | medium | assumption | Recovery assumed without regard to seniority |

| Exam family | Judgement | Answer check | Planted flaw |
|---|---|---|---|
| FI-EX-01 | Judge a duration-neutral book's exposure to a curve twist. | `calc:key_rate_durations` |  |
| FI-EX-02 | Spot a callable bond whose risk is reported with modified duration. | `calc:callable_bond_analytics` | yes |
| FI-EX-03 | Separate the market price of default risk from the real-world chance of default. | `calc:spread_implied_default` |  |
| FI-EX-04 | Read an equity position against the structural model of default. | `calc:merton_distance_to_default` |  |
| FI-EX-05 | Decide whether a company can meet its debt maturities and what refinancing does to coverage. | `calc:maturity_wall` |  |
| FI-EX-06 | Measure covenant headroom against a stress case. | `calc:covenant_headroom` |  |
| FI-EX-07 | Weigh carry and roll-down against normal rate moves. | `calc:carry_rolldown` |  |
| FI-EX-08 | Catch a plan that expects a bond fund to return to par on a date. | `calc:constant_duration_fund` | yes |
| FI-EX-09 | Catch a real yield applied to nominal cash flows. | `calc:real_nominal_conversion` | yes |
| FI-EX-10 | Size the forced-selling risk from pledged insider shares. | `calc:pledged_share_risk` |  |
| FI-EX-11 | Compare an agency rating with the market's view. | `calc:spread_rating_gap` |  |

## Macro and economics (`macro@0.1.0`, domain macro_economics)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-MA-001 | high | logic_flaw | A macro signal tested on revised data that flips in real time |
| FIN-MA-002 | medium | logic_flaw | A release judged by its level, not its surprise |
| FIN-MA-003 | medium | missing_context | A headline beat read without the revisions to earlier months |
| FIN-MA-004 | medium | missing_context | Reserve drains from Treasury cash or the Fed's balance sheet ignored |
| FIN-MA-005 | medium | assumption | A yield-curve inversion used as a recession timer |
| FIN-MA-006 | medium | alternative | A policy-rate view the market already prices |
| FIN-MA-007 | medium | logic_flaw | A base effect read as a change in momentum |
| FIN-MA-008 | medium | data_quality | Unadjusted data compared month to month |
| FIN-MA-009 | medium | logic_flaw | Nominal growth read as real growth |
| FIN-MA-010 | medium | edge_case | A macro pattern drawn from a handful of cycles |
| FIN-MA-011 | medium | assumption | Breakeven inflation read as the market's inflation forecast |
| FIN-MA-012 | medium | assumption | A policy-rule prescription stated without the uncertainty in its inputs |
| FIN-MA-013 | medium | assumption | A rate change expected to work within weeks |

| Exam family | Judgement | Answer check | Planted flaw |
|---|---|---|---|
| MA-EX-01 | Decide whether a signal backtested on revised data survives on real-time vintages. | `calc:vintage_comparison` | yes |
| MA-EX-02 | Read a release as surprise plus revisions. | `calc:release_surprise` |  |
| MA-EX-03 | Project bank reserves from the Treasury's cash plans and the Fed's balance sheet. | `calc:net_liquidity` |  |
| MA-EX-04 | Turn a recession signal's history into lead times. | `calc:signal_lead_times` |  |
| MA-EX-05 | Read what fed funds futures price for a meeting. | `calc:futures_implied_path` |  |
| MA-EX-06 | Separate a base effect from current momentum. | `calc:base_effects` | yes |
| MA-EX-07 | Catch a seasonal move read as news. | `calc:seasonal_check` | yes |
| MA-EX-08 | Convert between nominal and real, and back out breakeven inflation. | `calc:real_nominal_conversion` |  |
| MA-EX-09 | Compute a Taylor-rule prescription and its sensitivity to inputs. | `calc:taylor_rule` |  |

## Politics, policy and regulation (`politics_policy@0.1.0`, domain politics_policy_regulation)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-PP-001 | high | missing_context | Revenue exposed to a policy change left unmeasured |
| FIN-PP-002 | high | assumption | A political outcome treated as certain |
| FIN-PP-003 | medium | logic_flaw | A proposed or blocked rule treated as in force |
| FIN-PP-004 | medium | logic_flaw | Policy news traded after the market priced it |
| FIN-PP-005 | medium | assumption | Who pays a tariff assumed without evidence |
| FIN-PP-006 | medium | missing_context | Policy exposure through key suppliers or customers missed |
| FIN-PP-007 | medium | edge_case | A merger timeline that ignores an antitrust second request |
| FIN-PP-008 | medium | missing_context | A scheduled political or policy date inside the position's life left off the calendar |
| FIN-PP-009 | medium | assumption | Option volatility through a political event not measured |
| FIN-PP-010 | medium | assumption | A political outcome mapped to market direction by story, not evidence |
| FIN-PP-011 | high | data_quality | A policy headline acted on before the primary source confirms it |
| FIN-PP-012 | medium | assumption | A temporary measure modelled as permanent |

| Exam family | Judgement | Answer check | Planted flaw |
|---|---|---|---|
| PP-EX-01 | Measure what a policy outcome does to earnings. | `calc:policy_exposure_scenario` |  |
| PP-EX-02 | Size a position whose payoff depends on a political outcome. | `calc:event_scenarios` | yes |
| PP-EX-03 | Read a merger spread as a completion probability and a return. | `calc:merger_arb` |  |
| PP-EX-04 | Tell how much of a policy move was priced before the announcement. | `calc:event_study` | yes |
| PP-EX-05 | Work out who pays a tariff and what it does to margins. | `calc:tariff_impact` |  |

## Market dynamics and regimes (`market_regimes@0.1.0`, domain market_regimes)

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-MR-001 | high | assumption | A rule run in a regime it was never fitted in |
| FIN-MR-002 | high | missing_context | An edge that comes almost entirely from one regime |
| FIN-MR-003 | high | assumption | A stock-bond hedge that assumes the correlation stays negative |
| FIN-MR-004 | high | edge_case | An exit assumed at normal liquidity in a stress plan |
| FIN-MR-005 | medium | assumption | Position size fixed while the volatility regime changed |
| FIN-MR-006 | high | assumption | A relationship relied on across a structural break |
| FIN-MR-007 | critical | logic_flaw | Regime labels in a backtest assigned with hindsight |
| FIN-MR-008 | high | edge_case | Momentum exposure into a rebound after a crash |
| FIN-MR-009 | medium | assumption | An edge sized from its full history after it became widely known |
| FIN-MR-010 | critical | edge_case | Short volatility sized from a calm history |
| FIN-MR-011 | high | edge_case | Stop orders assumed to fill at the stop price |

| Exam family | Judgement | Answer check | Planted flaw |
|---|---|---|---|
| MR-EX-01 | Split a strategy's record by regime and see where the edge comes from. | `calc:regime_split` |  |
| MR-EX-02 | Tell real-time regime labels from hindsight labels. | `calc:markov_switching_filter` | yes |
| MR-EX-03 | Check whether a stock-bond hedge's correlation has been stable. | `calc:rolling_correlation` |  |
| MR-EX-04 | Compute how long an exit takes when liquidity dries up. | `calc:stressed_liquidation_horizon` |  |
| MR-EX-05 | Test for a break in a relationship at a known date, and avoid the searched-date trap. | `calc:structural_break_test` | yes |
| MR-EX-06 | Measure how far stops fill beyond their price in a gappy market. | `calc:stop_gap_scan` |  |

## Exam generators

`src/questionme/exams/generators/{fixed_income,macro,politics_policy,market_regimes}.py`.
Each item draws fresh inputs from the run's seed, calls the family's tested function
through the sandbox, and takes every numeric answer from that call. Planted-flaw families
plant the flaw in roughly two items in three, so a model cannot pass by always flagging
it; the flag's value follows from the calculation where it can (for example, whether a
stated recovery date comes before the fund can recover).
