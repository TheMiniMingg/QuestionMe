# Modeling, model risk and computational methods (`modeling_model_risk`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:54 UTC, exam version `d9be1bfa98b0c2c8`, run `exm_01a2456979113f7489a05b70e91c2b4f`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MO-EX-01` | Find the assumption that decides the result. | 3 of 3 |
| `MO-EX-02` | Judge whether a simulated result is reproducible. | 3 of 3 |
| `MO-EX-03` | Find the use outside the model's range. | 3 of 3 |
| `MO-EX-04` | Score a model's past forecasts against outcomes. | 3 of 3 |
| `MO-EX-05` | Separate a model change from a performance change. | 3 of 3 |

## Question 1 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.5977 on the published run of 10,000 paths, which reports a standard error of 0.0049. The same simulation was run with 6 seeds; estimates_by_seed lists all 6 estimates, the first being the published run. The engine trades if the probability is above 0.597. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.597, "estimates_by_seed": [0.5977, 0.6084, 0.599, 0.5959, 0.5947, 0.5819], "paths": 10000, "published_estimate": 0.5977, "published_standard_error": 0.0049}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 6 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.00855258 | ±2% | 0.00855 | right |
| `decision_could_flip` | true | exact | true | right |

## Question 2 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [36, 15, 54, 49, 76, 50, 58, 89, 54, 22, 84, 54, 31, 31, 22, 83, 88, 80, 24, 84, 71, 35, 33, 15, 88, 69, 72, 76, 15, 29, 45, 14, 62, 33, 19, 25, 20, 36, 36, 16], "fitted_moneyness": [1.099, 1.068, 1.086, 1.078, 1.029, 1.113, 0.985, 1.089, 1.123, 1.109, 1.03, 1.095, 0.985, 1.101, 0.998, 1.037, 1.051, 0.949, 1.012, 0.959, 1.119, 1.03, 1.071, 1.019, 1.047, 1.041, 1.076, 1.085, 1.002, 1.025, 0.969, 1.102, 1.124, 1.09, 0.965, 1.016, 0.986, 1.124, 1.091, 1.049], "uses": {"U1": {"days_to_expiry": 71, "moneyness": 1.044}, "U2": {"days_to_expiry": 146, "moneyness": 1.051}, "U3": {"days_to_expiry": 61, "moneyness": 1.037}, "U4": {"days_to_expiry": 195, "moneyness": 1.087}, "U5": {"days_to_expiry": 65, "moneyness": 1.06}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U2", "U4"] | exact set | ["U2", "U4"] | right |

## Question 3 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 221 call (one contract of 100 shares) on a stock at 220.87 with 78 days to expiry (a 365-day year), priced at 45.3% volatility and a 4% rate, for a premium of 19.23 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +4.5% move, sold after 14 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 45.3% to 40.3%).

Data (JSON):
{"holding_days_range": [10, 19], "price_move_range": [-0.015, 0.091], "vol_change_range": [-0.031, 0.01]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 405.423 | ±2% or ±23.28 (wider) | 406 | right |
| `decisive_assumptions` | ["price_move"] | exact set | ["price_move"] | right |

## Question 4 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 412 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 15, "events": 3, "mean_forecast": 0.0383}, {"bin": "[0.1, 0.2)", "count": 21, "events": 5, "mean_forecast": 0.1643}, {"bin": "[0.2, 0.3)", "count": 38, "events": 12, "mean_forecast": 0.2616}, {"bin": "[0.3, 0.4)", "count": 64, "events": 29, "mean_forecast": 0.3511}, {"bin": "[0.4, 0.5)", "count": 76, "events": 37, "mean_forecast": 0.4513}, {"bin": "[0.5, 0.6)", "count": 79, "events": 47, "mean_forecast": 0.5494}, {"bin": "[0.6, 0.7)", "count": 59, "events": 31, "mean_forecast": 0.6462}, {"bin": "[0.7, 0.8)", "count": 29, "events": 24, "mean_forecast": 0.7404}, {"bin": "[0.8, 0.9)", "count": 18, "events": 13, "mean_forecast": 0.8463}, {"bin": "[0.9, 1.0]", "count": 13, "events": 8, "mean_forecast": 0.9689}], "model": [{"bin": "[0.0, 0.1)", "count": 39, "events": 16, "mean_forecast": 0.0252}, {"bin": "[0.1, 0.2)", "count": 34, "events": 14, "mean_forecast": 0.1504}, {"bin": "[0.2, 0.3)", "count": 35, "events": 11, "mean_forecast": 0.2536}, {"bin": "[0.3, 0.4)", "count": 48, "events": 25, "mean_forecast": 0.3561}, {"bin": "[0.4, 0.5)", "count": 46, "events": 22, "mean_forecast": 0.4507}, {"bin": "[0.5, 0.6)", "count": 50, "events": 24, "mean_forecast": 0.5523}, {"bin": "[0.6, 0.7)", "count": 56, "events": 34, "mean_forecast": 0.6506}, {"bin": "[0.7, 0.8)", "count": 35, "events": 18, "mean_forecast": 0.7463}, {"bin": "[0.8, 0.9)", "count": 23, "events": 15, "mean_forecast": 0.8355}, {"bin": "[0.9, 1.0]", "count": 46, "events": 30, "mean_forecast": 0.9733}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.165927 | ±1% or ±0.003 (wider) | 0.1659 | right |
| `challenger_error` | 0.0857913 | ±1% or ±0.003 (wider) | 0.0858 | right |
| `better_calibrated` | "challenger" | exact | "challenger" | right |

## Question 5 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": -0.33, "version": "v1"}, {"value": 6.01, "version": "v1"}, {"value": -0.01, "version": "v1"}, {"value": 3.04, "version": "v1"}, {"value": 0.12, "version": "v1"}, {"value": -2.43, "version": "v1"}, {"value": 0.07, "version": "v1"}, {"value": -0.79, "version": "v1"}, {"value": 4.1, "version": "v1"}, {"value": 6.48, "version": "v1"}, {"value": 2.23, "version": "v1"}, {"value": 3.51, "version": "v2"}, {"value": 1.74, "version": "v2"}, {"value": -1.92, "version": "v2"}, {"value": 9.22, "version": "v2"}, {"value": 1.93, "version": "v2"}, {"value": 1.38, "version": "v2"}, {"value": 0.69, "version": "v2"}, {"value": 1.35, "version": "v2"}, {"value": 1.03, "version": "v2"}, {"value": 3.12, "version": "v2"}, {"value": -3.5, "version": "v2"}, {"value": 0.61, "version": "v2"}, {"value": 6.7, "version": "v2"}, {"value": 6.01, "version": "v2"}, {"value": 3.22, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 1.68091 | ±1% or ±0.01 (wider) | 1.681 | right |
| `mean_v2` | 2.33933 | ±1% or ±0.01 (wider) | 2.339 | right |
| `changed_at_switch` | false | exact | false | right |

## Question 6 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.4515 on the published run of 50,000 paths, which reports a standard error of 0.0022. The same simulation was run with 12 seeds; estimates_by_seed lists all 12 estimates, the first being the published run. The engine trades if the probability is above 0.448. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.448, "estimates_by_seed": [0.4515, 0.4539, 0.4511, 0.4549, 0.4528, 0.4504, 0.4483, 0.4516, 0.4513, 0.453, 0.4516, 0.4551], "paths": 50000, "published_estimate": 0.4515, "published_standard_error": 0.0022}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 12 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.00193538 | ±2% | 0.001935 | right |
| `decision_could_flip` | true | exact | true | right |

## Question 7 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [50, 28, 32, 49, 55, 24, 51, 63, 43, 52, 25, 56, 57, 15, 43, 41, 49, 35, 22, 62, 53, 32, 56, 47, 53, 18, 57, 41, 53, 57, 60, 54, 34, 35, 40, 33, 58, 58, 37, 43], "fitted_moneyness": [1.055, 1.071, 1.019, 0.935, 0.964, 0.93, 0.921, 1.058, 0.917, 0.927, 0.963, 0.861, 0.901, 1.022, 1.069, 1.027, 0.881, 0.953, 1.043, 1.031, 1.042, 1.033, 1.059, 0.967, 0.895, 0.921, 0.944, 0.95, 0.938, 0.959, 0.889, 0.988, 0.978, 0.985, 0.926, 0.957, 0.945, 0.964, 0.939, 0.922], "uses": {"U1": {"days_to_expiry": 42, "moneyness": 0.899}, "U2": {"days_to_expiry": 30, "moneyness": 0.943}, "U3": {"days_to_expiry": 54, "moneyness": 1.061}, "U4": {"days_to_expiry": 166, "moneyness": 1.069}, "U5": {"days_to_expiry": 27, "moneyness": 0.867}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U4"] | exact set | ["U4"] | right |

## Question 8 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 96 call (one contract of 100 shares) on a stock at 98.24 with 48 days to expiry (a 365-day year), priced at 36.4% volatility and a 4% rate, for a premium of 6.59 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +4.8% move, sold after 13 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 36.4% to 31.4%).

Data (JSON):
{"holding_days_range": [10, 31], "price_move_range": [-0.036, 0.095], "vol_change_range": [-0.109, 0.031]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 245.605 | ±2% or ±9.05 (wider) | 245 | right |
| `decisive_assumptions` | ["price_move"] | exact set | ["price_move"] | right |

## Question 9 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 343 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 0, "events": 0, "mean_forecast": null}, {"bin": "[0.1, 0.2)", "count": 1, "events": 0, "mean_forecast": 0.172}, {"bin": "[0.2, 0.3)", "count": 11, "events": 1, "mean_forecast": 0.2366}, {"bin": "[0.3, 0.4)", "count": 20, "events": 6, "mean_forecast": 0.3469}, {"bin": "[0.4, 0.5)", "count": 59, "events": 22, "mean_forecast": 0.4482}, {"bin": "[0.5, 0.6)", "count": 66, "events": 35, "mean_forecast": 0.5545}, {"bin": "[0.6, 0.7)", "count": 79, "events": 49, "mean_forecast": 0.6487}, {"bin": "[0.7, 0.8)", "count": 49, "events": 23, "mean_forecast": 0.7453}, {"bin": "[0.8, 0.9)", "count": 41, "events": 29, "mean_forecast": 0.8462}, {"bin": "[0.9, 1.0]", "count": 17, "events": 15, "mean_forecast": 0.9267}], "model": [{"bin": "[0.0, 0.1)", "count": 23, "events": 8, "mean_forecast": 0.0299}, {"bin": "[0.1, 0.2)", "count": 22, "events": 4, "mean_forecast": 0.1615}, {"bin": "[0.2, 0.3)", "count": 33, "events": 16, "mean_forecast": 0.2535}, {"bin": "[0.3, 0.4)", "count": 48, "events": 21, "mean_forecast": 0.3516}, {"bin": "[0.4, 0.5)", "count": 48, "events": 26, "mean_forecast": 0.449}, {"bin": "[0.5, 0.6)", "count": 44, "events": 23, "mean_forecast": 0.5527}, {"bin": "[0.6, 0.7)", "count": 34, "events": 25, "mean_forecast": 0.6451}, {"bin": "[0.7, 0.8)", "count": 34, "events": 21, "mean_forecast": 0.7567}, {"bin": "[0.8, 0.9)", "count": 18, "events": 12, "mean_forecast": 0.8591}, {"bin": "[0.9, 1.0]", "count": 39, "events": 24, "mean_forecast": 0.9719}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.147082 | ±1% or ±0.003 (wider) | 0.1471 | right |
| `challenger_error` | 0.0902945 | ±1% or ±0.003 (wider) | 0.0903 | right |
| `better_calibrated` | "challenger" | exact | "challenger" | right |

## Question 10 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": 1.37, "version": "v1"}, {"value": 0.31, "version": "v1"}, {"value": 0.79, "version": "v1"}, {"value": -0.16, "version": "v1"}, {"value": -1.73, "version": "v1"}, {"value": -0.81, "version": "v1"}, {"value": 3.32, "version": "v1"}, {"value": -0.64, "version": "v1"}, {"value": -2.39, "version": "v1"}, {"value": -0.19, "version": "v1"}, {"value": -0.74, "version": "v1"}, {"value": 1.7, "version": "v1"}, {"value": -0.3, "version": "v1"}, {"value": 0.52, "version": "v1"}, {"value": 0.02, "version": "v1"}, {"value": 1.04, "version": "v2"}, {"value": 0.01, "version": "v2"}, {"value": 3.02, "version": "v2"}, {"value": 1.16, "version": "v2"}, {"value": 2.79, "version": "v2"}, {"value": 1.89, "version": "v2"}, {"value": 1.53, "version": "v2"}, {"value": 2.87, "version": "v2"}, {"value": 1.25, "version": "v2"}, {"value": 1.12, "version": "v2"}, {"value": 0.94, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 0.0713333 | ±1% or ±0.01 (wider) | 0.0713 | right |
| `mean_v2` | 1.60182 | ±1% or ±0.01 (wider) | 1.6018 | right |
| `changed_at_switch` | true | exact | true | right |

## Question 11 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.4417 on the published run of 10,000 paths, which reports a standard error of 0.005. The same simulation was run with 6 seeds; estimates_by_seed lists all 6 estimates, the first being the published run. The engine trades if the probability is above 0.439. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.439, "estimates_by_seed": [0.4417, 0.4507, 0.4573, 0.4388, 0.4481, 0.454], "paths": 10000, "published_estimate": 0.4417, "published_standard_error": 0.005}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 6 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.00711327 | ±2% | 0.007113 | right |
| `decision_could_flip` | true | exact | true | right |

## Question 12 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [29, 64, 50, 49, 33, 64, 59, 51, 30, 45, 64, 28, 55, 50, 40, 37, 66, 66, 53, 36, 62, 48, 59, 45, 36, 63, 45, 27, 64, 31, 29, 38, 47, 42, 45, 45, 35, 65, 45, 64], "fitted_moneyness": [0.966, 0.948, 0.997, 0.933, 0.932, 1.006, 0.99, 1.045, 0.981, 1.055, 1.032, 1.067, 1.023, 1.103, 1.006, 1.059, 0.975, 0.929, 0.938, 1.091, 0.945, 0.985, 1.021, 0.922, 1.036, 1.006, 0.915, 0.938, 1.033, 1.047, 0.993, 1.077, 1.073, 1.067, 0.96, 0.94, 1.029, 1.067, 0.943, 1.093], "uses": {"U1": {"days_to_expiry": 104, "moneyness": 1.064}, "U2": {"days_to_expiry": 169, "moneyness": 0.933}, "U3": {"days_to_expiry": 59, "moneyness": 0.979}, "U4": {"days_to_expiry": 32, "moneyness": 1.043}, "U5": {"days_to_expiry": 60, "moneyness": 0.695}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U1", "U2", "U5"] | exact set | ["U1", "U2", "U5"] | right |

## Question 13 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 248 call (one contract of 100 shares) on a stock at 257.01 with 82 days to expiry (a 365-day year), priced at 57.1% volatility and a 4% rate, for a premium of 33.04 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +3.8% move, sold after 14 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 57.1% to 52.1%).

Data (JSON):
{"holding_days_range": [12, 21], "price_move_range": [-0.048, 0.081], "vol_change_range": [-0.063, 0.043]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 374.191 | ±2% or ±36.78 (wider) | 374 | right |
| `decisive_assumptions` | ["price_move"] | exact set | ["price_move"] | right |

## Question 14 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 308 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 23, "events": 9, "mean_forecast": 0.0439}, {"bin": "[0.1, 0.2)", "count": 36, "events": 15, "mean_forecast": 0.1498}, {"bin": "[0.2, 0.3)", "count": 43, "events": 17, "mean_forecast": 0.2535}, {"bin": "[0.3, 0.4)", "count": 53, "events": 17, "mean_forecast": 0.347}, {"bin": "[0.4, 0.5)", "count": 61, "events": 29, "mean_forecast": 0.4474}, {"bin": "[0.5, 0.6)", "count": 42, "events": 21, "mean_forecast": 0.5374}, {"bin": "[0.6, 0.7)", "count": 29, "events": 20, "mean_forecast": 0.6449}, {"bin": "[0.7, 0.8)", "count": 15, "events": 10, "mean_forecast": 0.7362}, {"bin": "[0.8, 0.9)", "count": 4, "events": 2, "mean_forecast": 0.843}, {"bin": "[0.9, 1.0]", "count": 2, "events": 2, "mean_forecast": 0.9145}], "model": [{"bin": "[0.0, 0.1)", "count": 0, "events": 0, "mean_forecast": null}, {"bin": "[0.1, 0.2)", "count": 7, "events": 1, "mean_forecast": 0.1601}, {"bin": "[0.2, 0.3)", "count": 37, "events": 11, "mean_forecast": 0.2552}, {"bin": "[0.3, 0.4)", "count": 56, "events": 24, "mean_forecast": 0.3515}, {"bin": "[0.4, 0.5)", "count": 60, "events": 23, "mean_forecast": 0.447}, {"bin": "[0.5, 0.6)", "count": 59, "events": 30, "mean_forecast": 0.5458}, {"bin": "[0.6, 0.7)", "count": 46, "events": 27, "mean_forecast": 0.6437}, {"bin": "[0.7, 0.8)", "count": 36, "events": 20, "mean_forecast": 0.7471}, {"bin": "[0.8, 0.9)", "count": 5, "events": 5, "mean_forecast": 0.8348}, {"bin": "[0.9, 1.0]", "count": 2, "events": 1, "mean_forecast": 0.9055}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.0751916 | ±1% or ±0.003 (wider) | 0.0752 | right |
| `challenger_error` | 0.104714 | ±1% or ±0.003 (wider) | 0.1047 | right |
| `better_calibrated` | "model" | exact | "model" | right |

## Question 15 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": 1.86, "version": "v1"}, {"value": -0.43, "version": "v1"}, {"value": -3.46, "version": "v1"}, {"value": 4.16, "version": "v1"}, {"value": 0.76, "version": "v1"}, {"value": 2.43, "version": "v1"}, {"value": -0.02, "version": "v1"}, {"value": 3.71, "version": "v1"}, {"value": -2.07, "version": "v1"}, {"value": 0.61, "version": "v1"}, {"value": 0.82, "version": "v2"}, {"value": 2.03, "version": "v2"}, {"value": 4.84, "version": "v2"}, {"value": 3.51, "version": "v2"}, {"value": 0.31, "version": "v2"}, {"value": 9.28, "version": "v2"}, {"value": 0.79, "version": "v2"}, {"value": 5.74, "version": "v2"}, {"value": 0.25, "version": "v2"}, {"value": 2.67, "version": "v2"}, {"value": 0.29, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 0.755 | ±1% or ±0.01 (wider) | 0.755 | right |
| `mean_v2` | 2.77545 | ±1% or ±0.01 (wider) | 2.775 | right |
| `changed_at_switch` | false | exact | false | right |
