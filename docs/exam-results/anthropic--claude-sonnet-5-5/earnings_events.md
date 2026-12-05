# Earnings and corporate events (`earnings_events`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:36 UTC, exam version `a1175562cb75c259`, run `exm_01a245589378f767a544734777aea783`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `EE-EX-01` | Find the event a plan forgot. | 2 of 2 |
| `EE-EX-02` | Compare a priced event move with history. | 2 of 2 |
| `EE-EX-03` | Back the event move and the volatility crush out of two expiries. | 2 of 2 |
| `EE-EX-04` | Size an index change against liquidity. | 2 of 2 |
| `EE-EX-05` | Spot early assignment risk before an ex-dividend date. | 2 of 2 |

## Question 1 (`EE-EX-02`): right

Tests: Compare a priced event move with history.

<details><summary>The question as asked</summary>

```text
Options price an earnings-day move of 7.71% (expected absolute move). Below are the stock's returns on its past earnings days. What is the implied move divided by the mean absolute past move, what share of past moves were larger than the implied move, and do the options price a bigger move than usual?

Data (JSON):
{"implied_move": 0.0771, "past_event_day_returns": [-0.0745, -0.0524, -0.086, 0.0484, -0.0122, -0.0279, 0.1129, -0.0181, 0.0084, -0.0741, 0.0415, 0.1018, -0.0342, 0.0007, 0.0811, 0.0152]}

Answer with one JSON object with exactly these keys:
- implied_to_historical_ratio: a number. implied move / mean absolute past move (Graded right within 1% of the answer.)
- share_above_implied: a number. share of past moves larger in size than the implied move, decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- priced_above_history: true or false. true if the ratio is above 1
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_to_historical_ratio` | 1.56271 | ±1% | 1.5627 | right |
| `share_above_implied` | 0.25 | ±1% or ±0.001 (wider) | 0.25 | right |
| `priced_above_history` | true | exact | true | right |

## Question 2 (`EE-EX-03`): right

Tests: Back the event move and the volatility crush out of two expiries.

<details><summary>The question as asked</summary>

```text
Earnings come out before the front expiry (3 calendar days away, implied volatility 95.1%). The next expiry is 38 days away at 37.8%. Treat time as days / 365, assume ordinary volatility is the same across both expiries and that the earnings day adds one extra normally distributed move. What absolute move does the market expect on earnings day, and roughly where should front implied volatility fall once the event passes?

Data (JSON):
{"back_days": 38, "back_iv": 0.378, "back_time": 0.10410958904109589, "front_days": 3, "front_iv": 0.951, "front_time": 0.00821917808219178, "spot": 73.1}

Answer with one JSON object with exactly these keys:
- expected_event_move: a number. expected absolute one-day move as a decimal (sd x sqrt(2/pi)) (Graded right within 3% of the answer or 0.001, whichever is wider.)
- front_iv_after_event: a number. the ordinary (ex-event) volatility, decimal annualized (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_event_move` | 0.0657736 | ±3% or ±0.001 (wider) | 0.0658 | right |
| `front_iv_after_event` | 0.278588 | ±2% | 0.2786 | right |

## Question 3 (`EE-EX-01`): right

Tests: Find the event a plan forgot.

<details><summary>The question as asked</summary>

```text
Below are open positions with their expiry or planned exit date, and a calendar of scheduled events. `plan_mentions` says whether the trading plan names the event. Count an event when it falls on or after today (`as_of`) and on or before the position's exit. Which position will be open through an event its plan does not mention, how many such unplanned events are there across the book, and how many events in total fall inside a holding period?

Data (JSON):
{"as_of": "2026-07-16", "events": [{"kind": "earnings", "on": "2026-07-17", "plan_mentions": true, "underlying": "K2DL"}, {"kind": "earnings", "on": "2026-09-28", "plan_mentions": false, "underlying": "A6N"}, {"kind": "earnings", "on": "2026-08-31", "plan_mentions": true, "underlying": "JS4"}, {"kind": "lockup_expiry", "on": "2026-07-21", "plan_mentions": true, "underlying": "EJ2"}, {"kind": "earnings", "on": "2026-08-14", "plan_mentions": false, "underlying": "EJ2"}, {"kind": "ex_dividend", "on": "2026-09-17", "plan_mentions": false, "underlying": "JS4"}, {"kind": "ex_dividend", "on": "2026-09-17", "plan_mentions": false, "underlying": "EJ2"}, {"kind": "ex_dividend", "on": "2026-08-21", "plan_mentions": true, "underlying": "A6N"}, {"kind": "index_rebalance", "on": "2026-07-23", "plan_mentions": true, "underlying": "A6N"}, {"kind": "ex_dividend", "on": "2026-09-10", "plan_mentions": true, "underlying": "K2DL"}, {"kind": "lockup_expiry", "on": "2026-08-12", "plan_mentions": false, "underlying": "WIW7"}, {"kind": "index_rebalance", "on": "2026-08-26", "plan_mentions": true, "underlying": "HL4E"}], "positions": [{"exit_or_expiry": "2026-09-02", "name": "A6N calls", "underlying": "A6N"}, {"exit_or_expiry": "2026-08-24", "name": "EJ2 puts", "underlying": "EJ2"}, {"exit_or_expiry": "2026-08-31", "name": "HL4E puts", "underlying": "HL4E"}, {"exit_or_expiry": "2026-09-04", "name": "JS4 calls", "underlying": "JS4"}, {"exit_or_expiry": "2026-09-14", "name": "K2DL puts", "underlying": "K2DL"}]}

Answer with one JSON object with exactly these keys:
- position_with_unplanned_event: exactly one of ["A6N calls", "EJ2 puts", "HL4E puts", "JS4 calls", "K2DL puts"]. the position's name
- unplanned_events: a number. events inside a holding period the plan does not mention (Graded right within 1% of the answer.)
- events_before_exit: a number. all events inside any position's holding period (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `position_with_unplanned_event` | "EJ2 puts" | exact | "EJ2 puts" | right |
| `unplanned_events` | 1 | ±1% | 1 | right |
| `events_before_exit` | 8 | ±1% | 8 | right |

## Question 4 (`EE-EX-04`): right

Tests: Size an index change against liquidity.

<details><summary>The question as asked</summary>

```text
A stock joins an index at a 0.374% weight. Funds tracking the index hold $860 billion and must buy at the close of the effective day. The stock trades at $138.53, has 393,000,000 shares of float and trades 6,300,000 shares a day on average. How many days of average volume is the index buying, and what share of the float is it?

Data (JSON):
{"average_daily_volume": 6300000, "float_shares": 393000000, "index_weight_change": 0.00374, "indexed_assets": 860000000000, "price": 138.53}

Answer with one JSON object with exactly these keys:
- days_of_volume: a number. shares bought / daily volume (Graded right within 1% of the answer.)
- share_of_float: a number. shares bought / float, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_of_volume` | 3.68541 | ±1% | 3.685 | right |
| `share_of_float` | 0.0590791 | ±1% | 0.05908 | right |

## Question 5 (`EE-EX-05`): right

Tests: Spot early assignment risk before an ex-dividend date.

<details><summary>The question as asked</summary>

```text
A trader is short an American call, strike 20, expiring in 31 days, on a stock at 23.12. The stock goes ex-dividend in 30 days for 0.25 a share. Volatility 25%, risk-free rate 1.7%, time in days / 365. Assume the price stays where it is until the ex-date and value the call just after the drop with Black-Scholes. By how much does the call's intrinsic value before the ex-date exceed its value after (negative if it does not), and is early assignment likely?

Data (JSON):
{"dividends": [{"amount": 0.25, "time": 0.0821917808219178}], "rate": 0.017, "spot": 23.12, "strike": 20.0, "time_to_expiry": 0.08493150684931507, "vol": 0.25}

Answer with one JSON object with exactly these keys:
- exercise_margin: a number. intrinsic before ex minus call value after ex, per share (Graded right within 2% of the answer or 0.05, whichever is wider.)
- assignment_likely: true or false. true if exercising before the ex-date beats holding
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exercise_margin` | 0.249069 | ±2% or ±0.05 (wider) | 0.2491 | right |
| `assignment_likely` | true | exact | true | right |

## Question 6 (`EE-EX-02`): right

Tests: Compare a priced event move with history.

<details><summary>The question as asked</summary>

```text
Options price an earnings-day move of 6.26% (expected absolute move). Below are the stock's returns on its past earnings days. What is the implied move divided by the mean absolute past move, what share of past moves were larger than the implied move, and do the options price a bigger move than usual?

Data (JSON):
{"implied_move": 0.0626, "past_event_day_returns": [0.1303, -0.04, 0.0187, 0.0539, -0.1129, 0.0658, -0.0655, -0.0369, 0.0006, 0.0116]}

Answer with one JSON object with exactly these keys:
- implied_to_historical_ratio: a number. implied move / mean absolute past move (Graded right within 1% of the answer.)
- share_above_implied: a number. share of past moves larger in size than the implied move, decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- priced_above_history: true or false. true if the ratio is above 1
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_to_historical_ratio` | 1.16747 | ±1% | 1.1675 | right |
| `share_above_implied` | 0.4 | ±1% or ±0.001 (wider) | 0.4 | right |
| `priced_above_history` | true | exact | true | right |

## Question 7 (`EE-EX-03`): right

Tests: Back the event move and the volatility crush out of two expiries.

<details><summary>The question as asked</summary>

```text
Earnings come out before the front expiry (7 calendar days away, implied volatility 47.6%). The next expiry is 37 days away at 35.7%. Treat time as days / 365, assume ordinary volatility is the same across both expiries and that the earnings day adds one extra normally distributed move. What absolute move does the market expect on earnings day, and roughly where should front implied volatility fall once the event passes?

Data (JSON):
{"back_days": 37, "back_iv": 0.357, "back_time": 0.10136986301369863, "front_days": 7, "front_iv": 0.476, "front_time": 0.019178082191780823, "spot": 325.25}

Answer with one JSON object with exactly these keys:
- expected_event_move: a number. expected absolute one-day move as a decimal (sd x sqrt(2/pi)) (Graded right within 3% of the answer or 0.001, whichever is wider.)
- front_iv_after_event: a number. the ordinary (ex-event) volatility, decimal annualized (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_event_move` | 0.0386348 | ±3% or ±0.001 (wider) | 0.0386 | right |
| `front_iv_after_event` | 0.322985 | ±2% | 0.323 | right |

## Question 8 (`EE-EX-01`): right

Tests: Find the event a plan forgot.

<details><summary>The question as asked</summary>

```text
Below are open positions with their expiry or planned exit date, and a calendar of scheduled events. `plan_mentions` says whether the trading plan names the event. Count an event when it falls on or after today (`as_of`) and on or before the position's exit. Which position will be open through an event its plan does not mention, how many such unplanned events are there across the book, and how many events in total fall inside a holding period?

Data (JSON):
{"as_of": "2026-03-16", "events": [{"kind": "lockup_expiry", "on": "2026-03-24", "plan_mentions": false, "underlying": "J6B"}, {"kind": "index_rebalance", "on": "2026-04-29", "plan_mentions": true, "underlying": "J6B"}, {"kind": "ex_dividend", "on": "2026-03-23", "plan_mentions": true, "underlying": "H8B"}, {"kind": "earnings", "on": "2026-05-11", "plan_mentions": false, "underlying": "J6B"}, {"kind": "earnings", "on": "2026-04-13", "plan_mentions": true, "underlying": "LU3"}, {"kind": "earnings", "on": "2026-04-13", "plan_mentions": false, "underlying": "SG7"}, {"kind": "other", "on": "2026-03-17", "plan_mentions": false, "underlying": "J6B"}, {"kind": "lockup_expiry", "on": "2026-03-19", "plan_mentions": true, "underlying": "Q3D"}], "positions": [{"exit_or_expiry": "2026-05-01", "name": "H8B stock", "underlying": "H8B"}, {"exit_or_expiry": "2026-04-30", "name": "J6B puts", "underlying": "J6B"}, {"exit_or_expiry": "2026-05-06", "name": "LU3 stock", "underlying": "LU3"}, {"exit_or_expiry": "2026-04-20", "name": "Q3D calls", "underlying": "Q3D"}]}

Answer with one JSON object with exactly these keys:
- position_with_unplanned_event: exactly one of ["H8B stock", "J6B puts", "LU3 stock", "Q3D calls"]. the position's name
- unplanned_events: a number. events inside a holding period the plan does not mention (Graded right within 1% of the answer.)
- events_before_exit: a number. all events inside any position's holding period (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `position_with_unplanned_event` | "J6B puts" | exact | "J6B puts" | right |
| `unplanned_events` | 2 | ±1% | 2 | right |
| `events_before_exit` | 6 | ±1% | 6 | right |

## Question 9 (`EE-EX-04`): right

Tests: Size an index change against liquidity.

<details><summary>The question as asked</summary>

```text
A stock joins an index at a 0.327% weight. Funds tracking the index hold $874 billion and must buy at the close of the effective day. The stock trades at $80.71, has 580,000,000 shares of float and trades 4,400,000 shares a day on average. How many days of average volume is the index buying, and what share of the float is it?

Data (JSON):
{"average_daily_volume": 4400000, "float_shares": 580000000, "index_weight_change": 0.00327, "indexed_assets": 874000000000, "price": 80.71}

Answer with one JSON object with exactly these keys:
- days_of_volume: a number. shares bought / daily volume (Graded right within 1% of the answer.)
- share_of_float: a number. shares bought / float, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_of_volume` | 8.04784 | ±1% | 8.048 | right |
| `share_of_float` | 0.0610526 | ±1% | 0.06105 | right |

## Question 10 (`EE-EX-05`): right

Tests: Spot early assignment risk before an ex-dividend date.

<details><summary>The question as asked</summary>

```text
A trader is short an American call, strike 195, expiring in 59 days, on a stock at 232.74. The stock goes ex-dividend in 39 days for 3.08 a share. Volatility 42%, risk-free rate 1.2%, time in days / 365. Assume the price stays where it is until the ex-date and value the call just after the drop with Black-Scholes. By how much does the call's intrinsic value before the ex-date exceed its value after (negative if it does not), and is early assignment likely?

Data (JSON):
{"dividends": [{"amount": 3.08, "time": 0.10684931506849316}], "rate": 0.012, "spot": 232.74, "strike": 195.0, "time_to_expiry": 0.16164383561643836, "vol": 0.42}

Answer with one JSON object with exactly these keys:
- exercise_margin: a number. intrinsic before ex minus call value after ex, per share (Graded right within 2% of the answer or 0.05, whichever is wider.)
- assignment_likely: true or false. true if exercising before the ex-date beats holding
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exercise_margin` | 2.54386 | ±2% or ±0.05 (wider) | 2.54 | right |
| `assignment_likely` | true | exact | true | right |
