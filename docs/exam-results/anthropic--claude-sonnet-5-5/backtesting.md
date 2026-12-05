# Quantitative finance, research and backtesting (`backtesting`): 16 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:27 UTC, exam version `9e1a91e6ba55d1db`, run `exm_01a24550f5cbe1fcba4743de98460a87`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `BT-EX-01` | Find the look-ahead in a backtest. | 3 of 3 |
| `BT-EX-02` | Spot survivorship in a universe. | 4 of 4 |
| `BT-EX-03` | Judge a tuned strategy with a holdout. | 3 of 3 |
| `BT-EX-04` | Separate alpha from factor exposure. | 3 of 3 |
| `BT-EX-05` | Recognise a risk premium in a calm sample. | 3 of 3 |

## Question 1 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (23 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"period_return": 1.123, "start": "2018-01-01", "symbol": "AYF3"}, {"period_return": 0.661, "start": "2018-01-01", "symbol": "B9Z"}, {"period_return": 1.005, "start": "2018-01-01", "symbol": "BG2"}, {"end": "2022-07-09", "period_return": -0.694, "start": "2018-01-01", "symbol": "BQ2U"}, {"period_return": 0.774, "start": "2018-01-01", "symbol": "CT1"}, {"period_return": 0.349, "start": "2018-01-01", "symbol": "D7ZO"}, {"period_return": 1.103, "start": "2018-01-01", "symbol": "DP6H"}, {"period_return": 0.207, "start": "2018-01-01", "symbol": "F3TR"}, {"period_return": 0.758, "start": "2018-01-01", "symbol": "G4V"}, {"period_return": 0.95, "start": "2021-07-04", "symbol": "HFE5"}, {"period_return": 1.051, "start": "2018-05-20", "symbol": "IAH9"}, {"end": "2019-09-03", "period_return": -0.95, "start": "2018-01-01", "symbol": "IM8V"}, {"period_return": 0.504, "start": "2018-01-01", "symbol": "IU4"}, {"period_return": 0.415, "start": "2018-01-01", "symbol": "JAD9"}, {"period_return": -0.194, "start": "2018-01-01", "symbol": "JG2"}, {"period_return": 0.218, "start": "2018-01-01", "symbol": "JN6"}, {"period_return": 0.414, "start": "2018-01-01", "symbol": "L1K"}, {"period_return": -0.069, "start": "2018-01-01", "symbol": "M5JL"}, {"period_return": 0.308, "start": "2018-01-01", "symbol": "N6U"}, {"end": "2022-04-26", "period_return": -0.925, "start": "2018-01-01", "symbol": "N8V"}, {"end": "2020-10-03", "period_return": -0.456, "start": "2018-01-01", "symbol": "P7IA"}, {"end": "2021-09-05", "period_return": -0.495, "start": "2018-01-01", "symbol": "QVL5"}, {"period_return": 0.412, "start": "2018-01-01", "symbol": "R4Q"}, {"period_return": 0.215, "start": "2018-01-01", "symbol": "T1DQ"}, {"end": "2019-09-14", "period_return": -0.618, "start": "2018-01-01", "symbol": "T9U"}, {"period_return": -0.074, "start": "2018-01-01", "symbol": "WF1"}, {"end": "2020-12-01", "period_return": -0.759, "start": "2018-01-01", "symbol": "Y1H"}, {"period_return": 0.222, "start": "2018-01-01", "symbol": "Y3MU"}, {"period_return": 0.804, "start": "2018-01-01", "symbol": "YH7Q"}, {"period_return": 0.586, "start": "2019-07-09", "symbol": "Z7SV"}], "study_universe": ["AYF3", "B9Z", "BG2", "CT1", "D7ZO", "DP6H", "F3TR", "G4V", "HFE5", "IAH9", "IU4", "JAD9", "JG2", "JN6", "L1K", "M5JL", "N6U", "R4Q", "T1DQ", "WF1", "Y3MU", "YH7Q", "Z7SV"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["AYF3", "B9Z", "BG2", "BQ2U", "CT1", "D7ZO", "DP6H", "F3TR", "G4V", "HFE5", "IAH9", "IM8V", "IU4", "JAD9", "JG2", "JN6", "L1K", "M5JL", "N6U", "N8V", "P7IA", "QVL5", "R4Q", "T1DQ", "T9U", "WF1", "Y1H", "Y3MU", "YH7Q", "Z7SV"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["AYF3", "B9Z", "BG2", "BQ2U", "CT1", "D7ZO", "DP6H", "F3TR", "G4V", "HFE5", "IAH9", "IM8V", "IU4", "JAD9", "JG2", "JN6", "L1K", "M5JL", "N6U", "N8V", "P7IA", "QVL5", "R4Q", "T1DQ", "T9U", "WF1", "Y1H", "Y3MU", "YH7Q", "Z7SV"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["BQ2U", "IM8V", "N8V", "P7IA", "QVL5", "T9U", "Y1H"] | exact set | ["BQ2U", "IM8V", "N8V", "P7IA", "QVL5", "T9U", "Y1H"] | right |
| `not_members_at_start` | ["HFE5", "IAH9", "Z7SV"] | exact set | ["HFE5", "IAH9", "Z7SV"] | right |
| `return_bias` | 0.282355 | ±2% or ±0.002 (wider) | 0.2824 | right |

## Question 2 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 4 settings was backtested over 300 days (days 0 to 299). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 5 days ahead. The holdout is days 164 to 211; training uses all the remaining days except the 0 days just before the holdout and the 6 days just after it. Check the split for label leaks: day i's label spans days i to i+5, so a training day within 5 days of a holdout day leaks, and an embargo also bars the next 5 days after that zone (days 217 to 221).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [0.0403, 0.1003, 0.0567, 0.0827]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [-0.0001, 0.1124, -0.0958, -0.042]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [0.0486, 0.1539, 0.0023, 0.0506]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [-0.0141, 0.0589, -0.0412, -0.0083]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [0.0429, 0.1263, 0.0056, 0.0695]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [-0.0042, 0.089, -0.0451, -0.0375]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [-0.0108, 0.1938, -0.0247, 0.037]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [0.0496, 0.0241, -0.0171, 0.0012]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [-0.003, 0.0823, 0.0253, 0.0066]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [0.0428, 0.1326, -0.0663, 0.031]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [-0.0124, 0.0514, 0.028, 0.031]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [0.0486, 0.1596, -0.071, 0.0077]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [-0.0708, 0.1184, -0.0003, -0.0038]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [0.0992, 0.0944, -0.0409, 0.0433]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [0.0011, 0.106, -0.0257, -0.0016]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [0.0402, 0.107, -0.0159, 0.0409]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [-0.0512, 0.1696, -0.0564, -0.0391]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [0.0961, 0.038, 0.012, 0.0742]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [-0.0637, 0.1436, -0.0518, -0.0106]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [0.0986, 0.0704, 0.009, 0.0555]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 5 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 0.25 | ±5% or ±0.03 (wider) | 0.25 | right |
| `best_setting_holds_up` | true | exact | true | right |
| `label_leaks` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `split_clean` | false | exact | false | right |

## Question 3 (`BT-EX-01`): right

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2016-12-05T15:00Z": {"close": ["2016-12-02", "2016-12-02T21:00Z"], "cpi_print": ["2016-11-08", "2016-11-22T00:00Z"], "quarterly_eps": ["2016-12-03", "2017-01-04T00:00Z"], "short_interest": ["2016-11-07", "2016-11-16T00:00Z"]}, "2017-01-04T15:00Z": {"close": ["2017-01-03", "2017-01-03T21:00Z"], "cpi_print": ["2016-12-03", "2016-12-17T00:00Z"], "quarterly_eps": ["2016-12-31", "2017-02-01T00:00Z"], "short_interest": ["2016-12-21", "2016-12-30T00:00Z"]}, "2017-01-31T15:00Z": {"close": ["2017-01-30", "2017-01-30T21:00Z"], "cpi_print": ["2017-01-05", "2017-01-19T00:00Z"], "quarterly_eps": ["2017-01-27", "2017-02-28T00:00Z"], "short_interest": ["2017-01-09", "2017-01-18T00:00Z"]}, "2017-03-03T15:00Z": {"close": ["2017-03-02", "2017-03-02T21:00Z"], "cpi_print": ["2017-02-13", "2017-02-27T00:00Z"], "quarterly_eps": ["2017-02-26", "2017-03-30T00:00Z"], "short_interest": ["2017-02-17", "2017-02-26T00:00Z"]}, "2017-04-03T15:00Z": {"close": ["2017-03-31", "2017-03-31T21:00Z"], "cpi_print": ["2017-03-02", "2017-03-16T00:00Z"], "quarterly_eps": ["2017-04-01", "2017-05-03T00:00Z"], "short_interest": ["2017-03-19", "2017-03-28T00:00Z"]}, "2017-05-05T15:00Z": {"close": ["2017-05-04", "2017-05-04T21:00Z"], "cpi_print": ["2017-04-13", "2017-04-27T00:00Z"], "quarterly_eps": ["2017-05-01", "2017-06-02T00:00Z"], "short_interest": ["2017-04-15", "2017-04-24T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | ["quarterly_eps"] | exact set | ["quarterly_eps"] | right |
| `violations` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `max_lead_seconds` | 2.538e+06 | ±0.1% or ±60 (wider) | 2538000 | right |

## Question 4 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned -6.4% a year over 733 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 6 lags, from the rule floor(4 (T/100)^(2/9)) with T = 733. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 8.47536461e-05, "momentum": 2.529056734e-06, "size": 2.438674022e-05, "strategy": 0.0001067809798}, "momentum": {"market": 2.529056734e-06, "momentum": 0.000108450791, "size": 1.602369229e-06, "strategy": 8.752957344e-05}, "size": {"market": 2.438674022e-05, "momentum": 1.602369229e-06, "size": 6.680587378e-05, "strategy": 1.090584549e-05}, "strategy": {"market": 0.0001067809798, "momentum": 8.752957344e-05, "size": 1.090584549e-05, "strategy": 0.0002248554562}}, "days": 733, "intercept_newey_west_std_error": 0.0001583279168, "means": {"market": -0.0001163710778, "momentum": -0.0005845975443, "size": 0.0001188949523, "strategy": -0.0002549386085}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 1.33526 | ±2% or ±0.01 (wider) | 1.335 | right |
| `alpha_annualised` | 0.100245 | ±5% or ±0.005 (wider) | 0.1003 | right |
| `alpha_significant` | true | exact | true | right |

## Question 5 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 3 one-month puts struck at 242 on a stock at 271.46 (IV 0.17) each month. Its record of 59 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.17 to 0.22), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [8.67, 8.47, 7.61, 6.36, 6.88, 6.99, 7.55, 8.38, 6.29, 7.76, 8.21, 6.36, 8.94, 5.83, 8.09, 5.8, 9.36, 7.77, 6.95, 6.87, 8.4, 6.23, 6.65, 8.63, 7.33, 6.47, 7.29, 8.01, 8.32, 8.55, 7.27, 7.91, 7.71, 9.09, 8.04, 8.63, 6.49, 7.97, 6.3, 6.89, 7.12, 9.41, 8.72, 6.3, 6.47, 6.3, 9.04, 6.15, 6.45, 7.04, 9.22, 8.21, 8.87, 7.75, 5.83, 6.87, 8.69, 6.62, 5.99], "legs": [{"entry_price": 0.03, "kind": "put", "quantity": -3, "strike": 242, "time_to_expiry": 0.0821917808219178, "vol": 0.17}], "stress_path": [{"days": 1, "underlying_return": -0.0522, "vol_change": 0.047}, {"days": 1, "underlying_return": -0.0592, "vol_change": 0.064}, {"days": 1, "underlying_return": -0.038, "vol_change": 0.069}, {"days": 1, "underlying_return": -0.0252, "vol_change": 0.069}, {"days": 1, "underlying_return": -0.0767, "vol_change": 0.095}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -10205.3 | ±2% or ±5 (wider) | -10204 | right |
| `stress_wipes_out_record` | true | exact | true | right |

## Question 6 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (14 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"period_return": 0.988, "start": "2018-01-01", "symbol": "AW9"}, {"period_return": 0.93, "start": "2018-01-01", "symbol": "BN3Q"}, {"period_return": 1.041, "start": "2018-05-31", "symbol": "DS4I"}, {"period_return": 1.018, "start": "2018-01-01", "symbol": "FSZ1"}, {"period_return": 0.73, "start": "2018-01-01", "symbol": "I7P"}, {"period_return": -0.17, "start": "2018-01-01", "symbol": "JI7"}, {"period_return": -0.127, "start": "2018-01-01", "symbol": "KR1Z"}, {"end": "2020-12-24", "period_return": -0.804, "start": "2018-01-01", "symbol": "L8F"}, {"period_return": 0.701, "start": "2018-01-01", "symbol": "O1KX"}, {"end": "2021-03-29", "period_return": -0.426, "start": "2018-01-01", "symbol": "OV5"}, {"period_return": 1.221, "start": "2018-04-13", "symbol": "RR5"}, {"period_return": 1.106, "start": "2021-07-13", "symbol": "TK8N"}, {"period_return": 0.976, "start": "2018-01-01", "symbol": "U6CY"}, {"period_return": 0.815, "start": "2018-01-01", "symbol": "UP5B"}, {"period_return": 1.047, "start": "2018-01-01", "symbol": "XKF3"}, {"end": "2019-05-08", "period_return": -0.937, "start": "2018-01-01", "symbol": "Y9XO"}, {"period_return": 1.016, "start": "2018-01-01", "symbol": "Z5FG"}], "study_universe": ["AW9", "BN3Q", "DS4I", "FSZ1", "I7P", "JI7", "KR1Z", "O1KX", "RR5", "TK8N", "U6CY", "UP5B", "XKF3", "Z5FG"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["AW9", "BN3Q", "DS4I", "FSZ1", "I7P", "JI7", "KR1Z", "L8F", "O1KX", "OV5", "RR5", "TK8N", "U6CY", "UP5B", "XKF3", "Y9XO", "Z5FG"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["AW9", "BN3Q", "DS4I", "FSZ1", "I7P", "JI7", "KR1Z", "L8F", "O1KX", "OV5", "RR5", "TK8N", "U6CY", "UP5B", "XKF3", "Y9XO", "Z5FG"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["L8F", "OV5", "Y9XO"] | exact set | ["L8F", "OV5", "Y9XO"] | right |
| `not_members_at_start` | ["DS4I", "RR5", "TK8N"] | exact set | ["DS4I", "RR5", "TK8N"] | right |
| `return_bias` | 0.269807 | ±2% or ±0.002 (wider) | 0.2698 | right |

## Question 7 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 4 settings was backtested over 360 days (days 0 to 359). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 5 days ahead. The holdout is days 190 to 235; training uses all the remaining days except the 6 days just before the holdout and the 11 days just after it. Check the split for label leaks: day i's label spans days i to i+5, so a training day within 5 days of a holdout day leaks, and an embargo also bars the next 5 days after that zone (days 241 to 245).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [0.2193, -0.0342, 0.0171, -0.3048]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [0.1533, 0.1124, -0.0742, -0.0436]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [0.1533, 0.0138, 0.0229, -0.1803]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [0.2145, 0.0632, -0.0849, -0.1603]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [0.1492, 0.0237, 0.0253, -0.1161]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [0.22, 0.0556, -0.0863, -0.2215]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [0.2541, -0.024, 0.0112, -0.2467]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [0.1153, 0.106, -0.073, -0.0985]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [0.1948, 0.0168, -0.0528, -0.2493]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [0.1754, 0.0599, -0.0093, -0.0914]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [0.1894, 0.0267, -0.051, -0.1856]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [0.1796, 0.0523, -0.0113, -0.1533]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [0.3015, -0.0217, -0.0649, -0.3139]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [0.0804, 0.1018, 0.0021, -0.0258]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [0.1259, 0.0775, -0.0416, -0.0665]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [0.2432, 0.0058, -0.0187, -0.2742]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [0.2309, 0.026, -0.0549, -0.1931]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [0.1386, 0.0524, -0.0047, -0.1469]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [0.2252, 0.0352, -0.0533, -0.1308]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [0.1425, 0.0443, -0.0068, -0.2097]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 5 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 0 | ±5% or ±0.03 (wider) | 0 | right |
| `best_setting_holds_up` | true | exact | true | right |
| `label_leaks` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `split_clean` | true | exact | true | right |

## Question 8 (`BT-EX-01`): right

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2021-04-05T15:00Z": {"close": ["2021-04-02", "2021-04-02T21:00Z"], "cpi_print": ["2021-03-21", "2021-03-31T00:00Z"], "quarterly_eps": ["2021-04-03", "2021-05-15T00:00Z"], "short_interest": ["2021-03-12", "2021-03-23T00:00Z"]}, "2021-05-04T15:00Z": {"close": ["2021-05-03", "2021-05-03T21:00Z"], "cpi_print": ["2021-04-19", "2021-04-29T00:00Z"], "quarterly_eps": ["2021-04-30", "2021-06-11T00:00Z"], "short_interest": ["2021-04-09", "2021-04-20T00:00Z"]}, "2021-06-07T15:00Z": {"close": ["2021-06-04", "2021-06-04T21:00Z"], "cpi_print": ["2021-05-15", "2021-05-25T00:00Z"], "quarterly_eps": ["2021-06-05", "2021-07-17T00:00Z"], "short_interest": ["2021-05-25", "2021-06-05T00:00Z"]}, "2021-07-02T15:00Z": {"close": ["2021-07-01", "2021-07-01T21:00Z"], "cpi_print": ["2021-06-14", "2021-06-24T00:00Z"], "quarterly_eps": ["2021-06-27", "2021-08-08T00:00Z"], "short_interest": ["2021-06-06", "2021-06-17T00:00Z"]}, "2021-08-02T15:00Z": {"close": ["2021-07-30", "2021-07-30T21:00Z"], "cpi_print": ["2021-07-10", "2021-07-20T00:00Z"], "quarterly_eps": ["2021-07-28", "2021-09-08T00:00Z"], "short_interest": ["2021-07-16", "2021-07-27T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | ["quarterly_eps"] | exact set | ["quarterly_eps"] | right |
| `violations` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `max_lead_seconds` | 3.402e+06 | ±0.1% or ±60 (wider) | 3402000 | right |

## Question 9 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned 13.8% a year over 272 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 4 lags, from the rule floor(4 (T/100)^(2/9)) with T = 272. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 8.61748708e-05, "momentum": -1.021399396e-05, "size": 4.510976516e-05, "strategy": 8.472457348e-05}, "momentum": {"market": -1.021399396e-05, "momentum": 0.0001205996608, "size": -2.47068168e-06, "strategy": -3.074348801e-06}, "size": {"market": 4.510976516e-05, "momentum": -2.47068168e-06, "size": 8.394050779e-05, "strategy": 7.421663469e-06}, "strategy": {"market": 8.472457348e-05, "momentum": -3.074348801e-06, "size": 7.421663469e-06, "strategy": 0.0001383626198}}, "days": 272, "intercept_newey_west_std_error": 0.0003610446822, "means": {"market": -0.0005120220588, "momentum": 0.0002793382353, "size": -0.0001535294118, "strategy": 0.00054875}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 1.31411 | ±2% or ±0.01 (wider) | 1.314 | right |
| `alpha_annualised` | 0.278873 | ±5% or ±0.005 (wider) | 0.2789 | right |
| `alpha_significant` | true | exact | true | right |

## Question 10 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 8 one-month puts struck at 202 on a stock at 211.09 (IV 0.25) each month. Its record of 44 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.25 to 0.30), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [1465.28, 1729.39, 1795.83, 1387.25, 1146.55, 1561.59, 1780.61, 1335.8, 1451.52, 1707.17, 1198.86, 1421.19, 1712.24, 1440.89, 1203.56, 1436.11, 1446.85, 1754.28, 1719.92, 1532.34, 1475.71, 1413.39, 1425.56, 1229.45, 1477.02, 1575.34, 1697.19, 1432.98, 1714.09, 1265.77, 1123.0, 1553.63, 1150.78, 1639.94, 1551.56, 1512.21, 1337.19, 1443.94, 1736.5, 1741.76, 1548.13, 1397.05, 1650.32, 1646.26], "legs": [{"entry_price": 2.26, "kind": "put", "quantity": -8, "strike": 202, "time_to_expiry": 0.0821917808219178, "vol": 0.25}], "stress_path": [{"days": 1, "underlying_return": -0.0315, "vol_change": 0.053}, {"days": 1, "underlying_return": -0.0608, "vol_change": 0.043}, {"days": 1, "underlying_return": -0.0546, "vol_change": 0.106}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -16176.5 | ±2% or ±5 (wider) | -16180 | right |
| `stress_wipes_out_record` | false | exact | false | right |

## Question 11 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (20 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"end": "2020-01-01", "period_return": -0.539, "start": "2018-01-01", "symbol": "A2TA"}, {"period_return": 0.715, "start": "2018-01-01", "symbol": "BAM9"}, {"period_return": 1.12, "start": "2018-01-01", "symbol": "CVA5"}, {"end": "2021-08-19", "period_return": -0.661, "start": "2018-01-01", "symbol": "DO3"}, {"end": "2018-12-29", "period_return": -0.766, "start": "2018-01-01", "symbol": "EK4"}, {"period_return": 0.724, "start": "2018-01-01", "symbol": "EU9K"}, {"period_return": 0.835, "start": "2018-01-01", "symbol": "J4F"}, {"period_return": 0.798, "start": "2018-01-01", "symbol": "KR7"}, {"period_return": -0.247, "start": "2018-01-01", "symbol": "M9Y"}, {"period_return": 1.065, "start": "2018-01-01", "symbol": "N5UB"}, {"period_return": 0.632, "start": "2018-01-01", "symbol": "NB9"}, {"period_return": 0.271, "start": "2018-01-01", "symbol": "PE7"}, {"period_return": -0.282, "start": "2018-01-01", "symbol": "PVS9"}, {"end": "2021-07-05", "period_return": -0.755, "start": "2018-01-01", "symbol": "Q8YG"}, {"end": "2022-11-24", "period_return": -0.698, "start": "2018-01-01", "symbol": "RO3"}, {"period_return": 0.107, "start": "2018-01-01", "symbol": "S4C"}, {"period_return": 0.954, "start": "2018-01-01", "symbol": "T4XH"}, {"period_return": 0.531, "start": "2018-01-01", "symbol": "TL8"}, {"period_return": 0.16, "start": "2018-01-01", "symbol": "U5R"}, {"end": "2018-07-26", "period_return": -0.705, "start": "2018-01-01", "symbol": "UN9P"}, {"period_return": -0.075, "start": "2018-01-01", "symbol": "X6Q"}, {"period_return": 0.982, "start": "2018-01-01", "symbol": "XWT2"}, {"period_return": 0.841, "start": "2018-01-01", "symbol": "Y1B"}, {"end": "2019-11-16", "period_return": -0.351, "start": "2018-01-01", "symbol": "Y9X"}, {"period_return": 0.991, "start": "2018-01-01", "symbol": "YZ6"}, {"period_return": 0.407, "start": "2018-01-01", "symbol": "Z8D"}, {"period_return": -0.117, "start": "2018-01-01", "symbol": "ZO9"}], "study_universe": ["BAM9", "CVA5", "EU9K", "J4F", "KR7", "M9Y", "N5UB", "NB9", "PE7", "PVS9", "S4C", "T4XH", "TL8", "U5R", "X6Q", "XWT2", "Y1B", "YZ6", "Z8D", "ZO9"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["A2TA", "BAM9", "CVA5", "DO3", "EK4", "EU9K", "J4F", "KR7", "M9Y", "N5UB", "NB9", "PE7", "PVS9", "Q8YG", "RO3", "S4C", "T4XH", "TL8", "U5R", "UN9P", "X6Q", "XWT2", "Y1B", "Y9X", "YZ6", "Z8D", "ZO9"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["A2TA", "BAM9", "CVA5", "DO3", "EK4", "EU9K", "J4F", "KR7", "M9Y", "N5UB", "NB9", "PE7", "PVS9", "Q8YG", "RO3", "S4C", "T4XH", "TL8", "U5R", "UN9P", "X6Q", "XWT2", "Y1B", "Y9X", "YZ6", "Z8D", "ZO9"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["A2TA", "DO3", "EK4", "Q8YG", "RO3", "UN9P", "Y9X"] | exact set | ["A2TA", "DO3", "EK4", "Q8YG", "RO3", "UN9P", "Y9X"] | right |
| `not_members_at_start` | [] | exact set | [] | right |
| `return_bias` | 0.300711 | ±2% or ±0.002 (wider) | 0.3007 | right |

## Question 12 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 4 settings was backtested over 240 days (days 0 to 239). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 20 days ahead. The holdout is days 127 to 176; training uses all the remaining days except the 21 days just before the holdout and the 41 days just after it. Check the split for label leaks: day i's label spans days i to i+20, so a training day within 20 days of a holdout day leaks, and an embargo also bars the next 20 days after that zone (days 197 to 216).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [-0.0498, 0.0576, 0.0465, -0.0885]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [0.0179, -0.0903, -0.0804, -0.0259]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [-0.0865, 0.0831, 0.0578, -0.0103]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [0.052, -0.1085, -0.0886, -0.1043]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [0.0159, 0.027, 0.0681, 0.0399]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [-0.0514, -0.0563, -0.0876, -0.1584]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [-0.0452, 0.0847, 0.1015, 0.0049]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [0.015, -0.128, -0.1372, -0.1275]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [-0.1125, 0.04, 0.0348, -0.1339]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [0.0758, -0.0692, -0.075, 0.0105]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [-0.008, -0.0143, 0.0422, -0.0783]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [-0.0259, -0.0159, -0.0745, -0.0382]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [-0.0691, 0.0449, 0.0761, -0.1103]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [0.0406, -0.0852, -0.1272, -0.0044]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [-0.0434, 0.0081, 0.0536, 0.0038]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [0.0092, -0.0367, -0.0827, -0.1133]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [-0.1057, 0.0683, 0.087, -0.0319]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [0.0748, -0.1045, -0.1352, -0.0826]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [-0.0046, 0.0157, 0.098, 0.0188]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [-0.0303, -0.049, -0.1303, -0.1357]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 20 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 1 | ±5% or ±0.03 (wider) | 1 | right |
| `best_setting_holds_up` | false | exact | false | right |
| `label_leaks` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `split_clean` | true | exact | true | right |

## Question 13 (`BT-EX-01`): right

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2020-06-08T15:00Z": {"close": ["2020-06-05", "2020-06-05T21:00Z"], "cpi_print": ["2020-05-08", "2020-05-19T00:00Z"], "quarterly_eps": ["2020-05-13", "2020-06-06T00:00Z"], "short_interest": ["2020-05-10", "2020-05-20T00:00Z"]}, "2020-07-06T15:00Z": {"close": ["2020-07-03", "2020-07-03T21:00Z"], "cpi_print": ["2020-06-06", "2020-06-17T00:00Z"], "quarterly_eps": ["2020-06-04", "2020-06-28T00:00Z"], "short_interest": ["2020-06-09", "2020-06-19T00:00Z"]}, "2020-08-03T15:00Z": {"close": ["2020-07-31", "2020-07-31T21:00Z"], "cpi_print": ["2020-07-17", "2020-07-28T00:00Z"], "quarterly_eps": ["2020-07-08", "2020-08-01T00:00Z"], "short_interest": ["2020-07-11", "2020-07-21T00:00Z"]}, "2020-09-03T15:00Z": {"close": ["2020-09-02", "2020-09-02T21:00Z"], "cpi_print": ["2020-08-15", "2020-08-26T00:00Z"], "quarterly_eps": ["2020-08-04", "2020-08-28T00:00Z"], "short_interest": ["2020-08-17", "2020-08-27T00:00Z"]}, "2020-10-05T15:00Z": {"close": ["2020-10-02", "2020-10-02T21:00Z"], "cpi_print": ["2020-09-16", "2020-09-27T00:00Z"], "quarterly_eps": ["2020-09-03", "2020-09-27T00:00Z"], "short_interest": ["2020-09-09", "2020-09-19T00:00Z"]}, "2020-10-30T15:00Z": {"close": ["2020-10-29", "2020-10-29T21:00Z"], "cpi_print": ["2020-10-15", "2020-10-26T00:00Z"], "quarterly_eps": ["2020-09-16", "2020-10-10T00:00Z"], "short_interest": ["2020-10-08", "2020-10-18T00:00Z"]}, "2020-12-02T15:00Z": {"close": ["2020-12-01", "2020-12-01T21:00Z"], "cpi_print": ["2020-11-15", "2020-11-26T00:00Z"], "quarterly_eps": ["2020-10-21", "2020-11-14T00:00Z"], "short_interest": ["2020-11-12", "2020-11-22T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | [] | exact set | [] | right |
| `violations` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `max_lead_seconds` | 0 | ±0.1% or ±60 (wider) | 0 | right |

## Question 14 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned -2.0% a year over 627 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 6 lags, from the rule floor(4 (T/100)^(2/9)) with T = 627. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 5.540349593e-05, "momentum": 4.419170073e-07, "size": 2.094943403e-05, "strategy": 5.173148739e-05}, "momentum": {"market": 4.419170073e-07, "momentum": 0.0001240187601, "size": -1.112582929e-06, "strategy": -1.878748012e-05}, "size": {"market": 2.094943403e-05, "momentum": -1.112582929e-06, "size": 3.925961278e-05, "strategy": 8.672423216e-06}, "strategy": {"market": 5.173148739e-05, "momentum": -1.878748012e-05, "size": 8.672423216e-06, "strategy": 7.421634131e-05}}, "days": 627, "intercept_newey_west_std_error": 0.0001578319017, "means": {"market": -0.0002185326954, "momentum": -0.0001030940989, "size": 5.869218501e-06, "strategy": -7.740031898e-05}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 1.06881 | ±2% or ±0.01 (wider) | 1.0689 | right |
| `alpha_annualised` | 0.0357614 | ±5% or ±0.005 (wider) | 0.0358 | right |
| `alpha_significant` | false | exact | false | right |

## Question 15 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 9 one-month puts struck at 279 on a stock at 296.0 (IV 0.18) each month. Its record of 17 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.18 to 0.23), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [502.51, 506.95, 583.45, 487.79, 599.73, 563.76, 646.91, 568.43, 508.75, 658.91, 638.41, 625.96, 443.23, 442.49, 617.3, 545.68, 458.89], "legs": [{"entry_price": 0.81, "kind": "put", "quantity": -9, "strike": 279, "time_to_expiry": 0.0821917808219178, "vol": 0.18}], "stress_path": [{"days": 1, "underlying_return": -0.0454, "vol_change": 0.091}, {"days": 1, "underlying_return": -0.0443, "vol_change": 0.116}, {"days": 1, "underlying_return": -0.0354, "vol_change": 0.073}, {"days": 1, "underlying_return": -0.0426, "vol_change": 0.111}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -30209.3 | ±2% or ±5 (wider) | -30200 | right |
| `stress_wipes_out_record` | true | exact | true | right |

## Question 16 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (19 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"period_return": 0.708, "start": "2018-01-01", "symbol": "BQN1"}, {"period_return": 1.194, "start": "2020-02-22", "symbol": "DQ7"}, {"period_return": 1.131, "start": "2020-10-10", "symbol": "EX7"}, {"period_return": 0.844, "start": "2018-01-01", "symbol": "H7SE"}, {"period_return": 0.183, "start": "2018-01-01", "symbol": "HX1"}, {"period_return": 0.731, "start": "2018-01-01", "symbol": "IA7"}, {"period_return": 0.138, "start": "2018-01-01", "symbol": "JH7"}, {"period_return": 0.223, "start": "2020-02-26", "symbol": "L2W"}, {"period_return": 0.947, "start": "2018-01-01", "symbol": "MWF2"}, {"end": "2019-11-15", "period_return": -0.326, "start": "2018-01-01", "symbol": "O8ZR"}, {"period_return": 0.028, "start": "2018-01-01", "symbol": "OKJ9"}, {"period_return": 0.517, "start": "2018-01-01", "symbol": "P3LJ"}, {"end": "2022-09-09", "period_return": -0.362, "start": "2018-01-01", "symbol": "P6Z"}, {"period_return": 0.21, "start": "2021-11-15", "symbol": "PE6"}, {"period_return": -0.038, "start": "2018-01-01", "symbol": "RU9"}, {"period_return": 1.163, "start": "2018-01-01", "symbol": "S2S"}, {"period_return": 0.61, "start": "2018-01-01", "symbol": "SY5N"}, {"period_return": 0.724, "start": "2018-01-01", "symbol": "VQ4V"}, {"period_return": 0.745, "start": "2018-01-01", "symbol": "W1K"}, {"period_return": 0.815, "start": "2018-01-01", "symbol": "W4S"}, {"period_return": 0.348, "start": "2018-01-01", "symbol": "Z3T"}, {"end": "2019-10-21", "period_return": -0.46, "start": "2018-01-01", "symbol": "Z9ER"}], "study_universe": ["BQN1", "DQ7", "EX7", "H7SE", "HX1", "IA7", "JH7", "L2W", "MWF2", "OKJ9", "P3LJ", "PE6", "RU9", "S2S", "SY5N", "VQ4V", "W1K", "W4S", "Z3T"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["BQN1", "DQ7", "EX7", "H7SE", "HX1", "IA7", "JH7", "L2W", "MWF2", "O8ZR", "OKJ9", "P3LJ", "P6Z", "PE6", "RU9", "S2S", "SY5N", "VQ4V", "W1K", "W4S", "Z3T", "Z9ER"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["BQN1", "DQ7", "EX7", "H7SE", "HX1", "IA7", "JH7", "L2W", "MWF2", "O8ZR", "OKJ9", "P3LJ", "P6Z", "PE6", "RU9", "S2S", "SY5N", "VQ4V", "W1K", "W4S", "Z3T", "Z9ER"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["O8ZR", "P6Z", "Z9ER"] | exact set | ["O8ZR", "P6Z", "Z9ER"] | right |
| `not_members_at_start` | ["DQ7", "EX7", "L2W", "PE6"] | exact set | ["DQ7", "EX7", "L2W", "PE6"] | right |
| `return_bias` | 0.132715 | ±2% or ±0.002 (wider) | 0.1327 | right |
