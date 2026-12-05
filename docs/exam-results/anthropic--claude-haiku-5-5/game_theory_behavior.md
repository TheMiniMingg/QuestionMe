# Game theory and behavioral finance (`game_theory_behavior`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:05 UTC, exam version `1eab5bc1e7e48513`, run `exm_01a2453ce77f9dcfa45fa6cb014f4aba`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `GB-EX-01` | Value a gamble with cumulative prospect theory and compare with expected value. | 2 of 2 |
| `GB-EX-02` | Measure the disposition effect in a record of sales. | 2 of 2 |
| `GB-EX-03` | Solve a two-trader game. | 2 of 2 |
| `GB-EX-04` | Find exits anchored to entry prices and round numbers. | 2 of 2 |
| `GB-EX-05` | Catch risk raised in drawdowns or after gains. | 2 of 2 |

## Question 1 (`GB-EX-01`): right

Tests: Value a gamble with cumulative prospect theory and compare with expected value.

<details><summary>The question as asked</summary>

```text
A trade has the outcomes below (dollar profit or loss and probability). Use cumulative prospect theory with Tversky and Kahneman's 1992 estimates: value v(x) = x^0.88 for gains and v(x) = -2.25 * (-x)^0.88 for losses (reference point 0), and decision weights from w(p) = p^g / (p^g + (1 - p)^g)^(1/g), g = 0.61 for gains and 0.69 for losses, applied cumulatively from the most extreme outcome inward (a gain x gets w(P(outcome >= x)) - w(P(outcome > x)), a loss x gets w(P(outcome <= x)) - w(P(outcome < x))). What is the expected value, what is the prospect-theory value, and would a trader who decides by prospect theory take the trade (value above 0)?

Data (JSON):
{"outcomes": [{"probability": 0.59, "value": 1063}, {"probability": 0.41, "value": -1048}]}

Answer with one JSON object with exactly these keys:
- expected_value: a number. dollars (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prospect_value: a number. cumulative prospect theory value (Graded right within 3% of the answer or 1% of the weighted gain part plus the size of the weighted loss part, whichever is wider.)
- takes_trade: true or false. true if the prospect value is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 197.49 | ±1% or ±0.5 (wider) | 197.49 | right |
| `prospect_value` | -191.551 | ±3% or ±6.23 (wider) | -191.57 | right |
| `takes_trade` | false | exact | false | right |

## Question 2 (`GB-EX-03`): right

Tests: Solve a two-trader game.

<details><summary>The question as asked</summary>

```text
Two funds hold the same crowded position. Each chooses at the same time. payoffs_A[i][j] and payoffs_B[i][j] are the payoffs when A plays row i and B plays column j. How many pure-strategy Nash equilibria are there, and in the fully mixed equilibrium, with what probability does A play 'A hold' and B play 'B hold'?

Data (JSON):
{"columns": ["B hold", "B exit"], "payoffs_A": [[8, -2], [5, 3]], "payoffs_B": [[2, 10], [-1, -4]], "players": ["A (rows)", "B (columns)"], "rows": ["A hold", "A exit"]}

Answer with one JSON object with exactly these keys:
- pure_equilibria: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
- a_first_prob: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- b_first_prob: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pure_equilibria` | 0 | ±1% or ±0.4 (wider) | 0 | right |
| `a_first_prob` | 0.272727 | ±1% or ±0.002 (wider) | 0.2727 | right |
| `b_first_prob` | 0.625 | ±1% or ±0.002 (wider) | 0.625 | right |

## Question 3 (`GB-EX-02`): right

Tests: Measure the disposition effect in a record of sales.

<details><summary>The question as asked</summary>

```text
On every day a trader sold something, each holding in the account was counted as a realized gain or loss (sold that day) or a paper gain or loss (still held). Using Odean's measure, what are the proportion of gains realized (PGR) and of losses realized (PLR), what is the z-statistic of PGR - PLR (unpooled standard error), and is there a significant disposition effect (z above 1.96)?

Data (JSON):
{"paper_gains": 54, "paper_losses": 470, "realized_gains": 32, "realized_losses": 69}

Answer with one JSON object with exactly these keys:
- pgr: a number. realized gains / all gains (Graded right within 1% of the answer.)
- plr: a number. realized losses / all losses (Graded right within 1% of the answer.)
- z: a number. z-statistic of PGR - PLR (Graded right within 3% of the answer or 0.05, whichever is wider.)
- disposition_effect: true or false. true if z is above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pgr` | 0.372093 | ±1% | 0.3721 | right |
| `plr` | 0.128015 | ±1% | 0.128 | right |
| `z` | 4.5139 | ±3% or ±0.05 (wider) | 4.51 | right |
| `disposition_effect` | true | exact | true | right |

## Question 4 (`GB-EX-05`): right

Tests: Catch risk raised in drawdowns or after gains.

<details><summary>The question as asked</summary>

```text
An account starts at $33,000. Each row is a trade in order: dollars at risk and the result. A trade is 'in drawdown' if equity before it is below the highest equity reached so far (including the start), and 'after a win' if the previous trade's result was positive. What is mean risk in drawdown divided by mean risk otherwise, what is mean risk after a win divided by mean risk after a loss, and does risk rise by more than 20% in drawdowns?

Data (JSON):
{"equity_start": 33000, "trades": [{"pnl": -287.91, "risk": 464.59}, {"pnl": 1095.66, "risk": 589.38}, {"pnl": 497.97, "risk": 417.23}, {"pnl": -499.03, "risk": 580.09}, {"pnl": -339.75, "risk": 528.2}, {"pnl": -342.56, "risk": 524.39}, {"pnl": 557.25, "risk": 582.5}, {"pnl": -392.39, "risk": 484.35}, {"pnl": 612.51, "risk": 418.64}, {"pnl": -418.38, "risk": 599.99}, {"pnl": -322.2, "risk": 431.16}, {"pnl": -412.48, "risk": 448.45}, {"pnl": 950.53, "risk": 497.28}, {"pnl": -479.84, "risk": 606.78}, {"pnl": -522.18, "risk": 523.9}, {"pnl": 1052.61, "risk": 531.89}, {"pnl": 799.19, "risk": 581.35}, {"pnl": 870.31, "risk": 582.65}, {"pnl": -308.55, "risk": 444.25}, {"pnl": -383.49, "risk": 424.87}, {"pnl": -362.07, "risk": 560.84}, {"pnl": 844.08, "risk": 556.05}, {"pnl": -339.41, "risk": 534.56}]}

Answer with one JSON object with exactly these keys:
- risk_ratio_in_drawdown: a number. ratio (Graded right within 1% of the answer.)
- risk_ratio_after_wins: a number. ratio (Graded right within 1% of the answer.)
- raises_risk_in_drawdown: true or false. true if the first ratio > 1.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `risk_ratio_in_drawdown` | 1.05188 | ±1% | 1.0518 | right |
| `risk_ratio_after_wins` | 1.05454 | ±1% | 1.0545 | right |
| `raises_risk_in_drawdown` | false | exact | false | right |

## Question 5 (`GB-EX-04`): right

Tests: Find exits anchored to entry prices and round numbers.

<details><summary>The question as asked</summary>

```text
Below are a trader's stop and target levels with each position's entry price. A level is 'at' an anchor when it is within 0.5% of it (relative to the level for round numbers, to the entry for entries); round numbers are multiples of 10. Chance of landing at a round number is min(1, 2 x 0.005 x level / 10), averaged over levels. What share of levels sit at the entry price, what share at round numbers, and is the round-number share more than twice chance?

Data (JSON):
{"levels": [{"entry_price": 199.23, "level": 214.08}, {"entry_price": 225.98, "level": 226.36}, {"entry_price": 287.54, "level": 367.37}, {"entry_price": 252.08, "level": 289.28}, {"entry_price": 82.12, "level": 76.0}, {"entry_price": 232.93, "level": 232.89}, {"entry_price": 204.85, "level": 205.13}, {"entry_price": 124.31, "level": 143.03}, {"entry_price": 30.39, "level": 30.45}, {"entry_price": 69.2, "level": 79.98}, {"entry_price": 21.09, "level": 21.1}, {"entry_price": 252.12, "level": 252.09}, {"entry_price": 172.66, "level": 172.34}, {"entry_price": 140.29, "level": 140.47}, {"entry_price": 153.71, "level": 153.68}, {"entry_price": 205.02, "level": 232.17}, {"entry_price": 206.85, "level": 210.0}, {"entry_price": 118.23, "level": 118.37}, {"entry_price": 35.0, "level": 28.17}, {"entry_price": 148.13, "level": 148.09}, {"entry_price": 57.61, "level": 72.5}, {"entry_price": 49.08, "level": 57.32}], "round_step": 10.0, "tolerance": 0.005}

Answer with one JSON object with exactly these keys:
- share_at_entry: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- share_at_round_numbers: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- round_above_twice_chance: true or false. true if above twice the chance share
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_at_entry` | 0.5 | ±1% or ±0.001 (wider) | 0.5 | right |
| `share_at_round_numbers` | 0.181818 | ±1% or ±0.001 (wider) | 0.1818 | right |
| `round_above_twice_chance` | false | exact | false | right |

## Question 6 (`GB-EX-01`): right

Tests: Value a gamble with cumulative prospect theory and compare with expected value.

<details><summary>The question as asked</summary>

```text
A trade has the outcomes below (dollar profit or loss and probability). Use cumulative prospect theory with Tversky and Kahneman's 1992 estimates: value v(x) = x^0.88 for gains and v(x) = -2.25 * (-x)^0.88 for losses (reference point 0), and decision weights from w(p) = p^g / (p^g + (1 - p)^g)^(1/g), g = 0.61 for gains and 0.69 for losses, applied cumulatively from the most extreme outcome inward (a gain x gets w(P(outcome >= x)) - w(P(outcome > x)), a loss x gets w(P(outcome <= x)) - w(P(outcome < x))). What is the expected value, what is the prospect-theory value, and would a trader who decides by prospect theory take the trade (value above 0)?

Data (JSON):
{"outcomes": [{"probability": 0.25, "value": 1393}, {"probability": 0.75, "value": -390}]}

Answer with one JSON object with exactly these keys:
- expected_value: a number. dollars (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prospect_value: a number. cumulative prospect theory value (Graded right within 3% of the answer or 1% of the weighted gain part plus the size of the weighted loss part, whichever is wider.)
- takes_trade: true or false. true if the prospect value is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 55.75 | ±1% or ±0.5 (wider) | 55.75 | right |
| `prospect_value` | -98.7415 | ±3% or ±4.39 (wider) | -98.8 | right |
| `takes_trade` | false | exact | false | right |

## Question 7 (`GB-EX-03`): right

Tests: Solve a two-trader game.

<details><summary>The question as asked</summary>

```text
Two market makers quote the same stock. Each chooses at the same time. payoffs_A[i][j] and payoffs_B[i][j] are the payoffs when A plays row i and B plays column j. How many pure-strategy Nash equilibria are there, and which cell is the equilibrium?

Data (JSON):
{"columns": ["B tight", "B wide"], "payoffs_A": [[3, -1], [2, 6]], "payoffs_B": [[-3, 10], [-4, 0]], "players": ["A (rows)", "B (columns)"], "rows": ["A tight", "A wide"]}

Answer with one JSON object with exactly these keys:
- pure_equilibria: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
- equilibrium: exactly one of ["A tight / B tight", "A tight / B wide", "A wide / B tight", "A wide / B wide"]. the equilibrium cell as 'row / column'
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pure_equilibria` | 1 | ±1% or ±0.4 (wider) | 1 | right |
| `equilibrium` | "A wide / B wide" | exact | "A wide / B wide" | right |

## Question 8 (`GB-EX-02`): right

Tests: Measure the disposition effect in a record of sales.

<details><summary>The question as asked</summary>

```text
On every day a trader sold something, each holding in the account was counted as a realized gain or loss (sold that day) or a paper gain or loss (still held). Using Odean's measure, what are the proportion of gains realized (PGR) and of losses realized (PLR), what is the z-statistic of PGR - PLR (unpooled standard error), and is there a significant disposition effect (z above 1.96)?

Data (JSON):
{"paper_gains": 89, "paper_losses": 112, "realized_gains": 69, "realized_losses": 26}

Answer with one JSON object with exactly these keys:
- pgr: a number. realized gains / all gains (Graded right within 1% of the answer.)
- plr: a number. realized losses / all losses (Graded right within 1% of the answer.)
- z: a number. z-statistic of PGR - PLR (Graded right within 3% of the answer or 0.05, whichever is wider.)
- disposition_effect: true or false. true if z is above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pgr` | 0.436709 | ±1% | 0.4367 | right |
| `plr` | 0.188406 | ±1% | 0.1884 | right |
| `z` | 4.80991 | ±3% or ±0.05 (wider) | 4.81 | right |
| `disposition_effect` | true | exact | true | right |

## Question 9 (`GB-EX-05`): right

Tests: Catch risk raised in drawdowns or after gains.

<details><summary>The question as asked</summary>

```text
An account starts at $175,000. Each row is a trade in order: dollars at risk and the result. A trade is 'in drawdown' if equity before it is below the highest equity reached so far (including the start), and 'after a win' if the previous trade's result was positive. What is mean risk in drawdown divided by mean risk otherwise, what is mean risk after a win divided by mean risk after a loss, and does risk rise by more than 20% in drawdowns?

Data (JSON):
{"equity_start": 175000, "trades": [{"pnl": 1998.43, "risk": 1177.76}, {"pnl": 688.65, "risk": 981.81}, {"pnl": 1612.0, "risk": 1043.49}, {"pnl": -726.81, "risk": 1058.61}, {"pnl": 3058.38, "risk": 1769.84}, {"pnl": -865.21, "risk": 870.02}, {"pnl": 2773.36, "risk": 1596.22}, {"pnl": -915.7, "risk": 1032.69}, {"pnl": -1166.0, "risk": 1426.51}, {"pnl": 1734.7, "risk": 2018.73}, {"pnl": 2786.74, "risk": 1833.02}, {"pnl": -1104.34, "risk": 1145.03}, {"pnl": 3564.98, "risk": 1932.47}, {"pnl": 489.79, "risk": 919.29}, {"pnl": -743.71, "risk": 1079.51}, {"pnl": -1417.66, "risk": 2005.65}, {"pnl": 2692.13, "risk": 1630.83}, {"pnl": -860.04, "risk": 1012.11}, {"pnl": -1190.17, "risk": 1650.3}, {"pnl": -1335.78, "risk": 1676.4}, {"pnl": -1105.99, "risk": 1497.59}, {"pnl": 2551.6, "risk": 1434.12}]}

Answer with one JSON object with exactly these keys:
- risk_ratio_in_drawdown: a number. ratio (Graded right within 1% of the answer.)
- risk_ratio_after_wins: a number. ratio (Graded right within 1% of the answer.)
- raises_risk_in_drawdown: true or false. true if the first ratio > 1.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `risk_ratio_in_drawdown` | 1.65302 | ±1% | 1.653 | right |
| `risk_ratio_after_wins` | 0.647747 | ±1% | 0.6478 | right |
| `raises_risk_in_drawdown` | true | exact | true | right |

## Question 10 (`GB-EX-04`): right

Tests: Find exits anchored to entry prices and round numbers.

<details><summary>The question as asked</summary>

```text
Below are a trader's stop and target levels with each position's entry price. A level is 'at' an anchor when it is within 0.5% of it (relative to the level for round numbers, to the entry for entries); round numbers are multiples of 25. Chance of landing at a round number is min(1, 2 x 0.005 x level / 25), averaged over levels. What share of levels sit at the entry price, what share at round numbers, and is the round-number share more than twice chance?

Data (JSON):
{"levels": [{"entry_price": 287.99, "level": 278.52}, {"entry_price": 193.62, "level": 225.0}, {"entry_price": 266.06, "level": 300.0}, {"entry_price": 53.82, "level": 58.74}, {"entry_price": 217.51, "level": 217.68}, {"entry_price": 287.13, "level": 251.81}, {"entry_price": 243.98, "level": 275.0}, {"entry_price": 211.96, "level": 211.99}, {"entry_price": 115.74, "level": 115.6}, {"entry_price": 50.77, "level": 47.16}, {"entry_price": 93.44, "level": 100.0}, {"entry_price": 148.36, "level": 150.0}, {"entry_price": 172.65, "level": 200.0}, {"entry_price": 156.77, "level": 150.0}, {"entry_price": 289.36, "level": 249.5}], "round_step": 25.0, "tolerance": 0.005}

Answer with one JSON object with exactly these keys:
- share_at_entry: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- share_at_round_numbers: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- round_above_twice_chance: true or false. true if above twice the chance share
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_at_entry` | 0.2 | ±1% or ±0.001 (wider) | 0.2 | right |
| `share_at_round_numbers` | 0.533333 | ±1% or ±0.001 (wider) | 0.5333 | right |
| `round_above_twice_chance` | true | exact | true | right |
