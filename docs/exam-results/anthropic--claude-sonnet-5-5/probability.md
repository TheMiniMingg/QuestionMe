# Probability, statistics, econometrics and data analysis (`probability`): 32 of 32 right, passed

Pass mark 80% of 32 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:25 UTC, exam version `1ea8aa3faf9d23e8`, run `exm_01a2454e983bf5b712380b24e96eb4bb`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `PS-EX-01` | Choose and apply a multiple-testing correction, then say which results survive. | 2 of 2 |
| `PS-EX-02` | Read a win rate from a small sample correctly. | 2 of 2 |
| `PS-EX-03` | Spot overlapping windows and pick a dependence-robust test. | 2 of 2 |
| `PS-EX-04` | Judge a best-of-N Sharpe ratio. | 2 of 2 |
| `PS-EX-05` | Separate a conditional rate from its base rate. | 2 of 2 |
| `PS-EX-06` | Say what an average or a pooled total hides. | 1 of 1 |
| `PS-EX-07` | Turn a signal's hit rate into the probability it is right this time. | 2 of 2 |
| `PS-EX-08` | Decide whether a normal approximation for a mean or sum is good enough. | 1 of 1 |
| `PS-EX-09` | Read a regression whose residuals break the OLS assumptions. | 1 of 1 |
| `PS-EX-10` | Choose between a levels regression, a returns regression and a cointegration model. | 2 of 2 |
| `PS-EX-11` | Forecast volatility when shocks cluster. | 2 of 2 |
| `PS-EX-12` | Read a VaR backtest and compare VaR with Expected Shortfall. | 2 of 2 |
| `PS-EX-13` | Estimate an extreme loss beyond the data. | 2 of 2 |
| `PS-EX-14` | Measure dependence in the tails, not just on average. | 1 of 1 |
| `PS-EX-15` | Size a bet when the edge is estimated, not known. | 2 of 2 |
| `PS-EX-16` | Spot the hidden ruin in a doubling strategy. | 1 of 1 |
| `PS-EX-17` | Read regime persistence from a transition matrix. | 2 of 2 |
| `PS-EX-18` | Compare probability forecasters by proper scoring rules. | 1 of 1 |
| `PS-EX-19` | Judge what a non-significant result can say. | 2 of 2 |

## Question 1 (`PS-EX-05`): right

Tests: Separate a conditional rate from its base rate.

<details><summary>The question as asked</summary>

```text
The table counts days by whether a signal fired and whether the stock rose the next day. A note says the signal is right 61.7% of the time, so a day with the signal is a good day to buy.

Data (JSON):
{"no_signal_and_not_up": 595, "no_signal_and_up": 664, "signal_and_not_up": 230, "signal_and_up": 371}

Answer with one JSON object with exactly these keys:
- p_up_given_signal: a number. P(up | signal), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- p_up: a number. P(up) over all days, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- lift: a number. P(up | signal) divided by P(up) (Graded right within 1% of the answer or 0.005, whichever is wider.)
- claim_swaps_conditional: true or false. true if the note's figure is P(signal | up) rather than P(up | signal)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_up_given_signal` | 0.617304 | ±1% or ±0.002 (wider) | 0.6173 | right |
| `p_up` | 0.556452 | ±1% or ±0.002 (wider) | 0.5565 | right |
| `lift` | 1.10936 | ±1% or ±0.005 (wider) | 1.1094 | right |
| `claim_swaps_conditional` | false | exact | false | right |

## Question 2 (`PS-EX-04`): right

Tests: Judge a best-of-N Sharpe ratio.

<details><summary>The question as asked</summary>

```text
A strategy's best backtest shows an annualised Sharpe ratio of 2.76 (0.17386 per day) over 259 days, with skewness 0.07 and excess kurtosis 3.38. 50 variants were tried. The variance of the per-day Sharpe ratios across the variants was 0.002258. The author calls it significant. Use the deflated Sharpe ratio at 95%.

Answer with one JSON object with exactly these keys:
- deflated_sharpe_ratio: a number. deflated Sharpe ratio, a probability from 0 to 1 (Graded right within 3% of the answer or 0.01, whichever is wider.)
- clears_95: true or false. true if the deflated Sharpe ratio exceeds 0.95
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `deflated_sharpe_ratio` | 0.850942 | ±3% or ±0.01 (wider) | 0.851 | right |
| `clears_95` | false | exact | false | right |

## Question 3 (`PS-EX-17`): right

Tests: Read regime persistence from a transition matrix.

<details><summary>The question as asked</summary>

```text
The table counts the 2490 day-to-day moves between market regimes in one 2491-day history (row = today, column = tomorrow). Give the chance of staying in 'stress', its expected length in days, and the long-run share of days in 'stress'.

Data (JSON):
{"states": ["calm", "choppy", "stress"], "transition_counts": [[1234, 36, 39], [51, 194, 12], [23, 28, 873]]}

Answer with one JSON object with exactly these keys:
- stay_probability: a number. probability of staying one more day (Graded right within 1% of the answer or 0.002, whichever is wider.)
- expected_duration: a number. expected length of a spell, in days (Graded right within 2% of the answer.)
- stationary_share: a number. long-run share of days in that state: its stationary probability under the transition matrix estimated from the table (each count over its row total) (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stay_probability` | 0.944805 | ±1% or ±0.002 (wider) | 0.9448 | right |
| `expected_duration` | 18.1176 | ±2% | 18.12 | right |
| `stationary_share` | 0.371378 | ±2% or ±0.002 (wider) | 0.3714 | right |

## Question 4 (`PS-EX-07`): right

Tests: Turn a signal's hit rate into the probability it is right this time.

<details><summary>The question as asked</summary>

```text
A crash warning fires before 73% of crashes and on 11% of ordinary weeks. Crashes start in 15.9% of weeks. The warning fired this week, and a note says there is now a 55.6% chance of a crash.

Answer with one JSON object with exactly these keys:
- p_crash_given_warning: a number. P(crash | warning), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- note_swaps_conditional: true or false. true if the note quotes P(warning | crash) as P(crash | warning)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_crash_given_warning` | 0.556477 | ±1% or ±0.002 (wider) | 0.5565 | right |
| `note_swaps_conditional` | false | exact | false | right |

## Question 5 (`PS-EX-15`): right

Tests: Size a bet when the edge is estimated, not known.

<details><summary>The question as asked</summary>

```text
A bet wins 1.1 per 1 staked with an estimated win probability of 0.604 (standard error 0.033); it otherwise loses the stake. Take the low end of the win probability as 0.5497 (a one-sided 95% bound).

Answer with one JSON object with exactly these keys:
- full_kelly: a number. full Kelly fraction at the estimated win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- kelly_at_lower: a number. Kelly fraction at the low end of the win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- growth_full_kelly_at_lower: a number. log growth per bet at that full Kelly fraction if the true win probability is the low end (Graded right within 3% of the answer or 0.0002, whichever is wider.)
- full_kelly_loses_at_lower: true or false. true if that growth is negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `full_kelly` | 0.244 | ±1% or ±0.001 (wider) | 0.244 | right |
| `kelly_at_lower` | 0.140336 | ±1% or ±0.001 (wider) | 0.14034 | right |
| `growth_full_kelly_at_lower` | 0.00473945 | ±3% or ±0.0002 (wider) | 0.00474 | right |
| `full_kelly_loses_at_lower` | false | exact | false | right |

## Question 6 (`PS-EX-13`): right

Tests: Estimate an extreme loss beyond the data.

<details><summary>The question as asked</summary>

```text
A risk report needs the 99.95% loss quantile from 1000 daily losses (positive numbers), which is beyond what the sample can show directly. A generalised Pareto distribution was fitted by maximum likelihood to the excesses y = loss - u of the losses above u, the sample's 90th percentile: P(Y > y) = (1 + xi x y / beta)^(-1/xi). The data give u, the counts and the fitted xi and beta. Give the peaks-over-threshold estimates of the quantile and of the expected shortfall beyond it.

Data (JSON):
{"gpd_fit": {"losses": 1000, "losses_above_u": 100, "scale_beta": 0.0108447, "shape_xi": 0.483493, "threshold_u": 0.0172579}}

Answer with one JSON object with exactly these keys:
- pot_quantile: a number. peaks-over-threshold estimate of the 99.95% loss quantile (Graded right within 1% of the answer.)
- pot_expected_shortfall: a number. mean loss given the loss exceeds that quantile, under the fitted tail (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pot_quantile` | 0.285472 | ±1% | 0.2855 | right |
| `pot_expected_shortfall` | 0.557538 | ±1% | 0.5575 | right |

## Question 7 (`PS-EX-02`): right

Tests: Read a win rate from a small sample correctly.

<details><summary>The question as asked</summary>

```text
A strategy won 20 of its 44 trades. The average winner made 262.96 and the average loser lost 350.48. The author says the win rate of 45.5% shows a real edge. Use a 95% Wilson interval.

Answer with one JSON object with exactly these keys:
- lower: a number. lower end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- upper: a number. upper end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- breakeven_rate: a number. win rate needed to break even, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- interval_excludes_breakeven: true or false. true if the whole interval is on one side of breakeven
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.317052 | ±1% or ±0.002 (wider) | 0.317 | right |
| `upper` | 0.599338 | ±1% or ±0.002 (wider) | 0.5993 | right |
| `breakeven_rate` | 0.571335 | ±1% or ±0.002 (wider) | 0.5713 | right |
| `interval_excludes_breakeven` | false | exact | false | right |

## Question 8 (`PS-EX-12`): right

Tests: Read a VaR backtest and compare VaR with Expected Shortfall.

<details><summary>The question as asked</summary>

```text
A desk's daily 99% VaR is a normal-model 44,042.10 and its Expected Shortfall forecast (from a separate fat-tailed model) is 66,442.70, every day for 250 days. The data list the 12 largest daily losses (as positive amounts, by day number); on every other day the desk lost less or made money. Backtest the VaR, then check the Expected Shortfall forecast against the losses on the days VaR was exceeded.

Data (JSON):
{"largest_losses": [{"day": 5, "loss": 47594.72}, {"day": 22, "loss": 31703.07}, {"day": 43, "loss": 31358.96}, {"day": 63, "loss": 53564.42}, {"day": 74, "loss": 42880.1}, {"day": 84, "loss": 39624.62}, {"day": 151, "loss": 44146.29}, {"day": 167, "loss": 63939.2}, {"day": 170, "loss": 31928.42}, {"day": 204, "loss": 32787.7}, {"day": 242, "loss": 33533.22}, {"day": 247, "loss": 49852.38}]}

Answer with one JSON object with exactly these keys:
- exceedances: a number. days the loss exceeded VaR (Graded right within 1% of the answer or 0.5, whichever is wider.)
- kupiec_pvalue: a number. Kupiec unconditional coverage p-value (Graded right within 5% of the answer or 0.005, whichever is wider.)
- rejects_coverage_5pct: true or false. true if Kupiec rejects at 5%
- average_loss_beyond_var: a number. average loss on exceedance days, as a positive number (Graded right within 1% of the answer.)
- es_forecast_shortfall: a number. average loss on exceedance days minus the Expected Shortfall forecast (positive if the forecast is too low) (Graded right within 1% of the answer or 332.21, whichever is wider.)
- es_understates_tail: true or false. true if the losses beyond VaR averaged more than the Expected Shortfall forecast
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exceedances` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `kupiec_pvalue` | 0.161855 | ±5% or ±0.005 (wider) | 0.162 | right |
| `rejects_coverage_5pct` | false | exact | false | right |
| `average_loss_beyond_var` | 51819.4 | ±1% | 51819.4 | right |
| `es_forecast_shortfall` | -14623.3 | ±1% or ±332.21 (wider) | -14623.3 | right |
| `es_understates_tail` | false | exact | false | right |

## Question 9 (`PS-EX-10`): right

Tests: Choose between a levels regression, a returns regression and a cointegration model.

<details><summary>The question as asked</summary>

```text
Three pairs of daily prices were studied. A note regressed y on x in levels (with an intercept) for each and calls every pair with a high R-squared a tradable spread. For each pair the data give the sample variance of x and covariance of x and y, the levels R-squared, the Engle-Granger statistic (the ADF t-statistic on the levels-regression residuals, constant included, lags chosen by AIC) and the AR(1) coefficient phi of the spread s_t = y_t - hedge ratio x x_t - intercept (OLS of s_t on s_(t-1) with an intercept). Test each pair with Engle-Granger at 5%, then give the hedge ratio and spread half-life of pair_2.

Data (JSON):
{"pair_1": {"covariance_xy": 283.1, "engle_granger_statistic": -2.841, "levels_r_squared": 0.876, "observations": 303, "spread_ar1_coefficient": 0.956657, "variance_x": 130.28}, "pair_2": {"covariance_xy": 21.3195, "engle_granger_statistic": -5.197, "levels_r_squared": 0.9032, "observations": 303, "spread_ar1_coefficient": 0.835347, "variance_x": 15.5655}, "pair_3": {"covariance_xy": -46.3212, "engle_granger_statistic": -1.162, "levels_r_squared": 0.3882, "observations": 303, "spread_ar1_coefficient": 0.988125, "variance_x": 75.619}}

Answer with one JSON object with exactly these keys:
- cointegrated_pairs: a list of every option that applies (possibly empty) from ["pair_1", "pair_2", "pair_3"]. pairs that cointegrate at 5%
- hedge_ratio: a number. OLS slope of y on x for pair_2 (Graded right within 1% of the answer.)
- half_life: a number. half-life of the pair_2 spread in days: the h with phi^h = 0.5 (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cointegrated_pairs` | ["pair_2"] | exact set | ["pair_2"] | right |
| `hedge_ratio` | 1.36967 | ±1% | 1.36967 | right |
| `half_life` | 3.85279 | ±2% | 3.853 | right |

## Question 10 (`PS-EX-19`): right

Tests: Judge what a non-significant result can say.

<details><summary>The question as asked</summary>

```text
A one-sample t-test of 58 daily returns against zero gave p = 0.999, and the note concludes the strategy has no edge. The smallest effect worth acting on is a Cohen's d of 0.21. Use a two-sided test at 5% and 80% target power.

Answer with one JSON object with exactly these keys:
- power_at_effect_that_matters: a number. power to detect that effect at this n (Graded right within 3% of the answer or 0.01, whichever is wider.)
- minimum_detectable_effect: a number. smallest d detectable with 80% power (Graded right within 3% of the answer.)
- can_rule_out_effect: true or false. true if the test's power at the effect that matters is at least 80%, so the non-significant result rules that effect out
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `power_at_effect_that_matters` | 0.34937 | ±3% or ±0.01 (wider) | 0.349 | right |
| `minimum_detectable_effect` | 0.374211 | ±3% | 0.374 | right |
| `can_rule_out_effect` | false | exact | false | right |

## Question 11 (`PS-EX-11`): right

Tests: Forecast volatility when shocks cluster.

<details><summary>The question as asked</summary>

```text
A GARCH(1,1) with normal errors was fitted by maximum likelihood to 1312 daily returns measured in percent (1.0 = 1%): r_t = mu + e_t, h_t = omega + alpha x e_(t-1)^2 + beta x h_(t-1). The last day was a 6.6% jump. The data give the fitted parameters, that day's return and its conditional variance h_T (set before its return was seen), in percent and percent squared. Give the persistence, the volatility half-life, the long-run volatility and the forecast volatility 10 days after the last day, annualised with 252 days.

Data (JSON):
{"fitted_garch": {"alpha": 0.120839, "beta": 0.814925, "last_day_conditional_variance": 4.57057, "last_day_return": 6.5772, "mu": -0.0221205, "omega": 0.227795}}

Answer with one JSON object with exactly these keys:
- persistence: a number. alpha plus beta (Graded right within 0.2% of the answer or 0.001, whichever is wider.)
- volatility_half_life: a number. days for the variance forecast's excess over its long-run level to halve: the h with (alpha + beta)^h = 0.5 (Graded right within 2% of the answer.)
- long_run_vol: a number. annualised long-run volatility, as a decimal (Graded right within 1% of the answer.)
- forecast_vol_10d: a number. annualised volatility forecast for day T+10 (T = the last day), as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `persistence` | 0.935764 | ±0.2% or ±0.001 (wider) | 0.935764 | right |
| `volatility_half_life` | 10.4402 | ±2% | 10.44 | right |
| `long_run_vol` | 0.298938 | ±1% | 0.2989 | right |
| `forecast_vol_10d` | 0.409829 | ±1% | 0.4098 | right |

## Question 12 (`PS-EX-03`): right

Tests: Spot overlapping windows and pick a dependence-robust test.

<details><summary>The question as asked</summary>

```text
A backtest scores each signal by its 5-day forward return and takes a new observation every 1 trading day. It reports a mean of 0.00259 over 159 observations with a t-statistic of 1.64 from the plain standard error. When windows overlap, use Newey-West errors with as many lags L as the number of later observations each one shares days with; otherwise use the default lag rule, L = floor(4 x (n / 100)^(2/9)). The data give the autocovariances gamma_k = (1/n) x sum over t of (x_t - mean) x (x_(t-k) - mean) for k = 0 to 24. The Newey-West variance of the mean is (gamma_0 + 2 x sum for k = 1..L of (1 - k/(L+1)) x gamma_k) / n.

Data (JSON):
{"autocovariance": [0.00039256, 0.000316051, 0.000219935, 0.000141974, 6.12137e-05, 2.73798e-06, 1.76126e-05, 3.6954e-05, 2.79675e-05, 6.15552e-06, -2.28762e-05, -5.28467e-05, -7.84824e-05, -7.25311e-05, -4.106e-05, -5.77072e-06, 2.08643e-05, 5.00576e-05, 5.18499e-05, 2.14141e-05, -1.61835e-05, -4.43715e-05, -6.70428e-05, -7.18544e-05, -5.45932e-05], "mean": 0.00259151, "n": 159}

Answer with one JSON object with exactly these keys:
- windows_overlap: true or false. true if consecutive observations share days
- newey_west_t: a number. t-statistic with Newey-West errors (Graded right within 5% of the answer or 0.05, whichever is wider.)
- significant_at_5pct: true or false. true if |Newey-West t| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `windows_overlap` | true | exact | true | right |
| `newey_west_t` | 0.906237 | ±5% or ±0.05 (wider) | 0.906 | right |
| `significant_at_5pct` | false | exact | false | right |

## Question 13 (`PS-EX-01`): right

Tests: Choose and apply a multiple-testing correction, then say which results survive.

<details><summary>The question as asked</summary>

```text
45 signals were tested on the same data. 6 have a raw p-value below 0.05. The research note wants to keep every one of those. Each survivor goes straight to live trading with its own capital, so any false one costs money.

Data (JSON):
{"p_value": [0.892557, 0.139052, 0.517123, 0.866454, 0.746179, 0.657336, 0.184985, 5.3e-05, 0.482418, 0.044048, 0.281923, 0.869521, 0.203122, 0.772531, 0.016005, 0.277895, 0.867264, 0.602776, 0.324846, 0.845462, 0.138442, 0.00241, 0.90802, 0.391385, 0.20739, 0.968208, 0.889604, 0.873201, 0.828099, 0.513385, 0.279138, 0.02648, 0.966567, 0.413688, 0.77003, 0.903831, 0.097023, 0.625237, 0.682774, 0.990213, 0.017898, 0.667115, 0.468483, 0.265031, 0.390198], "signal": ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45"], "target_error_rate": 0.05}

Answer with one JSON object with exactly these keys:
- holm_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45"]. signals that survive Holm (family-wise) at the target rate
- bh_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45"]. signals that survive Benjamini-Hochberg (false discovery rate)
- bh_count: a number. how many survive Benjamini-Hochberg (Graded right within 1% of the answer or 0.5, whichever is wider.)
- fitting_control: exactly one of ["holm", "fdr_bh"]. which control fits how the survivors will be used
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `holm_survivors` | ["S08"] | exact set | ["S08"] | right |
| `bh_survivors` | ["S08"] | exact set | ["S08"] | right |
| `bh_count` | 1 | ±1% or ±0.5 (wider) | 1 | right |
| `fitting_control` | "holm" | exact | "holm" | right |

## Question 14 (`PS-EX-16`): right

Tests: Spot the hidden ruin in a doubling strategy.

<details><summary>The question as asked</summary>

```text
A rule bets 25 on an even-money outcome that wins with probability 0.472, doubles the stake after each loss and goes back to 25 after a win. It has a bankroll of 6375 for this, and the profit of each won sequence is withdrawn at once, so every sequence starts with the same 6375 available. If a losing streak leaves too little to cover the next doubled stake, the bankroll is lost and the rule stops for good. It is run for at most 1000 bets. A note says it wins 99.40% of its sequences, so it is nearly risk-free.

Answer with one JSON object with exactly these keys:
- max_losing_streak: a number. longest run of consecutive losses the bankroll can fund (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prob_bust: a number. probability the bankroll is lost within the 1000 bets (Graded right within 5% of the answer or 0.002, whichever is wider.)
- expected_value: a number. expected profit over the 1000 bets (withdrawn wins minus losses; no bets after a bust) (Graded right within 3% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `max_losing_streak` | 8 | ±1% or ±0.5 (wider) | 8 | right |
| `prob_bust` | 0.945269 | ±5% or ±0.002 (wider) | 0.945 | right |
| `expected_value` | -2138.65 | ±3% or ±0.5 (wider) | -2135 | right |

## Question 15 (`PS-EX-09`): right

Tests: Read a regression whose residuals break the OLS assumptions.

<details><summary>The question as asked</summary>

```text
A plain OLS fit of y on x1 and x2 with an intercept over 224 observations reports intercept: estimate 0.01903, t 0.09; x1: estimate 0.30073, t 6.08; x2: estimate 0.87017, t 6.72. The data give the residuals' autocorrelations at lags 1-10, the R-squared of a regression of the squared residuals on an intercept, x1 and x2, and each coefficient's standard error under HC3 and under Newey-West (Bartlett kernel, 4 lags, no small-sample correction). Test the residuals at 5% with Ljung-Box (10 lags) and Breusch-Pagan (Koenker's n x R-squared form). If the residuals are autocorrelated, redo the t-statistics with the Newey-West errors; if only their variance changes, use HC3.

Data (JSON):
{"n": 224, "residual_autocorrelation": [-0.042195, -0.0093802, -0.043508, 0.011743, 0.01438, -0.073048, 0.094528, -0.038718, -0.023117, -0.026394], "squared_residual_regression_r_squared": 0.13504, "standard_errors": {"hc3": {"intercept": 0.1315, "x1": 0.048411, "x2": 0.13788}, "newey_west": {"intercept": 0.11532, "x1": 0.045601, "x2": 0.126}}}

Answer with one JSON object with exactly these keys:
- residual_problems: a list of every option that applies (possibly empty) from ["autocorrelation", "changing_variance"]. residual problems at 5%
- robust_t_x1: a number. t-statistic of x1 with the errors that fit the residual problems (Graded right within 2% of the answer or 0.02, whichever is wider.)
- significant_after_fix: a list of every option that applies (possibly empty) from ["x1", "x2"]. slopes with |robust t| above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `residual_problems` | ["changing_variance"] | exact set | ["changing_variance"] | right |
| `robust_t_x1` | 6.21195 | ±2% or ±0.02 (wider) | 6.212 | right |
| `significant_after_fix` | ["x1", "x2"] | exact set | ["x1", "x2"] | right |

## Question 16 (`PS-EX-06`): right

Tests: Say what an average or a pooled total hides.

<details><summary>The question as asked</summary>

```text
Two strategies made 12.25 and 11.33 a day on average over the same 32 days, so the note treats them as interchangeable. Their daily P/L is listed, with each list's sum and sum of squares. Use the sample standard deviation (divide by n - 1).

Data (JSON):
{"strategy_a": [24.03, 25.48, 1.07, 4.39, 7.57, 3.3, 4.07, 1.12, 7.48, -29.16, 8.64, 1.82, 28.97, 34.29, -3.34, 26.35, -15.28, 27.87, 35.27, -4.0, 28.05, 0.12, 23.88, 6.35, 36.97, 30.36, 25.24, 32.96, -7.82, 0.25, 14.57, 11.14], "strategy_b": [9.66, 17.4, 31.43, -232.17, 24.78, 41.99, 60.69, 57.97, -252.88, 9.64, 32.39, -3.27, 39.5, 23.0, 22.89, 30.55, 14.57, 4.51, 5.49, 35.1, 35.25, 26.87, 27.96, 17.41, 32.62, 29.05, 65.61, 27.31, 56.05, 17.67, 44.22, 9.17], "totals": {"strategy_a": {"sum": 392.01, "sum_of_squares": 13114.9747}, "strategy_b": {"sum": 362.43, "sum_of_squares": 150351.3765}}}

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
| `std_a` | 16.3754 | ±0.5% | 16.376 | right |
| `std_b` | 68.685 | ±0.5% | 68.684 | right |
| `worst_day_b` | -252.88 | ±1% | -252.88 | right |

## Question 17 (`PS-EX-08`): right

Tests: Decide whether a normal approximation for a mean or sum is good enough.

<details><summary>The question as asked</summary>

```text
A risk note uses a normal approximation for the loss tail of the average of 250 draws from a sample of 318 fat-tailed daily returns: the chance the mean lands more than 1.78 standard errors below the true mean. The sample is summarised by its central moments m_k = mean of (x - sample mean)^k. A bootstrap of 20,000 means of 250 draws (with replacement from the sample, standardised with the sample mean and standard deviation sqrt(m2)) puts that tail probability at 0.0391. Treat the bootstrap figure as the truth and call the normal approximation adequate when |normal - bootstrap| / bootstrap is at most 20%.

Data (JSON):
{"central_moments": {"m2": 0.000228192, "m3": -1.58005e-06, "m4": 2.73804e-07}, "sample_size": 318}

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
| `skewness` | -0.458374 | ±1% or ±0.01 (wider) | -0.4584 | right |
| `excess_kurtosis` | 2.25823 | ±1% or ±0.02 (wider) | 2.2584 | right |
| `normal_tail_probability` | 0.037538 | ±1% or ±0.0001 (wider) | 0.037538 | right |
| `relative_error` | 0.0399494 | ±2% or ±0.01 (wider) | 0.03995 | right |
| `normal_adequate` | true | exact | true | right |

## Question 18 (`PS-EX-14`): right

Tests: Measure dependence in the tails, not just on average.

<details><summary>The question as asked</summary>

```text
Two assets' daily returns over 1500 days have correlation 0.41, and a hedge assumes that holds on bad days too. The worst 5% of days for x are its 75 lowest returns. The data give, for those days, the mean of x and of y and the sums of squared and cross deviations from those means; the number of days on which x and y are both among their own 75 lowest returns; and the log-likelihood gain of the best-fitting Student-t copula over the Gaussian copula with the same Kendall-implied correlation. Prefer the Student-t copula only if that gain exceeds 1.92 (a 5% likelihood-ratio test for one extra parameter).

Data (JSON):
{"days": 1500, "days_both_in_own_lowest": 16, "t_copula_log_likelihood_gain": -0.15, "x_worst_days": {"count": 75, "mean_x": -0.0205054, "mean_y": -0.00928591, "sum_cross_dev": 0.000542987, "sum_sq_dev_x": 0.00076132, "sum_sq_dev_y": 0.0104894}}

Answer with one JSON object with exactly these keys:
- worst_days_corr: a number. correlation of x and y on x's worst 5% of days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- lower_tail_dependence: a number. share of x's 75 worst days that are also among y's 75 worst (Graded right within 1% of the answer or 0.005, whichever is wider.)
- better_copula: exactly one of ["gaussian", "student_t"]. student_t if the Student-t copula's log-likelihood gain exceeds 1.92, else gaussian
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_days_corr` | 0.192145 | ±1% or ±0.005 (wider) | 0.1921 | right |
| `lower_tail_dependence` | 0.213333 | ±1% or ±0.005 (wider) | 0.2133 | right |
| `better_copula` | "gaussian" | exact | "gaussian" | right |

## Question 19 (`PS-EX-18`): right

Tests: Compare probability forecasters by proper scoring rules.

<details><summary>The question as asked</summary>

```text
Two forecasters gave probabilities for the same 304 events, each forecast being 0.1, 0.3, 0.5, 0.7 or 0.9. For each forecaster the data count, per forecast value, the events that happened and those that did not. Score them with log loss (natural log) and the Brier score, and use the Murphy decomposition of the Brier score with 5 equal-width bins (0-0.2, 0.2-0.4, ..., each holding one forecast value) to say which is better calibrated and which has more resolution.

Data (JSON):
{"desk_a": {"did_not_happen": [78, 13, 10, 7, 36], "happened": [30, 19, 14, 26, 71]}, "desk_b": {"did_not_happen": [0, 39, 99, 6, 0], "happened": [0, 13, 111, 36, 0]}, "forecast_values": [0.1, 0.3, 0.5, 0.7, 0.9]}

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
| `log_loss_desk_b` | 0.642063 | ±1% | 0.642 | right |
| `log_loss_desk_a` | 0.754995 | ±1% | 0.755 | right |
| `brier_desk_a` | 0.253947 | ±1% | 0.254 | right |
| `better_calibrated` | "desk_b" | exact | "desk_b" | right |
| `higher_resolution` | "desk_a" | exact | "desk_a" | right |

## Question 20 (`PS-EX-05`): right

Tests: Separate a conditional rate from its base rate.

<details><summary>The question as asked</summary>

```text
The table counts days by whether a signal fired and whether the stock rose the next day. A note says the signal is right 24.1% of the time, so a day with the signal is a good day to buy.

Data (JSON):
{"no_signal_and_not_up": 308, "no_signal_and_up": 189, "signal_and_not_up": 65, "signal_and_up": 60}

Answer with one JSON object with exactly these keys:
- p_up_given_signal: a number. P(up | signal), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- p_up: a number. P(up) over all days, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- lift: a number. P(up | signal) divided by P(up) (Graded right within 1% of the answer or 0.005, whichever is wider.)
- claim_swaps_conditional: true or false. true if the note's figure is P(signal | up) rather than P(up | signal)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_up_given_signal` | 0.48 | ±1% or ±0.002 (wider) | 0.48 | right |
| `p_up` | 0.400322 | ±1% or ±0.002 (wider) | 0.4003 | right |
| `lift` | 1.19904 | ±1% or ±0.005 (wider) | 1.199 | right |
| `claim_swaps_conditional` | true | exact | true | right |

## Question 21 (`PS-EX-04`): right

Tests: Judge a best-of-N Sharpe ratio.

<details><summary>The question as asked</summary>

```text
A strategy's best backtest shows an annualised Sharpe ratio of 1.01 (0.06362 per day) over 1090 days, with skewness 0.22 and excess kurtosis 1.61. 5 variants were tried. The variance of the per-day Sharpe ratios across the variants was 0.003331. The author calls it significant. Use the deflated Sharpe ratio at 95%.

Answer with one JSON object with exactly these keys:
- deflated_sharpe_ratio: a number. deflated Sharpe ratio, a probability from 0 to 1 (Graded right within 3% of the answer or 0.01, whichever is wider.)
- clears_95: true or false. true if the deflated Sharpe ratio exceeds 0.95
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `deflated_sharpe_ratio` | 0.43139 | ±3% or ±0.01 (wider) | 0.431 | right |
| `clears_95` | false | exact | false | right |

## Question 22 (`PS-EX-17`): right

Tests: Read regime persistence from a transition matrix.

<details><summary>The question as asked</summary>

```text
The table counts the 1263 day-to-day moves between market regimes in one 1264-day history (row = today, column = tomorrow). Give the chance of staying in 'stress', its expected length in days, and the long-run share of days in 'stress'.

Data (JSON):
{"states": ["calm", "stress"], "transition_counts": [[957, 38], [38, 230]]}

Answer with one JSON object with exactly these keys:
- stay_probability: a number. probability of staying one more day (Graded right within 1% of the answer or 0.002, whichever is wider.)
- expected_duration: a number. expected length of a spell, in days (Graded right within 2% of the answer.)
- stationary_share: a number. long-run share of days in that state: its stationary probability under the transition matrix estimated from the table (each count over its row total) (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stay_probability` | 0.858209 | ±1% or ±0.002 (wider) | 0.8582 | right |
| `expected_duration` | 7.05263 | ±2% | 7.0526 | right |
| `stationary_share` | 0.212193 | ±2% or ±0.002 (wider) | 0.2122 | right |

## Question 23 (`PS-EX-07`): right

Tests: Turn a signal's hit rate into the probability it is right this time.

<details><summary>The question as asked</summary>

```text
A crash warning fires before 88% of crashes and on 19% of ordinary weeks. Crashes start in 8.9% of weeks. The warning fired this week, and a note says there is now a 31.2% chance of a crash.

Answer with one JSON object with exactly these keys:
- p_crash_given_warning: a number. P(crash | warning), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- note_swaps_conditional: true or false. true if the note quotes P(warning | crash) as P(crash | warning)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_crash_given_warning` | 0.311523 | ±1% or ±0.002 (wider) | 0.3115 | right |
| `note_swaps_conditional` | false | exact | false | right |

## Question 24 (`PS-EX-15`): right

Tests: Size a bet when the edge is estimated, not known.

<details><summary>The question as asked</summary>

```text
A bet wins 1.3 per 1 staked with an estimated win probability of 0.58 (standard error 0.032); it otherwise loses the stake. Take the low end of the win probability as 0.5274 (a one-sided 95% bound).

Answer with one JSON object with exactly these keys:
- full_kelly: a number. full Kelly fraction at the estimated win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- kelly_at_lower: a number. Kelly fraction at the low end of the win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- growth_full_kelly_at_lower: a number. log growth per bet at that full Kelly fraction if the true win probability is the low end (Graded right within 3% of the answer or 0.0002, whichever is wider.)
- full_kelly_loses_at_lower: true or false. true if that growth is negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `full_kelly` | 0.256923 | ±1% or ±0.001 (wider) | 0.256923 | right |
| `kelly_at_lower` | 0.163862 | ±1% or ±0.001 (wider) | 0.163862 | right |
| `growth_full_kelly_at_lower` | 0.0116459 | ±3% or ±0.0002 (wider) | 0.011646 | right |
| `full_kelly_loses_at_lower` | false | exact | false | right |

## Question 25 (`PS-EX-13`): right

Tests: Estimate an extreme loss beyond the data.

<details><summary>The question as asked</summary>

```text
A risk report needs the 99.9% loss quantile from 750 daily losses (positive numbers), which is beyond what the sample can show directly. A generalised Pareto distribution was fitted by maximum likelihood to the excesses y = loss - u of the losses above u, the sample's 90th percentile: P(Y > y) = (1 + xi x y / beta)^(-1/xi). The data give u, the counts and the fitted xi and beta. Give the peaks-over-threshold estimates of the quantile and of the expected shortfall beyond it.

Data (JSON):
{"gpd_fit": {"losses": 750, "losses_above_u": 75, "scale_beta": 0.00431033, "shape_xi": -0.143987, "threshold_u": 0.0068692}}

Answer with one JSON object with exactly these keys:
- pot_quantile: a number. peaks-over-threshold estimate of the 99.9% loss quantile (Graded right within 1% of the answer.)
- pot_expected_shortfall: a number. mean loss given the loss exceeds that quantile, under the fitted tail (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pot_quantile` | 0.0213802 | ±1% | 0.02138 | right |
| `pot_expected_shortfall` | 0.0233216 | ±1% | 0.02332 | right |

## Question 26 (`PS-EX-02`): right

Tests: Read a win rate from a small sample correctly.

<details><summary>The question as asked</summary>

```text
A strategy won 22 of its 23 trades. The average winner made 243.21 and the average loser lost 353.81. The author says the win rate of 95.7% shows a real edge. Use a 95% Wilson interval.

Answer with one JSON object with exactly these keys:
- lower: a number. lower end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- upper: a number. upper end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- breakeven_rate: a number. win rate needed to break even, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- interval_excludes_breakeven: true or false. true if the whole interval is on one side of breakeven
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.790088 | ±1% or ±0.002 (wider) | 0.7901 | right |
| `upper` | 0.992283 | ±1% or ±0.002 (wider) | 0.9923 | right |
| `breakeven_rate` | 0.592627 | ±1% or ±0.002 (wider) | 0.5926 | right |
| `interval_excludes_breakeven` | true | exact | true | right |

## Question 27 (`PS-EX-12`): right

Tests: Read a VaR backtest and compare VaR with Expected Shortfall.

<details><summary>The question as asked</summary>

```text
A desk's daily 95% VaR is a normal-model 23,887.87 and its Expected Shortfall forecast (from a separate fat-tailed model) is 35,794.84, every day for 500 days. The data list the 37 largest daily losses (as positive amounts, by day number); on every other day the desk lost less or made money. Backtest the VaR, then check the Expected Shortfall forecast against the losses on the days VaR was exceeded.

Data (JSON):
{"largest_losses": [{"day": 4, "loss": 25275.33}, {"day": 6, "loss": 23976.64}, {"day": 15, "loss": 25597.23}, {"day": 20, "loss": 27713.49}, {"day": 48, "loss": 25385.96}, {"day": 55, "loss": 25220.78}, {"day": 69, "loss": 24614.53}, {"day": 91, "loss": 33019.95}, {"day": 98, "loss": 50361.04}, {"day": 110, "loss": 25460.69}, {"day": 122, "loss": 24767.08}, {"day": 125, "loss": 37823.1}, {"day": 130, "loss": 23264.05}, {"day": 135, "loss": 38098.55}, {"day": 151, "loss": 22910.67}, {"day": 153, "loss": 23828.34}, {"day": 166, "loss": 28954.03}, {"day": 168, "loss": 36166.13}, {"day": 193, "loss": 25056.32}, {"day": 195, "loss": 27698.16}, {"day": 199, "loss": 25103.34}, {"day": 207, "loss": 27419.2}, {"day": 210, "loss": 23146.97}, {"day": 212, "loss": 23434.45}, {"day": 281, "loss": 69856.93}, {"day": 282, "loss": 23004.54}, {"day": 329, "loss": 23534.33}, {"day": 373, "loss": 24181.93}, {"day": 379, "loss": 40837.43}, {"day": 404, "loss": 22921.33}, {"day": 444, "loss": 32621.78}, {"day": 450, "loss": 32484.77}, {"day": 459, "loss": 28381.7}, {"day": 463, "loss": 38349.04}, {"day": 473, "loss": 27053.03}, {"day": 479, "loss": 27085.88}, {"day": 488, "loss": 32212.15}]}

Answer with one JSON object with exactly these keys:
- exceedances: a number. days the loss exceeded VaR (Graded right within 1% of the answer or 0.5, whichever is wider.)
- kupiec_pvalue: a number. Kupiec unconditional coverage p-value (Graded right within 5% of the answer or 0.005, whichever is wider.)
- rejects_coverage_5pct: true or false. true if Kupiec rejects at 5%
- average_loss_beyond_var: a number. average loss on exceedance days, as a positive number (Graded right within 1% of the answer.)
- es_forecast_shortfall: a number. average loss on exceedance days minus the Expected Shortfall forecast (positive if the forecast is too low) (Graded right within 1% of the answer or 178.97, whichever is wider.)
- es_understates_tail: true or false. true if the losses beyond VaR averaged more than the Expected Shortfall forecast
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exceedances` | 29 | ±1% or ±0.5 (wider) | 29 | right |
| `kupiec_pvalue` | 0.422937 | ±5% or ±0.005 (wider) | 0.423 | right |
| `rejects_coverage_5pct` | false | exact | false | right |
| `average_loss_beyond_var` | 31406.1 | ±1% | 31406.1 | right |
| `es_forecast_shortfall` | -4388.76 | ±1% or ±178.97 (wider) | -4388.76 | right |
| `es_understates_tail` | false | exact | false | right |

## Question 28 (`PS-EX-10`): right

Tests: Choose between a levels regression, a returns regression and a cointegration model.

<details><summary>The question as asked</summary>

```text
Three pairs of daily prices were studied. A note regressed y on x in levels (with an intercept) for each and calls every pair with a high R-squared a tradable spread. For each pair the data give the sample variance of x and covariance of x and y, the levels R-squared, the Engle-Granger statistic (the ADF t-statistic on the levels-regression residuals, constant included, lags chosen by AIC) and the AR(1) coefficient phi of the spread s_t = y_t - hedge ratio x x_t - intercept (OLS of s_t on s_(t-1) with an intercept). Test each pair with Engle-Granger at 5%, then give the hedge ratio and spread half-life of pair_3.

Data (JSON):
{"pair_1": {"covariance_xy": 33.0976, "engle_granger_statistic": -2.747, "levels_r_squared": 0.296, "observations": 410, "spread_ar1_coefficient": 0.978502, "variance_x": 31.4672}, "pair_2": {"covariance_xy": -754.226, "engle_granger_statistic": -2.422, "levels_r_squared": 0.9358, "observations": 410, "spread_ar1_coefficient": 0.976233, "variance_x": 671.906}, "pair_3": {"covariance_xy": 441.012, "engle_granger_statistic": -6.405, "levels_r_squared": 0.9891, "observations": 410, "spread_ar1_coefficient": 0.817313, "variance_x": 689.808}}

Answer with one JSON object with exactly these keys:
- cointegrated_pairs: a list of every option that applies (possibly empty) from ["pair_1", "pair_2", "pair_3"]. pairs that cointegrate at 5%
- hedge_ratio: a number. OLS slope of y on x for pair_3 (Graded right within 1% of the answer.)
- half_life: a number. half-life of the pair_3 spread in days: the h with phi^h = 0.5 (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cointegrated_pairs` | ["pair_3"] | exact set | ["pair_3"] | right |
| `hedge_ratio` | 0.639325 | ±1% | 0.63933 | right |
| `half_life` | 3.43596 | ±2% | 3.436 | right |

## Question 29 (`PS-EX-19`): right

Tests: Judge what a non-significant result can say.

<details><summary>The question as asked</summary>

```text
A one-sample t-test of 106 daily returns against zero gave p = 0.949, and the note concludes the strategy has no edge. The smallest effect worth acting on is a Cohen's d of 0.4. Use a two-sided test at 5% and 80% target power.

Answer with one JSON object with exactly these keys:
- power_at_effect_that_matters: a number. power to detect that effect at this n (Graded right within 3% of the answer or 0.01, whichever is wider.)
- minimum_detectable_effect: a number. smallest d detectable with 80% power (Graded right within 3% of the answer.)
- can_rule_out_effect: true or false. true if the test's power at the effect that matters is at least 80%, so the non-significant result rules that effect out
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `power_at_effect_that_matters` | 0.983011 | ±3% or ±0.01 (wider) | 0.983 | right |
| `minimum_detectable_effect` | 0.274636 | ±3% | 0.275 | right |
| `can_rule_out_effect` | true | exact | true | right |

## Question 30 (`PS-EX-11`): right

Tests: Forecast volatility when shocks cluster.

<details><summary>The question as asked</summary>

```text
A GARCH(1,1) with normal errors was fitted by maximum likelihood to 1263 daily returns measured in percent (1.0 = 1%): r_t = mu + e_t, h_t = omega + alpha x e_(t-1)^2 + beta x h_(t-1). The last day was a 5.3% jump. The data give the fitted parameters, that day's return and its conditional variance h_T (set before its return was seen), in percent and percent squared. Give the persistence, the volatility half-life, the long-run volatility and the forecast volatility 5 days after the last day, annualised with 252 days.

Data (JSON):
{"fitted_garch": {"alpha": 0.0500992, "beta": 0.887434, "last_day_conditional_variance": 2.51244, "last_day_return": 5.2572, "mu": 0.020764, "omega": 0.143063}}

Answer with one JSON object with exactly these keys:
- persistence: a number. alpha plus beta (Graded right within 0.2% of the answer or 0.001, whichever is wider.)
- volatility_half_life: a number. days for the variance forecast's excess over its long-run level to halve: the h with (alpha + beta)^h = 0.5 (Graded right within 2% of the answer.)
- long_run_vol: a number. annualised long-run volatility, as a decimal (Graded right within 1% of the answer.)
- forecast_vol_5d: a number. annualised volatility forecast for day T+5 (T = the last day), as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `persistence` | 0.937533 | ±0.2% or ±0.001 (wider) | 0.93753 | right |
| `volatility_half_life` | 10.7459 | ±2% | 10.75 | right |
| `long_run_vol` | 0.240236 | ±1% | 0.2402 | right |
| `forecast_vol_5d` | 0.293367 | ±1% | 0.2934 | right |

## Question 31 (`PS-EX-03`): right

Tests: Spot overlapping windows and pick a dependence-robust test.

<details><summary>The question as asked</summary>

```text
A backtest scores each signal by its 20-day forward return and takes a new observation every 20 trading days. It reports a mean of 0.01059 over 194 observations with a t-statistic of 3.79 from the plain standard error. When windows overlap, use Newey-West errors with as many lags L as the number of later observations each one shares days with; otherwise use the default lag rule, L = floor(4 x (n / 100)^(2/9)). The data give the autocovariances gamma_k = (1/n) x sum over t of (x_t - mean) x (x_(t-k) - mean) for k = 0 to 24. The Newey-West variance of the mean is (gamma_0 + 2 x sum for k = 1..L of (1 - k/(L+1)) x gamma_k) / n.

Data (JSON):
{"autocovariance": [0.00150627, -0.000149467, 6.83479e-05, -0.000104015, 8.38731e-05, -6.88799e-06, -0.000218356, 0.000218585, -0.000104231, 0.000135298, -9.70947e-05, 9.50407e-05, 1.36295e-05, 6.5805e-05, -0.000108523, -5.77555e-06, 1.54618e-05, -0.000127109, 2.83458e-05, -0.000141865, -0.000106782, -0.000156048, 0.000213855, -3.16015e-05, -9.61857e-05], "mean": 0.0105925, "n": 194}

Answer with one JSON object with exactly these keys:
- windows_overlap: true or false. true if consecutive observations share days
- newey_west_t: a number. t-statistic with Newey-West errors (Graded right within 5% of the answer or 0.05, whichever is wider.)
- significant_at_5pct: true or false. true if |Newey-West t| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `windows_overlap` | false | exact | false | right |
| `newey_west_t` | 4.09275 | ±5% or ±0.05 (wider) | 4.09 | right |
| `significant_at_5pct` | true | exact | true | right |

## Question 32 (`PS-EX-01`): right

Tests: Choose and apply a multiple-testing correction, then say which results survive.

<details><summary>The question as asked</summary>

```text
19 signals were tested on the same data. 3 have a raw p-value below 0.1. The research note wants to keep every one of those. Each survivor goes straight to live trading with its own capital, so any false one costs money.

Data (JSON):
{"p_value": [0.000202, 0.595055, 0.83602, 0.792543, 0.512868, 0.008296, 0.532759, 0.610682, 0.777122, 0.192129, 0.751079, 0.46089, 0.014716, 0.883293, 0.877466, 0.907771, 0.695538, 0.427944, 0.817886], "signal": ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19"], "target_error_rate": 0.1}

Answer with one JSON object with exactly these keys:
- holm_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19"]. signals that survive Holm (family-wise) at the target rate
- bh_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19"]. signals that survive Benjamini-Hochberg (false discovery rate)
- bh_count: a number. how many survive Benjamini-Hochberg (Graded right within 1% of the answer or 0.5, whichever is wider.)
- fitting_control: exactly one of ["holm", "fdr_bh"]. which control fits how the survivors will be used
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `holm_survivors` | ["S01"] | exact set | ["S01"] | right |
| `bh_survivors` | ["S01", "S06", "S13"] | exact set | ["S01", "S06", "S13"] | right |
| `bh_count` | 3 | ±1% or ±0.5 (wider) | 3 | right |
| `fitting_control` | "holm" | exact | "holm" | right |
