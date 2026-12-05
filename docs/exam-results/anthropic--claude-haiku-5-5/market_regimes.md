# Market dynamics and regimes (`market_regimes`): 17 of 18 right, passed

Pass mark 80% of 18 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:12 UTC, exam version `b00519cedeac0d92`, run `exm_01a245430c0c3ee5e8a983477a8dc0a2`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MR-EX-01` | Split a strategy's record by regime and see where the edge comes from. | 2 of 3 |
| `MR-EX-02` | Tell real-time regime labels from hindsight labels. | 3 of 3 |
| `MR-EX-03` | Check whether a stock-bond hedge's correlation has been stable. | 3 of 3 |
| `MR-EX-04` | Compute how long an exit takes when liquidity dries up. | 3 of 3 |
| `MR-EX-05` | Test for a break in a relationship at a known date, and avoid the searched-date trap. | 3 of 3 |
| `MR-EX-06` | Measure how far stops fill beyond their price in a gappy market. | 3 of 3 |

## Question 1 (`MR-EX-01`): right

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "crisis", "crisis", "crisis", "crisis", "crisis", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile"], "returns": [0.00449, 0.0097, -0.01818, -0.00953, 0.04199, 0.00089, 0.00553, -0.0081, 0.00675, 0.00841, -0.00403, -0.00598, -0.00276, -0.01475, -0.03124, 0.02726, -0.01362, 0.02334, 0.02738, -0.00969, 0.00279, 0.01062, 0.00238, 0.01839, -0.00831, 0.01051, 0.00725, 0.00374, 0.00736, -0.01734, 0.00517, 0.00634, 0.00048, -0.00245, 0.02143, -0.01859, -0.01385, -0.01709, -0.01287]}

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
| `calm_mean` | 0.00118813 | ±1% or ±2e-05 (wider) | 0.001188 | right |
| `crisis_hit_rate` | 0.6 | ±1% or ±0.001 (wider) | 0.6 | right |
| `crisis_count` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `top_regime_pnl_share` | 0.755819 | ±1% or ±0.005 (wider) | 0.7558 | right |
| `best_regime` | "crisis" | exact | "crisis" | right |

## Question 2 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 57 (the first observation of the second regime) with the Chow F test on all 120 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 57 (the day a policy change took effect, set before the data were collected) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 56, "n": 57, "sum_x": 3.116, "sum_x2": 53.264983, "sum_xy": 29.336908, "sum_y": 30.4915, "sum_y2": 131.873403}, "from_break": {"first_index": 57, "last_index": 119, "n": 63, "sum_x": -7.5303, "sum_x2": 72.301155, "sum_xy": 113.893868, "sum_y": 21.0317, "sum_y2": 276.705408}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 57 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 116); for 2 numerator degrees of freedom the upper tail is (1 + 2F/116)^(-116/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 56 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 57 to 119 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 12.0022 | ±1% or ±0.01 (wider) | 12 | right |
| `break_p_value` | 1.82957e-05 | ±5% or ±0.002 (wider) | 1.84e-05 | right |
| `slope_before` | 0.521146 | ±1% or ±0.005 (wider) | 0.521146 | right |
| `slope_after` | 1.63034 | ±1% or ±0.005 (wider) | 1.63034 | right |
| `needs_search_adjusted_critical_values` | false | exact | false | right |

## Question 3 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 53 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using filtered probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.146, 0.05, 0.03, 0.019, 0.085, 0.044, 0.036, 0.042, 0.022, 0.022, 0.017, 0.017, 0.02, 0.234, 0.448, 1.0, 0.895, 0.93, 0.826, 1.0, 0.903, 0.978, 1.0, 0.71, 0.472, 0.998, 1.0, 0.696, 0.306, 0.101, 0.044, 0.142, 0.073, 0.035, 0.087, 0.041, 0.021, 0.045, 0.038, 0.078, 0.086, 0.039, 0.049, 0.027, 0.039, 0.023, 0.017, 0.031, 0.019, 0.021, 0.016, 0.015, 0.015], "means": [0.0011, -0.0005], "returns": [-0.0089, 0.00323, -0.00509, 0.00358, 0.01744, 0.00824, 0.0101, 0.01193, 0.0029, -0.00554, -0.00099, 0.00558, -0.00511, -0.0197, 0.01966, -0.06238, 0.01617, 0.02085, 0.01554, 0.04371, -0.01418, 0.02491, -0.03445, -0.00502, 0.01113, 0.03532, -0.03328, -0.00421, 0.00208, 0.00206, 0.00656, -0.01604, -0.00691, -0.00414, 0.01649, 0.00718, -0.00019, 0.01375, 0.01028, 0.01573, 0.01396, -0.00398, 0.0128, -0.00353, 0.01241, 0.00557, -0.00026, -0.00919, -9e-05, 0.00814, 0.00093, -0.00045, 0.00211], "smoothed_p_state1": [0.03, 0.011, 0.007, 0.008, 0.019, 0.01, 0.009, 0.009, 0.006, 0.01, 0.021, 0.071, 0.252, 0.825, 0.947, 1.0, 0.991, 0.993, 0.99, 1.0, 0.995, 0.999, 1.0, 0.946, 0.951, 1.0, 0.999, 0.289, 0.08, 0.03, 0.023, 0.034, 0.018, 0.013, 0.018, 0.009, 0.007, 0.014, 0.015, 0.023, 0.018, 0.01, 0.01, 0.006, 0.007, 0.004, 0.004, 0.006, 0.004, 0.004, 0.004, 0.006, 0.015], "transition": [[0.96, 0.04], [0.124, 0.876]], "vols": [0.0083, 0.0311]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 53 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.00754717, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.0754717 | ±1% or ±0.00754717 (wider) | 0.0754717 | right |
| `backtest_uses_future_data` | false | exact | false | right |

## Question 4 (`MR-EX-03`): right

Tests: Check whether a stock-bond hedge's correlation has been stable.

<details><summary>The question as asked</summary>

```text
A portfolio relies on bonds hedging stocks. Over the last 240 days (days 0 to 239) the rate regime changed at day 89. For days 0 to 88 ('before') and days 89 to 239 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 151, "sum_x": 87.192, "sum_x2": 733.647532, "sum_xy": -79.690243, "sum_y": -19.767, "sum_y2": 30.027083}, "before": {"days": 89, "sum_x": -24.639, "sum_x2": 179.266257, "sum_xy": -44.442213, "sum_y": -6.242, "sum_y2": 50.33446}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 88 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 89 to 239 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 240 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.497738 | ±1% or ±0.005 (wider) | -0.4977 | right |
| `correlation_after` | -0.498627 | ±1% or ±0.005 (wider) | -0.4986 | right |
| `correlation_whole_sample` | -0.445065 | ±1% or ±0.005 (wider) | -0.4451 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 5 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 5% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [100.75, 99.45, 99.61, 98.59, 97.27, 96.39, 95.84, 97.63, 95.13, 95.33, 87.51, 87.79, 86.74, 87.94, 89.53, 90.78, 92.4, 90.6, 91.32, 90.7, 90.11, 90.43, 83.13, 82.72, 83.2, 82.79, 82.66, 75.41, 74.42, 75.14, 73.9], "high": [101.2, 100.96, 99.83, 99.63, 99.33, 97.14, 96.24, 97.99, 98.22, 95.89, 88.06, 87.82, 88.83, 88.19, 90.35, 90.98, 92.71, 92.56, 91.35, 91.01, 90.99, 90.79, 83.3, 83.37, 83.51, 83.16, 83.1, 75.5, 75.59, 75.59, 75.51], "low": [99.14, 99.44, 99.45, 98.51, 97.06, 96.37, 95.69, 96.38, 95.07, 95.17, 86.49, 87.59, 86.61, 86.44, 88.77, 89.24, 91.09, 90.47, 90.68, 90.38, 89.9, 89.88, 81.73, 81.83, 82.46, 82.7, 82.49, 75.2, 74.01, 74.51, 73.81], "open": [100.0, 100.46, 99.56, 99.36, 98.82, 96.92, 96.15, 96.99, 97.09, 95.44, 86.85, 87.65, 88.7, 86.67, 88.87, 89.61, 91.15, 92.16, 90.91, 90.99, 90.53, 90.19, 81.95, 83.07, 82.69, 82.93, 82.81, 75.42, 75.57, 74.56, 75.18]}

Answer with one JSON object with exactly these keys:
- n_stops: a number. stops triggered (Graded right within 1% of the answer or 0.5, whichever is wider.)
- n_gapped: a number. stops filled at the open below the stop (Graded right within 1% of the answer or 0.5, whichever is wider.)
- worst_gap_through_stop: a number. largest shortfall, as a decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `n_stops` | 4 | ±1% or ±0.5 (wider) | 4 | right |
| `n_gapped` | 3 | ±1% or ±0.5 (wider) | 3 | right |
| `worst_gap_through_stop` | 0.066416 | ±1% or ±0.0005 (wider) | 0.0664 | right |

## Question 6 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 1000000, "normal_spread_bps": 3.2, "participation": 0.15, "position_shares": 1445619, "price": 139.3, "stress_volume_factor": 0.26, "stressed_spread_bps": 105.8}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 9.63746 | ±0.5% | 9.6375 | right |
| `days_to_exit_stressed` | 37.0672 | ±0.5% | 37.0672 | right |
| `spread_cost_normal` | 32220 | ±0.5% | 32220 | right |
| `spread_cost_stressed` | 1.06527e+06 | ±0.5% | 1.06527e+06 | right |

## Question 7 (`MR-EX-01`): wrong

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "volatile", "volatile", "volatile", "volatile", "volatile", "crisis", "crisis", "crisis", "crisis", "crisis", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile"], "returns": [0.00773, -0.00436, 0.00486, 0.00964, 0.00595, 0.00673, 0.00774, 0.00362, -0.00049, 0.00328, -0.00306, -0.02634, -0.002, 0.05549, 0.04359, -0.00631, -0.00713, 0.00208, 0.0044, 0.00114, -0.00354, 0.01318, -0.00128, -0.00082, 0.00521, -0.00992, 0.00056, 0.00898, 0.0057, 0.00072, -0.00404, 0.01399, -0.01238, -0.00057, -0.01746, 0.00483, -0.01684, -0.02629, 0.0, -0.02354]}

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
| `calm_mean` | 0.00346318 | ±1% or ±2e-05 (wider) | 0.002962 | wrong |
| `crisis_hit_rate` | 0.6 | ±1% or ±0.001 (wider) | 0.6 | right |
| `crisis_count` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `top_regime_pnl_share` | 2.03763 | ±1% or ±0.005 (wider) | 2.0376 | right |
| `best_regime` | "crisis" | exact | "crisis" | right |

## Question 8 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 99 (the first observation of the second regime) with the Chow F test on all 160 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 99 (the day a policy change took effect, set before the data were collected) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 98, "n": 99, "sum_x": 4.2349, "sum_x2": 89.377778, "sum_xy": 61.339772, "sum_y": 26.4255, "sum_y2": 101.466863}, "from_break": {"first_index": 99, "last_index": 159, "n": 61, "sum_x": -2.3911, "sum_x2": 59.81427, "sum_xy": 14.183144, "sum_y": 13.5181, "sum_y2": 35.082042}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 99 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 156); for 2 numerator degrees of freedom the upper tail is (1 + 2F/156)^(-156/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 98 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 99 to 159 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 6.23497 | ±1% or ±0.01 (wider) | 6.235 | right |
| `break_p_value` | 0.00248297 | ±5% or ±0.002 (wider) | 0.00248 | right |
| `slope_before` | 0.675019 | ±1% or ±0.005 (wider) | 0.67502 | right |
| `slope_after` | 0.246365 | ±1% or ±0.005 (wider) | 0.24637 | right |
| `needs_search_adjusted_critical_values` | false | exact | false | right |

## Question 9 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 66 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using smoothed probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.048, 0.027, 0.013, 0.014, 0.014, 0.018, 0.012, 0.013, 0.013, 0.008, 0.018, 0.01, 0.009, 0.008, 0.012, 0.009, 0.01, 0.007, 0.006, 0.017, 0.01, 0.012, 0.007, 0.007, 0.006, 0.007, 0.007, 0.006, 0.006, 0.007, 0.081, 0.459, 0.146, 0.056, 1.0, 0.727, 0.997, 0.59, 0.208, 0.061, 0.031, 0.012, 0.009, 0.007, 0.015, 0.086, 0.029, 0.011, 0.007, 0.036, 0.025, 0.011, 0.025, 0.029, 0.042, 0.015, 0.016, 0.009, 0.008, 0.007, 0.006, 0.011, 0.02, 0.009, 0.02, 0.01], "means": [0.0005, -0.0028], "returns": [-0.00454, 0.00648, -0.00256, 0.0068, -0.00519, 0.00757, -0.00353, -0.00507, -0.00482, -0.00092, -0.00695, 0.00357, 0.00474, -0.00292, 0.00677, -0.00313, -0.00383, 0.00031, 0.00115, -0.00687, 0.00426, 0.00615, 0.00201, -0.0025, -0.00059, 0.00386, -0.00134, 0.00162, 0.00128, -0.00181, 0.01292, -0.0134, 0.0, -0.00385, 0.0355, 0.00658, -0.0185, 0.00175, 0.00079, -0.00137, 0.00627, 0.00265, 0.00427, -0.00069, 0.00791, -0.01098, 0.0039, 0.00131, 0.00231, -0.00921, -0.00559, -0.00104, -0.00775, 0.00849, -0.00798, 0.00245, -0.00565, 0.00261, 0.00368, 0.00222, 0.00178, -0.00502, -0.00707, 0.00093, -0.00718, 0.00341], "smoothed_p_state1": [0.012, 0.006, 0.003, 0.004, 0.004, 0.004, 0.003, 0.003, 0.003, 0.002, 0.004, 0.002, 0.002, 0.002, 0.003, 0.002, 0.002, 0.001, 0.002, 0.004, 0.002, 0.002, 0.002, 0.002, 0.001, 0.002, 0.003, 0.008, 0.03, 0.134, 0.556, 0.685, 0.663, 0.738, 1.0, 0.981, 0.984, 0.221, 0.051, 0.015, 0.007, 0.003, 0.002, 0.004, 0.01, 0.019, 0.006, 0.003, 0.004, 0.01, 0.006, 0.005, 0.009, 0.01, 0.009, 0.004, 0.003, 0.002, 0.002, 0.001, 0.002, 0.003, 0.005, 0.004, 0.008, 0.01], "transition": [[0.982, 0.018], [0.149, 0.851]], "vols": [0.0051, 0.0199]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 66 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.00606061, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.0757576 | ±1% or ±0.00606061 (wider) | 0.0757576 | right |
| `backtest_uses_future_data` | true | exact | true | right |

## Question 10 (`MR-EX-03`): right

Tests: Check whether a stock-bond hedge's correlation has been stable.

<details><summary>The question as asked</summary>

```text
A portfolio relies on bonds hedging stocks. Over the last 180 days (days 0 to 179) the rate regime changed at day 77. For days 0 to 76 ('before') and days 77 to 179 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 103, "sum_x": 8.882, "sum_x2": 16.243454, "sum_xy": 0.241359, "sum_y": -3.407, "sum_y2": 5.690305}, "before": {"days": 77, "sum_x": -23.968, "sum_x2": 60.646048, "sum_xy": -16.822772, "sum_y": 7.483, "sum_y2": 24.472657}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 76 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 77 to 179 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 180 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.407838 | ±1% or ±0.005 (wider) | -0.408 | right |
| `correlation_after` | 0.0575976 | ±1% or ±0.005 (wider) | 0.058 | right |
| `correlation_whole_sample` | -0.340546 | ±1% or ±0.005 (wider) | -0.341 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 11 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 3% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [100.42, 98.58, 99.58, 99.45, 98.43, 89.84, 91.76, 91.83, 91.31, 91.12, 91.3, 91.95, 89.93, 89.99, 91.17, 93.36, 85.75, 86.27, 85.28, 84.52, 77.09, 77.23, 75.89, 75.4, 75.99, 77.19, 77.48, 76.77, 77.53, 76.88, 76.6, 76.5, 79.23, 79.45], "high": [101.16, 100.82, 99.69, 99.5, 99.88, 93.24, 91.93, 92.27, 91.99, 92.37, 91.84, 92.4, 92.36, 90.16, 91.46, 93.53, 87.47, 86.85, 86.69, 85.72, 77.23, 77.65, 76.91, 76.03, 76.15, 77.27, 77.63, 77.89, 77.71, 77.14, 77.1, 76.96, 79.5, 80.05], "low": [99.83, 98.41, 97.97, 99.31, 97.71, 89.3, 89.46, 91.28, 90.73, 91.01, 91.1, 91.46, 89.49, 89.53, 89.7, 90.84, 85.08, 85.68, 85.23, 84.19, 75.86, 77.14, 75.48, 75.32, 75.05, 75.87, 77.13, 76.73, 76.29, 76.83, 76.52, 76.3, 75.95, 79.45], "open": [100.0, 100.61, 98.63, 99.38, 99.16, 92.91, 89.58, 91.45, 90.73, 91.97, 91.5, 91.98, 92.11, 90.09, 89.93, 91.12, 87.16, 86.16, 86.19, 85.46, 76.17, 77.44, 76.87, 76.0, 75.07, 76.15, 77.14, 77.52, 76.68, 77.12, 76.74, 76.56, 76.67, 79.59]}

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
| `worst_gap_through_stop` | 0.0897673 | ±1% or ±0.0005 (wider) | 0.0898 | right |

## Question 12 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 3000000, "normal_spread_bps": 9.2, "participation": 0.05, "position_shares": 5789903, "price": 13.49, "stress_volume_factor": 0.37, "stressed_spread_bps": 136.6}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 38.5994 | ±0.5% | 38.5994 | right |
| `days_to_exit_stressed` | 104.323 | ±0.5% | 104.323 | right |
| `spread_cost_normal` | 35928.7 | ±0.5% | 35928.7 | right |
| `spread_cost_stressed` | 533463 | ±0.5% | 533463 | right |

## Question 13 (`MR-EX-01`): right

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["crisis", "crisis", "crisis", "crisis", "crisis", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "volatile", "volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "calm", "calm", "calm"], "returns": [0.02387, -0.02744, -0.02058, -0.00544, 0.03864, 0.00535, 0.0049, 0.01074, 0.02965, 0.00848, -0.00556, 0.0014, 0.00368, -0.00957, -0.00044, -0.00618, -0.00405, 0.00149, -0.00708, 0.00523, -0.03588, -0.01333, 0.00026, 0.01386, 0.02894, -0.03529, 0.01793, 0.0102, -0.00756, 0.01229, -0.01838, -0.00549, -0.00403, 0.00284, -0.00098, 0.00366, 0.00107, 0.0014]}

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
| `calm_mean` | -0.000925714 | ±1% or ±2e-05 (wider) | -0.000926 | right |
| `crisis_hit_rate` | 0.5 | ±1% or ±0.001 (wider) | 0.5 | right |
| `crisis_count` | 12 | ±1% or ±0.5 (wider) | 12 | right |
| `top_regime_pnl_share` | 2.47419 | ±1% or ±0.005 (wider) | 2.4742 | right |
| `best_regime` | "volatile" | exact | "volatile" | right |

## Question 14 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 37 (the first observation of the second regime) with the Chow F test on all 120 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 41 (the candidate index with the largest Chow F statistic in this sample) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 36, "n": 37, "sum_x": -5.0066, "sum_x2": 51.277381, "sum_xy": 23.41871, "sum_y": 9.4903, "sum_y2": 39.478435}, "from_break": {"first_index": 37, "last_index": 119, "n": 83, "sum_x": -19.6104, "sum_x2": 97.508977, "sum_xy": -39.11393, "sum_y": 30.9425, "sum_y2": 81.576199}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 37 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 116); for 2 numerator degrees of freedom the upper tail is (1 + 2F/116)^(-116/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 36 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 37 to 119 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 15.7971 | ±1% or ±0.01 (wider) | 15.797 | right |
| `break_p_value` | 8.56111e-07 | ±5% or ±0.002 (wider) | 8.6e-07 | right |
| `slope_before` | 0.4882 | ±1% or ±0.005 (wider) | 0.4882 | right |
| `slope_after` | -0.342427 | ±1% or ±0.005 (wider) | -0.3423 | right |
| `needs_search_adjusted_critical_values` | true | exact | true | right |

## Question 15 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 62 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using filtered probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.12, 0.052, 0.039, 0.021, 0.017, 0.035, 0.02, 0.019, 0.016, 0.022, 0.017, 0.016, 0.017, 0.018, 0.051, 0.052, 0.025, 0.019, 0.036, 0.061, 0.028, 0.022, 0.036, 0.023, 0.017, 0.019, 0.066, 0.997, 0.996, 1.0, 0.764, 0.885, 0.649, 1.0, 0.629, 0.324, 0.401, 0.143, 0.101, 0.058, 0.028, 0.018, 0.016, 0.025, 0.035, 0.021, 0.019, 0.022, 0.018, 0.026, 0.018, 0.02, 0.024, 0.021, 0.017, 0.016, 0.018, 0.036, 0.117, 0.112, 0.096, 0.039], "means": [0.0011, -0.0028], "returns": [-0.00583, 0.00563, -0.00501, 0.00202, 0.00245, -0.00714, 0.00097, -0.00207, 0.00161, -0.00433, 0.00185, -0.00014, 0.00449, 0.0051, 0.01186, -0.00694, 0.00088, 0.00426, 0.01004, -0.00861, -0.00056, 0.00557, 0.00984, -0.0019, 0.00227, -0.00275, 0.01292, -0.02734, -0.0198, -0.0313, -0.00616, 0.01677, 0.00939, 0.03474, 0.00186, 0.00661, 0.01373, 0.00209, 0.00966, -0.00482, 0.0035, 0.00211, 0.00082, -0.00526, -0.00651, 0.00329, -0.00172, -0.0038, 0.00405, 0.00832, 0.00033, -0.00298, 0.00747, -0.00257, 0.0019, 0.00245, 0.00541, 0.01013, 0.01436, 0.01109, -0.00752, 0.00368], "smoothed_p_state1": [0.03, 0.013, 0.008, 0.005, 0.005, 0.007, 0.004, 0.004, 0.004, 0.005, 0.004, 0.004, 0.005, 0.007, 0.014, 0.012, 0.006, 0.007, 0.012, 0.014, 0.008, 0.009, 0.016, 0.023, 0.055, 0.188, 0.614, 1.0, 1.0, 1.0, 0.976, 0.984, 0.976, 1.0, 0.341, 0.178, 0.13, 0.044, 0.026, 0.013, 0.006, 0.004, 0.004, 0.007, 0.008, 0.005, 0.004, 0.005, 0.004, 0.006, 0.004, 0.005, 0.005, 0.005, 0.004, 0.005, 0.012, 0.031, 0.056, 0.049, 0.042, 0.039], "transition": [[0.962, 0.038], [0.146, 0.854]], "vols": [0.0064, 0.0217]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 62 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.00645161, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.0322581 | ±1% or ±0.00645161 (wider) | 0.032258 | right |
| `backtest_uses_future_data` | false | exact | false | right |

## Question 16 (`MR-EX-03`): right

Tests: Check whether a stock-bond hedge's correlation has been stable.

<details><summary>The question as asked</summary>

```text
A portfolio relies on bonds hedging stocks. Over the last 180 days (days 0 to 179) the rate regime changed at day 91. For days 0 to 90 ('before') and days 91 to 179 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 89, "sum_x": -16.11, "sum_x2": 33.683494, "sum_xy": -9.589046, "sum_y": 9.847, "sum_y2": 8.089305}, "before": {"days": 91, "sum_x": -10.818, "sum_x2": 95.881586, "sum_xy": -14.575044, "sum_y": -17.822, "sum_y2": 23.701784}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 90 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 91 to 179 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 180 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.381785 | ±1% or ±0.005 (wider) | -0.3817 | right |
| `correlation_after` | -0.531954 | ±1% or ±0.005 (wider) | -0.532 | right |
| `correlation_whole_sample` | -0.403636 | ±1% or ±0.005 (wider) | -0.4036 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 17 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 3% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [100.43, 97.48, 96.91, 95.85, 97.2, 98.49, 94.48, 89.32, 89.62, 90.46, 90.24, 91.03, 90.97, 91.71, 91.52, 90.97, 88.4, 87.48, 86.11, 85.98, 86.46, 85.01, 84.0, 84.6, 84.43, 85.03, 84.29, 84.03, 85.03, 86.68, 88.49, 87.15], "high": [100.62, 100.26, 97.87, 97.7, 97.67, 98.9, 94.76, 89.39, 89.65, 90.59, 90.91, 91.06, 91.07, 91.99, 92.09, 91.82, 88.69, 88.52, 87.31, 86.51, 86.69, 86.88, 85.1, 85.08, 85.62, 85.48, 85.18, 84.78, 85.3, 86.76, 88.59, 88.01], "low": [99.8, 97.05, 96.52, 95.56, 94.71, 96.87, 92.89, 89.02, 89.23, 89.75, 89.93, 90.16, 90.58, 90.35, 91.44, 90.93, 87.06, 87.36, 85.6, 85.85, 85.55, 84.63, 83.97, 83.81, 83.83, 84.63, 83.94, 83.23, 83.97, 85.34, 87.24, 87.0], "open": [100.0, 100.07, 97.57, 97.04, 95.3, 97.0, 93.02, 89.15, 89.29, 90.05, 90.08, 90.4, 91.05, 90.85, 91.98, 91.51, 87.24, 88.31, 87.23, 86.1, 85.77, 86.86, 84.8, 83.92, 85.25, 84.65, 85.09, 83.83, 84.29, 85.4, 87.37, 87.95]}

Answer with one JSON object with exactly these keys:
- n_stops: a number. stops triggered (Graded right within 1% of the answer or 0.5, whichever is wider.)
- n_gapped: a number. stops filled at the open below the stop (Graded right within 1% of the answer or 0.5, whichever is wider.)
- worst_gap_through_stop: a number. largest shortfall, as a decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `n_stops` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `n_gapped` | 3 | ±1% or ±0.5 (wider) | 3 | right |
| `worst_gap_through_stop` | 0.027231 | ±1% or ±0.0005 (wider) | 0.0272 | right |

## Question 18 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 2000000, "normal_spread_bps": 19.0, "participation": 0.05, "position_shares": 1679930, "price": 25.79, "stress_volume_factor": 0.5, "stressed_spread_bps": 94.0}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 16.7993 | ±0.5% | 16.7993 | right |
| `days_to_exit_stressed` | 33.5986 | ±0.5% | 33.5986 | right |
| `spread_cost_normal` | 41159.1 | ±0.5% | 41159.1 | right |
| `spread_cost_stressed` | 203629 | ±0.5% | 203629 | right |
