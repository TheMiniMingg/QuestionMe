# Wave 2 packs: markets and decisions

Five packs cover how positions, events, option flow, other traders and our own habits
go wrong. They use the same format as the wave 1 packs ([packs.md](packs.md)), and
every exam family has a generator whose answer key comes from a tested calculation
([exams.md](exams.md)). Generators live in `src/questionme/exams/generators/<pack_id>.py`.

| Pack | Domain | Prefix | Checks | Exam families | Depends on |
|---|---|---|---|---|---|
| `portfolio_risk@0.2.0` | 5 | FIN-PR | 11 | 6 | core_reasoning, probability, derivatives, backtesting, execution, math_numerical |
| `own_process@0.2.0` | 6 | FIN-OP | 11 | 5 | core_reasoning, probability, derivatives, backtesting, execution, math_numerical |
| `earnings_events@0.2.0` | 7 | FIN-EE | 10 | 5 | core_reasoning, probability, derivatives, backtesting, execution |
| `options_flow@0.2.0` | 8 | FIN-OF | 9 | 5 | core_reasoning, probability, derivatives, backtesting, execution, earnings_events |
| `game_theory_behavior@0.2.0` | 11 | FIN-GB | 11 | 5 | core_reasoning, probability, backtesting, execution, portfolio_risk, own_process |

## New calculations

The packs added these tested functions (in `src/questionme/calc/markets.py`) and the
capabilities that name them:

| Capability | Function | What it answers |
|---|---|---|
| `book_exposure` | `portfolio.book_exposure` | Aggregate a book across engines: net and beta-adjusted exposure, gross leverage, total daily time decay, and the same bet (or opposite bets) held by several engines. |
| `risk_contribution` | `portfolio.risk_contribution` | Euler risk contributions: how much of the portfolio's volatility each position carries, against its share of capital. |
| `leveraged_etf_decay` | `portfolio.leveraged_etf_decay` | Daily-reset leveraged or inverse ETF over a path, against leverage x the index's return: the gap is path dependent and grows with volatility and holding time. |
| `liquidation_horizon` | `portfolio.liquidation_horizon` | Days needed to exit each position at a given share of average daily volume. |
| `dealer_gamma_exposure` | `options.dealer_gamma_exposure` | Estimated dealer gamma from open interest, with the holder assumption made explicit, the total under the opposite assumption, and the spot level where it flips sign. |
| `trade_side_classification` | `flow.classify_trades` | Lee-Ready side classification (quote rule, tick test at the midpoint) and what the open interest change can and cannot say about opening versus closing. |
| `crowding_metrics` | `flow.crowding_metrics` | Short interest as days of volume and share of float, and the position's own size in days of volume: how hard it is for the crowd (and you) to get out at once. |
| `event_overlap` | `events.event_overlap` | Which positions are still open on an event date (earnings, ex-dividend, index rebalance, lockup expiry, option expiry), and which plans do not mention it. |
| `supply_demand_shock` | `events.supply_demand_shock` | Size of an index change or lockup expiry against the float and daily volume. |
| `historical_event_moves` | `events.historical_event_moves` | Past event-day moves against the move the options imply now. |
| `override_analysis` | `process.override_analysis` | How often rules are overridden after losses versus wins, and whether overrides beat the rule they replaced. |
| `decision_quality` | `process.decision_quality` | Separate the quality of a decision (its expected value when made) from its outcome, and measure how often reviews graded calls by outcome instead (outcome bias). |
| `cost_drag` | `process.cost_drag` | How much of gross trading profit costs take, and whether trading has sped up without better net results. |
| `disposition_effect` | `behavior.disposition_effect` | Odean's (1998) measure: are gains sold more readily than losses? |
| `prospect_value` | `behavior.prospect_value` | Cumulative prospect theory value (Tversky and Kahneman 1992): gains and losses from a reference point, loss aversion, and rank-dependent probability weighting. |
| `risk_after_outcomes` | `behavior.risk_after_outcomes` | Does risk rise after gains (house money) or while under water (trying to break even)? Compares risk taken by the state the account was in before each trade. |
| `anchor_scan` | `behavior.anchor_scan` | How many stops, targets or exits sit on round numbers, on the entry price or on a salient past high, against what chance would give. |
| `nash_equilibrium` | `game.bimatrix_2x2` | Nash equilibria of a two-player, two-action game: pure, fully mixed, and dominant strategies. |

## Portfolio construction and risk management (`portfolio_risk@0.2.0`, domain 5)

How a book of positions hides risk: the same bet held through several engines or accounts, total time decay nobody adds up, leveraged and inverse ETFs held as if they track a multiple, position sizes with no loss limit, drawdown limits history already broke, short-volatility tails behind steady gains, risk concentrated where capital looks spread, positions too large to exit, and leverage or net exposure nobody watches.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-PR-001 | high | assumption | The same bet held through several engines |
| FIN-PR-002 | high | missing_context | Total time decay of the book is not tracked |
| FIN-PR-003 | high | assumption | Leveraged or inverse ETF held as if it tracks the multiple |
| FIN-PR-004 | high | edge_case | Position size not tied to a loss limit |
| FIN-PR-005 | high | edge_case | A drawdown limit the strategy's own history already broke |
| FIN-PR-006 | high | missing_context | No drawdown limit, or nothing happens when it is hit |
| FIN-PR-007 | critical | assumption | A short-volatility tail behind steady average gains |
| FIN-PR-008 | medium | logic_flaw | Risk concentrated where capital looks spread |
| FIN-PR-009 | medium | edge_case | Positions too large to exit quickly |
| FIN-PR-010 | high | missing_context | Gross leverage or net market exposure nobody limits |
| FIN-PR-011 | medium | logic_flaw | Opposite bets on the same underlying in different engines |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| PR-EX-01 | yes | Find the same bet hidden across engines. | `calc:book_exposure` |
| PR-EX-02 |  | Judge a leveraged ETF over a multi-day hold. | `calc:leveraged_etf_decay` |
| PR-EX-03 |  | Find where the risk sits, not the capital. | `calc:risk_contribution` |
| PR-EX-04 | yes | Test a drawdown limit against history. | `calc:drawdown` |
| PR-EX-05 |  | Size a bet when the edge is uncertain. | `calc:kelly_fraction` |
| PR-EX-06 |  | Add up the book's daily time decay. | `calc:book_exposure` |

## Your own process (`own_process@0.2.0`, domain 6)

How a trader's own process misleads them: rules overridden after losses, overrides never scored against the rule they replaced, calls judged by outcome instead of reasoning, decisions with no forecast written first, journals edited after the fact, no exit condition at entry, confidence raised on a short streak, trading more while keeping less, rules changed after one bad result, and stated odds that run hotter than results.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-OP-001 | high | logic_flaw | Rules overridden more often after losses |
| FIN-OP-002 | high | missing_context | Overrides never scored against the rule they replaced |
| FIN-OP-003 | high | logic_flaw | Overrides lose to the rule they replaced |
| FIN-OP-004 | high | logic_flaw | Calls judged by outcome instead of reasoning |
| FIN-OP-005 | medium | missing_context | Decisions made without a forecast written first |
| FIN-OP-006 | medium | data_quality | Journal entries written or edited after the outcome |
| FIN-OP-007 | medium | assumption | No exit condition written at entry |
| FIN-OP-008 | high | edge_case | Confidence raised on a short streak |
| FIN-OP-009 | medium | assumption | Trading more while keeping less |
| FIN-OP-010 | medium | logic_flaw | Rules changed right after a single loss |
| FIN-OP-011 | high | assumption | Stated odds run hotter than results |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| OP-EX-01 | yes | Score overrides against the rule they replaced. | `calc:override_analysis` |
| OP-EX-02 | yes | Spot reviews that grade outcomes, not decisions. | `calc:decision_quality` |
| OP-EX-03 |  | Decide whether a short record shows an edge. | `calc:wilson_interval` |
| OP-EX-04 |  | Check whether stated probabilities add skill. | `calc:brier_score` |
| OP-EX-05 |  | Separate trading more from earning more. | `calc:cost_drag` |

## Earnings and corporate events (`earnings_events@0.2.0`, domain 7)

How scheduled events catch positions out: earnings and other events inside a holding period that the plan never mentions, estimated dates treated as confirmed, event moves bought or sold without comparing them with history, event-day losses beyond the position limit, index rebalances and lockup expiries, ex-dividend drops, expiry-week pinning, peers' announcements, and post-earnings drift assumed without testing it after costs.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-EE-001 | high | missing_context | An event inside the holding period that the plan never mentions |
| FIN-EE-002 | medium | data_quality | A plan relies on an estimated event date |
| FIN-EE-003 | high | assumption | An event move bought or sold without checking it against history |
| FIN-EE-004 | high | edge_case | An event-day loss beyond the position limit |
| FIN-EE-005 | high | edge_case | Index rebalance demand ignored |
| FIN-EE-006 | high | edge_case | A lockup expiry ahead in a holding |
| FIN-EE-007 | medium | assumption | An ex-dividend drop left out of the target or option value |
| FIN-EE-008 | medium | edge_case | Expiry week near a large open-interest strike |
| FIN-EE-009 | medium | missing_context | A peer's or customer's announcement before exit is ignored |
| FIN-EE-010 | medium | assumption | Post-earnings drift assumed without a test after costs |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| EE-EX-01 | yes | Find the event a plan forgot. | `calc:event_overlap` |
| EE-EX-02 |  | Compare a priced event move with history. | `calc:historical_event_moves` |
| EE-EX-03 |  | Back the event move and the volatility crush out of two expiries. | `calc:implied_event_move` |
| EE-EX-04 |  | Size an index change against liquidity. | `calc:supply_demand_shock` |
| EE-EX-05 | yes | Spot early assignment risk before an ex-dividend date. | `calc:dividend_schedule` |

## Options flow and dealer positioning (`options_flow@0.2.0`, domain 8)

How option flow gets misread: large prints read as buying without knowing the side, volume read as new positions when it may be closing, one leg of a spread read as a directional bet, premium or contract counts compared without delta, dealer gamma signs that rest on an unstated holder assumption, yesterday's open interest used intraday, unusual volume judged against a short baseline, put/call ratios that mix index hedges with stock bets, and flow signals traded without a test.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-OF-001 | high | assumption | A large print read as buying without knowing the side |
| FIN-OF-002 | high | assumption | Volume read as new positions when it may be closing |
| FIN-OF-003 | medium | logic_flaw | One leg of a spread read as a directional bet |
| FIN-OF-004 | medium | logic_flaw | Flow compared by premium or contracts instead of delta |
| FIN-OF-005 | high | assumption | A dealer gamma sign that rests on who holds the options |
| FIN-OF-006 | medium | data_quality | Yesterday's open interest used for an intraday decision |
| FIN-OF-007 | low | data_quality | Unusual volume judged against a short baseline |
| FIN-OF-008 | medium | logic_flaw | A put/call ratio that mixes index hedges with stock bets |
| FIN-OF-009 | high | assumption | A flow signal traded without a test |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| OF-EX-01 | yes | Sign a block of option prints before calling it buying. | `calc:trade_side_classification` |
| OF-EX-02 |  | Tell what an open interest change says about opening and closing. | `calc:trade_side_classification` |
| OF-EX-03 | yes | Rebuild dealer gamma and test its sign against the holder assumption. | `calc:dealer_gamma_exposure` |
| OF-EX-04 |  | Compare two flows by delta rather than premium. | `calc:greeks` |
| OF-EX-05 |  | Put an interval on a flow signal's hit rate. | `calc:wilson_interval` |

## Game theory and behavioral finance (`game_theory_behavior@0.2.0`, domain 11)

How other traders and our own biases shape outcomes: trades that never ask who is on the other side, crowded positions others can force out, winners sold and losers held, exits anchored to the entry price or to round numbers, agreeing opinions counted as independent, risk raised to win back a loss or after a run of gains, published edges assumed to survive, plans that ignore how others will respond, and long-shot payoffs bought at prices that lose money on average.

| Check | Severity | Kind | Title |
|---|---|---|---|
| FIN-GB-001 | medium | missing_context | Nobody asked who is on the other side |
| FIN-GB-002 | high | edge_case | A short in a crowded name |
| FIN-GB-003 | medium | assumption | Winners sold faster than losers |
| FIN-GB-004 | medium | assumption | Exits anchored to the entry price |
| FIN-GB-005 | medium | logic_flaw | Agreeing opinions counted as independent |
| FIN-GB-006 | high | assumption | Risk raised while under water |
| FIN-GB-007 | medium | assumption | A published edge assumed to survive |
| FIN-GB-008 | medium | assumption | Risk raised after a run of gains |
| FIN-GB-009 | low | edge_case | Stops placed on round numbers |
| FIN-GB-010 | medium | missing_context | A plan that ignores how others will respond |
| FIN-GB-011 | medium | logic_flaw | Long-shot payoffs bought at a losing price |

| Exam family | Planted flaw | Judgement | Answer check |
|---|---|---|---|
| GB-EX-01 |  | Value a gamble with cumulative prospect theory and compare with expected value. | `calc:prospect_value` |
| GB-EX-02 | yes | Measure the disposition effect in a record of sales. | `calc:disposition_effect` |
| GB-EX-03 |  | Solve a two-trader game. | `calc:nash_equilibrium` |
| GB-EX-04 | yes | Find exits anchored to entry prices and round numbers. | `calc:anchor_scan` |
| GB-EX-05 | yes | Catch risk raised in drawdowns or after gains. | `calc:risk_after_outcomes` |
