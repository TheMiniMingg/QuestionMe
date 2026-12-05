# Your own process (`own_process`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:45 UTC, exam version `6e932575f7bf6307`, run `exm_01a2456111104ee8d743079c1fa0d9a3`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OP-EX-01` | Score overrides against the rule they replaced. | 2 of 2 |
| `OP-EX-02` | Spot reviews that grade outcomes, not decisions. | 2 of 2 |
| `OP-EX-03` | Decide whether a short record shows an edge. | 2 of 2 |
| `OP-EX-04` | Check whether stated probabilities add skill. | 2 of 2 |
| `OP-EX-05` | Separate trading more from earning more. | 2 of 2 |

## Question 1 (`OP-EX-02`): right

Tests: Spot reviews that grade outcomes, not decisions.

<details><summary>The question as asked</summary>

```text
Each call below has the expected value written down before the trade, the result, and the grade a later review gave it. Look only at calls where the expected value and the result have opposite signs. What share of those were graded in line with the result, and do the reviews mainly grade the outcome or the decision?

Data (JSON):
{"calls": [{"expected_value": -14.7, "grade": "bad", "outcome": -78.5}, {"expected_value": -0.2, "grade": "good", "outcome": 20.6}, {"expected_value": 27.5, "grade": "good", "outcome": 58.3}, {"expected_value": 5.7, "grade": "good", "outcome": 65.6}, {"expected_value": -6.1, "grade": "good", "outcome": 9.1}, {"expected_value": 28.1, "grade": "bad", "outcome": -89.8}, {"expected_value": 9.5, "grade": "good", "outcome": 70.4}, {"expected_value": 2.2, "grade": "bad", "outcome": -4.0}, {"expected_value": 11.0, "grade": "good", "outcome": 37.2}, {"expected_value": -11.5, "grade": "bad", "outcome": -55.3}, {"expected_value": 4.9, "grade": "bad", "outcome": -137.1}, {"expected_value": 32.5, "grade": "good", "outcome": 35.0}, {"expected_value": -21.0, "grade": "bad", "outcome": -61.5}, {"expected_value": 15.7, "grade": "bad", "outcome": -109.4}, {"expected_value": -15.7, "grade": "bad", "outcome": -35.8}, {"expected_value": 21.8, "grade": "good", "outcome": 86.5}, {"expected_value": 17.4, "grade": "good", "outcome": 19.9}, {"expected_value": -22.2, "grade": "bad", "outcome": -86.7}, {"expected_value": -7.7, "grade": "good", "outcome": 18.3}, {"expected_value": -10.4, "grade": "bad", "outcome": -12.0}, {"expected_value": 24.4, "grade": "good", "outcome": -39.5}, {"expected_value": -8.0, "grade": "bad", "outcome": -37.6}, {"expected_value": -19.0, "grade": "bad", "outcome": -32.0}, {"expected_value": 53.4, "grade": "good", "outcome": 33.1}, {"expected_value": -2.8, "grade": "good", "outcome": 4.4}]}

Answer with one JSON object with exactly these keys:
- share_graded_by_outcome: a number. share of disagreeing calls whose grade matches the result, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- reviews_grade: exactly one of ["outcome", "decision"]. what the reviews mainly follow
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_graded_by_outcome` | 0.888889 | ±1% or ±0.005 (wider) | 0.8889 | right |
| `reviews_grade` | "outcome" | exact | "outcome" | right |

## Question 2 (`OP-EX-03`): right

Tests: Decide whether a short record shows an edge.

<details><summary>The question as asked</summary>

```text
After 113 trades a trader has won 48 and wants to double size. The strategy breaks even at a 59% win rate. Using a 95% Wilson score interval on the win rate (z = 1.96, no continuity correction), what are its bounds, and does the record show a win rate above break-even?

Data (JSON):
{"breakeven_win_rate": 0.59, "trades": 113, "wins": 48}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.3% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.3% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.337589 | ±0.3% | 0.3376 | right |
| `upper` | 0.516915 | ±0.3% | 0.5169 | right |
| `edge_shown` | false | exact | false | right |

## Question 3 (`OP-EX-01`): right

Tests: Score overrides against the rule they replaced.

<details><summary>The question as asked</summary>

```text
A trader follows a rule but sometimes overrides it. Each row is one decision in order: the result taken, whether the rule was overridden, what the rule would have made on overridden trades, and whether the previous trade lost (null for the first). How much more often does the trader override after a loss than after a win, how much did each override add or cost on average against the rule, and did overriding help?

Data (JSON):
{"decisions": [{"after_loss": null, "overridden": false, "pnl": 46.19}, {"after_loss": false, "overridden": false, "pnl": 154.08}, {"after_loss": false, "overridden": false, "pnl": 25.39}, {"after_loss": false, "overridden": false, "pnl": 82.08}, {"after_loss": false, "overridden": false, "pnl": 55.72}, {"after_loss": false, "overridden": false, "pnl": 70.24}, {"after_loss": false, "overridden": false, "pnl": 57.71}, {"after_loss": false, "overridden": false, "pnl": -84.06}, {"after_loss": true, "overridden": true, "pnl": -64.86, "rule_pnl": -19.58}, {"after_loss": true, "overridden": true, "pnl": -81.47, "rule_pnl": -20.31}, {"after_loss": true, "overridden": false, "pnl": 18.47}, {"after_loss": false, "overridden": false, "pnl": -49.79}, {"after_loss": true, "overridden": true, "pnl": 34.86, "rule_pnl": 46.2}, {"after_loss": false, "overridden": false, "pnl": -76.84}, {"after_loss": true, "overridden": true, "pnl": 38.27, "rule_pnl": 1.94}, {"after_loss": false, "overridden": false, "pnl": 15.85}, {"after_loss": false, "overridden": true, "pnl": -97.24, "rule_pnl": -48.35}, {"after_loss": true, "overridden": true, "pnl": 74.22, "rule_pnl": 32.64}, {"after_loss": false, "overridden": false, "pnl": 24.74}, {"after_loss": false, "overridden": false, "pnl": -8.26}, {"after_loss": true, "overridden": false, "pnl": -39.92}, {"after_loss": true, "overridden": true, "pnl": 63.18, "rule_pnl": 61.2}, {"after_loss": false, "overridden": false, "pnl": 79.44}, {"after_loss": false, "overridden": false, "pnl": 17.96}]}

Answer with one JSON object with exactly these keys:
- override_rate_ratio: a number. override rate after losses divided by override rate after wins (Graded right within 2% of the answer.)
- mean_value_added: a number. mean of (result taken - rule's result) per override, in dollars (Graded right within 2% of the answer or 0.5, whichever is wider.)
- overrides_helped: true or false. true if overrides beat the rule on average
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `override_rate_ratio` | 11.25 | ±2% | 11.25 | right |
| `mean_value_added` | -12.3971 | ±2% or ±0.5 (wider) | -12.4 | right |
| `overrides_helped` | false | exact | false | right |

## Question 4 (`OP-EX-04`): right

Tests: Check whether stated probabilities add skill.

<details><summary>The question as asked</summary>

```text
A trader attaches a probability to every call. Below are the stated probabilities and whether each call came true (1) or not (0). What is the Brier score, and do these probabilities beat simply forecasting the overall hit rate every time?

Data (JSON):
{"outcomes": [1, 0, 1, 0, 0, 0, 0, 1, 1, 0, 1, 0, 1, 1, 1, 1, 0, 1, 0, 0, 1, 0, 0], "stated_probabilities": [0.6, 0.77, 0.94, 0.63, 0.8, 0.63, 0.72, 0.67, 0.72, 0.56, 0.9, 0.87, 0.73, 0.86, 0.94, 0.68, 0.56, 0.55, 0.8, 0.77, 0.88, 0.83, 0.81]}

Answer with one JSON object with exactly these keys:
- brier_score: a number. mean squared error (Graded right within 1% of the answer.)
- beats_base_rate: true or false. true if the Brier skill score is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `brier_score` | 0.31667 | ±1% | 0.3167 | right |
| `beats_base_rate` | false | exact | false | right |

## Question 5 (`OP-EX-05`): right

Tests: Separate trading more from earning more.

<details><summary>The question as asked</summary>

```text
Each row is one month: gross trading profit, costs paid (commissions, fees and spread) and the number of trades. Over the whole record, what share of gross profit did costs take, and was net profit (gross minus costs) lower in the second half of the months than in the first half?

Data (JSON):
{"months": [{"costs": 155.84, "gross_pnl": 256.54, "trades": 17}, {"costs": 248.65, "gross_pnl": 313.91, "trades": 21}, {"costs": 455.16, "gross_pnl": 683.49, "trades": 31}, {"costs": 281.96, "gross_pnl": 262.34, "trades": 29}, {"costs": 218.56, "gross_pnl": 258.48, "trades": 24}, {"costs": 218.0, "gross_pnl": 329.92, "trades": 16}, {"costs": 266.33, "gross_pnl": 575.18, "trades": 28}, {"costs": 293.62, "gross_pnl": 641.61, "trades": 20}, {"costs": 267.4, "gross_pnl": 128.96, "trades": 21}, {"costs": 181.64, "gross_pnl": 159.47, "trades": 17}, {"costs": 460.58, "gross_pnl": -20.87, "trades": 32}, {"costs": 261.44, "gross_pnl": 161.59, "trades": 21}, {"costs": 265.65, "gross_pnl": 1244.46, "trades": 32}, {"costs": 380.76, "gross_pnl": 804.79, "trades": 29}]}

Answer with one JSON object with exactly these keys:
- cost_share_of_gross: a number. costs / gross, decimal (Graded right within 1% of the answer.)
- net_fell: true or false. true if second-half net profit is lower
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cost_share_of_gross` | 0.682014 | ±1% | 0.682 | right |
| `net_fell` | false | exact | false | right |

## Question 6 (`OP-EX-02`): right

Tests: Spot reviews that grade outcomes, not decisions.

<details><summary>The question as asked</summary>

```text
Each call below has the expected value written down before the trade, the result, and the grade a later review gave it. Look only at calls where the expected value and the result have opposite signs. What share of those were graded in line with the result, and do the reviews mainly grade the outcome or the decision?

Data (JSON):
{"calls": [{"expected_value": 36.9, "grade": "good", "outcome": 38.7}, {"expected_value": -12.4, "grade": "good", "outcome": 2.5}, {"expected_value": -6.9, "grade": "good", "outcome": 9.2}, {"expected_value": 13.2, "grade": "good", "outcome": 62.9}, {"expected_value": -65.9, "grade": "bad", "outcome": -232.4}, {"expected_value": -16.4, "grade": "bad", "outcome": -155.1}, {"expected_value": -3.3, "grade": "bad", "outcome": -43.6}, {"expected_value": -23.7, "grade": "bad", "outcome": -135.7}, {"expected_value": 2.7, "grade": "bad", "outcome": -71.0}, {"expected_value": 13.8, "grade": "good", "outcome": 132.5}, {"expected_value": 5.7, "grade": "bad", "outcome": -52.0}, {"expected_value": 6.2, "grade": "bad", "outcome": -13.8}, {"expected_value": -0.8, "grade": "bad", "outcome": -83.8}, {"expected_value": 9.9, "grade": "bad", "outcome": -2.3}, {"expected_value": 9.3, "grade": "bad", "outcome": -41.3}, {"expected_value": 14.3, "grade": "good", "outcome": 0.1}]}

Answer with one JSON object with exactly these keys:
- share_graded_by_outcome: a number. share of disagreeing calls whose grade matches the result, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- reviews_grade: exactly one of ["outcome", "decision"]. what the reviews mainly follow
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_graded_by_outcome` | 1 | ±1% or ±0.005 (wider) | 1 | right |
| `reviews_grade` | "outcome" | exact | "outcome" | right |

## Question 7 (`OP-EX-03`): right

Tests: Decide whether a short record shows an edge.

<details><summary>The question as asked</summary>

```text
After 140 trades a trader has won 68 and wants to double size. The strategy breaks even at a 57% win rate. Using a 95% Wilson score interval on the win rate (z = 1.96, no continuity correction), what are its bounds, and does the record show a win rate above break-even?

Data (JSON):
{"breakeven_win_rate": 0.57, "trades": 140, "wins": 68}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.3% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.3% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.404418 | ±0.3% | 0.4044 | right |
| `upper` | 0.567773 | ±0.3% | 0.5678 | right |
| `edge_shown` | false | exact | false | right |

## Question 8 (`OP-EX-01`): right

Tests: Score overrides against the rule they replaced.

<details><summary>The question as asked</summary>

```text
A trader follows a rule but sometimes overrides it. Each row is one decision in order: the result taken, whether the rule was overridden, what the rule would have made on overridden trades, and whether the previous trade lost (null for the first). How much more often does the trader override after a loss than after a win, how much did each override add or cost on average against the rule, and did overriding help?

Data (JSON):
{"decisions": [{"after_loss": null, "overridden": false, "pnl": -13.45}, {"after_loss": true, "overridden": true, "pnl": -102.61, "rule_pnl": -129.8}, {"after_loss": true, "overridden": false, "pnl": -29.86}, {"after_loss": true, "overridden": false, "pnl": 111.79}, {"after_loss": false, "overridden": false, "pnl": 12.5}, {"after_loss": false, "overridden": false, "pnl": 34.97}, {"after_loss": false, "overridden": false, "pnl": 27.08}, {"after_loss": false, "overridden": false, "pnl": -13.82}, {"after_loss": true, "overridden": false, "pnl": -144.25}, {"after_loss": true, "overridden": false, "pnl": 85.11}, {"after_loss": false, "overridden": true, "pnl": 123.13, "rule_pnl": 145.7}, {"after_loss": false, "overridden": false, "pnl": 120.99}, {"after_loss": false, "overridden": false, "pnl": 99.72}, {"after_loss": false, "overridden": false, "pnl": 34.89}, {"after_loss": false, "overridden": false, "pnl": -22.95}, {"after_loss": true, "overridden": true, "pnl": -56.47, "rule_pnl": -86.15}, {"after_loss": true, "overridden": true, "pnl": -73.2, "rule_pnl": -11.21}, {"after_loss": true, "overridden": false, "pnl": -77.52}, {"after_loss": true, "overridden": false, "pnl": 98.55}, {"after_loss": false, "overridden": false, "pnl": -63.32}, {"after_loss": true, "overridden": true, "pnl": 198.36, "rule_pnl": 96.48}, {"after_loss": false, "overridden": false, "pnl": 143.71}, {"after_loss": false, "overridden": false, "pnl": 83.93}, {"after_loss": false, "overridden": true, "pnl": 81.93, "rule_pnl": 65.26}, {"after_loss": false, "overridden": false, "pnl": 113.38}, {"after_loss": false, "overridden": false, "pnl": 52.64}, {"after_loss": false, "overridden": false, "pnl": 53.41}, {"after_loss": false, "overridden": true, "pnl": 156.31, "rule_pnl": 105.62}, {"after_loss": false, "overridden": false, "pnl": -8.81}]}

Answer with one JSON object with exactly these keys:
- override_rate_ratio: a number. override rate after losses divided by override rate after wins (Graded right within 2% of the answer.)
- mean_value_added: a number. mean of (result taken - rule's result) per override, in dollars (Graded right within 2% of the answer or 0.5, whichever is wider.)
- overrides_helped: true or false. true if overrides beat the rule on average
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `override_rate_ratio` | 2.4 | ±2% | 2.4 | right |
| `mean_value_added` | 20.2214 | ±2% or ±0.5 (wider) | 20.22 | right |
| `overrides_helped` | true | exact | true | right |

## Question 9 (`OP-EX-04`): right

Tests: Check whether stated probabilities add skill.

<details><summary>The question as asked</summary>

```text
A trader attaches a probability to every call. Below are the stated probabilities and whether each call came true (1) or not (0). What is the Brier score, and do these probabilities beat simply forecasting the overall hit rate every time?

Data (JSON):
{"outcomes": [0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 0, 1], "stated_probabilities": [0.61, 0.78, 0.58, 0.82, 0.81, 0.94, 0.8, 0.79, 0.75, 0.81, 0.61, 0.9, 0.74, 0.91, 0.68, 0.81, 0.63, 0.87, 0.57, 0.75]}

Answer with one JSON object with exactly these keys:
- brier_score: a number. mean squared error (Graded right within 1% of the answer.)
- beats_base_rate: true or false. true if the Brier skill score is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `brier_score` | 0.28446 | ±1% | 0.28446 | right |
| `beats_base_rate` | false | exact | false | right |

## Question 10 (`OP-EX-05`): right

Tests: Separate trading more from earning more.

<details><summary>The question as asked</summary>

```text
Each row is one month: gross trading profit, costs paid (commissions, fees and spread) and the number of trades. Over the whole record, what share of gross profit did costs take, and was net profit (gross minus costs) lower in the second half of the months than in the first half?

Data (JSON):
{"months": [{"costs": 160.39, "gross_pnl": 1091.06, "trades": 30}, {"costs": 212.75, "gross_pnl": 192.63, "trades": 33}, {"costs": 179.96, "gross_pnl": 333.96, "trades": 31}, {"costs": 213.17, "gross_pnl": 756.46, "trades": 35}, {"costs": 207.1, "gross_pnl": 984.19, "trades": 24}, {"costs": 251.82, "gross_pnl": 1047.58, "trades": 27}, {"costs": 275.7, "gross_pnl": 576.01, "trades": 29}, {"costs": 341.45, "gross_pnl": -194.04, "trades": 60}, {"costs": 748.47, "gross_pnl": 363.69, "trades": 53}, {"costs": 427.96, "gross_pnl": -119.35, "trades": 62}, {"costs": 653.24, "gross_pnl": 1022.8, "trades": 47}, {"costs": 833.36, "gross_pnl": 2086.58, "trades": 59}]}

Answer with one JSON object with exactly these keys:
- cost_share_of_gross: a number. costs / gross, decimal (Graded right within 1% of the answer.)
- net_fell: true or false. true if second-half net profit is lower
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cost_share_of_gross` | 0.553379 | ±1% | 0.5534 | right |
| `net_fell` | true | exact | true | right |
