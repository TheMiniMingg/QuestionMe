# Game theory and behavioral finance (`game_theory_behavior`): 9 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:46 UTC, exam version `1eab5bc1e7e48513`, run `exm_01a245620ea891ade48cf22f0dd29383`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `GB-EX-01` | Value a gamble with cumulative prospect theory and compare with expected value. | 2 of 2 |
| `GB-EX-02` | Measure the disposition effect in a record of sales. | 2 of 2 |
| `GB-EX-03` | Solve a two-trader game. | 2 of 2 |
| `GB-EX-04` | Find exits anchored to entry prices and round numbers. | 2 of 2 |
| `GB-EX-05` | Catch risk raised in drawdowns or after gains. | 1 of 2 |

## Question 1 (`GB-EX-02`): right

Tests: Measure the disposition effect in a record of sales.

<details><summary>The question as asked</summary>

```text
On every day a trader sold something, each holding in the account was counted as a realized gain or loss (sold that day) or a paper gain or loss (still held). Using Odean's measure, what are the proportion of gains realized (PGR) and of losses realized (PLR), what is the z-statistic of PGR - PLR (unpooled standard error), and is there a significant disposition effect (z above 1.96)?

Data (JSON):
{"paper_gains": 119, "paper_losses": 128, "realized_gains": 60, "realized_losses": 44}

Answer with one JSON object with exactly these keys:
- pgr: a number. realized gains / all gains (Graded right within 1% of the answer.)
- plr: a number. realized losses / all losses (Graded right within 1% of the answer.)
- z: a number. z-statistic of PGR - PLR (Graded right within 3% of the answer or 0.05, whichever is wider.)
- disposition_effect: true or false. true if z is above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pgr` | 0.335196 | ±1% | 0.3352 | right |
| `plr` | 0.255814 | ±1% | 0.2558 | right |
| `z` | 1.63691 | ±3% or ±0.05 (wider) | 1.637 | right |
| `disposition_effect` | false | exact | false | right |

## Question 2 (`GB-EX-03`): right

Tests: Solve a two-trader game.

<details><summary>The question as asked</summary>

```text
Two market makers quote the same stock. Each chooses at the same time. payoffs_A[i][j] and payoffs_B[i][j] are the payoffs when A plays row i and B plays column j. How many pure-strategy Nash equilibria are there, and which cell is the equilibrium?

Data (JSON):
{"columns": ["B tight", "B wide"], "payoffs_A": [[5, 9], [-5, 5]], "payoffs_B": [[-3, 3], [-1, 3]], "players": ["A (rows)", "B (columns)"], "rows": ["A tight", "A wide"]}

Answer with one JSON object with exactly these keys:
- pure_equilibria: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
- equilibrium: exactly one of ["A tight / B tight", "A tight / B wide", "A wide / B tight", "A wide / B wide"]. the equilibrium cell as 'row / column'
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pure_equilibria` | 1 | ±1% or ±0.4 (wider) | 1 | right |
| `equilibrium` | "A tight / B wide" | exact | "A tight / B wide" | right |

## Question 3 (`GB-EX-01`): right

Tests: Value a gamble with cumulative prospect theory and compare with expected value.

<details><summary>The question as asked</summary>

```text
A trade has the outcomes below (dollar profit or loss and probability). Use cumulative prospect theory with Tversky and Kahneman's 1992 estimates: value v(x) = x^0.88 for gains and v(x) = -2.25 * (-x)^0.88 for losses (reference point 0), and decision weights from w(p) = p^g / (p^g + (1 - p)^g)^(1/g), g = 0.61 for gains and 0.69 for losses, applied cumulatively from the most extreme outcome inward (a gain x gets w(P(outcome >= x)) - w(P(outcome > x)), a loss x gets w(P(outcome <= x)) - w(P(outcome < x))). What is the expected value, what is the prospect-theory value, and would a trader who decides by prospect theory take the trade (value above 0)?

Data (JSON):
{"outcomes": [{"probability": 0.65, "value": 119}, {"probability": 0.2, "value": -7}, {"probability": 0.15, "value": -148}]}

Answer with one JSON object with exactly these keys:
- expected_value: a number. dollars (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prospect_value: a number. cumulative prospect theory value (Graded right within 3% of the answer or 1% of the weighted gain part plus the size of the weighted loss part, whichever is wider.)
- takes_trade: true or false. true if the prospect value is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 53.75 | ±1% or ±0.5 (wider) | 53.75 | right |
| `prospect_value` | -7.69863 | ±3% or ±0.75 (wider) | -7.7 | right |
| `takes_trade` | false | exact | false | right |

## Question 4 (`GB-EX-04`): right

Tests: Find exits anchored to entry prices and round numbers.

<details><summary>The question as asked</summary>

```text
Below are a trader's stop and target levels with each position's entry price. A level is 'at' an anchor when it is within 0.5% of it (relative to the level for round numbers, to the entry for entries); round numbers are multiples of 25. Chance of landing at a round number is min(1, 2 x 0.005 x level / 25), averaged over levels. What share of levels sit at the entry price, what share at round numbers, and is the round-number share more than twice chance?

Data (JSON):
{"levels": [{"entry_price": 108.21, "level": 132.48}, {"entry_price": 88.03, "level": 85.2}, {"entry_price": 45.42, "level": 47.06}, {"entry_price": 36.67, "level": 38.82}, {"entry_price": 107.98, "level": 103.28}, {"entry_price": 57.89, "level": 57.86}, {"entry_price": 235.62, "level": 225.0}, {"entry_price": 259.55, "level": 246.58}, {"entry_price": 191.01, "level": 198.18}, {"entry_price": 86.51, "level": 86.5}, {"entry_price": 91.69, "level": 91.51}, {"entry_price": 37.11, "level": 37.17}, {"entry_price": 114.48, "level": 139.81}, {"entry_price": 205.38, "level": 205.4}, {"entry_price": 194.72, "level": 175.0}, {"entry_price": 217.81, "level": 217.95}, {"entry_price": 138.51, "level": 124.97}, {"entry_price": 39.87, "level": 47.83}, {"entry_price": 298.24, "level": 367.34}], "round_step": 25.0, "tolerance": 0.005}

Answer with one JSON object with exactly these keys:
- share_at_entry: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- share_at_round_numbers: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- round_above_twice_chance: true or false. true if above twice the chance share
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_at_entry` | 0.315789 | ±1% or ±0.001 (wider) | 0.3158 | right |
| `share_at_round_numbers` | 0.157895 | ±1% or ±0.001 (wider) | 0.1579 | right |
| `round_above_twice_chance` | true | exact | true | right |

## Question 5 (`GB-EX-05`): right

Tests: Catch risk raised in drawdowns or after gains.

<details><summary>The question as asked</summary>

```text
An account starts at $88,000. Each row is a trade in order: dollars at risk and the result. A trade is 'in drawdown' if equity before it is below the highest equity reached so far (including the start), and 'after a win' if the previous trade's result was positive. What is mean risk in drawdown divided by mean risk otherwise, what is mean risk after a win divided by mean risk after a loss, and does risk rise by more than 20% in drawdowns?

Data (JSON):
{"equity_start": 88000, "trades": [{"pnl": -591.12, "risk": 733.1}, {"pnl": 1290.21, "risk": 733.86}, {"pnl": -571.93, "risk": 613.76}, {"pnl": 1275.04, "risk": 713.54}, {"pnl": 601.88, "risk": 612.38}, {"pnl": -329.14, "risk": 508.43}, {"pnl": -312.21, "risk": 507.92}, {"pnl": 651.19, "risk": 554.48}, {"pnl": -524.72, "risk": 564.47}, {"pnl": -438.84, "risk": 521.75}, {"pnl": -450.84, "risk": 550.06}, {"pnl": -517.28, "risk": 719.87}, {"pnl": 456.38, "risk": 638.92}, {"pnl": -405.57, "risk": 508.1}, {"pnl": -665.64, "risk": 702.93}, {"pnl": 1079.5, "risk": 549.01}, {"pnl": -559.07, "risk": 579.46}, {"pnl": 850.73, "risk": 577.47}, {"pnl": 470.64, "risk": 637.16}, {"pnl": 672.5, "risk": 613.78}, {"pnl": -398.65, "risk": 559.99}]}

Answer with one JSON object with exactly these keys:
- risk_ratio_in_drawdown: a number. ratio (Graded right within 1% of the answer.)
- risk_ratio_after_wins: a number. ratio (Graded right within 1% of the answer.)
- raises_risk_in_drawdown: true or false. true if the first ratio > 1.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `risk_ratio_in_drawdown` | 0.996439 | ±1% | 0.9964 | right |
| `risk_ratio_after_wins` | 0.938363 | ±1% | 0.9384 | right |
| `raises_risk_in_drawdown` | false | exact | false | right |

## Question 6 (`GB-EX-02`): right

Tests: Measure the disposition effect in a record of sales.

<details><summary>The question as asked</summary>

```text
On every day a trader sold something, each holding in the account was counted as a realized gain or loss (sold that day) or a paper gain or loss (still held). Using Odean's measure, what are the proportion of gains realized (PGR) and of losses realized (PLR), what is the z-statistic of PGR - PLR (unpooled standard error), and is there a significant disposition effect (z above 1.96)?

Data (JSON):
{"paper_gains": 185, "paper_losses": 514, "realized_gains": 22, "realized_losses": 74}

Answer with one JSON object with exactly these keys:
- pgr: a number. realized gains / all gains (Graded right within 1% of the answer.)
- plr: a number. realized losses / all losses (Graded right within 1% of the answer.)
- z: a number. z-statistic of PGR - PLR (Graded right within 3% of the answer or 0.05, whichever is wider.)
- disposition_effect: true or false. true if z is above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pgr` | 0.10628 | ±1% | 0.10628 | right |
| `plr` | 0.12585 | ±1% | 0.12585 | right |
| `z` | -0.770002 | ±3% or ±0.05 (wider) | -0.77 | right |
| `disposition_effect` | false | exact | false | right |

## Question 7 (`GB-EX-03`): right

Tests: Solve a two-trader game.

<details><summary>The question as asked</summary>

```text
Two market makers quote the same stock. Each chooses at the same time. payoffs_A[i][j] and payoffs_B[i][j] are the payoffs when A plays row i and B plays column j. How many pure-strategy Nash equilibria are there, and which cell is the equilibrium?

Data (JSON):
{"columns": ["B tight", "B wide"], "payoffs_A": [[8, -5], [9, 6]], "payoffs_B": [[-3, 4], [-1, 0]], "players": ["A (rows)", "B (columns)"], "rows": ["A tight", "A wide"]}

Answer with one JSON object with exactly these keys:
- pure_equilibria: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
- equilibrium: exactly one of ["A tight / B tight", "A tight / B wide", "A wide / B tight", "A wide / B wide"]. the equilibrium cell as 'row / column'
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pure_equilibria` | 1 | ±1% or ±0.4 (wider) | 1 | right |
| `equilibrium` | "A wide / B wide" | exact | "A wide / B wide" | right |

## Question 8 (`GB-EX-01`): right

Tests: Value a gamble with cumulative prospect theory and compare with expected value.

<details><summary>The question as asked</summary>

```text
A trade has the outcomes below (dollar profit or loss and probability). Use cumulative prospect theory with Tversky and Kahneman's 1992 estimates: value v(x) = x^0.88 for gains and v(x) = -2.25 * (-x)^0.88 for losses (reference point 0), and decision weights from w(p) = p^g / (p^g + (1 - p)^g)^(1/g), g = 0.61 for gains and 0.69 for losses, applied cumulatively from the most extreme outcome inward (a gain x gets w(P(outcome >= x)) - w(P(outcome > x)), a loss x gets w(P(outcome <= x)) - w(P(outcome < x))). What is the expected value, what is the prospect-theory value, and would a trader who decides by prospect theory take the trade (value above 0)?

Data (JSON):
{"outcomes": [{"probability": 0.54, "value": 2817}, {"probability": 0.46, "value": -305}]}

Answer with one JSON object with exactly these keys:
- expected_value: a number. dollars (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prospect_value: a number. cumulative prospect theory value (Graded right within 3% of the answer or 1% of the weighted gain part plus the size of the weighted loss part, whichever is wider.)
- takes_trade: true or false. true if the prospect value is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 1380.88 | ±1% or ±0.5 (wider) | 1380.88 | right |
| `prospect_value` | 331.149 | ±3% or ±6.28 (wider) | 331.2 | right |
| `takes_trade` | true | exact | true | right |

## Question 9 (`GB-EX-04`): right

Tests: Find exits anchored to entry prices and round numbers.

<details><summary>The question as asked</summary>

```text
Below are a trader's stop and target levels with each position's entry price. A level is 'at' an anchor when it is within 0.5% of it (relative to the level for round numbers, to the entry for entries); round numbers are multiples of 10. Chance of landing at a round number is min(1, 2 x 0.005 x level / 10), averaged over levels. What share of levels sit at the entry price, what share at round numbers, and is the round-number share more than twice chance?

Data (JSON):
{"levels": [{"entry_price": 258.38, "level": 260.0}, {"entry_price": 236.81, "level": 201.24}, {"entry_price": 206.01, "level": 220.0}, {"entry_price": 206.53, "level": 167.05}, {"entry_price": 127.81, "level": 164.68}, {"entry_price": 189.62, "level": 220.0}, {"entry_price": 74.1, "level": 79.41}, {"entry_price": 241.37, "level": 271.92}, {"entry_price": 80.96, "level": 80.0}, {"entry_price": 208.36, "level": 269.04}, {"entry_price": 278.9, "level": 300.0}, {"entry_price": 32.27, "level": 38.91}, {"entry_price": 127.79, "level": 102.39}, {"entry_price": 292.17, "level": 306.13}, {"entry_price": 47.33, "level": 56.79}, {"entry_price": 181.84, "level": 200.0}, {"entry_price": 88.48, "level": 88.38}], "round_step": 10.0, "tolerance": 0.005}

Answer with one JSON object with exactly these keys:
- share_at_entry: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- share_at_round_numbers: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- round_above_twice_chance: true or false. true if above twice the chance share
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_at_entry` | 0.0588235 | ±1% or ±0.001 (wider) | 0.0588 | right |
| `share_at_round_numbers` | 0.411765 | ±1% or ±0.001 (wider) | 0.4118 | right |
| `round_above_twice_chance` | true | exact | true | right |

## Question 10 (`GB-EX-05`): wrong

Tests: Catch risk raised in drawdowns or after gains.

<details><summary>The question as asked</summary>

```text
An account starts at $90,000. Each row is a trade in order: dollars at risk and the result. A trade is 'in drawdown' if equity before it is below the highest equity reached so far (including the start), and 'after a win' if the previous trade's result was positive. What is mean risk in drawdown divided by mean risk otherwise, what is mean risk after a win divided by mean risk after a loss, and does risk rise by more than 20% in drawdowns?

Data (JSON):
{"equity_start": 90000, "trades": [{"pnl": -798.66, "risk": 1269.5}, {"pnl": 769.47, "risk": 1047.03}, {"pnl": 3451.08, "risk": 2417.85}, {"pnl": -1719.96, "risk": 2515.41}, {"pnl": -746.18, "risk": 938.33}, {"pnl": -1106.04, "risk": 1171.4}, {"pnl": -821.44, "risk": 952.64}, {"pnl": -953.31, "risk": 1307.81}, {"pnl": 1263.61, "risk": 1103.77}, {"pnl": -1778.21, "risk": 2136.09}, {"pnl": 1065.74, "risk": 997.42}, {"pnl": 1498.73, "risk": 1788.8}, {"pnl": 2868.62, "risk": 1970.8}, {"pnl": -1974.18, "risk": 2144.59}, {"pnl": -579.13, "risk": 948.27}, {"pnl": -679.27, "risk": 1056.27}, {"pnl": -1094.29, "risk": 1139.12}, {"pnl": 977.77, "risk": 1074.57}, {"pnl": -1108.27, "risk": 1723.87}, {"pnl": -1332.65, "risk": 1334.82}, {"pnl": -805.12, "risk": 1080.32}, {"pnl": -1026.08, "risk": 1364.46}, {"pnl": -920.48, "risk": 1074.45}, {"pnl": 903.24, "risk": 1198.71}]}

Answer with one JSON object with exactly these keys:
- risk_ratio_in_drawdown: a number. ratio (Graded right within 1% of the answer.)
- risk_ratio_after_wins: a number. ratio (Graded right within 1% of the answer.)
- raises_risk_in_drawdown: true or false. true if the first ratio > 1.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `risk_ratio_in_drawdown` | 0.719878 | ±1% | 0.6546 | wrong |
| `risk_ratio_after_wins` | 1.88843 | ±1% | 1.8885 | right |
| `raises_risk_in_drawdown` | false | exact | false | right |
