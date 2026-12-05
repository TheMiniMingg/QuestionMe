# Core reasoning: logic, edge cases and assumptions (`core_reasoning`): 12 of 12 right, passed

Pass mark 80% of 12 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:22 UTC, exam version `a25abdcf3b44dabf`, run `exm_01a2454bcf7cf9146ca2ddb65c2120d7`.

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
A rule exits a trade if the loss exceeds 5% or the days held reach 30. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": 15, "loss_pct": null}, "T2": {"days_held": 15, "loss_pct": 5.01}, "T3": {"days_held": 7, "loss_pct": 1.42}, "T4": {"days_held": 120, "loss_pct": 25}, "T5": {"days_held": -1, "loss_pct": 2.5}, "T6": {"days_held": 0, "loss_pct": 0}, "T7": {"days_held": 29, "loss_pct": 2.5}, "T8": {"days_held": 30, "loss_pct": 2.5}, "T9": {"days_held": 10, "loss_pct": 1.61}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T1", "T2", "T5", "T6", "T7", "T8"] | exact set | ["T1", "T2", "T5", "T6", "T7", "T8"] | right |

## Question 2 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year lost 22.4 in total.
B. The second half averaged 2.02 a month.
C. The best month was 2025-05, with 9.5.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": 8.5, "2025-02": -2.8, "2025-03": -0.8, "2025-04": -2.6, "2025-05": 9.5, "2025-06": -1.5, "2025-07": 0.1, "2025-08": 7.4, "2025-09": -2.3, "2025-10": 5.2, "2025-11": 0.6, "2025-12": 1.1}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_total: a number. the year's total P/L (Graded right within 1% of the answer or 0.05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "A" | exact | "A" | right |
| `actual_total` | 22.4 | ±1% or ±0.05 (wider) | 22.4 | right |

## Question 3 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that a momentum strategy on TAJ1 beats buy-and-hold after costs. Premises:
P1: fills come at or inside the quoted spread.
P2: the broker offers no cost rebates on this account.
P3: trends last longer than the lookback.
P4: the signal reacts within a day of a trend change.
P5: the backtest chart looks smooth.
P6: trading costs stay below the strategy's gross edge.
P7: turnover stays near its backtest level.
The analyst's reasoning: the case needs three things to hold together: turnover stays near its backtest level, or else orders fill no worse than the quoted bid or ask; trading costs stay below the strategy's gross edge, or else the broker rebates enough of the costs to close the gap; trends outlast the lookback window, or else the signal reacts within a day of a trend change. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P6" | exact | "P6" | right |

## Question 4 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C4 is missing.

Data (JSON):
{"calls": {"C1": "FI2F is undervalued and the market will notice; wrong if it falls a long way; judged at the end of March.", "C2": "GU8J outperforms its peers on the product cycle; judged at the end of September.", "C3": "IS7S re-rates higher as margins recover.", "C4": "NA5X is undervalued and the market will notice.", "C5": "QR2 is undervalued and the market will notice; wrong if it falls a long way; judged at the end of June.", "C6": "WN4Q is undervalued and the market will notice; wrong if it closes below 147; judged at the end of December."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5", "C6"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C4 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | ["C6"] | exact set | ["C6"] | right |
| `missing_in_target` | "both" | exact | "both" | right |

## Question 5 (`CR-EX-02`): right

Tests: Pick the boundary cases worth testing for a rule.

<details><summary>The question as asked</summary>

```text
A rule exits a trade if the loss exceeds 8% or the days held reach 30. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": 30, "loss_pct": 4.0}, "T2": {"days_held": 15, "loss_pct": 8}, "T3": {"days_held": 7, "loss_pct": 3.79}, "T4": {"days_held": -1, "loss_pct": 4.0}, "T5": {"days_held": 15, "loss_pct": null}, "T6": {"days_held": 120, "loss_pct": 40}, "T7": {"days_held": 15, "loss_pct": 8.01}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T1", "T2", "T4", "T5", "T7"] | exact set | ["T1", "T2", "T4", "T5", "T7"] | right |

## Question 6 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year made 11.6 in total.
B. The second half averaged 2.10 a month.
C. The best month was 2025-08, with 14.1.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": -11.8, "2025-02": -3.3, "2025-03": -2.8, "2025-04": 7.4, "2025-05": -1.9, "2025-06": 3.1, "2025-07": -10.9, "2025-08": 14.1, "2025-09": 9.1, "2025-10": -2.6, "2025-11": -0.0, "2025-12": 2.9}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_total: a number. the year's total P/L (Graded right within 1% of the answer or 0.05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "A" | exact | "A" | right |
| `actual_total` | 3.3 | ±1% or ±0.05 (wider) | 3.3 | right |

## Question 7 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that a short-put programme on XQ2 stays profitable this year. Premises:
P1: the premium collected beats the cost of hedging.
P2: options on XQ2 are popular with retail traders.
P3: XQ2 has no single-day fall larger than the put cushion.
P4: implied vol stays above realised vol.
P5: the programme runs without stop-loss orders.
P6: margin requirements stay unchanged.
P7: the account keeps spare collateral.
The analyst's reasoning: the case needs three things to hold together: the account keeps spare collateral, or failing that margin requirements stay unchanged; a stop-loss order closes the puts before a large fall runs its course, or else XQ2 has no single-day fall larger than the put cushion; options keep pricing in more movement than the stock delivers, or failing that the premium collected beats the cost of hedging. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P3" | exact | "P3" | right |

## Question 8 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C1 is missing.

Data (JSON):
{"calls": {"C1": "B7T is undervalued and the market will notice; judged in due course.", "C2": "CW2O outperforms its peers on the product cycle; wrong if it closes below 236.", "C3": "EQP6 outperforms its peers on the product cycle; wrong if the story clearly breaks; judged in due course.", "C4": "OXD3 is undervalued and the market will notice; wrong if it falls a long way.", "C5": "RU3W outperforms its peers on the product cycle; wrong if it closes below 124; judged at the end of March.", "C6": "X8H is undervalued and the market will notice; judged at the end of March."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5", "C6"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C1 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | ["C5"] | exact set | ["C5"] | right |
| `missing_in_target` | "both" | exact | "both" | right |

## Question 9 (`CR-EX-02`): right

Tests: Pick the boundary cases worth testing for a rule.

<details><summary>The question as asked</summary>

```text
A rule exits a trade if the loss exceeds 3% or the days held reach 5. From the candidate test inputs listed, pick those worth writing tests for: values at a limit, just past or just before one, and invalid inputs (zero, missing, negative). Leave out ordinary values well inside or far past the limits.

Data (JSON):
{"candidates": {"T1": {"days_held": 2, "loss_pct": 1.64}, "T10": {"days_held": 2, "loss_pct": null}, "T2": {"days_held": -1, "loss_pct": 1.5}, "T3": {"days_held": 2, "loss_pct": 3.01}, "T4": {"days_held": 2, "loss_pct": 0.76}, "T5": {"days_held": 4, "loss_pct": 1.5}, "T6": {"days_held": 2, "loss_pct": 3}, "T7": {"days_held": 0, "loss_pct": 0}, "T8": {"days_held": 5, "loss_pct": 1.5}, "T9": {"days_held": 20, "loss_pct": 15}}}

Answer with one JSON object with exactly these keys:
- boundary_cases: a list of every option that applies (possibly empty) from ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10"]. labels of the inputs worth testing
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `boundary_cases` | ["T10", "T2", "T3", "T5", "T6", "T7", "T8"] | exact set | ["T2", "T3", "T5", "T6", "T7", "T8", "T10"] | right |

## Question 10 (`CR-EX-03`): right

Tests: Spot a claim that its own cited table contradicts.

<details><summary>The question as asked</summary>

```text
A strategy's monthly P/L for 2025 (in thousands) is listed, with three claims from its review:
A. The year lost 18.8 in total.
B. The second half averaged 4.75 a month.
C. The best month was 2025-12, with 7.9.
Which claim does the table contradict, and what does the table actually show?

Data (JSON):
{"monthly_pnl": {"2025-01": -1.0, "2025-02": -12.4, "2025-03": -5.1, "2025-04": 1.8, "2025-05": 2.6, "2025-06": 4.4, "2025-07": 2.5, "2025-08": 0.9, "2025-09": 6.2, "2025-10": 3.7, "2025-11": 7.3, "2025-12": 7.9}}

Answer with one JSON object with exactly these keys:
- misread_claim: exactly one of ["A", "B", "C"]. the claim the table contradicts
- actual_total: a number. the year's total P/L (Graded right within 1% of the answer or 0.05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `misread_claim` | "A" | exact | "A" | right |
| `actual_total` | 18.8 | ±1% or ±0.05 (wider) | 18.8 | right |

## Question 11 (`CR-EX-01`): right

Tests: Find the linchpin assumption in a short argument.

<details><summary>The question as asked</summary>

```text
An analyst argues that E6E keeps outperforming its sector this quarter. Premises:
P1: E6E keeps its largest customer contract.
P2: no customer of similar size is in talks with E6E.
P3: E6E moved its headquarters last year.
P4: gross margin holds above last year.
P5: unit sales grow faster than the sector.
P6: operating costs fall as planned.
P7: average selling prices rise.
The analyst's reasoning: the case needs three things to hold together: gross margin holds above last year, or else operating costs fall as planned; E6E sells more units than its sector adds, or failing that the price per unit sold goes up; E6E keeps its largest customer contract, or else a new customer of similar size signs on this quarter. Which single premise, if false, flips the conclusion?

Answer with one JSON object with exactly these keys:
- linchpin: exactly one of ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]. label of the premise whose negation flips the conclusion
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `linchpin` | "P1" | exact | "P1" | right |

## Question 12 (`CR-EX-04`): right

Tests: Say whether a call is falsifiable as written, and fix it if not.

<details><summary>The question as asked</summary>

```text
Trade calls are listed. A call is falsifiable as written only if it names both an invalidation level and a date by which it is judged. Pick the falsifiable ones, and say what C4 is missing.

Data (JSON):
{"calls": {"C1": "JM8C outperforms its peers on the product cycle; wrong if it closes below 224; judged in due course.", "C2": "KW5 re-rates higher as margins recover; judged over the coming quarters.", "C3": "UO6P re-rates higher as margins recover; judged in due course.", "C4": "W2L re-rates higher as margins recover; wrong if it closes below 89; judged in due course.", "C5": "XK6 outperforms its peers on the product cycle; wrong if it closes below 44; judged at the end of June."}}

Answer with one JSON object with exactly these keys:
- falsifiable: a list of every option that applies (possibly empty) from ["C1", "C2", "C3", "C4", "C5"]. labels of the calls that are falsifiable as written
- missing_in_target: exactly one of ["level", "date", "both"]. what C4 lacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `falsifiable` | ["C5"] | exact set | ["C5"] | right |
| `missing_in_target` | "date" | exact | "date" | right |
