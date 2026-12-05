# Probability, statistics, econometrics and data analysis (`probability`): 32 of 32 right, passed

Pass mark 80% of 32 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:25 UTC, exam version `1ea8aa3faf9d23e8`, run `exm_01a2454eb33d8f162eab257e2ddad470`.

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
| `PS-EX-09` | Read a regression whose residuals break the OLS assumptions. | 2 of 2 |
| `PS-EX-10` | Choose between a levels regression, a returns regression and a cointegration model. | 2 of 2 |
| `PS-EX-11` | Forecast volatility when shocks cluster. | 2 of 2 |
| `PS-EX-12` | Read a VaR backtest and compare VaR with Expected Shortfall. | 1 of 1 |
| `PS-EX-13` | Estimate an extreme loss beyond the data. | 2 of 2 |
| `PS-EX-14` | Measure dependence in the tails, not just on average. | 1 of 1 |
| `PS-EX-15` | Size a bet when the edge is estimated, not known. | 2 of 2 |
| `PS-EX-16` | Spot the hidden ruin in a doubling strategy. | 2 of 2 |
| `PS-EX-17` | Read regime persistence from a transition matrix. | 1 of 1 |
| `PS-EX-18` | Compare probability forecasters by proper scoring rules. | 1 of 1 |
| `PS-EX-19` | Judge what a non-significant result can say. | 2 of 2 |

## Question 1 (`PS-EX-16`): right

Tests: Spot the hidden ruin in a doubling strategy.

<details><summary>The question as asked</summary>

```text
A rule bets 25 on an even-money outcome that wins with probability 0.459, doubles the stake after each loss and goes back to 25 after a win. It has a bankroll of 3175 for this, and the profit of each won sequence is withdrawn at once, so every sequence starts with the same 3175 available. If a losing streak leaves too little to cover the next doubled stake, the bankroll is lost and the rule stops for good. It is run for at most 200 bets. A note says it wins 98.64% of its sequences, so it is nearly risk-free.

Answer with one JSON object with exactly these keys:
- max_losing_streak: a number. longest run of consecutive losses the bankroll can fund (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prob_bust: a number. probability the bankroll is lost within the 200 bets (Graded right within 5% of the answer or 0.002, whichever is wider.)
- expected_value: a number. expected profit over the 200 bets (withdrawn wins minus losses; no bets after a bust) (Graded right within 3% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `max_losing_streak` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `prob_bust` | 0.720577 | ±5% or ±0.002 (wider) | 0.7205 | right |
| `expected_value` | -984.29 | ±3% or ±0.5 (wider) | -984 | right |

## Question 2 (`PS-EX-10`): right

Tests: Choose between a levels regression, a returns regression and a cointegration model.

<details><summary>The question as asked</summary>

```text
Three pairs of daily prices were studied. A note regressed y on x in levels (with an intercept) for each and calls every pair with a high R-squared a tradable spread. For each pair the data give the sample variance of x and covariance of x and y, the levels R-squared, the Engle-Granger statistic (the ADF t-statistic on the levels-regression residuals, constant included, lags chosen by AIC) and the AR(1) coefficient phi of the spread s_t = y_t - hedge ratio x x_t - intercept (OLS of s_t on s_(t-1) with an intercept). Test each pair with Engle-Granger at 5%, then give the hedge ratio and spread half-life of pair_3.

Data (JSON):
{"pair_1": {"covariance_xy": 45.6379, "engle_granger_statistic": -2.343, "levels_r_squared": 0.4672, "observations": 377, "spread_ar1_coefficient": 0.974583, "variance_x": 88.8842}, "pair_2": {"covariance_xy": -851.395, "engle_granger_statistic": -3.032, "levels_r_squared": 0.9791, "observations": 377, "spread_ar1_coefficient": 0.951834, "variance_x": 1018.58}, "pair_3": {"covariance_xy": 1488.32, "engle_granger_statistic": -8.394, "levels_r_squared": 0.9989, "observations": 377, "spread_ar1_coefficient": 0.678532, "variance_x": 1343.04}}

Answer with one JSON object with exactly these keys:
- cointegrated_pairs: a list of every option that applies (possibly empty) from ["pair_1", "pair_2", "pair_3"]. pairs that cointegrate at 5%
- hedge_ratio: a number. OLS slope of y on x for pair_3 (Graded right within 1% of the answer.)
- half_life: a number. half-life of the pair_3 spread in days: the h with phi^h = 0.5 (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cointegrated_pairs` | ["pair_3"] | exact set | ["pair_3"] | right |
| `hedge_ratio` | 1.10817 | ±1% | 1.10817 | right |
| `half_life` | 1.78728 | ±2% | 1.7873 | right |

## Question 3 (`PS-EX-13`): right

Tests: Estimate an extreme loss beyond the data.

<details><summary>The question as asked</summary>

```text
A risk report needs the 99.95% loss quantile from 1000 daily losses (positive numbers), which is beyond what the sample can show directly. A generalised Pareto distribution was fitted by maximum likelihood to the excesses y = loss - u of the losses above u, the sample's 90th percentile: P(Y > y) = (1 + xi x y / beta)^(-1/xi). The data give u, the counts and the fitted xi and beta. Give the peaks-over-threshold estimates of the quantile and of the expected shortfall beyond it.

Data (JSON):
{"gpd_fit": {"losses": 1000, "losses_above_u": 100, "scale_beta": 0.012808, "shape_xi": 0.267488, "threshold_u": 0.0150575}}

Answer with one JSON object with exactly these keys:
- pot_quantile: a number. peaks-over-threshold estimate of the 99.95% loss quantile (Graded right within 1% of the answer.)
- pot_expected_shortfall: a number. mean loss given the loss exceeds that quantile, under the fitted tail (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pot_quantile` | 0.164724 | ±1% | 0.16472 | right |
| `pot_expected_shortfall` | 0.236862 | ±1% | 0.23686 | right |

## Question 4 (`PS-EX-05`): right

Tests: Separate a conditional rate from its base rate.

<details><summary>The question as asked</summary>

```text
The table counts days by whether a signal fired and whether the stock rose the next day. A note says the signal is right 42.6% of the time, so a day with the signal is a good day to buy.

Data (JSON):
{"no_signal_and_not_up": 638, "no_signal_and_up": 360, "signal_and_not_up": 182, "signal_and_up": 135}

Answer with one JSON object with exactly these keys:
- p_up_given_signal: a number. P(up | signal), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- p_up: a number. P(up) over all days, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- lift: a number. P(up | signal) divided by P(up) (Graded right within 1% of the answer or 0.005, whichever is wider.)
- claim_swaps_conditional: true or false. true if the note's figure is P(signal | up) rather than P(up | signal)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_up_given_signal` | 0.425868 | ±1% or ±0.002 (wider) | 0.4259 | right |
| `p_up` | 0.376426 | ±1% or ±0.002 (wider) | 0.3764 | right |
| `lift` | 1.13134 | ±1% or ±0.005 (wider) | 1.1313 | right |
| `claim_swaps_conditional` | false | exact | false | right |

## Question 5 (`PS-EX-15`): right

Tests: Size a bet when the edge is estimated, not known.

<details><summary>The question as asked</summary>

```text
A bet wins 1.35 per 1 staked with an estimated win probability of 0.588 (standard error 0.032); it otherwise loses the stake. Take the low end of the win probability as 0.5354 (a one-sided 95% bound).

Answer with one JSON object with exactly these keys:
- full_kelly: a number. full Kelly fraction at the estimated win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- kelly_at_lower: a number. Kelly fraction at the low end of the win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- growth_full_kelly_at_lower: a number. log growth per bet at that full Kelly fraction if the true win probability is the low end (Graded right within 3% of the answer or 0.0002, whichever is wider.)
- full_kelly_loses_at_lower: true or false. true if that growth is negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `full_kelly` | 0.282815 | ±1% or ±0.001 (wider) | 0.282815 | right |
| `kelly_at_lower` | 0.191252 | ±1% or ±0.001 (wider) | 0.191252 | right |
| `growth_full_kelly_at_lower` | 0.0186985 | ±3% or ±0.0002 (wider) | 0.0187 | right |
| `full_kelly_loses_at_lower` | false | exact | false | right |

## Question 6 (`PS-EX-07`): right

Tests: Turn a signal's hit rate into the probability it is right this time.

<details><summary>The question as asked</summary>

```text
A crash warning fires before 91% of crashes and on 3% of ordinary weeks. Crashes start in 2.5% of weeks. The warning fired this week, and a note says there is now a 91.0% chance of a crash.

Answer with one JSON object with exactly these keys:
- p_crash_given_warning: a number. P(crash | warning), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- note_swaps_conditional: true or false. true if the note quotes P(warning | crash) as P(crash | warning)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_crash_given_warning` | 0.4375 | ±1% or ±0.002 (wider) | 0.4375 | right |
| `note_swaps_conditional` | true | exact | true | right |

## Question 7 (`PS-EX-19`): right

Tests: Judge what a non-significant result can say.

<details><summary>The question as asked</summary>

```text
A one-sample t-test of 93 daily returns against zero gave p = 0.523, and the note concludes the strategy has no edge. The smallest effect worth acting on is a Cohen's d of 0.43. Use a two-sided test at 5% and 80% target power.

Answer with one JSON object with exactly these keys:
- power_at_effect_that_matters: a number. power to detect that effect at this n (Graded right within 3% of the answer or 0.01, whichever is wider.)
- minimum_detectable_effect: a number. smallest d detectable with 80% power (Graded right within 3% of the answer.)
- can_rule_out_effect: true or false. true if the test's power at the effect that matters is at least 80%, so the non-significant result rules that effect out
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `power_at_effect_that_matters` | 0.983949 | ±3% or ±0.01 (wider) | 0.984 | right |
| `minimum_detectable_effect` | 0.293587 | ±3% | 0.293 | right |
| `can_rule_out_effect` | true | exact | true | right |

## Question 8 (`PS-EX-04`): right

Tests: Judge a best-of-N Sharpe ratio.

<details><summary>The question as asked</summary>

```text
A strategy's best backtest shows an annualised Sharpe ratio of 1.2 (0.07559 per day) over 1166 days, with skewness 0.07 and excess kurtosis 3.21. 50 variants were tried. The variance of the per-day Sharpe ratios across the variants was 0.002573. The author calls it significant. Use the deflated Sharpe ratio at 95%.

Answer with one JSON object with exactly these keys:
- deflated_sharpe_ratio: a number. deflated Sharpe ratio, a probability from 0 to 1 (Graded right within 3% of the answer or 0.01, whichever is wider.)
- clears_95: true or false. true if the deflated Sharpe ratio exceeds 0.95
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `deflated_sharpe_ratio` | 0.0869858 | ±3% or ±0.01 (wider) | 0.087 | right |
| `clears_95` | false | exact | false | right |

## Question 9 (`PS-EX-01`): right

Tests: Choose and apply a multiple-testing correction, then say which results survive.

<details><summary>The question as asked</summary>

```text
17 signals were tested on the same data. 3 have a raw p-value below 0.1. The research note wants to keep every one of those. The signals are a screen whose survivors go on to a separate out-of-sample test.

Data (JSON):
{"p_value": [0.137554, 0.286303, 0.471927, 0.620895, 0.973333, 0.452738, 0.80127, 0.005897, 0.081008, 0.987875, 0.503631, 0.000109, 0.933678, 0.859855, 0.960797, 0.191864, 0.603898], "signal": ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17"], "target_error_rate": 0.1}

Answer with one JSON object with exactly these keys:
- holm_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17"]. signals that survive Holm (family-wise) at the target rate
- bh_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17"]. signals that survive Benjamini-Hochberg (false discovery rate)
- bh_count: a number. how many survive Benjamini-Hochberg (Graded right within 1% of the answer or 0.5, whichever is wider.)
- fitting_control: exactly one of ["holm", "fdr_bh"]. which control fits how the survivors will be used
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `holm_survivors` | ["S08", "S12"] | exact set | ["S12", "S08"] | right |
| `bh_survivors` | ["S08", "S12"] | exact set | ["S12", "S08"] | right |
| `bh_count` | 2 | ±1% or ±0.5 (wider) | 2 | right |
| `fitting_control` | "fdr_bh" | exact | "fdr_bh" | right |

## Question 10 (`PS-EX-02`): right

Tests: Read a win rate from a small sample correctly.

<details><summary>The question as asked</summary>

```text
A strategy won 4 of its 11 trades. The average winner made 343.43 and the average loser lost 412.14. The author says the win rate of 36.4% shows a real edge. Use a 95% Wilson interval.

Answer with one JSON object with exactly these keys:
- lower: a number. lower end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- upper: a number. upper end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- breakeven_rate: a number. win rate needed to break even, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- interval_excludes_breakeven: true or false. true if the whole interval is on one side of breakeven
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.151665 | ±1% or ±0.002 (wider) | 0.1517 | right |
| `upper` | 0.646199 | ±1% or ±0.002 (wider) | 0.6462 | right |
| `breakeven_rate` | 0.545469 | ±1% or ±0.002 (wider) | 0.5455 | right |
| `interval_excludes_breakeven` | false | exact | false | right |

## Question 11 (`PS-EX-11`): right

Tests: Forecast volatility when shocks cluster.

<details><summary>The question as asked</summary>

```text
A GARCH(1,1) with normal errors was fitted by maximum likelihood to 1761 daily returns measured in percent (1.0 = 1%): r_t = mu + e_t, h_t = omega + alpha x e_(t-1)^2 + beta x h_(t-1). The last day was a 5.0% drop. The data give the fitted parameters, that day's return and its conditional variance h_T (set before its return was seen), in percent and percent squared. Give the persistence, the volatility half-life, the long-run volatility and the forecast volatility 20 days after the last day, annualised with 252 days.

Data (JSON):
{"fitted_garch": {"alpha": 0.0817811, "beta": 0.854201, "last_day_conditional_variance": 0.756613, "last_day_return": -5.0414, "mu": -0.00124442, "omega": 0.0718171}}

Answer with one JSON object with exactly these keys:
- persistence: a number. alpha plus beta (Graded right within 0.2% of the answer or 0.001, whichever is wider.)
- volatility_half_life: a number. days for the variance forecast's excess over its long-run level to halve: the h with (alpha + beta)^h = 0.5 (Graded right within 2% of the answer.)
- long_run_vol: a number. annualised long-run volatility, as a decimal (Graded right within 1% of the answer.)
- forecast_vol_20d: a number. annualised volatility forecast for day T+20 (T = the last day), as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `persistence` | 0.935982 | ±0.2% or ±0.001 (wider) | 0.935982 | right |
| `volatility_half_life` | 10.477 | ±2% | 10.477 | right |
| `long_run_vol` | 0.168137 | ±1% | 0.16814 | right |
| `forecast_vol_20d` | 0.200674 | ±1% | 0.20067 | right |

## Question 12 (`PS-EX-09`): right

Tests: Read a regression whose residuals break the OLS assumptions.

<details><summary>The question as asked</summary>

```text
A plain OLS fit of y on x1 and x2 with an intercept over 219 observations reports intercept: estimate 0.00429, t 0.02; x1: estimate -0.04037, t -0.61; x2: estimate 0.53794, t 4.11. The data give the residuals' autocorrelations at lags 1-10, the R-squared of a regression of the squared residuals on an intercept, x1 and x2, and each coefficient's standard error under HC3 and under Newey-West (Bartlett kernel, 4 lags, no small-sample correction). Test the residuals at 5% with Ljung-Box (10 lags) and Breusch-Pagan (Koenker's n x R-squared form). If the residuals are autocorrelated, redo the t-statistics with the Newey-West errors; if only their variance changes, use HC3.

Data (JSON):
{"n": 219, "residual_autocorrelation": [-0.049747, 0.04002, -0.0080876, -0.076481, 0.032851, 0.061898, 0.0073329, -0.0739, -0.060561, -0.050481], "squared_residual_regression_r_squared": 0.14221, "standard_errors": {"hc3": {"intercept": 0.17971, "x1": 0.058162, "x2": 0.14207}, "newey_west": {"intercept": 0.17315, "x1": 0.057147, "x2": 0.13892}}}

Answer with one JSON object with exactly these keys:
- residual_problems: a list of every option that applies (possibly empty) from ["autocorrelation", "changing_variance"]. residual problems at 5%
- robust_t_x1: a number. t-statistic of x1 with the errors that fit the residual problems (Graded right within 2% of the answer or 0.02, whichever is wider.)
- significant_after_fix: a list of every option that applies (possibly empty) from ["x1", "x2"]. slopes with |robust t| above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `residual_problems` | ["changing_variance"] | exact set | ["changing_variance"] | right |
| `robust_t_x1` | -0.694075 | ±2% or ±0.02 (wider) | -0.694 | right |
| `significant_after_fix` | ["x2"] | exact set | ["x2"] | right |

## Question 13 (`PS-EX-03`): right

Tests: Spot overlapping windows and pick a dependence-robust test.

<details><summary>The question as asked</summary>

```text
A backtest scores each signal by its 21-day forward return and takes a new observation every 1 trading day. It reports a mean of 0.03322 over 228 observations with a t-statistic of 10.70 from the plain standard error. When windows overlap, use Newey-West errors with as many lags L as the number of later observations each one shares days with; otherwise use the default lag rule, L = floor(4 x (n / 100)^(2/9)). The data give the autocovariances gamma_k = (1/n) x sum over t of (x_t - mean) x (x_(t-k) - mean) for k = 0 to 24. The Newey-West variance of the mean is (gamma_0 + 2 x sum for k = 1..L of (1 - k/(L+1)) x gamma_k) / n.

Data (JSON):
{"autocovariance": [0.00218607, 0.00203018, 0.00186817, 0.00174343, 0.00161625, 0.00150669, 0.00139962, 0.00125976, 0.00113846, 0.00102365, 0.00091409, 0.000819973, 0.000727813, 0.000640711, 0.000572151, 0.000485652, 0.000405018, 0.000318901, 0.000234154, 0.000152702, 5.97009e-05, -5.97091e-05, -4.27454e-05, 1.0918e-05, 3.83347e-05], "mean": 0.0332198, "n": 228}

Answer with one JSON object with exactly these keys:
- windows_overlap: true or false. true if consecutive observations share days
- newey_west_t: a number. t-statistic with Newey-West errors (Graded right within 5% of the answer or 0.05, whichever is wider.)
- significant_at_5pct: true or false. true if |Newey-West t| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `windows_overlap` | true | exact | true | right |
| `newey_west_t` | 3.02376 | ±5% or ±0.05 (wider) | 3.02 | right |
| `significant_at_5pct` | true | exact | true | right |

## Question 14 (`PS-EX-12`): right

Tests: Read a VaR backtest and compare VaR with Expected Shortfall.

<details><summary>The question as asked</summary>

```text
A desk's daily 99% VaR is a normal-model 20,585.60 and its Expected Shortfall forecast (from a separate fat-tailed model) is 31,823.35, every day for 500 days. The data list the 21 largest daily losses (as positive amounts, by day number); on every other day the desk lost less or made money. Backtest the VaR, then check the Expected Shortfall forecast against the losses on the days VaR was exceeded.

Data (JSON):
{"largest_losses": [{"day": 27, "loss": 17364.16}, {"day": 39, "loss": 22224.37}, {"day": 42, "loss": 34986.62}, {"day": 83, "loss": 17404.91}, {"day": 112, "loss": 18837.68}, {"day": 119, "loss": 16895.8}, {"day": 219, "loss": 16736.2}, {"day": 221, "loss": 16947.91}, {"day": 222, "loss": 17283.77}, {"day": 226, "loss": 16174.7}, {"day": 233, "loss": 16899.88}, {"day": 234, "loss": 29493.91}, {"day": 260, "loss": 23414.95}, {"day": 295, "loss": 17232.35}, {"day": 352, "loss": 18967.91}, {"day": 382, "loss": 17385.05}, {"day": 407, "loss": 18290.33}, {"day": 429, "loss": 20903.99}, {"day": 441, "loss": 37746.38}, {"day": 469, "loss": 21424.92}, {"day": 476, "loss": 27607.84}]}

Answer with one JSON object with exactly these keys:
- exceedances: a number. days the loss exceeded VaR (Graded right within 1% of the answer or 0.5, whichever is wider.)
- kupiec_pvalue: a number. Kupiec unconditional coverage p-value (Graded right within 5% of the answer or 0.005, whichever is wider.)
- rejects_coverage_5pct: true or false. true if Kupiec rejects at 5%
- average_loss_beyond_var: a number. average loss on exceedance days, as a positive number (Graded right within 1% of the answer.)
- es_forecast_shortfall: a number. average loss on exceedance days minus the Expected Shortfall forecast (positive if the forecast is too low) (Graded right within 1% of the answer or 159.12, whichever is wider.)
- es_understates_tail: true or false. true if the losses beyond VaR averaged more than the Expected Shortfall forecast
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `exceedances` | 8 | ±1% or ±0.5 (wider) | 8 | right |
| `kupiec_pvalue` | 0.214874 | ±5% or ±0.005 (wider) | 0.2149 | right |
| `rejects_coverage_5pct` | false | exact | false | right |
| `average_loss_beyond_var` | 27225.4 | ±1% | 27225.4 | right |
| `es_forecast_shortfall` | -4597.98 | ±1% or ±159.12 (wider) | -4597.98 | right |
| `es_understates_tail` | false | exact | false | right |

## Question 15 (`PS-EX-06`): right

Tests: Say what an average or a pooled total hides.

<details><summary>The question as asked</summary>

```text
Two entry rules, a and b, were compared on win rate. The pooled table says rule b wins more often, so the note recommends it. The rows give wins and trades by market-cap group. Report the share of groups in which rule a has the higher win rate.

Data (JSON):
{"rows": [{"arm": "a", "stratum": "mid_caps", "successes": 208, "trials": 525}, {"arm": "b", "stratum": "mid_caps", "successes": 15, "trials": 45}, {"arm": "a", "stratum": "large_caps", "successes": 25, "trials": 44}, {"arm": "b", "stratum": "large_caps", "successes": 228, "trials": 446}, {"arm": "a", "stratum": "small_caps", "successes": 43, "trials": 61}, {"arm": "b", "stratum": "small_caps", "successes": 193, "trials": 291}]}

Answer with one JSON object with exactly these keys:
- distortion: exactly one of ["spread_hidden", "dominant_contributor", "simpson_reversal", "none"]. what the pooled figure hides: simpson_reversal if the pooled comparison reverses inside every group, dominant_contributor if the other trades lose money without the largest one, spread_hidden if one strategy's standard deviation is over twice the other's, none if the figure hides none of these
- pooled_difference: a number. pooled win rate of a minus that of b, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- share_groups_a_better: a number. share of groups where a's win rate is higher, 0 to 1 (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `distortion` | "simpson_reversal" | exact | "simpson_reversal" | right |
| `pooled_difference` | -0.11945 | ±2% or ±0.003 (wider) | -0.11945 | right |
| `share_groups_a_better` | 1 | ±1% or ±0.01 (wider) | 1 | right |

## Question 16 (`PS-EX-18`): right

Tests: Compare probability forecasters by proper scoring rules.

<details><summary>The question as asked</summary>

```text
Two forecasters gave probabilities for the same 240 events, each forecast being 0.1, 0.3, 0.5, 0.7 or 0.9. For each forecaster the data count, per forecast value, the events that happened and those that did not. Score them with log loss (natural log) and the Brier score, and use the Murphy decomposition of the Brier score with 5 equal-width bins (0-0.2, 0.2-0.4, ..., each holding one forecast value) to say which is better calibrated and which has more resolution.

Data (JSON):
{"desk_a": {"did_not_happen": [0, 30, 80, 3, 0], "happened": [0, 4, 108, 15, 0]}, "desk_b": {"did_not_happen": [63, 10, 14, 10, 16], "happened": [13, 20, 20, 17, 57]}, "forecast_values": [0.1, 0.3, 0.5, 0.7, 0.9]}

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
| `log_loss_desk_a` | 0.644958 | ±1% | 0.644958 | right |
| `log_loss_desk_b` | 0.619728 | ±1% | 0.619728 | right |
| `brier_desk_b` | 0.209667 | ±1% | 0.209667 | right |
| `better_calibrated` | "desk_a" | exact | "desk_a" | right |
| `higher_resolution` | "desk_b" | exact | "desk_b" | right |

## Question 17 (`PS-EX-08`): right

Tests: Decide whether a normal approximation for a mean or sum is good enough.

<details><summary>The question as asked</summary>

```text
A risk note uses a normal approximation for the loss tail of the average of 20 draws from a sample of 482 fat-tailed daily returns: the chance the mean lands more than 2.17 standard errors below the true mean. The sample is summarised by its central moments m_k = mean of (x - sample mean)^k. A bootstrap of 20,000 means of 20 draws (with replacement from the sample, standardised with the sample mean and standard deviation sqrt(m2)) puts that tail probability at 0.0114. Treat the bootstrap figure as the truth and call the normal approximation adequate when |normal - bootstrap| / bootstrap is at most 20%.

Data (JSON):
{"central_moments": {"m2": 0.000212701, "m3": 2.68434e-06, "m4": 3.93543e-07}, "sample_size": 482}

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
| `skewness` | 0.865331 | ±1% or ±0.01 (wider) | 0.8653 | right |
| `excess_kurtosis` | 5.69867 | ±1% or ±0.02 (wider) | 5.6987 | right |
| `normal_tail_probability` | 0.0150034 | ±1% or ±0.0001 (wider) | 0.015 | right |
| `relative_error` | 0.31609 | ±2% or ±0.01 (wider) | 0.3161 | right |
| `normal_adequate` | false | exact | false | right |

## Question 18 (`PS-EX-17`): right

Tests: Read regime persistence from a transition matrix.

<details><summary>The question as asked</summary>

```text
The table counts the 1220 day-to-day moves between market regimes in one 1221-day history (row = today, column = tomorrow). Give the chance of staying in 'stress', its expected length in days, and the long-run share of days in 'stress'.

Data (JSON):
{"states": ["calm", "choppy", "stress"], "transition_counts": [[721, 19, 10], [8, 342, 26], [21, 15, 58]]}

Answer with one JSON object with exactly these keys:
- stay_probability: a number. probability of staying one more day (Graded right within 1% of the answer or 0.002, whichever is wider.)
- expected_duration: a number. expected length of a spell, in days (Graded right within 2% of the answer.)
- stationary_share: a number. long-run share of days in that state: its stationary probability under the transition matrix estimated from the table (each count over its row total) (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stay_probability` | 0.617021 | ±1% or ±0.002 (wider) | 0.617021 | right |
| `expected_duration` | 2.61111 | ±2% | 2.6111 | right |
| `stationary_share` | 0.0770492 | ±2% or ±0.002 (wider) | 0.077049 | right |

## Question 19 (`PS-EX-14`): right

Tests: Measure dependence in the tails, not just on average.

<details><summary>The question as asked</summary>

```text
Two assets' daily returns over 1500 days have correlation 0.40, and a hedge assumes that holds on bad days too. The worst 5% of days for x are its 75 lowest returns. The data give, for those days, the mean of x and of y and the sums of squared and cross deviations from those means; the number of days on which x and y are both among their own 75 lowest returns; and the log-likelihood gain of the best-fitting Student-t copula over the Gaussian copula with the same Kendall-implied correlation. Prefer the Student-t copula only if that gain exceeds 1.92 (a 5% likelihood-ratio test for one extra parameter).

Data (JSON):
{"days": 1500, "days_both_in_own_lowest": 17, "t_copula_log_likelihood_gain": 37.26, "x_worst_days": {"count": 75, "mean_x": -0.0316615, "mean_y": -0.016018, "sum_cross_dev": 0.0145522, "sum_sq_dev_x": 0.0169359, "sum_sq_dev_y": 0.0717093}}

Answer with one JSON object with exactly these keys:
- worst_days_corr: a number. correlation of x and y on x's worst 5% of days (Graded right within 1% of the answer or 0.005, whichever is wider.)
- lower_tail_dependence: a number. share of x's 75 worst days that are also among y's 75 worst (Graded right within 1% of the answer or 0.005, whichever is wider.)
- better_copula: exactly one of ["gaussian", "student_t"]. student_t if the Student-t copula's log-likelihood gain exceeds 1.92, else gaussian
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `worst_days_corr` | 0.417577 | ±1% or ±0.005 (wider) | 0.4176 | right |
| `lower_tail_dependence` | 0.226667 | ±1% or ±0.005 (wider) | 0.2267 | right |
| `better_copula` | "student_t" | exact | "student_t" | right |

## Question 20 (`PS-EX-16`): right

Tests: Spot the hidden ruin in a doubling strategy.

<details><summary>The question as asked</summary>

```text
A rule bets 25 on an even-money outcome that wins with probability 0.496, doubles the stake after each loss and goes back to 25 after a win. It has a bankroll of 12775 for this, and the profit of each won sequence is withdrawn at once, so every sequence starts with the same 12775 available. If a losing streak leaves too little to cover the next doubled stake, the bankroll is lost and the rule stops for good. It is run for at most 1000 bets. A note says it wins 99.79% of its sequences, so it is nearly risk-free.

Answer with one JSON object with exactly these keys:
- max_losing_streak: a number. longest run of consecutive losses the bankroll can fund (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prob_bust: a number. probability the bankroll is lost within the 1000 bets (Graded right within 5% of the answer or 0.002, whichever is wider.)
- expected_value: a number. expected profit over the 1000 bets (withdrawn wins minus losses; no bets after a bust) (Graded right within 3% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `max_losing_streak` | 9 | ±1% or ±0.5 (wider) | 9 | right |
| `prob_bust` | 0.647896 | ±5% or ±0.002 (wider) | 0.648 | right |
| `expected_value` | -575.192 | ±3% or ±0.5 (wider) | -573 | right |

## Question 21 (`PS-EX-10`): right

Tests: Choose between a levels regression, a returns regression and a cointegration model.

<details><summary>The question as asked</summary>

```text
Three pairs of daily prices were studied. A note regressed y on x in levels (with an intercept) for each and calls every pair with a high R-squared a tradable spread. For each pair the data give the sample variance of x and covariance of x and y, the levels R-squared, the Engle-Granger statistic (the ADF t-statistic on the levels-regression residuals, constant included, lags chosen by AIC) and the AR(1) coefficient phi of the spread s_t = y_t - hedge ratio x x_t - intercept (OLS of s_t on s_(t-1) with an intercept). Test each pair with Engle-Granger at 5%, then give the hedge ratio and spread half-life of pair_2.

Data (JSON):
{"pair_1": {"covariance_xy": 603.319, "engle_granger_statistic": -2.579, "levels_r_squared": 0.9447, "observations": 397, "spread_ar1_coefficient": 0.966534, "variance_x": 314.576}, "pair_2": {"covariance_xy": 1027.97, "engle_granger_statistic": -5.241, "levels_r_squared": 0.9984, "observations": 397, "spread_ar1_coefficient": 0.787347, "variance_x": 647.49}, "pair_3": {"covariance_xy": 319.636, "engle_granger_statistic": -4.885, "levels_r_squared": 0.9916, "observations": 397, "spread_ar1_coefficient": 0.8846, "variance_x": 201.93}}

Answer with one JSON object with exactly these keys:
- cointegrated_pairs: a list of every option that applies (possibly empty) from ["pair_1", "pair_2", "pair_3"]. pairs that cointegrate at 5%
- hedge_ratio: a number. OLS slope of y on x for pair_2 (Graded right within 1% of the answer.)
- half_life: a number. half-life of the pair_2 spread in days: the h with phi^h = 0.5 (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cointegrated_pairs` | ["pair_2", "pair_3"] | exact set | ["pair_2", "pair_3"] | right |
| `hedge_ratio` | 1.58762 | ±1% | 1.5876 | right |
| `half_life` | 2.89915 | ±2% | 2.899 | right |

## Question 22 (`PS-EX-13`): right

Tests: Estimate an extreme loss beyond the data.

<details><summary>The question as asked</summary>

```text
A risk report needs the 99.95% loss quantile from 500 daily losses (positive numbers), which is beyond what the sample can show directly. A generalised Pareto distribution was fitted by maximum likelihood to the excesses y = loss - u of the losses above u, the sample's 90th percentile: P(Y > y) = (1 + xi x y / beta)^(-1/xi). The data give u, the counts and the fitted xi and beta. Give the peaks-over-threshold estimates of the quantile and of the expected shortfall beyond it.

Data (JSON):
{"gpd_fit": {"losses": 500, "losses_above_u": 50, "scale_beta": 0.00968621, "shape_xi": 0.31221, "threshold_u": 0.0154071}}

Answer with one JSON object with exactly these keys:
- pot_quantile: a number. peaks-over-threshold estimate of the 99.95% loss quantile (Graded right within 1% of the answer.)
- pot_expected_shortfall: a number. mean loss given the loss exceeds that quantile, under the fitted tail (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pot_quantile` | 0.146605 | ±1% | 0.146605 | right |
| `pot_expected_shortfall` | 0.220243 | ±1% | 0.220243 | right |

## Question 23 (`PS-EX-05`): right

Tests: Separate a conditional rate from its base rate.

<details><summary>The question as asked</summary>

```text
The table counts days by whether a signal fired and whether the stock rose the next day. A note says the signal is right 55.2% of the time, so a day with the signal is a good day to buy.

Data (JSON):
{"no_signal_and_not_up": 168, "no_signal_and_up": 193, "signal_and_not_up": 52, "signal_and_up": 64}

Answer with one JSON object with exactly these keys:
- p_up_given_signal: a number. P(up | signal), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- p_up: a number. P(up) over all days, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- lift: a number. P(up | signal) divided by P(up) (Graded right within 1% of the answer or 0.005, whichever is wider.)
- claim_swaps_conditional: true or false. true if the note's figure is P(signal | up) rather than P(up | signal)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_up_given_signal` | 0.551724 | ±1% or ±0.002 (wider) | 0.5517 | right |
| `p_up` | 0.538784 | ±1% or ±0.002 (wider) | 0.5388 | right |
| `lift` | 1.02402 | ±1% or ±0.005 (wider) | 1.024 | right |
| `claim_swaps_conditional` | false | exact | false | right |

## Question 24 (`PS-EX-15`): right

Tests: Size a bet when the edge is estimated, not known.

<details><summary>The question as asked</summary>

```text
A bet wins 1.18 per 1 staked with an estimated win probability of 0.598 (standard error 0.038); it otherwise loses the stake. Take the low end of the win probability as 0.5355 (a one-sided 95% bound).

Answer with one JSON object with exactly these keys:
- full_kelly: a number. full Kelly fraction at the estimated win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- kelly_at_lower: a number. Kelly fraction at the low end of the win probability (Graded right within 1% of the answer or 0.001, whichever is wider.)
- growth_full_kelly_at_lower: a number. log growth per bet at that full Kelly fraction if the true win probability is the low end (Graded right within 3% of the answer or 0.0002, whichever is wider.)
- full_kelly_loses_at_lower: true or false. true if that growth is negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `full_kelly` | 0.257322 | ±1% or ±0.001 (wider) | 0.25732 | right |
| `kelly_at_lower` | 0.141856 | ±1% or ±0.001 (wider) | 0.14186 | right |
| `growth_full_kelly_at_lower` | 0.00380799 | ±3% or ±0.0002 (wider) | 0.00381 | right |
| `full_kelly_loses_at_lower` | false | exact | false | right |

## Question 25 (`PS-EX-07`): right

Tests: Turn a signal's hit rate into the probability it is right this time.

<details><summary>The question as asked</summary>

```text
A crash warning fires before 61% of crashes and on 25% of ordinary weeks. Crashes start in 1.8% of weeks. The warning fired this week, and a note says there is now a 4.3% chance of a crash.

Answer with one JSON object with exactly these keys:
- p_crash_given_warning: a number. P(crash | warning), as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- note_swaps_conditional: true or false. true if the note quotes P(warning | crash) as P(crash | warning)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `p_crash_given_warning` | 0.0428104 | ±1% or ±0.002 (wider) | 0.0428 | right |
| `note_swaps_conditional` | false | exact | false | right |

## Question 26 (`PS-EX-19`): right

Tests: Judge what a non-significant result can say.

<details><summary>The question as asked</summary>

```text
A one-sample t-test of 115 daily returns against zero gave p = 0.235, and the note concludes the strategy has no edge. The smallest effect worth acting on is a Cohen's d of 0.31. Use a two-sided test at 5% and 80% target power.

Answer with one JSON object with exactly these keys:
- power_at_effect_that_matters: a number. power to detect that effect at this n (Graded right within 3% of the answer or 0.01, whichever is wider.)
- minimum_detectable_effect: a number. smallest d detectable with 80% power (Graded right within 3% of the answer.)
- can_rule_out_effect: true or false. true if the test's power at the effect that matters is at least 80%, so the non-significant result rules that effect out
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `power_at_effect_that_matters` | 0.909271 | ±3% or ±0.01 (wider) | 0.908 | right |
| `minimum_detectable_effect` | 0.263476 | ±3% | 0.263 | right |
| `can_rule_out_effect` | true | exact | true | right |

## Question 27 (`PS-EX-04`): right

Tests: Judge a best-of-N Sharpe ratio.

<details><summary>The question as asked</summary>

```text
A strategy's best backtest shows an annualised Sharpe ratio of 3.28 (0.20662 per day) over 733 days, with skewness -0.94 and excess kurtosis 4.14. 1 variant was tried. Only this one variant was ever run. The author calls it significant. Use the deflated Sharpe ratio at 95%.

Answer with one JSON object with exactly these keys:
- deflated_sharpe_ratio: a number. deflated Sharpe ratio, a probability from 0 to 1 (Graded right within 3% of the answer or 0.01, whichever is wider.)
- clears_95: true or false. true if the deflated Sharpe ratio exceeds 0.95
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `deflated_sharpe_ratio` | 1 | ±3% or ±0.01 (wider) | 1 | right |
| `clears_95` | true | exact | true | right |

## Question 28 (`PS-EX-01`): right

Tests: Choose and apply a multiple-testing correction, then say which results survive.

<details><summary>The question as asked</summary>

```text
47 signals were tested on the same data. 10 have a raw p-value below 0.1. The research note wants to keep every one of those. The signals are a screen whose survivors go on to a separate out-of-sample test.

Data (JSON):
{"p_value": [0.712209, 0.08633, 0.46706, 0.769812, 0.028663, 0.553867, 0.965956, 0.190743, 0.283802, 0.714525, 0.961431, 0.693936, 0.957214, 0.471481, 0.650579, 0.434728, 0.285744, 0.545804, 0.850742, 0.627801, 0.514147, 0.774524, 0.003549, 0.677342, 0.014667, 0.001259, 0.676103, 0.315037, 0.53655, 0.545537, 0.015386, 0.722161, 0.164039, 0.782606, 0.006113, 0.844527, 0.925818, 0.184743, 0.401573, 0.573329, 0.928531, 0.00043, 0.463119, 0.246474, 1.1e-05, 0.222895, 0.00082], "signal": ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45", "S46", "S47"], "target_error_rate": 0.1}

Answer with one JSON object with exactly these keys:
- holm_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45", "S46", "S47"]. signals that survive Holm (family-wise) at the target rate
- bh_survivors: a list of every option that applies (possibly empty) from ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S30", "S31", "S32", "S33", "S34", "S35", "S36", "S37", "S38", "S39", "S40", "S41", "S42", "S43", "S44", "S45", "S46", "S47"]. signals that survive Benjamini-Hochberg (false discovery rate)
- bh_count: a number. how many survive Benjamini-Hochberg (Graded right within 1% of the answer or 0.5, whichever is wider.)
- fitting_control: exactly one of ["holm", "fdr_bh"]. which control fits how the survivors will be used
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `holm_survivors` | ["S26", "S42", "S45", "S47"] | exact set | ["S45", "S42", "S47", "S26"] | right |
| `bh_survivors` | ["S23", "S25", "S26", "S31", "S35", "S42", "S45", "S47"] | exact set | ["S45", "S42", "S47", "S26", "S23", "S35", "S25", "S31"] | right |
| `bh_count` | 8 | ±1% or ±0.5 (wider) | 8 | right |
| `fitting_control` | "fdr_bh" | exact | "fdr_bh" | right |

## Question 29 (`PS-EX-02`): right

Tests: Read a win rate from a small sample correctly.

<details><summary>The question as asked</summary>

```text
A strategy won 10 of its 30 trades. The average winner made 179.78 and the average loser lost 337.79. The author says the win rate of 33.3% shows a real edge. Use a 95% Wilson interval.

Answer with one JSON object with exactly these keys:
- lower: a number. lower end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- upper: a number. upper end of the 95% Wilson interval, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- breakeven_rate: a number. win rate needed to break even, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- interval_excludes_breakeven: true or false. true if the whole interval is on one side of breakeven
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.192305 | ±1% or ±0.002 (wider) | 0.1923 | right |
| `upper` | 0.512199 | ±1% or ±0.002 (wider) | 0.5122 | right |
| `breakeven_rate` | 0.652646 | ±1% or ±0.002 (wider) | 0.6526 | right |
| `interval_excludes_breakeven` | true | exact | true | right |

## Question 30 (`PS-EX-11`): right

Tests: Forecast volatility when shocks cluster.

<details><summary>The question as asked</summary>

```text
A GARCH(1,1) with normal errors was fitted by maximum likelihood to 1496 daily returns measured in percent (1.0 = 1%): r_t = mu + e_t, h_t = omega + alpha x e_(t-1)^2 + beta x h_(t-1). The last day was a 8.8% jump. The data give the fitted parameters, that day's return and its conditional variance h_T (set before its return was seen), in percent and percent squared. Give the persistence, the volatility half-life, the long-run volatility and the forecast volatility 20 days after the last day, annualised with 252 days.

Data (JSON):
{"fitted_garch": {"alpha": 0.069, "beta": 0.836875, "last_day_conditional_variance": 2.49223, "last_day_return": 8.8064, "mu": 0.00959247, "omega": 0.291099}}

Answer with one JSON object with exactly these keys:
- persistence: a number. alpha plus beta (Graded right within 0.2% of the answer or 0.001, whichever is wider.)
- volatility_half_life: a number. days for the variance forecast's excess over its long-run level to halve: the h with (alpha + beta)^h = 0.5 (Graded right within 2% of the answer.)
- long_run_vol: a number. annualised long-run volatility, as a decimal (Graded right within 1% of the answer.)
- forecast_vol_20d: a number. annualised volatility forecast for day T+20 (T = the last day), as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `persistence` | 0.905875 | ±0.2% or ±0.001 (wider) | 0.905875 | right |
| `volatility_half_life` | 7.0118 | ±2% | 7.012 | right |
| `long_run_vol` | 0.279169 | ±1% | 0.27917 | right |
| `forecast_vol_20d` | 0.309428 | ±1% | 0.30943 | right |

## Question 31 (`PS-EX-09`): right

Tests: Read a regression whose residuals break the OLS assumptions.

<details><summary>The question as asked</summary>

```text
A plain OLS fit of y on x1 and x2 with an intercept over 174 observations reports intercept: estimate 0.15167, t 0.63; x1: estimate 0.45941, t 5.48; x2: estimate 0.72137, t 5.02. The data give the residuals' autocorrelations at lags 1-10, the R-squared of a regression of the squared residuals on an intercept, x1 and x2, and each coefficient's standard error under HC3 and under Newey-West (Bartlett kernel, 4 lags, no small-sample correction). Test the residuals at 5% with Ljung-Box (10 lags) and Breusch-Pagan (Koenker's n x R-squared form). If the residuals are autocorrelated, redo the t-statistics with the Newey-West errors; if only their variance changes, use HC3.

Data (JSON):
{"n": 174, "residual_autocorrelation": [0.091042, -0.022169, -0.039485, 0.028199, -0.012024, -0.051241, -0.00016143, 0.0044605, 0.080474, -0.11414], "squared_residual_regression_r_squared": 0.17604, "standard_errors": {"hc3": {"intercept": 0.15742, "x1": 0.071618, "x2": 0.15427}, "newey_west": {"intercept": 0.14611, "x1": 0.062712, "x2": 0.15239}}}

Answer with one JSON object with exactly these keys:
- residual_problems: a list of every option that applies (possibly empty) from ["autocorrelation", "changing_variance"]. residual problems at 5%
- robust_t_x1: a number. t-statistic of x1 with the errors that fit the residual problems (Graded right within 2% of the answer or 0.02, whichever is wider.)
- significant_after_fix: a list of every option that applies (possibly empty) from ["x1", "x2"]. slopes with |robust t| above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `residual_problems` | ["changing_variance"] | exact set | ["changing_variance"] | right |
| `robust_t_x1` | 6.41474 | ±2% or ±0.02 (wider) | 6.415 | right |
| `significant_after_fix` | ["x1", "x2"] | exact set | ["x1", "x2"] | right |

## Question 32 (`PS-EX-03`): right

Tests: Spot overlapping windows and pick a dependence-robust test.

<details><summary>The question as asked</summary>

```text
A backtest scores each signal by its 21-day forward return and takes a new observation every 1 trading day. It reports a mean of 0.03327 over 138 observations with a t-statistic of 8.60 from the plain standard error. When windows overlap, use Newey-West errors with as many lags L as the number of later observations each one shares days with; otherwise use the default lag rule, L = floor(4 x (n / 100)^(2/9)). The data give the autocovariances gamma_k = (1/n) x sum over t of (x_t - mean) x (x_(t-k) - mean) for k = 0 to 24. The Newey-West variance of the mean is (gamma_0 + 2 x sum for k = 1..L of (1 - k/(L+1)) x gamma_k) / n.

Data (JSON):
{"autocovariance": [0.00204829, 0.00180081, 0.00163279, 0.00143585, 0.00127904, 0.00108259, 0.000927591, 0.000807298, 0.000629448, 0.000515985, 0.00036871, 0.000284508, 0.000199049, 0.000184617, 0.000117614, 8.51823e-05, -3.3159e-06, -8.33912e-05, -0.000109869, -0.000147028, -0.000135048, -0.000170981, -6.0305e-05, -9.84759e-06, 4.6328e-05], "mean": 0.0332662, "n": 138}

Answer with one JSON object with exactly these keys:
- windows_overlap: true or false. true if consecutive observations share days
- newey_west_t: a number. t-statistic with Newey-West errors (Graded right within 5% of the answer or 0.05, whichever is wider.)
- significant_at_5pct: true or false. true if |Newey-West t| exceeds 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `windows_overlap` | true | exact | true | right |
| `newey_west_t` | 2.80748 | ±5% or ±0.05 (wider) | 2.81 | right |
| `significant_at_5pct` | true | exact | true | right |
