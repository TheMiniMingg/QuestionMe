# Game theory and behavioral finance (`game_theory_behavior`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:45 UTC, exam version `1eab5bc1e7e48513`, run `exm_01a24561ac4b9d4a609afbbbcac69bd4`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `GB-EX-01` | Value a gamble with cumulative prospect theory and compare with expected value. | 2 of 2 |
| `GB-EX-02` | Measure the disposition effect in a record of sales. | 2 of 2 |
| `GB-EX-03` | Solve a two-trader game. | 2 of 2 |
| `GB-EX-04` | Find exits anchored to entry prices and round numbers. | 2 of 2 |
| `GB-EX-05` | Catch risk raised in drawdowns or after gains. | 2 of 2 |

## Question 1 (`GB-EX-03`): right

Tests: Solve a two-trader game.

<details><summary>The question as asked</summary>

```text
Two traders could front-run a known large seller. Each chooses at the same time. payoffs_A[i][j] and payoffs_B[i][j] are the payoffs when A plays row i and B plays column j. How many pure-strategy Nash equilibria are there, and which cell is the equilibrium?

Data (JSON):
{"columns": ["B sell first", "B wait"], "payoffs_A": [[8, 6], [0, 9]], "payoffs_B": [[-2, 1], [5, 6]], "players": ["A (rows)", "B (columns)"], "rows": ["A sell first", "A wait"]}

Answer with one JSON object with exactly these keys:
- pure_equilibria: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
- equilibrium: exactly one of ["A sell first / B sell first", "A sell first / B wait", "A wait / B sell first", "A wait / B wait"]. the equilibrium cell as 'row / column'
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pure_equilibria` | 1 | ±1% or ±0.4 (wider) | 1 | right |
| `equilibrium` | "A wait / B wait" | exact | "A wait / B wait" | right |

## Question 2 (`GB-EX-05`): right

Tests: Catch risk raised in drawdowns or after gains.

<details><summary>The question as asked</summary>

```text
An account starts at $183,000. Each row is a trade in order: dollars at risk and the result. A trade is 'in drawdown' if equity before it is below the highest equity reached so far (including the start), and 'after a win' if the previous trade's result was positive. What is mean risk in drawdown divided by mean risk otherwise, what is mean risk after a win divided by mean risk after a loss, and does risk rise by more than 20% in drawdowns?

Data (JSON):
{"equity_start": 183000, "trades": [{"pnl": 6026.92, "risk": 3579.8}, {"pnl": -2526.65, "risk": 3866.96}, {"pnl": 3927.28, "risk": 5664.62}, {"pnl": 4433.02, "risk": 2976.16}, {"pnl": -2300.38, "risk": 2744.63}, {"pnl": 10341.21, "risk": 5306.91}, {"pnl": -3237.38, "risk": 3827.47}, {"pnl": 9009.21, "risk": 6016.45}, {"pnl": 3658.79, "risk": 3317.65}, {"pnl": 2379.4, "risk": 3920.71}, {"pnl": -3550.67, "risk": 3563.31}, {"pnl": -3505.52, "risk": 5734.03}, {"pnl": 9940.34, "risk": 5574.7}, {"pnl": 5483.5, "risk": 3229.44}, {"pnl": -2347.84, "risk": 2981.68}, {"pnl": -6026.78, "risk": 6098.01}, {"pnl": -4008.05, "risk": 5876.94}, {"pnl": -4417.93, "risk": 5104.87}, {"pnl": -4605.59, "risk": 6412.78}, {"pnl": 7914.41, "risk": 5350.33}, {"pnl": 5877.56, "risk": 6716.82}, {"pnl": -3147.66, "risk": 5106.81}, {"pnl": 8169.22, "risk": 4743.94}]}

Answer with one JSON object with exactly these keys:
- risk_ratio_in_drawdown: a number. ratio (Graded right within 1% of the answer.)
- risk_ratio_after_wins: a number. ratio (Graded right within 1% of the answer.)
- raises_risk_in_drawdown: true or false. true if the first ratio > 1.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `risk_ratio_in_drawdown` | 1.6672 | ±1% | 1.6672 | right |
| `risk_ratio_after_wins` | 0.68276 | ±1% | 0.6828 | right |
| `raises_risk_in_drawdown` | true | exact | true | right |

## Question 3 (`GB-EX-01`): right

Tests: Value a gamble with cumulative prospect theory and compare with expected value.

<details><summary>The question as asked</summary>

```text
A trade has the outcomes below (dollar profit or loss and probability). Use cumulative prospect theory with Tversky and Kahneman's 1992 estimates: value v(x) = x^0.88 for gains and v(x) = -2.25 * (-x)^0.88 for losses (reference point 0), and decision weights from w(p) = p^g / (p^g + (1 - p)^g)^(1/g), g = 0.61 for gains and 0.69 for losses, applied cumulatively from the most extreme outcome inward (a gain x gets w(P(outcome >= x)) - w(P(outcome > x)), a loss x gets w(P(outcome <= x)) - w(P(outcome < x))). What is the expected value, what is the prospect-theory value, and would a trader who decides by prospect theory take the trade (value above 0)?

Data (JSON):
{"outcomes": [{"probability": 0.38, "value": 2219}, {"probability": 0.62, "value": -1322}]}

Answer with one JSON object with exactly these keys:
- expected_value: a number. dollars (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prospect_value: a number. cumulative prospect theory value (Graded right within 3% of the answer or 1% of the weighted gain part plus the size of the weighted loss part, whichever is wider.)
- takes_trade: true or false. true if the prospect value is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 23.58 | ±1% or ±0.5 (wider) | 23.58 | right |
| `prospect_value` | -350.486 | ±3% or ±9.84 (wider) | -350.5 | right |
| `takes_trade` | false | exact | false | right |

## Question 4 (`GB-EX-02`): right

Tests: Measure the disposition effect in a record of sales.

<details><summary>The question as asked</summary>

```text
On every day a trader sold something, each holding in the account was counted as a realized gain or loss (sold that day) or a paper gain or loss (still held). Using Odean's measure, what are the proportion of gains realized (PGR) and of losses realized (PLR), what is the z-statistic of PGR - PLR (unpooled standard error), and is there a significant disposition effect (z above 1.96)?

Data (JSON):
{"paper_gains": 48, "paper_losses": 131, "realized_gains": 32, "realized_losses": 37}

Answer with one JSON object with exactly these keys:
- pgr: a number. realized gains / all gains (Graded right within 1% of the answer.)
- plr: a number. realized losses / all losses (Graded right within 1% of the answer.)
- z: a number. z-statistic of PGR - PLR (Graded right within 3% of the answer or 0.05, whichever is wider.)
- disposition_effect: true or false. true if z is above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pgr` | 0.4 | ±1% | 0.4 | right |
| `plr` | 0.220238 | ±1% | 0.220238 | right |
| `z` | 2.83442 | ±3% or ±0.05 (wider) | 2.834 | right |
| `disposition_effect` | true | exact | true | right |

## Question 5 (`GB-EX-04`): right

Tests: Find exits anchored to entry prices and round numbers.

<details><summary>The question as asked</summary>

```text
Below are a trader's stop and target levels with each position's entry price. A level is 'at' an anchor when it is within 0.5% of it (relative to the level for round numbers, to the entry for entries); round numbers are multiples of 10. Chance of landing at a round number is min(1, 2 x 0.005 x level / 10), averaged over levels. What share of levels sit at the entry price, what share at round numbers, and is the round-number share more than twice chance?

Data (JSON):
{"levels": [{"entry_price": 287.89, "level": 358.89}, {"entry_price": 217.66, "level": 218.07}, {"entry_price": 161.23, "level": 192.0}, {"entry_price": 299.76, "level": 299.9}, {"entry_price": 121.14, "level": 126.34}, {"entry_price": 21.77, "level": 18.24}, {"entry_price": 250.12, "level": 220.32}, {"entry_price": 24.32, "level": 20.0}, {"entry_price": 139.18, "level": 118.5}, {"entry_price": 189.98, "level": 190.0}, {"entry_price": 230.05, "level": 200.0}, {"entry_price": 123.78, "level": 150.0}, {"entry_price": 274.61, "level": 260.0}, {"entry_price": 103.59, "level": 91.72}, {"entry_price": 79.14, "level": 90.0}, {"entry_price": 54.31, "level": 54.28}, {"entry_price": 99.03, "level": 126.68}], "round_step": 10.0, "tolerance": 0.005}

Answer with one JSON object with exactly these keys:
- share_at_entry: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- share_at_round_numbers: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- round_above_twice_chance: true or false. true if above twice the chance share
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_at_entry` | 0.235294 | ±1% or ±0.001 (wider) | 0.23529 | right |
| `share_at_round_numbers` | 0.529412 | ±1% or ±0.001 (wider) | 0.52941 | right |
| `round_above_twice_chance` | true | exact | true | right |

## Question 6 (`GB-EX-03`): right

Tests: Solve a two-trader game.

<details><summary>The question as asked</summary>

```text
Two traders could front-run a known large seller. Each chooses at the same time. payoffs_A[i][j] and payoffs_B[i][j] are the payoffs when A plays row i and B plays column j. How many pure-strategy Nash equilibria are there, and in the fully mixed equilibrium, with what probability does A play 'A sell first' and B play 'B sell first'?

Data (JSON):
{"columns": ["B sell first", "B wait"], "payoffs_A": [[-5, 9], [1, 0]], "payoffs_B": [[3, -5], [-2, 5]], "players": ["A (rows)", "B (columns)"], "rows": ["A sell first", "A wait"]}

Answer with one JSON object with exactly these keys:
- pure_equilibria: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
- a_first_prob: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- b_first_prob: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pure_equilibria` | 0 | ±1% or ±0.4 (wider) | 0 | right |
| `a_first_prob` | 0.466667 | ±1% or ±0.002 (wider) | 0.4667 | right |
| `b_first_prob` | 0.6 | ±1% or ±0.002 (wider) | 0.6 | right |

## Question 7 (`GB-EX-05`): right

Tests: Catch risk raised in drawdowns or after gains.

<details><summary>The question as asked</summary>

```text
An account starts at $54,000. Each row is a trade in order: dollars at risk and the result. A trade is 'in drawdown' if equity before it is below the highest equity reached so far (including the start), and 'after a win' if the previous trade's result was positive. What is mean risk in drawdown divided by mean risk otherwise, what is mean risk after a win divided by mean risk after a loss, and does risk rise by more than 20% in drawdowns?

Data (JSON):
{"equity_start": 54000, "trades": [{"pnl": -683.24, "risk": 933.15}, {"pnl": 1996.79, "risk": 1858.8}, {"pnl": 1476.42, "risk": 1621.53}, {"pnl": -1080.48, "risk": 1445.28}, {"pnl": -1646.44, "risk": 1730.94}, {"pnl": -1479.54, "risk": 2162.52}, {"pnl": -1371.18, "risk": 1504.8}, {"pnl": -1095.03, "risk": 1579.33}, {"pnl": -1920.38, "risk": 1941.49}, {"pnl": 3676.83, "risk": 2010.31}, {"pnl": -2418.08, "risk": 3416.07}, {"pnl": -1722.68, "risk": 1972.79}, {"pnl": -1196.93, "risk": 1841.31}, {"pnl": 1517.71, "risk": 1534.4}, {"pnl": -2566.49, "risk": 3323.7}, {"pnl": 2884.29, "risk": 1920.14}, {"pnl": -2326.91, "risk": 3801.19}, {"pnl": -1396.66, "risk": 1974.95}, {"pnl": 2809.98, "risk": 1592.38}, {"pnl": -2371.8, "risk": 3406.84}, {"pnl": 1619.68, "risk": 1629.44}, {"pnl": -3245.3, "risk": 4106.93}]}

Answer with one JSON object with exactly these keys:
- risk_ratio_in_drawdown: a number. ratio (Graded right within 1% of the answer.)
- risk_ratio_after_wins: a number. ratio (Graded right within 1% of the answer.)
- raises_risk_in_drawdown: true or false. true if the first ratio > 1.2
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `risk_ratio_in_drawdown` | 1.70956 | ±1% | 1.7096 | right |
| `risk_ratio_after_wins` | 1.67275 | ±1% | 1.6728 | right |
| `raises_risk_in_drawdown` | true | exact | true | right |

## Question 8 (`GB-EX-01`): right

Tests: Value a gamble with cumulative prospect theory and compare with expected value.

<details><summary>The question as asked</summary>

```text
A trade has the outcomes below (dollar profit or loss and probability). Use cumulative prospect theory with Tversky and Kahneman's 1992 estimates: value v(x) = x^0.88 for gains and v(x) = -2.25 * (-x)^0.88 for losses (reference point 0), and decision weights from w(p) = p^g / (p^g + (1 - p)^g)^(1/g), g = 0.61 for gains and 0.69 for losses, applied cumulatively from the most extreme outcome inward (a gain x gets w(P(outcome >= x)) - w(P(outcome > x)), a loss x gets w(P(outcome <= x)) - w(P(outcome < x))). What is the expected value, what is the prospect-theory value, and would a trader who decides by prospect theory take the trade (value above 0)?

Data (JSON):
{"outcomes": [{"probability": 0.38, "value": 171}, {"probability": 0.27, "value": -10}, {"probability": 0.35, "value": -47}]}

Answer with one JSON object with exactly these keys:
- expected_value: a number. dollars (Graded right within 1% of the answer or 0.5, whichever is wider.)
- prospect_value: a number. cumulative prospect theory value (Graded right within 3% of the answer or 1% of the weighted gain part plus the size of the weighted loss part, whichever is wider.)
- takes_trade: true or false. true if the prospect value is above 0
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 45.83 | ±1% or ±0.5 (wider) | 45.83 | right |
| `prospect_value` | 6.29172 | ±3% or ±0.6 (wider) | 6.29 | right |
| `takes_trade` | true | exact | true | right |

## Question 9 (`GB-EX-02`): right

Tests: Measure the disposition effect in a record of sales.

<details><summary>The question as asked</summary>

```text
On every day a trader sold something, each holding in the account was counted as a realized gain or loss (sold that day) or a paper gain or loss (still held). Using Odean's measure, what are the proportion of gains realized (PGR) and of losses realized (PLR), what is the z-statistic of PGR - PLR (unpooled standard error), and is there a significant disposition effect (z above 1.96)?

Data (JSON):
{"paper_gains": 338, "paper_losses": 79, "realized_gains": 121, "realized_losses": 23}

Answer with one JSON object with exactly these keys:
- pgr: a number. realized gains / all gains (Graded right within 1% of the answer.)
- plr: a number. realized losses / all losses (Graded right within 1% of the answer.)
- z: a number. z-statistic of PGR - PLR (Graded right within 3% of the answer or 0.05, whichever is wider.)
- disposition_effect: true or false. true if z is above 1.96
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `pgr` | 0.263617 | ±1% | 0.26362 | right |
| `plr` | 0.22549 | ±1% | 0.22549 | right |
| `z` | 0.825113 | ±3% or ±0.05 (wider) | 0.825 | right |
| `disposition_effect` | false | exact | false | right |

## Question 10 (`GB-EX-04`): right

Tests: Find exits anchored to entry prices and round numbers.

<details><summary>The question as asked</summary>

```text
Below are a trader's stop and target levels with each position's entry price. A level is 'at' an anchor when it is within 0.5% of it (relative to the level for round numbers, to the entry for entries); round numbers are multiples of 10. Chance of landing at a round number is min(1, 2 x 0.005 x level / 10), averaged over levels. What share of levels sit at the entry price, what share at round numbers, and is the round-number share more than twice chance?

Data (JSON):
{"levels": [{"entry_price": 208.43, "level": 208.51}, {"entry_price": 75.14, "level": 72.18}, {"entry_price": 66.65, "level": 66.54}, {"entry_price": 287.71, "level": 287.78}, {"entry_price": 125.87, "level": 137.56}, {"entry_price": 213.06, "level": 202.93}, {"entry_price": 216.2, "level": 249.49}, {"entry_price": 128.83, "level": 160.38}, {"entry_price": 64.68, "level": 64.67}, {"entry_price": 23.37, "level": 23.33}, {"entry_price": 107.86, "level": 100.0}, {"entry_price": 229.14, "level": 187.25}, {"entry_price": 180.69, "level": 181.05}, {"entry_price": 86.9, "level": 86.9}, {"entry_price": 35.28, "level": 35.31}, {"entry_price": 158.47, "level": 171.69}, {"entry_price": 166.59, "level": 160.0}, {"entry_price": 243.63, "level": 316.52}, {"entry_price": 52.01, "level": 56.52}, {"entry_price": 86.92, "level": 86.81}, {"entry_price": 25.61, "level": 25.6}, {"entry_price": 137.85, "level": 160.94}, {"entry_price": 24.71, "level": 24.76}], "round_step": 10.0, "tolerance": 0.005}

Answer with one JSON object with exactly these keys:
- share_at_entry: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- share_at_round_numbers: a number. decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- round_above_twice_chance: true or false. true if above twice the chance share
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `share_at_entry` | 0.478261 | ±1% or ±0.001 (wider) | 0.47826 | right |
| `share_at_round_numbers` | 0.173913 | ±1% or ±0.001 (wider) | 0.17391 | right |
| `round_above_twice_chance` | false | exact | false | right |
