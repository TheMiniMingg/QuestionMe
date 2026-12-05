# Quantitative finance, research and backtesting (`backtesting`): 16 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:28 UTC, exam version `9e1a91e6ba55d1db`, run `exm_01a24551665e0134f070ddb1dd5cb7de`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `BT-EX-01` | Find the look-ahead in a backtest. | 3 of 3 |
| `BT-EX-02` | Spot survivorship in a universe. | 3 of 3 |
| `BT-EX-03` | Judge a tuned strategy with a holdout. | 4 of 4 |
| `BT-EX-04` | Separate alpha from factor exposure. | 3 of 3 |
| `BT-EX-05` | Recognise a risk premium in a calm sample. | 3 of 3 |

## Question 1 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 5 settings was backtested over 240 days (days 0 to 239). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 10 days ahead. The holdout is days 151 to 198; training uses all the remaining days except the 0 days just before the holdout and the 11 days just after it. Check the split for label leaks: day i's label spans days i to i+10, so a training day within 10 days of a holdout day leaks, and an embargo also bars the next 10 days after that zone (days 209 to 218).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [-0.0689, 0.1457, -0.027, -0.0466, -0.1093]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [0.0858, -0.2557, -0.1238, 0.096, 0.1185]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [0.0279, 0.0678, -0.0038, 0.064, -0.049]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [-0.0136, -0.1767, -0.156, -0.0086, 0.0649]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [0.0306, 0.026, -0.0911, -0.0792, -0.0298]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [-0.0179, -0.138, -0.0617, 0.1488, 0.0485]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [-0.0351, -0.0041, -0.069, -0.0561, -0.0326]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [0.0468, -0.1015, -0.0834, 0.1046, 0.0483]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [-0.0275, 0.0834, -0.0342, -0.0076, -0.0801]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [0.0455, -0.1679, -0.1231, 0.0588, 0.0886]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [-0.0232, 0.0364, -0.1222, -0.1457, -0.0588]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [0.0433, -0.1321, -0.0299, 0.2272, 0.0735]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [-0.0861, 0.0034, -0.1017, -0.1287, -0.0629]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [0.1117, -0.0993, -0.0531, 0.1739, 0.0725]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [0.0686, -0.0417, -0.0941, -0.0436, -0.0016]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [-0.0623, -0.0584, -0.0564, 0.107, 0.0181]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [0.0066, -0.0755, -0.0734, -0.017, -0.0033]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [0.0069, -0.0267, -0.0797, 0.0674, 0.019]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [0.0099, -0.1147, -0.1651, -0.1548, 0.0147]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [0.0032, 0.0143, 0.0101, 0.2369, 0.0014]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 10 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 1 | ±5% or ±0.03 (wider) | 1 | right |
| `best_setting_holds_up` | false | exact | false | right |
| `label_leaks` | 10 | ±1% or ±0.5 (wider) | 10 | right |
| `split_clean` | false | exact | false | right |

## Question 2 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 4 one-month puts struck at 68 on a stock at 72.52 (IV 0.21) each month. Its record of 20 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.21 to 0.26), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [106.33, 85.27, 84.27, 67.17, 92.46, 93.13, 108.48, 90.03, 84.77, 68.23, 104.24, 83.92, 73.22, 83.3, 97.01, 104.7, 66.38, 88.12, 100.46, 99.08], "legs": [{"entry_price": 0.28, "kind": "put", "quantity": -4, "strike": 68, "time_to_expiry": 0.0821917808219178, "vol": 0.21}], "stress_path": [{"days": 1, "underlying_return": -0.0589, "vol_change": 0.107}, {"days": 1, "underlying_return": -0.0343, "vol_change": 0.03}, {"days": 1, "underlying_return": -0.0764, "vol_change": 0.065}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -2916.35 | ±2% or ±5 (wider) | -2916.4 | right |
| `stress_wipes_out_record` | true | exact | true | right |

## Question 3 (`BT-EX-01`): right

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2016-12-05T15:00Z": {"close": ["2016-12-02", "2016-12-02T21:00Z"], "cpi_print": ["2016-11-14", "2016-11-24T00:00Z"], "quarterly_eps": ["2016-12-04", "2016-12-28T00:00Z"], "short_interest": ["2016-11-15", "2016-11-24T00:00Z"]}, "2017-01-02T15:00Z": {"close": ["2016-12-30", "2016-12-30T21:00Z"], "cpi_print": ["2016-12-04", "2016-12-14T00:00Z"], "quarterly_eps": ["2016-12-29", "2017-01-22T00:00Z"], "short_interest": ["2016-12-14", "2016-12-23T00:00Z"]}, "2017-02-02T15:00Z": {"close": ["2017-02-01", "2017-02-01T21:00Z"], "cpi_print": ["2017-01-08", "2017-01-18T00:00Z"], "quarterly_eps": ["2017-02-01", "2017-02-25T00:00Z"], "short_interest": ["2017-01-09", "2017-01-18T00:00Z"]}, "2017-03-03T15:00Z": {"close": ["2017-03-02", "2017-03-02T21:00Z"], "cpi_print": ["2017-02-17", "2017-02-27T00:00Z"], "quarterly_eps": ["2017-02-26", "2017-03-22T00:00Z"], "short_interest": ["2017-02-19", "2017-02-28T00:00Z"]}, "2017-04-03T15:00Z": {"close": ["2017-03-31", "2017-03-31T21:00Z"], "cpi_print": ["2017-03-05", "2017-03-15T00:00Z"], "quarterly_eps": ["2017-03-29", "2017-04-22T00:00Z"], "short_interest": ["2017-03-08", "2017-03-17T00:00Z"]}, "2017-05-03T15:00Z": {"close": ["2017-05-02", "2017-05-02T21:00Z"], "cpi_print": ["2017-04-19", "2017-04-29T00:00Z"], "quarterly_eps": ["2017-05-01", "2017-05-25T00:00Z"], "short_interest": ["2017-04-13", "2017-04-22T00:00Z"]}, "2017-06-02T15:00Z": {"close": ["2017-06-01", "2017-06-01T21:00Z"], "cpi_print": ["2017-05-16", "2017-05-26T00:00Z"], "quarterly_eps": ["2017-06-01", "2017-06-25T00:00Z"], "short_interest": ["2017-05-12", "2017-05-21T00:00Z"]}, "2017-07-04T15:00Z": {"close": ["2017-07-03", "2017-07-03T21:00Z"], "cpi_print": ["2017-06-08", "2017-06-18T00:00Z"], "quarterly_eps": ["2017-06-29", "2017-07-23T00:00Z"], "short_interest": ["2017-06-13", "2017-06-22T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | ["quarterly_eps"] | exact set | ["quarterly_eps"] | right |
| `violations` | 8 | ±1% or ±0.5 (wider) | 8 | right |
| `max_lead_seconds` | 1.9332e+06 | ±0.1% or ±60 (wider) | 1933200 | right |

## Question 4 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (17 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"period_return": -0.199, "start": "2018-01-01", "symbol": "A4JR"}, {"period_return": 0.586, "start": "2018-01-01", "symbol": "B4I"}, {"period_return": 0.97, "start": "2018-01-01", "symbol": "BY3"}, {"period_return": 0.775, "start": "2018-01-01", "symbol": "C6LJ"}, {"end": "2021-03-27", "period_return": -0.782, "start": "2018-01-01", "symbol": "CBW9"}, {"end": "2019-08-04", "period_return": -0.681, "start": "2018-01-01", "symbol": "CM6U"}, {"end": "2018-11-12", "period_return": -0.585, "start": "2018-01-01", "symbol": "CNY5"}, {"end": "2021-02-14", "period_return": -0.811, "start": "2018-01-01", "symbol": "DKX8"}, {"end": "2020-01-26", "period_return": -0.344, "start": "2018-01-01", "symbol": "GO2"}, {"end": "2020-11-02", "period_return": -0.811, "start": "2018-01-01", "symbol": "H8J"}, {"period_return": 0.543, "start": "2018-01-01", "symbol": "I3GR"}, {"period_return": 0.461, "start": "2018-11-07", "symbol": "IS4M"}, {"period_return": -0.086, "start": "2018-01-01", "symbol": "K5FE"}, {"period_return": 0.377, "start": "2019-05-08", "symbol": "KN3V"}, {"period_return": 0.911, "start": "2018-01-01", "symbol": "KQ2"}, {"period_return": 0.517, "start": "2018-01-01", "symbol": "M9IK"}, {"period_return": 1.035, "start": "2018-01-01", "symbol": "MG9"}, {"period_return": 0.673, "start": "2018-01-01", "symbol": "OBT9"}, {"period_return": 0.523, "start": "2018-01-01", "symbol": "P6J"}, {"period_return": 0.279, "start": "2018-01-01", "symbol": "R1OQ"}, {"period_return": 0.216, "start": "2018-01-01", "symbol": "R9X"}, {"end": "2021-08-10", "period_return": -0.491, "start": "2018-01-01", "symbol": "UP2S"}, {"period_return": 0.191, "start": "2018-01-01", "symbol": "V4S"}, {"end": "2021-09-05", "period_return": -0.856, "start": "2018-01-01", "symbol": "Y7VE"}, {"period_return": 0.687, "start": "2018-01-01", "symbol": "YRJ4"}], "study_universe": ["A4JR", "B4I", "BY3", "C6LJ", "I3GR", "IS4M", "K5FE", "KN3V", "KQ2", "M9IK", "MG9", "OBT9", "P6J", "R1OQ", "R9X", "V4S", "YRJ4"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["A4JR", "B4I", "BY3", "C6LJ", "CBW9", "CM6U", "CNY5", "DKX8", "GO2", "H8J", "I3GR", "IS4M", "K5FE", "KN3V", "KQ2", "M9IK", "MG9", "OBT9", "P6J", "R1OQ", "R9X", "UP2S", "V4S", "Y7VE", "YRJ4"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["A4JR", "B4I", "BY3", "C6LJ", "CBW9", "CM6U", "CNY5", "DKX8", "GO2", "H8J", "I3GR", "IS4M", "K5FE", "KN3V", "KQ2", "M9IK", "MG9", "OBT9", "P6J", "R1OQ", "R9X", "UP2S", "V4S", "Y7VE", "YRJ4"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["CBW9", "CM6U", "CNY5", "DKX8", "GO2", "H8J", "UP2S", "Y7VE"] | exact set | ["CBW9", "CM6U", "CNY5", "DKX8", "GO2", "H8J", "UP2S", "Y7VE"] | right |
| `not_members_at_start` | ["IS4M", "KN3V"] | exact set | ["IS4M", "KN3V"] | right |
| `return_bias` | 0.373668 | ±2% or ±0.002 (wider) | 0.3737 | right |

## Question 5 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned -1.9% a year over 593 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 5 lags, from the rule floor(4 (T/100)^(2/9)) with T = 593. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 4.475385405e-05, "momentum": -1.806395138e-06, "size": 1.066574105e-05, "strategy": 6.368043919e-05}, "momentum": {"market": -1.806395138e-06, "momentum": 2.183306798e-05, "size": -3.852236674e-07, "strategy": 7.372184966e-06}, "size": {"market": 1.066574105e-05, "momentum": -3.852236674e-07, "size": 2.722401437e-05, "strategy": 2.9340261e-05}, "strategy": {"market": 6.368043919e-05, "momentum": 7.372184966e-06, "size": 2.9340261e-05, "strategy": 0.0001484436767}}, "days": 593, "intercept_newey_west_std_error": 0.0002854704635, "means": {"market": 0.0002100674536, "momentum": -0.0002144519393, "size": 1.249578415e-05, "strategy": -7.507588533e-05}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 1.30474 | ±2% or ±0.01 (wider) | 1.3047 | right |
| `alpha_annualised` | -0.0651643 | ±5% or ±0.005 (wider) | -0.0652 | right |
| `alpha_significant` | false | exact | false | right |

## Question 6 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 4 settings was backtested over 300 days (days 0 to 299). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 5 days ahead. The holdout is days 163 to 229; training uses all the remaining days except the 6 days just before the holdout and the 11 days just after it. Check the split for label leaks: day i's label spans days i to i+5, so a training day within 5 days of a holdout day leaks, and an embargo also bars the next 5 days after that zone (days 235 to 239).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [0.0628, -0.0848, 0.0504, 0.0833]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [0.2103, -0.0314, -0.1311, 0.0237]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [0.2342, -0.0355, -0.014, 0.0755]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [0.0311, -0.0817, -0.0691, 0.0325]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [0.0842, -0.0687, 0.0921, 0.1134]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [0.1821, -0.0474, -0.1719, -0.0063]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [0.1888, -0.0062, -0.0901, 0.1036]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [0.0865, -0.1117, 0.0014, 0.0008]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [0.2045, -0.0201, -0.0124, 0.0822]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [0.0535, -0.099, -0.0739, 0.0249]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [0.0614, -0.0524, 0.0857, 0.1198]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [0.2122, -0.0636, -0.1857, -0.0145]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [0.159, 0.009, -0.0838, 0.1099]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [0.11, -0.1293, 0.0011, -0.0076]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [0.2323, -0.0044, 0.0297, 0.1124]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [0.0326, -0.1155, -0.1134, -0.005]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [0.337, 0.0543, -0.1499, 0.1026]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [-0.0691, -0.1862, 0.0614, 0.0021]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [0.1868, 0.025, -0.0462, 0.1399]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [0.088, -0.1456, -0.0434, -0.038]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 5 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 0.2 | ±5% or ±0.03 (wider) | 0.2 | right |
| `best_setting_holds_up` | true | exact | true | right |
| `label_leaks` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `split_clean` | true | exact | true | right |

## Question 7 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 2 one-month puts struck at 199 on a stock at 216.5 (IV 0.24) each month. Its record of 14 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.24 to 0.29), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [133.92, 88.24, 126.5, 125.29, 135.35, 122.92, 96.38, 135.73, 111.92, 88.26, 130.34, 118.3, 124.2, 95.36], "legs": [{"entry_price": 0.69, "kind": "put", "quantity": -2, "strike": 199, "time_to_expiry": 0.0821917808219178, "vol": 0.24}], "stress_path": [{"days": 1, "underlying_return": -0.0365, "vol_change": 0.082}, {"days": 1, "underlying_return": -0.0253, "vol_change": 0.091}, {"days": 1, "underlying_return": -0.0217, "vol_change": 0.12}, {"days": 1, "underlying_return": -0.0415, "vol_change": 0.059}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -3167.95 | ±2% or ±5 (wider) | -3168.2 | right |
| `stress_wipes_out_record` | true | exact | true | right |

## Question 8 (`BT-EX-01`): right

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2019-01-03T15:00Z": {"close": ["2019-01-02", "2019-01-02T21:00Z"], "cpi_print": ["2018-12-13", "2018-12-24T00:00Z"], "quarterly_eps": ["2019-01-02", "2019-02-09T00:00Z"], "short_interest": ["2018-12-04", "2018-12-14T00:00Z"]}, "2019-02-04T15:00Z": {"close": ["2019-02-01", "2019-02-01T21:00Z"], "cpi_print": ["2019-01-20", "2019-01-31T00:00Z"], "quarterly_eps": ["2019-02-01", "2019-03-11T00:00Z"], "short_interest": ["2019-01-15", "2019-01-25T00:00Z"]}, "2019-03-04T15:00Z": {"close": ["2019-03-01", "2019-03-01T21:00Z"], "cpi_print": ["2019-02-12", "2019-02-23T00:00Z"], "quarterly_eps": ["2019-03-01", "2019-04-08T00:00Z"], "short_interest": ["2019-02-04", "2019-02-14T00:00Z"]}, "2019-04-01T15:00Z": {"close": ["2019-03-29", "2019-03-29T21:00Z"], "cpi_print": ["2019-03-14", "2019-03-25T00:00Z"], "quarterly_eps": ["2019-03-27", "2019-05-04T00:00Z"], "short_interest": ["2019-03-04", "2019-03-14T00:00Z"]}, "2019-05-06T15:00Z": {"close": ["2019-05-03", "2019-05-03T21:00Z"], "cpi_print": ["2019-04-22", "2019-05-03T00:00Z"], "quarterly_eps": ["2019-05-03", "2019-06-10T00:00Z"], "short_interest": ["2019-04-17", "2019-04-27T00:00Z"]}, "2019-06-03T15:00Z": {"close": ["2019-05-31", "2019-05-31T21:00Z"], "cpi_print": ["2019-05-16", "2019-05-27T00:00Z"], "quarterly_eps": ["2019-06-02", "2019-07-10T00:00Z"], "short_interest": ["2019-05-11", "2019-05-21T00:00Z"]}, "2019-07-01T15:00Z": {"close": ["2019-06-28", "2019-06-28T21:00Z"], "cpi_print": ["2019-05-31", "2019-06-11T00:00Z"], "quarterly_eps": ["2019-06-28", "2019-08-05T00:00Z"], "short_interest": ["2019-06-02", "2019-06-12T00:00Z"]}, "2019-08-05T15:00Z": {"close": ["2019-08-02", "2019-08-02T21:00Z"], "cpi_print": ["2019-07-20", "2019-07-31T00:00Z"], "quarterly_eps": ["2019-08-04", "2019-09-11T00:00Z"], "short_interest": ["2019-07-24", "2019-08-03T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | ["quarterly_eps"] | exact set | ["quarterly_eps"] | right |
| `violations` | 8 | ±1% or ±0.5 (wider) | 8 | right |
| `max_lead_seconds` | 3.1428e+06 | ±0.1% or ±60 (wider) | 3142800 | right |

## Question 9 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (21 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"period_return": 0.255, "start": "2018-01-01", "symbol": "ATZ9"}, {"period_return": 0.937, "start": "2019-03-02", "symbol": "BCQ1"}, {"period_return": -0.026, "start": "2018-01-01", "symbol": "D6JP"}, {"period_return": 1.037, "start": "2018-01-01", "symbol": "E1TD"}, {"period_return": 1.219, "start": "2021-09-19", "symbol": "FM4"}, {"period_return": 0.125, "start": "2018-01-01", "symbol": "G7C"}, {"period_return": 0.577, "start": "2018-01-01", "symbol": "IC4"}, {"period_return": 0.046, "start": "2018-01-01", "symbol": "IH3"}, {"end": "2019-02-08", "period_return": -0.408, "start": "2018-01-01", "symbol": "J8N"}, {"period_return": 1.195, "start": "2018-01-01", "symbol": "JMJ9"}, {"end": "2022-02-13", "period_return": -0.362, "start": "2018-01-01", "symbol": "JW7"}, {"end": "2022-06-28", "period_return": -0.432, "start": "2018-01-01", "symbol": "K9JC"}, {"period_return": 0.957, "start": "2018-01-01", "symbol": "KQ5"}, {"period_return": 0.669, "start": "2018-01-01", "symbol": "LM1"}, {"end": "2019-10-06", "period_return": -0.57, "start": "2018-01-01", "symbol": "N1X"}, {"period_return": -0.094, "start": "2018-01-01", "symbol": "N9A"}, {"period_return": 0.857, "start": "2021-06-27", "symbol": "NSB7"}, {"period_return": 1.127, "start": "2018-01-01", "symbol": "OP5"}, {"period_return": 0.553, "start": "2018-01-01", "symbol": "P6Z"}, {"end": "2022-11-18", "period_return": -0.574, "start": "2018-01-01", "symbol": "RG6"}, {"period_return": -0.275, "start": "2018-01-01", "symbol": "RX3"}, {"period_return": 1.074, "start": "2018-01-01", "symbol": "T2T"}, {"period_return": 0.239, "start": "2018-01-01", "symbol": "TH9"}, {"period_return": 0.091, "start": "2018-01-01", "symbol": "VPU7"}, {"end": "2021-04-15", "period_return": -0.933, "start": "2018-01-01", "symbol": "WMA9"}, {"period_return": 1.063, "start": "2018-01-01", "symbol": "X4CP"}, {"end": "2019-06-29", "period_return": -0.39, "start": "2018-01-01", "symbol": "XK8A"}, {"period_return": 1.021, "start": "2018-01-01", "symbol": "XLH5"}, {"end": "2022-10-31", "period_return": -0.346, "start": "2018-01-01", "symbol": "YI4Y"}, {"end": "2022-02-02", "period_return": -0.504, "start": "2018-01-01", "symbol": "YM6"}], "study_universe": ["ATZ9", "BCQ1", "D6JP", "E1TD", "FM4", "G7C", "IC4", "IH3", "JMJ9", "KQ5", "LM1", "N9A", "NSB7", "OP5", "P6Z", "RX3", "T2T", "TH9", "VPU7", "X4CP", "XLH5"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["ATZ9", "BCQ1", "D6JP", "E1TD", "FM4", "G7C", "IC4", "IH3", "J8N", "JMJ9", "JW7", "K9JC", "KQ5", "LM1", "N1X", "N9A", "NSB7", "OP5", "P6Z", "RG6", "RX3", "T2T", "TH9", "VPU7", "WMA9", "X4CP", "XK8A", "XLH5", "YI4Y", "YM6"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["ATZ9", "BCQ1", "D6JP", "E1TD", "FM4", "G7C", "IC4", "IH3", "J8N", "JMJ9", "JW7", "K9JC", "KQ5", "LM1", "N1X", "N9A", "NSB7", "OP5", "P6Z", "RG6", "RX3", "T2T", "TH9", "VPU7", "WMA9", "X4CP", "XK8A", "XLH5", "YI4Y", "YM6"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["J8N", "JW7", "K9JC", "N1X", "RG6", "WMA9", "XK8A", "YI4Y", "YM6"] | exact set | ["J8N", "JW7", "K9JC", "N1X", "RG6", "WMA9", "XK8A", "YI4Y", "YM6"] | right |
| `not_members_at_start` | ["BCQ1", "FM4", "NSB7"] | exact set | ["BCQ1", "FM4", "NSB7"] | right |
| `return_bias` | 0.331305 | ±2% or ±0.002 (wider) | 0.3313 | right |

## Question 10 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned 14.8% a year over 349 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 5 lags, from the rule floor(4 (T/100)^(2/9)) with T = 349. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 5.942785905e-05, "momentum": -3.723289296e-06, "size": 3.252118858e-05, "strategy": 8.078847499e-05}, "momentum": {"market": -3.723289296e-06, "momentum": 0.0001104493078, "size": -1.895322676e-06, "strategy": -1.082220131e-05}, "size": {"market": 3.252118858e-05, "momentum": -1.895322676e-06, "size": 4.590767925e-05, "strategy": 6.190147812e-05}, "strategy": {"market": 8.078847499e-05, "momentum": -1.082220131e-05, "size": 6.190147812e-05, "strategy": 0.0001816129907}}, "days": 349, "intercept_newey_west_std_error": 0.0004127334641, "means": {"market": 0.0001189971347, "momentum": -0.0001350716332, "size": -0.0003256446991, "strategy": 0.0005877077364}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 1.01157 | ±2% or ±0.01 (wider) | 1.0116 | right |
| `alpha_annualised` | 0.167628 | ±5% or ±0.005 (wider) | 0.1676 | right |
| `alpha_significant` | false | exact | false | right |

## Question 11 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 4 settings was backtested over 240 days (days 0 to 239). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 20 days ahead. The holdout is days 140 to 179; training uses all the remaining days except the 10 days just before the holdout and the 21 days just after it. Check the split for label leaks: day i's label spans days i to i+20, so a training day within 20 days of a holdout day leaks, and an embargo also bars the next 20 days after that zone (days 200 to 219).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [0.0989, 0.1317, 0.1916, -0.0931]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [-0.1177, 0.0995, 0.0686, 0.0726]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [0.0134, 0.0952, 0.2334, 0.0485]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [-0.0179, 0.1376, 0.0354, -0.0718]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [0.0511, 0.1202, 0.099, -0.0543]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [-0.0611, 0.1101, 0.1707, 0.0369]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [-0.0151, 0.1147, 0.2316, -0.0325]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [0.0135, 0.1162, 0.0411, 0.0101]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [-0.0028, 0.1077, 0.1756, -0.0361]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [-0.0009, 0.1237, 0.0898, 0.0079]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [0.0384, 0.1332, 0.0474, -0.1376]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [-0.04, 0.0967, 0.2321, 0.1187]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [-0.033, 0.1287, 0.1725, -0.1163]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [0.0287, 0.1038, 0.0944, 0.091]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [-0.0576, 0.0982, 0.0792, 0.0034]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [0.0473, 0.1366, 0.1873, -0.0278]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [-0.1318, 0.0906, 0.2172, 0.0288]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [0.1151, 0.1402, 0.0624, -0.0504]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [-0.0862, 0.1167, 0.0742, -0.075]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [0.0784, 0.1139, 0.1901, 0.0573]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 20 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 0.15 | ±5% or ±0.03 (wider) | 0.15 | right |
| `best_setting_holds_up` | true | exact | true | right |
| `label_leaks` | 10 | ±1% or ±0.5 (wider) | 10 | right |
| `split_clean` | false | exact | false | right |

## Question 12 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 9 one-month puts struck at 232 on a stock at 247.24 (IV 0.22) each month. Its record of 12 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.22 to 0.27), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [829.07, 623.29, 879.67, 908.95, 868.05, 776.74, 722.44, 711.91, 987.46, 851.11, 733.54, 863.02], "legs": [{"entry_price": 1.12, "kind": "put", "quantity": -9, "strike": 232, "time_to_expiry": 0.0821917808219178, "vol": 0.22}], "stress_path": [{"days": 1, "underlying_return": -0.0367, "vol_change": 0.074}, {"days": 1, "underlying_return": -0.0452, "vol_change": 0.117}, {"days": 1, "underlying_return": -0.0549, "vol_change": 0.119}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -19374.5 | ±2% or ±5 (wider) | -19374 | right |
| `stress_wipes_out_record` | true | exact | true | right |

## Question 13 (`BT-EX-01`): right

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2022-03-04T15:00Z": {"close": ["2022-03-03", "2022-03-03T21:00Z"], "cpi_print": ["2022-02-08", "2022-02-21T00:00Z"], "quarterly_eps": ["2022-01-13", "2022-02-14T00:00Z"], "short_interest": ["2022-02-13", "2022-02-23T00:00Z"]}, "2022-04-04T15:00Z": {"close": ["2022-04-01", "2022-04-01T21:00Z"], "cpi_print": ["2022-03-17", "2022-03-30T00:00Z"], "quarterly_eps": ["2022-02-11", "2022-03-15T00:00Z"], "short_interest": ["2022-03-08", "2022-03-18T00:00Z"]}, "2022-05-05T15:00Z": {"close": ["2022-05-04", "2022-05-04T21:00Z"], "cpi_print": ["2022-04-12", "2022-04-25T00:00Z"], "quarterly_eps": ["2022-04-01", "2022-05-03T00:00Z"], "short_interest": ["2022-04-13", "2022-04-23T00:00Z"]}, "2022-06-03T15:00Z": {"close": ["2022-06-02", "2022-06-02T21:00Z"], "cpi_print": ["2022-05-07", "2022-05-20T00:00Z"], "quarterly_eps": ["2022-04-13", "2022-05-15T00:00Z"], "short_interest": ["2022-05-06", "2022-05-16T00:00Z"]}, "2022-06-30T15:00Z": {"close": ["2022-06-29", "2022-06-29T21:00Z"], "cpi_print": ["2022-05-30", "2022-06-12T00:00Z"], "quarterly_eps": ["2022-05-20", "2022-06-21T00:00Z"], "short_interest": ["2022-06-15", "2022-06-25T00:00Z"]}, "2022-08-03T15:00Z": {"close": ["2022-08-02", "2022-08-02T21:00Z"], "cpi_print": ["2022-07-07", "2022-07-20T00:00Z"], "quarterly_eps": ["2022-06-30", "2022-08-01T00:00Z"], "short_interest": ["2022-07-04", "2022-07-14T00:00Z"]}, "2022-09-01T15:00Z": {"close": ["2022-08-31", "2022-08-31T21:00Z"], "cpi_print": ["2022-08-09", "2022-08-22T00:00Z"], "quarterly_eps": ["2022-07-12", "2022-08-13T00:00Z"], "short_interest": ["2022-08-10", "2022-08-20T00:00Z"]}}}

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

## Question 14 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (13 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"end": "2020-08-28", "period_return": -0.469, "start": "2018-01-01", "symbol": "AS9"}, {"period_return": 0.835, "start": "2018-01-01", "symbol": "DE4"}, {"period_return": 0.717, "start": "2019-09-15", "symbol": "E4GO"}, {"period_return": -0.176, "start": "2018-01-01", "symbol": "K3ST"}, {"period_return": 0.4, "start": "2018-01-01", "symbol": "K8Y"}, {"period_return": 0.922, "start": "2018-01-01", "symbol": "LBZ3"}, {"period_return": 0.172, "start": "2018-01-01", "symbol": "O4UE"}, {"end": "2020-06-26", "period_return": -0.681, "start": "2018-01-01", "symbol": "OI3"}, {"period_return": 0.502, "start": "2018-01-01", "symbol": "RB5P"}, {"period_return": -0.13, "start": "2018-01-01", "symbol": "SIJ4"}, {"period_return": -0.18, "start": "2018-01-01", "symbol": "SPL6"}, {"period_return": 1.11, "start": "2018-01-01", "symbol": "ST3Z"}, {"period_return": 0.511, "start": "2018-01-01", "symbol": "TG9R"}, {"period_return": 0.376, "start": "2018-01-01", "symbol": "V5Y"}, {"period_return": 0.26, "start": "2018-01-01", "symbol": "W6L"}, {"end": "2021-05-04", "period_return": -0.852, "start": "2018-01-01", "symbol": "YR1"}], "study_universe": ["DE4", "E4GO", "K3ST", "K8Y", "LBZ3", "O4UE", "RB5P", "SIJ4", "SPL6", "ST3Z", "TG9R", "V5Y", "W6L"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["AS9", "DE4", "E4GO", "K3ST", "K8Y", "LBZ3", "O4UE", "OI3", "RB5P", "SIJ4", "SPL6", "ST3Z", "TG9R", "V5Y", "W6L", "YR1"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["AS9", "DE4", "E4GO", "K3ST", "K8Y", "LBZ3", "O4UE", "OI3", "RB5P", "SIJ4", "SPL6", "ST3Z", "TG9R", "V5Y", "W6L", "YR1"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["AS9", "OI3", "YR1"] | exact set | ["AS9", "OI3", "YR1"] | right |
| `not_members_at_start` | ["E4GO"] | exact set | ["E4GO"] | right |
| `return_bias` | 0.201841 | ±2% or ±0.002 (wider) | 0.2018 | right |

## Question 15 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned 1.4% a year over 357 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 5 lags, from the rule floor(4 (T/100)^(2/9)) with T = 357. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 9.344445641e-05, "momentum": -2.739817786e-06, "size": 3.505288187e-05, "strategy": 7.529966892e-05}, "momentum": {"market": -2.739817786e-06, "momentum": 0.0001209078331, "size": -5.78395149e-06, "strategy": -4.274405278e-05}, "size": {"market": 3.505288187e-05, "momentum": -5.78395149e-06, "size": 7.660289635e-05, "strategy": 4.719636365e-05}, "strategy": {"market": 7.529966892e-05, "momentum": -4.274405278e-05, "size": 4.719636365e-05, "strategy": 0.0001286115164}}, "days": 357, "intercept_newey_west_std_error": 0.0003952120668, "means": {"market": 0.0001041736695, "momentum": -0.0003640056022, "size": -0.0001252661064, "strategy": 5.588235294e-05}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 0.693406 | ±2% or ±0.01 (wider) | 0.6934 | right |
| `alpha_annualised` | -0.0252455 | ±5% or ±0.005 (wider) | -0.02525 | right |
| `alpha_significant` | false | exact | false | right |

## Question 16 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 4 settings was backtested over 300 days (days 0 to 299). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 10 days ahead. The holdout is days 192 to 266; training uses all the remaining days except the 0 days just before the holdout and the 0 days just after it. Check the split for label leaks: day i's label spans days i to i+10, so a training day within 10 days of a holdout day leaks, and an embargo also bars the next 10 days after that zone (days 277 to 286).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [-0.0723, -0.0673, 0.0672, 0.0431]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [0.0933, -0.0777, -0.0753, -0.012]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [0.0275, -0.0713, 0.0475, 0.0139]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [0.001, -0.0742, -0.0621, 0.0181]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [-0.0377, -0.0425, -0.0037, 0.05]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [0.077, -0.1022, -0.0099, -0.0167]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [-0.0902, 0.0026, 0.0274, 0.0816]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [0.1213, -0.1536, -0.0457, -0.0474]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [0.0503, -0.1471, 0.0164, 0.0144]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [-0.0129, -0.0028, -0.0275, 0.0179]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [-0.0275, -0.1195, -0.0383, 0.0482]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [0.0512, -0.0319, 0.0215, -0.0195]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [-0.0901, -0.0682, -0.0033, 0.0778]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [0.0919, -0.077, -0.0102, -0.0525]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [0.0704, -0.1199, -0.0531, 0.0198]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [-0.0425, -0.0254, 0.0389, 0.0116]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [0.0231, -0.0721, -0.019, 0.049]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [0.0073, -0.0734, 0.0066, -0.0218]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [-0.0483, -0.0439, -0.0685, 0.0856]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [0.076, -0.102, 0.061, -0.0559]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 10 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 0.9 | ±5% or ±0.03 (wider) | 0.9 | right |
| `best_setting_holds_up` | false | exact | false | right |
| `label_leaks` | 20 | ±1% or ±0.5 (wider) | 20 | right |
| `split_clean` | false | exact | false | right |
