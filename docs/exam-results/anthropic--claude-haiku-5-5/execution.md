# Market structure, microstructure, high-frequency trading and execution (`execution`): 15 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:50 UTC, exam version `aed85bdc1bf553a6`, run `exm_01a2452e792b412c3fda410a6934ef36`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `EX-EX-01` | Measure the gap between paper and real fills. | 4 of 4 |
| `EX-EX-02` | Pick an order type and limit for an option. | 3 of 3 |
| `EX-EX-03` | Read adverse selection from markouts. | 3 of 3 |
| `EX-EX-04` | Spot an unrealistic simulator fill rule. | 2 of 3 |
| `EX-EX-05` | Handle trading halts in scheduled order jobs. | 3 of 3 |

## Question 1 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 245.18, "close_price": 244.14, "decision_price": 244.96, "fees": 0.5, "fills": [{"price": 244.99, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "D9SV"}, {"arrival_price": 298.21, "close_price": 294.36, "decision_price": 298.71, "fees": 0.0, "fills": [], "intended_quantity": 500, "side": "sell", "symbol": "JTB6"}, {"arrival_price": 218.61, "close_price": 216.63, "decision_price": 219.18, "fees": 0.5, "fills": [{"price": 218.37, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "KVE3"}, {"arrival_price": 46.48, "close_price": 46.2, "decision_price": 46.52, "fees": 2.5, "fills": [{"price": 46.38, "quantity": 500}], "intended_quantity": 500, "side": "sell", "symbol": "NL5"}, {"arrival_price": 238.61, "close_price": 234.13, "decision_price": 239.03, "fees": 0.0, "fills": [], "intended_quantity": 100, "side": "sell", "symbol": "RT3U"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 115.938 | ±2% or ±0.5 (wider) | 115.94 | right |
| `delay_bps` | 2.26401 | ±2% or ±0.5 (wider) | 2.26 | right |
| `opportunity_bps` | 109.701 | ±2% or ±0.5 (wider) | 109.7 | right |
| `fill_rate` | 0.538462 | ±1% or ±0.005 (wider) | 0.5385 | right |

## Question 2 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 148.9853, "1s": 149.0473, "60s": 149.2022}, "price": 149.18, "side": "sell"}, {"mids_after": {"10s": 121.1661, "1s": 121.395, "60s": 121.3278}, "price": 121.29, "side": "sell"}, {"mids_after": {"10s": 22.5501, "1s": 22.536, "60s": 22.5497}, "price": 22.56, "side": "sell"}, {"mids_after": {"10s": 32.5063, "1s": 32.518, "60s": 32.5053}, "price": 32.52, "side": "buy"}, {"mids_after": {"10s": 28.9249, "1s": 28.9439, "60s": 28.9157}, "price": 28.97, "side": "buy"}, {"mids_after": {"10s": 79.0138, "1s": 79.1114, "60s": 79.0988}, "price": 79.06, "side": "sell"}, {"mids_after": {"10s": 61.3428, "1s": 61.3786, "60s": 61.3099}, "price": 61.37, "side": "sell"}, {"mids_after": {"10s": 145.3851, "1s": 145.5655, "60s": 145.5639}, "price": 145.47, "side": "buy"}, {"mids_after": {"10s": 45.9877, "1s": 45.9577, "60s": 45.9313}, "price": 45.96, "side": "sell"}, {"mids_after": {"10s": 88.4726, "1s": 88.6298, "60s": 88.511}, "price": 88.52, "side": "sell"}, {"mids_after": {"10s": 178.0734, "1s": 178.1847, "60s": 178.157}, "price": 178.19, "side": "buy"}, {"mids_after": {"10s": 71.6061, "1s": 71.5943, "60s": 71.5322}, "price": 71.65, "side": "buy"}, {"mids_after": {"10s": 133.5191, "1s": 133.6189, "60s": 133.6657}, "price": 133.71, "side": "sell"}, {"mids_after": {"10s": 195.7193, "1s": 196.0269, "60s": 196.1042}, "price": 196.09, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | -1.45752 | ±2% or ±0.3 (wider) | -1.46 | right |
| `adversely_selected` | false | exact | false | right |

## Question 3 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is low. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 8.04, "bid": 6.92}, {"ask": 8.16, "bid": 6.83}, {"ask": 8.2, "bid": 6.9}, {"ask": 8.48, "bid": 6.62}, {"ask": 8.27, "bid": 6.82}, {"ask": 8.51, "bid": 6.79}, {"ask": 8.27, "bid": 6.47}, {"ask": 8.46, "bid": 6.56}, {"ask": 8.09, "bid": 6.83}, {"ask": 8.34, "bid": 6.75}, {"ask": 8.11, "bid": 6.81}, {"ask": 8.12, "bid": 6.52}, {"ask": 8.06, "bid": 6.96}, {"ask": 8.3, "bid": 6.73}, {"ask": 8.24, "bid": 6.72}, {"ask": 8.37, "bid": 6.54}, {"ask": 8.09, "bid": 7.07}, {"ask": 8.05, "bid": 7.0}, {"ask": 8.4, "bid": 6.6}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.203209 | ±2% or ±0.002 (wider) | 0.2032 | right |
| `market_order_cost_pct` | 0.101604 | ±2% or ±0.002 (wider) | 0.1016 | right |
| `order` | "limit_near_mid" | exact | "limit_near_mid" | right |

## Question 4 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-08-10T16:35:00Z", "minutes": 10}, {"halted_from": "2026-08-10T17:39:00Z", "minutes": 10}], "jobs": [{"label": "job_1", "time": "2026-08-10T14:54:00Z"}, {"label": "job_2", "time": "2026-08-10T15:18:00Z"}, {"label": "job_3", "time": "2026-08-10T15:22:30Z"}, {"label": "job_4", "time": "2026-08-10T15:46:00Z"}, {"label": "job_5", "time": "2026-08-10T15:55:30Z"}, {"label": "job_6", "time": "2026-08-10T16:43:00Z"}, {"label": "job_7", "time": "2026-08-10T17:22:00Z"}, {"label": "job_8", "time": "2026-08-10T17:41:00Z"}, {"label": "job_9", "time": "2026-08-10T19:01:30Z"}, {"label": "job_10", "time": "2026-08-10T20:06:00Z"}, {"label": "job_11", "time": "2026-08-10T20:25:00Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6", "job_7", "job_8", "job_9", "job_10", "job_11"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_6", "job_8"] | exact set | ["job_6", "job_8"] | right |
| `share_affected` | 0.181818 | ±1% or ±0.005 (wider) | 0.1818 | right |
| `first_conflict_wait_seconds` | 120 | ±1% or ±1 (wider) | 120 | right |

## Question 5 (`EX-EX-04`): right

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 94.1, "exit_price": 94.02, "limit_price": 94.03, "quantity": 100, "side": "sell"}, {"best_price_reached": 84.16, "exit_price": 84.93, "limit_price": 84.16, "quantity": 100, "side": "sell"}, {"best_price_reached": 146.23, "exit_price": 146.4, "limit_price": 146.11, "quantity": 100, "side": "sell"}, {"best_price_reached": 43.4, "exit_price": 43.51, "limit_price": 43.59, "quantity": 100, "side": "sell"}, {"best_price_reached": 63.73, "exit_price": 64.04, "limit_price": 63.73, "quantity": 100, "side": "sell"}, {"best_price_reached": 179.3, "exit_price": 180.74, "limit_price": 179.3, "quantity": 100, "side": "sell"}, {"best_price_reached": 81.44, "exit_price": 81.06, "limit_price": 81.37, "quantity": 100, "side": "buy"}, {"best_price_reached": 101.25, "exit_price": 101.66, "limit_price": 101.38, "quantity": 100, "side": "buy"}, {"best_price_reached": 141.21, "exit_price": 140.7, "limit_price": 141.21, "quantity": 100, "side": "buy"}, {"best_price_reached": 37.27, "exit_price": 37.41, "limit_price": 37.29, "quantity": 100, "side": "buy"}, {"best_price_reached": 79.19, "exit_price": 79.4, "limit_price": 79.06, "quantity": 100, "side": "buy"}, {"best_price_reached": 123.19, "exit_price": 122.87, "limit_price": 123.32, "quantity": 100, "side": "sell"}, {"best_price_reached": 107.83, "exit_price": 108.77, "limit_price": 107.83, "quantity": 100, "side": "sell"}, {"best_price_reached": 98.98, "exit_price": 99.42, "limit_price": 98.98, "quantity": 100, "side": "sell"}, {"best_price_reached": 149.64, "exit_price": 150.12, "limit_price": 149.69, "quantity": 100, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `pnl_trade_through` | 12 | ±1% or ±1 (wider) | 12 | right |
| `pnl_difference` | -441 | ±1% or ±1 (wider) | -441 | right |

## Question 6 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 229.53, "close_price": 224.89, "decision_price": 230.26, "fees": 1.0, "fills": [{"price": 229.1, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "BUO6"}, {"arrival_price": 196.82, "close_price": 197.4, "decision_price": 197.18, "fees": 1.0, "fills": [{"price": 196.33, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "EDZ3"}, {"arrival_price": 181.33, "close_price": 181.46, "decision_price": 181.84, "fees": 0.5, "fills": [{"price": 180.91, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "G4AO"}, {"arrival_price": 69.83, "close_price": 71.61, "decision_price": 69.56, "fees": 5.0, "fills": [{"price": 69.91, "quantity": 1000}], "intended_quantity": 1000, "side": "buy", "symbol": "H6HC"}, {"arrival_price": 166.1, "close_price": 166.8, "decision_price": 166.09, "fees": 2.5, "fills": [{"price": 166.09, "quantity": 500}], "intended_quantity": 500, "side": "sell", "symbol": "JL9"}, {"arrival_price": 86.96, "close_price": 87.46, "decision_price": 86.65, "fees": 0.0, "fills": [], "intended_quantity": 1000, "side": "buy", "symbol": "KML5"}, {"arrival_price": 191.12, "close_price": 191.21, "decision_price": 191.33, "fees": 1.0, "fills": [{"price": 190.6, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "UC7L"}, {"arrival_price": 96.14, "close_price": 96.46, "decision_price": 96.15, "fees": 1.0, "fills": [{"price": 96.4, "quantity": 200}], "intended_quantity": 200, "side": "buy", "symbol": "UC9"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 46.5258 | ±2% or ±0.5 (wider) | 46.52 | right |
| `delay_bps` | 14.3348 | ±2% or ±0.5 (wider) | 14.33 | right |
| `opportunity_bps` | 20.2286 | ±2% or ±0.5 (wider) | 20.23 | right |
| `fill_rate` | 0.705882 | ±1% or ±0.005 (wider) | 0.7059 | right |

## Question 7 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 196.1266, "1s": 195.9976, "60s": 196.243}, "price": 195.93, "side": "sell"}, {"mids_after": {"10s": 163.8365, "1s": 163.7814, "60s": 163.8581}, "price": 164.02, "side": "buy"}, {"mids_after": {"10s": 131.4937, "1s": 131.614, "60s": 131.6833}, "price": 131.61, "side": "buy"}, {"mids_after": {"10s": 137.9502, "1s": 137.9433, "60s": 137.7911}, "price": 138.0, "side": "buy"}, {"mids_after": {"10s": 198.4126, "1s": 198.2809, "60s": 198.5125}, "price": 198.18, "side": "sell"}, {"mids_after": {"10s": 85.5591, "1s": 85.5696, "60s": 85.552}, "price": 85.64, "side": "buy"}, {"mids_after": {"10s": 134.1109, "1s": 134.0668, "60s": 133.874}, "price": 134.18, "side": "buy"}, {"mids_after": {"10s": 163.4049, "1s": 163.1141, "60s": 163.1617}, "price": 163.27, "side": "buy"}, {"mids_after": {"10s": 21.0833, "1s": 21.0911, "60s": 21.0873}, "price": 21.08, "side": "sell"}, {"mids_after": {"10s": 88.4104, "1s": 88.378, "60s": 88.442}, "price": 88.5, "side": "buy"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | -10.1922 | ±2% or ±0.3 (wider) | -10.19 | right |
| `adversely_selected` | true | exact | true | right |

## Question 8 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is high. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 3.76, "bid": 3.6}, {"ask": 3.83, "bid": 3.75}, {"ask": 3.83, "bid": 3.68}, {"ask": 3.76, "bid": 3.66}, {"ask": 3.82, "bid": 3.66}, {"ask": 3.78, "bid": 3.66}, {"ask": 3.8, "bid": 3.68}, {"ask": 3.77, "bid": 3.68}, {"ask": 3.77, "bid": 3.65}, {"ask": 3.77, "bid": 3.65}, {"ask": 3.74, "bid": 3.64}, {"ask": 3.81, "bid": 3.69}, {"ask": 3.84, "bid": 3.7}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.0322581 | ±2% or ±0.002 (wider) | 0.0323 | right |
| `market_order_cost_pct` | 0.016129 | ±2% or ±0.002 (wider) | 0.0161 | right |
| `order` | "limit_at_ask" | exact | "limit_at_ask" | right |

## Question 9 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-03-20T18:16:00Z", "minutes": 5}], "jobs": [{"label": "job_1", "time": "2026-03-20T15:41:30Z"}, {"label": "job_2", "time": "2026-03-20T16:49:00Z"}, {"label": "job_3", "time": "2026-03-20T17:35:00Z"}, {"label": "job_4", "time": "2026-03-20T18:18:00Z"}, {"label": "job_5", "time": "2026-03-20T18:52:00Z"}, {"label": "job_6", "time": "2026-03-20T18:56:00Z"}, {"label": "job_7", "time": "2026-03-20T19:02:30Z"}, {"label": "job_8", "time": "2026-03-20T20:15:00Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6", "job_7", "job_8"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_4"] | exact set | ["job_4"] | right |
| `share_affected` | 0.125 | ±1% or ±0.005 (wider) | 0.125 | right |
| `first_conflict_wait_seconds` | 180 | ±1% or ±1 (wider) | 180 | right |

## Question 10 (`EX-EX-04`): wrong

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 54.14, "exit_price": 53.85, "limit_price": 53.99, "quantity": 100, "side": "buy"}, {"best_price_reached": 91.03, "exit_price": 91.05, "limit_price": 90.97, "quantity": 100, "side": "sell"}, {"best_price_reached": 121.6, "exit_price": 121.81, "limit_price": 121.55, "quantity": 100, "side": "sell"}, {"best_price_reached": 189.45, "exit_price": 188.93, "limit_price": 189.45, "quantity": 100, "side": "buy"}, {"best_price_reached": 146.51, "exit_price": 147.35, "limit_price": 146.51, "quantity": 100, "side": "sell"}, {"best_price_reached": 61.78, "exit_price": 61.68, "limit_price": 61.91, "quantity": 100, "side": "sell"}, {"best_price_reached": 175.81, "exit_price": 175.13, "limit_price": 175.73, "quantity": 100, "side": "buy"}, {"best_price_reached": 130.37, "exit_price": 129.91, "limit_price": 130.37, "quantity": 100, "side": "buy"}, {"best_price_reached": 119.35, "exit_price": 119.5, "limit_price": 119.53, "quantity": 100, "side": "sell"}, {"best_price_reached": 85.83, "exit_price": 85.62, "limit_price": 85.81, "quantity": 100, "side": "sell"}, {"best_price_reached": 110.73, "exit_price": 110.86, "limit_price": 110.56, "quantity": 100, "side": "sell"}, {"best_price_reached": 60.35, "exit_price": 60.48, "limit_price": 60.27, "quantity": 100, "side": "buy"}, {"best_price_reached": 175.32, "exit_price": 175.39, "limit_price": 175.49, "quantity": 100, "side": "buy"}, {"best_price_reached": 149.59, "exit_price": 150.08, "limit_price": 149.53, "quantity": 100, "side": "buy"}, {"best_price_reached": 199.33, "exit_price": 199.01, "limit_price": 199.46, "quantity": 100, "side": "buy"}, {"best_price_reached": 179.04, "exit_price": 177.67, "limit_price": 179.04, "quantity": 100, "side": "buy"}, {"best_price_reached": 57.4, "exit_price": 57.56, "limit_price": 57.55, "quantity": 100, "side": "buy"}, {"best_price_reached": 188.47, "exit_price": 187.65, "limit_price": 188.47, "quantity": 100, "side": "buy"}, {"best_price_reached": 30.94, "exit_price": 31.22, "limit_price": 30.94, "quantity": 100, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `pnl_trade_through` | -99 | ±1% or ±1 (wider) | 9 | wrong |
| `pnl_difference` | -429 | ±1% or ±1 (wider) | 205 | wrong |

## Question 11 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 101.5, "close_price": 100.81, "decision_price": 101.82, "fees": 1.0, "fills": [{"price": 101.4, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "B4GR"}, {"arrival_price": 24.2, "close_price": 24.54, "decision_price": 24.15, "fees": 2.5, "fills": [{"price": 24.24, "quantity": 500}], "intended_quantity": 500, "side": "buy", "symbol": "BV3"}, {"arrival_price": 64.82, "close_price": 65.06, "decision_price": 64.63, "fees": 0.0, "fills": [], "intended_quantity": 200, "side": "buy", "symbol": "C1JI"}, {"arrival_price": 117.98, "close_price": 118.36, "decision_price": 118.01, "fees": 0.0, "fills": [], "intended_quantity": 1000, "side": "buy", "symbol": "I5RB"}, {"arrival_price": 126.09, "close_price": 122.46, "decision_price": 126.18, "fees": 1.0, "fills": [{"price": 125.93, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "M9T"}, {"arrival_price": 177.08, "close_price": 175.73, "decision_price": 176.38, "fees": 0.5, "fills": [{"price": 177.52, "quantity": 100}], "intended_quantity": 100, "side": "buy", "symbol": "NA8"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 35.5881 | ±2% or ±0.5 (wider) | 35.59 | right |
| `delay_bps` | 8.58186 | ±2% or ±0.5 (wider) | 8.58 | right |
| `opportunity_bps` | 21.1395 | ±2% or ±0.5 (wider) | 21.14 | right |
| `fill_rate` | 0.454545 | ±1% or ±0.005 (wider) | 0.4545 | right |

## Question 12 (`EX-EX-03`): right

Tests: Read adverse selection from markouts.

<details><summary>The question as asked</summary>

```text
A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds later. A note says the fills are fine because each earns half the spread. Compute each fill's signed 60-second markout (mid 60 seconds later minus fill, in the trader's favour, bps of the fill) and say whether the fills are adversely selected at 60 seconds (mean below 0 with t below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number of fills))).

Data (JSON):
{"fills": [{"mids_after": {"10s": 143.2131, "1s": 143.2384, "60s": 143.066}, "price": 143.25, "side": "buy"}, {"mids_after": {"10s": 183.5473, "1s": 183.6959, "60s": 183.3659}, "price": 183.68, "side": "buy"}, {"mids_after": {"10s": 47.7941, "1s": 47.8199, "60s": 47.8584}, "price": 47.83, "side": "sell"}, {"mids_after": {"10s": 58.4158, "1s": 58.4456, "60s": 58.4493}, "price": 58.41, "side": "buy"}, {"mids_after": {"10s": 158.4995, "1s": 158.5859, "60s": 158.3555}, "price": 158.48, "side": "buy"}, {"mids_after": {"10s": 25.2651, "1s": 25.2822, "60s": 25.2461}, "price": 25.29, "side": "buy"}, {"mids_after": {"10s": 186.8708, "1s": 186.8794, "60s": 186.8686}, "price": 186.86, "side": "buy"}, {"mids_after": {"10s": 26.6812, "1s": 26.6538, "60s": 26.6748}, "price": 26.66, "side": "buy"}, {"mids_after": {"10s": 165.4441, "1s": 165.4065, "60s": 165.5161}, "price": 165.31, "side": "buy"}, {"mids_after": {"10s": 93.0522, "1s": 92.9169, "60s": 92.9898}, "price": 92.95, "side": "sell"}, {"mids_after": {"10s": 179.9246, "1s": 179.9962, "60s": 179.7437}, "price": 179.94, "side": "buy"}, {"mids_after": {"10s": 76.5438, "1s": 76.5944, "60s": 76.603}, "price": 76.6, "side": "buy"}, {"mids_after": {"10s": 64.6493, "1s": 64.6557, "60s": 64.6762}, "price": 64.67, "side": "sell"}, {"mids_after": {"10s": 92.7243, "1s": 92.7086, "60s": 92.7072}, "price": 92.71, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- markout_60s_bps: a number. average 60-second markout over all fills, bps of the fill price (Graded right within 2% of the answer or 0.3, whichever is wider.)
- adversely_selected: true or false. true if fills are adversely selected
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `markout_60s_bps` | -3.66757 | ±2% or ±0.3 (wider) | -3.67 | right |
| `adversely_selected` | false | exact | false | right |

## Question 13 (`EX-EX-02`): right

Tests: Pick an order type and limit for an option.

<details><summary>The question as asked</summary>

```text
You need to buy 5 contracts of an option. The last few minutes of quotes are listed (top-of-book size 10 to 50 contracts). Urgency is low. Measure the spread (as a share of mid) and what a market buy pays against mid, then pick an order. House rule: never send a market order on an option. If urgency is high and the median spread is at most 10% of mid, send a limit at the ask; otherwise work a limit near mid.

Data (JSON):
{"quotes": [{"ask": 8.98, "bid": 7.34}, {"ask": 9.18, "bid": 6.9}, {"ask": 8.92, "bid": 7.45}, {"ask": 8.88, "bid": 7.32}, {"ask": 8.79, "bid": 7.44}, {"ask": 9.24, "bid": 7.18}, {"ask": 8.77, "bid": 7.55}, {"ask": 8.84, "bid": 7.45}, {"ask": 8.99, "bid": 7.12}, {"ask": 9.5, "bid": 7.23}, {"ask": 9.16, "bid": 7.12}, {"ask": 9.27, "bid": 7.02}, {"ask": 8.61, "bid": 7.27}, {"ask": 8.82, "bid": 7.54}, {"ask": 9.16, "bid": 7.47}, {"ask": 9.26, "bid": 7.01}, {"ask": 8.67, "bid": 7.48}]}

Answer with one JSON object with exactly these keys:
- median_spread_pct: a number. median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- market_order_cost_pct: a number. cost of a market buy against mid: median over the quotes of (ask - mid) / mid, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- order: exactly one of ["market", "limit_near_mid", "limit_at_ask"]. order type under the house rule
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `median_spread_pct` | 0.20098 | ±2% or ±0.002 (wider) | 0.201 | right |
| `market_order_cost_pct` | 0.10049 | ±2% or ±0.002 (wider) | 0.1005 | right |
| `order` | "limit_near_mid" | exact | "limit_near_mid" | right |

## Question 14 (`EX-EX-05`): right

Tests: Handle trading halts in scheduled order jobs.

<details><summary>The question as asked</summary>

```text
A stock had trading pauses during the session (listed: start time and length). An order job runs at each of the times listed (UTC, in time order). A job hits a pause if it runs at or after the pause starts and before trading resumes; a job exactly at the resume time does not. Which jobs would send orders into a halted market, and how long would the earliest such job wait for trading to resume?

Data (JSON):
{"halts": [{"halted_from": "2026-03-06T16:32:00Z", "minutes": 5}, {"halted_from": "2026-03-06T17:35:00Z", "minutes": 5}, {"halted_from": "2026-03-06T18:22:00Z", "minutes": 10}], "jobs": [{"label": "job_1", "time": "2026-03-06T14:48:30Z"}, {"label": "job_2", "time": "2026-03-06T15:16:00Z"}, {"label": "job_3", "time": "2026-03-06T15:46:30Z"}, {"label": "job_4", "time": "2026-03-06T16:34:00Z"}, {"label": "job_5", "time": "2026-03-06T16:47:00Z"}, {"label": "job_6", "time": "2026-03-06T17:36:00Z"}, {"label": "job_7", "time": "2026-03-06T18:10:30Z"}, {"label": "job_8", "time": "2026-03-06T19:02:30Z"}, {"label": "job_9", "time": "2026-03-06T19:08:00Z"}, {"label": "job_10", "time": "2026-03-06T19:59:30Z"}, {"label": "job_11", "time": "2026-03-06T20:29:00Z"}]}

Answer with one JSON object with exactly these keys:
- jobs_hitting_halts: a list of every option that applies (possibly empty) from ["job_1", "job_2", "job_3", "job_4", "job_5", "job_6", "job_7", "job_8", "job_9", "job_10", "job_11"]. jobs scheduled while the stock is halted
- share_affected: a number. share of jobs that hit a halt, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- first_conflict_wait_seconds: a number. seconds the earliest job that hits a halt waits for trading to resume (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `jobs_hitting_halts` | ["job_4", "job_6"] | exact set | ["job_4", "job_6"] | right |
| `share_affected` | 0.181818 | ±1% or ±0.005 (wider) | 0.1818 | right |
| `first_conflict_wait_seconds` | 180 | ±1% or ±1 (wider) | 180 | right |

## Question 15 (`EX-EX-04`): right

Tests: Spot an unrealistic simulator fill rule.

<details><summary>The question as asked</summary>

```text
A backtest log lists resting limit orders, the best price reached while each rested and the price the position was marked at. The simulator fills an order whenever the price touches its limit. Rerun with fills only when the price trades through the limit by at least one tick (0.01).

Data (JSON):
{"orders": [{"best_price_reached": 103.57, "exit_price": 103.34, "limit_price": 103.77, "quantity": 100, "side": "sell"}, {"best_price_reached": 65.74, "exit_price": 65.88, "limit_price": 65.83, "quantity": 100, "side": "sell"}, {"best_price_reached": 158.09, "exit_price": 158.4, "limit_price": 158.22, "quantity": 100, "side": "buy"}, {"best_price_reached": 39.63, "exit_price": 39.83, "limit_price": 39.69, "quantity": 100, "side": "buy"}, {"best_price_reached": 31.49, "exit_price": 31.39, "limit_price": 31.43, "quantity": 100, "side": "sell"}, {"best_price_reached": 115.26, "exit_price": 115.12, "limit_price": 115.16, "quantity": 100, "side": "sell"}, {"best_price_reached": 75.21, "exit_price": 74.84, "limit_price": 75.21, "quantity": 100, "side": "buy"}, {"best_price_reached": 163.63, "exit_price": 163.03, "limit_price": 163.8, "quantity": 100, "side": "sell"}, {"best_price_reached": 96.79, "exit_price": 97.47, "limit_price": 96.79, "quantity": 100, "side": "sell"}, {"best_price_reached": 83.42, "exit_price": 82.74, "limit_price": 83.42, "quantity": 100, "side": "buy"}, {"best_price_reached": 139.54, "exit_price": 140.06, "limit_price": 139.54, "quantity": 100, "side": "sell"}, {"best_price_reached": 190.54, "exit_price": 191.25, "limit_price": 190.54, "quantity": 100, "side": "sell"}, {"best_price_reached": 127.49, "exit_price": 126.72, "limit_price": 127.37, "quantity": 100, "side": "sell"}, {"best_price_reached": 166.98, "exit_price": 167.24, "limit_price": 167.06, "quantity": 100, "side": "buy"}, {"best_price_reached": 168.21, "exit_price": 167.37, "limit_price": 168.21, "quantity": 100, "side": "buy"}, {"best_price_reached": 99.62, "exit_price": 99.45, "limit_price": 99.48, "quantity": 100, "side": "sell"}, {"best_price_reached": 99.87, "exit_price": 99.23, "limit_price": 99.83, "quantity": 100, "side": "sell"}, {"best_price_reached": 76.75, "exit_price": 76.46, "limit_price": 76.75, "quantity": 100, "side": "buy"}, {"best_price_reached": 117.14, "exit_price": 117.46, "limit_price": 117.15, "quantity": 100, "side": "sell"}]}

Answer with one JSON object with exactly these keys:
- fills_lost: a number. fills that disappear under the stricter rule (Graded right within 1% of the answer or 0.5, whichever is wider.)
- pnl_trade_through: a number. total P/L with trade-through fills (Graded right within 1% of the answer or 1, whichever is wider.)
- pnl_difference: a number. fill-on-touch P/L minus trade-through P/L (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fills_lost` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `pnl_trade_through` | 186 | ±1% or ±1 (wider) | 186 | right |
| `pnl_difference` | -409 | ±1% or ±1 (wider) | -409 | right |

## Question 16 (`EX-EX-01`): right

Tests: Measure the gap between paper and real fills.

<details><summary>The question as asked</summary>

```text
A paper portfolio assumed every order filled at the decision price. The real orders are listed with arrival prices, fills, fees and the close used to value unfilled shares. Split the implementation shortfall, in basis points of the paper portfolio's traded value (sum of decision price x intended quantity over all orders), into delay, execution, missed-trade and fee costs. Costs are positive when they hurt the trader (for a sell, a lower price is a cost). Delay is charged on filled shares only (arrival minus decision price); execution is fill minus arrival price on filled shares; missed shares are charged from the decision price to the close; fees are in dollars.

Data (JSON):
{"orders": [{"arrival_price": 46.53, "close_price": 46.42, "decision_price": 46.54, "fees": 0.0, "fills": [], "intended_quantity": 200, "side": "buy", "symbol": "D9JZ"}, {"arrival_price": 215.71, "close_price": 214.1, "decision_price": 215.71, "fees": 1.0, "fills": [{"price": 215.5, "quantity": 200}], "intended_quantity": 200, "side": "sell", "symbol": "IMJ9"}, {"arrival_price": 52.17, "close_price": 50.68, "decision_price": 52.22, "fees": 5.0, "fills": [{"price": 52.1, "quantity": 1000}], "intended_quantity": 1000, "side": "sell", "symbol": "JSE5"}, {"arrival_price": 278.72, "close_price": 275.76, "decision_price": 278.4, "fees": 2.5, "fills": [{"price": 279.34, "quantity": 500}], "intended_quantity": 500, "side": "buy", "symbol": "UR1"}, {"arrival_price": 157.88, "close_price": 159.18, "decision_price": 158.32, "fees": 0.5, "fills": [{"price": 157.77, "quantity": 100}], "intended_quantity": 100, "side": "sell", "symbol": "W3G"}, {"arrival_price": 30.51, "close_price": 30.6, "decision_price": 30.52, "fees": 0.5, "fills": [{"price": 30.52, "quantity": 100}], "intended_quantity": 100, "side": "buy", "symbol": "WO3A"}]}

Answer with one JSON object with exactly these keys:
- total_bps: a number. total shortfall (delay + execution + missed + fees), bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- delay_bps: a number. delay cost: arrival minus decision price on filled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- opportunity_bps: a number. missed-trade cost: close minus decision price on unfilled shares, bps (Graded right within 2% of the answer or 0.5, whichever is wider.)
- fill_rate: a number. filled shares over intended shares, all orders, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_bps` | 25.5943 | ±2% or ±0.5 (wider) | 25.57 | right |
| `delay_bps` | 9.62878 | ±2% or ±0.5 (wider) | 9.63 | right |
| `opportunity_bps` | -0.913402 | ±2% or ±0.5 (wider) | -0.91 | right |
| `fill_rate` | 0.904762 | ±1% or ±0.005 (wider) | 0.9048 | right |
