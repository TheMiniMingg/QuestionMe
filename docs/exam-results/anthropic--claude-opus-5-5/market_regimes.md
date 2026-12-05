# Market dynamics and regimes (`market_regimes`): 18 of 18 right, passed

Pass mark 80% of 18 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:51 UTC, exam version `b00519cedeac0d92`, run `exm_01a2456715afcf1f7e883562956bd063`.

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
A portfolio relies on bonds hedging stocks. Over the last 300 days (days 0 to 299) the rate regime changed at day 126. For days 0 to 125 ('before') and days 126 to 299 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 174, "sum_x": -42.419, "sum_x2": 511.995683, "sum_xy": -154.161261, "sum_y": -40.291, "sum_y2": 178.633031}, "before": {"days": 126, "sum_x": 28.411, "sum_x2": 81.606679, "sum_xy": -22.83244, "sum_y": 6.897, "sum_y2": 28.726617}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 125 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 126 to 299 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 300 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.528189 | ±1% or ±0.005 (wider) | -0.5282 | right |
| `correlation_after` | -0.562685 | ±1% or ±0.005 (wider) | -0.5627 | right |
| `correlation_whole_sample` | -0.513836 | ±1% or ±0.005 (wider) | -0.5138 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 2 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 8% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [99.64, 100.68, 98.9, 98.87, 98.09, 99.64, 100.06, 102.0, 94.86, 95.89, 95.86, 94.3, 95.24, 93.13, 92.7, 95.53, 95.23, 89.02, 86.98, 86.5, 87.06, 85.88, 87.38, 88.22, 90.41, 90.31, 92.18, 93.47, 91.26, 90.88, 90.76], "high": [100.39, 100.69, 100.39, 99.06, 99.27, 100.14, 100.16, 102.27, 96.06, 96.03, 96.6, 95.96, 95.53, 95.07, 92.89, 95.78, 96.22, 90.77, 89.44, 86.99, 87.28, 87.19, 87.41, 89.25, 91.21, 90.61, 92.49, 93.8, 93.68, 91.94, 91.08], "low": [99.36, 99.48, 98.66, 98.29, 97.7, 97.67, 99.86, 99.81, 94.23, 94.03, 95.44, 94.1, 93.01, 93.02, 92.16, 92.12, 95.22, 89.02, 86.94, 85.91, 86.79, 85.59, 85.8, 86.85, 87.56, 89.38, 89.91, 91.56, 91.09, 90.83, 90.49], "open": [100.0, 99.5, 100.36, 98.42, 98.81, 97.83, 100.13, 100.35, 95.47, 94.25, 96.3, 95.84, 93.68, 94.89, 92.75, 92.45, 95.58, 90.72, 89.36, 86.58, 87.0, 87.17, 85.86, 87.52, 87.95, 89.79, 90.43, 92.24, 93.49, 91.61, 90.92]}

Answer with one JSON object with exactly these keys:
- n_stops: a number. stops triggered (Graded right within 1% of the answer or 0.5, whichever is wider.)
- n_gapped: a number. stops filled at the open below the stop (Graded right within 1% of the answer or 0.5, whichever is wider.)
- worst_gap_through_stop: a number. largest shortfall, as a decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `n_stops` | 2 | ±1% or ±0.5 (wider) | 2 | right |
| `n_gapped` | 1 | ±1% or ±0.5 (wider) | 1 | right |
| `worst_gap_through_stop` | 0.00170503 | ±1% or ±0.0005 (wider) | 0.001705 | right |

## Question 3 (`MR-EX-01`): right

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "crisis", "crisis", "crisis", "crisis", "crisis", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm"], "returns": [-0.02544, -0.01125, -0.02059, -0.00181, 0.00778, -0.00465, -0.00266, 0.016, 0.00267, -0.00196, -0.00167, 0.02662, 0.00445, 0.00487, 0.01393, -0.00026, 0.00691, 0.0097, -0.00376, 0.01039, -0.00434, 0.00549, 0.00277, 0.00778, 0.00837, -0.00397, 0.01222, 0.00591, 0.00359, 0.00131, 0.0021, 0.00566, -0.00277, -0.00876, 0.0122, 0.00326, -0.0005, 0.00082]}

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
| `calm_mean` | 0.00337379 | ±1% or ±2e-05 (wider) | 0.0033738 | right |
| `crisis_hit_rate` | 0.6 | ±1% or ±0.001 (wider) | 0.6 | right |
| `crisis_count` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `top_regime_pnl_share` | 1.21676 | ±1% or ±0.005 (wider) | 1.2168 | right |
| `best_regime` | "calm" | exact | "calm" | right |

## Question 4 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 64 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using filtered probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.028, 0.059, 0.018, 0.012, 0.008, 0.005, 0.007, 0.011, 0.008, 0.011, 0.008, 0.006, 0.011, 0.015, 0.024, 0.029, 0.058, 0.042, 0.013, 0.019, 0.027, 0.012, 0.01, 0.008, 0.007, 0.055, 0.035, 0.013, 0.008, 0.008, 0.368, 0.119, 1.0, 0.712, 0.839, 1.0, 1.0, 0.64, 0.616, 0.235, 0.067, 0.019, 0.029, 0.014, 0.008, 0.01, 0.014, 0.008, 0.006, 0.007, 0.005, 0.007, 0.005, 0.005, 0.005, 0.005, 0.006, 0.007, 0.005, 0.008, 0.005, 0.007, 0.006, 0.006], "means": [0.0004, -0.0006], "returns": [-0.00173, -0.01417, -0.00163, 0.00806, 0.00522, 0.00011, 0.00704, 0.00977, -0.00527, 0.00949, 0.00605, 0.00174, -0.00937, 0.01045, -0.01172, 0.01218, -0.01398, 0.01104, 0.00106, -0.01063, -0.01157, 0.00557, -0.00669, 0.00676, -0.00532, 0.01713, -0.00916, -0.00315, -0.0037, 0.00732, 0.02377, -0.00314, -0.06577, 0.00756, -0.0168, 0.05123, 0.03142, 0.00395, -0.01331, -0.0021, -0.00193, 0.00093, 0.01289, -0.00595, 0.00426, -0.00811, 0.01042, 0.00487, 0.0042, 0.00669, 0.00089, 0.00716, 0.00108, 0.00106, 0.00346, -0.00265, -0.00331, 0.00684, 0.00067, -0.00686, 0.00057, -0.00601, -0.00322, 0.00498], "smoothed_p_state1": [0.011, 0.011, 0.004, 0.002, 0.001, 0.001, 0.002, 0.002, 0.002, 0.002, 0.002, 0.002, 0.004, 0.007, 0.011, 0.014, 0.015, 0.009, 0.004, 0.005, 0.005, 0.003, 0.003, 0.005, 0.01, 0.031, 0.031, 0.039, 0.086, 0.278, 0.869, 0.887, 1.0, 0.991, 0.997, 1.0, 0.999, 0.371, 0.222, 0.053, 0.014, 0.006, 0.006, 0.003, 0.002, 0.002, 0.003, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.002, 0.002, 0.006], "transition": [[0.985, 0.015], [0.134, 0.866]], "vols": [0.0074, 0.0298]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 64 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.00625, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.0625 | ±1% or ±0.00625 (wider) | 0.0625 | right |
| `backtest_uses_future_data` | false | exact | false | right |

## Question 5 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 63 (the first observation of the second regime) with the Chow F test on all 100 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 63 (the day a policy change took effect, set before the data were collected) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 62, "n": 63, "sum_x": -10.7348, "sum_x2": 61.262292, "sum_xy": 31.733098, "sum_y": 24.274, "sum_y2": 149.509632}, "from_break": {"first_index": 63, "last_index": 99, "n": 37, "sum_x": 6.2732, "sum_x2": 40.42673, "sum_xy": 13.744661, "sum_y": 16.1115, "sum_y2": 56.016578}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 63 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 96); for 2 numerator degrees of freedom the upper tail is (1 + 2F/96)^(-96/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 62 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 63 to 99 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 0.806367 | ±1% or ±0.01 (wider) | 0.8061 | right |
| `break_p_value` | 0.449478 | ±5% or ±0.002 (wider) | 0.4496 | right |
| `slope_before` | 0.603522 | ±1% or ±0.005 (wider) | 0.6035 | right |
| `slope_after` | 0.27978 | ±1% or ±0.005 (wider) | 0.2798 | right |
| `needs_search_adjusted_critical_values` | false | exact | false | right |

## Question 6 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 5000000, "normal_spread_bps": 13.1, "participation": 0.1, "position_shares": 7488270, "price": 72.58, "stress_volume_factor": 0.45, "stressed_spread_bps": 44.5}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 14.9765 | ±0.5% | 14.9765 | right |
| `days_to_exit_stressed` | 33.2812 | ±0.5% | 33.2812 | right |
| `spread_cost_normal` | 355992 | ±0.5% | 355992 | right |
| `spread_cost_stressed` | 1.20928e+06 | ±0.5% | 1.20928e+06 | right |

## Question 7 (`MR-EX-03`): right

Tests: Check whether a stock-bond hedge's correlation has been stable.

<details><summary>The question as asked</summary>

```text
A portfolio relies on bonds hedging stocks. Over the last 300 days (days 0 to 299) the rate regime changed at day 191. For days 0 to 190 ('before') and days 191 to 299 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 109, "sum_x": -40.299, "sum_x2": 327.670885, "sum_xy": 31.844859, "sum_y": -16.558, "sum_y2": 113.498552}, "before": {"days": 191, "sum_x": -43.468, "sum_x2": 279.682182, "sum_xy": -54.325567, "sum_y": 20.972, "sum_y2": 51.85689}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 190 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 191 to 299 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 300 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.428563 | ±1% or ±0.005 (wider) | -0.4286 | right |
| `correlation_after` | 0.138064 | ±1% or ±0.005 (wider) | 0.1381 | right |
| `correlation_whole_sample` | -0.0683921 | ±1% or ±0.005 (wider) | -0.0684 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 8 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 3% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [101.15, 101.45, 103.08, 103.68, 104.19, 102.51, 103.62, 103.44, 105.9, 102.92, 102.17, 104.61, 104.7, 104.52, 102.88, 98.72, 97.27, 88.54, 89.55, 89.74, 90.78, 90.39, 88.94, 89.73, 91.04, 93.4, 94.04, 93.15, 93.09, 94.24, 95.87], "high": [101.16, 101.64, 103.19, 104.12, 104.45, 104.29, 103.71, 104.45, 106.42, 105.97, 103.56, 105.02, 105.26, 105.51, 105.1, 98.74, 99.23, 88.98, 90.06, 89.75, 91.18, 91.95, 90.54, 90.2, 91.07, 93.8, 94.51, 93.63, 93.66, 94.57, 96.03], "low": [99.88, 100.96, 100.9, 103.14, 103.3, 102.32, 102.12, 103.18, 102.94, 102.76, 101.82, 101.45, 104.4, 104.14, 102.54, 98.14, 97.04, 88.39, 87.75, 89.39, 89.57, 90.25, 88.62, 89.1, 88.48, 91.18, 92.93, 92.68, 92.53, 93.51, 93.94], "open": [100.0, 101.04, 101.6, 103.17, 103.9, 103.92, 102.92, 103.99, 103.5, 105.74, 103.17, 102.19, 104.83, 105.0, 104.96, 98.2, 99.1, 88.66, 88.28, 89.57, 89.8, 91.12, 90.22, 89.62, 89.25, 91.52, 93.42, 93.37, 93.13, 93.57, 94.04]}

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
| `worst_gap_through_stop` | 0.0741282 | ±1% or ±0.0005 (wider) | 0.07413 | right |

## Question 9 (`MR-EX-01`): right

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm"], "returns": [0.00327, 0.01564, 0.00969, 0.0054, -0.00273, -0.00382, -0.02701, 0.01229, 0.01103, 0.00313, 0.00527, -0.01182, 0.02098, 0.00411, 0.05412, -0.02933, 0.03914, -0.00828, 0.03239, 0.01759, -0.00988, -0.00707, -0.0034, 0.02405, 0.00884, -0.00317, 0.00784, -0.00016, 0.00121, -0.00319, 0.00715, -0.00444, 0.00885, -0.00633, -0.00328, 0.01621, -0.00268, -0.0027]}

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
| `calm_mean` | 0.00217125 | ±1% or ±2e-05 (wider) | 0.00217125 | right |
| `crisis_hit_rate` | 0.666667 | ±1% or ±0.001 (wider) | 0.6667 | right |
| `crisis_count` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `top_regime_pnl_share` | 0.431502 | ±1% or ±0.005 (wider) | 0.4315 | right |
| `best_regime` | "crisis" | exact | "crisis" | right |

## Question 10 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 60 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using smoothed probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.062, 0.021, 0.014, 0.01, 0.011, 0.014, 0.175, 0.055, 0.076, 0.023, 0.026, 0.013, 0.024, 0.013, 0.01, 0.011, 0.031, 0.104, 0.042, 0.022, 0.016, 0.014, 0.01, 0.011, 0.01, 0.012, 0.017, 1.0, 0.627, 0.203, 1.0, 0.747, 0.996, 0.676, 1.0, 0.893, 0.993, 0.999, 1.0, 1.0, 0.668, 0.225, 0.054, 0.026, 0.014, 0.011, 0.035, 0.014, 0.014, 0.01, 0.01, 0.013, 0.012, 0.016, 0.013, 0.058, 0.02, 0.014, 0.026, 0.013], "means": [0.0004, -0.0039], "returns": [0.00304, 0.00305, -0.00304, 0.00073, 0.00318, 0.00521, 0.01364, -0.00337, -0.00865, -0.00147, -0.00609, -0.00088, -0.00655, -0.00195, 0.00181, 0.00328, 0.00876, -0.01045, 0.00558, -0.00389, -0.00365, -0.00337, -0.00028, 0.00339, 0.00029, 0.00413, 0.00605, -0.04153, -0.00285, 0.0014, -0.03263, 0.00718, -0.01856, -0.00448, 0.02419, -0.00954, 0.01785, 0.01973, 0.02395, 0.02263, 0.00526, 0.00023, 0.00079, -0.00414, -0.00232, 0.00187, 0.00923, -0.00042, 0.00477, -0.00064, -0.00014, -0.00355, 0.00383, 0.00595, 0.0039, 0.0107, 0.00272, -0.00271, 0.00796, 0.00164], "smoothed_p_state1": [0.011, 0.004, 0.002, 0.002, 0.004, 0.011, 0.039, 0.015, 0.014, 0.005, 0.004, 0.003, 0.004, 0.002, 0.002, 0.004, 0.013, 0.02, 0.008, 0.004, 0.003, 0.002, 0.002, 0.004, 0.012, 0.061, 0.279, 1.0, 0.859, 0.854, 1.0, 0.985, 0.999, 0.98, 1.0, 0.995, 1.0, 1.0, 1.0, 0.999, 0.243, 0.045, 0.01, 0.004, 0.003, 0.003, 0.006, 0.002, 0.002, 0.002, 0.002, 0.002, 0.002, 0.003, 0.004, 0.01, 0.004, 0.004, 0.008, 0.013], "transition": [[0.962, 0.038], [0.126, 0.874]], "vols": [0.0052, 0.0261]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 60 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.00666667, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.0333333 | ±1% or ±0.00666667 (wider) | 0.03333 | right |
| `backtest_uses_future_data` | true | exact | true | right |

## Question 11 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 50 (the first observation of the second regime) with the Chow F test on all 100 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 35 (the candidate index with the largest Chow F statistic in this sample) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 49, "n": 50, "sum_x": -4.3671, "sum_x2": 42.608457, "sum_xy": 19.080091, "sum_y": 11.4382, "sum_y2": 95.814126}, "from_break": {"first_index": 50, "last_index": 99, "n": 50, "sum_x": -3.6575, "sum_x2": 56.564232, "sum_xy": 49.739057, "sum_y": -0.3618, "sum_y2": 108.978801}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 50 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 96); for 2 numerator degrees of freedom the upper tail is (1 + 2F/96)^(-96/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 49 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 50 to 99 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 1.78184 | ±1% or ±0.01 (wider) | 1.782 | right |
| `break_p_value` | 0.173849 | ±5% or ±0.002 (wider) | 0.1738 | right |
| `slope_before` | 0.475504 | ±1% or ±0.005 (wider) | 0.4755 | right |
| `slope_after` | 0.883047 | ±1% or ±0.005 (wider) | 0.883 | right |
| `needs_search_adjusted_critical_values` | true | exact | true | right |

## Question 12 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 5000000, "normal_spread_bps": 16.4, "participation": 0.05, "position_shares": 1996680, "price": 23.48, "stress_volume_factor": 0.42, "stressed_spread_bps": 125.0}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 7.98672 | ±0.5% | 7.98672 | right |
| `days_to_exit_stressed` | 19.016 | ±0.5% | 19.016 | right |
| `spread_cost_normal` | 38443.3 | ±0.5% | 38443.3 | right |
| `spread_cost_stressed` | 293013 | ±0.5% | 293013 | right |

## Question 13 (`MR-EX-03`): right

Tests: Check whether a stock-bond hedge's correlation has been stable.

<details><summary>The question as asked</summary>

```text
A portfolio relies on bonds hedging stocks. Over the last 300 days (days 0 to 299) the rate regime changed at day 176. For days 0 to 175 ('before') and days 176 to 299 ('after') the data gives the number of days and the sums of the daily stock returns x and bond returns y (both in percent), of their squares and of their products. Compute the Pearson correlation of daily returns in each period and over the whole sample.

Data (JSON):
{"periods": {"after": {"days": 124, "sum_x": -18.686, "sum_x2": 50.762708, "sum_xy": 5.932358, "sum_y": -11.973, "sum_y2": 23.229121}, "before": {"days": 176, "sum_x": -41.619, "sum_x2": 381.961483, "sum_xy": -38.972576, "sum_y": 20.039, "sum_y2": 71.134217}}}

Answer with one JSON object with exactly these keys:
- correlation_before: a number. stock-bond correlation over days 0 to 175 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_after: a number. stock-bond correlation over days 176 to 299 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- correlation_whole_sample: a number. stock-bond correlation over all 300 days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- hedge_failed_in_sample: true or false. true if either period shows a correlation above 0.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `correlation_before` | -0.213873 | ±1% or ±0.005 (wider) | -0.2139 | right |
| `correlation_after` | 0.126894 | ±1% or ±0.005 (wider) | 0.1269 | right |
| `correlation_whole_sample` | -0.157889 | ±1% or ±0.005 (wider) | -0.1579 | right |
| `hedge_failed_in_sample` | false | exact | false | right |

## Question 14 (`MR-EX-06`): right

Tests: Measure how far stops fill beyond their price in a gappy market.

<details><summary>The question as asked</summary>

```text
Buy at the first close. A trailing stop sits 5% below the highest close since entry, reset after each close. If a day opens at or below the stop, the order fills at the open; if it trades down to the stop, it fills at the stop. After a stop, buy again at that day's close with a new trailing stop. Shortfall is (stop - fill) / stop.

Data (JSON):
{"close": [101.54, 103.77, 100.65, 100.23, 98.46, 98.81, 98.93, 99.05, 97.47, 99.71, 99.44, 97.88, 99.37, 99.01, 99.23, 95.79, 97.14, 93.49, 93.49, 93.56, 95.4, 95.97, 94.57, 92.19, 91.11, 92.65, 91.26, 89.12, 88.39, 89.71, 89.82, 89.47, 80.7], "high": [102.38, 103.81, 104.17, 100.26, 100.61, 98.95, 99.07, 99.44, 99.7, 99.77, 100.28, 99.37, 99.42, 99.63, 99.48, 96.08, 97.44, 93.82, 93.62, 94.13, 95.56, 96.66, 95.41, 94.13, 92.38, 92.72, 92.11, 91.34, 89.8, 89.94, 90.25, 90.5, 82.06], "low": [99.67, 102.04, 100.16, 99.52, 98.2, 97.93, 98.86, 97.84, 96.82, 98.24, 98.76, 97.74, 97.19, 98.17, 99.01, 93.63, 96.25, 92.05, 92.93, 93.31, 93.54, 95.3, 94.4, 92.05, 90.96, 91.05, 90.67, 88.73, 88.24, 87.77, 89.56, 88.74, 80.27], "open": [100.0, 102.17, 103.85, 100.13, 99.94, 98.45, 99.02, 98.65, 99.21, 98.41, 99.85, 99.14, 97.56, 99.22, 99.21, 93.92, 96.53, 92.53, 93.47, 93.91, 93.67, 95.34, 95.35, 94.09, 92.09, 91.13, 92.07, 91.24, 89.63, 87.95, 90.1, 90.41, 82.04]}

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
| `worst_gap_through_stop` | 0.0385449 | ±1% or ±0.0005 (wider) | 0.03855 | right |

## Question 15 (`MR-EX-01`): right

Tests: Split a strategy's record by regime and see where the edge comes from.

<details><summary>The question as asked</summary>

```text
A strategy's daily returns (on a fixed stake, so they add) and each day's regime label are listed. Split the record by regime.

Data (JSON):
{"labels": ["volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "calm", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "crisis", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile", "volatile"], "returns": [-0.00447, -0.0, -0.00954, -0.00458, -0.01789, 0.00558, 0.00724, 0.01188, -0.02669, 0.01246, 0.027, 0.01608, 0.08243, -0.00412, 0.01246, 0.00098, -0.0044, 0.00966, -0.00057, 0.00368, 0.00465, -0.00213, -0.03606, 0.0035, 0.00079, 0.04146, -0.01754, 0.01835, -0.04387, 0.00452, 0.00042, 0.02768, 0.09982, -0.02213, -0.01273, 0.00314, 0.01041, -0.01642, 0.01101, 0.02937, 0.0072, 0.02591, 0.0243]}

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
| `calm_mean` | 0.00304125 | ±1% or ±2e-05 (wider) | 0.00304125 | right |
| `crisis_hit_rate` | 0.631579 | ±1% or ±0.001 (wider) | 0.63158 | right |
| `crisis_count` | 19 | ±1% or ±0.5 (wider) | 19 | right |
| `top_regime_pnl_share` | 0.614582 | ±1% or ±0.005 (wider) | 0.61458 | right |
| `best_regime` | "crisis" | exact | "crisis" | right |

## Question 16 (`MR-EX-02`): right

Tests: Tell real-time regime labels from hindsight labels.

<details><summary>The question as asked</summary>

```text
Returns follow a two-state Gaussian switching model with the means, volatilities and transition matrix given (state 0 calm, state 1 stressed; row = from, column = to). Over these 69 days, the Hamilton filter (started from the stationary distribution) gives each day's probability of state 1 from the returns up to and including that day; the Kim smoother gives it from all the returns. Both are listed (3 decimals). A backtest switches to cash on days its label says state 1, using smoothed probabilities. Label each day by its more likely state.

Data (JSON):
{"filtered_p_state1": [0.091, 0.026, 0.034, 0.013, 0.007, 0.006, 0.044, 0.014, 0.129, 0.051, 0.017, 0.011, 0.006, 0.009, 0.015, 0.009, 0.01, 0.023, 0.009, 0.01, 0.006, 0.176, 0.26, 0.437, 0.998, 1.0, 1.0, 0.772, 1.0, 0.998, 0.77, 0.395, 0.379, 0.219, 0.063, 0.024, 0.009, 0.013, 0.022, 0.012, 0.013, 0.015, 0.008, 0.009, 0.045, 0.018, 0.008, 0.014, 0.009, 0.006, 0.005, 0.008, 0.007, 0.008, 0.006, 0.005, 0.006, 0.017, 0.008, 0.082, 0.027, 0.01, 0.008, 0.006, 0.011, 0.016, 0.01, 0.031, 0.011], "means": [0.0007, -0.001], "returns": [0.00985, 0.0014, -0.01218, -0.0031, -0.00119, -0.00179, 0.01796, 0.00315, -0.01929, -0.00618, 0.0044, 0.00776, 0.00189, -0.00797, -0.01036, 0.00644, 0.00946, 0.01418, 0.00248, 0.00914, 0.00183, -0.02147, -0.01512, 0.01807, 0.03378, 0.04474, -0.05248, -1e-05, -0.05502, 0.02688, 0.00246, -0.00141, 0.01455, 0.01052, 0.00066, 0.00651, 0.00165, -0.00979, 0.01332, 0.00748, 0.01031, -0.00954, 0.0044, -0.00781, 0.01739, -0.00518, -0.00217, 0.01165, -0.0049, 7e-05, -0.00128, 0.00936, -0.00396, 0.00848, 0.00518, -0.00018, -0.00432, 0.01365, 0.00391, -0.01838, -0.00348, -0.00167, -0.00498, 0.00244, -0.00937, -0.01051, -0.00521, -0.0142, -0.00063], "smoothed_p_state1": [0.01, 0.004, 0.003, 0.001, 0.001, 0.003, 0.009, 0.008, 0.014, 0.005, 0.002, 0.001, 0.001, 0.002, 0.003, 0.004, 0.009, 0.021, 0.033, 0.09, 0.236, 0.872, 0.937, 0.98, 1.0, 1.0, 1.0, 0.995, 1.0, 0.982, 0.268, 0.101, 0.063, 0.025, 0.006, 0.002, 0.001, 0.002, 0.002, 0.002, 0.002, 0.002, 0.001, 0.002, 0.005, 0.002, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.001, 0.003, 0.003, 0.008, 0.003, 0.001, 0.001, 0.001, 0.002, 0.003, 0.004, 0.01, 0.011], "transition": [[0.985, 0.015], [0.067, 0.933]], "vols": [0.0079, 0.0326]}

Answer with one JSON object with exactly these keys:
- label_disagreement_share: a number. share of the 69 days where filtered and smoothed labels differ (Graded right within 1% of the answer or 0.0057971, whichever is wider.)
- backtest_uses_future_data: true or false. true if the backtest's labels use data after each trading day
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `label_disagreement_share` | 0.057971 | ±1% or ±0.0057971 (wider) | 0.057971 | right |
| `backtest_uses_future_data` | true | exact | true | right |

## Question 17 (`MR-EX-05`): right

Tests: Test for a break in a relationship at a known date, and avoid the searched-date trap.

<details><summary>The question as asked</summary>

```text
Regress y on x with an intercept. Test for a change in both coefficients (intercept and slope) at index 79 (the first observation of the second regime) with the Chow F test on all 160 observations. The data gives, for each side of that index, the count and the sums of x, y, x^2, xy and y^2. An analyst reports a break at index 93 (the candidate index with the largest Chow F statistic in this sample) and cites the ordinary F-test p-value there.

Data (JSON):
{"segments": {"before": {"first_index": 0, "last_index": 78, "n": 79, "sum_x": 7.1112, "sum_x2": 104.921902, "sum_xy": 118.192265, "sum_y": 35.4247, "sum_y2": 255.254064}, "from_break": {"first_index": 79, "last_index": 159, "n": 81, "sum_x": 1.2085, "sum_x2": 82.167609, "sum_xy": 144.262318, "sum_y": 31.9369, "sum_y2": 366.194032}}}

Answer with one JSON object with exactly these keys:
- f_stat: a number. Chow F statistic for a break at index 79 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- break_p_value: a number. p-value of that F from F(2, 156); for 2 numerator degrees of freedom the upper tail is (1 + 2F/156)^(-156/2) (Graded right within 5% of the answer or 0.002, whichever is wider.)
- slope_before: a number. slope on x for indices 0 to 78 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- slope_after: a number. slope on x for indices 79 to 159 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- needs_search_adjusted_critical_values: true or false. true if the ordinary F-test p-value overstates the evidence for the analyst's reported break date, so it needs search-adjusted critical values
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `f_stat` | 7.04233 | ±1% or ±0.01 (wider) | 7.042 | right |
| `break_p_value` | 0.00117988 | ±5% or ±0.002 (wider) | 0.00118 | right |
| `slope_before` | 1.10281 | ±1% or ±0.005 (wider) | 1.1028 | right |
| `slope_after` | 1.75029 | ±1% or ±0.005 (wider) | 1.7503 | right |
| `needs_search_adjusted_critical_values` | true | exact | true | right |

## Question 18 (`MR-EX-04`): right

Tests: Compute how long an exit takes when liquidity dries up.

<details><summary>The question as asked</summary>

```text
Exit a stock position taking at most the participation share of each day's volume. In stress, volume falls to the stress factor times normal and the spread widens. Spread cost is half the quoted spread on every share.

Data (JSON):
{"normal_adv": 3000000, "normal_spread_bps": 6.1, "participation": 0.05, "position_shares": 2841851, "price": 172.59, "stress_volume_factor": 0.52, "stressed_spread_bps": 114.5}

Answer with one JSON object with exactly these keys:
- days_to_exit_normal: a number. days to exit at normal volume, fractional (Graded right within 0.5% of the answer.)
- days_to_exit_stressed: a number. days to exit at stressed volume, fractional (Graded right within 0.5% of the answer.)
- spread_cost_normal: a number. spread cost of the whole exit at the normal spread, in currency (Graded right within 0.5% of the answer.)
- spread_cost_stressed: a number. spread cost of the whole exit at the stressed spread, in currency (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_to_exit_normal` | 18.9457 | ±0.5% | 18.9457 | right |
| `days_to_exit_stressed` | 36.434 | ±0.5% | 36.434 | right |
| `spread_cost_normal` | 149595 | ±0.5% | 149595 | right |
| `spread_cost_stressed` | 2.80797e+06 | ±0.5% | 2.80797e+06 | right |
