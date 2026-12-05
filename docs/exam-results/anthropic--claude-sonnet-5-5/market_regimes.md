# Market dynamics and regimes (`market_regimes`): 18 of 18 right, passed

Pass mark 80% of 18 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:52 UTC, exam version `b00519cedeac0d92`, run `exm_01a2456752da86843ec92aaf3ce00cba`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MR-EX-01` | Split a strategy's record by regime and see where the edge comes from. | 3 of 3 |
| `MR-EX-02` | Tell real-time regime labels from hindsight labels. | 3 of 3 |
| `MR-EX-03` | Check whether a stock-bond hedge's correlation has been stable. | 3 of 3 |
| `MR-EX-04` | Compute how long an exit takes when liquidity dries up. | 3 of 3 |
| `MR-EX-05` | Test for a break in a relationship at a known date, and avoid the searched-date trap. | 3 of 3 |
| `MR-EX-06` | Measure how far stops fill beyond their price in a gappy market. | 3 of 3 |

## Question 1 (`MR-EX-03`): right

Tests: Check whether a stock-bond hedge's correlation has been stable.

<details><summary>The question as asked</summary>

```text
A portfolio relies on bonds hedging stocks. Over the last 240 days (days 0 to 239) the rate regime changed at day 159. For days 0 to 158 ('before') and days 159 to 239 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 81, "sum_x": 6.486, "sum_x2": 23.283238, "sum_xy": -2.53959, "sum_y": 4.941, "sum_y2": 5.589593}, "before": {"days": 159, "sum_x": -39.854, "sum_x2": 169.146986, "sum_xy": -69.630445, "sum_y": 32.358, "sum_y2": 74.426744}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 158 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 159 to 239 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 240 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.592043 | ±1% or ±0.005 (wider) | -0.592 | right |
| `correlation_after` | -0.267526 | ±1% or ±0.005 (wider) | -0.2675 | right |
| `correlation_whole_sample` | -0.567382 | ±1% or ±0.005 (wider) | -0.5674 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 2 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 8% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [100.37, 100.72, 99.33, 100.85, 101.19, 99.58, 98.9, 98.31, 97.29, 97.24, 97.38, 91.16, 90.77, 91.73, 90.55, 91.0, 91.81, 90.54, 91.09, 90.14, 90.22, 91.21, 91.11, 88.29, 89.03, 89.84, 91.98, 84.72, 84.7, 84.2, 85.76, 85.65], "high": [100.62, 100.97, 100.59, 100.88, 101.24, 101.2, 100.08, 99.22, 98.7, 97.64, 97.57, 91.29, 91.12, 92.0, 91.72, 91.69, 91.81, 92.09, 91.32, 90.7, 90.31, 91.31, 91.61, 91.52, 89.36, 90.08, 92.04, 85.32, 84.72, 84.85, 86.36, 85.79], "low": [99.88, 99.39, 98.9, 98.94, 100.66, 99.37, 97.99, 97.64, 96.96, 96.98, 97.15, 89.83, 90.22, 90.27, 89.73, 90.91, 90.61, 90.42, 90.23, 89.48, 89.87, 89.99, 91.09, 88.24, 88.26, 88.81, 89.41, 82.91, 84.17, 84.13, 84.32, 85.29], "open": [100.0, 99.7, 100.44, 99.39, 101.2, 100.69, 99.26, 99.04, 98.19, 97.0, 97.54, 89.88, 90.99, 90.3, 91.61, 91.28, 91.55, 91.8, 90.65, 90.52, 90.02, 90.09, 91.44, 91.25, 88.54, 89.08, 89.74, 83.05, 84.37, 84.69, 84.56, 85.52]}

Answer with one JSON object with exactly these keys:
- n_stops: a number. stops triggered (Graded right within 1% of the answer or 0.5, whichever is wider.)
- n_gapped: a number. stops filled at the open below the stop (Graded right within 1% of the answer or 0.5, whichever is wider.)
- worst_gap_through_stop: a number. largest shortfall, as a decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `n_stops` | 2 | ±1% or ±0.5 (wider) | 2 | right |
| `n_gapped` | 2 | ±1% or ±0.5 (wider) | 2 | right |
| `worst_gap_through_stop` | 0.0345325 | ±1% or ±0.0005 (wider) | 0.034533 | right |

## Question 3 (`MR-EX-01`): right

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "calm", "calm", "calm", "calm", "calm", "calm", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile"], "returns": [0.02268, 0.01997, 0.00885, 0.00314, -0.05238, -0.02561, 0.00061, -0.0011, -0.00271, 2e-05, 0.01143, 0.00506, -0.01112, -0.0098, 0.00094, 0.00041, 0.01263, 0.00037, 0.0241, -0.02058, 0.00939, 0.00287, -0.00128, -0.01149, -0.01265, -0.00207, 0.00725, -0.0015, 0.00962, 0.00681, 0.00086, 0.00099, 0.0075, 0.00381, 0.01456, 0.01132, 0.01879, 0.00863, 0.01958, 0.0076, 0.00627]}

Answer with one JSON object with exactly these keys:
- calm_mean: a number. mean daily return in calm days (Graded right within 1% of the answer or 2e-05, whichever is wider.)
- crisis_hit_rate: a number. share of crisis days with a positive return (Graded right within 1% of the answer or 0.001, whichever is wider.)
- crisis_count: a number. number of crisis days (Graded right within 1% of the answer or 0.5, whichever is wider.)
- top_regime_pnl_share: a number. best regime's total over the overall total (Graded right within 1% of the answer or 0.005, whichever is wider.)
- best_regime: exactly one of ["calm", "volatile", "crisis"]. the regime with the largest total profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calm_mean` | 0.00310533 | ±1% or ±2e-05 (wider) | 0.003105 | right |
| `crisis_hit_rate` | 0.666667 | ±1% or ±0.001 (wider) | 0.6667 | right |
| `crisis_count` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `top_regime_pnl_share` | 0.752266 | ±1% or ±0.005 (wider) | 0.7522 | right |
| `best_regime` | "volatile" | exact | "volatile" | right |

## Question 4 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 70 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using filtered probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.438, 0.177, 0.084, 0.034, 0.02, 0.032, 0.025, 0.019, 0.015, 0.014, 0.03, 0.481, 0.607, 0.296, 0.113, 0.047, 0.024, 0.019, 0.232, 0.383, 0.312, 0.12, 0.057, 0.029, 0.017, 0.015, 0.016, 0.017, 0.015, 0.998, 1.0, 0.977, 0.755, 0.898, 0.999, 0.989, 1.0, 0.957, 0.841, 0.522, 0.308, 0.113, 0.046, 0.029, 0.028, 0.023, 0.017, 0.025, 0.017, 0.025, 0.02, 0.03, 0.021, 0.018, 0.017, 0.066, 0.045, 0.034, 0.03, 0.02, 0.015, 0.022, 0.017, 0.079, 0.033, 0.019, 0.023, 0.12, 0.206, 0.073], "means": [0.0008, -0.0008], "returns": [0.01108, -0.00035, 0.00534, 0.00238, -0.0004, 0.00784, 0.00533, 0.00394, 0.00122, 0.00043, 0.00802, -0.01455, 0.01153, 0.00324, 0.00277, -0.0017, 0.00312, 0.0038, 0.01448, 0.0118, 0.00866, 0.00286, 0.00501, 0.00363, 0.00097, -0.00034, -0.0019, 0.00467, 0.00204, -0.02415, -0.03644, -0.01106, 0.00269, 0.01338, -0.01903, 0.01485, 0.02066, 0.01121, -0.00604, -0.00045, -0.00432, 0.0002, 0.00319, -0.00305, -0.00459, -0.0031, 0.00278, 0.00681, 0.00204, -0.00508, -0.00251, -0.00563, 0.00416, -0.00233, -0.00207, -0.0089, -0.00459, -0.00419, 0.00625, -0.00155, 0.00138, 0.00631, -0.00126, 0.01136, -0.00087, 0.0014, -0.00434, -0.01047, -0.00931, 0.00127], "smoothed_p_state1": [0.07, 0.022, 0.009, 0.004, 0.003, 0.004, 0.003, 0.004, 0.008, 0.024, 0.085, 0.18, 0.134, 0.044, 0.018, 0.012, 0.015, 0.032, 0.089, 0.079, 0.043, 0.014, 0.007, 0.004, 0.004, 0.01, 0.03, 0.096, 0.29, 1.0, 1.0, 0.995, 0.985, 0.996, 1.0, 0.999, 0.998, 0.738, 0.343, 0.106, 0.041, 0.013, 0.005, 0.003, 0.003, 0.002, 0.002, 0.003, 0.002, 0.003, 0.003, 0.003, 0.002, 0.003, 0.004, 0.008, 0.005, 0.004, 0.003, 0.002, 0.002, 0.003, 0.005, 0.011, 0.008, 0.012, 0.03, 0.072, 0.08, 0.073], "transition": [[0.966, 0.034], [0.066, 0.934]], "vols": [0.0053, 0.0189]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 70 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.00571429, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.0428571 | ±1% or ±0.00571429 (wider) | 0.042857 | right |
| `backtest_uses_future_data` | false | exact | false | right |

## Question 5 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 2000000, "normal_spread_bps": 12.8, "participation": 0.1, "position_shares": 3750568, "price": 30.97, "stress_volume_factor": 0.55, "stressed_spread_bps": 34.8}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 18.7528 | ±0.5% | 18.7528 | right |
| `days_to_exit_stressed` | 34.0961 | ±0.5% | 34.0961 | right |
| `spread_cost_normal` | 74339.3 | ±0.5% | 74339.3 | right |
| `spread_cost_stressed` | 202110 | ±0.5% | 202110 | right |

## Question 6 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 38 (the first observation of the second regime) with the Chow F test on all 80 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 38 (the day a policy change took effect, set before the data were collected) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 37, "n": 38, "sum_x": -4.0725, "sum_x2": 48.373661, "sum_xy": 20.486302, "sum_y": 13.1758, "sum_y2": 28.801491}, "from_break": {"first_index": 38, "last_index": 79, "n": 42, "sum_x": -6.667, "sum_x2": 49.688384, "sum_xy": 44.825343, "sum_y": 8.7255, "sum_y2": 62.077274}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 38 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 76); for 2 numerator degrees of freedom the upper tail is (1 + 2F/76)^(-76/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 37 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 38 to 79 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 7.56388 | ±1% or ±0.01 (wider) | 7.56 | right |
| `break_p_value` | 0.0010097 | ±5% or ±0.002 (wider) | 0.001 | right |
| `slope_before` | 0.456814 | ±1% or ±0.005 (wider) | 0.4568 | right |
| `slope_after` | 0.950243 | ±1% or ±0.005 (wider) | 0.9502 | right |
| `needs_search_adjusted_critical_values` | false | exact | false | right |

## Question 7 (`MR-EX-03`): right

Tests: Check whether a stock-bond hedge's correlation has been stable.

<details><summary>The question as asked</summary>

```text
A portfolio relies on bonds hedging stocks. Over the last 240 days (days 0 to 239) the rate regime changed at day 131. For days 0 to 130 ('before') and days 131 to 239 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 109, "sum_x": 10.697, "sum_x2": 58.897751, "sum_xy": -21.103082, "sum_y": 31.369, "sum_y2": 181.465147}, "before": {"days": 131, "sum_x": -51.084, "sum_x2": 235.85578, "sum_xy": -29.092299, "sum_y": -12.303, "sum_y2": 38.862075}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 130 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 131 to 239 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 240 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.375578 | ±1% or ±0.005 (wider) | -0.3756 | right |
| `correlation_after` | -0.242117 | ±1% or ±0.005 (wider) | -0.2421 | right |
| `correlation_whole_sample` | -0.187188 | ±1% or ±0.005 (wider) | -0.1872 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 8 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 5% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [100.32, 102.04, 103.85, 101.32, 100.18, 101.57, 103.66, 104.45, 104.69, 104.48, 105.08, 102.51, 102.6, 100.18, 98.2, 98.3, 96.32, 96.36, 95.96, 95.54, 95.76, 95.89, 95.75, 95.62, 97.4, 90.32, 86.92, 88.68, 87.24, 88.13, 88.69, 88.17, 87.85, 80.09], "high": [100.37, 102.59, 104.3, 104.18, 102.22, 101.74, 103.93, 104.98, 105.69, 104.85, 105.29, 105.18, 103.53, 102.9, 100.47, 98.67, 97.76, 96.71, 96.03, 96.14, 96.47, 96.2, 96.05, 96.43, 97.63, 90.99, 87.25, 89.14, 89.17, 88.13, 88.76, 89.22, 88.59, 82.32], "low": [99.76, 99.92, 101.45, 101.2, 99.98, 99.97, 101.11, 103.81, 104.53, 104.33, 104.64, 102.4, 101.87, 99.84, 98.05, 98.21, 96.05, 95.49, 94.5, 95.54, 95.5, 95.78, 95.12, 94.88, 95.56, 90.19, 86.1, 86.29, 86.72, 86.99, 87.37, 87.78, 87.81, 80.01], "open": [100.0, 100.24, 101.62, 104.04, 101.36, 100.06, 101.89, 104.3, 105.54, 104.81, 104.73, 105.11, 102.37, 102.17, 100.39, 98.25, 97.09, 96.26, 95.31, 95.86, 95.65, 96.14, 95.72, 96.4, 95.63, 90.69, 86.39, 86.69, 88.69, 87.39, 87.51, 88.84, 88.25, 81.84]}

Answer with one JSON object with exactly these keys:
- n_stops: a number. stops triggered (Graded right within 1% of the answer or 0.5, whichever is wider.)
- n_gapped: a number. stops filled at the open below the stop (Graded right within 1% of the answer or 0.5, whichever is wider.)
- worst_gap_through_stop: a number. largest shortfall, as a decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `n_stops` | 3 | ±1% or ±0.5 (wider) | 3 | right |
| `n_gapped` | 2 | ±1% or ±0.5 (wider) | 2 | right |
| `worst_gap_through_stop` | 0.0461983 | ±1% or ±0.0005 (wider) | 0.0462 | right |

## Question 9 (`MR-EX-01`): right

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm"], "returns": [0.00324, 0.02168, -0.00225, -0.00588, -0.00716, -0.0465, 0.014, 0.01555, 0.01952, -0.00365, 0.00573, 0.00758, -0.0053, 0.00896, -0.00012, 0.00284, 0.00238, -0.00522, 0.00679, 0.00696, -0.00321, -0.00488, -0.00337, -0.00486, -1e-05, -0.00229, 0.00361, 0.00435, 0.00183, 0.00472, 0.00053, -0.00282, 0.00036, -0.00907, 0.00563, -0.00099]}

Answer with one JSON object with exactly these keys:
- calm_mean: a number. mean daily return in calm days (Graded right within 1% of the answer or 2e-05, whichever is wider.)
- crisis_hit_rate: a number. share of crisis days with a positive return (Graded right within 1% of the answer or 0.001, whichever is wider.)
- crisis_count: a number. number of crisis days (Graded right within 1% of the answer or 0.5, whichever is wider.)
- top_regime_pnl_share: a number. best regime's total over the overall total (Graded right within 1% of the answer or 0.005, whichever is wider.)
- best_regime: exactly one of ["calm", "volatile", "crisis"]. the regime with the largest total profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calm_mean` | 0.00015619 | ±1% or ±2e-05 (wider) | 0.000156 | right |
| `crisis_hit_rate` | 0.428571 | ±1% or ±0.001 (wider) | 0.428571 | right |
| `crisis_count` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `top_regime_pnl_share` | 1.68305 | ±1% or ±0.005 (wider) | 1.683 | right |
| `best_regime` | "volatile" | exact | "volatile" | right |

## Question 10 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 70 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using smoothed probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.082, 0.111, 0.046, 0.026, 0.018, 0.031, 0.032, 0.084, 0.036, 0.025, 0.045, 0.024, 0.021, 0.026, 0.02, 0.037, 0.023, 0.025, 0.026, 0.045, 0.024, 0.018, 0.02, 0.019, 0.06, 0.07, 0.032, 0.022, 0.018, 0.102, 0.169, 1.0, 0.893, 0.522, 1.0, 0.933, 1.0, 0.669, 0.351, 0.138, 0.987, 1.0, 0.985, 0.822, 0.729, 0.373, 0.179, 0.09, 0.067, 0.044, 0.027, 0.019, 0.045, 0.025, 0.019, 0.206, 0.147, 0.133, 0.27, 0.14, 0.059, 0.057, 0.032, 0.027, 0.019, 0.029, 0.036, 0.022, 0.022, 0.021], "means": [0.0014, -0.0017], "returns": [-0.00406, 0.01737, -0.00107, 0.00551, 0.00216, -0.00959, 0.01177, -0.01541, 0.00345, -0.00364, -0.01191, 0.00174, -0.00382, -0.0076, -0.00174, 0.01458, -0.00116, -0.00676, 0.01041, -0.01165, 0.00371, 0.00302, 0.00805, -0.00361, 0.01808, 0.01546, 0.00237, 0.00593, 0.0054, 0.02132, 0.01929, -0.06433, -0.01517, 0.00096, 0.05134, -0.0179, 0.05418, 0.00417, 0.00748, -0.00065, -0.03601, -0.04802, -0.02447, -0.012, 0.01726, 0.00491, 0.00898, 0.00978, 0.01268, -0.00705, -0.00354, 0.00113, -0.01253, -0.00104, -0.00105, 0.0251, -0.01028, 0.01548, -0.01774, -0.00682, 0.00636, -0.01034, 0.00713, -0.00595, 0.00409, 0.01266, 0.01302, 0.0043, -0.00522, 0.00845], "smoothed_p_state1": [0.031, 0.026, 0.011, 0.006, 0.006, 0.011, 0.014, 0.02, 0.009, 0.008, 0.01, 0.006, 0.005, 0.006, 0.006, 0.009, 0.006, 0.007, 0.008, 0.01, 0.006, 0.005, 0.008, 0.014, 0.032, 0.037, 0.04, 0.079, 0.207, 0.63, 0.841, 1.0, 0.98, 0.966, 1.0, 0.997, 1.0, 0.806, 0.766, 0.805, 0.999, 1.0, 0.963, 0.623, 0.372, 0.126, 0.053, 0.027, 0.017, 0.011, 0.008, 0.009, 0.017, 0.02, 0.041, 0.115, 0.093, 0.087, 0.083, 0.037, 0.017, 0.014, 0.008, 0.006, 0.006, 0.008, 0.009, 0.007, 0.011, 0.021], "transition": [[0.967, 0.033], [0.142, 0.858]], "vols": [0.0094, 0.0287]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 70 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.00571429, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.0714286 | ±1% or ±0.00571429 (wider) | 0.0714286 | right |
| `backtest_uses_future_data` | true | exact | true | right |

## Question 11 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 2000000, "normal_spread_bps": 14.7, "participation": 0.05, "position_shares": 1912834, "price": 96.59, "stress_volume_factor": 0.2, "stressed_spread_bps": 101.2}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 19.1283 | ±0.5% | 19.1283 | right |
| `days_to_exit_stressed` | 95.6417 | ±0.5% | 95.6417 | right |
| `spread_cost_normal` | 135799 | ±0.5% | 135799 | right |
| `spread_cost_stressed` | 934889 | ±0.5% | 934889 | right |

## Question 12 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 97 (the first observation of the second regime) with the Chow F test on all 160 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 97 (the day a policy change took effect, set before the data were collected) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 96, "n": 97, "sum_x": 13.1211, "sum_x2": 124.053463, "sum_xy": 124.384332, "sum_y": 38.763, "sum_y2": 187.21616}, "from_break": {"first_index": 97, "last_index": 159, "n": 63, "sum_x": 2.1526, "sum_x2": 66.061617, "sum_xy": 107.519985, "sum_y": 19.3833, "sum_y2": 206.872001}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 97 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 156); for 2 numerator degrees of freedom the upper tail is (1 + 2F/156)^(-156/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 96 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 97 to 159 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 16.6851 | ±1% or ±0.01 (wider) | 16.685 | right |
| `break_p_value` | 2.71265e-07 | ±5% or ±0.002 (wider) | 2.7e-07 | right |
| `slope_before` | 0.97434 | ±1% or ±0.005 (wider) | 0.9743 | right |
| `slope_after` | 1.61935 | ±1% or ±0.005 (wider) | 1.6193 | right |
| `needs_search_adjusted_critical_values` | false | exact | false | right |

## Question 13 (`MR-EX-03`): right

Tests: Check whether a stock-bond hedge's correlation has been stable.

<details><summary>The question as asked</summary>

```text
A portfolio relies on bonds hedging stocks. Over the last 180 days (days 0 to 179) the rate regime changed at day 72. For days 0 to 71 ('before') and days 72 to 179 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 108, "sum_x": 16.365, "sum_x2": 48.126469, "sum_xy": 1.994173, "sum_y": 7.093, "sum_y2": 10.607529}, "before": {"days": 72, "sum_x": 17.59, "sum_x2": 90.34009, "sum_xy": -4.899384, "sum_y": 10.004, "sum_y2": 16.239782}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 71 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 72 to 179 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 180 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.205438 | ±1% or ±0.005 (wider) | -0.2054 | right |
| `correlation_after` | 0.0427305 | ±1% or ±0.005 (wider) | 0.0427 | right |
| `correlation_whole_sample` | -0.106218 | ±1% or ±0.005 (wider) | -0.1062 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 14 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 8% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [100.95, 101.35, 103.78, 103.57, 104.88, 106.11, 107.24, 110.21, 112.57, 113.57, 113.67, 112.41, 111.74, 100.63, 100.68, 100.29, 101.18, 100.68, 99.17, 89.46, 89.45, 87.53, 86.51, 86.12, 83.36, 84.23, 82.14, 80.64, 81.34, 81.06, 83.08, 85.08, 86.79, 87.83, 87.05], "high": [101.15, 102.0, 103.81, 103.8, 105.09, 106.27, 107.45, 110.24, 112.65, 113.9, 113.81, 113.7, 112.95, 102.27, 101.05, 101.05, 101.28, 101.26, 100.18, 90.72, 89.87, 89.53, 87.56, 87.01, 83.53, 84.33, 84.71, 82.04, 81.38, 81.45, 83.14, 85.28, 86.86, 87.96, 88.02], "low": [99.98, 100.84, 101.82, 102.93, 104.27, 103.87, 105.81, 107.25, 110.72, 111.81, 112.97, 111.99, 111.48, 100.28, 100.26, 100.12, 99.41, 100.68, 98.69, 89.26, 89.09, 87.32, 86.25, 85.37, 81.88, 83.08, 81.79, 80.47, 79.8, 81.05, 80.12, 83.33, 84.96, 86.83, 86.45], "open": [100.0, 101.08, 101.96, 103.39, 104.43, 104.37, 106.22, 107.32, 110.93, 112.23, 113.72, 113.53, 112.53, 101.19, 100.42, 100.73, 100.43, 101.0, 100.06, 90.3, 89.45, 88.63, 87.48, 86.5, 82.18, 83.26, 84.7, 81.81, 80.39, 81.3, 80.7, 83.61, 85.16, 86.91, 87.95]}

Answer with one JSON object with exactly these keys:
- n_stops: a number. stops triggered (Graded right within 1% of the answer or 0.5, whichever is wider.)
- n_gapped: a number. stops filled at the open below the stop (Graded right within 1% of the answer or 0.5, whichever is wider.)
- worst_gap_through_stop: a number. largest shortfall, as a decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `n_stops` | 3 | ±1% or ±0.5 (wider) | 3 | right |
| `n_gapped` | 3 | ±1% or ±0.5 (wider) | 3 | right |
| `worst_gap_through_stop` | 0.0323821 | ±1% or ±0.0005 (wider) | 0.03238 | right |

## Question 15 (`MR-EX-01`): right

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "volatile", "volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "calm", "calm"], "returns": [-0.03249, -0.00748, 0.02041, 0.01001, 0.03839, 0.00132, 0.01075, 0.00605, 0.01264, 0.00972, -0.03984, 0.01696, -0.05835, 0.00762, -0.00369, -0.0067, -0.00016, -0.00184, 0.00145, 0.00083, -0.00616, 0.01369, 0.00206, 0.00714, 0.0028, 0.00807, -0.00268, -7e-05, 0.00613, 0.0282, 0.01262, 0.00252, -0.00925, -0.00018, -0.00011, -0.00296, -0.00389]}

Answer with one JSON object with exactly these keys:
- calm_mean: a number. mean daily return in calm days (Graded right within 1% of the answer or 2e-05, whichever is wider.)
- crisis_hit_rate: a number. share of crisis days with a positive return (Graded right within 1% of the answer or 0.001, whichever is wider.)
- crisis_count: a number. number of crisis days (Graded right within 1% of the answer or 0.5, whichever is wider.)
- top_regime_pnl_share: a number. best regime's total over the overall total (Graded right within 1% of the answer or 0.005, whichever is wider.)
- best_regime: exactly one of ["calm", "volatile", "crisis"]. the regime with the largest total profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calm_mean` | 0.000124118 | ±1% or ±2e-05 (wider) | 0.000124 | right |
| `crisis_hit_rate` | 0.625 | ±1% or ±0.001 (wider) | 0.625 | right |
| `crisis_count` | 8 | ±1% or ±0.5 (wider) | 8 | right |
| `top_regime_pnl_share` | 2.07466 | ±1% or ±0.005 (wider) | 2.0746 | right |
| `best_regime` | "volatile" | exact | "volatile" | right |

## Question 16 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 58 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using smoothed probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.148, 0.153, 0.293, 0.122, 0.042, 0.023, 0.095, 0.04, 0.022, 0.017, 0.028, 0.127, 0.092, 0.033, 0.025, 0.023, 0.019, 0.017, 0.016, 0.025, 0.019, 0.016, 0.022, 1.0, 0.908, 1.0, 0.755, 0.938, 0.808, 0.999, 0.885, 0.996, 0.739, 0.737, 0.336, 0.204, 0.07, 0.172, 0.055, 0.035, 0.021, 0.459, 0.186, 0.151, 0.05, 0.027, 0.018, 0.017, 0.018, 0.018, 0.309, 0.215, 0.068, 0.032, 0.025, 0.017, 0.02, 0.058], "means": [0.0003, -0.0028], "returns": [0.0129, 0.01557, 0.01974, 0.00789, 0.00235, 0.00453, 0.01863, 0.00592, 0.0035, -0.00179, 0.01131, 0.01981, 0.01265, 0.00098, -0.00637, 0.00801, 0.00527, -0.00312, -0.00326, -0.009, -0.00357, 0.00285, -0.00802, 0.04904, -0.01767, -0.05184, 0.0117, -0.02409, 0.01614, 0.03696, -0.01645, -0.03124, 0.01122, -0.01728, 0.00422, 0.01212, -0.00336, 0.01933, -6e-05, 0.00866, -0.00368, 0.02707, -0.00545, 0.01417, -0.00119, 0.00616, 0.00359, -0.00399, -0.00542, -0.00475, -0.02393, -0.01228, 0.00172, -0.00474, 0.00792, -0.00132, 0.00751, 0.01599], "smoothed_p_state1": [0.095, 0.091, 0.084, 0.029, 0.012, 0.011, 0.022, 0.009, 0.006, 0.007, 0.018, 0.037, 0.02, 0.008, 0.006, 0.005, 0.004, 0.004, 0.006, 0.013, 0.026, 0.082, 0.321, 1.0, 0.995, 1.0, 0.98, 0.993, 0.989, 1.0, 0.989, 0.989, 0.568, 0.39, 0.132, 0.071, 0.041, 0.05, 0.024, 0.028, 0.054, 0.166, 0.062, 0.035, 0.011, 0.006, 0.004, 0.006, 0.012, 0.032, 0.109, 0.053, 0.016, 0.008, 0.007, 0.008, 0.02, 0.058], "transition": [[0.959, 0.041], [0.147, 0.853]], "vols": [0.0091, 0.0343]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 58 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.00689655, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.0172414 | ±1% or ±0.00689655 (wider) | 0.0172414 | right |
| `backtest_uses_future_data` | true | exact | true | right |

## Question 17 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 500000, "normal_spread_bps": 12.8, "participation": 0.15, "position_shares": 457234, "price": 95.57, "stress_volume_factor": 0.4, "stressed_spread_bps": 34.1}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 6.09645 | ±0.5% | 6.09645 | right |
| `days_to_exit_stressed` | 15.2411 | ±0.5% | 15.2411 | right |
| `spread_cost_normal` | 27966.6 | ±0.5% | 27966.6 | right |
| `spread_cost_stressed` | 74504.8 | ±0.5% | 74504.8 | right |

## Question 18 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 51 (the first observation of the second regime) with the Chow F test on all 100 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 41 (the candidate index with the largest Chow F statistic in this sample) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 50, "n": 51, "sum_x": -7.7447, "sum_x2": 47.366384, "sum_xy": 22.690114, "sum_y": 9.8858, "sum_y2": 33.742267}, "from_break": {"first_index": 51, "last_index": 99, "n": 49, "sum_x": 3.1682, "sum_x2": 41.20634, "sum_xy": 19.571882, "sum_y": 20.112, "sum_y2": 28.495139}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 51 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 96); for 2 numerator degrees of freedom the upper tail is (1 + 2F/96)^(-96/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 50 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 51 to 99 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 0.671491 | ±1% or ±0.01 (wider) | 0.6715 | right |
| `break_p_value` | 0.513329 | ±5% or ±0.002 (wider) | 0.513 | right |
| `slope_before` | 0.523732 | ±1% or ±0.005 (wider) | 0.5237 | right |
| `slope_after` | 0.44563 | ±1% or ±0.005 (wider) | 0.4456 | right |
| `needs_search_adjusted_critical_values` | true | exact | true | right |
