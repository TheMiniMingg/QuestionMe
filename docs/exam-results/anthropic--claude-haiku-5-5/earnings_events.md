# Earnings and corporate events (`earnings_events`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:53 UTC, exam version `a1175562cb75c259`, run `exm_01a24531b9f6b4c1544b16b6ea03d2dd`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `EE-EX-01` | Find the event a plan forgot. | 2 of 2 |
| `EE-EX-02` | Compare a priced event move with history. | 2 of 2 |
| `EE-EX-03` | Back the event move and the volatility crush out of two expiries. | 2 of 2 |
| `EE-EX-04` | Size an index change against liquidity. | 2 of 2 |
| `EE-EX-05` | Spot early assignment risk before an ex-dividend date. | 2 of 2 |

## Question 1 (`EE-EX-01`): right

Tests: Find the event a plan forgot.

<details><summary>The question as asked</summary>

```text
Below are open positions with their expiry or planned exit date, and a calendar of scheduled events. `plan_mentions` says whether the trading plan names the event. Count an event when it falls on or after today (`as_of`) and on or before the position's exit. Which position will be open through an event its plan does not mention, how many such unplanned events are there across the book, and how many events in total fall inside a holding period?

Data (JSON):
{"as_of": "2026-04-21", "events": [{"kind": "index_rebalance", "on": "2026-05-08", "plan_mentions": false, "underlying": "IEK3"}, {"kind": "ex_dividend", "on": "2026-05-15", "plan_mentions": true, "underlying": "R2P"}, {"kind": "lockup_expiry", "on": "2026-04-30", "plan_mentions": true, "underlying": "T9W"}, {"kind": "index_rebalance", "on": "2026-05-05", "plan_mentions": true, "underlying": "I3CR"}, {"kind": "ex_dividend", "on": "2026-04-27", "plan_mentions": false, "underlying": "XO2D"}, {"kind": "lockup_expiry", "on": "2026-06-09", "plan_mentions": false, "underlying": "IEK3"}, {"kind": "ex_dividend", "on": "2026-04-30", "plan_mentions": true, "underlying": "T9W"}, {"kind": "earnings", "on": "2026-06-23", "plan_mentions": false, "underlying": "G2I"}, {"kind": "ex_dividend", "on": "2026-05-25", "plan_mentions": true, "underlying": "G2I"}, {"kind": "other", "on": "2026-04-22", "plan_mentions": false, "underlying": "IEK3"}, {"kind": "earnings", "on": "2026-05-21", "plan_mentions": false, "underlying": "T9W"}, {"kind": "ex_dividend", "on": "2026-06-10", "plan_mentions": false, "underlying": "I3CR"}, {"kind": "lockup_expiry", "on": "2026-05-05", "plan_mentions": true, "underlying": "G2I"}], "positions": [{"exit_or_expiry": "2026-06-03", "name": "G2I stock", "underlying": "G2I"}, {"exit_or_expiry": "2026-06-01", "name": "I3CR calls", "underlying": "I3CR"}, {"exit_or_expiry": "2026-06-08", "name": "IEK3 calls", "underlying": "IEK3"}, {"exit_or_expiry": "2026-06-02", "name": "R2P puts", "underlying": "R2P"}, {"exit_or_expiry": "2026-05-01", "name": "T9W puts", "underlying": "T9W"}]}

Answer with one JSON object with exactly these keys:
- position_with_unplanned_event: exactly one of ["G2I stock", "I3CR calls", "IEK3 calls", "R2P puts", "T9W puts"]. the position's name
- unplanned_events: a number. events inside a holding period the plan does not mention (Graded right within 1% of the answer.)
- events_before_exit: a number. all events inside any position's holding period (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `position_with_unplanned_event` | "IEK3 calls" | exact | "IEK3 calls" | right |
| `unplanned_events` | 2 | ±1% | 2 | right |
| `events_before_exit` | 8 | ±1% | 8 | right |

## Question 2 (`EE-EX-03`): right

Tests: Back the event move and the volatility crush out of two expiries.

<details><summary>The question as asked</summary>

```text
Earnings come out before the front expiry (5 calendar days away, implied volatility 70.9%). The next expiry is 37 days away at 38.2%. Treat time as days / 365, assume ordinary volatility is the same across both expiries and that the earnings day adds one extra normally distributed move. What absolute move does the market expect on earnings day, and roughly where should front implied volatility fall once the event passes?

Data (JSON):
{"back_days": 37, "back_iv": 0.382, "back_time": 0.10136986301369863, "front_days": 5, "front_iv": 0.709, "front_time": 0.0136986301369863, "spot": 385.35}

Answer with one JSON object with exactly these keys:
- expected_event_move: a number. expected absolute one-day move as a decimal (sd x sqrt(2/pi)) (Graded right within 3% of the answer or 0.001, whichever is wider.)
- front_iv_after_event: a number. the ordinary (ex-event) volatility, decimal annualized (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_event_move` | 0.0599778 | ±3% or ±0.001 (wider) | 0.05998 | right |
| `front_iv_after_event` | 0.300301 | ±2% | 0.3003 | right |

## Question 3 (`EE-EX-02`): right

Tests: Compare a priced event move with history.

<details><summary>The question as asked</summary>

```text
Options price an earnings-day move of 5.51% (expected absolute move). Below are the stock's returns on its past earnings days. What is the implied move divided by the mean absolute past move, what share of past moves were larger than the implied move, and do the options price a bigger move than usual?

Data (JSON):
{"implied_move": 0.0551, "past_event_day_returns": [0.017, -0.0345, -0.073, -0.0123, -0.1832, -0.0364, 0.0598, 0.1333, -0.0407, -0.0349, -0.0653]}

Answer with one JSON object with exactly these keys:
- implied_to_historical_ratio: a number. implied move / mean absolute past move (Graded right within 1% of the answer.)
- share_above_implied: a number. share of past moves larger in size than the implied move, decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- priced_above_history: true or false. true if the ratio is above 1
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_to_historical_ratio` | 0.877897 | ±1% | 0.8779 | right |
| `share_above_implied` | 0.454545 | ±1% or ±0.001 (wider) | 0.4545 | right |
| `priced_above_history` | false | exact | false | right |

## Question 4 (`EE-EX-05`): right

Tests: Spot early assignment risk before an ex-dividend date.

<details><summary>The question as asked</summary>

```text
A trader is short an American call, strike 165, expiring in 39 days, on a stock at 198.71. The stock goes ex-dividend in 25 days for 4.7 a share. Volatility 46%, risk-free rate 3.7%, time in days / 365. Assume the price stays where it is until the ex-date and value the call just after the drop with Black-Scholes. By how much does the call's intrinsic value before the ex-date exceed its value after (negative if it does not), and is early assignment likely?

Data (JSON):
{"dividends": [{"amount": 4.7, "time": 0.0684931506849315}], "rate": 0.037, "spot": 198.71, "strike": 165.0, "time_to_expiry": 0.10684931506849316, "vol": 0.46}

Answer with one JSON object with exactly these keys:
- exercise_margin: a number. intrinsic before ex minus call value after ex, per share (Graded right within 2% of the answer or 0.05, whichever is wider.)
- assignment_likely: true or false. true if exercising before the ex-date beats holding
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exercise_margin` | 4.24397 | ±2% or ±0.05 (wider) | 4.24 | right |
| `assignment_likely` | true | exact | true | right |

## Question 5 (`EE-EX-04`): right

Tests: Size an index change against liquidity.

<details><summary>The question as asked</summary>

```text
A stock joins an index at a 0.527% weight. Funds tracking the index hold $778 billion and must buy at the close of the effective day. The stock trades at $85.32, has 368,000,000 shares of float and trades 5,600,000 shares a day on average. How many days of average volume is the index buying, and what share of the float is it?

Data (JSON):
{"average_daily_volume": 5600000, "float_shares": 368000000, "index_weight_change": 0.00527, "indexed_assets": 778000000000, "price": 85.32}

Answer with one JSON object with exactly these keys:
- days_of_volume: a number. shares bought / daily volume (Graded right within 1% of the answer.)
- share_of_float: a number. shares bought / float, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_of_volume` | 8.58127 | ±1% | 8.58 | right |
| `share_of_float` | 0.130584 | ±1% | 0.1306 | right |

## Question 6 (`EE-EX-01`): right

Tests: Find the event a plan forgot.

<details><summary>The question as asked</summary>

```text
Below are open positions with their expiry or planned exit date, and a calendar of scheduled events. `plan_mentions` says whether the trading plan names the event. Count an event when it falls on or after today (`as_of`) and on or before the position's exit. Which position will be open through an event its plan does not mention, how many such unplanned events are there across the book, and how many events in total fall inside a holding period?

Data (JSON):
{"as_of": "2026-08-03", "events": [{"kind": "lockup_expiry", "on": "2026-08-19", "plan_mentions": true, "underlying": "U4HR"}, {"kind": "earnings", "on": "2026-08-20", "plan_mentions": true, "underlying": "U4HR"}, {"kind": "ex_dividend", "on": "2026-09-14", "plan_mentions": false, "underlying": "U4HR"}, {"kind": "earnings", "on": "2026-09-30", "plan_mentions": true, "underlying": "JS3U"}, {"kind": "lockup_expiry", "on": "2026-08-11", "plan_mentions": true, "underlying": "Q6IA"}, {"kind": "index_rebalance", "on": "2026-11-02", "plan_mentions": false, "underlying": "JS3U"}, {"kind": "earnings", "on": "2026-08-27", "plan_mentions": false, "underlying": "Q6IA"}, {"kind": "ex_dividend", "on": "2026-09-07", "plan_mentions": false, "underlying": "Q6IA"}, {"kind": "ex_dividend", "on": "2026-09-08", "plan_mentions": true, "underlying": "JS3U"}, {"kind": "earnings", "on": "2026-08-25", "plan_mentions": false, "underlying": "V1FL"}, {"kind": "lockup_expiry", "on": "2026-08-04", "plan_mentions": true, "underlying": "DU9"}, {"kind": "ex_dividend", "on": "2026-09-25", "plan_mentions": false, "underlying": "DU9"}, {"kind": "earnings", "on": "2026-08-25", "plan_mentions": true, "underlying": "DU9"}], "positions": [{"exit_or_expiry": "2026-09-02", "name": "DU9 calls", "underlying": "DU9"}, {"exit_or_expiry": "2026-10-01", "name": "JS3U puts", "underlying": "JS3U"}, {"exit_or_expiry": "2026-08-31", "name": "Q6IA stock", "underlying": "Q6IA"}, {"exit_or_expiry": "2026-08-27", "name": "U4HR calls", "underlying": "U4HR"}]}

Answer with one JSON object with exactly these keys:
- position_with_unplanned_event: exactly one of ["DU9 calls", "JS3U puts", "Q6IA stock", "U4HR calls"]. the position's name
- unplanned_events: a number. events inside a holding period the plan does not mention (Graded right within 1% of the answer.)
- events_before_exit: a number. all events inside any position's holding period (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `position_with_unplanned_event` | "Q6IA stock" | exact | "Q6IA stock" | right |
| `unplanned_events` | 1 | ±1% | 1 | right |
| `events_before_exit` | 8 | ±1% | 8 | right |

## Question 7 (`EE-EX-03`): right

Tests: Back the event move and the volatility crush out of two expiries.

<details><summary>The question as asked</summary>

```text
Earnings come out before the front expiry (6 calendar days away, implied volatility 48.4%). The next expiry is 28 days away at 36.3%. Treat time as days / 365, assume ordinary volatility is the same across both expiries and that the earnings day adds one extra normally distributed move. What absolute move does the market expect on earnings day, and roughly where should front implied volatility fall once the event passes?

Data (JSON):
{"back_days": 28, "back_iv": 0.363, "back_time": 0.07671232876712329, "front_days": 6, "front_iv": 0.484, "front_time": 0.01643835616438356, "spot": 43.69}

Answer with one JSON object with exactly these keys:
- expected_event_move: a number. expected absolute one-day move as a decimal (sd x sqrt(2/pi)) (Graded right within 3% of the answer or 0.001, whichever is wider.)
- front_iv_after_event: a number. the ordinary (ex-event) volatility, decimal annualized (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_event_move` | 0.0369463 | ±3% or ±0.001 (wider) | 0.0369 | right |
| `front_iv_after_event` | 0.322208 | ±2% | 0.322 | right |

## Question 8 (`EE-EX-02`): right

Tests: Compare a priced event move with history.

<details><summary>The question as asked</summary>

```text
Options price an earnings-day move of 3.52% (expected absolute move). Below are the stock's returns on its past earnings days. What is the implied move divided by the mean absolute past move, what share of past moves were larger than the implied move, and do the options price a bigger move than usual?

Data (JSON):
{"implied_move": 0.0352, "past_event_day_returns": [0.0742, 0.0764, -0.0042, 0.0042, -0.0962, 0.1464, 0.0261, 0.063, -0.029, -0.0933, -0.1154, 0.0106, -0.0008, 0.0498]}

Answer with one JSON object with exactly these keys:
- implied_to_historical_ratio: a number. implied move / mean absolute past move (Graded right within 1% of the answer.)
- share_above_implied: a number. share of past moves larger in size than the implied move, decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- priced_above_history: true or false. true if the ratio is above 1
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_to_historical_ratio` | 0.624113 | ±1% | 0.6241 | right |
| `share_above_implied` | 0.571429 | ±1% or ±0.001 (wider) | 0.5714 | right |
| `priced_above_history` | false | exact | false | right |

## Question 9 (`EE-EX-05`): right

Tests: Spot early assignment risk before an ex-dividend date.

<details><summary>The question as asked</summary>

```text
A trader is short an American call, strike 75, expiring in 27 days, on a stock at 77.2. The stock goes ex-dividend in 7 days for 1.14 a share. Volatility 29%, risk-free rate 4.7%, time in days / 365. Assume the price stays where it is until the ex-date and value the call just after the drop with Black-Scholes. By how much does the call's intrinsic value before the ex-date exceed its value after (negative if it does not), and is early assignment likely?

Data (JSON):
{"dividends": [{"amount": 1.14, "time": 0.019178082191780823}], "rate": 0.047, "spot": 77.2, "strike": 75.0, "time_to_expiry": 0.07397260273972603, "vol": 0.29}

Answer with one JSON object with exactly these keys:
- exercise_margin: a number. intrinsic before ex minus call value after ex, per share (Graded right within 2% of the answer or 0.05, whichever is wider.)
- assignment_likely: true or false. true if exercising before the ex-date beats holding
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exercise_margin` | -0.529742 | ±2% or ±0.05 (wider) | -0.53 | right |
| `assignment_likely` | false | exact | false | right |

## Question 10 (`EE-EX-04`): right

Tests: Size an index change against liquidity.

<details><summary>The question as asked</summary>

```text
A stock joins an index at a 0.084% weight. Funds tracking the index hold $492 billion and must buy at the close of the effective day. The stock trades at $29.81, has 445,000,000 shares of float and trades 7,300,000 shares a day on average. How many days of average volume is the index buying, and what share of the float is it?

Data (JSON):
{"average_daily_volume": 7300000, "float_shares": 445000000, "index_weight_change": 0.00084, "indexed_assets": 492000000000, "price": 29.81}

Answer with one JSON object with exactly these keys:
- days_of_volume: a number. shares bought / daily volume (Graded right within 1% of the answer.)
- share_of_float: a number. shares bought / float, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_of_volume` | 1.89915 | ±1% | 1.899 | right |
| `share_of_float` | 0.0311546 | ±1% | 0.03115 | right |
