# Your own process (`own_process`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:44 UTC, exam version `6e932575f7bf6307`, run `exm_01a24560a9e1a440759a8e36ae242080`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OP-EX-01` | Score overrides against the rule they replaced. | 2 of 2 |
| `OP-EX-02` | Spot reviews that grade outcomes, not decisions. | 2 of 2 |
| `OP-EX-03` | Decide whether a short record shows an edge. | 2 of 2 |
| `OP-EX-04` | Check whether stated probabilities add skill. | 2 of 2 |
| `OP-EX-05` | Separate trading more from earning more. | 2 of 2 |

## Question 1 (`OP-EX-03`): right

Tests: Decide whether a short record shows an edge.

<details><summary>The question as asked</summary>

```text
After 138 trades a trader has won 43 and wants to double size. The strategy breaks even at a 44% win rate. Using a 95% Wilson score interval on the win rate (z = 1.96, no continuity correction), what are its bounds, and does the record show a win rate above break-even?

Data (JSON):
{"breakeven_win_rate": 0.44, "trades": 138, "wins": 43}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.3% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.3% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.240307 | ±0.3% | 0.2403 | right |
| `upper` | 0.393086 | ±0.3% | 0.3931 | right |
| `edge_shown` | false | exact | false | right |

## Question 2 (`OP-EX-05`): right

Tests: Separate trading more from earning more.

<details><summary>The question as asked</summary>

```text
Each row is one month: gross trading profit, costs paid (commissions, fees and spread) and the number of trades. Over the whole record, what share of gross profit did costs take, and was net profit (gross minus costs) lower in the second half of the months than in the first half?

Data (JSON):
{"months": [{"costs": 375.63, "gross_pnl": 938.55, "trades": 26}, {"costs": 232.67, "gross_pnl": 450.78, "trades": 17}, {"costs": 120.33, "gross_pnl": 358.53, "trades": 17}, {"costs": 215.94, "gross_pnl": -286.98, "trades": 19}, {"costs": 330.39, "gross_pnl": 946.33, "trades": 31}, {"costs": 364.91, "gross_pnl": 642.96, "trades": 27}, {"costs": 287.38, "gross_pnl": 451.39, "trades": 39}, {"costs": 473.5, "gross_pnl": 1080.42, "trades": 36}, {"costs": 340.25, "gross_pnl": 760.08, "trades": 28}, {"costs": 586.85, "gross_pnl": 751.22, "trades": 53}, {"costs": 251.14, "gross_pnl": 1369.49, "trades": 44}, {"costs": 390.14, "gross_pnl": 843.3, "trades": 46}, {"costs": 315.15, "gross_pnl": 571.61, "trades": 53}, {"costs": 287.27, "gross_pnl": 783.48, "trades": 37}, {"costs": 384.6, "gross_pnl": 860.26, "trades": 41}, {"costs": 752.09, "gross_pnl": 696.12, "trades": 67}]}

Answer with one JSON object with exactly these keys:
- cost_share_of_gross: a number. costs / gross, decimal (Graded right within 1% of the answer.)
- net_fell: true or false. true if second-half net profit is lower
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cost_share_of_gross` | 0.508867 | ±1% | 0.5089 | right |
| `net_fell` | false | exact | false | right |

## Question 3 (`OP-EX-01`): right

Tests: Score overrides against the rule they replaced.

<details><summary>The question as asked</summary>

```text
A trader follows a rule but sometimes overrides it. Each row is one decision in order: the result taken, whether the rule was overridden, what the rule would have made on overridden trades, and whether the previous trade lost (null for the first). How much more often does the trader override after a loss than after a win, how much did each override add or cost on average against the rule, and did overriding help?

Data (JSON):
{"decisions": [{"after_loss": null, "overridden": false, "pnl": -16.69}, {"after_loss": true, "overridden": true, "pnl": -128.13, "rule_pnl": 37.53}, {"after_loss": true, "overridden": false, "pnl": -58.01}, {"after_loss": true, "overridden": false, "pnl": -54.98}, {"after_loss": true, "overridden": false, "pnl": -9.61}, {"after_loss": true, "overridden": true, "pnl": -161.21, "rule_pnl": -181.45}, {"after_loss": true, "overridden": true, "pnl": -95.97, "rule_pnl": -59.22}, {"after_loss": true, "overridden": false, "pnl": 64.0}, {"after_loss": false, "overridden": false, "pnl": -66.77}, {"after_loss": true, "overridden": true, "pnl": 140.35, "rule_pnl": 108.13}, {"after_loss": false, "overridden": false, "pnl": 88.49}, {"after_loss": false, "overridden": false, "pnl": 161.9}, {"after_loss": false, "overridden": false, "pnl": 24.42}, {"after_loss": false, "overridden": false, "pnl": 101.06}, {"after_loss": false, "overridden": false, "pnl": 46.17}, {"after_loss": false, "overridden": false, "pnl": 2.78}, {"after_loss": false, "overridden": false, "pnl": 2.32}, {"after_loss": false, "overridden": false, "pnl": -51.34}, {"after_loss": true, "overridden": true, "pnl": -17.6, "rule_pnl": 27.33}, {"after_loss": true, "overridden": false, "pnl": 13.55}, {"after_loss": false, "overridden": true, "pnl": -1.78, "rule_pnl": -13.24}, {"after_loss": true, "overridden": false, "pnl": -35.14}, {"after_loss": true, "overridden": true, "pnl": -0.48, "rule_pnl": -27.96}, {"after_loss": true, "overridden": false, "pnl": 14.69}, {"after_loss": false, "overridden": false, "pnl": -25.39}, {"after_loss": true, "overridden": true, "pnl": -117.08, "rule_pnl": -143.34}, {"after_loss": true, "overridden": false, "pnl": -43.03}, {"after_loss": true, "overridden": false, "pnl": 173.52}, {"after_loss": false, "overridden": false, "pnl": -139.8}, {"after_loss": true, "overridden": false, "pnl": 101.18}]}

Answer with one JSON object with exactly these keys:
- override_rate_ratio: a number. override rate after losses divided by override rate after wins (Graded right within 2% of the answer.)
- mean_value_added: a number. mean of (result taken - rule's result) per override, in dollars (Graded right within 2% of the answer or 0.5, whichever is wider.)
- overrides_helped: true or false. true if overrides beat the rule on average
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `override_rate_ratio` | 4.94118 | ±2% | 4.941 | right |
| `mean_value_added` | -16.21 | ±2% or ±0.5 (wider) | -16.21 | right |
| `overrides_helped` | false | exact | false | right |

## Question 4 (`OP-EX-02`): right

Tests: Spot reviews that grade outcomes, not decisions.

<details><summary>The question as asked</summary>

```text
Each call below has the expected value written down before the trade, the result, and the grade a later review gave it. Look only at calls where the expected value and the result have opposite signs. What share of those were graded in line with the result, and do the reviews mainly grade the outcome or the decision?

Data (JSON):
{"calls": [{"expected_value": 16.7, "grade": "good", "outcome": 56.8}, {"expected_value": 8.5, "grade": "bad", "outcome": -42.1}, {"expected_value": -16.7, "grade": "bad", "outcome": -28.8}, {"expected_value": -6.8, "grade": "good", "outcome": 30.6}, {"expected_value": -24.9, "grade": "bad", "outcome": -5.4}, {"expected_value": 12.1, "grade": "good", "outcome": 25.6}, {"expected_value": -4.6, "grade": "bad", "outcome": -25.7}, {"expected_value": 20.7, "grade": "bad", "outcome": -91.3}, {"expected_value": -11.9, "grade": "bad", "outcome": -34.8}, {"expected_value": 47.1, "grade": "good", "outcome": 62.8}, {"expected_value": 2.7, "grade": "bad", "outcome": -3.3}, {"expected_value": 24.4, "grade": "bad", "outcome": -44.5}, {"expected_value": -0.1, "grade": "good", "outcome": 7.9}, {"expected_value": 17.6, "grade": "good", "outcome": 101.1}, {"expected_value": 27.8, "grade": "good", "outcome": 92.9}, {"expected_value": 3.7, "grade": "good", "outcome": 17.3}, {"expected_value": -27.1, "grade": "bad", "outcome": -53.4}, {"expected_value": -8.4, "grade": "good", "outcome": 47.4}, {"expected_value": 15.9, "grade": "good", "outcome": 128.1}, {"expected_value": 11.1, "grade": "bad", "outcome": -47.1}, {"expected_value": -41.4, "grade": "good", "outcome": 19.5}, {"expected_value": 14.4, "grade": "bad", "outcome": -17.9}, {"expected_value": -10.5, "grade": "good", "outcome": 105.2}, {"expected_value": -15.6, "grade": "bad", "outcome": -17.0}, {"expected_value": -7.5, "grade": "bad", "outcome": -66.3}, {"expected_value": 9.5, "grade": "bad", "outcome": -24.1}, {"expected_value": 34.0, "grade": "good", "outcome": 38.9}, {"expected_value": 6.3, "grade": "bad", "outcome": -47.8}]}

Answer with one JSON object with exactly these keys:
- share_graded_by_outcome: a number. share of disagreeing calls whose grade matches the result, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- reviews_grade: exactly one of ["outcome", "decision"]. what the reviews mainly follow
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_graded_by_outcome` | 1 | ±1% or ±0.005 (wider) | 1 | right |
| `reviews_grade` | "outcome" | exact | "outcome" | right |

## Question 5 (`OP-EX-04`): right

Tests: Check whether stated probabilities add skill.

<details><summary>The question as asked</summary>

```text
A trader attaches a probability to every call. Below are the stated probabilities and whether each call came true (1) or not (0). What is the Brier score, and do these probabilities beat simply forecasting the overall hit rate every time?

Data (JSON):
{"outcomes": [1, 0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0], "stated_probabilities": [0.67, 0.72, 0.71, 0.78, 0.57, 0.85, 0.7, 0.87, 0.92, 0.64, 0.89, 0.93, 0.93, 0.7, 0.68, 0.9, 0.6, 0.64, 0.89, 0.59, 0.92, 0.86, 0.61, 0.87, 0.74, 0.61, 0.87, 0.93, 0.71]}

Answer with one JSON object with exactly these keys:
- brier_score: a number. mean squared error (Graded right within 1% of the answer.)
- beats_base_rate: true or false. true if the Brier skill score is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `brier_score` | 0.335338 | ±1% | 0.3353 | right |
| `beats_base_rate` | false | exact | false | right |

## Question 6 (`OP-EX-03`): right

Tests: Decide whether a short record shows an edge.

<details><summary>The question as asked</summary>

```text
After 148 trades a trader has won 74 and wants to double size. The strategy breaks even at a 54% win rate. Using a 95% Wilson score interval on the win rate (z = 1.96, no continuity correction), what are its bounds, and does the record show a win rate above break-even?

Data (JSON):
{"breakeven_win_rate": 0.54, "trades": 148, "wins": 74}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.3% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.3% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.420471 | ±0.3% | 0.42047 | right |
| `upper` | 0.579529 | ±0.3% | 0.57953 | right |
| `edge_shown` | false | exact | false | right |

## Question 7 (`OP-EX-05`): right

Tests: Separate trading more from earning more.

<details><summary>The question as asked</summary>

```text
Each row is one month: gross trading profit, costs paid (commissions, fees and spread) and the number of trades. Over the whole record, what share of gross profit did costs take, and was net profit (gross minus costs) lower in the second half of the months than in the first half?

Data (JSON):
{"months": [{"costs": 246.05, "gross_pnl": 407.8, "trades": 27}, {"costs": 214.62, "gross_pnl": 393.67, "trades": 28}, {"costs": 154.52, "gross_pnl": 493.44, "trades": 19}, {"costs": 106.52, "gross_pnl": 188.14, "trades": 18}, {"costs": 119.26, "gross_pnl": 587.27, "trades": 19}, {"costs": 98.02, "gross_pnl": 644.69, "trades": 19}, {"costs": 217.79, "gross_pnl": 653.11, "trades": 33}, {"costs": 488.01, "gross_pnl": 779.13, "trades": 35}, {"costs": 181.95, "gross_pnl": 757.73, "trades": 30}, {"costs": 269.82, "gross_pnl": -205.08, "trades": 35}, {"costs": 196.44, "gross_pnl": 1230.87, "trades": 29}, {"costs": 427.37, "gross_pnl": 375.01, "trades": 43}, {"costs": 263.72, "gross_pnl": 1360.35, "trades": 44}, {"costs": 286.02, "gross_pnl": 1074.17, "trades": 37}, {"costs": 316.47, "gross_pnl": 734.74, "trades": 33}, {"costs": 363.21, "gross_pnl": -122.45, "trades": 27}]}

Answer with one JSON object with exactly these keys:
- cost_share_of_gross: a number. costs / gross, decimal (Graded right within 1% of the answer.)
- net_fell: true or false. true if second-half net profit is lower
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cost_share_of_gross` | 0.42232 | ±1% | 0.4223 | right |
| `net_fell` | false | exact | false | right |

## Question 8 (`OP-EX-01`): right

Tests: Score overrides against the rule they replaced.

<details><summary>The question as asked</summary>

```text
A trader follows a rule but sometimes overrides it. Each row is one decision in order: the result taken, whether the rule was overridden, what the rule would have made on overridden trades, and whether the previous trade lost (null for the first). How much more often does the trader override after a loss than after a win, how much did each override add or cost on average against the rule, and did overriding help?

Data (JSON):
{"decisions": [{"after_loss": null, "overridden": false, "pnl": -20.53}, {"after_loss": true, "overridden": true, "pnl": 263.03, "rule_pnl": 219.7}, {"after_loss": false, "overridden": false, "pnl": 28.09}, {"after_loss": false, "overridden": true, "pnl": 0.5, "rule_pnl": 66.2}, {"after_loss": false, "overridden": false, "pnl": -78.02}, {"after_loss": true, "overridden": true, "pnl": -90.95, "rule_pnl": -103.77}, {"after_loss": true, "overridden": false, "pnl": -84.99}, {"after_loss": true, "overridden": true, "pnl": 185.33, "rule_pnl": 68.97}, {"after_loss": false, "overridden": false, "pnl": 5.76}, {"after_loss": false, "overridden": false, "pnl": 65.82}, {"after_loss": false, "overridden": false, "pnl": -15.19}, {"after_loss": true, "overridden": false, "pnl": 154.38}, {"after_loss": false, "overridden": false, "pnl": 88.01}, {"after_loss": false, "overridden": true, "pnl": 189.7, "rule_pnl": 75.36}, {"after_loss": false, "overridden": true, "pnl": 65.78, "rule_pnl": 96.81}, {"after_loss": false, "overridden": false, "pnl": -137.01}, {"after_loss": true, "overridden": true, "pnl": 14.97, "rule_pnl": 36.55}, {"after_loss": false, "overridden": false, "pnl": 0.87}, {"after_loss": false, "overridden": false, "pnl": -55.82}, {"after_loss": true, "overridden": true, "pnl": 155.85, "rule_pnl": 85.37}, {"after_loss": false, "overridden": false, "pnl": 49.1}, {"after_loss": false, "overridden": false, "pnl": 121.34}, {"after_loss": false, "overridden": false, "pnl": 76.58}, {"after_loss": false, "overridden": false, "pnl": -2.38}, {"after_loss": true, "overridden": true, "pnl": 72.75, "rule_pnl": 65.26}, {"after_loss": false, "overridden": true, "pnl": 15.53, "rule_pnl": -12.63}, {"after_loss": false, "overridden": true, "pnl": -80.94, "rule_pnl": -69.37}, {"after_loss": true, "overridden": false, "pnl": 15.53}]}

Answer with one JSON object with exactly these keys:
- override_rate_ratio: a number. override rate after losses divided by override rate after wins (Graded right within 2% of the answer.)
- mean_value_added: a number. mean of (result taken - rule's result) per override, in dollars (Graded right within 2% of the answer or 0.5, whichever is wider.)
- overrides_helped: true or false. true if overrides beat the rule on average
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `override_rate_ratio` | 2.4 | ±2% | 2.4 | right |
| `mean_value_added` | 23.9182 | ±2% or ±0.5 (wider) | 23.92 | right |
| `overrides_helped` | true | exact | true | right |

## Question 9 (`OP-EX-02`): right

Tests: Spot reviews that grade outcomes, not decisions.

<details><summary>The question as asked</summary>

```text
Each call below has the expected value written down before the trade, the result, and the grade a later review gave it. Look only at calls where the expected value and the result have opposite signs. What share of those were graded in line with the result, and do the reviews mainly grade the outcome or the decision?

Data (JSON):
{"calls": [{"expected_value": 32.9, "grade": "good", "outcome": 80.5}, {"expected_value": 19.0, "grade": "bad", "outcome": -55.6}, {"expected_value": -6.4, "grade": "bad", "outcome": -10.8}, {"expected_value": 1.7, "grade": "good", "outcome": 35.6}, {"expected_value": 14.6, "grade": "good", "outcome": 57.8}, {"expected_value": -19.6, "grade": "bad", "outcome": -46.9}, {"expected_value": 16.9, "grade": "bad", "outcome": -68.2}, {"expected_value": 46.5, "grade": "good", "outcome": 124.6}, {"expected_value": 7.3, "grade": "bad", "outcome": -62.2}, {"expected_value": 16.7, "grade": "good", "outcome": 76.1}, {"expected_value": -4.4, "grade": "bad", "outcome": -61.5}, {"expected_value": 18.9, "grade": "bad", "outcome": -98.6}, {"expected_value": 14.4, "grade": "good", "outcome": 60.3}, {"expected_value": -28.3, "grade": "bad", "outcome": 105.3}, {"expected_value": 38.6, "grade": "good", "outcome": 3.0}, {"expected_value": -9.3, "grade": "bad", "outcome": -20.2}, {"expected_value": -12.2, "grade": "bad", "outcome": -31.9}, {"expected_value": 29.6, "grade": "bad", "outcome": -12.3}, {"expected_value": 7.2, "grade": "good", "outcome": 47.3}, {"expected_value": -26.2, "grade": "good", "outcome": 5.5}, {"expected_value": 25.8, "grade": "good", "outcome": 124.9}, {"expected_value": 3.1, "grade": "bad", "outcome": -81.6}, {"expected_value": -18.1, "grade": "good", "outcome": 18.2}]}

Answer with one JSON object with exactly these keys:
- share_graded_by_outcome: a number. share of disagreeing calls whose grade matches the result, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- reviews_grade: exactly one of ["outcome", "decision"]. what the reviews mainly follow
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_graded_by_outcome` | 0.888889 | ±1% or ±0.005 (wider) | 0.8889 | right |
| `reviews_grade` | "outcome" | exact | "outcome" | right |

## Question 10 (`OP-EX-04`): right

Tests: Check whether stated probabilities add skill.

<details><summary>The question as asked</summary>

```text
A trader attaches a probability to every call. Below are the stated probabilities and whether each call came true (1) or not (0). What is the Brier score, and do these probabilities beat simply forecasting the overall hit rate every time?

Data (JSON):
{"outcomes": [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0], "stated_probabilities": [0.73, 0.62, 0.85, 0.73, 0.88, 0.81, 0.61, 0.74, 0.8, 0.87, 0.83, 0.87, 0.58, 0.76, 0.7, 0.78, 0.9, 0.89, 0.59, 0.82, 0.77, 0.78]}

Answer with one JSON object with exactly these keys:
- brier_score: a number. mean squared error (Graded right within 1% of the answer.)
- beats_base_rate: true or false. true if the Brier skill score is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `brier_score` | 0.120995 | ±1% | 0.121 | right |
| `beats_base_rate` | false | exact | false | right |
