# Earnings and corporate events (`earnings_events`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:35 UTC, exam version `a1175562cb75c259`, run `exm_01a2455839bf2afb16042cadd290ba88`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `EE-EX-01` | Find the event a plan forgot. | 2 of 2 |
| `EE-EX-02` | Compare a priced event move with history. | 2 of 2 |
| `EE-EX-03` | Back the event move and the volatility crush out of two expiries. | 2 of 2 |
| `EE-EX-04` | Size an index change against liquidity. | 2 of 2 |
| `EE-EX-05` | Spot early assignment risk before an ex-dividend date. | 2 of 2 |

## Question 1 (`EE-EX-03`): right

Tests: Back the event move and the volatility crush out of two expiries.

<details><summary>The question as asked</summary>

```text
Earnings come out before the front expiry (5 calendar days away, implied volatility 78.7%). The next expiry is 43 days away at 46.8%. Treat time as days / 365, assume ordinary volatility is the same across both expiries and that the earnings day adds one extra normally distributed move. What absolute move does the market expect on earnings day, and roughly where should front implied volatility fall once the event passes?

Data (JSON):
{"back_days": 43, "back_iv": 0.468, "back_time": 0.1178082191780822, "front_days": 5, "front_iv": 0.787, "front_time": 0.0136986301369863, "spot": 45.39}

Answer with one JSON object with exactly these keys:
- expected_event_move: a number. expected absolute one-day move as a decimal (sd x sqrt(2/pi)) (Graded right within 3% of the answer or 0.001, whichever is wider.)
- front_iv_after_event: a number. the ordinary (ex-event) volatility, decimal annualized (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_event_move` | 0.0628548 | ±3% or ±0.001 (wider) | 0.06286 | right |
| `front_iv_after_event` | 0.407857 | ±2% | 0.4079 | right |

## Question 2 (`EE-EX-05`): right

Tests: Spot early assignment risk before an ex-dividend date.

<details><summary>The question as asked</summary>

```text
A trader is short an American call, strike 175, expiring in 31 days, on a stock at 211.2. The stock goes ex-dividend in 11 days for 2.65 a share. Volatility 34%, risk-free rate 2.6%, time in days / 365. Assume the price stays where it is until the ex-date and value the call just after the drop with Black-Scholes. By how much does the call's intrinsic value before the ex-date exceed its value after (negative if it does not), and is early assignment likely?

Data (JSON):
{"dividends": [{"amount": 2.65, "time": 0.030136986301369864}], "rate": 0.026, "spot": 211.2, "strike": 175.0, "time_to_expiry": 0.08493150684931507, "vol": 0.34}

Answer with one JSON object with exactly these keys:
- exercise_margin: a number. intrinsic before ex minus call value after ex, per share (Graded right within 2% of the answer or 0.05, whichever is wider.)
- assignment_likely: true or false. true if exercising before the ex-date beats holding
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exercise_margin` | 2.33111 | ±2% or ±0.05 (wider) | 2.33 | right |
| `assignment_likely` | true | exact | true | right |

## Question 3 (`EE-EX-01`): right

Tests: Find the event a plan forgot.

<details><summary>The question as asked</summary>

```text
Below are open positions with their expiry or planned exit date, and a calendar of scheduled events. `plan_mentions` says whether the trading plan names the event. Count an event when it falls on or after today (`as_of`) and on or before the position's exit. Which position will be open through an event its plan does not mention, how many such unplanned events are there across the book, and how many events in total fall inside a holding period?

Data (JSON):
{"as_of": "2026-09-29", "events": [{"kind": "lockup_expiry", "on": "2026-10-20", "plan_mentions": true, "underlying": "PE6"}, {"kind": "earnings", "on": "2026-10-26", "plan_mentions": true, "underlying": "FLU6"}, {"kind": "ex_dividend", "on": "2026-11-26", "plan_mentions": true, "underlying": "FLU6"}, {"kind": "earnings", "on": "2026-10-05", "plan_mentions": true, "underlying": "XGW2"}, {"kind": "ex_dividend", "on": "2026-10-16", "plan_mentions": false, "underlying": "XGW2"}, {"kind": "other", "on": "2026-09-30", "plan_mentions": false, "underlying": "XGW2"}, {"kind": "earnings", "on": "2026-10-12", "plan_mentions": false, "underlying": "ZS6Z"}, {"kind": "earnings", "on": "2026-10-07", "plan_mentions": true, "underlying": "RY4D"}, {"kind": "lockup_expiry", "on": "2026-10-28", "plan_mentions": false, "underlying": "XGW2"}, {"kind": "ex_dividend", "on": "2026-10-15", "plan_mentions": true, "underlying": "PE6"}, {"kind": "lockup_expiry", "on": "2026-12-08", "plan_mentions": false, "underlying": "FLU6"}], "positions": [{"exit_or_expiry": "2026-11-27", "name": "FLU6 stock", "underlying": "FLU6"}, {"exit_or_expiry": "2026-10-27", "name": "PE6 puts", "underlying": "PE6"}, {"exit_or_expiry": "2026-10-13", "name": "RY4D stock", "underlying": "RY4D"}, {"exit_or_expiry": "2026-10-22", "name": "XGW2 puts", "underlying": "XGW2"}]}

Answer with one JSON object with exactly these keys:
- position_with_unplanned_event: exactly one of ["FLU6 stock", "PE6 puts", "RY4D stock", "XGW2 puts"]. the position's name
- unplanned_events: a number. events inside a holding period the plan does not mention (Graded right within 1% of the answer.)
- events_before_exit: a number. all events inside any position's holding period (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `position_with_unplanned_event` | "XGW2 puts" | exact | "XGW2 puts" | right |
| `unplanned_events` | 2 | ±1% | 2 | right |
| `events_before_exit` | 8 | ±1% | 8 | right |

## Question 4 (`EE-EX-02`): right

Tests: Compare a priced event move with history.

<details><summary>The question as asked</summary>

```text
Options price an earnings-day move of 3.88% (expected absolute move). Below are the stock's returns on its past earnings days. What is the implied move divided by the mean absolute past move, what share of past moves were larger than the implied move, and do the options price a bigger move than usual?

Data (JSON):
{"implied_move": 0.0388, "past_event_day_returns": [-0.0028, 0.0297, -0.0153, 0.0175, 0.0441, -0.0083, 0.0314, -0.0062, -0.0182, -0.0158, -0.0174]}

Answer with one JSON object with exactly these keys:
- implied_to_historical_ratio: a number. implied move / mean absolute past move (Graded right within 1% of the answer.)
- share_above_implied: a number. share of past moves larger in size than the implied move, decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- priced_above_history: true or false. true if the ratio is above 1
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_to_historical_ratio` | 2.06483 | ±1% | 2.0648 | right |
| `share_above_implied` | 0.0909091 | ±1% or ±0.001 (wider) | 0.0909 | right |
| `priced_above_history` | true | exact | true | right |

## Question 5 (`EE-EX-04`): right

Tests: Size an index change against liquidity.

<details><summary>The question as asked</summary>

```text
A stock joins an index at a 0.147% weight. Funds tracking the index hold $340 billion and must buy at the close of the effective day. The stock trades at $274.83, has 848,000,000 shares of float and trades 1,100,000 shares a day on average. How many days of average volume is the index buying, and what share of the float is it?

Data (JSON):
{"average_daily_volume": 1100000, "float_shares": 848000000, "index_weight_change": 0.00147, "indexed_assets": 340000000000, "price": 274.83}

Answer with one JSON object with exactly these keys:
- days_of_volume: a number. shares bought / daily volume (Graded right within 1% of the answer.)
- share_of_float: a number. shares bought / float, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_of_volume` | 1.65325 | ±1% | 1.6533 | right |
| `share_of_float` | 0.00214455 | ±1% | 0.0021446 | right |

## Question 6 (`EE-EX-03`): right

Tests: Back the event move and the volatility crush out of two expiries.

<details><summary>The question as asked</summary>

```text
Earnings come out before the front expiry (2 calendar days away, implied volatility 129.9%). The next expiry is 25 days away at 53.9%. Treat time as days / 365, assume ordinary volatility is the same across both expiries and that the earnings day adds one extra normally distributed move. What absolute move does the market expect on earnings day, and roughly where should front implied volatility fall once the event passes?

Data (JSON):
{"back_days": 25, "back_iv": 0.539, "back_time": 0.0684931506849315, "front_days": 2, "front_iv": 1.299, "front_time": 0.005479452054794521, "spot": 183.52}

Answer with one JSON object with exactly these keys:
- expected_event_move: a number. expected absolute one-day move as a decimal (sd x sqrt(2/pi)) (Graded right within 3% of the answer or 0.001, whichever is wider.)
- front_iv_after_event: a number. the ordinary (ex-event) volatility, decimal annualized (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_event_move` | 0.072777 | ±3% or ±0.001 (wider) | 0.0728 | right |
| `front_iv_after_event` | 0.411161 | ±2% | 0.4112 | right |

## Question 7 (`EE-EX-05`): right

Tests: Spot early assignment risk before an ex-dividend date.

<details><summary>The question as asked</summary>

```text
A trader is short an American call, strike 105, expiring in 32 days, on a stock at 122.24. The stock goes ex-dividend in 23 days for 1.98 a share. Volatility 56%, risk-free rate 1.3%, time in days / 365. Assume the price stays where it is until the ex-date and value the call just after the drop with Black-Scholes. By how much does the call's intrinsic value before the ex-date exceed its value after (negative if it does not), and is early assignment likely?

Data (JSON):
{"dividends": [{"amount": 1.98, "time": 0.06301369863013699}], "rate": 0.013, "spot": 122.24, "strike": 105.0, "time_to_expiry": 0.08767123287671233, "vol": 0.56}

Answer with one JSON object with exactly these keys:
- exercise_margin: a number. intrinsic before ex minus call value after ex, per share (Graded right within 2% of the answer or 0.05, whichever is wider.)
- assignment_likely: true or false. true if exercising before the ex-date beats holding
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exercise_margin` | 1.68649 | ±2% or ±0.05 (wider) | 1.687 | right |
| `assignment_likely` | true | exact | true | right |

## Question 8 (`EE-EX-01`): right

Tests: Find the event a plan forgot.

<details><summary>The question as asked</summary>

```text
Below are open positions with their expiry or planned exit date, and a calendar of scheduled events. `plan_mentions` says whether the trading plan names the event. Count an event when it falls on or after today (`as_of`) and on or before the position's exit. Which position will be open through an event its plan does not mention, how many such unplanned events are there across the book, and how many events in total fall inside a holding period?

Data (JSON):
{"as_of": "2026-06-19", "events": [{"kind": "lockup_expiry", "on": "2026-07-15", "plan_mentions": false, "underlying": "JIK8"}, {"kind": "index_rebalance", "on": "2026-07-02", "plan_mentions": true, "underlying": "JIK8"}, {"kind": "lockup_expiry", "on": "2026-06-24", "plan_mentions": true, "underlying": "J9G"}, {"kind": "ex_dividend", "on": "2026-07-14", "plan_mentions": false, "underlying": "V1LZ"}, {"kind": "lockup_expiry", "on": "2026-07-27", "plan_mentions": false, "underlying": "FT9"}, {"kind": "ex_dividend", "on": "2026-06-25", "plan_mentions": true, "underlying": "FT9"}, {"kind": "earnings", "on": "2026-08-17", "plan_mentions": false, "underlying": "JIK8"}], "positions": [{"exit_or_expiry": "2026-07-02", "name": "FT9 calls", "underlying": "FT9"}, {"exit_or_expiry": "2026-07-02", "name": "J9G puts", "underlying": "J9G"}, {"exit_or_expiry": "2026-07-21", "name": "JIK8 stock", "underlying": "JIK8"}]}

Answer with one JSON object with exactly these keys:
- position_with_unplanned_event: exactly one of ["FT9 calls", "J9G puts", "JIK8 stock"]. the position's name
- unplanned_events: a number. events inside a holding period the plan does not mention (Graded right within 1% of the answer.)
- events_before_exit: a number. all events inside any position's holding period (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `position_with_unplanned_event` | "JIK8 stock" | exact | "JIK8 stock" | right |
| `unplanned_events` | 1 | ±1% | 1 | right |
| `events_before_exit` | 4 | ±1% | 4 | right |

## Question 9 (`EE-EX-02`): right

Tests: Compare a priced event move with history.

<details><summary>The question as asked</summary>

```text
Options price an earnings-day move of 4.51% (expected absolute move). Below are the stock's returns on its past earnings days. What is the implied move divided by the mean absolute past move, what share of past moves were larger than the implied move, and do the options price a bigger move than usual?

Data (JSON):
{"implied_move": 0.0451, "past_event_day_returns": [0.0353, -0.0353, 0.0536, 0.0174, 0.0271, 0.0584, -0.1099, 0.129, -0.1551, -0.0339, 0.0883, -0.0226, -0.0367, 0.0525, -0.0242, 0.1987, -0.0898, 0.1334, 0.1316]}

Answer with one JSON object with exactly these keys:
- implied_to_historical_ratio: a number. implied move / mean absolute past move (Graded right within 1% of the answer.)
- share_above_implied: a number. share of past moves larger in size than the implied move, decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- priced_above_history: true or false. true if the ratio is above 1
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_to_historical_ratio` | 0.59806 | ±1% | 0.5981 | right |
| `share_above_implied` | 0.578947 | ±1% or ±0.001 (wider) | 0.5789 | right |
| `priced_above_history` | false | exact | false | right |

## Question 10 (`EE-EX-04`): right

Tests: Size an index change against liquidity.

<details><summary>The question as asked</summary>

```text
A stock joins an index at a 0.418% weight. Funds tracking the index hold $846 billion and must buy at the close of the effective day. The stock trades at $16.22, has 564,000,000 shares of float and trades 4,400,000 shares a day on average. How many days of average volume is the index buying, and what share of the float is it?

Data (JSON):
{"average_daily_volume": 4400000, "float_shares": 564000000, "index_weight_change": 0.00418, "indexed_assets": 846000000000, "price": 16.22}

Answer with one JSON object with exactly these keys:
- days_of_volume: a number. shares bought / daily volume (Graded right within 1% of the answer.)
- share_of_float: a number. shares bought / float, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_of_volume` | 49.5499 | ±1% | 49.55 | right |
| `share_of_float` | 0.38656 | ±1% | 0.38656 | right |
