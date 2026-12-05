# UI design and quality of life (`ui_quality_of_life`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:58 UTC, exam version `8652265ec182e61e`, run `exm_01a2456d49371a013eb511e41542dee4`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `UI-EX-01` | Check text contrast against WCAG. | 2 of 2 |
| `UI-EX-02` | Measure how much a raised baseline exaggerates bars. | 2 of 2 |
| `UI-EX-03` | Estimate time to act with the keystroke-level model. | 2 of 2 |
| `UI-EX-04` | State a rate change in points and in percent. | 2 of 2 |
| `UI-EX-05` | Find labels that collide when cut. | 2 of 2 |

## Question 1 (`UI-EX-03`): right

Tests: Estimate time to act with the keystroke-level model.

<details><summary>The question as asked</summary>

```text
Below are three ways to act on an alert, written as keystroke-level operators: K (keystroke, 0.12 s), P (point with the mouse, 1.1 s), B (press or release a button, 0.1 s), H (move hand between mouse and keyboard, 0.4 s), M (mentally prepare, 1.35 s). Which flow is fastest, and how many seconds does it save against the slowest?

Data (JSON):
{"flows": [{"name": "context menu", "operators": "M B P B P B K P M H P B B K"}, {"name": "toolbar", "operators": "M H H M"}, {"name": "menu", "operators": "H P K H M B H M M P B K P"}], "keystroke_seconds": 0.12}

Answer with one JSON object with exactly these keys:
- fastest: exactly one of ["context menu", "toolbar", "menu"]. flow name
- saving_seconds: a number. seconds (Graded right within 1% of the answer or 0.02, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fastest` | "toolbar" | exact | "toolbar" | right |
| `saving_seconds` | 5.49 | ±1% or ±0.02 (wider) | 5.49 | right |

## Question 2 (`UI-EX-05`): right

Tests: Find labels that collide when cut.

<details><summary>The question as asked</summary>

```text
A table column fits 19 characters. Longer strategy names are cut to 18 characters plus an ellipsis. How many of the names below become indistinguishable from another name once cut, and what is the narrowest column width (in characters) at which no two names read the same?

Data (JSON):
{"labels": ["Volatility selling EU", "Volatility selling 2026", "Volatility selling Asia", "Carry trade basket (paper)", "Carry trade basket 2025"], "max_chars": 19}

Answer with one JSON object with exactly these keys:
- labels_in_collisions: a number. count of names (Graded right within 1% of the answer or 0.4, whichever is wider.)
- min_chars_unique: a number. characters (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `labels_in_collisions` | 5 | ±1% or ±0.4 (wider) | 5 | right |
| `min_chars_unique` | 21 | ±1% or ±0.4 (wider) | 21 | right |

## Question 3 (`UI-EX-01`): right

Tests: Check text contrast against WCAG.

<details><summary>The question as asked</summary>

```text
A screen shows body text in #97a385 on #f3f9f6. The designer's note says it passes WCAG AA. Using the WCAG relative luminance formula, what is the contrast ratio, and does it pass AA for normal text (4.5:1) and for large text (3:1)?

Data (JSON):
{"background": "#f3f9f6", "foreground": "#97a385"}

Answer with one JSON object with exactly these keys:
- contrast_ratio: a number. ratio, e.g. 4.5 for 4.5:1 (Graded right within 1% of the answer.)
- passes_aa_text: true or false. true if at least 4.5
- passes_aa_large_text: true or false. true if at least 3
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contrast_ratio` | 2.49473 | ±1% | 2.49 | right |
| `passes_aa_text` | false | exact | false | right |
| `passes_aa_large_text` | false | exact | false | right |

## Question 4 (`UI-EX-02`): right

Tests: Measure how much a raised baseline exaggerates bars.

<details><summary>The question as asked</summary>

```text
A bar chart shows the values below with its axis starting at 79, so each bar is drawn from there. What is the ratio of the longest drawn bar to the shortest, and the lie factor ((drawn ratio - 1) / (real ratio - 1), comparing the largest and smallest values)?

Data (JSON):
{"axis_min": 79.0, "values": [114.8, 418.1, 325.6]}

Answer with one JSON object with exactly these keys:
- shown_ratio: a number. ratio (Graded right within 0.5% of the answer.)
- lie_factor: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `shown_ratio` | 9.47207 | ±0.5% | 9.4721 | right |
| `lie_factor` | 3.2067 | ±1% | 3.2067 | right |

## Question 5 (`UI-EX-04`): right

Tests: State a rate change in points and in percent.

<details><summary>The question as asked</summary>

```text
The win rate moved from 12.75% to 9.14%. A headline says it fell 3.61%. What is the change in percentage points (as a decimal, 0.01 for one point), in basis points, and as a relative change (after / before - 1)?

Data (JSON):
{"after": 0.0914, "before": 0.1275, "metric": "win rate"}

Answer with one JSON object with exactly these keys:
- point_change: a number. decimal (Graded right within 0.5% of the answer or 5e-05, whichever is wider.)
- basis_points: a number. bp (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- relative_change: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `point_change` | -0.0361 | ±0.5% or ±5e-05 (wider) | -0.0361 | right |
| `basis_points` | -361 | ±0.5% or ±0.5 (wider) | -361 | right |
| `relative_change` | -0.283137 | ±0.5% | -0.283137 | right |

## Question 6 (`UI-EX-03`): right

Tests: Estimate time to act with the keystroke-level model.

<details><summary>The question as asked</summary>

```text
Below are three ways to act on an alert, written as keystroke-level operators: K (keystroke, 0.12 s), P (point with the mouse, 1.1 s), B (press or release a button, 0.1 s), H (move hand between mouse and keyboard, 0.4 s), M (mentally prepare, 1.35 s). Which flow is fastest, and how many seconds does it save against the slowest?

Data (JSON):
{"flows": [{"name": "form", "operators": "K K H H"}, {"name": "context menu", "operators": "B H B B M H H"}, {"name": "shortcut", "operators": "H P M"}], "keystroke_seconds": 0.12}

Answer with one JSON object with exactly these keys:
- fastest: exactly one of ["form", "context menu", "shortcut"]. flow name
- saving_seconds: a number. seconds (Graded right within 1% of the answer or 0.02, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fastest` | "form" | exact | "form" | right |
| `saving_seconds` | 1.81 | ±1% or ±0.02 (wider) | 1.81 | right |

## Question 7 (`UI-EX-05`): right

Tests: Find labels that collide when cut.

<details><summary>The question as asked</summary>

```text
A table column fits 19 characters. Longer strategy names are cut to 18 characters plus an ellipsis. How many of the names below become indistinguishable from another name once cut, and what is the narrowest column width (in characters) at which no two names read the same?

Data (JSON):
{"labels": ["Carry trade basket Asia", "Carry trade basket US", "Volatility selling 2025", "Momentum long-short v2", "Momentum long-short 2026"], "max_chars": 19}

Answer with one JSON object with exactly these keys:
- labels_in_collisions: a number. count of names (Graded right within 1% of the answer or 0.4, whichever is wider.)
- min_chars_unique: a number. characters (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `labels_in_collisions` | 4 | ±1% or ±0.4 (wider) | 4 | right |
| `min_chars_unique` | 22 | ±1% or ±0.4 (wider) | 22 | right |

## Question 8 (`UI-EX-01`): right

Tests: Check text contrast against WCAG.

<details><summary>The question as asked</summary>

```text
A screen shows body text in #3c4d44 on #e4eae9. The designer's note says it passes WCAG AA. Using the WCAG relative luminance formula, what is the contrast ratio, and does it pass AA for normal text (4.5:1) and for large text (3:1)?

Data (JSON):
{"background": "#e4eae9", "foreground": "#3c4d44"}

Answer with one JSON object with exactly these keys:
- contrast_ratio: a number. ratio, e.g. 4.5 for 4.5:1 (Graded right within 1% of the answer.)
- passes_aa_text: true or false. true if at least 4.5
- passes_aa_large_text: true or false. true if at least 3
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contrast_ratio` | 7.37845 | ±1% | 7.38 | right |
| `passes_aa_text` | true | exact | true | right |
| `passes_aa_large_text` | true | exact | true | right |

## Question 9 (`UI-EX-02`): right

Tests: Measure how much a raised baseline exaggerates bars.

<details><summary>The question as asked</summary>

```text
A bar chart shows the values below with its axis starting at 88, so each bar is drawn from there. What is the ratio of the longest drawn bar to the shortest, and the lie factor ((drawn ratio - 1) / (real ratio - 1), comparing the largest and smallest values)?

Data (JSON):
{"axis_min": 88.0, "values": [410.9, 431.1, 109.3, 336.3, 104.4, 214.3]}

Answer with one JSON object with exactly these keys:
- shown_ratio: a number. ratio (Graded right within 0.5% of the answer.)
- lie_factor: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `shown_ratio` | 20.9207 | ±0.5% | 20.9207 | right |
| `lie_factor` | 6.36585 | ±1% | 6.3658 | right |

## Question 10 (`UI-EX-04`): right

Tests: State a rate change in points and in percent.

<details><summary>The question as asked</summary>

```text
The yield moved from 2.88% to 3.30%. A headline says it rose 0.42%. What is the change in percentage points (as a decimal, 0.01 for one point), in basis points, and as a relative change (after / before - 1)?

Data (JSON):
{"after": 0.033, "before": 0.0288, "metric": "yield"}

Answer with one JSON object with exactly these keys:
- point_change: a number. decimal (Graded right within 0.5% of the answer or 5e-05, whichever is wider.)
- basis_points: a number. bp (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- relative_change: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `point_change` | 0.0042 | ±0.5% or ±5e-05 (wider) | 0.0042 | right |
| `basis_points` | 42 | ±0.5% or ±0.5 (wider) | 42 | right |
| `relative_change` | 0.145833 | ±0.5% | 0.145833 | right |
