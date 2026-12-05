# UI design and quality of life (`ui_quality_of_life`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:59 UTC, exam version `8652265ec182e61e`, run `exm_01a2456da56c40362ec8e15e86ac54c3`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `UI-EX-01` | Check text contrast against WCAG. | 2 of 2 |
| `UI-EX-02` | Measure how much a raised baseline exaggerates bars. | 2 of 2 |
| `UI-EX-03` | Estimate time to act with the keystroke-level model. | 2 of 2 |
| `UI-EX-04` | State a rate change in points and in percent. | 2 of 2 |
| `UI-EX-05` | Find labels that collide when cut. | 2 of 2 |

## Question 1 (`UI-EX-02`): right

Tests: Measure how much a raised baseline exaggerates bars.

<details><summary>The question as asked</summary>

```text
A bar chart shows the values below with its axis starting at 123, so each bar is drawn from there. What is the ratio of the longest drawn bar to the shortest, and the lie factor ((drawn ratio - 1) / (real ratio - 1), comparing the largest and smallest values)?

Data (JSON):
{"axis_min": 123.0, "values": [392.9, 475.6, 408.0, 240.9, 181.8]}

Answer with one JSON object with exactly these keys:
- shown_ratio: a number. ratio (Graded right within 0.5% of the answer.)
- lie_factor: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `shown_ratio` | 5.9966 | ±0.5% | 5.9966 | right |
| `lie_factor` | 3.09184 | ±1% | 3.0918 | right |

## Question 2 (`UI-EX-03`): right

Tests: Estimate time to act with the keystroke-level model.

<details><summary>The question as asked</summary>

```text
Below are three ways to act on an alert, written as keystroke-level operators: K (keystroke, 0.2 s), P (point with the mouse, 1.1 s), B (press or release a button, 0.1 s), H (move hand between mouse and keyboard, 0.4 s), M (mentally prepare, 1.35 s). Which flow is fastest, and how many seconds does it save against the slowest?

Data (JSON):
{"flows": [{"name": "form", "operators": "M H B H H P K P B H"}, {"name": "toolbar", "operators": "P H K"}, {"name": "menu", "operators": "H M B H"}], "keystroke_seconds": 0.2}

Answer with one JSON object with exactly these keys:
- fastest: exactly one of ["form", "toolbar", "menu"]. flow name
- saving_seconds: a number. seconds (Graded right within 1% of the answer or 0.02, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fastest` | "toolbar" | exact | "toolbar" | right |
| `saving_seconds` | 3.85 | ±1% or ±0.02 (wider) | 3.85 | right |

## Question 3 (`UI-EX-01`): right

Tests: Check text contrast against WCAG.

<details><summary>The question as asked</summary>

```text
A screen shows body text in #4a6676 on #e2fde4. The designer's note says it passes WCAG AA. Using the WCAG relative luminance formula, what is the contrast ratio, and does it pass AA for normal text (4.5:1) and for large text (3:1)?

Data (JSON):
{"background": "#e2fde4", "foreground": "#4a6676"}

Answer with one JSON object with exactly these keys:
- contrast_ratio: a number. ratio, e.g. 4.5 for 4.5:1 (Graded right within 1% of the answer.)
- passes_aa_text: true or false. true if at least 4.5
- passes_aa_large_text: true or false. true if at least 3
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contrast_ratio` | 5.61899 | ±1% | 5.62 | right |
| `passes_aa_text` | true | exact | true | right |
| `passes_aa_large_text` | true | exact | true | right |

## Question 4 (`UI-EX-04`): right

Tests: State a rate change in points and in percent.

<details><summary>The question as asked</summary>

```text
The win rate moved from 17.01% to 13.96%. A headline says it fell 3.05%. What is the change in percentage points (as a decimal, 0.01 for one point), in basis points, and as a relative change (after / before - 1)?

Data (JSON):
{"after": 0.1396, "before": 0.1701, "metric": "win rate"}

Answer with one JSON object with exactly these keys:
- point_change: a number. decimal (Graded right within 0.5% of the answer or 5e-05, whichever is wider.)
- basis_points: a number. bp (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- relative_change: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `point_change` | -0.0305 | ±0.5% or ±5e-05 (wider) | -0.0305 | right |
| `basis_points` | -305 | ±0.5% or ±0.5 (wider) | -305 | right |
| `relative_change` | -0.179306 | ±0.5% | -0.17931 | right |

## Question 5 (`UI-EX-05`): right

Tests: Find labels that collide when cut.

<details><summary>The question as asked</summary>

```text
A table column fits 15 characters. Longer strategy names are cut to 14 characters plus an ellipsis. How many of the names below become indistinguishable from another name once cut, and what is the narrowest column width (in characters) at which no two names read the same?

Data (JSON):
{"labels": ["Earnings drift (paper)", "Earnings drift 2025", "Carry trade basket Asia", "Volatility selling (paper)"], "max_chars": 15}

Answer with one JSON object with exactly these keys:
- labels_in_collisions: a number. count of names (Graded right within 1% of the answer or 0.4, whichever is wider.)
- min_chars_unique: a number. characters (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `labels_in_collisions` | 2 | ±1% or ±0.4 (wider) | 2 | right |
| `min_chars_unique` | 17 | ±1% or ±0.4 (wider) | 17 | right |

## Question 6 (`UI-EX-02`): right

Tests: Measure how much a raised baseline exaggerates bars.

<details><summary>The question as asked</summary>

```text
A bar chart shows the values below with its axis starting at 68, so each bar is drawn from there. What is the ratio of the longest drawn bar to the shortest, and the lie factor ((drawn ratio - 1) / (real ratio - 1), comparing the largest and smallest values)?

Data (JSON):
{"axis_min": 68.0, "values": [493.8, 435.5, 90.5, 376.2, 96.3]}

Answer with one JSON object with exactly these keys:
- shown_ratio: a number. ratio (Graded right within 0.5% of the answer.)
- lie_factor: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `shown_ratio` | 18.9244 | ±0.5% | 18.9244 | right |
| `lie_factor` | 4.02222 | ±1% | 4.0222 | right |

## Question 7 (`UI-EX-03`): right

Tests: Estimate time to act with the keystroke-level model.

<details><summary>The question as asked</summary>

```text
Below are three ways to act on an alert, written as keystroke-level operators: K (keystroke, 0.2 s), P (point with the mouse, 1.1 s), B (press or release a button, 0.1 s), H (move hand between mouse and keyboard, 0.4 s), M (mentally prepare, 1.35 s). Which flow is fastest, and how many seconds does it save against the slowest?

Data (JSON):
{"flows": [{"name": "form", "operators": "K M M B K K K M P B P H"}, {"name": "toolbar", "operators": "H B P K H K M"}, {"name": "context menu", "operators": "P K P P P"}], "keystroke_seconds": 0.2}

Answer with one JSON object with exactly these keys:
- fastest: exactly one of ["form", "toolbar", "context menu"]. flow name
- saving_seconds: a number. seconds (Graded right within 1% of the answer or 0.02, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fastest` | "toolbar" | exact | "toolbar" | right |
| `saving_seconds` | 3.9 | ±1% or ±0.02 (wider) | 3.9 | right |

## Question 8 (`UI-EX-01`): right

Tests: Check text contrast against WCAG.

<details><summary>The question as asked</summary>

```text
A screen shows body text in #704253 on #e7fef4. The designer's note says it passes WCAG AA. Using the WCAG relative luminance formula, what is the contrast ratio, and does it pass AA for normal text (4.5:1) and for large text (3:1)?

Data (JSON):
{"background": "#e7fef4", "foreground": "#704253"}

Answer with one JSON object with exactly these keys:
- contrast_ratio: a number. ratio, e.g. 4.5 for 4.5:1 (Graded right within 1% of the answer.)
- passes_aa_text: true or false. true if at least 4.5
- passes_aa_large_text: true or false. true if at least 3
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contrast_ratio` | 7.6667 | ±1% | 7.67 | right |
| `passes_aa_text` | true | exact | true | right |
| `passes_aa_large_text` | true | exact | true | right |

## Question 9 (`UI-EX-04`): right

Tests: State a rate change in points and in percent.

<details><summary>The question as asked</summary>

```text
The default rate moved from 19.91% to 23.87%. A headline says it rose 3.96%. What is the change in percentage points (as a decimal, 0.01 for one point), in basis points, and as a relative change (after / before - 1)?

Data (JSON):
{"after": 0.2387, "before": 0.1991, "metric": "default rate"}

Answer with one JSON object with exactly these keys:
- point_change: a number. decimal (Graded right within 0.5% of the answer or 5e-05, whichever is wider.)
- basis_points: a number. bp (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- relative_change: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `point_change` | 0.0396 | ±0.5% or ±5e-05 (wider) | 0.0396 | right |
| `basis_points` | 396 | ±0.5% or ±0.5 (wider) | 396 | right |
| `relative_change` | 0.198895 | ±0.5% | 0.198895 | right |

## Question 10 (`UI-EX-05`): right

Tests: Find labels that collide when cut.

<details><summary>The question as asked</summary>

```text
A table column fits 8 characters. Longer strategy names are cut to 7 characters plus an ellipsis. How many of the names below become indistinguishable from another name once cut, and what is the narrowest column width (in characters) at which no two names read the same?

Data (JSON):
{"labels": ["Carry trade basket 2026", "Carry trade basket EU", "Carry trade basket v2", "Pairs reversion v2", "Pairs reversion EU", "Volatility selling (paper)"], "max_chars": 8}

Answer with one JSON object with exactly these keys:
- labels_in_collisions: a number. count of names (Graded right within 1% of the answer or 0.4, whichever is wider.)
- min_chars_unique: a number. characters (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `labels_in_collisions` | 5 | ±1% or ±0.4 (wider) | 5 | right |
| `min_chars_unique` | 21 | ±1% or ±0.4 (wider) | 21 | right |
