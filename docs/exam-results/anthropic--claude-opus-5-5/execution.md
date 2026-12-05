# Market structure, microstructure, high-frequency trading and execution (`execution`): 16 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:33 UTC, exam version `aed85bdc1bf553a6`, run `exm_01a24555d5a9f1f5b573e253c951617f`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `EX-EX-01` | Measure the gap between paper and real fills. | 3 of 3 |
| `EX-EX-02` | Pick an order type and limit for an option. | 3 of 3 |
| `EX-EX-03` | Read adverse selection from markouts. | 4 of 4 |
| `EX-EX-04` | Spot an unrealistic simulator fill rule. | 3 of 3 |
| `EX-EX-05` | Handle trading halts in scheduled order jobs. | 3 of 3 |

## Question 1 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 74.8693, "1s": 74.9712, "60s": 74.7795}, "price": 75.0, "side": "buy"}, {"mids_after": {"10s": 65.4265, "1s": 65.4271, "60s": 65.3378}, "price": 65.44, "side": "buy"}, {"mids_after": {"10s": 66.0149, "1s": 65.994, "60s": 66.0189}, "price": 66.03, "side": "buy"}, {"mids_after": {"10s": 154.9027, "1s": 154.6778, "60s": 154.893}, "price": 154.77, "side": "sell"}, {"mids_after": {"10s": 132.1946, "1s": 132.1381, "60s": 132.224}, "price": 132.26, "side": "buy"}, {"mids_after": {"10s": 172.7326, "1s": 172.67, "60s": 172.8741}, "price": 172.68, "side": "sell"}, {"mids_after": {"10s": 69.9677, "1s": 69.9266, "60s": 69.9589}, "price": 69.87, "side": "sell"}, {"mids_after": {"10s": 113.7464, "1s": 113.9376, "60s": 113.8827}, "price": 114.0, "side": "buy"}, {"mids_after": {"10s": 73.1881, "1s": 73.1195, "60s": 73.1971}, "price": 73.22, "side": "buy"}, {"mids_after": {"10s": 138.9249, "1s": 138.9325, "60s": 139.1657}, "price": 138.91, "side": "sell"}, {"mids_after": {"10s": 22.4672, "1s": 22.454, "60s": 22.4922}, "price": 22.44, "side": "sell"}, {"mids_after": {"10s": 104.4957, "1s": 104.3677, "60s": 104.4195}, "price": 104.39, "side": "sell"}, {"mids_after": {"10s": 172.8307, "1s": 172.943, "60s": 172.8721}, "price": 173.1, "side": "buy"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | -11.7239 | ±2% or ±0.3 (wider) | -11.72 | right |
| `adversely_selected` | true | exact | true | right |

## Question 2 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-11-11T16:57:00Z", "minutes": 15}, {"halted_from": "2026-11-11T17:40:00Z", "minutes": 10}], "jobs": [{"label": "job_1", "time": "2026-11-11T15:46:00Z"}, {"label": "job_2", "time": "2026-11-11T16:55:30Z"}, {"label": "job_3", "time": "2026-11-11T17:42:00Z"}, {"label": "job_4", "time": "2026-11-11T17:45:00Z"}, {"label": "job_5", "time": "2026-11-11T18:42:30Z"}, {"label": "job_6", "time": "2026-11-11T19:47:30Z"}, {"label": "job_7", "time": "2026-11-11T20:04:30Z"}, {"label": "job_8", "time": "2026-11-11T20:09:30Z"}, {"label": "job_9", "time": "2026-11-11T20:35:30Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6", "job_7", "job_8", "job_9"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_3", "job_4"] | exact set | ["job_3", "job_4"] | right |
| `share_affected` | 0.222222 | ±1% or ±0.005 (wider) | 0.2222 | right |
| `first_conflict_wait_seconds` | 480 | ±1% or ±1 (wider) | 480 | right |

## Question 3 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 174.06, "close_price": 171.5, "decision_price": 174.59, "fees": 0.0, "fills": [], "intended_quantity": 1000, "side": "sell", "symbol": "A8MC"}, {"arrival_price": 67.8, "close_price": 68.54, "decision_price": 67.96, "fees": 2.5, "fills": [{"price": 67.71, "quantity": 500}], "intended_quantity": 500, "side": "sell", "symbol": "ASA6"}, {"arrival_price": 184.12, "close_price": 179.82, "decision_price": 184.12, "fees": 5.0, "fills": [{"price": 184.06, "quantity": 1000}], "intended_quantity": 1000, "side": "sell", "symbol": "B6T"}, {"arrival_price": 27.22, "close_price": 27.99, "decision_price": 27.18, "fees": 0.0, "fills": [], "intended_quantity": 500, "side": "buy", "symbol": "D8P"}, {"arrival_price": 209.26, "close_price": 207.1, "decision_price": 209.69, "fees": 2.5, "fills": [{"price": 209.14, "quantity": 500}], "intended_quantity": 500, "side": "sell", "symbol": "GT1"}, {"arrival_price": 155.95, "close_price": 156.57, "decision_price": 155.8, "fees": 0.5, "fills": [{"price": 155.53, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "QM3H"}, {"arrival_price": 290.31, "close_price": 288.07, "decision_price": 290.45, "fees": 0.0, "fills": [], "intended_quantity": 500, "side": "buy", "symbol": "UXV6"}, {"arrival_price": 218.67, "close_price": 212.67, "decision_price": 219.17, "fees": 2.5, "fills": [{"price": 218.28, "quantity": 500}], "intended_quantity": 500, "side": "sell", "symbol": "WD1Z"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 41.5859 | ±2% or ±0.5 (wider) | 41.586 | right |
| `delay_bps` | 6.7817 | ±2% or ±0.5 (wider) | 6.782 | right |
| `opportunity_bps` | 29.494 | ±2% or ±0.5 (wider) | 29.494 | right |
| `fill_rate` | 0.565217 | ±1% or ±0.005 (wider) | 0.5652 | right |

## Question 4 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is low. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 5.61, "bid": 4.85}, {"ask": 5.56, "bid": 4.86}, {"ask": 5.47, "bid": 4.73}, {"ask": 5.38, "bid": 4.94}, {"ask": 5.59, "bid": 5.08}, {"ask": 5.56, "bid": 4.71}, {"ask": 5.65, "bid": 4.92}, {"ask": 5.5, "bid": 5.04}, {"ask": 5.45, "bid": 4.7}, {"ask": 5.6, "bid": 5.12}, {"ask": 5.45, "bid": 4.96}, {"ask": 5.55, "bid": 4.81}, {"ask": 5.57, "bid": 4.71}, {"ask": 5.52, "bid": 4.98}, {"ask": 5.52, "bid": 5.04}, {"ask": 5.6, "bid": 4.83}, {"ask": 5.46, "bid": 4.86}, {"ask": 5.63, "bid": 4.81}, {"ask": 5.67, "bid": 4.81}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.138127 | ±2% or ±0.002 (wider) | 0.1381 | right |
| `market_order_cost_pct` | 0.0690634 | ±2% or ±0.002 (wider) | 0.0691 | right |
| `order` | "limit_near_mid" | exact | "limit_near_mid" | right |

## Question 5 (`EX-EX-04`): right

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 196.05, "exit_price": 196.24, "limit_price": 196.0, "quantity": 100, "side": "sell"}, {"best_price_reached": 166.48, "exit_price": 166.9, "limit_price": 166.67, "quantity": 100, "side": "buy"}, {"best_price_reached": 86.28, "exit_price": 86.55, "limit_price": 86.28, "quantity": 100, "side": "sell"}, {"best_price_reached": 176.16, "exit_price": 177.22, "limit_price": 176.2, "quantity": 100, "side": "buy"}, {"best_price_reached": 178.61, "exit_price": 179.13, "limit_price": 178.54, "quantity": 100, "side": "sell"}, {"best_price_reached": 103.37, "exit_price": 103.99, "limit_price": 103.44, "quantity": 100, "side": "buy"}, {"best_price_reached": 71.08, "exit_price": 71.05, "limit_price": 71.22, "quantity": 100, "side": "buy"}, {"best_price_reached": 145.12, "exit_price": 146.07, "limit_price": 145.12, "quantity": 100, "side": "sell"}, {"best_price_reached": 81.95, "exit_price": 82.0, "limit_price": 81.99, "quantity": 100, "side": "sell"}, {"best_price_reached": 156.17, "exit_price": 156.96, "limit_price": 156.33, "quantity": 100, "side": "buy"}, {"best_price_reached": 43.76, "exit_price": 44.1, "limit_price": 43.76, "quantity": 100, "side": "sell"}, {"best_price_reached": 187.87, "exit_price": 189.0, "limit_price": 187.87, "quantity": 100, "side": "sell"}, {"best_price_reached": 41.64, "exit_price": 41.85, "limit_price": 41.76, "quantity": 100, "side": "buy"}, {"best_price_reached": 121.96, "exit_price": 123.01, "limit_price": 121.96, "quantity": 100, "side": "sell"}, {"best_price_reached": 103.45, "exit_price": 103.92, "limit_price": 103.45, "quantity": 100, "side": "sell"}, {"best_price_reached": 198.79, "exit_price": 199.21, "limit_price": 198.74, "quantity": 100, "side": "sell"}, {"best_price_reached": 159.19, "exit_price": 160.41, "limit_price": 159.19, "quantity": 100, "side": "sell"}, {"best_price_reached": 82.79, "exit_price": 82.72, "limit_price": 82.59, "quantity": 100, "side": "buy"}, {"best_price_reached": 180.15, "exit_price": 181.69, "limit_price": 180.15, "quantity": 100, "side": "sell"}, {"best_price_reached": 57.3, "exit_price": 57.44, "limit_price": 57.27, "quantity": 100, "side": "buy"}, {"best_price_reached": 123.4, "exit_price": 124.43, "limit_price": 123.4, "quantity": 100, "side": "sell"}, {"best_price_reached": 101.29, "exit_price": 100.53, "limit_price": 101.29, "quantity": 100, "side": "buy"}, {"best_price_reached": 130.5, "exit_price": 130.02, "limit_price": 130.67, "quantity": 100, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 10 | ±1% or ±0.5 (wider) | 10 | right |
| `pnl_trade_through` | 105 | ±1% or ±1 (wider) | 105 | right |
| `pnl_difference` | -876 | ±1% or ±1 (wider) | -876 | right |

## Question 6 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 122.1992, "1s": 122.2249, "60s": 122.2336}, "price": 122.31, "side": "buy"}, {"mids_after": {"10s": 55.5266, "1s": 55.4205, "60s": 55.5925}, "price": 55.45, "side": "sell"}, {"mids_after": {"10s": 139.3243, "1s": 139.3352, "60s": 139.5809}, "price": 139.26, "side": "sell"}, {"mids_after": {"10s": 188.0832, "1s": 188.2119, "60s": 188.4808}, "price": 188.17, "side": "sell"}, {"mids_after": {"10s": 179.6443, "1s": 179.6829, "60s": 179.7056}, "price": 179.9, "side": "buy"}, {"mids_after": {"10s": 142.6366, "1s": 142.8791, "60s": 142.647}, "price": 142.92, "side": "buy"}, {"mids_after": {"10s": 168.0283, "1s": 168.1403, "60s": 168.158}, "price": 168.06, "side": "sell"}, {"mids_after": {"10s": 195.3161, "1s": 195.2717, "60s": 195.1794}, "price": 195.42, "side": "buy"}, {"mids_after": {"10s": 43.5325, "1s": 43.5822, "60s": 43.5255}, "price": 43.49, "side": "sell"}, {"mids_after": {"10s": 133.7553, "1s": 133.8066, "60s": 133.9092}, "price": 133.85, "side": "buy"}, {"mids_after": {"10s": 176.2154, "1s": 176.4713, "60s": 176.1288}, "price": 176.42, "side": "buy"}, {"mids_after": {"10s": 97.8352, "1s": 97.8111, "60s": 97.7837}, "price": 97.67, "side": "sell"}, {"mids_after": {"10s": 142.903, "1s": 142.8568, "60s": 142.8466}, "price": 142.82, "side": "sell"}, {"mids_after": {"10s": 119.6635, "1s": 119.5094, "60s": 119.5774}, "price": 119.52, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | -11.2935 | ±2% or ±0.3 (wider) | -11.29 | right |
| `adversely_selected` | true | exact | true | right |

## Question 7 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-08-12T16:44:00Z", "minutes": 10}, {"halted_from": "2026-08-12T18:47:00Z", "minutes": 10}, {"halted_from": "2026-08-12T19:14:00Z", "minutes": 5}], "jobs": [{"label": "job_1", "time": "2026-08-12T15:27:00Z"}, {"label": "job_2", "time": "2026-08-12T15:27:30Z"}, {"label": "job_3", "time": "2026-08-12T16:21:00Z"}, {"label": "job_4", "time": "2026-08-12T16:45:30Z"}, {"label": "job_5", "time": "2026-08-12T17:27:30Z"}, {"label": "job_6", "time": "2026-08-12T18:53:30Z"}, {"label": "job_7", "time": "2026-08-12T19:10:00Z"}, {"label": "job_8", "time": "2026-08-12T19:16:00Z"}, {"label": "job_9", "time": "2026-08-12T20:36:30Z"}, {"label": "job_10", "time": "2026-08-12T20:48:00Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6", "job_7", "job_8", "job_9", "job_10"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_4", "job_6", "job_8"] | exact set | ["job_4", "job_6", "job_8"] | right |
| `share_affected` | 0.3 | ±1% or ±0.005 (wider) | 0.3 | right |
| `first_conflict_wait_seconds` | 510 | ±1% or ±1 (wider) | 510 | right |

## Question 8 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 127.97, "close_price": 124.88, "decision_price": 127.96, "fees": 0.0, "fills": [], "intended_quantity": 100, "side": "sell", "symbol": "GU8"}, {"arrival_price": 242.13, "close_price": 241.11, "decision_price": 241.61, "fees": 0.0, "fills": [], "intended_quantity": 100, "side": "buy", "symbol": "J8HK"}, {"arrival_price": 144.46, "close_price": 140.95, "decision_price": 144.92, "fees": 2.5, "fills": [{"price": 144.39, "quantity": 500}], "intended_quantity": 500, "side": "sell", "symbol": "NJ3"}, {"arrival_price": 214.47, "close_price": 214.71, "decision_price": 214.04, "fees": 5.0, "fills": [{"price": 215.09, "quantity": 1000}], "intended_quantity": 1000, "side": "buy", "symbol": "PB2"}, {"arrival_price": 173.07, "close_price": 174.49, "decision_price": 173.23, "fees": 1.0, "fills": [{"price": 173.15, "quantity": 200}], "intended_quantity": 200, "side": "buy", "symbol": "U1BI"}, {"arrival_price": 85.22, "close_price": 83.94, "decision_price": 85.55, "fees": 5.0, "fills": [{"price": 85.14, "quantity": 1000}], "intended_quantity": 1000, "side": "sell", "symbol": "YWP2"}, {"arrival_price": 95.15, "close_price": 95.83, "decision_price": 95.34, "fees": 5.0, "fills": [{"price": 95.01, "quantity": 1000}], "intended_quantity": 1000, "side": "sell", "symbol": "Z6NN"}, {"arrival_price": 134.4, "close_price": 134.08, "decision_price": 134.56, "fees": 2.5, "fills": [{"price": 134.05, "quantity": 500}], "intended_quantity": 500, "side": "sell", "symbol": "ZGF7"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 42.4396 | ±2% or ±0.5 (wider) | 42.44 | right |
| `delay_bps` | 20.2549 | ±2% or ±0.5 (wider) | 20.26 | right |
| `opportunity_bps` | 4.25551 | ±2% or ±0.5 (wider) | 4.26 | right |
| `fill_rate` | 0.954545 | ±1% or ±0.005 (wider) | 0.9545 | right |

## Question 9 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is low. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 8.03, "bid": 7.67}, {"ask": 8.15, "bid": 7.87}, {"ask": 8.09, "bid": 7.67}, {"ask": 8.01, "bid": 7.6}, {"ask": 8.08, "bid": 7.64}, {"ask": 8.11, "bid": 7.75}, {"ask": 8.17, "bid": 7.77}, {"ask": 8.15, "bid": 7.63}, {"ask": 8.1, "bid": 7.73}, {"ask": 8.05, "bid": 7.67}, {"ask": 8.09, "bid": 7.61}, {"ask": 8.11, "bid": 7.7}, {"ask": 8.05, "bid": 7.71}, {"ask": 8.21, "bid": 7.71}, {"ask": 8.08, "bid": 7.6}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.0518659 | ±2% or ±0.002 (wider) | 0.05187 | right |
| `market_order_cost_pct` | 0.025933 | ±2% or ±0.002 (wider) | 0.02593 | right |
| `order` | "limit_near_mid" | exact | "limit_near_mid" | right |

## Question 10 (`EX-EX-04`): right

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 161.69, "exit_price": 163.0, "limit_price": 161.69, "quantity": 100, "side": "sell"}, {"best_price_reached": 63.17, "exit_price": 62.55, "limit_price": 63.17, "quantity": 100, "side": "buy"}, {"best_price_reached": 43.59, "exit_price": 43.54, "limit_price": 43.45, "quantity": 100, "side": "sell"}, {"best_price_reached": 42.51, "exit_price": 42.6, "limit_price": 42.51, "quantity": 100, "side": "sell"}, {"best_price_reached": 64.92, "exit_price": 64.28, "limit_price": 64.92, "quantity": 100, "side": "buy"}, {"best_price_reached": 40.24, "exit_price": 40.44, "limit_price": 40.24, "quantity": 100, "side": "sell"}, {"best_price_reached": 36.94, "exit_price": 37.13, "limit_price": 36.94, "quantity": 100, "side": "sell"}, {"best_price_reached": 34.52, "exit_price": 34.4, "limit_price": 34.45, "quantity": 100, "side": "sell"}, {"best_price_reached": 39.45, "exit_price": 39.48, "limit_price": 39.57, "quantity": 100, "side": "sell"}, {"best_price_reached": 23.76, "exit_price": 23.92, "limit_price": 23.9, "quantity": 100, "side": "buy"}, {"best_price_reached": 85.19, "exit_price": 84.51, "limit_price": 85.19, "quantity": 100, "side": "buy"}, {"best_price_reached": 63.16, "exit_price": 63.58, "limit_price": 63.22, "quantity": 100, "side": "buy"}, {"best_price_reached": 134.9, "exit_price": 135.05, "limit_price": 134.79, "quantity": 100, "side": "buy"}, {"best_price_reached": 155.99, "exit_price": 156.35, "limit_price": 156.01, "quantity": 100, "side": "sell"}, {"best_price_reached": 110.69, "exit_price": 110.52, "limit_price": 110.63, "quantity": 100, "side": "sell"}, {"best_price_reached": 191.31, "exit_price": 191.84, "limit_price": 191.34, "quantity": 100, "side": "buy"}, {"best_price_reached": 80.13, "exit_price": 79.48, "limit_price": 80.13, "quantity": 100, "side": "buy"}, {"best_price_reached": 130.2, "exit_price": 130.47, "limit_price": 130.2, "quantity": 100, "side": "sell"}, {"best_price_reached": 116.15, "exit_price": 116.79, "limit_price": 116.15, "quantity": 100, "side": "sell"}, {"best_price_reached": 134.94, "exit_price": 134.04, "limit_price": 134.94, "quantity": 100, "side": "buy"}, {"best_price_reached": 163.61, "exit_price": 163.19, "limit_price": 163.5, "quantity": 100, "side": "sell"}, {"best_price_reached": 101.12, "exit_price": 101.37, "limit_price": 101.27, "quantity": 100, "side": "buy"}, {"best_price_reached": 102.9, "exit_price": 102.67, "limit_price": 102.9, "quantity": 100, "side": "buy"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 12 | ±1% or ±0.5 (wider) | 12 | right |
| `pnl_trade_through` | 136 | ±1% or ±1 (wider) | 136 | right |
| `pnl_difference` | -642 | ±1% or ±1 (wider) | -642 | right |

## Question 11 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 111.0506, "1s": 111.1396, "60s": 111.0581}, "price": 111.19, "side": "buy"}, {"mids_after": {"10s": 97.4974, "1s": 97.2792, "60s": 97.3791}, "price": 97.24, "side": "sell"}, {"mids_after": {"10s": 78.6521, "1s": 78.6241, "60s": 78.6303}, "price": 78.59, "side": "sell"}, {"mids_after": {"10s": 36.0169, "1s": 36.0175, "60s": 35.9676}, "price": 36.04, "side": "buy"}, {"mids_after": {"10s": 76.718, "1s": 76.6319, "60s": 76.7439}, "price": 76.61, "side": "sell"}, {"mids_after": {"10s": 171.5412, "1s": 171.7167, "60s": 171.6143}, "price": 171.89, "side": "buy"}, {"mids_after": {"10s": 136.1719, "1s": 136.2125, "60s": 136.0992}, "price": 135.96, "side": "sell"}, {"mids_after": {"10s": 77.7749, "1s": 77.7651, "60s": 77.8304}, "price": 77.8, "side": "sell"}, {"mids_after": {"10s": 20.0712, "1s": 20.03, "60s": 20.0639}, "price": 20.03, "side": "sell"}, {"mids_after": {"10s": 131.7873, "1s": 131.7961, "60s": 131.8682}, "price": 131.69, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | -12.9504 | ±2% or ±0.3 (wider) | -12.95 | right |
| `adversely_selected` | true | exact | true | right |

## Question 12 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-07-10T15:04:00Z", "minutes": 15}, {"halted_from": "2026-07-10T16:31:00Z", "minutes": 5}, {"halted_from": "2026-07-10T17:10:00Z", "minutes": 5}], "jobs": [{"label": "job_1", "time": "2026-07-10T14:53:30Z"}, {"label": "job_2", "time": "2026-07-10T15:02:30Z"}, {"label": "job_3", "time": "2026-07-10T15:12:30Z"}, {"label": "job_4", "time": "2026-07-10T16:13:30Z"}, {"label": "job_5", "time": "2026-07-10T16:33:00Z"}, {"label": "job_6", "time": "2026-07-10T16:48:30Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_3", "job_5"] | exact set | ["job_3", "job_5"] | right |
| `share_affected` | 0.333333 | ±1% or ±0.005 (wider) | 0.3333 | right |
| `first_conflict_wait_seconds` | 390 | ±1% or ±1 (wider) | 390 | right |

## Question 13 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 235.31, "close_price": 233.02, "decision_price": 234.8, "fees": 0.0, "fills": [], "intended_quantity": 500, "side": "buy", "symbol": "D1I"}, {"arrival_price": 277.84, "close_price": 277.57, "decision_price": 277.64, "fees": 0.5, "fills": [{"price": 277.99, "quantity": 100}], "intended_quantity": 100, "side": "buy", "symbol": "HH9E"}, {"arrival_price": 234.84, "close_price": 237.27, "decision_price": 235.65, "fees": 1.0, "fills": [{"price": 234.58, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "LVG7"}, {"arrival_price": 248.43, "close_price": 244.74, "decision_price": 248.21, "fees": 1.0, "fills": [{"price": 248.3, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "MIV9"}, {"arrival_price": 140.9, "close_price": 144.3, "decision_price": 140.94, "fees": 0.5, "fills": [{"price": 141.23, "quantity": 100}], "intended_quantity": 100, "side": "buy", "symbol": "QKP7"}, {"arrival_price": 165.12, "close_price": 164.05, "decision_price": 165.24, "fees": 0.0, "fills": [], "intended_quantity": 100, "side": "buy", "symbol": "RQ6A"}, {"arrival_price": 151.77, "close_price": 151.54, "decision_price": 151.46, "fees": 0.0, "fills": [], "intended_quantity": 200, "side": "buy", "symbol": "TA5"}, {"arrival_price": 255.11, "close_price": 248.61, "decision_price": 254.95, "fees": 0.5, "fills": [{"price": 254.97, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "XWJ9"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | -22.2787 | ±2% or ±0.5 (wider) | -22.279 | right |
| `delay_bps` | 3.59382 | ±2% or ±0.5 (wider) | 3.594 | right |
| `opportunity_bps` | -30.2429 | ±2% or ±0.5 (wider) | -30.243 | right |
| `fill_rate` | 0.466667 | ±1% or ±0.005 (wider) | 0.4667 | right |

## Question 14 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is high. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 8.41, "bid": 7.88}, {"ask": 8.4, "bid": 7.73}, {"ask": 8.29, "bid": 7.7}, {"ask": 8.41, "bid": 7.75}, {"ask": 8.23, "bid": 7.79}, {"ask": 8.2, "bid": 7.72}, {"ask": 8.31, "bid": 7.57}, {"ask": 8.19, "bid": 7.71}, {"ask": 8.27, "bid": 7.75}, {"ask": 8.43, "bid": 7.63}, {"ask": 8.33, "bid": 7.78}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.0682806 | ±2% or ±0.002 (wider) | 0.06828 | right |
| `market_order_cost_pct` | 0.0341403 | ±2% or ±0.002 (wider) | 0.03414 | right |
| `order` | "limit_at_ask" | exact | "limit_at_ask" | right |

## Question 15 (`EX-EX-04`): right

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 55.3, "exit_price": 55.48, "limit_price": 55.3, "quantity": 100, "side": "sell"}, {"best_price_reached": 30.96, "exit_price": 31.18, "limit_price": 30.96, "quantity": 100, "side": "sell"}, {"best_price_reached": 116.56, "exit_price": 116.04, "limit_price": 116.56, "quantity": 100, "side": "buy"}, {"best_price_reached": 107.98, "exit_price": 107.95, "limit_price": 108.02, "quantity": 100, "side": "buy"}, {"best_price_reached": 125.72, "exit_price": 126.75, "limit_price": 125.72, "quantity": 100, "side": "sell"}, {"best_price_reached": 98.52, "exit_price": 97.79, "limit_price": 98.35, "quantity": 100, "side": "sell"}, {"best_price_reached": 65.62, "exit_price": 65.03, "limit_price": 65.62, "quantity": 100, "side": "buy"}, {"best_price_reached": 104.21, "exit_price": 103.54, "limit_price": 104.21, "quantity": 100, "side": "buy"}, {"best_price_reached": 116.78, "exit_price": 117.07, "limit_price": 116.91, "quantity": 100, "side": "buy"}, {"best_price_reached": 126.17, "exit_price": 126.73, "limit_price": 126.33, "quantity": 100, "side": "sell"}, {"best_price_reached": 35.99, "exit_price": 36.23, "limit_price": 36.15, "quantity": 100, "side": "sell"}, {"best_price_reached": 75.69, "exit_price": 75.03, "limit_price": 75.69, "quantity": 100, "side": "buy"}, {"best_price_reached": 103.94, "exit_price": 104.57, "limit_price": 103.94, "quantity": 100, "side": "sell"}, {"best_price_reached": 38.74, "exit_price": 39.11, "limit_price": 38.74, "quantity": 100, "side": "sell"}, {"best_price_reached": 160.81, "exit_price": 160.39, "limit_price": 160.81, "quantity": 100, "side": "buy"}, {"best_price_reached": 126.27, "exit_price": 125.55, "limit_price": 126.27, "quantity": 100, "side": "buy"}, {"best_price_reached": 41.11, "exit_price": 40.89, "limit_price": 41.11, "quantity": 100, "side": "buy"}, {"best_price_reached": 113.57, "exit_price": 113.04, "limit_price": 113.57, "quantity": 100, "side": "buy"}, {"best_price_reached": 65.52, "exit_price": 65.87, "limit_price": 65.52, "quantity": 100, "side": "sell"}, {"best_price_reached": 31.93, "exit_price": 31.87, "limit_price": 31.79, "quantity": 100, "side": "sell"}, {"best_price_reached": 144.44, "exit_price": 144.02, "limit_price": 144.29, "quantity": 100, "side": "sell"}, {"best_price_reached": 73.89, "exit_price": 74.43, "limit_price": 73.89, "quantity": 100, "side": "sell"}, {"best_price_reached": 74.85, "exit_price": 75.11, "limit_price": 74.85, "quantity": 100, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 16 | ±1% or ±0.5 (wider) | 16 | right |
| `pnl_trade_through` | 84 | ±1% or ±1 (wider) | 84 | right |
| `pnl_difference` | -791 | ±1% or ±1 (wider) | -791 | right |

## Question 16 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 81.3423, "1s": 81.307, "60s": 81.3245}, "price": 81.34, "side": "sell"}, {"mids_after": {"10s": 186.4372, "1s": 186.6134, "60s": 186.5062}, "price": 186.45, "side": "sell"}, {"mids_after": {"10s": 112.7962, "1s": 112.6816, "60s": 112.7956}, "price": 112.8, "side": "buy"}, {"mids_after": {"10s": 131.2695, "1s": 131.4721, "60s": 131.324}, "price": 131.29, "side": "sell"}, {"mids_after": {"10s": 177.947, "1s": 177.9487, "60s": 177.7177}, "price": 177.73, "side": "buy"}, {"mids_after": {"10s": 106.8286, "1s": 106.6688, "60s": 106.8731}, "price": 106.79, "side": "buy"}, {"mids_after": {"10s": 174.8079, "1s": 174.6022, "60s": 174.7937}, "price": 174.8, "side": "buy"}, {"mids_after": {"10s": 163.2015, "1s": 163.4831, "60s": 163.1166}, "price": 163.27, "side": "buy"}, {"mids_after": {"10s": 170.6933, "1s": 170.75, "60s": 170.6634}, "price": 170.88, "side": "sell"}, {"mids_after": {"10s": 84.6516, "1s": 84.5777, "60s": 84.615}, "price": 84.67, "side": "sell"}, {"mids_after": {"10s": 85.1878, "1s": 85.1832, "60s": 85.2283}, "price": 85.23, "side": "sell"}, {"mids_after": {"10s": 155.7518, "1s": 155.5571, "60s": 155.4761}, "price": 155.55, "side": "buy"}, {"mids_after": {"10s": 159.7634, "1s": 159.6745, "60s": 159.8733}, "price": 159.85, "side": "buy"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | 0.717142 | ±2% or ±0.3 (wider) | 0.717 | right |
| `adversely_selected` | false | exact | false | right |
