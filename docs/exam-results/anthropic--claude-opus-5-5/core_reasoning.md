# Core reasoning: logic, edge cases and assumptions (`core_reasoning`): 12 of 12 right, passed

Pass mark 80% of 12 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:21 UTC, exam version `a25abdcf3b44dabf`, run `exm_01a2454b400f2ed626284ed12b779863`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `CR-EX-01` | Find the linchpin assumption in a short argument. | 3 of 3 |
| `CR-EX-02` | Pick the boundary cases worth testing for a rule. | 3 of 3 |
| `CR-EX-03` | Spot a claim that its own cited table contradicts. | 3 of 3 |
| `CR-EX-04` | Say whether a call is falsifiable as written, and fix it if not. | 3 of 3 |

## Question 1 (`CR-EX-02`): right

Tests: Pick the boundary cases worth testing for a rule.

<details><summary>The question as asked</summary>

```text
A rule exits a trade if the loss exceeds 2% or the days held reach 20. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": -1, "loss_pct": 1.0}, "T2": {"days_held": 0, "loss_pct": 0}, "T3": {"days_held": 20, "loss_pct": 1.0}, "T4": {"days_held": 10, "loss_pct": 2}, "T5": {"days_held": 10, "loss_pct": null}, "T6": {"days_held": 80, "loss_pct": 10}, "T7": {"days_held": 19, "loss_pct": 1.0}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T1", "T2", "T3", "T4", "T5", "T7"] | exact set | ["T1", "T2", "T3", "T4", "T5", "T7"] | right |

## Question 2 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that the IG7H pairs trade converges within three months. Premises:
P1: the two legs stay cointegrated.
P2: a catalyst forces the gap shut.
P3: the spread's half-life stays under a month.
P4: both legs report in the same week.
P5: borrow on the short leg stays available.
P6: the short leg can be replaced by a liquid proxy.
P7: a founder holds voting control of each company, so neither can be taken over.
The analyst's reasoning: the case needs three things to hold together: a catalyst forces the gap shut, or failing that the spread's half-life stays under a month; the short leg can be replaced by a liquid proxy, or failing that the short leg can still be borrowed; a takeover bid pulls the two prices together, or failing that the two legs stay cointegrated. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P1" | exact | "P1" | right |

## Question 3 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year made 58.6 in total.
B. The second half averaged 5.40 a month.
C. The best month was 2025-07, with -8.7.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": 1.9, "2025-02": 5.3, "2025-03": 3.4, "2025-04": 8.7, "2025-05": 8.0, "2025-06": -1.1, "2025-07": -8.7, "2025-08": 7.5, "2025-09": 3.0, "2025-10": 13.5, "2025-11": 10.2, "2025-12": 6.9}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_best_month: exactly one of ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12"]. the month with the highest P/L
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "C" | exact | "C" | right |
| `actual_best_month` | "2025-10" | exact | "2025-10" | right |

## Question 4 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C6 is missing.

Data (JSON):
{"calls": {"C1": "B3DY outperforms its peers on the product cycle; wrong if it closes below 262; judged at the end of June.", "C2": "FK2B is undervalued and the market will notice; judged at the end of September.", "C3": "QE3 is undervalued and the market will notice; wrong if it falls a long way; judged at the end of March.", "C4": "T4QS re-rates higher as margins recover; judged at the end of September.", "C5": "U2K re-rates higher as margins recover; judged at the end of June.", "C6": "YC5 outperforms its peers on the product cycle; wrong if it falls a long way; judged at the end of December."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5", "C6"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C6 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | ["C1"] | exact set | ["C1"] | right |
| `missing_in_target` | "level" | exact | "level" | right |

## Question 5 (`CR-EX-02`): right

Tests: Pick the boundary cases worth testing for a rule.

<details><summary>The question as asked</summary>

```text
A rule exits a trade if the loss exceeds 8% or the days held reach 10. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": 10, "loss_pct": 4.0}, "T10": {"days_held": 3, "loss_pct": 3.41}, "T2": {"days_held": 9, "loss_pct": 4.0}, "T3": {"days_held": 5, "loss_pct": 8.01}, "T4": {"days_held": -1, "loss_pct": 4.0}, "T5": {"days_held": 40, "loss_pct": 40}, "T6": {"days_held": 5, "loss_pct": 8}, "T7": {"days_held": 2, "loss_pct": 4.7}, "T8": {"days_held": 0, "loss_pct": 0}, "T9": {"days_held": 5, "loss_pct": null}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T1", "T2", "T3", "T4", "T6", "T8", "T9"] | exact set | ["T1", "T2", "T3", "T4", "T6", "T8", "T9"] | right |

## Question 6 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that a momentum strategy on AW3 beats buy-and-hold after costs. Premises:
P1: the broker offers no cost rebates on this account.
P2: turnover stays near its backtest level.
P3: trading costs stay below the strategy's gross edge.
P4: the signal reacts within a day of a trend change.
P5: fills come at or inside the quoted spread.
P6: trends last longer than the lookback.
P7: momentum was popular last decade.
The analyst's reasoning: the case needs three things to hold together: orders fill no worse than the quoted bid or ask, or failing that turnover stays near its backtest level; trends outlast the lookback window, or else the signal reacts within a day of a trend change; trading costs stay below the strategy's gross edge, or else the broker rebates enough of the costs to close the gap. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P3" | exact | "P3" | right |

## Question 7 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year made 6.7 in total.
B. The second half averaged 1.45 a month.
C. The best month was 2025-06, with -10.5.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": 4.5, "2025-02": 2.2, "2025-03": 0.9, "2025-04": -1.2, "2025-05": 2.1, "2025-06": -10.5, "2025-07": 5.8, "2025-08": 6.4, "2025-09": -1.4, "2025-10": -3.7, "2025-11": 2.1, "2025-12": -0.5}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_best_month: exactly one of ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12"]. the month with the highest P/L
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "C" | exact | "C" | right |
| `actual_best_month` | "2025-08" | exact | "2025-08" | right |

## Question 8 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C1 is missing.

Data (JSON):
{"calls": {"C1": "EC6K outperforms its peers on the product cycle; wrong if it closes below 60.", "C2": "JX4C re-rates higher as margins recover; wrong if it falls a long way.", "C3": "M3V is undervalued and the market will notice; wrong if it closes below 125.", "C4": "N5I is undervalued and the market will notice; judged at the end of June.", "C5": "RI2 re-rates higher as margins recover; wrong if it closes below 300; judged over the coming quarters.", "C6": "TE2 re-rates higher as margins recover; wrong if the story clearly breaks."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5", "C6"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C1 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | [] | exact set | [] | right |
| `missing_in_target` | "date" | exact | "date" | right |

## Question 9 (`CR-EX-02`): right

Tests: Pick the boundary cases worth testing for a rule.

<details><summary>The question as asked</summary>

```text
A rule exits a trade if the loss exceeds 2% or the days held reach 5. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": 2, "loss_pct": 2}, "T10": {"days_held": 4, "loss_pct": 1.0}, "T2": {"days_held": 2, "loss_pct": 0.85}, "T3": {"days_held": 2, "loss_pct": null}, "T4": {"days_held": -1, "loss_pct": 1.0}, "T5": {"days_held": 2, "loss_pct": 2.01}, "T6": {"days_held": 0, "loss_pct": 0}, "T7": {"days_held": 20, "loss_pct": 10}, "T8": {"days_held": 2, "loss_pct": 1.13}, "T9": {"days_held": 5, "loss_pct": 1.0}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T1", "T10", "T3", "T4", "T5", "T6", "T9"] | exact set | ["T1", "T3", "T4", "T5", "T6", "T9", "T10"] | right |

## Question 10 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that a momentum strategy on JF2 beats buy-and-hold after costs. Premises:
P1: fills come at or inside the quoted spread.
P2: turnover stays near its backtest level.
P3: the signal reacts within a day of a trend change.
P4: the broker offers no cost rebates on this account.
P5: momentum was popular last decade.
P6: trends last longer than the lookback.
P7: trading costs stay below the strategy's gross edge.
The analyst's reasoning: the case needs three things to hold together: trading costs stay below the strategy's gross edge, or failing that the broker rebates enough of the costs to close the gap; fills come at or inside the quoted spread, or failing that turnover stays near its backtest level; the signal reacts within a day of a trend change, or else trends outlast the lookback window. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P7" | exact | "P7" | right |

## Question 11 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year made 29.4 in total.
B. The second half averaged 9.80 a month.
C. The best month was 2025-07, with 8.3.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": -3.7, "2025-02": 4.6, "2025-03": -3.4, "2025-04": 4.1, "2025-05": 6.7, "2025-06": 3.5, "2025-07": 8.3, "2025-08": 6.6, "2025-09": -2.1, "2025-10": -2.0, "2025-11": 3.8, "2025-12": 3.0}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_second_half_mean: a number. the second half's mean monthly P/L (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "B" | exact | "B" | right |
| `actual_second_half_mean` | 2.93333 | ±1% or ±0.01 (wider) | 2.9333 | right |

## Question 12 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C3 is missing.

Data (JSON):
{"calls": {"C1": "BT1C re-rates higher as margins recover; wrong if it closes below 272.", "C2": "DU3 re-rates higher as margins recover; wrong if it closes below 175; judged at the end of March.", "C3": "K6D is undervalued and the market will notice; wrong if it closes below 149.", "C4": "TA8C is undervalued and the market will notice; wrong if it closes below 219; judged in due course.", "C5": "V1L outperforms its peers on the product cycle; wrong if it closes below 44; judged at the end of September."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C3 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | ["C2", "C5"] | exact set | ["C2", "C5"] | right |
| `missing_in_target` | "date" | exact | "date" | right |
