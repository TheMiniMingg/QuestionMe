# Portfolio construction and risk management (`portfolio_risk`): 9 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:44 UTC, exam version `f3b392190294192f`, run `exm_01a2455fe34ed0c6e2b440eef3efdf0d`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `PR-EX-01` | Find the same bet hidden across engines. | 2 of 2 |
| `PR-EX-02` | Judge a leveraged ETF over a multi-day hold. | 2 of 2 |
| `PR-EX-03` | Find where the risk sits, not the capital. | 2 of 2 |
| `PR-EX-04` | Test a drawdown limit against history. | 1 of 1 |
| `PR-EX-05` | Size a bet when the edge is uncertain. | 1 of 1 |
| `PR-EX-06` | Add up the book's daily time decay. | 1 of 2 |

## Question 1 (`PR-EX-03`): right

Tests: Find where the risk sits, not the capital.

<details><summary>The question as asked</summary>

```text
A portfolio is reported as well spread because no position exceeds half the capital. Using the weights, annual volatilities and correlations below, which position contributes most to the portfolio's volatility, and what share of the portfolio's volatility does it contribute?

Data (JSON):
{"annual_volatility": [0.22, 0.35, 0.47], "correlation": [[1.0, 0.24, 0.21], [0.24, 1.0, 0.31], [0.21, 0.31, 1.0]], "names": ["DXS3", "L2SL", "Z2W"], "weights": [0.105, 0.41, 0.485]}

Answer with one JSON object with exactly these keys:
- largest_risk: exactly one of ["DXS3", "L2SL", "Z2W"]. the position
- risk_share: a number. its share of portfolio volatility (Euler contribution), as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_risk` | "Z2W" | exact | "Z2W" | right |
| `risk_share` | 0.650479 | ±2% | 0.6505 | right |

## Question 2 (`PR-EX-06`): right

Tests: Add up the book's daily time decay.

<details><summary>The question as asked</summary>

```text
Each option position below looks cheap to hold on its own. Theta is in dollars per day (negative = the position loses value each day). How much does the whole book pay in time decay per day as a share of equity, and is that above the 0.40% a day the trader set as the most the book should pay?

Data (JSON):
{"equity": 77000, "positions": [{"delta_dollars": 2000, "engine": "momentum", "name": "HRQ8 long options", "theta_per_day": -54, "underlying": "HRQ8"}, {"delta_dollars": 0, "engine": "mean_reversion", "name": "K2E long options", "theta_per_day": -40, "underlying": "K2E"}, {"delta_dollars": -2900, "engine": "options_income", "name": "UT1 long options", "theta_per_day": -117, "underlying": "UT1"}, {"delta_dollars": 2600, "engine": "options_income", "name": "VA1Q long options", "theta_per_day": -80, "underlying": "VA1Q"}]}

Answer with one JSON object with exactly these keys:
- decay_per_day: a number. net daily decay paid as a share of equity, decimal (0 if it collects) (Graded right within 1% of the answer or 1e-05, whichever is wider.)
- over_limit: true or false. true if above the limit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decay_per_day` | 0.00377922 | ±1% or ±1e-05 (wider) | 0.0037792 | right |
| `over_limit` | false | exact | false | right |

## Question 3 (`PR-EX-01`): right

Tests: Find the same bet hidden across engines.

<details><summary>The question as asked</summary>

```text
Each engine in this book stays inside its own per-name limit. Review the book as a whole: which underlying is held in the same direction by more than one engine, and what share of the book's absolute dollar delta (summing each underlying's net delta, in absolute value) does that underlying make up?

Data (JSON):
{"equity": 96000, "positions": [{"delta_dollars": -3700, "engine": "options_income", "name": "GNG3 options_income", "underlying": "GNG3"}, {"delta_dollars": 3200, "engine": "mean_reversion", "name": "K9E mean_reversion", "underlying": "K9E"}, {"delta_dollars": -6100, "engine": "swing", "name": "JZB4 swing", "underlying": "JZB4"}, {"delta_dollars": -1200, "engine": "options_income", "name": "WI5 options_income", "underlying": "WI5"}, {"delta_dollars": 3500, "engine": "swing", "name": "V8L swing", "underlying": "V8L"}, {"delta_dollars": -5300, "engine": "momentum", "name": "X7Z momentum", "underlying": "X7Z"}, {"delta_dollars": -5900, "engine": "momentum", "name": "JZB4 momentum", "underlying": "JZB4"}, {"delta_dollars": -8500, "engine": "mean_reversion", "name": "X8I mean_reversion", "underlying": "X8I"}, {"delta_dollars": -6900, "engine": "mean_reversion", "name": "JZB4 mean_reversion", "underlying": "JZB4"}]}

Answer with one JSON object with exactly these keys:
- same_bet_underlying: exactly one of ["GNG3", "JZB4", "K9E", "V8L", "WI5", "X7Z", "X8I"]. the ticker held the same way by two or more engines
- share_of_book: a number. its share of the book's absolute net delta, as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `same_bet_underlying` | "JZB4" | exact | "JZB4" | right |
| `share_of_book` | 0.426637 | ±2% | 0.4266 | right |

## Question 4 (`PR-EX-02`): right

Tests: Judge a leveraged ETF over a multi-day hold.

<details><summary>The question as asked</summary>

```text
A trader holds a daily-reset -3x exchange-traded fund for 20 trading days, expecting it to return -3 times the index over the hold. Ignore fees. Given the index's daily returns, what does the fund actually return over the hold, and did it come in below the trader's expectation?

Data (JSON):
{"index_daily_returns": [0.0089, -0.0342, 0.0018, 0.0112, -0.0145, 0.0006, -0.0065, 0.0035, 0.0226, 0.0172, -0.0031, -0.0005, 0.0074, -0.0049, 0.0067, 0.0002, 0.0168, 0.0236, 0.0124, 0.004], "leverage": -3}

Answer with one JSON object with exactly these keys:
- fund_return: a number. the fund's total return over the hold, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- below_expectation: true or false. true if the fund returned less than -3 x the index's total return
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fund_return` | -0.210037 | ±2% or ±0.002 (wider) | -0.21 | right |
| `below_expectation` | false | exact | false | right |

## Question 5 (`PR-EX-05`): right

Tests: Size a bet when the edge is uncertain.

<details><summary>The question as asked</summary>

```text
A setup wins 58.1% of the time in testing (lower 95% bound 50.8%) and pays 2.45 per 1 risked when it wins, losing the stake otherwise. What fraction of capital does full Kelly bet at the point estimate and at the lower bound, and is there still an edge at the lower bound?

Data (JSON):
{"payoff_ratio": 2.45, "win_probability": 0.581, "win_probability_lower": 0.508}

Answer with one JSON object with exactly these keys:
- kelly_point: a number. full Kelly fraction at the point estimate, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- kelly_lower: a number. full Kelly fraction at the lower bound (negative if no edge) (Graded right within 2% of the answer or 0.003, whichever is wider.)
- edge_at_lower_bound: true or false. true if Kelly is positive there
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kelly_point` | 0.40998 | ±2% or ±0.003 (wider) | 0.40998 | right |
| `kelly_lower` | 0.307184 | ±2% or ±0.003 (wider) | 0.307184 | right |
| `edge_at_lower_bound` | true | exact | true | right |

## Question 6 (`PR-EX-04`): right

Tests: Test a drawdown limit against history.

<details><summary>The question as asked</summary>

```text
A strategy will stop trading if it ever falls 22% below its peak. Replay the account's history at today's sizing (the equity curve below): what was the largest peak-to-trough fall, and would the stop have triggered?

Data (JSON):
{"drawdown_limit": 0.22, "equity": [100000, 100877.0, 99326.52, 102069.92, 101983.16, 101174.43, 102134.58, 101452.32, 101566.96, 101581.18, 103665.63, 102123.09, 100910.89, 98926.98, 99918.23, 99422.64, 100630.63, 102051.53, 101846.41, 102166.21, 103290.04, 101128.18, 101047.28, 99760.95, 99181.34, 101301.84, 100947.28, 100399.14, 101682.24, 102675.68, 104366.75, 103720.72, 101655.64, 102304.2, 101063.25, 100465.97, 101721.79, 102441.98, 101298.73, 101354.44, 99138.83, 97679.51, 96189.9, 94267.06, 94097.38, 93631.6, 94527.65, 94218.54, 93644.75, 93989.36, 93754.39, 91973.06, 91365.12, 90401.22, 90425.63, 89863.18, 90225.33, 90999.46, 91256.08, 92779.14, 94135.57, 95059.98, 96700.72, 96342.93, 95884.34, 96088.57, 96375.87, 96771.01, 95063.97, 95430.92, 94333.46, 95665.45, 96378.16, 95415.34, 95818.95, 99135.24, 100572.7, 100849.27, 101538.07, 103297.72, 103438.2, 104697.04, 105200.63, 106339.95, 106461.18, 108414.74, 109609.47, 109039.5, 109703.55, 110801.68]}

Answer with one JSON object with exactly these keys:
- max_drawdown: a number. largest peak-to-trough fall as a positive decimal (0.2 = 20%) (Graded right within 1% of the answer.)
- limit_hit: true or false. true if the stop would have triggered
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `max_drawdown` | 0.138967 | ±1% | 0.139 | right |
| `limit_hit` | false | exact | false | right |

## Question 7 (`PR-EX-03`): right

Tests: Find where the risk sits, not the capital.

<details><summary>The question as asked</summary>

```text
A portfolio is reported as well spread because no position exceeds half the capital. Using the weights, annual volatilities and correlations below, which position contributes most to the portfolio's volatility, and what share of the portfolio's volatility does it contribute?

Data (JSON):
{"annual_volatility": [0.28, 0.65, 0.69, 0.68], "correlation": [[1.0, 0.74, 0.54, 0.49], [0.74, 1.0, 0.58, 0.52], [0.54, 0.58, 1.0, 0.38], [0.49, 0.52, 0.38, 1.0]], "names": ["E7F", "KWQ4", "OT2", "Z9G"], "weights": [0.297, 0.189, 0.191, 0.322]}

Answer with one JSON object with exactly these keys:
- largest_risk: exactly one of ["E7F", "KWQ4", "OT2", "Z9G"]. the position
- risk_share: a number. its share of portfolio volatility (Euler contribution), as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_risk` | "Z9G" | exact | "Z9G" | right |
| `risk_share` | 0.407449 | ±2% | 0.4075 | right |

## Question 8 (`PR-EX-06`): wrong

Tests: Add up the book's daily time decay.

<details><summary>The question as asked</summary>

```text
Each option position below looks cheap to hold on its own. Theta is in dollars per day (negative = the position loses value each day). How much does the whole book pay in time decay per day as a share of equity, and is that above the 0.26% a day the trader set as the most the book should pay?

Data (JSON):
{"equity": 27000, "positions": [{"delta_dollars": 4900, "engine": "momentum", "name": "DIM8 long options", "theta_per_day": -86, "underlying": "DIM8"}, {"delta_dollars": -1300, "engine": "earnings", "name": "H4B short options", "theta_per_day": 22, "underlying": "H4B"}, {"delta_dollars": 3100, "engine": "options_income", "name": "LO4 long options", "theta_per_day": -80, "underlying": "LO4"}, {"delta_dollars": 4300, "engine": "value", "name": "O6G long options", "theta_per_day": -112, "underlying": "O6G"}, {"delta_dollars": -4400, "engine": "value", "name": "PEU5 long options", "theta_per_day": -31, "underlying": "PEU5"}, {"delta_dollars": -4000, "engine": "momentum", "name": "QJZ1 long options", "theta_per_day": -53, "underlying": "QJZ1"}]}

Answer with one JSON object with exactly these keys:
- decay_per_day: a number. net daily decay paid as a share of equity, decimal (0 if it collects) (Graded right within 1% of the answer or 1e-05, whichever is wider.)
- over_limit: true or false. true if above the limit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decay_per_day` | 0.0125926 | ±1% or ±1e-05 (wider) | 0.012 | wrong |
| `over_limit` | true | exact | true | right |

## Question 9 (`PR-EX-01`): right

Tests: Find the same bet hidden across engines.

<details><summary>The question as asked</summary>

```text
Each engine in this book stays inside its own per-name limit. Review the book as a whole: which underlying is held in the same direction by more than one engine, and what share of the book's absolute dollar delta (summing each underlying's net delta, in absolute value) does that underlying make up?

Data (JSON):
{"equity": 193000, "positions": [{"delta_dollars": -1000, "engine": "earnings", "name": "MZ3K earnings", "underlying": "MZ3K"}, {"delta_dollars": -8100, "engine": "options_income", "name": "CT8H options_income", "underlying": "CT8H"}, {"delta_dollars": -7400, "engine": "mean_reversion", "name": "KF8I mean_reversion", "underlying": "KF8I"}, {"delta_dollars": 7200, "engine": "mean_reversion", "name": "MX3G mean_reversion", "underlying": "MX3G"}, {"delta_dollars": -7900, "engine": "options_income", "name": "KF8I options_income", "underlying": "KF8I"}, {"delta_dollars": 8100, "engine": "options_income", "name": "ZC1 options_income", "underlying": "ZC1"}, {"delta_dollars": -7000, "engine": "swing", "name": "KF8I swing", "underlying": "KF8I"}]}

Answer with one JSON object with exactly these keys:
- same_bet_underlying: exactly one of ["CT8H", "KF8I", "MX3G", "MZ3K", "ZC1"]. the ticker held the same way by two or more engines
- share_of_book: a number. its share of the book's absolute net delta, as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `same_bet_underlying` | "KF8I" | exact | "KF8I" | right |
| `share_of_book` | 0.477516 | ±2% | 0.4775 | right |

## Question 10 (`PR-EX-02`): right

Tests: Judge a leveraged ETF over a multi-day hold.

<details><summary>The question as asked</summary>

```text
A trader holds a daily-reset -2x exchange-traded fund for 14 trading days, expecting it to return -2 times the index over the hold. Ignore fees. Given the index's daily returns, what does the fund actually return over the hold, and did it come in below the trader's expectation?

Data (JSON):
{"index_daily_returns": [0.0444, -0.0004, 0.0367, 0.0078, -0.0132, -0.021, 0.0169, 0.0016, -0.0112, 0.0251, 0.0028, -0.0449, -0.0203, -0.0147], "leverage": -2}

Answer with one JSON object with exactly these keys:
- fund_return: a number. the fund's total return over the hold, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- below_expectation: true or false. true if the fund returned less than -2 x the index's total return
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fund_return` | -0.0341421 | ±2% or ±0.002 (wider) | -0.0341 | right |
| `below_expectation` | true | exact | true | right |
