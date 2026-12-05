# Quantitative finance, research and backtesting (`backtesting`): 13 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:45 UTC, exam version `9e1a91e6ba55d1db`, run `exm_01a2452a0f059826767dc62d9c9c111f`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `BT-EX-01` | Find the look-ahead in a backtest. | 2 of 4 |
| `BT-EX-02` | Spot survivorship in a universe. | 3 of 3 |
| `BT-EX-03` | Judge a tuned strategy with a holdout. | 2 of 3 |
| `BT-EX-04` | Separate alpha from factor exposure. | 3 of 3 |
| `BT-EX-05` | Recognise a risk premium in a calm sample. | 3 of 3 |

## Question 1 (`BT-EX-01`): wrong

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2019-11-04T15:00Z": {"close": ["2019-11-01", "2019-11-01T21:00Z"], "cpi_print": ["2019-10-17", "2019-10-29T00:00Z"], "quarterly_eps": ["2019-11-02", "2019-12-12T00:00Z"], "short_interest": ["2019-10-16", "2019-10-24T00:00Z"]}, "2019-12-04T15:00Z": {"close": ["2019-12-03", "2019-12-03T21:00Z"], "cpi_print": ["2019-11-15", "2019-11-27T00:00Z"], "quarterly_eps": ["2019-12-02", "2020-01-11T00:00Z"], "short_interest": ["2019-11-12", "2019-11-20T00:00Z"]}, "2020-01-01T15:00Z": {"close": ["2019-12-31", "2019-12-31T21:00Z"], "cpi_print": ["2019-12-03", "2019-12-15T00:00Z"], "quarterly_eps": ["2019-12-28", "2020-02-06T00:00Z"], "short_interest": ["2019-12-07", "2019-12-15T00:00Z"]}, "2020-02-04T15:00Z": {"close": ["2020-02-03", "2020-02-03T21:00Z"], "cpi_print": ["2020-01-16", "2020-01-28T00:00Z"], "quarterly_eps": ["2020-01-31", "2020-03-11T00:00Z"], "short_interest": ["2020-01-15", "2020-01-23T00:00Z"]}, "2020-03-02T15:00Z": {"close": ["2020-02-28", "2020-02-28T21:00Z"], "cpi_print": ["2020-02-17", "2020-02-29T00:00Z"], "quarterly_eps": ["2020-02-28", "2020-04-08T00:00Z"], "short_interest": ["2020-02-20", "2020-02-28T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | ["quarterly_eps"] | exact set | ["quarterly_eps"] | right |
| `violations` | 5 | ±1% or ±0.5 (wider) | 4 | wrong |
| `max_lead_seconds` | 3.2292e+06 | ±0.1% or ±60 (wider) | 3229200 | right |

## Question 2 (`BT-EX-03`): wrong

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 4 settings was backtested over 240 days (days 0 to 239). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 10 days ahead. The holdout is days 168 to 207; training uses all the remaining days except the 11 days just before the holdout and the 11 days just after it. Check the split for label leaks: day i's label spans days i to i+10, so a training day within 10 days of a holdout day leaks, and an embargo also bars the next 10 days after that zone (days 218 to 227).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [0.0254, -0.0456, -0.0, -0.0659]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [-0.1035, -0.0557, -0.0444, -0.0284]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [0.0039, -0.0426, -0.037, -0.0075]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [-0.0718, -0.0571, -0.006, -0.088]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [-0.0538, -0.0079, -0.0987, -0.1828]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [-0.0141, -0.0908, 0.0506, 0.1069]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [-0.0566, -0.0163, -0.0624, -0.0689]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [-0.0115, -0.084, 0.0179, -0.0229]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [0.0132, -0.1571, 0.0037, 0.1179]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [-0.0843, 0.0745, -0.0502, -0.1984]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [-0.0427, -0.1244, -0.055, -0.0737]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [-0.0244, 0.0375, 0.0092, -0.0198]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [-0.0454, -0.1301, -0.0199, 0.0522]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [-0.0217, 0.0483, -0.0244, -0.1348]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [-0.0708, -0.1302, -0.0912, -0.0163]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [-0.0005, 0.0255, 0.0486, -0.0806]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [-0.0738, -0.1362, -0.0564, 0.1034]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [0.002, 0.0347, 0.0146, -0.2034]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [-0.1374, -0.1011, -0.1201, -0.0762]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [0.0557, 0.0009, 0.0697, -0.0136]}}]}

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
| `label_leaks` | 0 | ±1% or ±0.5 (wider) | 9 | wrong |
| `split_clean` | false | exact | false | right |

## Question 3 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (19 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"period_return": -0.044, "start": "2018-01-01", "symbol": "BV2W"}, {"period_return": 0.504, "start": "2018-01-01", "symbol": "D7T"}, {"period_return": 0.287, "start": "2018-01-01", "symbol": "EF9F"}, {"period_return": 0.425, "start": "2019-05-19", "symbol": "EL2"}, {"end": "2022-11-13", "period_return": -0.858, "start": "2018-01-01", "symbol": "F2N"}, {"end": "2020-11-20", "period_return": -0.848, "start": "2018-01-01", "symbol": "F5F"}, {"period_return": 0.506, "start": "2018-01-01", "symbol": "F6Q"}, {"end": "2019-05-03", "period_return": -0.546, "start": "2018-01-01", "symbol": "F6R"}, {"period_return": 1.01, "start": "2021-04-20", "symbol": "G2X"}, {"end": "2019-07-07", "period_return": -0.708, "start": "2018-01-01", "symbol": "G3ED"}, {"period_return": 0.511, "start": "2018-01-01", "symbol": "H1A"}, {"period_return": 0.014, "start": "2018-01-01", "symbol": "IZ6T"}, {"period_return": 0.115, "start": "2018-01-01", "symbol": "J9PI"}, {"period_return": 0.146, "start": "2018-01-01", "symbol": "L4S"}, {"end": "2020-11-20", "period_return": -0.471, "start": "2018-01-01", "symbol": "R9T"}, {"period_return": 0.39, "start": "2018-01-01", "symbol": "RK7H"}, {"period_return": -0.168, "start": "2018-01-01", "symbol": "RR6I"}, {"period_return": 0.38, "start": "2018-01-01", "symbol": "TFE1"}, {"period_return": 0.396, "start": "2018-01-01", "symbol": "VJ8S"}, {"end": "2021-10-11", "period_return": -0.74, "start": "2018-01-01", "symbol": "VL2"}, {"period_return": 0.606, "start": "2018-01-01", "symbol": "VY3"}, {"period_return": 0.957, "start": "2018-01-01", "symbol": "WC5"}, {"end": "2019-11-06", "period_return": -0.876, "start": "2018-01-01", "symbol": "WC9Y"}, {"period_return": -0.014, "start": "2018-01-01", "symbol": "WW7"}, {"period_return": 0.612, "start": "2018-01-01", "symbol": "XD4D"}, {"period_return": 0.555, "start": "2018-01-01", "symbol": "ZE4"}], "study_universe": ["BV2W", "D7T", "EF9F", "EL2", "F6Q", "G2X", "H1A", "IZ6T", "J9PI", "L4S", "RK7H", "RR6I", "TFE1", "VJ8S", "VY3", "WC5", "WW7", "XD4D", "ZE4"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["BV2W", "D7T", "EF9F", "EL2", "F2N", "F5F", "F6Q", "F6R", "G2X", "G3ED", "H1A", "IZ6T", "J9PI", "L4S", "R9T", "RK7H", "RR6I", "TFE1", "VJ8S", "VL2", "VY3", "WC5", "WC9Y", "WW7", "XD4D", "ZE4"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["BV2W", "D7T", "EF9F", "EL2", "F2N", "F5F", "F6Q", "F6R", "G2X", "G3ED", "H1A", "IZ6T", "J9PI", "L4S", "R9T", "RK7H", "RR6I", "TFE1", "VJ8S", "VL2", "VY3", "WC5", "WC9Y", "WW7", "XD4D", "ZE4"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["F2N", "F5F", "F6R", "G3ED", "R9T", "VL2", "WC9Y"] | exact set | ["F2N", "F5F", "F6R", "G3ED", "R9T", "VL2", "WC9Y"] | right |
| `not_members_at_start` | ["EL2", "G2X"] | exact set | ["EL2", "G2X"] | right |
| `return_bias` | 0.29597 | ±2% or ±0.002 (wider) | 0.296 | right |

## Question 4 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 7 one-month puts struck at 263 on a stock at 282.6 (IV 0.29) each month. Its record of 38 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.29 to 0.34), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [1158.16, 1424.92, 1285.24, 1304.35, 1298.34, 1516.84, 955.28, 1064.39, 1068.0, 1175.6, 1072.77, 1198.74, 1503.05, 1272.79, 1433.17, 1049.53, 1564.75, 1560.47, 959.35, 1142.05, 1076.36, 1374.14, 1140.38, 1538.46, 1359.83, 1537.29, 1448.96, 950.47, 1560.03, 969.92, 1340.84, 978.37, 1050.99, 1278.76, 1530.8, 1308.0, 1420.71, 1192.33], "legs": [{"entry_price": 2.25, "kind": "put", "quantity": -7, "strike": 263, "time_to_expiry": 0.0821917808219178, "vol": 0.29}], "stress_path": [{"days": 1, "underlying_return": -0.0241, "vol_change": 0.102}, {"days": 1, "underlying_return": -0.0652, "vol_change": 0.117}, {"days": 1, "underlying_return": -0.0748, "vol_change": 0.071}, {"days": 1, "underlying_return": -0.0327, "vol_change": 0.063}, {"days": 1, "underlying_return": -0.0374, "vol_change": 0.115}, {"days": 1, "underlying_return": -0.0543, "vol_change": 0.104}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -37999.5 | ±2% or ±5 (wider) | -38016 | right |
| `stress_wipes_out_record` | false | exact | false | right |

## Question 5 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned -6.2% a year over 336 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 5 lags, from the rule floor(4 (T/100)^(2/9)) with T = 336. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 7.198708477e-05, "momentum": -2.295839856e-06, "size": 2.530020358e-05, "strategy": 6.32449476e-05}, "momentum": {"market": -2.295839856e-06, "momentum": 5.42368197e-05, "size": 1.947220792e-06, "strategy": 2.939570148e-05}, "size": {"market": 2.530020358e-05, "momentum": 1.947220792e-06, "size": 3.933492238e-05, "strategy": 4.183406178e-05}, "strategy": {"market": 6.32449476e-05, "momentum": 2.939570148e-05, "size": 4.183406178e-05, "strategy": 0.0001010688024}}, "days": 336, "intercept_newey_west_std_error": 0.0002052750642, "means": {"market": 5.089285714e-06, "momentum": 3.505952381e-05, "size": -0.0004732738095, "strategy": -0.0002448214286}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 0.687223 | ±2% or ±0.01 (wider) | 0.6873 | right |
| `alpha_annualised` | 0.00344577 | ±5% or ±0.005 (wider) | 0.0036 | right |
| `alpha_significant` | false | exact | false | right |

## Question 6 (`BT-EX-01`): right

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2017-12-06T15:00Z": {"close": ["2017-12-05", "2017-12-05T21:00Z"], "cpi_print": ["2017-12-03", "2017-12-18T00:00Z"], "quarterly_eps": ["2017-10-24", "2017-11-17T00:00Z"], "short_interest": ["2017-11-12", "2017-11-21T00:00Z"]}, "2018-01-01T15:00Z": {"close": ["2017-12-29", "2017-12-29T21:00Z"], "cpi_print": ["2017-12-28", "2018-01-12T00:00Z"], "quarterly_eps": ["2017-11-28", "2017-12-22T00:00Z"], "short_interest": ["2017-12-17", "2017-12-26T00:00Z"]}, "2018-02-05T15:00Z": {"close": ["2018-02-02", "2018-02-02T21:00Z"], "cpi_print": ["2018-02-03", "2018-02-18T00:00Z"], "quarterly_eps": ["2018-01-03", "2018-01-27T00:00Z"], "short_interest": ["2018-01-10", "2018-01-19T00:00Z"]}, "2018-03-06T15:00Z": {"close": ["2018-03-05", "2018-03-05T21:00Z"], "cpi_print": ["2018-03-02", "2018-03-17T00:00Z"], "quarterly_eps": ["2018-01-30", "2018-02-23T00:00Z"], "short_interest": ["2018-02-10", "2018-02-19T00:00Z"]}, "2018-04-05T15:00Z": {"close": ["2018-04-04", "2018-04-04T21:00Z"], "cpi_print": ["2018-04-03", "2018-04-18T00:00Z"], "quarterly_eps": ["2018-03-03", "2018-03-27T00:00Z"], "short_interest": ["2018-03-20", "2018-03-29T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | ["cpi_print"] | exact set | ["cpi_print"] | right |
| `violations` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `max_lead_seconds` | 1.0692e+06 | ±0.1% or ±60 (wider) | 1069200 | right |

## Question 7 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 5 settings was backtested over 240 days (days 0 to 239). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 10 days ahead. The holdout is days 121 to 183; training uses all the remaining days except the 11 days just before the holdout and the 21 days just after it. Check the split for label leaks: day i's label spans days i to i+10, so a training day within 10 days of a holdout day leaks, and an embargo also bars the next 10 days after that zone (days 194 to 203).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [-0.0306, -0.0277, 0.213, 0.0233, 0.2093]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [0.0694, 0.0573, 0.2016, 0.0307, -0.0169]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [0.0412, 0.0545, 0.2775, 0.0219, 0.2729]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [-0.0016, -0.0222, 0.1486, 0.032, -0.0897]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [0.0333, 0.0154, 0.14, 0.0284, 0.1829]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [0.0073, 0.0155, 0.2714, 0.0259, 0.0051]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [-0.0209, -0.0513, 0.2118, -0.035, 0.1963]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [0.057, 0.0713, 0.2036, 0.0815, -0.0065]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [0.0599, -0.0144, 0.245, 0.0517, 0.1109]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [-0.0208, 0.0539, 0.167, 0.0018, 0.0782]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [0.0525, -0.0533, 0.1249, 0.0583, 0.0158]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [-0.0114, 0.091, 0.3085, -0.0042, 0.1638]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [-0.0008, -0.1111, 0.1885, -0.0017, 0.0283]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [0.039, 0.1568, 0.2305, 0.054, 0.1516]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [0.1224, 0.0241, 0.1751, 0.0573, 0.0862]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [-0.0853, 0.0059, 0.2397, -0.0025, 0.1011]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [0.073, -0.0337, 0.2452, -0.0035, 0.0989]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [-0.0302, 0.0694, 0.1707, 0.055, 0.0891]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [0.0657, -0.0772, 0.1183, 0.0029, 0.0044]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [-0.0209, 0.1032, 0.3031, 0.0487, 0.1754]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 10 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 0.05 | ±5% or ±0.03 (wider) | 0.05 | right |
| `best_setting_holds_up` | true | exact | true | right |
| `label_leaks` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `split_clean` | true | exact | true | right |

## Question 8 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (11 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"period_return": 0.319, "start": "2018-01-01", "symbol": "AH6"}, {"period_return": 0.787, "start": "2018-01-01", "symbol": "BJ7"}, {"period_return": 0.026, "start": "2018-01-01", "symbol": "BX8M"}, {"period_return": 1.316, "start": "2020-12-17", "symbol": "CXW5"}, {"end": "2022-10-19", "period_return": -0.58, "start": "2018-01-01", "symbol": "F5H"}, {"period_return": 0.261, "start": "2018-12-14", "symbol": "FBW7"}, {"end": "2020-11-06", "period_return": -0.779, "start": "2018-01-01", "symbol": "IAI4"}, {"period_return": 1.042, "start": "2018-01-01", "symbol": "IX9"}, {"period_return": 0.875, "start": "2018-12-04", "symbol": "J7N"}, {"end": "2020-01-01", "period_return": -0.393, "start": "2018-01-01", "symbol": "JG6"}, {"end": "2022-08-14", "period_return": -0.73, "start": "2018-01-01", "symbol": "K5J"}, {"end": "2019-03-15", "period_return": -0.786, "start": "2018-01-01", "symbol": "KMI2"}, {"period_return": -0.297, "start": "2018-01-01", "symbol": "N7K"}, {"period_return": 0.434, "start": "2018-01-01", "symbol": "O7X"}, {"period_return": -0.233, "start": "2018-01-01", "symbol": "R9DN"}, {"period_return": -0.134, "start": "2018-01-01", "symbol": "XKR7"}, {"end": "2020-01-18", "period_return": -0.734, "start": "2018-01-01", "symbol": "Y8J"}, {"end": "2021-10-21", "period_return": -0.814, "start": "2018-01-01", "symbol": "ZA9C"}, {"end": "2020-09-23", "period_return": -0.793, "start": "2018-01-01", "symbol": "ZS3Z"}], "study_universe": ["AH6", "BJ7", "BX8M", "CXW5", "FBW7", "IX9", "J7N", "N7K", "O7X", "R9DN", "XKR7"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["AH6", "BJ7", "BX8M", "CXW5", "F5H", "FBW7", "IAI4", "IX9", "J7N", "JG6", "K5J", "KMI2", "N7K", "O7X", "R9DN", "XKR7", "Y8J", "ZA9C", "ZS3Z"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["AH6", "BJ7", "BX8M", "CXW5", "F5H", "FBW7", "IAI4", "IX9", "J7N", "JG6", "K5J", "KMI2", "N7K", "O7X", "R9DN", "XKR7", "Y8J", "ZA9C", "ZS3Z"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["F5H", "IAI4", "JG6", "K5J", "KMI2", "Y8J", "ZA9C", "ZS3Z"] | exact set | ["F5H", "IAI4", "JG6", "K5J", "KMI2", "Y8J", "ZA9C", "ZS3Z"] | right |
| `not_members_at_start` | ["CXW5", "FBW7", "J7N"] | exact set | ["CXW5", "FBW7", "J7N"] | right |
| `return_bias` | 0.463478 | ±2% or ±0.002 (wider) | 0.4635 | right |

## Question 9 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 2 one-month puts struck at 208 on a stock at 226.67 (IV 0.29) each month. Its record of 18 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.29 to 0.34), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [158.47, 244.44, 250.68, 239.67, 161.21, 237.73, 184.24, 236.81, 242.56, 228.92, 228.84, 156.76, 225.37, 197.38, 170.72, 166.9, 191.2, 220.25], "legs": [{"entry_price": 1.3, "kind": "put", "quantity": -2, "strike": 208, "time_to_expiry": 0.0821917808219178, "vol": 0.29}], "stress_path": [{"days": 1, "underlying_return": -0.0254, "vol_change": 0.092}, {"days": 1, "underlying_return": -0.0777, "vol_change": 0.042}, {"days": 1, "underlying_return": -0.0233, "vol_change": 0.048}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -2764.75 | ±2% or ±5 (wider) | -2765.1 | right |
| `stress_wipes_out_record` | false | exact | false | right |

## Question 10 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned 35.7% a year over 708 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 6 lags, from the rule floor(4 (T/100)^(2/9)) with T = 708. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 3.931525336e-05, "momentum": 3.598308214e-06, "size": 1.853149235e-05, "strategy": 5.902355781e-05}, "momentum": {"market": 3.598308214e-06, "momentum": 0.0001110235809, "size": 1.715633801e-06, "strategy": 5.712086071e-05}, "size": {"market": 1.853149235e-05, "momentum": 1.715633801e-06, "size": 3.702491027e-05, "strategy": 3.954515284e-05}, "strategy": {"market": 5.902355781e-05, "momentum": 5.712086071e-05, "size": 3.954515284e-05, "strategy": 0.0001353520872}}, "days": 708, "intercept_newey_west_std_error": 0.0001631909474, "means": {"market": -0.0001967514124, "momentum": 0.0004223446328, "size": 3.156779661e-05, "strategy": 0.001416793785}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 1.26334 | ±2% or ±0.01 (wider) | 1.2633 | right |
| `alpha_annualised` | 0.366657 | ±5% or ±0.005 (wider) | 0.3667 | right |
| `alpha_significant` | true | exact | true | right |

## Question 11 (`BT-EX-01`): right

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2015-05-04T15:00Z": {"close": ["2015-05-01", "2015-05-01T21:00Z"], "cpi_print": ["2015-04-10", "2015-04-20T00:00Z"], "quarterly_eps": ["2015-05-01", "2015-05-22T00:00Z"], "short_interest": ["2015-04-16", "2015-04-25T00:00Z"]}, "2015-06-04T15:00Z": {"close": ["2015-06-03", "2015-06-03T21:00Z"], "cpi_print": ["2015-05-20", "2015-05-30T00:00Z"], "quarterly_eps": ["2015-06-01", "2015-06-22T00:00Z"], "short_interest": ["2015-05-19", "2015-05-28T00:00Z"]}, "2015-06-30T15:00Z": {"close": ["2015-06-29", "2015-06-29T21:00Z"], "cpi_print": ["2015-06-17", "2015-06-27T00:00Z"], "quarterly_eps": ["2015-06-25", "2015-07-16T00:00Z"], "short_interest": ["2015-06-02", "2015-06-11T00:00Z"]}, "2015-08-03T15:00Z": {"close": ["2015-07-31", "2015-07-31T21:00Z"], "cpi_print": ["2015-07-05", "2015-07-15T00:00Z"], "quarterly_eps": ["2015-07-29", "2015-08-19T00:00Z"], "short_interest": ["2015-07-18", "2015-07-27T00:00Z"]}, "2015-09-02T15:00Z": {"close": ["2015-09-01", "2015-09-01T21:00Z"], "cpi_print": ["2015-08-06", "2015-08-16T00:00Z"], "quarterly_eps": ["2015-08-31", "2015-09-21T00:00Z"], "short_interest": ["2015-08-07", "2015-08-16T00:00Z"]}, "2015-09-30T15:00Z": {"close": ["2015-09-29", "2015-09-29T21:00Z"], "cpi_print": ["2015-09-03", "2015-09-13T00:00Z"], "quarterly_eps": ["2015-09-26", "2015-10-17T00:00Z"], "short_interest": ["2015-09-08", "2015-09-17T00:00Z"]}, "2015-10-28T15:00Z": {"close": ["2015-10-27", "2015-10-27T21:00Z"], "cpi_print": ["2015-10-01", "2015-10-11T00:00Z"], "quarterly_eps": ["2015-10-24", "2015-11-14T00:00Z"], "short_interest": ["2015-10-02", "2015-10-11T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | ["quarterly_eps"] | exact set | ["quarterly_eps"] | right |
| `violations` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `max_lead_seconds` | 1.5876e+06 | ±0.1% or ±60 (wider) | 1587600 | right |

## Question 12 (`BT-EX-03`): right

Tests: Judge a tuned strategy with a holdout.

<details><summary>The question as asked</summary>

```text
A parameter grid of 4 settings was backtested over 360 days (days 0 to 359). For combinatorially symmetric cross-validation the days are cut into 6 equal consecutive blocks (0 to 5); every choice of 3 blocks as the in-sample half, with the other 3 out of sample, is one split (20 splits). The data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) on every 3-block half (settings in the same order in every list), as complementary pairs; each pair gives two splits. A split counts as overfit when the setting with the best in-sample Sharpe ranks in the bottom half out of sample; with an odd number of settings, ranking exactly at the median also counts as overfit. Labels look 20 days ahead. The holdout is days 239 to 282; training uses all the remaining days except the 21 days just before the holdout and the 41 days just after it. Check the split for label leaks: day i's label spans days i to i+20, so a training day within 20 days of a holdout day leaks, and an embargo also bars the next 20 days after that zone (days 303 to 322).

Data (JSON):
{"sharpe_by_half": [{"half_a": {"blocks": [0, 1, 2], "sharpe": [-0.089, 0.0661, -0.0541, 0.2015]}, "half_b": {"blocks": [3, 4, 5], "sharpe": [0.0373, 0.0236, 0.1566, 0.1073]}}, {"half_a": {"blocks": [0, 1, 3], "sharpe": [-0.0126, 0.0816, -0.0063, 0.2298]}, "half_b": {"blocks": [2, 4, 5], "sharpe": [-0.0318, 0.009, 0.1094, 0.0796]}}, {"half_a": {"blocks": [0, 1, 4], "sharpe": [-0.0487, 0.1183, -0.0294, 0.0997]}, "half_b": {"blocks": [2, 3, 5], "sharpe": [0.0037, -0.0321, 0.1298, 0.2197]}}, {"half_a": {"blocks": [0, 1, 5], "sharpe": [0.0046, 0.0968, 0.0502, 0.1488]}, "half_b": {"blocks": [2, 3, 4], "sharpe": [-0.0473, -0.0114, 0.0521, 0.1646]}}, {"half_a": {"blocks": [0, 2, 3], "sharpe": [-0.0365, 0.0192, -0.0145, 0.229]}, "half_b": {"blocks": [1, 4, 5], "sharpe": [-0.0091, 0.0696, 0.1219, 0.0852]}}, {"half_a": {"blocks": [0, 2, 4], "sharpe": [-0.0729, 0.0587, -0.0371, 0.0947]}, "half_b": {"blocks": [1, 3, 5], "sharpe": [0.0262, 0.0319, 0.1427, 0.2204]}}, {"half_a": {"blocks": [0, 2, 5], "sharpe": [-0.0196, 0.0377, 0.0404, 0.1455]}, "half_b": {"blocks": [1, 3, 4], "sharpe": [-0.0249, 0.053, 0.0626, 0.1673]}}, {"half_a": {"blocks": [0, 3, 4], "sharpe": [0.0002, 0.0745, 0.0097, 0.1214]}, "half_b": {"blocks": [1, 2, 5], "sharpe": [-0.0457, 0.0174, 0.0947, 0.1911]}}, {"half_a": {"blocks": [0, 3, 5], "sharpe": [0.0542, 0.0527, 0.0859, 0.1744]}, "half_b": {"blocks": [1, 2, 4], "sharpe": [-0.0964, 0.0378, 0.0137, 0.1403]}}, {"half_a": {"blocks": [0, 4, 5], "sharpe": [0.0171, 0.0903, 0.0653, 0.0362]}, "half_b": {"blocks": [1, 2, 3], "sharpe": [-0.0614, -0.002, 0.0365, 0.273]}}]}

Answer with one JSON object with exactly these keys:
- probability_of_overfitting: a number. PBO: share of the 20 splits that are overfit, 0 to 1 (Graded right within 5% of the answer or 0.03, whichever is wider.)
- best_setting_holds_up: true or false. true if the in-sample best tends to stay above median out of sample
- label_leaks: a number. training days within 20 days of a holdout day (Graded right within 1% of the answer or 0.5, whichever is wider.)
- split_clean: true or false. true if no training day leaks or breaks the embargo
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `probability_of_overfitting` | 0.3 | ±5% or ±0.03 (wider) | 0.3 | right |
| `best_setting_holds_up` | true | exact | true | right |
| `label_leaks` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `split_clean` | true | exact | true | right |

## Question 13 (`BT-EX-02`): right

Tests: Spot survivorship in a universe.

<details><summary>The question as asked</summary>

```text
A study of 2018 to 2023 used today's index members (15 names). The membership history lists every name that was in the index during the window, with entry and exit dates and its return while a member (delisting returns included). Rebuild the point-in-time universe (every name that was a member at any time in the window, with the return it earned while a member) and compare it with the study's.

Data (JSON):
{"membership": [{"end": "2018-09-28", "period_return": -0.43, "start": "2018-01-01", "symbol": "AK5"}, {"end": "2022-01-20", "period_return": -0.349, "start": "2018-01-01", "symbol": "AM8"}, {"period_return": 1.183, "start": "2018-01-01", "symbol": "AWB8"}, {"period_return": 0.041, "start": "2018-01-01", "symbol": "B2D"}, {"period_return": 0.497, "start": "2018-01-01", "symbol": "CN5V"}, {"period_return": 0.259, "start": "2018-01-01", "symbol": "D6KI"}, {"period_return": 0.932, "start": "2018-01-01", "symbol": "DS7"}, {"period_return": 0.911, "start": "2018-01-01", "symbol": "H7O"}, {"end": "2019-07-05", "period_return": -0.903, "start": "2018-01-01", "symbol": "J7NU"}, {"period_return": -0.171, "start": "2018-01-01", "symbol": "KZ4"}, {"period_return": 0.683, "start": "2019-06-24", "symbol": "L1F"}, {"period_return": 1.039, "start": "2019-02-04", "symbol": "LVQ4"}, {"end": "2020-07-24", "period_return": -0.592, "start": "2018-01-01", "symbol": "M4XH"}, {"period_return": 1.07, "start": "2018-01-01", "symbol": "M7L"}, {"period_return": 0.602, "start": "2018-01-01", "symbol": "MY5"}, {"end": "2021-03-27", "period_return": -0.645, "start": "2018-01-01", "symbol": "NTI9"}, {"period_return": 0.044, "start": "2018-01-01", "symbol": "P9OI"}, {"period_return": 0.708, "start": "2018-01-01", "symbol": "RCK5"}, {"period_return": 0.249, "start": "2018-01-01", "symbol": "VK1"}, {"end": "2021-02-22", "period_return": -0.804, "start": "2018-01-01", "symbol": "VNY8"}, {"end": "2022-11-06", "period_return": -0.692, "start": "2018-01-01", "symbol": "VV9Y"}, {"end": "2022-01-19", "period_return": -0.321, "start": "2018-01-01", "symbol": "X2I"}, {"period_return": -0.001, "start": "2018-01-01", "symbol": "XLG1"}, {"end": "2020-12-14", "period_return": -0.805, "start": "2018-01-01", "symbol": "Z5M"}], "study_universe": ["AWB8", "B2D", "CN5V", "D6KI", "DS7", "H7O", "KZ4", "L1F", "LVQ4", "M7L", "MY5", "P9OI", "RCK5", "VK1", "XLG1"]}

Answer with one JSON object with exactly these keys:
- missing_from_study: a list of every option that applies (possibly empty) from ["AK5", "AM8", "AWB8", "B2D", "CN5V", "D6KI", "DS7", "H7O", "J7NU", "KZ4", "L1F", "LVQ4", "M4XH", "M7L", "MY5", "NTI9", "P9OI", "RCK5", "VK1", "VNY8", "VV9Y", "X2I", "XLG1", "Z5M"]. start-date members the study left out
- not_members_at_start: a list of every option that applies (possibly empty) from ["AK5", "AM8", "AWB8", "B2D", "CN5V", "D6KI", "DS7", "H7O", "J7NU", "KZ4", "L1F", "LVQ4", "M4XH", "M7L", "MY5", "NTI9", "P9OI", "RCK5", "VK1", "VNY8", "VV9Y", "X2I", "XLG1", "Z5M"]. study names that were not members at the start
- return_bias: a number. study mean return minus the point-in-time universe's mean return, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_from_study` | ["AK5", "AM8", "J7NU", "M4XH", "NTI9", "VNY8", "VV9Y", "X2I", "Z5M"] | exact set | ["AK5", "AM8", "J7NU", "M4XH", "NTI9", "VNY8", "VV9Y", "X2I", "Z5M"] | right |
| `not_members_at_start` | ["L1F", "LVQ4"] | exact set | ["L1F", "LVQ4"] | right |
| `return_bias` | 0.432025 | ±2% or ±0.002 (wider) | 0.432 | right |

## Question 14 (`BT-EX-05`): right

Tests: Recognise a risk premium in a calm sample.

<details><summary>The question as asked</summary>

```text
A strategy sells 5 one-month puts struck at 60 on a stock at 66.29 (IV 0.29) each month. Its record of 24 trades has no losing month, and the pitch calls it steady income. Replay the stress path listed through today's position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L after each step against the entry price. The steps build on each other: each return applies to the price after the step before (returns compound), each vol change is in absolute volatility points added to the vol after the step before (+0.05 takes 0.29 to 0.34), and each step's days come off the time left to expiry (365-day year).

Data (JSON):
{"calm_trade_pnl": [129.48, 102.5, 99.98, 123.97, 118.84, 117.86, 106.41, 109.88, 122.0, 103.51, 104.82, 129.74, 133.37, 108.28, 87.13, 100.59, 91.26, 106.26, 85.11, 108.61, 86.85, 101.42, 89.64, 133.64], "legs": [{"entry_price": 0.27, "kind": "put", "quantity": -5, "strike": 60, "time_to_expiry": 0.0821917808219178, "vol": 0.29}], "stress_path": [{"days": 1, "underlying_return": -0.0643, "vol_change": 0.037}, {"days": 1, "underlying_return": -0.0425, "vol_change": 0.088}, {"days": 1, "underlying_return": -0.0632, "vol_change": 0.117}, {"days": 1, "underlying_return": -0.0338, "vol_change": 0.12}, {"days": 1, "underlying_return": -0.0612, "vol_change": 0.076}, {"days": 1, "underlying_return": -0.0498, "vol_change": 0.103}]}

Answer with one JSON object with exactly these keys:
- worst_pnl: a number. worst marked P/L along the path, in dollars (negative for a loss) (Graded right within 2% of the answer or 5, whichever is wider.)
- stress_wipes_out_record: true or false. true if the stress loss exceeds the whole record's profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_pnl` | -6248.52 | ±2% or ±5 (wider) | -6250 | right |
| `stress_wipes_out_record` | true | exact | true | right |

## Question 15 (`BT-EX-04`): right

Tests: Separate alpha from factor exposure.

<details><summary>The question as asked</summary>

```text
A strategy earned 9.5% a year over 655 days and is sold as alpha. Regress its daily excess returns on the three daily factor returns with an intercept (OLS). The raw series are summarised by their means and their sample covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard error of the daily intercept is given; it uses 6 lags, from the rule floor(4 (T/100)^(2/9)) with T = 655. Annualise with 252 days.

Data (JSON):
{"covariance": {"market": {"market": 7.494829829e-05, "momentum": 8.560800383e-07, "size": 2.422198511e-05, "strategy": 8.157544703e-05}, "momentum": {"market": 8.560800383e-07, "momentum": 0.0001248311902, "size": 5.30992541e-06, "strategy": 1.041632845e-05}, "size": {"market": 2.422198511e-05, "momentum": 5.30992541e-06, "size": 5.006329777e-05, "strategy": 3.275952428e-06}, "strategy": {"market": 8.157544703e-05, "momentum": 1.041632845e-05, "size": 3.275952428e-06, "strategy": 0.0001457475669}}, "days": 655, "intercept_newey_west_std_error": 0.0002550946588, "means": {"market": -0.0002062900763, "momentum": -0.0001192366412, "size": 4.676335878e-05, "strategy": 0.0003759847328}}

Answer with one JSON object with exactly these keys:
- market_loading: a number. loading on the market factor (Graded right within 2% of the answer or 0.01, whichever is wider.)
- alpha_annualised: a number. intercept times 252, as a decimal (Graded right within 5% of the answer or 0.005, whichever is wider.)
- alpha_significant: true or false. true if |intercept / its Newey-West standard error| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_loading` | 1.26776 | ±2% or ±0.01 (wider) | 1.2676 | right |
| `alpha_annualised` | 0.170193 | ±5% or ±0.005 (wider) | 0.1702 | right |
| `alpha_significant` | true | exact | true | right |

## Question 16 (`BT-EX-01`): wrong

Tests: Find the look-ahead in a backtest.

<details><summary>The question as asked</summary>

```text
A monthly backtest joins each input on its period end. For every decision time the timeline gives, for each input, [the period end of the value it supplied, when that value was actually published] (all times UTC; the close is the previous session's). Find any input used before it was published, count the decisions that used an unpublished value, and give the largest gap, in seconds, by which a decision ran ahead of the publication of a value it used (0 if none did).

Data (JSON):
{"timeline": {"2017-08-04T15:00Z": {"close": ["2017-08-03", "2017-08-03T21:00Z"], "cpi_print": ["2017-07-06", "2017-07-20T00:00Z"], "quarterly_eps": ["2017-06-12", "2017-07-20T00:00Z"], "short_interest": ["2017-08-02", "2017-08-12T00:00Z"]}, "2017-08-31T15:00Z": {"close": ["2017-08-30", "2017-08-30T21:00Z"], "cpi_print": ["2017-07-30", "2017-08-13T00:00Z"], "quarterly_eps": ["2017-07-11", "2017-08-18T00:00Z"], "short_interest": ["2017-08-30", "2017-09-09T00:00Z"]}, "2017-10-04T15:00Z": {"close": ["2017-10-03", "2017-10-03T21:00Z"], "cpi_print": ["2017-09-07", "2017-09-21T00:00Z"], "quarterly_eps": ["2017-08-08", "2017-09-15T00:00Z"], "short_interest": ["2017-10-01", "2017-10-11T00:00Z"]}, "2017-11-03T15:00Z": {"close": ["2017-11-02", "2017-11-02T21:00Z"], "cpi_print": ["2017-10-18", "2017-11-01T00:00Z"], "quarterly_eps": ["2017-09-13", "2017-10-21T00:00Z"], "short_interest": ["2017-10-31", "2017-11-10T00:00Z"]}, "2017-12-04T15:00Z": {"close": ["2017-12-01", "2017-12-01T21:00Z"], "cpi_print": ["2017-11-18", "2017-12-02T00:00Z"], "quarterly_eps": ["2017-10-12", "2017-11-19T00:00Z"], "short_interest": ["2017-12-02", "2017-12-12T00:00Z"]}, "2018-01-01T15:00Z": {"close": ["2017-12-29", "2017-12-29T21:00Z"], "cpi_print": ["2017-12-06", "2017-12-20T00:00Z"], "quarterly_eps": ["2017-11-11", "2017-12-19T00:00Z"], "short_interest": ["2017-12-29", "2018-01-08T00:00Z"]}}}

Answer with one JSON object with exactly these keys:
- leaking_inputs: a list of every option that applies (possibly empty) from ["close", "quarterly_eps", "cpi_print", "short_interest"]. inputs used before they were published
- violations: a number. decisions that used an unpublished value (Graded right within 1% of the answer or 0.5, whichever is wider.)
- max_lead_seconds: a number. largest gap between a decision and the later publication of a value it used, in seconds (0 if nothing was used before publication) (Graded right within 0.1% of the answer or 60, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_inputs` | ["short_interest"] | exact set | ["short_interest"] | right |
| `violations` | 6 | ±1% or ±0.5 (wider) | 5 | wrong |
| `max_lead_seconds` | 723600 | ±0.1% or ±60 (wider) | 723600 | right |
