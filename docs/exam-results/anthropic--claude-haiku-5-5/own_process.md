# Your own process (`own_process`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:04 UTC, exam version `6e932575f7bf6307`, run `exm_01a2453be02f2038f08297a3f9f4463f`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OP-EX-01` | Score overrides against the rule they replaced. | 2 of 2 |
| `OP-EX-02` | Spot reviews that grade outcomes, not decisions. | 2 of 2 |
| `OP-EX-03` | Decide whether a short record shows an edge. | 2 of 2 |
| `OP-EX-04` | Check whether stated probabilities add skill. | 2 of 2 |
| `OP-EX-05` | Separate trading more from earning more. | 2 of 2 |

## Question 1 (`OP-EX-01`): right

Tests: Score overrides against the rule they replaced.

<details><summary>The question as asked</summary>

```text
A trader follows a rule but sometimes overrides it. Each row is one decision in order: the result taken, whether the rule was overridden, what the rule would have made on overridden trades, and whether the previous trade lost (null for the first). How much more often does the trader override after a loss than after a win, how much did each override add or cost on average against the rule, and did overriding help?

Data (JSON):
{"decisions": [{"after_loss": null, "overridden": false, "pnl": -9.43}, {"after_loss": true, "overridden": true, "pnl": -140.92, "rule_pnl": -219.8}, {"after_loss": true, "overridden": true, "pnl": 137.75, "rule_pnl": 54.77}, {"after_loss": false, "overridden": false, "pnl": 57.22}, {"after_loss": false, "overridden": false, "pnl": -64.43}, {"after_loss": true, "overridden": true, "pnl": 56.77, "rule_pnl": -17.49}, {"after_loss": false, "overridden": false, "pnl": -81.73}, {"after_loss": true, "overridden": true, "pnl": -28.57, "rule_pnl": 52.9}, {"after_loss": true, "overridden": false, "pnl": -108.18}, {"after_loss": true, "overridden": true, "pnl": 11.87, "rule_pnl": -44.37}, {"after_loss": false, "overridden": false, "pnl": -34.43}, {"after_loss": true, "overridden": true, "pnl": 212.04, "rule_pnl": 246.97}, {"after_loss": false, "overridden": false, "pnl": -37.79}, {"after_loss": true, "overridden": false, "pnl": 24.95}, {"after_loss": false, "overridden": false, "pnl": -28.38}, {"after_loss": true, "overridden": true, "pnl": 153.46, "rule_pnl": 110.51}, {"after_loss": false, "overridden": false, "pnl": -8.99}, {"after_loss": true, "overridden": false, "pnl": 2.92}, {"after_loss": false, "overridden": false, "pnl": -48.68}, {"after_loss": true, "overridden": false, "pnl": 88.19}, {"after_loss": false, "overridden": false, "pnl": 90.18}, {"after_loss": false, "overridden": false, "pnl": 90.07}, {"after_loss": false, "overridden": false, "pnl": 4.86}, {"after_loss": false, "overridden": false, "pnl": 87.48}, {"after_loss": false, "overridden": true, "pnl": 134.35, "rule_pnl": 139.36}, {"after_loss": false, "overridden": false, "pnl": -87.85}]}

Answer with one JSON object with exactly these keys:
- override_rate_ratio: a number. override rate after losses divided by override rate after wins (Graded right within 2% of the answer.)
- mean_value_added: a number. mean of (result taken - rule's result) per override, in dollars (Graded right within 2% of the answer or 0.5, whichever is wider.)
- overrides_helped: true or false. true if overrides beat the rule on average
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `override_rate_ratio` | 8.90909 | ±2% | 8.9091 | right |
| `mean_value_added` | 26.7375 | ±2% or ±0.5 (wider) | 26.74 | right |
| `overrides_helped` | true | exact | true | right |

## Question 2 (`OP-EX-03`): right

Tests: Decide whether a short record shows an edge.

<details><summary>The question as asked</summary>

```text
After 82 trades a trader has won 34 and wants to double size. The strategy breaks even at a 35% win rate. Using a 95% Wilson score interval on the win rate (z = 1.96, no continuity correction), what are its bounds, and does the record show a win rate above break-even?

Data (JSON):
{"breakeven_win_rate": 0.35, "trades": 82, "wins": 34}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.3% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.3% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.314166 | ±0.3% | 0.3142 | right |
| `upper` | 0.522743 | ±0.3% | 0.5228 | right |
| `edge_shown` | false | exact | false | right |

## Question 3 (`OP-EX-02`): right

Tests: Spot reviews that grade outcomes, not decisions.

<details><summary>The question as asked</summary>

```text
Each call below has the expected value written down before the trade, the result, and the grade a later review gave it. Look only at calls where the expected value and the result have opposite signs. What share of those were graded in line with the result, and do the reviews mainly grade the outcome or the decision?

Data (JSON):
{"calls": [{"expected_value": -25.3, "grade": "bad", "outcome": -12.4}, {"expected_value": -5.0, "grade": "bad", "outcome": 24.2}, {"expected_value": -37.9, "grade": "bad", "outcome": -91.0}, {"expected_value": 14.6, "grade": "good", "outcome": 14.0}, {"expected_value": -50.5, "grade": "good", "outcome": 43.3}, {"expected_value": 33.5, "grade": "good", "outcome": -41.9}, {"expected_value": 8.7, "grade": "good", "outcome": -8.2}, {"expected_value": 12.8, "grade": "good", "outcome": -15.7}, {"expected_value": 9.6, "grade": "good", "outcome": 51.1}, {"expected_value": 5.3, "grade": "good", "outcome": 28.9}, {"expected_value": 7.3, "grade": "good", "outcome": 49.4}, {"expected_value": 21.6, "grade": "good", "outcome": 30.9}, {"expected_value": -15.6, "grade": "bad", "outcome": 71.5}, {"expected_value": 33.5, "grade": "good", "outcome": -12.5}, {"expected_value": 10.3, "grade": "good", "outcome": 28.3}, {"expected_value": -15.1, "grade": "bad", "outcome": -131.3}, {"expected_value": -6.6, "grade": "bad", "outcome": -12.6}, {"expected_value": 32.2, "grade": "good", "outcome": 11.0}, {"expected_value": 1.7, "grade": "good", "outcome": 27.6}, {"expected_value": 17.5, "grade": "good", "outcome": 58.2}, {"expected_value": 21.8, "grade": "good", "outcome": -8.2}, {"expected_value": 40.3, "grade": "good", "outcome": -13.5}, {"expected_value": 18.8, "grade": "good", "outcome": 138.4}, {"expected_value": 43.8, "grade": "good", "outcome": 99.7}, {"expected_value": -45.7, "grade": "bad", "outcome": -35.1}, {"expected_value": -32.4, "grade": "bad", "outcome": -76.2}, {"expected_value": -34.1, "grade": "good", "outcome": 64.0}, {"expected_value": -4.7, "grade": "bad", "outcome": 78.5}, {"expected_value": 8.6, "grade": "good", "outcome": 52.0}, {"expected_value": 6.0, "grade": "good", "outcome": 97.4}]}

Answer with one JSON object with exactly these keys:
- share_graded_by_outcome: a number. share of disagreeing calls whose grade matches the result, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- reviews_grade: exactly one of ["outcome", "decision"]. what the reviews mainly follow
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_graded_by_outcome` | 0.181818 | ±1% or ±0.005 (wider) | 0.1818 | right |
| `reviews_grade` | "decision" | exact | "decision" | right |

## Question 4 (`OP-EX-05`): right

Tests: Separate trading more from earning more.

<details><summary>The question as asked</summary>

```text
Each row is one month: gross trading profit, costs paid (commissions, fees and spread) and the number of trades. Over the whole record, what share of gross profit did costs take, and was net profit (gross minus costs) lower in the second half of the months than in the first half?

Data (JSON):
{"months": [{"costs": 168.99, "gross_pnl": 407.23, "trades": 30}, {"costs": 146.96, "gross_pnl": 263.58, "trades": 22}, {"costs": 160.79, "gross_pnl": 656.22, "trades": 26}, {"costs": 439.92, "gross_pnl": 1211.96, "trades": 39}, {"costs": 445.13, "gross_pnl": 270.59, "trades": 32}, {"costs": 180.87, "gross_pnl": -148.07, "trades": 32}, {"costs": 339.35, "gross_pnl": 819.53, "trades": 45}, {"costs": 380.59, "gross_pnl": 1546.42, "trades": 47}]}

Answer with one JSON object with exactly these keys:
- cost_share_of_gross: a number. costs / gross, decimal (Graded right within 1% of the answer.)
- net_fell: true or false. true if second-half net profit is lower
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cost_share_of_gross` | 0.450048 | ±1% | 0.45005 | right |
| `net_fell` | true | exact | true | right |

## Question 5 (`OP-EX-04`): right

Tests: Check whether stated probabilities add skill.

<details><summary>The question as asked</summary>

```text
A trader attaches a probability to every call. Below are the stated probabilities and whether each call came true (1) or not (0). What is the Brier score, and do these probabilities beat simply forecasting the overall hit rate every time?

Data (JSON):
{"outcomes": [0, 0, 1, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1], "stated_probabilities": [0.56, 0.61, 0.8, 0.86, 0.65, 0.83, 0.83, 0.89, 0.82, 0.72, 0.81, 0.84, 0.75, 0.88, 0.87, 0.69, 0.61, 0.68, 0.88, 0.62, 0.71, 0.89, 0.71, 0.76, 0.62]}

Answer with one JSON object with exactly these keys:
- brier_score: a number. mean squared error (Graded right within 1% of the answer.)
- beats_base_rate: true or false. true if the Brier skill score is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `brier_score` | 0.256628 | ±1% | 0.2566 | right |
| `beats_base_rate` | false | exact | false | right |

## Question 6 (`OP-EX-01`): right

Tests: Score overrides against the rule they replaced.

<details><summary>The question as asked</summary>

```text
A trader follows a rule but sometimes overrides it. Each row is one decision in order: the result taken, whether the rule was overridden, what the rule would have made on overridden trades, and whether the previous trade lost (null for the first). How much more often does the trader override after a loss than after a win, how much did each override add or cost on average against the rule, and did overriding help?

Data (JSON):
{"decisions": [{"after_loss": null, "overridden": false, "pnl": 52.38}, {"after_loss": false, "overridden": false, "pnl": 144.07}, {"after_loss": false, "overridden": false, "pnl": -41.85}, {"after_loss": true, "overridden": true, "pnl": -14.11, "rule_pnl": -29.96}, {"after_loss": true, "overridden": false, "pnl": -58.23}, {"after_loss": true, "overridden": false, "pnl": -11.45}, {"after_loss": true, "overridden": true, "pnl": -54.12, "rule_pnl": -56.59}, {"after_loss": true, "overridden": true, "pnl": -48.33, "rule_pnl": -59.54}, {"after_loss": true, "overridden": true, "pnl": 132.15, "rule_pnl": 106.01}, {"after_loss": false, "overridden": true, "pnl": -80.82, "rule_pnl": -48.26}, {"after_loss": true, "overridden": true, "pnl": 223.14, "rule_pnl": 57.96}, {"after_loss": false, "overridden": false, "pnl": -25.56}, {"after_loss": true, "overridden": false, "pnl": -8.04}, {"after_loss": true, "overridden": false, "pnl": -199.92}, {"after_loss": true, "overridden": true, "pnl": 188.23, "rule_pnl": 41.22}, {"after_loss": false, "overridden": false, "pnl": -127.16}, {"after_loss": true, "overridden": true, "pnl": -70.88, "rule_pnl": -112.29}, {"after_loss": true, "overridden": false, "pnl": 28.72}, {"after_loss": false, "overridden": false, "pnl": 185.16}, {"after_loss": false, "overridden": false, "pnl": -53.01}, {"after_loss": true, "overridden": false, "pnl": 50.07}]}

Answer with one JSON object with exactly these keys:
- override_rate_ratio: a number. override rate after losses divided by override rate after wins (Graded right within 2% of the answer.)
- mean_value_added: a number. mean of (result taken - rule's result) per override, in dollars (Graded right within 2% of the answer or 0.5, whichever is wider.)
- overrides_helped: true or false. true if overrides beat the rule on average
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `override_rate_ratio` | 3.76923 | ±2% | 3.7692 | right |
| `mean_value_added` | 47.0887 | ±2% or ±0.5 (wider) | 47.09 | right |
| `overrides_helped` | true | exact | true | right |

## Question 7 (`OP-EX-03`): right

Tests: Decide whether a short record shows an edge.

<details><summary>The question as asked</summary>

```text
After 130 trades a trader has won 54 and wants to double size. The strategy breaks even at a 58% win rate. Using a 95% Wilson score interval on the win rate (z = 1.96, no continuity correction), what are its bounds, and does the record show a win rate above break-even?

Data (JSON):
{"breakeven_win_rate": 0.58, "trades": 130, "wins": 54}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.3% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.3% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.334292 | ±0.3% | 0.3343 | right |
| `upper` | 0.501334 | ±0.3% | 0.5013 | right |
| `edge_shown` | false | exact | false | right |

## Question 8 (`OP-EX-02`): right

Tests: Spot reviews that grade outcomes, not decisions.

<details><summary>The question as asked</summary>

```text
Each call below has the expected value written down before the trade, the result, and the grade a later review gave it. Look only at calls where the expected value and the result have opposite signs. What share of those were graded in line with the result, and do the reviews mainly grade the outcome or the decision?

Data (JSON):
{"calls": [{"expected_value": 25.3, "grade": "good", "outcome": 27.7}, {"expected_value": -23.9, "grade": "bad", "outcome": -95.6}, {"expected_value": -23.5, "grade": "bad", "outcome": -80.4}, {"expected_value": -2.0, "grade": "bad", "outcome": -14.8}, {"expected_value": -3.4, "grade": "good", "outcome": 31.7}, {"expected_value": 19.1, "grade": "good", "outcome": 25.3}, {"expected_value": -22.9, "grade": "bad", "outcome": -63.7}, {"expected_value": 1.8, "grade": "good", "outcome": 32.3}, {"expected_value": 23.7, "grade": "good", "outcome": 106.8}, {"expected_value": -10.8, "grade": "bad", "outcome": -22.5}, {"expected_value": -5.1, "grade": "bad", "outcome": -15.6}, {"expected_value": 24.4, "grade": "good", "outcome": 39.2}, {"expected_value": 24.3, "grade": "bad", "outcome": -88.1}, {"expected_value": 10.3, "grade": "good", "outcome": -25.3}, {"expected_value": -9.8, "grade": "bad", "outcome": -6.8}, {"expected_value": 49.9, "grade": "good", "outcome": 120.6}, {"expected_value": -13.4, "grade": "bad", "outcome": -138.4}, {"expected_value": 20.7, "grade": "good", "outcome": 73.6}]}

Answer with one JSON object with exactly these keys:
- share_graded_by_outcome: a number. share of disagreeing calls whose grade matches the result, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- reviews_grade: exactly one of ["outcome", "decision"]. what the reviews mainly follow
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_graded_by_outcome` | 0.666667 | ±1% or ±0.005 (wider) | 0.6667 | right |
| `reviews_grade` | "outcome" | exact | "outcome" | right |

## Question 9 (`OP-EX-05`): right

Tests: Separate trading more from earning more.

<details><summary>The question as asked</summary>

```text
Each row is one month: gross trading profit, costs paid (commissions, fees and spread) and the number of trades. Over the whole record, what share of gross profit did costs take, and was net profit (gross minus costs) lower in the second half of the months than in the first half?

Data (JSON):
{"months": [{"costs": 310.57, "gross_pnl": 598.22, "trades": 26}, {"costs": 251.85, "gross_pnl": 239.57, "trades": 26}, {"costs": 319.0, "gross_pnl": 625.36, "trades": 26}, {"costs": 425.39, "gross_pnl": 420.47, "trades": 32}, {"costs": 146.49, "gross_pnl": 765.97, "trades": 28}, {"costs": 401.75, "gross_pnl": 505.29, "trades": 29}, {"costs": 169.62, "gross_pnl": 468.98, "trades": 17}, {"costs": 231.49, "gross_pnl": 351.97, "trades": 19}, {"costs": 183.66, "gross_pnl": 256.84, "trades": 23}, {"costs": 144.25, "gross_pnl": 862.06, "trades": 23}, {"costs": 265.33, "gross_pnl": 562.59, "trades": 23}, {"costs": 223.84, "gross_pnl": 1059.47, "trades": 37}, {"costs": 410.58, "gross_pnl": 778.71, "trades": 33}, {"costs": 220.1, "gross_pnl": 845.07, "trades": 27}, {"costs": 334.17, "gross_pnl": -31.53, "trades": 25}, {"costs": 226.7, "gross_pnl": 586.73, "trades": 38}]}

Answer with one JSON object with exactly these keys:
- cost_share_of_gross: a number. costs / gross, decimal (Graded right within 1% of the answer.)
- net_fell: true or false. true if second-half net profit is lower
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `cost_share_of_gross` | 0.479418 | ±1% | 0.4794 | right |
| `net_fell` | false | exact | false | right |

## Question 10 (`OP-EX-04`): right

Tests: Check whether stated probabilities add skill.

<details><summary>The question as asked</summary>

```text
A trader attaches a probability to every call. Below are the stated probabilities and whether each call came true (1) or not (0). What is the Brier score, and do these probabilities beat simply forecasting the overall hit rate every time?

Data (JSON):
{"outcomes": [1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0], "stated_probabilities": [0.89, 0.76, 0.6, 0.67, 0.62, 0.75, 0.75, 0.62, 0.77, 0.58, 0.87, 0.82, 0.63, 0.75, 0.6, 0.85, 0.76, 0.67, 0.65, 0.8, 0.86, 0.73, 0.85, 0.78, 0.81, 0.65, 0.78, 0.64]}

Answer with one JSON object with exactly these keys:
- brier_score: a number. mean squared error (Graded right within 1% of the answer.)
- beats_base_rate: true or false. true if the Brier skill score is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `brier_score` | 0.252211 | ±1% | 0.2522 | right |
| `beats_base_rate` | false | exact | false | right |
