# Market structure, microstructure, high-frequency trading and execution (`execution`): 16 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:33 UTC, exam version `aed85bdc1bf553a6`, run `exm_01a24555df85afe051243fe4cd855f24`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `EX-EX-01` | Measure the gap between paper and real fills. | 3 of 3 |
| `EX-EX-02` | Pick an order type and limit for an option. | 4 of 4 |
| `EX-EX-03` | Read adverse selection from markouts. | 3 of 3 |
| `EX-EX-04` | Spot an unrealistic simulator fill rule. | 3 of 3 |
| `EX-EX-05` | Handle trading halts in scheduled order jobs. | 3 of 3 |

## Question 1 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is low. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 11.66, "bid": 9.9}, {"ask": 11.72, "bid": 10.24}, {"ask": 11.74, "bid": 10.12}, {"ask": 11.99, "bid": 10.23}, {"ask": 12.17, "bid": 9.95}, {"ask": 12.0, "bid": 10.12}, {"ask": 12.65, "bid": 9.85}, {"ask": 11.73, "bid": 10.19}, {"ask": 12.02, "bid": 9.98}, {"ask": 11.96, "bid": 10.11}, {"ask": 12.45, "bid": 9.82}, {"ask": 12.05, "bid": 10.11}, {"ask": 12.06, "bid": 9.76}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.169982 | ±2% or ±0.002 (wider) | 0.16998 | right |
| `market_order_cost_pct` | 0.084991 | ±2% or ±0.002 (wider) | 0.08499 | right |
| `order` | "limit_near_mid" | exact | "limit_near_mid" | right |

## Question 2 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 50.3927, "1s": 50.3645, "60s": 50.3416}, "price": 50.35, "side": "sell"}, {"mids_after": {"10s": 133.6715, "1s": 133.4638, "60s": 133.4274}, "price": 133.49, "side": "buy"}, {"mids_after": {"10s": 27.4158, "1s": 27.4185, "60s": 27.3325}, "price": 27.37, "side": "buy"}, {"mids_after": {"10s": 45.7385, "1s": 45.7174, "60s": 45.769}, "price": 45.75, "side": "buy"}, {"mids_after": {"10s": 79.6974, "1s": 79.8225, "60s": 79.8106}, "price": 79.81, "side": "buy"}, {"mids_after": {"10s": 168.0334, "1s": 168.0106, "60s": 168.1281}, "price": 168.0, "side": "buy"}, {"mids_after": {"10s": 186.1188, "1s": 186.0978, "60s": 186.0851}, "price": 186.21, "side": "sell"}, {"mids_after": {"10s": 110.5363, "1s": 110.3997, "60s": 110.4075}, "price": 110.43, "side": "buy"}, {"mids_after": {"10s": 35.9771, "1s": 35.9821, "60s": 35.9476}, "price": 35.97, "side": "sell"}, {"mids_after": {"10s": 138.329, "1s": 138.2971, "60s": 138.2788}, "price": 138.37, "side": "sell"}, {"mids_after": {"10s": 87.9078, "1s": 88.097, "60s": 88.0418}, "price": 88.08, "side": "buy"}, {"mids_after": {"10s": 55.6437, "1s": 55.7038, "60s": 55.6495}, "price": 55.64, "side": "buy"}, {"mids_after": {"10s": 48.5463, "1s": 48.5947, "60s": 48.6463}, "price": 48.62, "side": "sell"}, {"mids_after": {"10s": 183.2901, "1s": 183.2377, "60s": 183.4059}, "price": 183.28, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | -0.163487 | ±2% or ±0.3 (wider) | -0.163 | right |
| `adversely_selected` | false | exact | false | right |

## Question 3 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 25.91, "close_price": 26.15, "decision_price": 25.9, "fees": 0.5, "fills": [{"price": 25.88, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "FR8"}, {"arrival_price": 78.73, "close_price": 80.6, "decision_price": 78.43, "fees": 5.0, "fills": [{"price": 78.83, "quantity": 1000}], "intended_quantity": 1000, "side": "buy", "symbol": "KOY9"}, {"arrival_price": 36.39, "close_price": 36.88, "decision_price": 36.34, "fees": 2.5, "fills": [{"price": 36.45, "quantity": 500}], "intended_quantity": 500, "side": "buy", "symbol": "UN1Q"}, {"arrival_price": 117.67, "close_price": 119.56, "decision_price": 117.73, "fees": 0.0, "fills": [], "intended_quantity": 500, "side": "buy", "symbol": "X3D"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 87.3114 | ±2% or ±0.5 (wider) | 87.31 | right |
| `delay_bps` | 20.4992 | ±2% or ±0.5 (wider) | 20.5 | right |
| `opportunity_bps` | 57.8912 | ±2% or ±0.5 (wider) | 57.89 | right |
| `fill_rate` | 0.761905 | ±1% or ±0.005 (wider) | 0.7619 | right |

## Question 4 (`EX-EX-04`): right

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 59.14, "exit_price": 59.07, "limit_price": 59.19, "quantity": 100, "side": "buy"}, {"best_price_reached": 20.35, "exit_price": 20.41, "limit_price": 20.34, "quantity": 100, "side": "buy"}, {"best_price_reached": 41.49, "exit_price": 41.87, "limit_price": 41.49, "quantity": 100, "side": "sell"}, {"best_price_reached": 110.94, "exit_price": 110.71, "limit_price": 110.77, "quantity": 100, "side": "sell"}, {"best_price_reached": 111.26, "exit_price": 111.06, "limit_price": 111.13, "quantity": 100, "side": "buy"}, {"best_price_reached": 22.49, "exit_price": 22.62, "limit_price": 22.49, "quantity": 100, "side": "sell"}, {"best_price_reached": 36.03, "exit_price": 36.08, "limit_price": 36.16, "quantity": 100, "side": "buy"}, {"best_price_reached": 175.25, "exit_price": 176.37, "limit_price": 175.25, "quantity": 100, "side": "sell"}, {"best_price_reached": 142.93, "exit_price": 143.46, "limit_price": 142.93, "quantity": 100, "side": "sell"}, {"best_price_reached": 68.12, "exit_price": 68.46, "limit_price": 68.12, "quantity": 100, "side": "sell"}, {"best_price_reached": 21.0, "exit_price": 20.88, "limit_price": 21.0, "quantity": 100, "side": "buy"}, {"best_price_reached": 86.15, "exit_price": 86.7, "limit_price": 86.27, "quantity": 100, "side": "buy"}, {"best_price_reached": 106.6, "exit_price": 107.08, "limit_price": 106.45, "quantity": 100, "side": "buy"}, {"best_price_reached": 89.73, "exit_price": 90.0, "limit_price": 89.73, "quantity": 100, "side": "sell"}, {"best_price_reached": 26.75, "exit_price": 26.75, "limit_price": 26.7, "quantity": 100, "side": "sell"}, {"best_price_reached": 155.58, "exit_price": 156.88, "limit_price": 155.58, "quantity": 100, "side": "sell"}, {"best_price_reached": 50.01, "exit_price": 50.22, "limit_price": 50.01, "quantity": 100, "side": "sell"}, {"best_price_reached": 123.14, "exit_price": 123.48, "limit_price": 123.14, "quantity": 100, "side": "sell"}, {"best_price_reached": 47.94, "exit_price": 47.83, "limit_price": 47.96, "quantity": 100, "side": "buy"}, {"best_price_reached": 196.68, "exit_price": 198.65, "limit_price": 196.68, "quantity": 100, "side": "sell"}, {"best_price_reached": 98.07, "exit_price": 97.58, "limit_price": 98.07, "quantity": 100, "side": "buy"}, {"best_price_reached": 53.61, "exit_price": 53.25, "limit_price": 53.61, "quantity": 100, "side": "buy"}, {"best_price_reached": 172.84, "exit_price": 172.88, "limit_price": 173.03, "quantity": 100, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 13 | ±1% or ±0.5 (wider) | 13 | right |
| `pnl_trade_through` | 11 | ±1% or ±1 (wider) | 11 | right |
| `pnl_difference` | -756 | ±1% or ±1 (wider) | -756 | right |

## Question 5 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-09-03T17:11:00Z", "minutes": 15}, {"halted_from": "2026-09-03T17:44:00Z", "minutes": 15}, {"halted_from": "2026-09-03T18:39:00Z", "minutes": 10}], "jobs": [{"label": "job_1", "time": "2026-09-03T14:39:30Z"}, {"label": "job_2", "time": "2026-09-03T14:56:30Z"}, {"label": "job_3", "time": "2026-09-03T17:13:00Z"}, {"label": "job_4", "time": "2026-09-03T17:27:00Z"}, {"label": "job_5", "time": "2026-09-03T17:47:30Z"}, {"label": "job_6", "time": "2026-09-03T19:09:30Z"}, {"label": "job_7", "time": "2026-09-03T20:28:30Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6", "job_7"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_3", "job_5"] | exact set | ["job_3", "job_5"] | right |
| `share_affected` | 0.285714 | ±1% or ±0.005 (wider) | 0.2857 | right |
| `first_conflict_wait_seconds` | 780 | ±1% or ±1 (wider) | 780 | right |

## Question 6 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is high. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 13.28, "bid": 10.38}, {"ask": 13.36, "bid": 10.26}, {"ask": 12.46, "bid": 10.88}, {"ask": 13.06, "bid": 10.1}, {"ask": 13.13, "bid": 10.04}, {"ask": 13.37, "bid": 10.29}, {"ask": 12.99, "bid": 10.05}, {"ask": 13.21, "bid": 10.19}, {"ask": 13.06, "bid": 10.32}, {"ask": 13.14, "bid": 10.5}, {"ask": 13.25, "bid": 10.7}, {"ask": 12.92, "bid": 10.19}, {"ask": 13.09, "bid": 10.37}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.245139 | ±2% or ±0.002 (wider) | 0.2451 | right |
| `market_order_cost_pct` | 0.12257 | ±2% or ±0.002 (wider) | 0.1226 | right |
| `order` | "limit_near_mid" | exact | "limit_near_mid" | right |

## Question 7 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 54.5302, "1s": 54.4628, "60s": 54.5321}, "price": 54.47, "side": "buy"}, {"mids_after": {"10s": 143.1585, "1s": 143.1823, "60s": 143.097}, "price": 143.13, "side": "buy"}, {"mids_after": {"10s": 21.435, "1s": 21.4159, "60s": 21.4418}, "price": 21.43, "side": "buy"}, {"mids_after": {"10s": 65.8415, "1s": 65.7639, "60s": 65.7745}, "price": 65.86, "side": "sell"}, {"mids_after": {"10s": 55.3805, "1s": 55.2871, "60s": 55.3431}, "price": 55.33, "side": "sell"}, {"mids_after": {"10s": 51.3527, "1s": 51.2751, "60s": 51.3295}, "price": 51.28, "side": "sell"}, {"mids_after": {"10s": 83.9688, "1s": 83.8727, "60s": 84.0564}, "price": 83.93, "side": "buy"}, {"mids_after": {"10s": 33.7496, "1s": 33.773, "60s": 33.7622}, "price": 33.76, "side": "buy"}, {"mids_after": {"10s": 101.1514, "1s": 101.1377, "60s": 101.2602}, "price": 101.2, "side": "buy"}, {"mids_after": {"10s": 192.5045, "1s": 192.0315, "60s": 192.1361}, "price": 192.23, "side": "buy"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | 3.23387 | ±2% or ±0.3 (wider) | 3.23 | right |
| `adversely_selected` | false | exact | false | right |

## Question 8 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 86.64, "close_price": 85.95, "decision_price": 86.34, "fees": 5.0, "fills": [{"price": 86.84, "quantity": 1000}], "intended_quantity": 1000, "side": "buy", "symbol": "A2IT"}, {"arrival_price": 23.26, "close_price": 23.16, "decision_price": 23.27, "fees": 1.0, "fills": [{"price": 23.22, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "F6FC"}, {"arrival_price": 113.84, "close_price": 113.21, "decision_price": 113.84, "fees": 0.0, "fills": [], "intended_quantity": 100, "side": "sell", "symbol": "G1E"}, {"arrival_price": 46.38, "close_price": 47.5, "decision_price": 46.25, "fees": 0.0, "fills": [], "intended_quantity": 1000, "side": "buy", "symbol": "JY3G"}, {"arrival_price": 92.53, "close_price": 92.88, "decision_price": 92.33, "fees": 2.5, "fills": [{"price": 92.61, "quantity": 500}], "intended_quantity": 500, "side": "buy", "symbol": "K2ND"}, {"arrival_price": 110.58, "close_price": 111.24, "decision_price": 111.0, "fees": 0.0, "fills": [], "intended_quantity": 100, "side": "sell", "symbol": "SP7"}, {"arrival_price": 48.54, "close_price": 48.62, "decision_price": 48.51, "fees": 0.0, "fills": [], "intended_quantity": 100, "side": "buy", "symbol": "UY4Q"}, {"arrival_price": 192.76, "close_price": 191.91, "decision_price": 192.17, "fees": 1.0, "fills": [{"price": 192.84, "quantity": 200}], "intended_quantity": 200, "side": "buy", "symbol": "Y6Z"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 84.0162 | ±2% or ±0.5 (wider) | 84.01 | right |
| `delay_bps` | 20.8686 | ±2% or ±0.5 (wider) | 20.87 | right |
| `opportunity_bps` | 52.1715 | ±2% or ±0.5 (wider) | 52.17 | right |
| `fill_rate` | 0.59375 | ±1% or ±0.005 (wider) | 0.59375 | right |

## Question 9 (`EX-EX-04`): right

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 110.11, "exit_price": 110.77, "limit_price": 110.11, "quantity": 100, "side": "sell"}, {"best_price_reached": 112.78, "exit_price": 112.33, "limit_price": 112.74, "quantity": 100, "side": "sell"}, {"best_price_reached": 47.96, "exit_price": 47.94, "limit_price": 47.85, "quantity": 100, "side": "buy"}, {"best_price_reached": 148.64, "exit_price": 148.74, "limit_price": 148.67, "quantity": 100, "side": "sell"}, {"best_price_reached": 137.82, "exit_price": 137.71, "limit_price": 137.88, "quantity": 100, "side": "buy"}, {"best_price_reached": 150.43, "exit_price": 149.91, "limit_price": 150.43, "quantity": 100, "side": "buy"}, {"best_price_reached": 197.43, "exit_price": 198.11, "limit_price": 197.45, "quantity": 100, "side": "sell"}, {"best_price_reached": 57.34, "exit_price": 57.66, "limit_price": 57.34, "quantity": 100, "side": "sell"}, {"best_price_reached": 164.11, "exit_price": 163.17, "limit_price": 164.11, "quantity": 100, "side": "buy"}, {"best_price_reached": 75.56, "exit_price": 75.19, "limit_price": 75.41, "quantity": 100, "side": "buy"}, {"best_price_reached": 145.96, "exit_price": 144.67, "limit_price": 145.96, "quantity": 100, "side": "buy"}, {"best_price_reached": 83.47, "exit_price": 83.3, "limit_price": 83.45, "quantity": 100, "side": "sell"}, {"best_price_reached": 98.64, "exit_price": 99.03, "limit_price": 98.64, "quantity": 100, "side": "sell"}, {"best_price_reached": 28.97, "exit_price": 29.07, "limit_price": 29.11, "quantity": 100, "side": "sell"}, {"best_price_reached": 37.09, "exit_price": 36.8, "limit_price": 37.09, "quantity": 100, "side": "buy"}, {"best_price_reached": 169.23, "exit_price": 168.25, "limit_price": 169.23, "quantity": 100, "side": "buy"}, {"best_price_reached": 119.49, "exit_price": 119.9, "limit_price": 119.52, "quantity": 100, "side": "buy"}, {"best_price_reached": 75.12, "exit_price": 75.21, "limit_price": 74.99, "quantity": 100, "side": "sell"}, {"best_price_reached": 163.94, "exit_price": 162.97, "limit_price": 163.94, "quantity": 100, "side": "buy"}, {"best_price_reached": 67.18, "exit_price": 66.67, "limit_price": 67.04, "quantity": 100, "side": "sell"}, {"best_price_reached": 84.41, "exit_price": 84.02, "limit_price": 84.41, "quantity": 100, "side": "buy"}, {"best_price_reached": 187.29, "exit_price": 186.31, "limit_price": 187.24, "quantity": 100, "side": "sell"}, {"best_price_reached": 121.78, "exit_price": 121.12, "limit_price": 121.78, "quantity": 100, "side": "buy"}, {"best_price_reached": 121.19, "exit_price": 120.91, "limit_price": 120.99, "quantity": 100, "side": "buy"}, {"best_price_reached": 179.19, "exit_price": 179.5, "limit_price": 179.33, "quantity": 100, "side": "buy"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 11 | ±1% or ±0.5 (wider) | 11 | right |
| `pnl_trade_through` | 202 | ±1% or ±1 (wider) | 202 | right |
| `pnl_difference` | -741 | ±1% or ±1 (wider) | -741 | right |

## Question 10 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-03-05T15:49:00Z", "minutes": 5}, {"halted_from": "2026-03-05T16:36:00Z", "minutes": 15}, {"halted_from": "2026-03-05T19:39:00Z", "minutes": 15}], "jobs": [{"label": "job_1", "time": "2026-03-05T16:37:30Z"}, {"label": "job_2", "time": "2026-03-05T16:38:00Z"}, {"label": "job_3", "time": "2026-03-05T16:41:30Z"}, {"label": "job_4", "time": "2026-03-05T17:22:00Z"}, {"label": "job_5", "time": "2026-03-05T19:09:00Z"}, {"label": "job_6", "time": "2026-03-05T19:24:30Z"}, {"label": "job_7", "time": "2026-03-05T19:54:30Z"}, {"label": "job_8", "time": "2026-03-05T20:10:00Z"}, {"label": "job_9", "time": "2026-03-05T20:36:30Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6", "job_7", "job_8", "job_9"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_1", "job_2", "job_3"] | exact set | ["job_1", "job_2", "job_3"] | right |
| `share_affected` | 0.333333 | ±1% or ±0.005 (wider) | 0.3333 | right |
| `first_conflict_wait_seconds` | 810 | ±1% or ±1 (wider) | 810 | right |

## Question 11 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is low. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 5.39, "bid": 4.39}, {"ask": 5.26, "bid": 4.5}, {"ask": 5.3, "bid": 4.44}, {"ask": 5.43, "bid": 4.29}, {"ask": 5.42, "bid": 4.27}, {"ask": 5.31, "bid": 4.46}, {"ask": 5.38, "bid": 4.53}, {"ask": 5.29, "bid": 4.43}, {"ask": 5.57, "bid": 4.29}, {"ask": 5.26, "bid": 4.52}, {"ask": 5.44, "bid": 4.28}, {"ask": 5.62, "bid": 4.23}, {"ask": 5.41, "bid": 4.42}, {"ask": 5.29, "bid": 4.4}, {"ask": 5.26, "bid": 4.46}, {"ask": 5.56, "bid": 4.44}, {"ask": 5.48, "bid": 4.36}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.201424 | ±2% or ±0.002 (wider) | 0.2014 | right |
| `market_order_cost_pct` | 0.100712 | ±2% or ±0.002 (wider) | 0.1007 | right |
| `order` | "limit_near_mid" | exact | "limit_near_mid" | right |

## Question 12 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 170.8456, "1s": 171.1894, "60s": 170.8663}, "price": 171.09, "side": "buy"}, {"mids_after": {"10s": 106.9013, "1s": 106.7274, "60s": 106.9588}, "price": 106.74, "side": "sell"}, {"mids_after": {"10s": 85.5744, "1s": 85.5246, "60s": 85.5053}, "price": 85.49, "side": "sell"}, {"mids_after": {"10s": 188.9376, "1s": 189.0686, "60s": 189.0502}, "price": 189.32, "side": "buy"}, {"mids_after": {"10s": 100.8059, "1s": 100.7286, "60s": 100.9835}, "price": 100.72, "side": "sell"}, {"mids_after": {"10s": 138.1319, "1s": 138.2322, "60s": 138.1136}, "price": 138.31, "side": "buy"}, {"mids_after": {"10s": 136.0735, "1s": 135.9553, "60s": 136.1242}, "price": 136.06, "side": "sell"}, {"mids_after": {"10s": 150.5591, "1s": 150.4598, "60s": 150.5194}, "price": 150.64, "side": "buy"}, {"mids_after": {"10s": 198.8447, "1s": 198.9636, "60s": 199.0041}, "price": 198.78, "side": "sell"}, {"mids_after": {"10s": 89.6889, "1s": 89.7359, "60s": 89.6997}, "price": 89.72, "side": "buy"}, {"mids_after": {"10s": 91.8455, "1s": 91.8225, "60s": 91.81}, "price": 91.78, "side": "sell"}, {"mids_after": {"10s": 148.438, "1s": 148.3394, "60s": 148.4788}, "price": 148.22, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | -11.4138 | ±2% or ±0.3 (wider) | -11.41 | right |
| `adversely_selected` | true | exact | true | right |

## Question 13 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 142.62, "close_price": 145.66, "decision_price": 142.07, "fees": 5.0, "fills": [{"price": 142.88, "quantity": 1000}], "intended_quantity": 1000, "side": "buy", "symbol": "D4R"}, {"arrival_price": 257.69, "close_price": 261.97, "decision_price": 257.65, "fees": 5.0, "fills": [{"price": 257.82, "quantity": 1000}], "intended_quantity": 1000, "side": "buy", "symbol": "GSH8"}, {"arrival_price": 152.56, "close_price": 148.81, "decision_price": 152.93, "fees": 0.5, "fills": [{"price": 152.18, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "H4H"}, {"arrival_price": 110.56, "close_price": 110.65, "decision_price": 110.52, "fees": 5.0, "fills": [{"price": 110.26, "quantity": 1000}], "intended_quantity": 1000, "side": "sell", "symbol": "O5T"}, {"arrival_price": 32.78, "close_price": 32.02, "decision_price": 32.84, "fees": 0.5, "fills": [{"price": 32.71, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "OSI3"}, {"arrival_price": 26.98, "close_price": 27.15, "decision_price": 26.97, "fees": 0.0, "fills": [], "intended_quantity": 500, "side": "sell", "symbol": "WB8N"}, {"arrival_price": 101.38, "close_price": 101.61, "decision_price": 101.32, "fees": 2.5, "fills": [{"price": 101.23, "quantity": 500}], "intended_quantity": 500, "side": "sell", "symbol": "ZB8"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 21.9491 | ±2% or ±0.5 (wider) | 21.95 | right |
| `delay_bps` | 9.49471 | ±2% or ±0.5 (wider) | 9.495 | right |
| `opportunity_bps` | -1.5178 | ±2% or ±0.5 (wider) | -1.518 | right |
| `fill_rate` | 0.880952 | ±1% or ±0.005 (wider) | 0.881 | right |

## Question 14 (`EX-EX-04`): right

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 191.8, "exit_price": 189.94, "limit_price": 191.8, "quantity": 100, "side": "buy"}, {"best_price_reached": 136.01, "exit_price": 134.73, "limit_price": 136.01, "quantity": 100, "side": "buy"}, {"best_price_reached": 112.0, "exit_price": 111.29, "limit_price": 112.0, "quantity": 100, "side": "buy"}, {"best_price_reached": 47.82, "exit_price": 47.89, "limit_price": 48.0, "quantity": 100, "side": "sell"}, {"best_price_reached": 141.1, "exit_price": 140.47, "limit_price": 140.96, "quantity": 100, "side": "buy"}, {"best_price_reached": 135.08, "exit_price": 134.76, "limit_price": 135.21, "quantity": 100, "side": "buy"}, {"best_price_reached": 75.51, "exit_price": 75.92, "limit_price": 75.64, "quantity": 100, "side": "buy"}, {"best_price_reached": 37.0, "exit_price": 36.97, "limit_price": 36.9, "quantity": 100, "side": "sell"}, {"best_price_reached": 138.16, "exit_price": 138.25, "limit_price": 138.21, "quantity": 100, "side": "buy"}, {"best_price_reached": 77.65, "exit_price": 77.09, "limit_price": 77.65, "quantity": 100, "side": "buy"}, {"best_price_reached": 199.25, "exit_price": 199.44, "limit_price": 199.11, "quantity": 100, "side": "sell"}, {"best_price_reached": 147.65, "exit_price": 147.41, "limit_price": 147.69, "quantity": 100, "side": "buy"}, {"best_price_reached": 36.41, "exit_price": 36.56, "limit_price": 36.41, "quantity": 100, "side": "sell"}, {"best_price_reached": 178.08, "exit_price": 177.15, "limit_price": 178.08, "quantity": 100, "side": "buy"}, {"best_price_reached": 121.33, "exit_price": 121.59, "limit_price": 121.33, "quantity": 100, "side": "sell"}, {"best_price_reached": 69.99, "exit_price": 70.17, "limit_price": 69.92, "quantity": 100, "side": "sell"}, {"best_price_reached": 111.62, "exit_price": 110.63, "limit_price": 111.62, "quantity": 100, "side": "buy"}, {"best_price_reached": 159.76, "exit_price": 159.42, "limit_price": 159.76, "quantity": 100, "side": "buy"}, {"best_price_reached": 167.98, "exit_price": 166.5, "limit_price": 167.98, "quantity": 100, "side": "buy"}, {"best_price_reached": 106.83, "exit_price": 107.18, "limit_price": 107.02, "quantity": 100, "side": "buy"}, {"best_price_reached": 93.46, "exit_price": 92.92, "limit_price": 93.46, "quantity": 100, "side": "buy"}, {"best_price_reached": 76.87, "exit_price": 77.35, "limit_price": 76.87, "quantity": 100, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 12 | ±1% or ±0.5 (wider) | 12 | right |
| `pnl_trade_through` | -90 | ±1% or ±1 (wider) | -90 | right |
| `pnl_difference` | -958 | ±1% or ±1 (wider) | -958 | right |

## Question 15 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-10-19T15:00:00Z", "minutes": 5}, {"halted_from": "2026-10-19T16:59:00Z", "minutes": 10}, {"halted_from": "2026-10-19T18:11:00Z", "minutes": 10}], "jobs": [{"label": "job_1", "time": "2026-10-19T15:02:00Z"}, {"label": "job_2", "time": "2026-10-19T15:53:00Z"}, {"label": "job_3", "time": "2026-10-19T16:25:30Z"}, {"label": "job_4", "time": "2026-10-19T17:24:00Z"}, {"label": "job_5", "time": "2026-10-19T18:33:30Z"}, {"label": "job_6", "time": "2026-10-19T19:05:30Z"}, {"label": "job_7", "time": "2026-10-19T19:35:30Z"}, {"label": "job_8", "time": "2026-10-19T19:51:00Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6", "job_7", "job_8"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_1"] | exact set | ["job_1"] | right |
| `share_affected` | 0.125 | ±1% or ±0.005 (wider) | 0.125 | right |
| `first_conflict_wait_seconds` | 180 | ±1% or ±1 (wider) | 180 | right |

## Question 16 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is high. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 9.52, "bid": 8.36}, {"ask": 10.0, "bid": 7.96}, {"ask": 9.5, "bid": 8.2}, {"ask": 10.04, "bid": 7.95}, {"ask": 9.35, "bid": 8.15}, {"ask": 9.54, "bid": 8.16}, {"ask": 9.77, "bid": 8.16}, {"ask": 10.06, "bid": 8.21}, {"ask": 9.62, "bid": 7.88}, {"ask": 9.63, "bid": 8.43}, {"ask": 9.9, "bid": 7.81}, {"ask": 9.73, "bid": 7.9}, {"ask": 10.03, "bid": 8.1}, {"ask": 9.98, "bid": 7.79}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.200687 | ±2% or ±0.002 (wider) | 0.2007 | right |
| `market_order_cost_pct` | 0.100344 | ±2% or ±0.002 (wider) | 0.1003 | right |
| `order` | "limit_near_mid" | exact | "limit_near_mid" | right |
