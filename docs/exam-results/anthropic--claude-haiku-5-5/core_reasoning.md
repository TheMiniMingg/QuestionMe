# Core reasoning: logic, edge cases and assumptions (`core_reasoning`): 12 of 12 right, passed

Pass mark 80% of 12 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:37 UTC, exam version `a25abdcf3b44dabf`, run `exm_01a24523229b0b1a73189c01844604ab`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `CR-EX-01` | Find the linchpin assumption in a short argument. | 3 of 3 |
| `CR-EX-02` | Pick the boundary cases worth testing for a rule. | 3 of 3 |
| `CR-EX-03` | Spot a claim that its own cited table contradicts. | 3 of 3 |
| `CR-EX-04` | Say whether a call is falsifiable as written, and fix it if not. | 3 of 3 |

## Question 1 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that a short-put programme on ZRS3 stays profitable this year. Premises:
P1: the premium collected beats the cost of hedging.
P2: the programme runs without stop-loss orders.
P3: the account keeps spare collateral.
P4: the strategy has a catchy name.
P5: margin requirements stay unchanged.
P6: implied vol stays above realised vol.
P7: ZRS3 has no single-day fall larger than the put cushion.
The analyst's reasoning: the case needs three things to hold together: there is collateral to spare in the account, or failing that margin requirements stay unchanged; the premium collected beats the cost of hedging, or failing that implied vol stays above realised vol; ZRS3 has no single-day fall larger than the put cushion, or failing that a stop-loss order closes the puts before a large fall runs its course. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P7" | exact | "P7" | right |

## Question 2 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year lost 32.6 in total.
B. The second half averaged 4.52 a month.
C. The best month was 2025-12, with 10.3.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": 9.2, "2025-02": 8.5, "2025-03": -2.6, "2025-04": -0.5, "2025-05": -9.9, "2025-06": 0.8, "2025-07": 4.4, "2025-08": 5.8, "2025-09": 3.4, "2025-10": -0.6, "2025-11": 3.8, "2025-12": 10.3}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_total: a number. the year's total P/L (Graded right within 1% of the answer or 0.05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "A" | exact | "A" | right |
| `actual_total` | 32.6 | ±1% or ±0.05 (wider) | 32.6 | right |

## Question 3 (`CR-EX-02`): right

Tests: Pick the boundary cases worth testing for a rule.

<details><summary>The question as asked</summary>

```text
A rule exits a trade if the loss exceeds 5% or the days held reach 5. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": 2, "loss_pct": 5.01}, "T10": {"days_held": 2, "loss_pct": null}, "T2": {"days_held": 20, "loss_pct": 25}, "T3": {"days_held": 4, "loss_pct": 2.5}, "T4": {"days_held": 2, "loss_pct": 1.1}, "T5": {"days_held": 2, "loss_pct": 5}, "T6": {"days_held": 2, "loss_pct": 1.52}, "T7": {"days_held": 5, "loss_pct": 2.5}, "T8": {"days_held": -1, "loss_pct": 2.5}, "T9": {"days_held": 0, "loss_pct": 0}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T1", "T10", "T3", "T5", "T7", "T8", "T9"] | exact set | ["T1", "T3", "T5", "T7", "T8", "T9", "T10"] | right |

## Question 4 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C3 is missing.

Data (JSON):
{"calls": {"C1": "DK7 is undervalued and the market will notice; wrong if it closes below 150; judged at the end of June.", "C2": "MI6R is undervalued and the market will notice; wrong if it closes below 168; judged over the coming quarters.", "C3": "P3H outperforms its peers on the product cycle; judged at the end of September.", "C4": "T4U is undervalued and the market will notice; judged in due course.", "C5": "U1W re-rates higher as margins recover; wrong if it closes below 126; judged at the end of December."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C3 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | ["C1", "C5"] | exact set | ["C1", "C5"] | right |
| `missing_in_target` | "level" | exact | "level" | right |

## Question 5 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that a short-put programme on HGU9 stays profitable this year. Premises:
P1: the strategy has a catchy name.
P2: the programme runs without stop-loss orders.
P3: the account keeps spare collateral.
P4: implied vol stays above realised vol.
P5: the premium collected beats the cost of hedging.
P6: margin requirements stay unchanged.
P7: HGU9 has no single-day fall larger than the put cushion.
The analyst's reasoning: the case needs three things to hold together: the premium collected beats the cost of hedging, or failing that implied vol stays above realised vol; a stop-loss order closes the puts before a large fall runs its course, or else HGU9 has no single-day fall larger than the put cushion; there is collateral to spare in the account, or failing that margin requirements stay unchanged. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P7" | exact | "P7" | right |

## Question 6 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year made 14.0 in total.
B. The second half averaged 0.90 a month.
C. The best month was 2025-02, with 9.4.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": 1.6, "2025-02": 9.4, "2025-03": 3.7, "2025-04": -0.4, "2025-05": -2.0, "2025-06": 7.1, "2025-07": 3.9, "2025-08": -0.2, "2025-09": -0.8, "2025-10": -1.8, "2025-11": -1.7, "2025-12": -4.8}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_second_half_mean: a number. the second half's mean monthly P/L (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "B" | exact | "B" | right |
| `actual_second_half_mean` | -0.9 | ±1% or ±0.01 (wider) | -0.9 | right |

## Question 7 (`CR-EX-02`): right

Tests: Pick the boundary cases worth testing for a rule.

<details><summary>The question as asked</summary>

```text
A rule exits a trade if the loss exceeds 10% or the days held reach 30. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": -1, "loss_pct": 5.0}, "T10": {"days_held": 15, "loss_pct": 10}, "T2": {"days_held": 10, "loss_pct": 5.42}, "T3": {"days_held": 15, "loss_pct": null}, "T4": {"days_held": 120, "loss_pct": 50}, "T5": {"days_held": 29, "loss_pct": 5.0}, "T6": {"days_held": 15, "loss_pct": 10.01}, "T7": {"days_held": 7, "loss_pct": 5.9}, "T8": {"days_held": 30, "loss_pct": 5.0}, "T9": {"days_held": 0, "loss_pct": 0}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T1", "T10", "T3", "T5", "T6", "T8", "T9"] | exact set | ["T1", "T3", "T5", "T6", "T8", "T9", "T10"] | right |

## Question 8 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C1 is missing.

Data (JSON):
{"calls": {"C1": "D4E re-rates higher as margins recover; wrong if it closes below 237.", "C2": "EYI5 is undervalued and the market will notice; wrong if it closes below 85; judged at the end of December.", "C3": "I1N is undervalued and the market will notice.", "C4": "O6O is undervalued and the market will notice; wrong if it closes below 206; judged at the end of June.", "C5": "PJM5 is undervalued and the market will notice; judged at the end of March."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C1 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | ["C2", "C4"] | exact set | ["C2", "C4"] | right |
| `missing_in_target` | "date" | exact | "date" | right |

## Question 9 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that a momentum strategy on ZS4 beats buy-and-hold after costs. Premises:
P1: the backtest chart looks smooth.
P2: fills come at or inside the quoted spread.
P3: the broker offers no cost rebates on this account.
P4: trading costs stay below the strategy's gross edge.
P5: turnover stays near its backtest level.
P6: trends last longer than the lookback.
P7: the signal reacts within a day of a trend change.
The analyst's reasoning: the case needs three things to hold together: trends last longer than the lookback, or else the signal reacts within a day of a trend change; orders fill no worse than the quoted bid or ask, or else turnover stays near its backtest level; the broker rebates enough of the costs to close the gap, or else trading costs stay below the strategy's gross edge. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P4" | exact | "P4" | right |

## Question 10 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year made 37.7 in total.
B. The second half averaged 10.10 a month.
C. The best month was 2025-08, with 10.7.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": 2.5, "2025-02": 3.5, "2025-03": 3.0, "2025-04": 4.5, "2025-05": 4.1, "2025-06": 1.9, "2025-07": -0.5, "2025-08": 10.7, "2025-09": -5.5, "2025-10": 5.2, "2025-11": 7.4, "2025-12": 0.9}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_second_half_mean: a number. the second half's mean monthly P/L (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "B" | exact | "B" | right |
| `actual_second_half_mean` | 3.03333 | ±1% or ±0.01 (wider) | 3.0333 | right |

## Question 11 (`CR-EX-02`): right

Tests: Pick the boundary cases worth testing for a rule.

<details><summary>The question as asked</summary>

```text
A rule exits a trade if the loss exceeds 5% or the days held reach 10. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": 5, "loss_pct": null}, "T2": {"days_held": 9, "loss_pct": 2.5}, "T3": {"days_held": -1, "loss_pct": 2.5}, "T4": {"days_held": 0, "loss_pct": 0}, "T5": {"days_held": 2, "loss_pct": 2.43}, "T6": {"days_held": 5, "loss_pct": 5.01}, "T7": {"days_held": 40, "loss_pct": 25}, "T8": {"days_held": 5, "loss_pct": 5}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T1", "T2", "T3", "T4", "T6", "T8"] | exact set | ["T1", "T2", "T3", "T4", "T6", "T8"] | right |

## Question 12 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C4 is missing.

Data (JSON):
{"calls": {"C1": "C6AF re-rates higher as margins recover; wrong if it falls a long way.", "C2": "NA2 outperforms its peers on the product cycle; wrong if it closes below 152; judged in due course.", "C3": "UL5X re-rates higher as margins recover.", "C4": "X9K re-rates higher as margins recover; judged at the end of December.", "C5": "ZFB9 outperforms its peers on the product cycle; judged at the end of December."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C4 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | [] | exact set | [] | right |
| `missing_in_target` | "level" | exact | "level" | right |
