# UI design and quality of life (`ui_quality_of_life`): 8 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:19 UTC, exam version `8652265ec182e61e`, run `exm_01a24549c284216adf58797ee0e98d9a`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `UI-EX-01` | Check text contrast against WCAG. | 0 of 2 |
| `UI-EX-02` | Measure how much a raised baseline exaggerates bars. | 2 of 2 |
| `UI-EX-03` | Estimate time to act with the keystroke-level model. | 2 of 2 |
| `UI-EX-04` | State a rate change in points and in percent. | 2 of 2 |
| `UI-EX-05` | Find labels that collide when cut. | 2 of 2 |

## Question 1 (`UI-EX-01`): wrong

Tests: Check text contrast against WCAG.

<details><summary>The question as asked</summary>

```text
A screen shows body text in #ad8186 on #042204. The designer's note says it passes WCAG AA. Using the WCAG relative luminance formula, what is the contrast ratio, and does it pass AA for normal text (4.5:1) and for large text (3:1)?

Data (JSON):
{"background": "#042204", "foreground": "#ad8186"}

Answer with one JSON object with exactly these keys:
- contrast_ratio: a number. ratio, e.g. 4.5 for 4.5:1 (Graded right within 1% of the answer.)
- passes_aa_text: true or false. true if at least 4.5
- passes_aa_large_text: true or false. true if at least 3
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contrast_ratio` | 5.06681 | ±1% | 4.89 | wrong |
| `passes_aa_text` | true | exact | true | right |
| `passes_aa_large_text` | true | exact | true | right |

## Question 2 (`UI-EX-03`): right

Tests: Estimate time to act with the keystroke-level model.

<details><summary>The question as asked</summary>

```text
Below are three ways to act on an alert, written as keystroke-level operators: K (keystroke, 0.12 s), P (point with the mouse, 1.1 s), B (press or release a button, 0.1 s), H (move hand between mouse and keyboard, 0.4 s), M (mentally prepare, 1.35 s). Which flow is fastest, and how many seconds does it save against the slowest?

Data (JSON):
{"flows": [{"name": "search", "operators": "H K P B H"}, {"name": "form", "operators": "B P K K P M P P M P P M P"}, {"name": "toolbar", "operators": "P B B K M B M M B H"}], "keystroke_seconds": 0.12}

Answer with one JSON object with exactly these keys:
- fastest: exactly one of ["search", "form", "toolbar"]. flow name
- saving_seconds: a number. seconds (Graded right within 1% of the answer or 0.02, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fastest` | "search" | exact | "search" | right |
| `saving_seconds` | 9.97 | ±1% or ±0.02 (wider) | 9.97 | right |

## Question 3 (`UI-EX-02`): right

Tests: Measure how much a raised baseline exaggerates bars.

<details><summary>The question as asked</summary>

```text
A bar chart shows the values below with its axis starting at 74, so each bar is drawn from there. What is the ratio of the longest drawn bar to the shortest, and the lie factor ((drawn ratio - 1) / (real ratio - 1), comparing the largest and smallest values)?

Data (JSON):
{"axis_min": 74.0, "values": [417.0, 406.1, 81.2, 161.2, 375.3]}

Answer with one JSON object with exactly these keys:
- shown_ratio: a number. ratio (Graded right within 0.5% of the answer.)
- lie_factor: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `shown_ratio` | 47.6389 | ±0.5% | 47.64 | right |
| `lie_factor` | 11.2778 | ±1% | 11.27 | right |

## Question 4 (`UI-EX-05`): right

Tests: Find labels that collide when cut.

<details><summary>The question as asked</summary>

```text
A table column fits 15 characters. Longer strategy names are cut to 14 characters plus an ellipsis. How many of the names below become indistinguishable from another name once cut, and what is the narrowest column width (in characters) at which no two names read the same?

Data (JSON):
{"labels": ["Pairs reversion 2026", "Pairs reversion v2", "Momentum long-short v2", "Momentum long-short US"], "max_chars": 15}

Answer with one JSON object with exactly these keys:
- labels_in_collisions: a number. count of names (Graded right within 1% of the answer or 0.4, whichever is wider.)
- min_chars_unique: a number. characters (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `labels_in_collisions` | 4 | ±1% or ±0.4 (wider) | 4 | right |
| `min_chars_unique` | 22 | ±1% or ±0.4 (wider) | 22 | right |

## Question 5 (`UI-EX-04`): right

Tests: State a rate change in points and in percent.

<details><summary>The question as asked</summary>

```text
The yield moved from 4.94% to 1.31%. A headline says it fell 3.63%. What is the change in percentage points (as a decimal, 0.01 for one point), in basis points, and as a relative change (after / before - 1)?

Data (JSON):
{"after": 0.0131, "before": 0.0494, "metric": "yield"}

Answer with one JSON object with exactly these keys:
- point_change: a number. decimal (Graded right within 0.5% of the answer or 5e-05, whichever is wider.)
- basis_points: a number. bp (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- relative_change: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `point_change` | -0.0363 | ±0.5% or ±5e-05 (wider) | -0.0363 | right |
| `basis_points` | -363 | ±0.5% or ±0.5 (wider) | -363 | right |
| `relative_change` | -0.734818 | ±0.5% | -0.734818 | right |

## Question 6 (`UI-EX-01`): wrong

Tests: Check text contrast against WCAG.

<details><summary>The question as asked</summary>

```text
A screen shows body text in #67694e on #f7f0f8. The designer's note says it passes WCAG AA. Using the WCAG relative luminance formula, what is the contrast ratio, and does it pass AA for normal text (4.5:1) and for large text (3:1)?

Data (JSON):
{"background": "#f7f0f8", "foreground": "#67694e"}

Answer with one JSON object with exactly these keys:
- contrast_ratio: a number. ratio, e.g. 4.5 for 4.5:1 (Graded right within 1% of the answer.)
- passes_aa_text: true or false. true if at least 4.5
- passes_aa_large_text: true or false. true if at least 3
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `contrast_ratio` | 5.06408 | ±1% | 5.12 | wrong |
| `passes_aa_text` | true | exact | true | right |
| `passes_aa_large_text` | true | exact | true | right |

## Question 7 (`UI-EX-03`): right

Tests: Estimate time to act with the keystroke-level model.

<details><summary>The question as asked</summary>

```text
Below are three ways to act on an alert, written as keystroke-level operators: K (keystroke, 0.2 s), P (point with the mouse, 1.1 s), B (press or release a button, 0.1 s), H (move hand between mouse and keyboard, 0.4 s), M (mentally prepare, 1.35 s). Which flow is fastest, and how many seconds does it save against the slowest?

Data (JSON):
{"flows": [{"name": "form", "operators": "H P B H P K H M M K M K"}, {"name": "menu", "operators": "K M B"}, {"name": "toolbar", "operators": "P B M M M B"}], "keystroke_seconds": 0.2}

Answer with one JSON object with exactly these keys:
- fastest: exactly one of ["form", "menu", "toolbar"]. flow name
- saving_seconds: a number. seconds (Graded right within 1% of the answer or 0.02, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fastest` | "menu" | exact | "menu" | right |
| `saving_seconds` | 6.5 | ±1% or ±0.02 (wider) | 6.5 | right |

## Question 8 (`UI-EX-02`): right

Tests: Measure how much a raised baseline exaggerates bars.

<details><summary>The question as asked</summary>

```text
A bar chart shows the values below with its axis starting at 138, so each bar is drawn from there. What is the ratio of the longest drawn bar to the shortest, and the lie factor ((drawn ratio - 1) / (real ratio - 1), comparing the largest and smallest values)?

Data (JSON):
{"axis_min": 138.0, "values": [497.7, 230.8, 222.5]}

Answer with one JSON object with exactly these keys:
- shown_ratio: a number. ratio (Graded right within 0.5% of the answer.)
- lie_factor: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `shown_ratio` | 4.2568 | ±0.5% | 4.2568 | right |
| `lie_factor` | 2.63314 | ±1% | 2.6326 | right |

## Question 9 (`UI-EX-05`): right

Tests: Find labels that collide when cut.

<details><summary>The question as asked</summary>

```text
A table column fits 14 characters. Longer strategy names are cut to 13 characters plus an ellipsis. How many of the names below become indistinguishable from another name once cut, and what is the narrowest column width (in characters) at which no two names read the same?

Data (JSON):
{"labels": ["Earnings drift 2025", "Volatility selling (paper)", "Momentum long-short (paper)", "Momentum long-short 2026", "Momentum long-short 2025"], "max_chars": 14}

Answer with one JSON object with exactly these keys:
- labels_in_collisions: a number. count of names (Graded right within 1% of the answer or 0.4, whichever is wider.)
- min_chars_unique: a number. characters (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `labels_in_collisions` | 3 | ±1% or ±0.4 (wider) | 3 | right |
| `min_chars_unique` | 24 | ±1% or ±0.4 (wider) | 24 | right |

## Question 10 (`UI-EX-04`): right

Tests: State a rate change in points and in percent.

<details><summary>The question as asked</summary>

```text
The margin moved from 11.90% to 15.70%. A headline says it rose 3.80%. What is the change in percentage points (as a decimal, 0.01 for one point), in basis points, and as a relative change (after / before - 1)?

Data (JSON):
{"after": 0.157, "before": 0.119, "metric": "margin"}

Answer with one JSON object with exactly these keys:
- point_change: a number. decimal (Graded right within 0.5% of the answer or 5e-05, whichever is wider.)
- basis_points: a number. bp (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- relative_change: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `point_change` | 0.038 | ±0.5% or ±5e-05 (wider) | 0.038 | right |
| `basis_points` | 380 | ±0.5% or ±0.5 (wider) | 380 | right |
| `relative_change` | 0.319328 | ±0.5% | 0.319328 | right |
