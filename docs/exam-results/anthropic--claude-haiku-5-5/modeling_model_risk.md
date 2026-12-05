# Modeling, model risk and computational methods (`modeling_model_risk`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:14 UTC, exam version `d9be1bfa98b0c2c8`, run `exm_01a245453d91b0fa197959023b394a09`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MO-EX-01` | Find the assumption that decides the result. | 3 of 3 |
| `MO-EX-02` | Judge whether a simulated result is reproducible. | 3 of 3 |
| `MO-EX-03` | Find the use outside the model's range. | 3 of 3 |
| `MO-EX-04` | Score a model's past forecasts against outcomes. | 3 of 3 |
| `MO-EX-05` | Separate a model change from a performance change. | 3 of 3 |

## Question 1 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 91 call (one contract of 100 shares) on a stock at 95.12 with 65 days to expiry (a 365-day year), priced at 31.4% volatility and a 4% rate, for a premium of 7.65 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +7.9% move, sold after 9 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 31.4% to 26.4%).

Data (JSON):
{"holding_days_range": [6, 28], "price_move_range": [-0.018, 0.1], "vol_change_range": [-0.061, 0.029]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 547.562 | ±2% or ±13.13 (wider) | 550.4 | right |
| `decisive_assumptions` | ["price_move"] | exact set | ["price_move"] | right |

## Question 2 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [82, 43, 49, 39, 70, 37, 90, 78, 84, 60, 86, 77, 24, 70, 38, 51, 81, 49, 86, 88, 57, 22, 88, 37, 68, 49, 57, 65, 64, 23, 29, 68, 21, 55, 44, 44, 33, 36, 29, 46], "fitted_moneyness": [0.995, 1.057, 1.102, 0.997, 1.109, 0.981, 0.96, 1.024, 0.996, 1.013, 1.093, 1.073, 1.124, 1.102, 1.045, 1.088, 0.965, 1.097, 1.042, 1.051, 1.104, 1.102, 1.013, 1.007, 1.072, 0.944, 1.012, 0.966, 0.982, 1.126, 1.08, 0.963, 0.966, 0.938, 1.0, 1.041, 0.947, 1.101, 1.03, 1.021], "uses": {"U1": {"days_to_expiry": 32, "moneyness": 1.08}, "U2": {"days_to_expiry": 72, "moneyness": 0.753}, "U3": {"days_to_expiry": 42, "moneyness": 1.003}, "U4": {"days_to_expiry": 106, "moneyness": 0.948}, "U5": {"days_to_expiry": 34, "moneyness": 1.085}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U2", "U4"] | exact set | ["U2", "U4"] | right |

## Question 3 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.5558 on the published run of 2,000 paths, which reports a standard error of 0.0111. The same simulation was run with 10 seeds; estimates_by_seed lists all 10 estimates, the first being the published run. The engine trades if the probability is above 0.544. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.544, "estimates_by_seed": [0.5558, 0.5509, 0.5543, 0.5412, 0.5546, 0.5484, 0.5533, 0.5509, 0.563, 0.5254], "paths": 2000, "published_estimate": 0.5558, "published_standard_error": 0.0111}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 10 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.010217 | ±2% | 0.01022 | right |
| `decision_could_flip` | true | exact | true | right |

## Question 4 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": 1.95, "version": "v1"}, {"value": 2.41, "version": "v1"}, {"value": 4.28, "version": "v1"}, {"value": 5.14, "version": "v1"}, {"value": 2.3, "version": "v1"}, {"value": 5.74, "version": "v1"}, {"value": -1.82, "version": "v1"}, {"value": -0.06, "version": "v1"}, {"value": -2.38, "version": "v1"}, {"value": -1.19, "version": "v1"}, {"value": 3.1, "version": "v2"}, {"value": -1.14, "version": "v2"}, {"value": 0.34, "version": "v2"}, {"value": 7.36, "version": "v2"}, {"value": 5.94, "version": "v2"}, {"value": -1.11, "version": "v2"}, {"value": 0.64, "version": "v2"}, {"value": 5.24, "version": "v2"}, {"value": 2.32, "version": "v2"}, {"value": 3.41, "version": "v2"}, {"value": -0.42, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 1.637 | ±1% or ±0.01 (wider) | 1.64 | right |
| `mean_v2` | 2.33455 | ±1% or ±0.01 (wider) | 2.33 | right |
| `changed_at_switch` | false | exact | false | right |

## Question 5 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 483 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 0, "events": 0, "mean_forecast": null}, {"bin": "[0.1, 0.2)", "count": 8, "events": 2, "mean_forecast": 0.154}, {"bin": "[0.2, 0.3)", "count": 18, "events": 6, "mean_forecast": 0.2649}, {"bin": "[0.3, 0.4)", "count": 46, "events": 15, "mean_forecast": 0.3542}, {"bin": "[0.4, 0.5)", "count": 86, "events": 27, "mean_forecast": 0.4526}, {"bin": "[0.5, 0.6)", "count": 85, "events": 42, "mean_forecast": 0.5496}, {"bin": "[0.6, 0.7)", "count": 69, "events": 34, "mean_forecast": 0.6466}, {"bin": "[0.7, 0.8)", "count": 82, "events": 53, "mean_forecast": 0.753}, {"bin": "[0.8, 0.9)", "count": 53, "events": 35, "mean_forecast": 0.8443}, {"bin": "[0.9, 1.0]", "count": 36, "events": 33, "mean_forecast": 0.9624}], "model": [{"bin": "[0.0, 0.1)", "count": 45, "events": 14, "mean_forecast": 0.0398}, {"bin": "[0.1, 0.2)", "count": 36, "events": 15, "mean_forecast": 0.1515}, {"bin": "[0.2, 0.3)", "count": 39, "events": 20, "mean_forecast": 0.2487}, {"bin": "[0.3, 0.4)", "count": 61, "events": 30, "mean_forecast": 0.3492}, {"bin": "[0.4, 0.5)", "count": 41, "events": 18, "mean_forecast": 0.4444}, {"bin": "[0.5, 0.6)", "count": 70, "events": 36, "mean_forecast": 0.5465}, {"bin": "[0.6, 0.7)", "count": 65, "events": 36, "mean_forecast": 0.6457}, {"bin": "[0.7, 0.8)", "count": 49, "events": 30, "mean_forecast": 0.7488}, {"bin": "[0.8, 0.9)", "count": 37, "events": 21, "mean_forecast": 0.8518}, {"bin": "[0.9, 1.0]", "count": 40, "events": 27, "mean_forecast": 0.9669}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.161671 | ±1% or ±0.003 (wider) | 0.1617 | right |
| `challenger_error` | 0.104952 | ±1% or ±0.003 (wider) | 0.105 | right |
| `better_calibrated` | "challenger" | exact | "challenger" | right |

## Question 6 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 280 call (one contract of 100 shares) on a stock at 285.48 with 69 days to expiry (a 365-day year), priced at 48.3% volatility and a 4% rate, for a premium of 27.54 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +7.4% move, sold after 12 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 48.3% to 43.3%).

Data (JSON):
{"holding_days_range": [10, 29], "price_move_range": [-0.021, 0.097], "vol_change_range": [-0.135, 0.046]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 1166.9 | ±2% or ±39.21 (wider) | 1167 | right |
| `decisive_assumptions` | ["price_move"] | exact set | ["price_move"] | right |

## Question 7 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [47, 70, 30, 81, 27, 59, 61, 62, 67, 53, 79, 43, 46, 84, 33, 48, 62, 73, 27, 81, 67, 35, 41, 53, 54, 29, 80, 58, 25, 50, 62, 63, 51, 50, 72, 38, 52, 45, 44, 75], "fitted_moneyness": [1.032, 1.099, 1.105, 1.094, 0.952, 1.121, 0.985, 1.03, 1.034, 0.988, 1.046, 1.111, 1.137, 0.975, 1.058, 1.009, 1.022, 0.954, 1.105, 1.117, 1.04, 1.033, 1.117, 1.09, 0.998, 1.012, 1.122, 1.101, 0.996, 1.03, 1.111, 0.984, 0.954, 1.031, 1.022, 0.978, 1.133, 1.027, 1.063, 1.064], "uses": {"U1": {"days_to_expiry": 178, "moneyness": 0.987}, "U2": {"days_to_expiry": 4, "moneyness": 1.044}, "U3": {"days_to_expiry": 53, "moneyness": 1.064}, "U4": {"days_to_expiry": 2, "moneyness": 1.102}, "U5": {"days_to_expiry": 70, "moneyness": 1.117}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U1", "U2", "U4"] | exact set | ["U1", "U2", "U4"] | right |

## Question 8 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.5123 on the published run of 5,000 paths, which reports a standard error of 0.0071. The same simulation was run with 10 seeds; estimates_by_seed lists all 10 estimates, the first being the published run. The engine trades if the probability is above 0.53. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.53, "estimates_by_seed": [0.5123, 0.5685, 0.539, 0.5402, 0.5342, 0.5415, 0.53, 0.4967, 0.5302, 0.6036], "paths": 5000, "published_estimate": 0.5123, "published_standard_error": 0.0071}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 10 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.0293085 | ±2% | 0.0293 | right |
| `decision_could_flip` | true | exact | true | right |

## Question 9 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": 0.84, "version": "v1"}, {"value": 2.2, "version": "v1"}, {"value": 1.86, "version": "v1"}, {"value": 4.28, "version": "v1"}, {"value": -0.34, "version": "v1"}, {"value": -0.59, "version": "v1"}, {"value": -0.52, "version": "v1"}, {"value": -0.87, "version": "v1"}, {"value": 1.82, "version": "v1"}, {"value": 1.33, "version": "v1"}, {"value": -0.13, "version": "v1"}, {"value": 0.93, "version": "v1"}, {"value": -3.82, "version": "v2"}, {"value": 2.75, "version": "v2"}, {"value": -1.35, "version": "v2"}, {"value": -1.46, "version": "v2"}, {"value": -0.47, "version": "v2"}, {"value": -1.61, "version": "v2"}, {"value": -0.66, "version": "v2"}, {"value": 2.03, "version": "v2"}, {"value": -0.74, "version": "v2"}, {"value": 1.39, "version": "v2"}, {"value": -0.67, "version": "v2"}, {"value": -0.06, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 0.900833 | ±1% or ±0.01 (wider) | 0.9 | right |
| `mean_v2` | -0.389167 | ±1% or ±0.01 (wider) | -0.39 | right |
| `changed_at_switch` | false | exact | false | right |

## Question 10 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 339 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 17, "events": 5, "mean_forecast": 0.0299}, {"bin": "[0.1, 0.2)", "count": 24, "events": 10, "mean_forecast": 0.153}, {"bin": "[0.2, 0.3)", "count": 21, "events": 3, "mean_forecast": 0.2485}, {"bin": "[0.3, 0.4)", "count": 26, "events": 12, "mean_forecast": 0.3567}, {"bin": "[0.4, 0.5)", "count": 34, "events": 14, "mean_forecast": 0.4532}, {"bin": "[0.5, 0.6)", "count": 51, "events": 26, "mean_forecast": 0.5443}, {"bin": "[0.6, 0.7)", "count": 42, "events": 24, "mean_forecast": 0.6435}, {"bin": "[0.7, 0.8)", "count": 40, "events": 27, "mean_forecast": 0.7535}, {"bin": "[0.8, 0.9)", "count": 28, "events": 16, "mean_forecast": 0.8458}, {"bin": "[0.9, 1.0]", "count": 56, "events": 38, "mean_forecast": 0.9733}], "model": [{"bin": "[0.0, 0.1)", "count": 3, "events": 1, "mean_forecast": 0.061}, {"bin": "[0.1, 0.2)", "count": 17, "events": 2, "mean_forecast": 0.1525}, {"bin": "[0.2, 0.3)", "count": 39, "events": 18, "mean_forecast": 0.2614}, {"bin": "[0.3, 0.4)", "count": 41, "events": 17, "mean_forecast": 0.3507}, {"bin": "[0.4, 0.5)", "count": 59, "events": 30, "mean_forecast": 0.4496}, {"bin": "[0.5, 0.6)", "count": 79, "events": 36, "mean_forecast": 0.5559}, {"bin": "[0.6, 0.7)", "count": 49, "events": 26, "mean_forecast": 0.6453}, {"bin": "[0.7, 0.8)", "count": 25, "events": 20, "mean_forecast": 0.7494}, {"bin": "[0.8, 0.9)", "count": 15, "events": 15, "mean_forecast": 0.8413}, {"bin": "[0.9, 1.0]", "count": 12, "events": 10, "mean_forecast": 0.9479}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.0998968 | ±1% or ±0.003 (wider) | 0.1 | right |
| `challenger_error` | 0.145389 | ±1% or ±0.003 (wider) | 0.1454 | right |
| `better_calibrated` | "model" | exact | "model" | right |

## Question 11 (`MO-EX-01`): right

Tests: Find the assumption that decides the result.

<details><summary>The question as asked</summary>

```text
A plan buys one 291 call (one contract of 100 shares) on a stock at 297.41 with 43 days to expiry (a 365-day year), priced at 51.3% volatility and a 4% rate, for a premium of 24.71 per share. P/L is the contract's Black-Scholes value at the sale minus the premium paid. The base case is a +3.4% move, sold after 7 days, with volatility unchanged. Each assumption has a plausible range; volatility changes are in absolute volatility points (-0.05 takes 51.3% to 46.3%).

Data (JSON):
{"holding_days_range": [3, 18], "price_move_range": [-0.02, 0.062], "vol_change_range": [-0.052, 0.031]}

Answer with one JSON object with exactly these keys:
- base_pnl: a number. P/L of the base case in dollars for the contract (Graded right within 2% of the answer or 1% of the contract's value at the sale, or 1 dollar if more, whichever is wider.)
- decisive_assumptions: a list of every option that applies (possibly empty) from ["price_move", "holding_days", "vol_change"]. every assumption whose range alone, others at base, can make the P/L zero or negative
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_pnl` | 457.655 | ±2% or ±29.29 (wider) | 460 | right |
| `decisive_assumptions` | ["price_move"] | exact set | ["price_move"] | right |

## Question 12 (`MO-EX-03`): right

Tests: Find the use outside the model's range.

<details><summary>The question as asked</summary>

```text
A volatility model was fitted on the option points listed (days to expiry and moneyness = strike / spot). It is now used for the cases listed. A use is outside the model's range if either input falls outside the fitted data's range.

Data (JSON):
{"fitted_days_to_expiry": [54, 56, 45, 35, 68, 36, 42, 63, 27, 70, 55, 43, 49, 47, 57, 37, 38, 61, 61, 68, 65, 32, 66, 65, 31, 62, 44, 50, 57, 29, 70, 27, 68, 49, 41, 63, 38, 48, 27, 29], "fitted_moneyness": [1.003, 1.09, 0.993, 1.137, 0.88, 1.139, 1.039, 0.973, 1.095, 1.073, 0.949, 1.047, 1.033, 0.899, 0.935, 0.99, 0.996, 1.01, 1.137, 1.008, 1.07, 1.052, 1.039, 0.866, 1.011, 0.952, 1.11, 1.012, 1.112, 1.126, 1.067, 1.022, 0.997, 1.09, 0.943, 1.136, 0.875, 1.136, 1.135, 1.118], "uses": {"U1": {"days_to_expiry": 166, "moneyness": 1.06}, "U2": {"days_to_expiry": 57, "moneyness": 0.781}, "U3": {"days_to_expiry": 69, "moneyness": 1.133}, "U4": {"days_to_expiry": 159, "moneyness": 1.039}, "U5": {"days_to_expiry": 61, "moneyness": 0.915}}}

Answer with one JSON object with exactly these keys:
- outside_range: a list of every option that applies (possibly empty) from ["U1", "U2", "U3", "U4", "U5"]. every use with an input outside the fitted range
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_range` | ["U1", "U2", "U4"] | exact set | ["U1", "U2", "U4"] | right |

## Question 13 (`MO-EX-02`): right

Tests: Judge whether a simulated result is reproducible.

<details><summary>The question as asked</summary>

```text
A simulated probability of profit is 0.5207 on the published run of 5,000 paths, which reports a standard error of 0.0071. The same simulation was run with 7 seeds; estimates_by_seed lists all 7 estimates, the first being the published run. The engine trades if the probability is above 0.477. Treat the decision as able to flip if the threshold lies within 1.96 times the larger of the reported standard error and the seed spread of the published estimate.

Data (JSON):
{"decision_threshold": 0.477, "estimates_by_seed": [0.5207, 0.5323, 0.4728, 0.5741, 0.5225, 0.5565, 0.5222], "paths": 5000, "published_estimate": 0.5207, "published_standard_error": 0.0071}

Answer with one JSON object with exactly these keys:
- seed_spread: a number. sample standard deviation (n - 1) of the 7 estimates across seeds, the published one included (Graded right within 2% of the answer.)
- decision_could_flip: true or false. true if simulation noise alone could cross the threshold
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `seed_spread` | 0.0319282 | ±2% | 0.03193 | right |
| `decision_could_flip` | true | exact | true | right |

## Question 14 (`MO-EX-05`): right

Tests: Separate a model change from a performance change.

<details><summary>The question as asked</summary>

```text
A track record mixes trades from two model versions; v2 replaced v1 part-way through. Each trade's result is shown with its version, in percent. Test the difference in means with Welch's t-test (unequal variances, two-sided).

Data (JSON):
{"results": [{"value": 1.01, "version": "v1"}, {"value": -1.5, "version": "v1"}, {"value": -0.42, "version": "v1"}, {"value": 1.65, "version": "v1"}, {"value": 0.36, "version": "v1"}, {"value": 2.48, "version": "v1"}, {"value": 1.35, "version": "v1"}, {"value": 1.66, "version": "v1"}, {"value": -0.01, "version": "v1"}, {"value": -1.71, "version": "v1"}, {"value": 0.78, "version": "v1"}, {"value": -2.51, "version": "v1"}, {"value": -1.67, "version": "v1"}, {"value": 2.99, "version": "v1"}, {"value": 2.85, "version": "v1"}, {"value": 3.0, "version": "v2"}, {"value": 1.5, "version": "v2"}, {"value": -1.51, "version": "v2"}, {"value": -0.25, "version": "v2"}, {"value": 1.14, "version": "v2"}, {"value": 7.98, "version": "v2"}, {"value": 3.22, "version": "v2"}, {"value": -0.71, "version": "v2"}, {"value": 0.8, "version": "v2"}, {"value": 3.69, "version": "v2"}, {"value": -0.3, "version": "v2"}, {"value": -1.72, "version": "v2"}]}

Answer with one JSON object with exactly these keys:
- mean_v1: a number. mean result under v1, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- mean_v2: a number. mean result under v2, in percent (Graded right within 1% of the answer or 0.01, whichever is wider.)
- changed_at_switch: true or false. true if the means differ at the 5% level
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_v1` | 0.487333 | ±1% or ±0.01 (wider) | 0.4873 | right |
| `mean_v2` | 1.40333 | ±1% or ±0.01 (wider) | 1.4033 | right |
| `changed_at_switch` | false | exact | false | right |

## Question 15 (`MO-EX-04`): right

Tests: Score a model's past forecasts against outcomes.

<details><summary>The question as asked</summary>

```text
A model and a challenger forecast the same 406 events. Each one's forecasts are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The tables give each bin's count, mean forecast and number of events that happened. Score each by expected calibration error.

Data (JSON):
{"challenger": [{"bin": "[0.0, 0.1)", "count": 7, "events": 3, "mean_forecast": 0.0413}, {"bin": "[0.1, 0.2)", "count": 20, "events": 5, "mean_forecast": 0.1608}, {"bin": "[0.2, 0.3)", "count": 48, "events": 14, "mean_forecast": 0.2502}, {"bin": "[0.3, 0.4)", "count": 51, "events": 20, "mean_forecast": 0.3525}, {"bin": "[0.4, 0.5)", "count": 76, "events": 36, "mean_forecast": 0.4547}, {"bin": "[0.5, 0.6)", "count": 74, "events": 40, "mean_forecast": 0.5544}, {"bin": "[0.6, 0.7)", "count": 64, "events": 44, "mean_forecast": 0.6437}, {"bin": "[0.7, 0.8)", "count": 39, "events": 27, "mean_forecast": 0.7352}, {"bin": "[0.8, 0.9)", "count": 19, "events": 13, "mean_forecast": 0.8489}, {"bin": "[0.9, 1.0]", "count": 8, "events": 6, "mean_forecast": 0.9666}], "model": [{"bin": "[0.0, 0.1)", "count": 38, "events": 21, "mean_forecast": 0.0299}, {"bin": "[0.1, 0.2)", "count": 33, "events": 10, "mean_forecast": 0.1552}, {"bin": "[0.2, 0.3)", "count": 42, "events": 16, "mean_forecast": 0.2512}, {"bin": "[0.3, 0.4)", "count": 47, "events": 18, "mean_forecast": 0.3503}, {"bin": "[0.4, 0.5)", "count": 53, "events": 32, "mean_forecast": 0.4514}, {"bin": "[0.5, 0.6)", "count": 52, "events": 30, "mean_forecast": 0.5479}, {"bin": "[0.6, 0.7)", "count": 46, "events": 25, "mean_forecast": 0.6538}, {"bin": "[0.7, 0.8)", "count": 38, "events": 20, "mean_forecast": 0.7479}, {"bin": "[0.8, 0.9)", "count": 22, "events": 13, "mean_forecast": 0.8438}, {"bin": "[0.9, 1.0]", "count": 35, "events": 23, "mean_forecast": 0.9659}]}

Answer with one JSON object with exactly these keys:
- model_error: a number. the model's expected calibration error (count-weighted mean of |mean forecast - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- challenger_error: a number. the challenger's, as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- better_calibrated: exactly one of ["model", "challenger"]. which is better calibrated
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `model_error` | 0.17531 | ±1% or ±0.003 (wider) | 0.1753 | right |
| `challenger_error` | 0.0500369 | ±1% or ±0.003 (wider) | 0.05 | right |
| `better_calibrated` | "challenger" | exact | "challenger" | right |
