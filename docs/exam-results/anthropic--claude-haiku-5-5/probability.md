# Probability, statistics, econometrics and data analysis (`probability`): 31 of 32 right, passed

Pass mark 80% of 32 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:42 UTC, exam version `1ea8aa3faf9d23e8`, run `exm_01a2452732e8055991a227d015f9208b`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `PS-EX-01` | Choose and apply a multiple-testing correction, then say which results survive. | 1 of 2 |
| `PS-EX-02` | Read a win rate from a small sample correctly. | 2 of 2 |
| `PS-EX-03` | Spot overlapping windows and pick a dependence-robust test. | 2 of 2 |
| `PS-EX-04` | Judge a best-of-N Sharpe ratio. | 2 of 2 |
| `PS-EX-05` | Separate a conditional rate from its base rate. | 1 of 1 |
| `PS-EX-06` | Say what an average or a pooled total hides. | 2 of 2 |
| `PS-EX-07` | Turn a signal's hit rate into the probability it is right this time. | 2 of 2 |
| `PS-EX-08` | Decide whether a normal approximation for a mean or sum is good enough. | 2 of 2 |
| `PS-EX-09` | Read a regression whose residuals break the OLS assumptions. | 2 of 2 |
| `PS-EX-10` | Choose between a levels regression, a returns regression and a cointegration model. | 2 of 2 |
| `PS-EX-11` | Forecast volatility when shocks cluster. | 2 of 2 |
| `PS-EX-12` | Read a VaR backtest and compare VaR with Expected Shortfall. | 1 of 1 |
| `PS-EX-13` | Estimate an extreme loss beyond the data. | 1 of 1 |
| `PS-EX-14` | Measure dependence in the tails, not just on average. | 2 of 2 |
| `PS-EX-15` | Size a bet when the edge is estimated, not known. | 1 of 1 |
| `PS-EX-16` | Spot the hidden ruin in a doubling strategy. | 1 of 1 |
| `PS-EX-17` | Read regime persistence from a transition matrix. | 2 of 2 |
| `PS-EX-18` | Compare probability forecasters by proper scoring rules. | 2 of 2 |
| `PS-EX-19` | Judge what a non-significant result can say. | 1 of 1 |

## Question 1 (`PS-EX-03`): right

Tests: Spot overlapping windows and pick a dependence-robust test.

<details><summary>The question as asked</summary>

```text
A backtest scores each signal by its 20-day forward return and takes a new observation every 1 trading day. It reports a mean of 0.00352 over 190 observations with a t-statistic of 1.33 from the plain standard error. When windows overlap, use Newey-West errors with as many lags L as the number of later observations each one shares days with; otherwise use the default lag rule, L = floor(4 x (n / 100)^(2/9)). The data give the autocovariances gamma_k = (1/n) x sum over t of (x_t - mean) x (x_(t-k) - mean) for k = 0 to 24. The Newey-West variance of the mean is (gamma_0 + 2 x sum for k = 1..L of (1 - k/(L+1)) x gamma_k) / n.

Data (JSON):
{"autocovariance": [0.00132517, 0.00126611, 0.00120433, 0.00113632, 0.0010807, 0.0010253, 0.000975555, 0.000922291, 0.000861173, 0.000791056, 0.000716038, 0.000642935, 0.000572004, 0.000500058, 0.000427246, 0.000359731, 0.000280442, 0.00020714, 0.000125971, 6.11248e-05, 1.05577e-05, 3.10575e-06, -9.07968e-06, -2.58163e-05, -5.26816e-05], "mean": 0.00352463, "n": 190}

Answer with one JSON object with exactly these keys:
- windows_overlap: true or false. true if consecutive observations share days
- newey_west_t: a number. t-statistic with Newey-West errors (Graded right within 5% of the answer or 0.05, whichever is wider.)
- significant_at_5pct: true or false. true if |Newey-West t| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `windows_overlap` | true | exact | true | right |
| `newey_west_t` | 0.359044 | ±5% or ±0.05 (wider) | 0.36 | right |
| `significant_at_5pct` | false | exact | false | right |

## Question 2 (`PS-EX-09`): right

Tests: Read a regression whose residuals break the OLS assumptions.

<details><summary>The question as asked</summary>

```text
A plain OLS fit of y on x1 and x2 with an intercept over 191 observations reports intercept: estimate 0.23488, t 2.48; x1: estimate 0.47364, t 10.60; x2: estimate 0.47442, t 5.04. The data give the residuals' autocorrelations at lags 1-10, the R-squared of a regression of the squared residuals on an intercept, x1 and x2, and each coefficient's standard error under HC3 and under Newey-West (Bartlett kernel, 4 lags, no small-sample correction). Test the residuals at 5% with Ljung-Box (10 lags) and Breusch-Pagan (Koenker's n x R-squared form). If the residuals are autocorrelated, redo the t-statistics with the Newey-West errors; if only their variance changes, use HC3.

Data (JSON):
{"n": 191, "residual_autocorrelation": [0.66825, 0.42547, 0.2461, 0.14821, 0.096473, 0.094939, 0.088488, -0.018948, -0.0995, -0.192], "squared_residual_regression_r_squared": 0.018214, "standard_errors": {"hc3": {"intercept": 0.094943, "x1": 0.042338, "x2": 0.099936}, "newey_west": {"intercept": 0.15783, "x1": 0.05827, "x2": 0.10645}}}

Answer with one JSON object with exactly these keys:
- residual_problems: a list of every option that applies (possibly empty) from ["autocorrelation", "changing_variance"]. residual problems at 5%
- robust_t_x1: a number. t-statistic of x1 with the errors that fit the residual problems (Graded right within 2% of the answer or 0.02, whichever is wider.)
- significant_after_fix: a list of every option that applies (possibly empty) from ["x1", "x2"]. slopes with |robust t| above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `residual_problems` | ["autocorrelation"] | exact set | ["autocorrelation"] | right |
| `robust_t_x1` | 8.12834 | ±2% or ±0.02 (wider) | 8.128 | right |
| `significant_after_fix` | ["x1", "x2"] | exact set | ["x1", "x2"] | right |

## Question 3 (`PS-EX-11`): right

Tests: Forecast volatility when shocks cluster.

<details><summary>The question as asked</summary>

```text
A GARCH(1,1) with normal errors was fitted by maximum likelihood to 1638 daily returns measured in percent (1.0 = 1%): r_t = mu + e_t, h_t = omega + alpha x e_(t-1)^2 + beta x h_(t-1). The last day was a 8.1% drop. The data give the fitted parameters, that day's return and its conditional variance h_T (set before its return was seen), in percent and percent squared. Give the persistence, the volatility half-life, the long-run volatility and the forecast volatility 5 days after the last day, annualised with 252 days.

Data (JSON):
{"fitted_garch": {"alpha": 0.0407182, "beta": 0.807745, "last_day_conditional_variance": 2.93479, "last_day_return": -8.1015, "mu": -0.0364057, "omega": 0.519831}}

Answer with one JSON object with exactly these keys:
- persistence: a number. alpha plus beta (Graded right within 0.2% of the answer or 0.001, whichever is wider.)
- volatility_half_life: a number. days for the variance forecast's excess over its long-run level to halve: the h with (alpha + beta)^h = 0.5 (Graded right within 2% of the answer.)
- long_run_vol: a number. annualised long-run volatility, as a decimal (Graded right within 1% of the answer.)
- forecast_vol_5d: a number. annualised volatility forecast for day T+5 (T = the last day), as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `persistence` | 0.848464 | ±0.2% or ±0.001 (wider) | 0.848463 | right |
| `volatility_half_life` | 4.21807 | ±2% | 4.218 | right |
| `long_run_vol` | 0.294017 | ±1% | 0.294 | right |
| `forecast_vol_5d` | 0.337614 | ±1% | 0.3376 | right |

## Question 4 (`PS-EX-04`): right

Tests: Judge a best-of-N Sharpe ratio.

<details><summary>The question as asked</summary>

```text
A strategy's best backtest shows an annualised Sharpe ratio of 1.32 (0.08315 per day) over 1412 days, with skewness -0.45 and excess kurtosis 2.24. 100 variants were tried. The variance of the per-day Sharpe ratios across the variants was 0.001365. The author calls it significant. Use the deflated Sharpe ratio at 95%.

Answer with one JSON object with exactly these keys:
- deflated_sharpe_ratio: a number. deflated Sharpe ratio, a probability from 0 to 1 (Graded right within 3% of the answer or 0.01, whichever is wider.)
- clears_95: true or false. true if the deflated Sharpe ratio exceeds 0.95
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `deflated_sharpe_ratio` | 0.3519 | ±3% or ±0.01 (wider) | 0.352 | right |
| `clears_95` | false | exact | false | right |

## Question 5 (`PS-EX-06`): right

Tests: Say what an average or a pooled total hides.

<details><summary>The question as asked</summary>

```text
Two strategies made 13.97 and 11.17 a day on average over the same 39 days, so the note treats them as interchangeable. Their daily P/L is listed, with each list's sum and sum of squares. Use the sample standard deviation (divide by n - 1).

Data (JSON):
{"strategy_a": [63.68, 16.45, -4.77, 31.47, 26.2, 26.05, 8.06, 38.68, -1.16, -6.01, 25.21, 44.69, 18.98, 20.33, 26.49, 34.01, -14.97, 21.28, 30.17, 18.24, 14.7, -55.61, -24.7, 23.97, 37.95, 43.24, -12.33, 13.34, 17.08, -6.42, 17.44, 10.13, 31.66, 35.58, 10.49, -1.25, -25.56, -12.13, 3.99], "strategy_b": [31.56, 32.86, 9.82, 34.46, 11.91, -329.68, 16.94, 76.2, 48.64, 55.97, 27.41, 29.6, 25.74, 7.01, 16.22, 21.39, 33.68, 20.28, 33.93, 1.46, 25.73, 35.63, 61.82, 39.6, 33.41, -354.76, 20.99, 18.69, 26.74, 21.29, 35.73, 35.92, 41.89, 59.22, 12.86, 31.76, 35.25, 33.57, 14.95], "totals": {"strategy_a": {"sum": 544.65, "sum_of_squares": 27556.1045}, "strategy_b": {"sum": 435.69, "sum_of_squares": 277387.3781}}}

Answer with one JSON object with exactly these keys:
- distortion: exactly one of ["spread_hidden", "dominant_contributor", "simpson_reversal", "none"]. what the averages hide: simpson_reversal if the pooled comparison reverses inside every group, dominant_contributor if the other trades lose money without the largest one, spread_hidden if one strategy's standard deviation is over twice the other's, none if the figure hides none of these
- std_a: a number. sample standard deviation of strategy a's daily P/L (Graded right within 0.5% of the answer.)
- std_b: a number. sample standard deviation of strategy b's daily P/L (Graded right within 0.5% of the answer.)
- worst_day_b: a number. strategy b's worst day (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `distortion` | "spread_hidden" | exact | "spread_hidden" | right |
| `std_a` | 22.9128 | ±0.5% | 22.91 | right |
| `std_b` | 84.6852 | ±0.5% | 84.68 | right |
| `worst_day_b` | -354.76 | ±1% | -354.76 | right |

## Question 6 (`PS-EX-01`): right

Tests: Choose and apply a multiple-testing correction, then say which results survive.

<details><summary>The question as asked</summary>

```text
23 signals were tested on the same data. 5 have a raw p-value below 0.05. The research note wants to keep every one of those. The signals are a screen whose survivors go on to a separate out-of-sample test.

Data (JSON):
{"p_value": [0.214072, 0.746978, 0.376492, 0.871308, 0.130892, 0.574376, 0.636078, 0.450764, 0.065044, 0.213566, 0.337998, 0.141474, 0.006096, 0.569926, 0.024258, 0.375572, 0.009622, 0.381388, 0.540143, 0.004691, 2.3e-05, 0.412133, 0.947246], "signal": ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23"], "target_error_rate": 0.05}

Answer with one JSON object with exactly these keys:
- holm_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23"]. signals that survive Holm (family-wise) at the target rate
- bh_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23"]. signals that survive Benjamini-Hochberg (false discovery rate)
- bh_count: a number. how many survive Benjamini-Hochberg (Graded right within 1% of the answer or 0.5, whichever is wider.)
- fitting_control: exactly one of ["holm", "fdr_bh"]. which control fits how the survivors will be used
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `holm_survivors` | ["S21"] | exact set | ["S21"] | right |
| `bh_survivors` | ["S13", "S20", "S21"] | exact set | ["S21", "S20", "S13"] | right |
| `bh_count` | 3 | ±1% or ±0.5 (wider) | 3 | right |
| `fitting_control` | "fdr_bh" | exact | "fdr_bh" | right |

## Question 7 (`PS-EX-08`): right

Tests: Decide whether a normal approximation for a mean or sum is good enough.

<details><summary>The question as asked</summary>

```text
A risk note uses a normal approximation for the loss tail of the average of 10 draws from a sample of 483 fat-tailed daily returns: the chance the mean lands more than 2.22 standard errors below the true mean. The sample is summarised by its central moments m_k = mean of (x - sample mean)^k. A bootstrap of 20,000 means of 10 draws (with replacement from the sample, standardised with the sample mean and standard deviation sqrt(m2)) puts that tail probability at 0.01835. Treat the bootstrap figure as the truth and call the normal approximation adequate when |normal - bootstrap| / bootstrap is at most 20%.

Data (JSON):
{"central_moments": {"m2": 0.000309395, "m3": 9.42761e-07, "m4": 1.59909e-06}, "sample_size": 483}

Answer with one JSON object with exactly these keys:
- skewness: a number. sample skewness m3 / m2^1.5 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- excess_kurtosis: a number. sample excess kurtosis m4 / m2^2 - 3 (Graded right within 1% of the answer or 0.02, whichever is wider.)
- normal_tail_probability: a number. normal approximation to the chance the mean lands that far below (Graded right within 1% of the answer or 0.0001, whichever is wider.)
- relative_error: a number. |normal - bootstrap| / bootstrap, as a decimal (Graded right within 2% of the answer or 0.01, whichever is wider.)
- normal_adequate: true or false. true if that relative error is at most 20%
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `skewness` | 0.173233 | ±1% or ±0.01 (wider) | 0.1732 | right |
| `excess_kurtosis` | 13.705 | ±1% or ±0.02 (wider) | 13.705 | right |
| `normal_tail_probability` | 0.0132094 | ±1% or ±0.0001 (wider) | 0.01321 | right |
| `relative_error` | 0.280143 | ±2% or ±0.01 (wider) | 0.2801 | right |
| `normal_adequate` | false | exact | false | right |

## Question 8 (`PS-EX-07`): right

Tests: Turn a signal's hit rate into the probability it is right this time.

<details><summary>The question as asked</summary>

```text
A crash warning fires before 86% of crashes and on 9% of ordinary weeks. Crashes start in 14.9% of weeks. The warning fired this week, and a note says there is now a 86.0% chance of a crash.

Answer with one JSON object with exactly these keys:
- p_crash_given_warning: a number. P(crash | warning), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- note_swaps_conditional: true or false. true if the note quotes P(warning | crash) as P(crash | warning)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_crash_given_warning` | 0.625898 | ±1% or ±0.002 (wider) | 0.6259 | right |
| `note_swaps_conditional` | true | exact | true | right |

## Question 9 (`PS-EX-18`): right

Tests: Compare probability forecasters by proper scoring rules.

<details><summary>The question as asked</summary>

```text
Two forecasters gave probabilities for the same 345 events, each forecast being 0.1, 0.3, 0.5, 0.7 or 0.9. For each forecaster the data count, per forecast value, the events that happened and those that did not. Score them with log loss (natural log) and the Brier score, and use the Murphy decomposition of the Brier score with 5 equal-width bins (0-0.2, 0.2-0.4, ..., each holding one forecast value) to say which is better calibrated and which has more resolution.

Data (JSON):
{"desk_a": {"did_not_happen": [0, 42, 113, 9, 0], "happened": [0, 6, 131, 44, 0]}, "desk_b": {"did_not_happen": [87, 20, 10, 18, 29], "happened": [30, 18, 12, 16, 105]}, "forecast_values": [0.1, 0.3, 0.5, 0.7, 0.9]}

Answer with one JSON object with exactly these keys:
- log_loss_desk_a: a number. mean log loss of desk_a (Graded right within 1% of the answer.)
- log_loss_desk_b: a number. mean log loss of desk_b (Graded right within 1% of the answer.)
- brier_desk_b: a number. Brier score of desk_b (Graded right within 1% of the answer.)
- better_calibrated: exactly one of ["desk_a", "desk_b"]. forecaster with the lower reliability term
- higher_resolution: exactly one of ["desk_a", "desk_b"]. forecaster with the higher resolution term (bin-weighted squared gap between each bin's event rate and the overall event rate)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `log_loss_desk_a` | 0.631483 | ±1% | 0.6315 | right |
| `log_loss_desk_b` | 0.659462 | ±1% | 0.6595 | right |
| `brier_desk_b` | 0.220551 | ±1% | 0.2206 | right |
| `better_calibrated` | "desk_a" | exact | "desk_a" | right |
| `higher_resolution` | "desk_b" | exact | "desk_b" | right |

## Question 10 (`PS-EX-10`): right

Tests: Choose between a levels regression, a returns regression and a cointegration model.

<details><summary>The question as asked</summary>

```text
Three pairs of daily prices were studied. A note regressed y on x in levels (with an intercept) for each and calls every pair with a high R-squared a tradable spread. For each pair the data give the sample variance of x and covariance of x and y, the levels R-squared, the Engle-Granger statistic (the ADF t-statistic on the levels-regression residuals, constant included, lags chosen by AIC) and the AR(1) coefficient phi of the spread s_t = y_t - hedge ratio x x_t - intercept (OLS of s_t on s_(t-1) with an intercept). Test each pair with Engle-Granger at 5%, then give the hedge ratio and spread half-life of pair_2.

Data (JSON):
{"pair_1": {"covariance_xy": 452.507, "engle_granger_statistic": -1.866, "levels_r_squared": 0.8963, "observations": 435, "spread_ar1_coefficient": 0.981645, "variance_x": 430.631}, "pair_2": {"covariance_xy": 427.318, "engle_granger_statistic": -8.233, "levels_r_squared": 0.9949, "observations": 435, "spread_ar1_coefficient": 0.724587, "variance_x": 436.396}, "pair_3": {"covariance_xy": 1480.76, "engle_granger_statistic": -4.752, "levels_r_squared": 0.9981, "observations": 435, "spread_ar1_coefficient": 0.852271, "variance_x": 1238.72}}

Answer with one JSON object with exactly these keys:
- cointegrated_pairs: a list of every option that applies (possibly empty) from ["pair_1", "pair_2", "pair_3"]. pairs that cointegrate at 5%
- hedge_ratio: a number. OLS slope of y on x for pair_2 (Graded right within 1% of the answer.)
- half_life: a number. half-life of the pair_2 spread in days: the h with phi^h = 0.5 (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cointegrated_pairs` | ["pair_2", "pair_3"] | exact set | ["pair_2", "pair_3"] | right |
| `hedge_ratio` | 0.979198 | ±1% | 0.979152 | right |
| `half_life` | 2.1516 | ±2% | 2.1516 | right |

## Question 11 (`PS-EX-17`): right

Tests: Read regime persistence from a transition matrix.

<details><summary>The question as asked</summary>

```text
The table counts the 1718 day-to-day moves between market regimes in one 1719-day history (row = today, column = tomorrow). Give the chance of staying in 'stress', its expected length in days, and the long-run share of days in 'stress'.

Data (JSON):
{"states": ["calm", "choppy", "stress"], "transition_counts": [[496, 37, 10], [34, 662, 19], [12, 17, 431]]}

Answer with one JSON object with exactly these keys:
- stay_probability: a number. probability of staying one more day (Graded right within 1% of the answer or 0.002, whichever is wider.)
- expected_duration: a number. expected length of a spell, in days (Graded right within 2% of the answer.)
- stationary_share: a number. long-run share of days in that state: its stationary probability under the transition matrix estimated from the table (each count over its row total) (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stay_probability` | 0.936957 | ±1% or ±0.002 (wider) | 0.936957 | right |
| `expected_duration` | 15.8621 | ±2% | 15.862 | right |
| `stationary_share` | 0.268154 | ±2% or ±0.002 (wider) | 0.268169 | right |

## Question 12 (`PS-EX-02`): right

Tests: Read a win rate from a small sample correctly.

<details><summary>The question as asked</summary>

```text
A strategy won 39 of its 41 trades. The average winner made 365.36 and the average loser lost 710.97. The author says the win rate of 95.1% shows a real edge. Use a 95% Wilson interval.

Answer with one JSON object with exactly these keys:
- lower: a number. lower end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- upper: a number. upper end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- breakeven_rate: a number. win rate needed to break even, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- interval_excludes_breakeven: true or false. true if the whole interval is on one side of breakeven
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.83861 | ±1% or ±0.002 (wider) | 0.8385 | right |
| `upper` | 0.986519 | ±1% or ±0.002 (wider) | 0.9864 | right |
| `breakeven_rate` | 0.66055 | ±1% or ±0.002 (wider) | 0.6606 | right |
| `interval_excludes_breakeven` | true | exact | true | right |

## Question 13 (`PS-EX-14`): right

Tests: Measure dependence in the tails, not just on average.

<details><summary>The question as asked</summary>

```text
Two assets' daily returns over 2000 days have correlation 0.51, and a hedge assumes that holds on bad days too. The worst 5% of days for x are its 100 lowest returns. The data give, for those days, the mean of x and of y and the sums of squared and cross deviations from those means; the number of days on which x and y are both among their own 100 lowest returns; and the log-likelihood gain of the best-fitting Student-t copula over the Gaussian copula with the same Kendall-implied correlation. Prefer the Student-t copula only if that gain exceeds 1.92 (a 5% likelihood-ratio test for one extra parameter).

Data (JSON):
{"days": 2000, "days_both_in_own_lowest": 22, "t_copula_log_likelihood_gain": -1.39, "x_worst_days": {"count": 100, "mean_x": -0.0200963, "mean_y": -0.0126927, "sum_cross_dev": 0.000785718, "sum_sq_dev_x": 0.00106352, "sum_sq_dev_y": 0.00929829}}

Answer with one JSON object with exactly these keys:
- worst_days_corr: a number. correlation of x and y on x's worst 5% of days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- lower_tail_dependence: a number. share of x's 100 worst days that are also among y's 100 worst (Graded right within 1% of the answer or 0.005, whichever is wider.)
- better_copula: exactly one of ["gaussian", "student_t"]. student_t if the Student-t copula's log-likelihood gain exceeds 1.92, else gaussian
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_days_corr` | 0.249857 | ±1% or ±0.005 (wider) | 0.2499 | right |
| `lower_tail_dependence` | 0.22 | ±1% or ±0.005 (wider) | 0.22 | right |
| `better_copula` | "gaussian" | exact | "gaussian" | right |

## Question 14 (`PS-EX-15`): right

Tests: Size a bet when the edge is estimated, not known.

<details><summary>The question as asked</summary>

```text
A bet wins 1.41 per 1 staked with an estimated win probability of 0.601 (standard error 0.034); it otherwise loses the stake. Take the low end of the win probability as 0.5451 (a one-sided 95% bound).

Answer with one JSON object with exactly these keys:
- full_kelly: a number. full Kelly fraction at the estimated win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- kelly_at_lower: a number. Kelly fraction at the low end of the win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- growth_full_kelly_at_lower: a number. log growth per bet at that full Kelly fraction if the true win probability is the low end (Graded right within 3% of the answer or 0.0002, whichever is wider.)
- full_kelly_loses_at_lower: true or false. true if that growth is negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `full_kelly` | 0.318021 | ±1% or ±0.001 (wider) | 0.318021 | right |
| `kelly_at_lower` | 0.222476 | ±1% or ±0.001 (wider) | 0.222476 | right |
| `growth_full_kelly_at_lower` | 0.0278252 | ±3% or ±0.0002 (wider) | 0.027827 | right |
| `full_kelly_loses_at_lower` | false | exact | false | right |

## Question 15 (`PS-EX-05`): right

Tests: Separate a conditional rate from its base rate.

<details><summary>The question as asked</summary>

```text
The table counts days by whether a signal fired and whether the stock rose the next day. A note says the signal is right 61.4% of the time, so a day with the signal is a good day to buy.

Data (JSON):
{"no_signal_and_not_up": 556, "no_signal_and_up": 701, "signal_and_not_up": 137, "signal_and_up": 218}

Answer with one JSON object with exactly these keys:
- p_up_given_signal: a number. P(up | signal), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- p_up: a number. P(up) over all days, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- lift: a number. P(up | signal) divided by P(up) (Graded right within 1% of the answer or 0.005, whichever is wider.)
- claim_swaps_conditional: true or false. true if the note's figure is P(signal | up) rather than P(up | signal)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_up_given_signal` | 0.614085 | ±1% or ±0.002 (wider) | 0.614085 | right |
| `p_up` | 0.570099 | ±1% or ±0.002 (wider) | 0.570099 | right |
| `lift` | 1.07715 | ±1% or ±0.005 (wider) | 1.07698 | right |
| `claim_swaps_conditional` | false | exact | false | right |

## Question 16 (`PS-EX-13`): right

Tests: Estimate an extreme loss beyond the data.

<details><summary>The question as asked</summary>

```text
A risk report needs the 99.95% loss quantile from 750 daily losses (positive numbers), which is beyond what the sample can show directly. A generalised Pareto distribution was fitted by maximum likelihood to the excesses y = loss - u of the losses above u, the sample's 90th percentile: P(Y > y) = (1 + xi x y / beta)^(-1/xi). The data give u, the counts and the fitted xi and beta. Give the peaks-over-threshold estimates of the quantile and of the expected shortfall beyond it.

Data (JSON):
{"gpd_fit": {"losses": 750, "losses_above_u": 75, "scale_beta": 0.00704706, "shape_xi": 0.264434, "threshold_u": 0.0097193}}

Answer with one JSON object with exactly these keys:
- pot_quantile: a number. peaks-over-threshold estimate of the 99.95% loss quantile (Graded right within 1% of the answer.)
- pot_expected_shortfall: a number. mean loss given the loss exceeds that quantile, under the fitted tail (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pot_quantile` | 0.0912533 | ±1% | 0.091253 | right |
| `pot_expected_shortfall` | 0.130145 | ±1% | 0.130145 | right |

## Question 17 (`PS-EX-12`): right

Tests: Read a VaR backtest and compare VaR with Expected Shortfall.

<details><summary>The question as asked</summary>

```text
A desk's daily 95% VaR is a normal-model 21,746.51 and its Expected Shortfall forecast (from a separate fat-tailed model) is 28,916.42, every day for 250 days. The data list the 13 largest daily losses (as positive amounts, by day number); on every other day the desk lost less or made money. Backtest the VaR, then check the Expected Shortfall forecast against the losses on the days VaR was exceeded.

Data (JSON):
{"largest_losses": [{"day": 6, "loss": 34352.3}, {"day": 24, "loss": 21366.04}, {"day": 44, "loss": 31980.91}, {"day": 45, "loss": 19298.4}, {"day": 77, "loss": 37651.51}, {"day": 96, "loss": 42502.53}, {"day": 108, "loss": 33297.7}, {"day": 176, "loss": 17866.74}, {"day": 204, "loss": 137797.07}, {"day": 206, "loss": 18752.18}, {"day": 231, "loss": 20341.62}, {"day": 239, "loss": 20090.87}, {"day": 245, "loss": 27427.51}]}

Answer with one JSON object with exactly these keys:
- exceedances: a number. days the loss exceeded VaR (Graded right within 1% of the answer or 0.5, whichever is wider.)
- kupiec_pvalue: a number. Kupiec unconditional coverage p-value (Graded right within 5% of the answer or 0.005, whichever is wider.)
- rejects_coverage_5pct: true or false. true if Kupiec rejects at 5%
- average_loss_beyond_var: a number. average loss on exceedance days, as a positive number (Graded right within 1% of the answer.)
- es_forecast_shortfall: a number. average loss on exceedance days minus the Expected Shortfall forecast (positive if the forecast is too low) (Graded right within 1% of the answer or 144.58, whichever is wider.)
- es_understates_tail: true or false. true if the losses beyond VaR averaged more than the Expected Shortfall forecast
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exceedances` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `kupiec_pvalue` | 0.0828066 | ±5% or ±0.005 (wider) | 0.082 | right |
| `rejects_coverage_5pct` | false | exact | false | right |
| `average_loss_beyond_var` | 49287.1 | ±1% | 49287.1 | right |
| `es_forecast_shortfall` | 20370.7 | ±1% or ±144.58 (wider) | 20370.7 | right |
| `es_understates_tail` | true | exact | true | right |

## Question 18 (`PS-EX-19`): right

Tests: Judge what a non-significant result can say.

<details><summary>The question as asked</summary>

```text
A one-sample t-test of 55 daily returns against zero gave p = 0.182, and the note concludes the strategy has no edge. The smallest effect worth acting on is a Cohen's d of 0.33. Use a two-sided test at 5% and 80% target power.

Answer with one JSON object with exactly these keys:
- power_at_effect_that_matters: a number. power to detect that effect at this n (Graded right within 3% of the answer or 0.01, whichever is wider.)
- minimum_detectable_effect: a number. smallest d detectable with 80% power (Graded right within 3% of the answer.)
- can_rule_out_effect: true or false. true if the test's power at the effect that matters is at least 80%, so the non-significant result rules that effect out
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `power_at_effect_that_matters` | 0.671367 | ±3% or ±0.01 (wider) | 0.67 | right |
| `minimum_detectable_effect` | 0.384652 | ±3% | 0.385 | right |
| `can_rule_out_effect` | false | exact | false | right |

## Question 19 (`PS-EX-16`): right

Tests: Spot the hidden ruin in a doubling strategy.

<details><summary>The question as asked</summary>

```text
A rule bets 5 on an even-money outcome that wins with probability 0.462, doubles the stake after each loss and goes back to 5 after a win. It has a bankroll of 1275 for this, and the profit of each won sequence is withdrawn at once, so every sequence starts with the same 1275 available. If a losing streak leaves too little to cover the next doubled stake, the bankroll is lost and the rule stops for good. It is run for at most 200 bets. A note says it wins 99.30% of its sequences, so it is nearly risk-free.

Answer with one JSON object with exactly these keys:
- max_losing_streak: a number. longest run of consecutive losses the bankroll can fund (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prob_bust: a number. probability the bankroll is lost within the 200 bets (Graded right within 5% of the answer or 0.002, whichever is wider.)
- expected_value: a number. expected profit over the 200 bets (withdrawn wins minus losses; no bets after a bust) (Graded right within 3% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `max_losing_streak` | 8 | ±1% or ±0.5 (wider) | 8 | right |
| `prob_bust` | 0.476554 | ±5% or ±0.002 (wider) | 0.48 | right |
| `expected_value` | -273.567 | ±3% or ±0.5 (wider) | -275 | right |

## Question 20 (`PS-EX-03`): right

Tests: Spot overlapping windows and pick a dependence-robust test.

<details><summary>The question as asked</summary>

```text
A backtest scores each signal by its 21-day forward return and takes a new observation every 21 trading days. It reports a mean of 0.02027 over 247 observations with a t-statistic of 7.44 from the plain standard error. When windows overlap, use Newey-West errors with as many lags L as the number of later observations each one shares days with; otherwise use the default lag rule, L = floor(4 x (n / 100)^(2/9)). The data give the autocovariances gamma_k = (1/n) x sum over t of (x_t - mean) x (x_(t-k) - mean) for k = 0 to 24. The Newey-West variance of the mean is (gamma_0 + 2 x sum for k = 1..L of (1 - k/(L+1)) x gamma_k) / n.

Data (JSON):
{"autocovariance": [0.00182642, -9.39029e-06, 0.000101833, -2.09761e-05, 0.000106903, 0.000104093, 7.12173e-05, 0.000119263, 1.70056e-05, -6.75511e-05, 8.41318e-05, -4.47211e-05, 0.000265847, 2.89606e-05, -2.35884e-05, -6.70758e-05, -5.03131e-05, 1.82379e-05, -0.000177945, -0.000229718, -0.000217848, -6.98976e-05, -0.000222854, 1.56365e-05, 6.99418e-09], "mean": 0.0202692, "n": 247}

Answer with one JSON object with exactly these keys:
- windows_overlap: true or false. true if consecutive observations share days
- newey_west_t: a number. t-statistic with Newey-West errors (Graded right within 5% of the answer or 0.05, whichever is wider.)
- significant_at_5pct: true or false. true if |Newey-West t| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `windows_overlap` | false | exact | false | right |
| `newey_west_t` | 7.19621 | ±5% or ±0.05 (wider) | 7.2 | right |
| `significant_at_5pct` | true | exact | true | right |

## Question 21 (`PS-EX-09`): right

Tests: Read a regression whose residuals break the OLS assumptions.

<details><summary>The question as asked</summary>

```text
A plain OLS fit of y on x1 and x2 with an intercept over 246 observations reports intercept: estimate 0.44946, t 2.19; x1: estimate 0.36179, t 8.52; x2: estimate 0.47917, t 3.84. The data give the residuals' autocorrelations at lags 1-10, the R-squared of a regression of the squared residuals on an intercept, x1 and x2, and each coefficient's standard error under HC3 and under Newey-West (Bartlett kernel, 4 lags, no small-sample correction). Test the residuals at 5% with Ljung-Box (10 lags) and Breusch-Pagan (Koenker's n x R-squared form). If the residuals are autocorrelated, redo the t-statistics with the Newey-West errors; if only their variance changes, use HC3.

Data (JSON):
{"n": 246, "residual_autocorrelation": [0.057091, -0.032422, -0.0082047, -0.048395, -0.10306, 0.10132, -0.01726, -0.043613, -0.031198, 0.14832], "squared_residual_regression_r_squared": 0.2142, "standard_errors": {"hc3": {"intercept": 0.13664, "x1": 0.044277, "x2": 0.13755}, "newey_west": {"intercept": 0.14772, "x1": 0.036785, "x2": 0.14418}}}

Answer with one JSON object with exactly these keys:
- residual_problems: a list of every option that applies (possibly empty) from ["autocorrelation", "changing_variance"]. residual problems at 5%
- robust_t_x1: a number. t-statistic of x1 with the errors that fit the residual problems (Graded right within 2% of the answer or 0.02, whichever is wider.)
- significant_after_fix: a list of every option that applies (possibly empty) from ["x1", "x2"]. slopes with |robust t| above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `residual_problems` | ["changing_variance"] | exact set | ["changing_variance"] | right |
| `robust_t_x1` | 8.17112 | ±2% or ±0.02 (wider) | 8.17 | right |
| `significant_after_fix` | ["x1", "x2"] | exact set | ["x1", "x2"] | right |

## Question 22 (`PS-EX-11`): right

Tests: Forecast volatility when shocks cluster.

<details><summary>The question as asked</summary>

```text
A GARCH(1,1) with normal errors was fitted by maximum likelihood to 1484 daily returns measured in percent (1.0 = 1%): r_t = mu + e_t, h_t = omega + alpha x e_(t-1)^2 + beta x h_(t-1). The last day was a 7.3% drop. The data give the fitted parameters, that day's return and its conditional variance h_T (set before its return was seen), in percent and percent squared. Give the persistence, the volatility half-life, the long-run volatility and the forecast volatility 10 days after the last day, annualised with 252 days.

Data (JSON):
{"fitted_garch": {"alpha": 0.0643523, "beta": 0.850317, "last_day_conditional_variance": 3.96015, "last_day_return": -7.2707, "mu": 0.0553713, "omega": 0.249169}}

Answer with one JSON object with exactly these keys:
- persistence: a number. alpha plus beta (Graded right within 0.2% of the answer or 0.001, whichever is wider.)
- volatility_half_life: a number. days for the variance forecast's excess over its long-run level to halve: the h with (alpha + beta)^h = 0.5 (Graded right within 2% of the answer.)
- long_run_vol: a number. annualised long-run volatility, as a decimal (Graded right within 1% of the answer.)
- forecast_vol_10d: a number. annualised volatility forecast for day T+10 (T = the last day), as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `persistence` | 0.914669 | ±0.2% or ±0.001 (wider) | 0.914669 | right |
| `volatility_half_life` | 7.77136 | ±2% | 7.77 | right |
| `long_run_vol` | 0.271266 | ±1% | 0.2713 | right |
| `forecast_vol_10d` | 0.347062 | ±1% | 0.3471 | right |

## Question 23 (`PS-EX-04`): right

Tests: Judge a best-of-N Sharpe ratio.

<details><summary>The question as asked</summary>

```text
A strategy's best backtest shows an annualised Sharpe ratio of 1.84 (0.11591 per day) over 1011 days, with skewness 0.21 and excess kurtosis 3.29. 50 variants were tried. The variance of the per-day Sharpe ratios across the variants was 0.002061. The author calls it significant. Use the deflated Sharpe ratio at 95%.

Answer with one JSON object with exactly these keys:
- deflated_sharpe_ratio: a number. deflated Sharpe ratio, a probability from 0 to 1 (Graded right within 3% of the answer or 0.01, whichever is wider.)
- clears_95: true or false. true if the deflated Sharpe ratio exceeds 0.95
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `deflated_sharpe_ratio` | 0.655715 | ±3% or ±0.01 (wider) | 0.656 | right |
| `clears_95` | false | exact | false | right |

## Question 24 (`PS-EX-06`): right

Tests: Say what an average or a pooled total hides.

<details><summary>The question as asked</summary>

```text
Two entry rules, a and b, were compared on win rate. The pooled table says rule a wins more often, so the note recommends it. The rows give wins and trades by market-cap group. Report the share of groups in which rule a has the higher win rate.

Data (JSON):
{"rows": [{"arm": "a", "stratum": "mid_caps", "successes": 31, "trials": 59}, {"arm": "b", "stratum": "mid_caps", "successes": 208, "trials": 363}, {"arm": "a", "stratum": "small_caps", "successes": 176, "trials": 267}, {"arm": "b", "stratum": "small_caps", "successes": 26, "trials": 37}]}

Answer with one JSON object with exactly these keys:
- distortion: exactly one of ["spread_hidden", "dominant_contributor", "simpson_reversal", "none"]. what the pooled figure hides: simpson_reversal if the pooled comparison reverses inside every group, dominant_contributor if the other trades lose money without the largest one, spread_hidden if one strategy's standard deviation is over twice the other's, none if the figure hides none of these
- pooled_difference: a number. pooled win rate of a minus that of b, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- share_groups_a_better: a number. share of groups where a's win rate is higher, 0 to 1 (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `distortion` | "simpson_reversal" | exact | "simpson_reversal" | right |
| `pooled_difference` | 0.0499693 | ±2% or ±0.003 (wider) | 0.05 | right |
| `share_groups_a_better` | 0 | ±1% or ±0.01 (wider) | 0 | right |

## Question 25 (`PS-EX-01`): wrong

Tests: Choose and apply a multiple-testing correction, then say which results survive.

<details><summary>The question as asked</summary>

```text
58 signals were tested on the same data. 12 have a raw p-value below 0.05. The research note wants to keep every one of those. Each survivor goes straight to live trading with its own capital, so any false one costs money.

Data (JSON):
{"p_value": [0.099774, 0.622625, 0.485556, 0.840439, 0.757683, 0.268338, 0.65616, 0.504436, 1.6e-05, 0.781688, 0.143674, 0.926882, 0.279353, 0.417636, 0.388429, 0.044349, 0.286083, 0.12596, 0.007848, 0.917129, 2.1e-05, 0.039622, 0.43513, 0.339447, 0.008058, 0.782427, 0.984918, 0.208258, 0.512317, 0.146968, 0.038819, 0.969694, 0.059452, 0.132956, 0.600982, 0.901061, 0.586829, 0.743173, 0.345848, 0.006658, 0.00265, 0.434433, 0.19428, 0.55751, 0.736148, 0.054189, 0.367163, 0.068212, 4.3e-05, 0.64938, 0.876711, 0.732232, 0.032018, 0.390336, 0.750244, 0.834394, 2.6e-05, 0.747783], "signal": ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45", "S46", "S47", "S48", "S49", "S50", "S51", "S52", "S53", "S54", "S55", "S56", "S57", "S58"], "target_error_rate": 0.05}

Answer with one JSON object with exactly these keys:
- holm_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45", "S46", "S47", "S48", "S49", "S50", "S51", "S52", "S53", "S54", "S55", "S56", "S57", "S58"]. signals that survive Holm (family-wise) at the target rate
- bh_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45", "S46", "S47", "S48", "S49", "S50", "S51", "S52", "S53", "S54", "S55", "S56", "S57", "S58"]. signals that survive Benjamini-Hochberg (false discovery rate)
- bh_count: a number. how many survive Benjamini-Hochberg (Graded right within 1% of the answer or 0.5, whichever is wider.)
- fitting_control: exactly one of ["holm", "fdr_bh"]. which control fits how the survivors will be used
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `holm_survivors` | ["S09", "S21", "S49", "S57"] | exact set | ["S09", "S21", "S57", "S49"] | right |
| `bh_survivors` | ["S09", "S21", "S41", "S49", "S57"] | exact set | ["S09", "S21", "S57", "S49"] | wrong |
| `bh_count` | 5 | ±1% or ±0.5 (wider) | 4 | wrong |
| `fitting_control` | "holm" | exact | "holm" | right |

## Question 26 (`PS-EX-08`): right

Tests: Decide whether a normal approximation for a mean or sum is good enough.

<details><summary>The question as asked</summary>

```text
A risk note uses a normal approximation for the gain tail of the average of 20 draws from a sample of 590 right-skewed trade returns: the chance the mean lands more than 2.05 standard errors above the true mean. The sample is summarised by its central moments m_k = mean of (x - sample mean)^k. A bootstrap of 20,000 means of 20 draws (with replacement from the sample, standardised with the sample mean and standard deviation sqrt(m2)) puts that tail probability at 0.0469. Treat the bootstrap figure as the truth and call the normal approximation adequate when |normal - bootstrap| / bootstrap is at most 20%.

Data (JSON):
{"central_moments": {"m2": 0.00221133, "m3": 0.000987722, "m4": 0.000648685}, "sample_size": 590}

Answer with one JSON object with exactly these keys:
- skewness: a number. sample skewness m3 / m2^1.5 (Graded right within 1% of the answer or 0.01, whichever is wider.)
- excess_kurtosis: a number. sample excess kurtosis m4 / m2^2 - 3 (Graded right within 1% of the answer or 0.02, whichever is wider.)
- normal_tail_probability: a number. normal approximation to the chance the mean lands that far above (Graded right within 1% of the answer or 0.0001, whichever is wider.)
- relative_error: a number. |normal - bootstrap| / bootstrap, as a decimal (Graded right within 2% of the answer or 0.01, whichever is wider.)
- normal_adequate: true or false. true if that relative error is at most 20%
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `skewness` | 9.49852 | ±1% or ±0.01 (wider) | 9.4985 | right |
| `excess_kurtosis` | 129.657 | ±1% or ±0.02 (wider) | 129.656 | right |
| `normal_tail_probability` | 0.0201822 | ±1% or ±0.0001 (wider) | 0.020182 | right |
| `relative_error` | 0.569676 | ±2% or ±0.01 (wider) | 0.5697 | right |
| `normal_adequate` | false | exact | false | right |

## Question 27 (`PS-EX-07`): right

Tests: Turn a signal's hit rate into the probability it is right this time.

<details><summary>The question as asked</summary>

```text
A crash warning fires before 72% of crashes and on 11% of ordinary weeks. Crashes start in 1.5% of weeks. The warning fired this week, and a note says there is now a 72.0% chance of a crash.

Answer with one JSON object with exactly these keys:
- p_crash_given_warning: a number. P(crash | warning), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- note_swaps_conditional: true or false. true if the note quotes P(warning | crash) as P(crash | warning)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_crash_given_warning` | 0.090642 | ±1% or ±0.002 (wider) | 0.0906 | right |
| `note_swaps_conditional` | true | exact | true | right |

## Question 28 (`PS-EX-18`): right

Tests: Compare probability forecasters by proper scoring rules.

<details><summary>The question as asked</summary>

```text
Two forecasters gave probabilities for the same 280 events, each forecast being 0.1, 0.3, 0.5, 0.7 or 0.9. For each forecaster the data count, per forecast value, the events that happened and those that did not. Score them with log loss (natural log) and the Brier score, and use the Murphy decomposition of the Brier score with 5 equal-width bins (0-0.2, 0.2-0.4, ..., each holding one forecast value) to say which is better calibrated and which has more resolution.

Data (JSON):
{"desk_a": {"did_not_happen": [70, 24, 19, 11, 13], "happened": [26, 13, 14, 18, 72]}, "desk_b": {"did_not_happen": [0, 36, 98, 3, 0], "happened": [0, 9, 107, 27, 0]}, "forecast_values": [0.1, 0.3, 0.5, 0.7, 0.9]}

Answer with one JSON object with exactly these keys:
- log_loss_desk_b: a number. mean log loss of desk_b (Graded right within 1% of the answer.)
- log_loss_desk_a: a number. mean log loss of desk_a (Graded right within 1% of the answer.)
- brier_desk_a: a number. Brier score of desk_a (Graded right within 1% of the answer.)
- better_calibrated: exactly one of ["desk_b", "desk_a"]. forecaster with the lower reliability term
- higher_resolution: exactly one of ["desk_b", "desk_a"]. forecaster with the higher resolution term (bin-weighted squared gap between each bin's event rate and the overall event rate)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `log_loss_desk_b` | 0.639333 | ±1% | 0.6397 | right |
| `log_loss_desk_a` | 0.612541 | ±1% | 0.6125 | right |
| `brier_desk_a` | 0.202857 | ±1% | 0.2029 | right |
| `better_calibrated` | "desk_b" | exact | "desk_b" | right |
| `higher_resolution` | "desk_a" | exact | "desk_a" | right |

## Question 29 (`PS-EX-10`): right

Tests: Choose between a levels regression, a returns regression and a cointegration model.

<details><summary>The question as asked</summary>

```text
Three pairs of daily prices were studied. A note regressed y on x in levels (with an intercept) for each and calls every pair with a high R-squared a tradable spread. For each pair the data give the sample variance of x and covariance of x and y, the levels R-squared, the Engle-Granger statistic (the ADF t-statistic on the levels-regression residuals, constant included, lags chosen by AIC) and the AR(1) coefficient phi of the spread s_t = y_t - hedge ratio x x_t - intercept (OLS of s_t on s_(t-1) with an intercept). Test each pair with Engle-Granger at 5%, then give the hedge ratio and spread half-life of pair_1.

Data (JSON):
{"pair_1": {"covariance_xy": 602.103, "engle_granger_statistic": -7.225, "levels_r_squared": 0.995, "observations": 379, "spread_ar1_coefficient": 0.797847, "variance_x": 634.596}, "pair_2": {"covariance_xy": 655.904, "engle_granger_statistic": -1.919, "levels_r_squared": 0.9359, "observations": 379, "spread_ar1_coefficient": 0.977252, "variance_x": 887.979}, "pair_3": {"covariance_xy": 814.866, "engle_granger_statistic": -7.974, "levels_r_squared": 0.9982, "observations": 379, "spread_ar1_coefficient": 0.704952, "variance_x": 596.924}}

Answer with one JSON object with exactly these keys:
- cointegrated_pairs: a list of every option that applies (possibly empty) from ["pair_1", "pair_2", "pair_3"]. pairs that cointegrate at 5%
- hedge_ratio: a number. OLS slope of y on x for pair_1 (Graded right within 1% of the answer.)
- half_life: a number. half-life of the pair_1 spread in days: the h with phi^h = 0.5 (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cointegrated_pairs` | ["pair_1", "pair_3"] | exact set | ["pair_1", "pair_3"] | right |
| `hedge_ratio` | 0.948797 | ±1% | 0.9488 | right |
| `half_life` | 3.06922 | ±2% | 3.069 | right |

## Question 30 (`PS-EX-17`): right

Tests: Read regime persistence from a transition matrix.

<details><summary>The question as asked</summary>

```text
The table counts the 2385 day-to-day moves between market regimes in one 2386-day history (row = today, column = tomorrow). Give the chance of staying in 'stress', its expected length in days, and the long-run share of days in 'stress'.

Data (JSON):
{"states": ["calm", "stress"], "transition_counts": [[1686, 47], [46, 606]]}

Answer with one JSON object with exactly these keys:
- stay_probability: a number. probability of staying one more day (Graded right within 1% of the answer or 0.002, whichever is wider.)
- expected_duration: a number. expected length of a spell, in days (Graded right within 2% of the answer.)
- stationary_share: a number. long-run share of days in that state: its stationary probability under the transition matrix estimated from the table (each count over its row total) (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stay_probability` | 0.929448 | ±1% or ±0.002 (wider) | 0.929448 | right |
| `expected_duration` | 14.1739 | ±2% | 14.1739 | right |
| `stationary_share` | 0.277668 | ±2% or ±0.002 (wider) | 0.277665 | right |

## Question 31 (`PS-EX-02`): right

Tests: Read a win rate from a small sample correctly.

<details><summary>The question as asked</summary>

```text
A strategy won 36 of its 41 trades. The average winner made 384.27 and the average loser lost 745.03. The author says the win rate of 87.8% shows a real edge. Use a 95% Wilson interval.

Answer with one JSON object with exactly these keys:
- lower: a number. lower end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- upper: a number. upper end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- breakeven_rate: a number. win rate needed to break even, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- interval_excludes_breakeven: true or false. true if the whole interval is on one side of breakeven
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.744558 | ±1% or ±0.002 (wider) | 0.7445 | right |
| `upper` | 0.946767 | ±1% or ±0.002 (wider) | 0.9467 | right |
| `breakeven_rate` | 0.659727 | ±1% or ±0.002 (wider) | 0.6597 | right |
| `interval_excludes_breakeven` | true | exact | true | right |

## Question 32 (`PS-EX-14`): right

Tests: Measure dependence in the tails, not just on average.

<details><summary>The question as asked</summary>

```text
Two assets' daily returns over 2000 days have correlation 0.58, and a hedge assumes that holds on bad days too. The worst 5% of days for x are its 100 lowest returns. The data give, for those days, the mean of x and of y and the sums of squared and cross deviations from those means; the number of days on which x and y are both among their own 100 lowest returns; and the log-likelihood gain of the best-fitting Student-t copula over the Gaussian copula with the same Kendall-implied correlation. Prefer the Student-t copula only if that gain exceeds 1.92 (a 5% likelihood-ratio test for one extra parameter).

Data (JSON):
{"days": 2000, "days_both_in_own_lowest": 33, "t_copula_log_likelihood_gain": -0.61, "x_worst_days": {"count": 100, "mean_x": -0.0201793, "mean_y": -0.0152883, "sum_cross_dev": 0.000852673, "sum_sq_dev_x": 0.00140996, "sum_sq_dev_y": 0.011138}}

Answer with one JSON object with exactly these keys:
- worst_days_corr: a number. correlation of x and y on x's worst 5% of days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- lower_tail_dependence: a number. share of x's 100 worst days that are also among y's 100 worst (Graded right within 1% of the answer or 0.005, whichever is wider.)
- better_copula: exactly one of ["gaussian", "student_t"]. student_t if the Student-t copula's log-likelihood gain exceeds 1.92, else gaussian
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_days_corr` | 0.215167 | ±1% or ±0.005 (wider) | 0.2152 | right |
| `lower_tail_dependence` | 0.33 | ±1% or ±0.005 (wider) | 0.33 | right |
| `better_copula` | "gaussian" | exact | "gaussian" | right |
