# Wave 3 packs: broker and tax, other markets, operations and UI

Four packs cover how account rules and taxes, betting and crypto venues, running systems and screens change a decision or hide a failure. They use the same format as the wave 1 packs ([packs.md](packs.md)), and every exam family has a generator whose answer key comes from a tested calculation ([exams.md](exams.md)). Generators live in `src/questionme/exams/generators/<pack_id>.py`.

| Pack | Domain | Prefix | Checks | Exam families | Depends on |
|---|---|---|---|---|---|
| `broker_account_tax@0.4.0` | 19 | FIN-TX | 10 | 5 | core_reasoning, probability, execution, derivatives |
| `other_markets@0.3.0` | 20 | FIN-OM | 9 | 5 | core_reasoning, probability, portfolio_risk |
| `infra_operations_cost@0.4.0` | 24 | FIN-IO | 10 | 5 | core_reasoning, data_integrity, system_design |
| `ui_quality_of_life@0.4.0` | 26 | FIN-UI | 9 | 5 | core_reasoning, data_integrity |

## New calculations

The packs added these tested functions (in `src/questionme/calc/operations.py`) and the
capabilities that name them:

| Capability | Function | What it answers |
|---|---|---|
| `wash_sale_scan` | `tax.wash_sale_scan` | Flag losses disallowed because the same security was bought within the window before or after the sale, in any account. Each replacement share is used once, and the disallowed loss is added to its basis (except in tax-deferred accounts). |
| `lot_relief` | `tax.lot_relief` | Realised gain and tax from selling the same shares under first-in-first-out, last-in-first-out and highest-cost lot selection. |
| `after_tax_return` | `tax.after_tax_return` | After-tax gain of a sale and what waiting for the long-term rate is worth. |
| `section_1256_tax` | `tax.section_1256` | Tax on a gain treated as a section 1256 contract (60% long-term, 40% short-term, whatever the holding period) against the same gain taxed as short-term. |
| `qualified_dividend_test` | `tax.qualified_dividend` | The holding-period test for a qualified dividend: more than 60 days held within the 121-day window that starts 60 days before the ex-dividend date. The day of purchase does not count; the day of sale does. |
| `margin_call_price` | `account.margin_call_price` | Price at which a long margin position gets a maintenance call. |
| `pattern_day_trader` | `account.pattern_day_trader` | Rolling five-business-day day-trade count against the pattern day trader rule. |
| `settlement_check` | `account.settlement_check` | Good-faith violations in a cash account: a position bought with unsettled sale proceeds and sold before those proceeds settle. |
| `assignment_cash_need` | `account.assignment_cash_need` | Cash needed if short puts are assigned, against the cash on hand. |
| `short_option_margin` | `account.short_option_margin` | Margin for uncovered short equity options: premium plus the greater of 20% of the underlying less the out-of-the-money amount, and 10% of the underlying (calls) or of the strike (puts). |
| `implied_probability` | `betting.implied_probability` | Implied and margin-free probabilities from a market's odds. |
| `parlay_pricing` | `betting.parlay_pricing` | Price and expected value of a parlay: the margin compounds with every leg. |
| `prediction_market_return` | `betting.prediction_market_return` | Expected and annualised return of buying a binary contract, after fees and time. |
| `closing_line_value` | `betting.closing_line_value` | Whether bets were taken at better prices than the market closed at. |
| `perp_funding` | `crypto.perp_funding` | Funding a perpetual futures position paid or received at constant notional. |
| `perp_liquidation_price` | `crypto.liquidation_price` | Liquidation price of an isolated-margin linear perpetual position (fees and funding left out), and how likely a move of that size is. |
| `schedule_audit` | `ops.schedule_audit` | Replay a daily job's schedule against the market calendar: daylight-saving shifts, holidays and runs that fire before the day's data exists. |
| `missed_runs` | `ops.missed_runs` | Find silent gaps and doubled runs in a scheduled job's run history. |
| `cost_projection` | `ops.cost_projection` | Project running costs that grow at different monthly rates against a budget. |
| `rate_limit_budget` | `ops.rate_limit_budget` | Calls a job makes against an API's per-minute and per-day limits. |
| `retry_amplification` | `ops.retry_amplification` | How retries multiply load on a failing dependency, layer by layer. |
| `service_availability` | `ops.service_availability` | Availability of a chain of required components, some with redundant copies. |
| `run_durations` | `ops.run_durations` | Tail and trend of a job's run times against its deadline. |
| `expiry_scan` | `ops.expiry_scan` | Credentials, certificates, domains and contracts by days left before they expire, and automatic renewals that are overdue. |
| `axis_exaggeration` | `display.axis_exaggeration` | How much a bar chart with a baseline above zero exaggerates differences. |
| `precision_check` | `display.precision_check` | Digits shown beyond what a number's uncertainty supports. |
| `contrast_ratio` | `display.contrast_ratio` | WCAG contrast ratio between two sRGB colours. |
| `label_truncation` | `display.label_truncation` | Labels cut to fit a column, and the ones that become indistinguishable. |
| `steps_to_act` | `display.steps_to_act` | Keystroke-level estimate of how long a task takes in each interface flow. |
| `change_framing` | `display.change_framing` | A change in a rate stated in points and as a relative change, side by side. |
| `rounded_shares` | `display.rounded_shares` | Percent shares that are rounded one by one stop adding up to 100. |

## Broker, account and tax (`broker_account_tax@0.4.0`, domain 19)

How the account and the tax code change what a trade is worth: losses disallowed by repurchases in another account, gains sold days before the long-term rate, the wrong lots relieved, dividends sold before they qualify, contracts assumed to get 60/40 treatment, margin calls closer than they look, the day-trade count, cash-account settlement violations, short puts that cannot all be assigned, and naked options margined at their premium.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-TX-001 | high | logic_flaw | A loss harvested while the same stock is bought back nearby |
| FIN-TX-002 | medium | missing_context | A gain sold just before it turns long-term |
| FIN-TX-003 | medium | alternative | Default lots relieved when others cost less tax |
| FIN-TX-004 | medium | edge_case | A dividend trade sold before the dividend qualifies |
| FIN-TX-005 | high | assumption | Sixty/forty tax assumed for a contract that does not get it |
| FIN-TX-006 | high | missing_context | A margin call a normal move away |
| FIN-TX-007 | medium | edge_case | A day-trading plan that trips the pattern day trader rule |
| FIN-TX-008 | medium | edge_case | Cash-account trading on unsettled money |
| FIN-TX-009 | high | missing_context | Short puts the cash cannot cover |
| FIN-TX-010 | high | logic_flaw | Naked options sized by their premium |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| TX-EX-01 | yes | Find the loss a repurchase disallows. | `calc:wash_sale_scan` |
| TX-EX-02 |  | Value waiting for the long-term rate. | `calc:after_tax_return` |
| TX-EX-03 | yes | Apply the qualified dividend holding test. | `calc:qualified_dividend_test` |
| TX-EX-04 |  | Find the margin call price. | `calc:margin_call_price` |
| TX-EX-05 | yes | Margin uncovered short options by the rule. | `calc:short_option_margin` |

## Other markets (`other_markets@0.3.0`, domain 20)

Betting, prediction markets and crypto derivatives: edge measured against margin-free prices but paid at the bookmaker's, parlays whose margin compounds, same-game legs priced as independent, prediction-market positions that earn less than cash once fees and time are counted, claimed edges the closing line does not confirm, records too short to tell skill, stakes above Kelly, perpetual funding left out of the plan, and liquidation prices inside a normal move.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-OM-001 | high | logic_flaw | An edge measured against fair odds but paid at the bookmaker's |
| FIN-OM-002 | medium | missing_context | Parlays whose margin compounds |
| FIN-OM-003 | medium | assumption | Same-game legs priced as independent |
| FIN-OM-004 | medium | missing_context | A prediction-market position that earns less than cash |
| FIN-OM-005 | high | logic_flaw | A claimed edge the closing line does not confirm |
| FIN-OM-006 | medium | assumption | Stakes raised on a record too short to tell skill |
| FIN-OM-007 | high | logic_flaw | A stake above the Kelly fraction |
| FIN-OM-008 | medium | missing_context | Perpetual funding left out of the plan |
| FIN-OM-009 | high | edge_case | A liquidation price inside a normal move |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| OM-EX-01 | yes | Remove the bookmaker's margin before reading odds as probabilities. | `calc:implied_probability` |
| OM-EX-02 |  | Price a parlay against its fair odds. | `calc:parlay_pricing` |
| OM-EX-03 |  | Compare a prediction-market position with cash. | `calc:prediction_market_return` |
| OM-EX-04 | yes | Find where a leveraged perpetual is liquidated. | `calc:perp_liquidation_price` |
| OM-EX-05 |  | Add up perpetual funding. | `calc:perp_funding` |

## Infrastructure, operations and cost (`infra_operations_cost@0.4.0`, domain 24)

How scheduled market jobs fail quietly and cost more than planned: schedules pinned to UTC that fire before the close for part of the year, runs on market holidays, missed runs nobody hears about, duplicate runs of jobs that are not idempotent, costs that outgrow the budget, API limits with no headroom, retries that multiply load on a failing dependency, availability promised above what the chain of dependencies allows, run times creeping toward their deadline, and keys and certificates that expire without renewal.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-IO-001 | high | edge_case | A UTC schedule that fires before the close for part of the year |
| FIN-IO-002 | medium | edge_case | Runs on market holidays with no calendar check |
| FIN-IO-003 | high | missing_context | Missed runs nobody hears about |
| FIN-IO-004 | high | edge_case | Duplicate runs of a job that is not idempotent |
| FIN-IO-005 | medium | missing_context | Running costs that outgrow the budget |
| FIN-IO-006 | medium | edge_case | API calls with no headroom under the rate limit |
| FIN-IO-007 | high | logic_flaw | Retries that multiply load on a failing dependency |
| FIN-IO-008 | medium | assumption | Availability promised above what the dependencies allow |
| FIN-IO-009 | medium | edge_case | Run times creeping toward their deadline |
| FIN-IO-010 | high | missing_context | Keys and certificates that expire without renewal |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| IO-EX-01 | yes | Replay a UTC schedule against the market close. | `calc:schedule_audit` |
| IO-EX-02 |  | Size retry amplification across layers. | `calc:retry_amplification` |
| IO-EX-03 | yes | Combine component availability. | `calc:service_availability` |
| IO-EX-04 |  | Project costs that grow at different rates. | `calc:cost_projection` |
| IO-EX-05 |  | Check a job against API rate limits. | `calc:rate_limit_budget` |

## UI design and quality of life (`ui_quality_of_life@0.4.0`, domain 26)

How screens and charts mislead or slow the person acting on them: bar charts whose baseline exaggerates differences, digits shown beyond what the data supports, text too faint to read, status shown only by red and green of the same lightness, labels cut until two read the same, alerts that take too many steps to act on, rate changes stated as percent when they are points, rounded shares that do not add to 100, and numbers shown without how old they are.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-UI-001 | medium | data_quality | A bar chart whose baseline exaggerates differences |
| FIN-UI-002 | low | data_quality | Digits shown beyond what the data supports |
| FIN-UI-003 | medium | edge_case | Text too faint to read |
| FIN-UI-004 | medium | edge_case | Up and down shown only by red and green |
| FIN-UI-005 | medium | edge_case | Labels cut until two read the same |
| FIN-UI-006 | medium | missing_context | An alert that takes too long to act on |
| FIN-UI-007 | medium | logic_flaw | A rate change stated as percent when it is points |
| FIN-UI-008 | low | data_quality | Rounded shares that do not add to 100 |
| FIN-UI-009 | high | missing_context | Numbers shown without how old they are |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| UI-EX-01 | yes | Check text contrast against WCAG. | `calc:contrast_ratio` |
| UI-EX-02 |  | Measure how much a raised baseline exaggerates bars. | `calc:axis_exaggeration` |
| UI-EX-03 |  | Estimate time to act with the keystroke-level model. | `calc:steps_to_act` |
| UI-EX-04 | yes | State a rate change in points and in percent. | `calc:change_framing` |
| UI-EX-05 |  | Find labels that collide when cut. | `calc:label_truncation` |
