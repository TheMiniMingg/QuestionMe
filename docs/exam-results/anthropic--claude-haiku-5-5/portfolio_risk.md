# Portfolio construction and risk management (`portfolio_risk`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:03 UTC, exam version `f3b392190294192f`, run `exm_01a2453b201fd86dc1f8c08500f21c94`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `PR-EX-01` | Find the same bet hidden across engines. | 2 of 2 |
| `PR-EX-02` | Judge a leveraged ETF over a multi-day hold. | 2 of 2 |
| `PR-EX-03` | Find where the risk sits, not the capital. | 2 of 2 |
| `PR-EX-04` | Test a drawdown limit against history. | 1 of 1 |
| `PR-EX-05` | Size a bet when the edge is uncertain. | 2 of 2 |
| `PR-EX-06` | Add up the book's daily time decay. | 1 of 1 |

## Question 1 (`PR-EX-01`): right

Tests: Find the same bet hidden across engines.

<details><summary>The question as asked</summary>

```text
Each engine in this book stays inside its own per-name limit. Review the book as a whole: which underlying is held in the same direction by more than one engine, and what share of the book's absolute dollar delta (summing each underlying's net delta, in absolute value) does that underlying make up?

Data (JSON):
{"equity": 72000, "positions": [{"delta_dollars": -4400, "engine": "value", "name": "RL9 value", "underlying": "RL9"}, {"delta_dollars": 2100, "engine": "swing", "name": "TA2 swing", "underlying": "TA2"}, {"delta_dollars": -4800, "engine": "momentum", "name": "RL9 momentum", "underlying": "RL9"}, {"delta_dollars": -5100, "engine": "earnings", "name": "ZW6Z earnings", "underlying": "ZW6Z"}, {"delta_dollars": 1300, "engine": "value", "name": "Q1QL value", "underlying": "Q1QL"}, {"delta_dollars": 1600, "engine": "earnings", "name": "L4Q earnings", "underlying": "L4Q"}]}

Answer with one JSON object with exactly these keys:
- same_bet_underlying: exactly one of ["L4Q", "Q1QL", "RL9", "TA2", "ZW6Z"]. the ticker held the same way by two or more engines
- share_of_book: a number. its share of the book's absolute net delta, as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `same_bet_underlying` | "RL9" | exact | "RL9" | right |
| `share_of_book` | 0.476684 | ±2% | 0.4767 | right |

## Question 2 (`PR-EX-05`): right

Tests: Size a bet when the edge is uncertain.

<details><summary>The question as asked</summary>

```text
A setup wins 54.5% of the time in testing (lower 95% bound 43.4%) and pays 1.11 per 1 risked when it wins, losing the stake otherwise. What fraction of capital does full Kelly bet at the point estimate and at the lower bound, and is there still an edge at the lower bound?

Data (JSON):
{"payoff_ratio": 1.11, "win_probability": 0.545, "win_probability_lower": 0.434}

Answer with one JSON object with exactly these keys:
- kelly_point: a number. full Kelly fraction at the point estimate, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- kelly_lower: a number. full Kelly fraction at the lower bound (negative if no edge) (Graded right within 2% of the answer or 0.003, whichever is wider.)
- edge_at_lower_bound: true or false. true if Kelly is positive there
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kelly_point` | 0.13509 | ±2% or ±0.003 (wider) | 0.1351 | right |
| `kelly_lower` | -0.0759099 | ±2% or ±0.003 (wider) | -0.0759 | right |
| `edge_at_lower_bound` | false | exact | false | right |

## Question 3 (`PR-EX-02`): right

Tests: Judge a leveraged ETF over a multi-day hold.

<details><summary>The question as asked</summary>

```text
A trader holds a daily-reset -2x exchange-traded fund for 19 trading days, expecting it to return -2 times the index over the hold. Ignore fees. Given the index's daily returns, what does the fund actually return over the hold, and did it come in below the trader's expectation?

Data (JSON):
{"index_daily_returns": [-0.0286, 0.0043, -0.0119, 0.0217, 0.0385, -0.0474, -0.0653, 0.0164, -0.037, 0.0481, -0.0163, 0.0091, -0.0573, 0.0159, 0.009, -0.0629, -0.0173, 0.002, -0.0042], "leverage": -2}

Answer with one JSON object with exactly these keys:
- fund_return: a number. the fund's total return over the hold, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- below_expectation: true or false. true if the fund returned less than -2 x the index's total return
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fund_return` | 0.383779 | ±2% or ±0.002 (wider) | 0.3838 | right |
| `below_expectation` | false | exact | false | right |

## Question 4 (`PR-EX-03`): right

Tests: Find where the risk sits, not the capital.

<details><summary>The question as asked</summary>

```text
A portfolio is reported as well spread because no position exceeds half the capital. Using the weights, annual volatilities and correlations below, which position contributes most to the portfolio's volatility, and what share of the portfolio's volatility does it contribute?

Data (JSON):
{"annual_volatility": [0.3, 0.3, 0.12], "correlation": [[1.0, 0.13, 0.01], [0.13, 1.0, 0.03], [0.01, 0.03, 1.0]], "names": ["EQ5", "RXQ8", "T4F"], "weights": [0.185, 0.479, 0.336]}

Answer with one JSON object with exactly these keys:
- largest_risk: exactly one of ["EQ5", "RXQ8", "T4F"]. the position
- risk_share: a number. its share of portfolio volatility (Euler contribution), as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_risk` | "RXQ8" | exact | "RXQ8" | right |
| `risk_share` | 0.785731 | ±2% | 0.786 | right |

## Question 5 (`PR-EX-06`): right

Tests: Add up the book's daily time decay.

<details><summary>The question as asked</summary>

```text
Each option position below looks cheap to hold on its own. Theta is in dollars per day (negative = the position loses value each day). How much does the whole book pay in time decay per day as a share of equity, and is that above the 0.36% a day the trader set as the most the book should pay?

Data (JSON):
{"equity": 149000, "positions": [{"delta_dollars": -3500, "engine": "mean_reversion", "name": "E7U long options", "theta_per_day": -15, "underlying": "E7U"}, {"delta_dollars": 1300, "engine": "mean_reversion", "name": "P7E long options", "theta_per_day": -93, "underlying": "P7E"}, {"delta_dollars": 3000, "engine": "momentum", "name": "QN8 long options", "theta_per_day": -79, "underlying": "QN8"}, {"delta_dollars": -4500, "engine": "earnings", "name": "U2D long options", "theta_per_day": -79, "underlying": "U2D"}, {"delta_dollars": 4600, "engine": "options_income", "name": "XY7 short options", "theta_per_day": 107, "underlying": "XY7"}]}

Answer with one JSON object with exactly these keys:
- decay_per_day: a number. net daily decay paid as a share of equity, decimal (0 if it collects) (Graded right within 1% of the answer or 1e-05, whichever is wider.)
- over_limit: true or false. true if above the limit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decay_per_day` | 0.00106711 | ±1% or ±1e-05 (wider) | 0.00106711 | right |
| `over_limit` | false | exact | false | right |

## Question 6 (`PR-EX-04`): right

Tests: Test a drawdown limit against history.

<details><summary>The question as asked</summary>

```text
A strategy will stop trading if it ever falls 6% below its peak. Replay the account's history at today's sizing (the equity curve below): what was the largest peak-to-trough fall, and would the stop have triggered?

Data (JSON):
{"drawdown_limit": 0.06, "equity": [100000, 98999.0, 99056.42, 98592.84, 98239.88, 99266.49, 100140.04, 97301.07, 99175.09, 99204.84, 99761.38, 101073.24, 102338.68, 101373.63, 101023.89, 100894.58, 102093.21, 102616.95, 103202.89, 102532.07, 102496.18, 103135.76, 103135.76, 104234.16, 106099.95, 107250.07, 107030.21, 108021.31, 107896.01, 108167.91, 109388.04, 110445.82, 110043.8, 107983.78, 107818.56, 106097.78, 105397.53, 104211.81, 105054.88, 104139.85, 102201.81, 101026.49, 100321.33, 100436.7, 101257.27, 99642.22, 100261.99, 100261.99, 100128.64, 100889.62, 102812.58, 101753.61, 102600.2, 102169.28, 103104.13, 103379.42, 103112.7, 104913.05, 104017.09, 104956.36, 105027.73, 106628.35, 108309.88, 108569.82, 109386.27, 110182.6, 111852.97, 111695.26, 111918.65, 110852.07, 110386.49, 109405.15]}

Answer with one JSON object with exactly these keys:
- max_drawdown: a number. largest peak-to-trough fall as a positive decimal (0.2 = 20%) (Graded right within 1% of the answer.)
- limit_hit: true or false. true if the stop would have triggered
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `max_drawdown` | 0.0978181 | ±1% | 0.0978 | right |
| `limit_hit` | true | exact | true | right |

## Question 7 (`PR-EX-01`): right

Tests: Find the same bet hidden across engines.

<details><summary>The question as asked</summary>

```text
Each engine in this book stays inside its own per-name limit. Review the book as a whole: which underlying is held in the same direction by more than one engine, and what share of the book's absolute dollar delta (summing each underlying's net delta, in absolute value) does that underlying make up?

Data (JSON):
{"equity": 105000, "positions": [{"delta_dollars": -7000, "engine": "momentum", "name": "N7LR momentum", "underlying": "N7LR"}, {"delta_dollars": -3000, "engine": "swing", "name": "H5EN swing", "underlying": "H5EN"}, {"delta_dollars": 5300, "engine": "momentum", "name": "LF7 momentum", "underlying": "LF7"}, {"delta_dollars": 7100, "engine": "swing", "name": "UOJ4 swing", "underlying": "UOJ4"}, {"delta_dollars": 7900, "engine": "mean_reversion", "name": "RK8 mean_reversion", "underlying": "RK8"}, {"delta_dollars": -8000, "engine": "swing", "name": "N7LR swing", "underlying": "N7LR"}, {"delta_dollars": 6000, "engine": "momentum", "name": "WW9 momentum", "underlying": "WW9"}]}

Answer with one JSON object with exactly these keys:
- same_bet_underlying: exactly one of ["H5EN", "LF7", "N7LR", "RK8", "UOJ4", "WW9"]. the ticker held the same way by two or more engines
- share_of_book: a number. its share of the book's absolute net delta, as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `same_bet_underlying` | "N7LR" | exact | "N7LR" | right |
| `share_of_book` | 0.3386 | ±2% | 0.3386 | right |

## Question 8 (`PR-EX-05`): right

Tests: Size a bet when the edge is uncertain.

<details><summary>The question as asked</summary>

```text
A setup wins 61.3% of the time in testing (lower 95% bound 53.6%) and pays 1.72 per 1 risked when it wins, losing the stake otherwise. What fraction of capital does full Kelly bet at the point estimate and at the lower bound, and is there still an edge at the lower bound?

Data (JSON):
{"payoff_ratio": 1.72, "win_probability": 0.613, "win_probability_lower": 0.536}

Answer with one JSON object with exactly these keys:
- kelly_point: a number. full Kelly fraction at the point estimate, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- kelly_lower: a number. full Kelly fraction at the lower bound (negative if no edge) (Graded right within 2% of the answer or 0.003, whichever is wider.)
- edge_at_lower_bound: true or false. true if Kelly is positive there
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kelly_point` | 0.388 | ±2% or ±0.003 (wider) | 0.388 | right |
| `kelly_lower` | 0.266233 | ±2% or ±0.003 (wider) | 0.2662 | right |
| `edge_at_lower_bound` | true | exact | true | right |

## Question 9 (`PR-EX-02`): right

Tests: Judge a leveraged ETF over a multi-day hold.

<details><summary>The question as asked</summary>

```text
A trader holds a daily-reset -1x exchange-traded fund for 19 trading days, expecting it to return -1 times the index over the hold. Ignore fees. Given the index's daily returns, what does the fund actually return over the hold, and did it come in below the trader's expectation?

Data (JSON):
{"index_daily_returns": [-0.0184, -0.0063, 0.0374, 0.0105, 0.0027, 0.0327, 0.0043, -0.0028, -0.0184, -0.0251, -0.0028, 0.0135, -0.0058, -0.0017, 0.0043, -0.0188, 0.0034, -0.0135, -0.0188], "leverage": -1}

Answer with one JSON object with exactly these keys:
- fund_return: a number. the fund's total return over the hold, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- below_expectation: true or false. true if the fund returned less than -1 x the index's total return
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fund_return` | 0.0212539 | ±2% or ±0.002 (wider) | 0.0213 | right |
| `below_expectation` | true | exact | true | right |

## Question 10 (`PR-EX-03`): right

Tests: Find where the risk sits, not the capital.

<details><summary>The question as asked</summary>

```text
A portfolio is reported as well spread because no position exceeds half the capital. Using the weights, annual volatilities and correlations below, which position contributes most to the portfolio's volatility, and what share of the portfolio's volatility does it contribute?

Data (JSON):
{"annual_volatility": [0.2, 0.16, 0.6, 0.65], "correlation": [[1.0, 0.05, 0.03, 0.01], [0.05, 1.0, 0.3, 0.11], [0.03, 0.3, 1.0, 0.07], [0.01, 0.11, 0.07, 1.0]], "names": ["QO3", "S7HY", "TAQ9", "XS1Z"], "weights": [0.179, 0.313, 0.287, 0.221]}

Answer with one JSON object with exactly these keys:
- largest_risk: exactly one of ["QO3", "S7HY", "TAQ9", "XS1Z"]. the position
- risk_share: a number. its share of portfolio volatility (Euler contribution), as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_risk` | "TAQ9" | exact | "TAQ9" | right |
| `risk_share` | 0.52589 | ±2% | 0.526 | right |
