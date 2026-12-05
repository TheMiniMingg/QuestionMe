# Modeling, model risk and computational methods (`modeling_model_risk`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:54 UTC, exam version `d9be1bfa98b0c2c8`, run `exm_01a2456924a428bd895a956ebae372cc`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MO-EX-01` | Find the assumption that decides the result. | 3 of 3 |
| `MO-EX-02` | Judge whether a simulated result is reproducible. | 3 of 3 |
| `MO-EX-03` | Find the use outside the model's range. | 3 of 3 |
| `MO-EX-04` | Score a model's past forecasts against outcomes. | 3 of 3 |
| `MO-EX-05` | Separate a model change from a performance change. | 3 of 3 |

## Question 1 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [24, 66, 63, 29, 21, 39, 34, 38, 42, 30, 37, 54, 23, 35, 35, 22, 28, 49, 57, 19, 27, 15, 37, 26, 34, 54, 20, 39, 26, 50, 47, 19, 55, 68, 31, 30, 15, 29, 28, 67], "fitted_moneyness": [1.017, 1.0, 1.035, 1.005, 0.897, 1.019, 1.011, 0.896, 1.023, 0.945, 0.891, 0.964, 0.908, 0.927, 1.086, 1.043, 0.989, 0.896, 0.894, 0.929, 0.896, 1.06, 0.949, 0.888, 1.007, 0.9, 0.91, 0.963, 0.936, 0.947, 1.02, 1.034, 1.006, 1.028, 0.912, 1.081, 1.0, 0.943, 1.046, 0.884], "uses": {"U1": {"days_to_expiry": 55, "moneyness": 1.012}, "U2": {"days_to_expiry": 170, "moneyness": 1.027}, "U3": {"days_to_expiry": 61, "moneyness": 0.955}, "U4": {"days_to_expiry": 110, "moneyness": 0.999}, "U5": {"days_to_expiry": 20, "moneyness": 0.68}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U2", "U4", "U5"] | exact set | ["U2", "U4", "U5"] | right |

## Question 2 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": 4.11, "version": "v1"}, {"value": 2.03, "version": "v1"}, {"value": 2.37, "version": "v1"}, {"value": 2.37, "version": "v1"}, {"value": 2.23, "version": "v1"}, {"value": 2.95, "version": "v1"}, {"value": 2.23, "version": "v1"}, {"value": 0.47, "version": "v1"}, {"value": 1.21, "version": "v1"}, {"value": 3.74, "version": "v1"}, {"value": -0.02, "version": "v1"}, {"value": -0.93, "version": "v1"}, {"value": -0.29, "version": "v1"}, {"value": -0.97, "version": "v1"}, {"value": 0.64, "version": "v2"}, {"value": 1.5, "version": "v2"}, {"value": 2.4, "version": "v2"}, {"value": 1.45, "version": "v2"}, {"value": 1.43, "version": "v2"}, {"value": 2.33, "version": "v2"}, {"value": 2.36, "version": "v2"}, {"value": 0.65, "version": "v2"}, {"value": 0.64, "version": "v2"}, {"value": -0.56, "version": "v2"}, {"value": 4.01, "version": "v2"}, {"value": 1.55, "version": "v2"}, {"value": 0.46, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 1.53571 | ±1% or ±0.01 (wider) | 1.5357 | right |
| `mean_v2` | 1.45077 | ±1% or ±0.01 (wider) | 1.4508 | right |
| `changed_at_switch` | false | exact | false | right |

## Question 3 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 282 call (one contract of 100 shares) on a stock at 284.5 with 30 days to expiry (a 365-day year), priced at 35.4% volatility and a 4% rate, for a premium of 13.24 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +3.5% move, sold after 12 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 35.4% to 30.4%).

Data (JSON):
{"holding_days_range": [10, 29], "price_move_range": [0.008, 0.057], "vol_change_range": [-0.061, 0.039]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 374.65 | ±2% or ±16.99 (wider) | 374.7 | right |
| `decisive_assumptions` | ["holding_days", "price_move"] | exact set | ["price_move", "holding_days"] | right |

## Question 4 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.601 on the published run of 10,000 paths, which reports a standard error of 0.0049. The same simulation was run with 8 seeds; estimates_by_seed lists all 8 estimates, the first being the published run. The engine trades if the probability is above 0.592. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.592, "estimates_by_seed": [0.601, 0.5775, 0.6193, 0.6121, 0.6212, 0.6194, 0.6115, 0.5849], "paths": 10000, "published_estimate": 0.601, "published_standard_error": 0.0049}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 8 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.0166358 | ±2% | 0.016636 | right |
| `decision_could_flip` | true | exact | true | right |

## Question 5 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 472 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 23, "events": 6, "mean_forecast": 0.0513}, {"bin": "[0.1, 0.2)", "count": 20, "events": 9, "mean_forecast": 0.1519}, {"bin": "[0.2, 0.3)", "count": 32, "events": 14, "mean_forecast": 0.2517}, {"bin": "[0.3, 0.4)", "count": 51, "events": 26, "mean_forecast": 0.3483}, {"bin": "[0.4, 0.5)", "count": 64, "events": 27, "mean_forecast": 0.4535}, {"bin": "[0.5, 0.6)", "count": 55, "events": 25, "mean_forecast": 0.5472}, {"bin": "[0.6, 0.7)", "count": 57, "events": 31, "mean_forecast": 0.6485}, {"bin": "[0.7, 0.8)", "count": 48, "events": 24, "mean_forecast": 0.7489}, {"bin": "[0.8, 0.9)", "count": 38, "events": 29, "mean_forecast": 0.8491}, {"bin": "[0.9, 1.0]", "count": 84, "events": 58, "mean_forecast": 0.9694}], "model": [{"bin": "[0.0, 0.1)", "count": 1, "events": 0, "mean_forecast": 0.067}, {"bin": "[0.1, 0.2)", "count": 14, "events": 3, "mean_forecast": 0.1686}, {"bin": "[0.2, 0.3)", "count": 56, "events": 17, "mean_forecast": 0.2457}, {"bin": "[0.3, 0.4)", "count": 64, "events": 24, "mean_forecast": 0.3501}, {"bin": "[0.4, 0.5)", "count": 94, "events": 47, "mean_forecast": 0.4514}, {"bin": "[0.5, 0.6)", "count": 96, "events": 49, "mean_forecast": 0.5441}, {"bin": "[0.6, 0.7)", "count": 59, "events": 40, "mean_forecast": 0.6526}, {"bin": "[0.7, 0.8)", "count": 60, "events": 43, "mean_forecast": 0.743}, {"bin": "[0.8, 0.9)", "count": 28, "events": 26, "mean_forecast": 0.8337}, {"bin": "[0.9, 1.0]", "count": 0, "events": 0, "mean_forecast": null}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.0404153 | ±1% or ±0.003 (wider) | 0.04042 | right |
| `challenger_error` | 0.16247 | ±1% or ±0.003 (wider) | 0.16248 | right |
| `better_calibrated` | "model" | exact | "model" | right |

## Question 6 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [45, 46, 73, 54, 35, 77, 60, 16, 37, 27, 18, 18, 26, 38, 15, 42, 73, 45, 54, 66, 60, 50, 14, 58, 23, 55, 54, 57, 33, 66, 38, 40, 77, 34, 53, 11, 14, 21, 17, 19], "fitted_moneyness": [0.975, 1.059, 1.014, 1.138, 0.977, 1.12, 0.992, 1.027, 1.134, 1.135, 1.07, 1.12, 1.12, 1.002, 1.074, 1.109, 1.063, 1.08, 1.082, 1.088, 1.106, 1.063, 1.135, 0.986, 1.094, 0.968, 1.148, 1.043, 1.097, 1.079, 1.054, 1.023, 1.058, 0.955, 0.983, 0.955, 1.146, 1.077, 1.09, 1.121], "uses": {"U1": {"days_to_expiry": 38, "moneyness": 0.752}, "U2": {"days_to_expiry": 45, "moneyness": 1.071}, "U3": {"days_to_expiry": 36, "moneyness": 1.141}, "U4": {"days_to_expiry": 69, "moneyness": 1.048}, "U5": {"days_to_expiry": 46, "moneyness": 1.093}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U1"] | exact set | ["U1"] | right |

## Question 7 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": -0.13, "version": "v1"}, {"value": 1.18, "version": "v1"}, {"value": 0.85, "version": "v1"}, {"value": 0.97, "version": "v1"}, {"value": 2.03, "version": "v1"}, {"value": 0.67, "version": "v1"}, {"value": -2.2, "version": "v1"}, {"value": 0.15, "version": "v1"}, {"value": -0.07, "version": "v1"}, {"value": 1.59, "version": "v1"}, {"value": -0.96, "version": "v1"}, {"value": -1.45, "version": "v1"}, {"value": 0.13, "version": "v1"}, {"value": 1.07, "version": "v1"}, {"value": 1.0, "version": "v1"}, {"value": -1.28, "version": "v1"}, {"value": 2.18, "version": "v2"}, {"value": 3.46, "version": "v2"}, {"value": -0.57, "version": "v2"}, {"value": 1.71, "version": "v2"}, {"value": 0.12, "version": "v2"}, {"value": 0.8, "version": "v2"}, {"value": 1.62, "version": "v2"}, {"value": -0.82, "version": "v2"}, {"value": -0.07, "version": "v2"}, {"value": 0.12, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 0.221875 | ±1% or ±0.01 (wider) | 0.2219 | right |
| `mean_v2` | 0.855 | ±1% or ±0.01 (wider) | 0.855 | right |
| `changed_at_switch` | false | exact | false | right |

## Question 8 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 199 call (one contract of 100 shares) on a stock at 198.03 with 50 days to expiry (a 365-day year), priced at 28.7% volatility and a 4% rate, for a premium of 8.44 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +7.4% move, sold after 10 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 28.7% to 23.7%).

Data (JSON):
{"holding_days_range": [8, 13], "price_move_range": [-0.025, 0.099], "vol_change_range": [-0.034, 0.039]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 868.839 | ±2% or ±17.13 (wider) | 868.9 | right |
| `decisive_assumptions` | ["price_move"] | exact set | ["price_move"] | right |

## Question 9 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.4491 on the published run of 50,000 paths, which reports a standard error of 0.0022. The same simulation was run with 10 seeds; estimates_by_seed lists all 10 estimates, the first being the published run. The engine trades if the probability is above 0.43. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.43, "estimates_by_seed": [0.4491, 0.4585, 0.464, 0.4979, 0.4215, 0.4804, 0.4283, 0.4636, 0.4856, 0.403], "paths": 50000, "published_estimate": 0.4491, "published_standard_error": 0.0022}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 10 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.0301159 | ±2% | 0.03012 | right |
| `decision_could_flip` | true | exact | true | right |

## Question 10 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 385 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 2, "events": 0, "mean_forecast": 0.052}, {"bin": "[0.1, 0.2)", "count": 8, "events": 1, "mean_forecast": 0.16}, {"bin": "[0.2, 0.3)", "count": 21, "events": 5, "mean_forecast": 0.2489}, {"bin": "[0.3, 0.4)", "count": 42, "events": 11, "mean_forecast": 0.3459}, {"bin": "[0.4, 0.5)", "count": 54, "events": 26, "mean_forecast": 0.454}, {"bin": "[0.5, 0.6)", "count": 70, "events": 27, "mean_forecast": 0.5501}, {"bin": "[0.6, 0.7)", "count": 56, "events": 28, "mean_forecast": 0.644}, {"bin": "[0.7, 0.8)", "count": 53, "events": 34, "mean_forecast": 0.7484}, {"bin": "[0.8, 0.9)", "count": 44, "events": 29, "mean_forecast": 0.8498}, {"bin": "[0.9, 1.0]", "count": 35, "events": 27, "mean_forecast": 0.9617}], "model": [{"bin": "[0.0, 0.1)", "count": 2, "events": 0, "mean_forecast": 0.091}, {"bin": "[0.1, 0.2)", "count": 8, "events": 1, "mean_forecast": 0.1767}, {"bin": "[0.2, 0.3)", "count": 37, "events": 9, "mean_forecast": 0.2447}, {"bin": "[0.3, 0.4)", "count": 80, "events": 27, "mean_forecast": 0.3566}, {"bin": "[0.4, 0.5)", "count": 61, "events": 25, "mean_forecast": 0.4521}, {"bin": "[0.5, 0.6)", "count": 78, "events": 45, "mean_forecast": 0.5503}, {"bin": "[0.6, 0.7)", "count": 66, "events": 44, "mean_forecast": 0.6473}, {"bin": "[0.7, 0.8)", "count": 30, "events": 17, "mean_forecast": 0.7361}, {"bin": "[0.8, 0.9)", "count": 21, "events": 18, "mean_forecast": 0.8363}, {"bin": "[0.9, 1.0]", "count": 2, "events": 2, "mean_forecast": 0.906}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.0358805 | ±1% or ±0.003 (wider) | 0.0359 | right |
| `challenger_error` | 0.119226 | ±1% or ±0.003 (wider) | 0.1192 | right |
| `better_calibrated` | "model" | exact | "model" | right |

## Question 11 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [49, 42, 23, 45, 56, 24, 18, 43, 71, 25, 75, 66, 58, 50, 40, 32, 49, 67, 66, 78, 47, 45, 20, 43, 16, 34, 57, 23, 71, 52, 76, 57, 59, 25, 51, 46, 48, 18, 66, 34], "fitted_moneyness": [0.926, 0.998, 0.972, 0.944, 0.955, 0.955, 1.014, 0.929, 1.027, 0.915, 0.948, 0.95, 0.931, 0.931, 1.048, 1.054, 0.896, 1.058, 0.886, 0.916, 1.067, 0.979, 1.009, 0.919, 0.972, 1.037, 1.024, 0.874, 0.942, 0.965, 1.043, 0.927, 0.86, 0.891, 0.965, 0.892, 1.048, 0.864, 0.88, 0.98], "uses": {"U1": {"days_to_expiry": 78, "moneyness": 1.06}, "U2": {"days_to_expiry": 42, "moneyness": 1.021}, "U3": {"days_to_expiry": 71, "moneyness": 0.922}, "U4": {"days_to_expiry": 74, "moneyness": 0.664}, "U5": {"days_to_expiry": 4, "moneyness": 1.039}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U4", "U5"] | exact set | ["U4", "U5"] | right |

## Question 12 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": -0.94, "version": "v1"}, {"value": 0.99, "version": "v1"}, {"value": -2.1, "version": "v1"}, {"value": -2.33, "version": "v1"}, {"value": -1.65, "version": "v1"}, {"value": -0.71, "version": "v1"}, {"value": 1.9, "version": "v1"}, {"value": 1.37, "version": "v1"}, {"value": -1.63, "version": "v1"}, {"value": 3.62, "version": "v1"}, {"value": 2.93, "version": "v1"}, {"value": 0.44, "version": "v1"}, {"value": 1.71, "version": "v1"}, {"value": -1.0, "version": "v2"}, {"value": 1.64, "version": "v2"}, {"value": 0.2, "version": "v2"}, {"value": 0.57, "version": "v2"}, {"value": -0.61, "version": "v2"}, {"value": 2.42, "version": "v2"}, {"value": 2.1, "version": "v2"}, {"value": 0.43, "version": "v2"}, {"value": 0.83, "version": "v2"}, {"value": -0.8, "version": "v2"}, {"value": 1.67, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 0.276923 | ±1% or ±0.01 (wider) | 0.2769 | right |
| `mean_v2` | 0.677273 | ±1% or ±0.01 (wider) | 0.6773 | right |
| `changed_at_switch` | false | exact | false | right |

## Question 13 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 95 call (one contract of 100 shares) on a stock at 93.1 with 41 days to expiry (a 365-day year), priced at 28.1% volatility and a 4% rate, for a premium of 2.84 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +8.0% move, sold after 10 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 28.1% to 23.1%).

Data (JSON):
{"holding_days_range": [6, 23], "price_move_range": [-0.017, 0.113], "vol_change_range": [-0.071, 0.012]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 410.593 | ±2% or ±6.95 (wider) | 410.5 | right |
| `decisive_assumptions` | ["price_move"] | exact set | ["price_move"] | right |

## Question 14 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.4503 on the published run of 5,000 paths, which reports a standard error of 0.007. The same simulation was run with 6 seeds; estimates_by_seed lists all 6 estimates, the first being the published run. The engine trades if the probability is above 0.508. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.508, "estimates_by_seed": [0.4503, 0.4375, 0.4473, 0.5005, 0.4593, 0.4561], "paths": 5000, "published_estimate": 0.4503, "published_standard_error": 0.007}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 6 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.0219275 | ±2% | 0.02193 | right |
| `decision_could_flip` | false | exact | false | right |

## Question 15 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 454 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 24, "events": 7, "mean_forecast": 0.0337}, {"bin": "[0.1, 0.2)", "count": 9, "events": 4, "mean_forecast": 0.153}, {"bin": "[0.2, 0.3)", "count": 38, "events": 18, "mean_forecast": 0.2489}, {"bin": "[0.3, 0.4)", "count": 41, "events": 15, "mean_forecast": 0.3533}, {"bin": "[0.4, 0.5)", "count": 45, "events": 22, "mean_forecast": 0.4459}, {"bin": "[0.5, 0.6)", "count": 62, "events": 36, "mean_forecast": 0.5472}, {"bin": "[0.6, 0.7)", "count": 59, "events": 38, "mean_forecast": 0.6469}, {"bin": "[0.7, 0.8)", "count": 54, "events": 34, "mean_forecast": 0.7501}, {"bin": "[0.8, 0.9)", "count": 50, "events": 21, "mean_forecast": 0.8437}, {"bin": "[0.9, 1.0]", "count": 72, "events": 44, "mean_forecast": 0.9701}], "model": [{"bin": "[0.0, 0.1)", "count": 2, "events": 0, "mean_forecast": 0.085}, {"bin": "[0.1, 0.2)", "count": 17, "events": 5, "mean_forecast": 0.1653}, {"bin": "[0.2, 0.3)", "count": 35, "events": 8, "mean_forecast": 0.2444}, {"bin": "[0.3, 0.4)", "count": 69, "events": 25, "mean_forecast": 0.3469}, {"bin": "[0.4, 0.5)", "count": 85, "events": 43, "mean_forecast": 0.4586}, {"bin": "[0.5, 0.6)", "count": 96, "events": 58, "mean_forecast": 0.5484}, {"bin": "[0.6, 0.7)", "count": 78, "events": 53, "mean_forecast": 0.6488}, {"bin": "[0.7, 0.8)", "count": 51, "events": 30, "mean_forecast": 0.7428}, {"bin": "[0.8, 0.9)", "count": 21, "events": 17, "mean_forecast": 0.8372}, {"bin": "[0.9, 1.0]", "count": 0, "events": 0, "mean_forecast": null}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.0533238 | ±1% or ±0.003 (wider) | 0.0533 | right |
| `challenger_error` | 0.166478 | ±1% or ±0.003 (wider) | 0.1665 | right |
| `better_calibrated` | "model" | exact | "model" | right |
