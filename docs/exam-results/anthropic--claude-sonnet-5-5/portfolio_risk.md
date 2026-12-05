# Portfolio construction and risk management (`portfolio_risk`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:44 UTC, exam version `f3b392190294192f`, run `exm_01a245607f41b2b5144d442e84d827a6`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `PR-EX-01` | Find the same bet hidden across engines. | 2 of 2 |
| `PR-EX-02` | Judge a leveraged ETF over a multi-day hold. | 2 of 2 |
| `PR-EX-03` | Find where the risk sits, not the capital. | 2 of 2 |
| `PR-EX-04` | Test a drawdown limit against history. | 1 of 1 |
| `PR-EX-05` | Size a bet when the edge is uncertain. | 1 of 1 |
| `PR-EX-06` | Add up the book's daily time decay. | 2 of 2 |

## Question 1 (`PR-EX-03`): right

Tests: Find where the risk sits, not the capital.

<details><summary>The question as asked</summary>

```text
A portfolio is reported as well spread because no position exceeds half the capital. Using the weights, annual volatilities and correlations below, which position contributes most to the portfolio's volatility, and what share of the portfolio's volatility does it contribute?

Data (JSON):
{"annual_volatility": [0.24, 0.15, 0.42, 0.44], "correlation": [[1.0, 0.2, 0.18, 0.18], [0.2, 1.0, 0.11, 0.11], [0.18, 0.11, 1.0, 0.11], [0.18, 0.11, 0.11, 1.0]], "names": ["F3Y", "I7ZA", "JY7", "W3HT"], "weights": [0.148, 0.309, 0.35, 0.193]}

Answer with one JSON object with exactly these keys:
- largest_risk: exactly one of ["F3Y", "I7ZA", "JY7", "W3HT"]. the position
- risk_share: a number. its share of portfolio volatility (Euler contribution), as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_risk` | "JY7" | exact | "JY7" | right |
| `risk_share` | 0.602247 | ±2% | 0.602 | right |

## Question 2 (`PR-EX-06`): right

Tests: Add up the book's daily time decay.

<details><summary>The question as asked</summary>

```text
Each option position below looks cheap to hold on its own. Theta is in dollars per day (negative = the position loses value each day). How much does the whole book pay in time decay per day as a share of equity, and is that above the 0.09% a day the trader set as the most the book should pay?

Data (JSON):
{"equity": 20000, "positions": [{"delta_dollars": 3600, "engine": "value", "name": "D1EX long options", "theta_per_day": -60, "underlying": "D1EX"}, {"delta_dollars": -700, "engine": "earnings", "name": "ED4V long options", "theta_per_day": -106, "underlying": "ED4V"}, {"delta_dollars": 1800, "engine": "swing", "name": "HMS4 short options", "theta_per_day": 52, "underlying": "HMS4"}, {"delta_dollars": -4600, "engine": "earnings", "name": "OF5M long options", "theta_per_day": -100, "underlying": "OF5M"}, {"delta_dollars": 1000, "engine": "options_income", "name": "QQH2 short options", "theta_per_day": 93, "underlying": "QQH2"}]}

Answer with one JSON object with exactly these keys:
- decay_per_day: a number. net daily decay paid as a share of equity, decimal (0 if it collects) (Graded right within 1% of the answer or 1e-05, whichever is wider.)
- over_limit: true or false. true if above the limit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decay_per_day` | 0.00605 | ±1% or ±1e-05 (wider) | 0.00605 | right |
| `over_limit` | true | exact | true | right |

## Question 3 (`PR-EX-01`): right

Tests: Find the same bet hidden across engines.

<details><summary>The question as asked</summary>

```text
Each engine in this book stays inside its own per-name limit. Review the book as a whole: which underlying is held in the same direction by more than one engine, and what share of the book's absolute dollar delta (summing each underlying's net delta, in absolute value) does that underlying make up?

Data (JSON):
{"equity": 191000, "positions": [{"delta_dollars": 4600, "engine": "options_income", "name": "WX9T options_income", "underlying": "WX9T"}, {"delta_dollars": -7800, "engine": "value", "name": "T7Z value", "underlying": "T7Z"}, {"delta_dollars": 7400, "engine": "swing", "name": "AD1A swing", "underlying": "AD1A"}, {"delta_dollars": 7400, "engine": "momentum", "name": "AD1A momentum", "underlying": "AD1A"}, {"delta_dollars": -8900, "engine": "momentum", "name": "B6R momentum", "underlying": "B6R"}, {"delta_dollars": 5200, "engine": "swing", "name": "LV9B swing", "underlying": "LV9B"}]}

Answer with one JSON object with exactly these keys:
- same_bet_underlying: exactly one of ["AD1A", "B6R", "LV9B", "T7Z", "WX9T"]. the ticker held the same way by two or more engines
- share_of_book: a number. its share of the book's absolute net delta, as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `same_bet_underlying` | "AD1A" | exact | "AD1A" | right |
| `share_of_book` | 0.358354 | ±2% | 0.3584 | right |

## Question 4 (`PR-EX-02`): right

Tests: Judge a leveraged ETF over a multi-day hold.

<details><summary>The question as asked</summary>

```text
A trader holds a daily-reset -1x exchange-traded fund for 12 trading days, expecting it to return -1 times the index over the hold. Ignore fees. Given the index's daily returns, what does the fund actually return over the hold, and did it come in below the trader's expectation?

Data (JSON):
{"index_daily_returns": [-0.0354, 0.007, 0.047, 0.01, 0.0085, 0.001, 0.0096, -0.0061, -0.0373, -0.0034, -0.0062, -0.0219], "leverage": -1}

Answer with one JSON object with exactly these keys:
- fund_return: a number. the fund's total return over the hold, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- below_expectation: true or false. true if the fund returned less than -1 x the index's total return
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fund_return` | 0.0246291 | ±2% or ±0.002 (wider) | 0.02463 | right |
| `below_expectation` | true | exact | true | right |

## Question 5 (`PR-EX-04`): right

Tests: Test a drawdown limit against history.

<details><summary>The question as asked</summary>

```text
A strategy will stop trading if it ever falls 19% below its peak. Replay the account's history at today's sizing (the equity curve below): what was the largest peak-to-trough fall, and would the stop have triggered?

Data (JSON):
{"drawdown_limit": 0.19, "equity": [100000, 99595.0, 102003.21, 100657.79, 100695.03, 102378.65, 100636.17, 100554.65, 99694.91, 99354.95, 96988.32, 97183.27, 97054.99, 96739.56, 98963.6, 98094.7, 98735.26, 100343.66, 98141.12, 98514.06, 99304.14, 100255.47, 100662.51, 101610.75, 101592.46, 100587.71, 101761.57, 101923.37, 101369.93, 100991.82, 101168.56, 100333.92, 98490.79, 98982.26, 97338.16, 96480.61, 96687.08, 98360.73, 97536.47, 95911.51, 95343.71, 94083.27, 92547.83, 92823.62, 92636.12, 90577.75, 90834.09, 91046.64, 90614.17, 90483.69, 90986.78, 90479.07, 89500.09, 88496.79, 87925.99, 87494.27, 85695.39, 86561.77, 86907.15, 87505.07, 88109.73, 87689.45, 87399.2, 86639.7, 88252.06, 88484.16, 88944.28, 88976.3, 92169.66, 92987.2, 95403.94, 95429.7, 94860.94, 95772.55, 94312.98, 94461.05, 93875.39, 94244.32, 94052.06, 94638.0, 96591.33, 97765.88, 99460.16, 99905.74, 98623.95, 99900.14, 100456.58, 101579.68, 101805.19, 101397.97, 102814.5, 103957.8, 106789.61, 109200.92, 109398.57, 107684.29, 108637.3, 109785.6, 110663.88, 112257.44, 112342.76, 112384.33, 112797.9, 111881.98, 114661.13, 117501.29, 119161.58, 117034.55, 114505.43, 114989.79, 114022.73]}

Answer with one JSON object with exactly these keys:
- max_drawdown: a number. largest peak-to-trough fall as a positive decimal (0.2 = 20%) (Graded right within 1% of the answer.)
- limit_hit: true or false. true if the stop would have triggered
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `max_drawdown` | 0.162956 | ±1% | 0.16296 | right |
| `limit_hit` | false | exact | false | right |

## Question 6 (`PR-EX-05`): right

Tests: Size a bet when the edge is uncertain.

<details><summary>The question as asked</summary>

```text
A setup wins 63.0% of the time in testing (lower 95% bound 45.8%) and pays 1.24 per 1 risked when it wins, losing the stake otherwise. What fraction of capital does full Kelly bet at the point estimate and at the lower bound, and is there still an edge at the lower bound?

Data (JSON):
{"payoff_ratio": 1.24, "win_probability": 0.63, "win_probability_lower": 0.458}

Answer with one JSON object with exactly these keys:
- kelly_point: a number. full Kelly fraction at the point estimate, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- kelly_lower: a number. full Kelly fraction at the lower bound (negative if no edge) (Graded right within 2% of the answer or 0.003, whichever is wider.)
- edge_at_lower_bound: true or false. true if Kelly is positive there
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kelly_point` | 0.331613 | ±2% or ±0.003 (wider) | 0.3316 | right |
| `kelly_lower` | 0.0209032 | ±2% or ±0.003 (wider) | 0.0209 | right |
| `edge_at_lower_bound` | true | exact | true | right |

## Question 7 (`PR-EX-03`): right

Tests: Find where the risk sits, not the capital.

<details><summary>The question as asked</summary>

```text
A portfolio is reported as well spread because no position exceeds half the capital. Using the weights, annual volatilities and correlations below, which position contributes most to the portfolio's volatility, and what share of the portfolio's volatility does it contribute?

Data (JSON):
{"annual_volatility": [0.42, 0.15, 0.34], "correlation": [[1.0, 0.16, 0.02], [0.16, 1.0, 0.01], [0.02, 0.01, 1.0]], "names": ["HO7W", "J8WU", "LQ6"], "weights": [0.384, 0.356, 0.26]}

Answer with one JSON object with exactly these keys:
- largest_risk: exactly one of ["HO7W", "J8WU", "LQ6"]. the position
- risk_share: a number. its share of portfolio volatility (Euler contribution), as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_risk` | "HO7W" | exact | "HO7W" | right |
| `risk_share` | 0.690168 | ±2% | 0.69 | right |

## Question 8 (`PR-EX-06`): right

Tests: Add up the book's daily time decay.

<details><summary>The question as asked</summary>

```text
Each option position below looks cheap to hold on its own. Theta is in dollars per day (negative = the position loses value each day). How much does the whole book pay in time decay per day as a share of equity, and is that above the 0.32% a day the trader set as the most the book should pay?

Data (JSON):
{"equity": 118000, "positions": [{"delta_dollars": -1400, "engine": "swing", "name": "A4G long options", "theta_per_day": -107, "underlying": "A4G"}, {"delta_dollars": 3700, "engine": "earnings", "name": "B2U long options", "theta_per_day": -64, "underlying": "B2U"}, {"delta_dollars": -3000, "engine": "mean_reversion", "name": "LQO2 long options", "theta_per_day": -23, "underlying": "LQO2"}, {"delta_dollars": -1100, "engine": "earnings", "name": "V3K long options", "theta_per_day": -69, "underlying": "V3K"}]}

Answer with one JSON object with exactly these keys:
- decay_per_day: a number. net daily decay paid as a share of equity, decimal (0 if it collects) (Graded right within 1% of the answer or 1e-05, whichever is wider.)
- over_limit: true or false. true if above the limit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decay_per_day` | 0.00222881 | ±1% or ±1e-05 (wider) | 0.002229 | right |
| `over_limit` | false | exact | false | right |

## Question 9 (`PR-EX-01`): right

Tests: Find the same bet hidden across engines.

<details><summary>The question as asked</summary>

```text
Each engine in this book stays inside its own per-name limit. Review the book as a whole: which underlying is held in the same direction by more than one engine, and what share of the book's absolute dollar delta (summing each underlying's net delta, in absolute value) does that underlying make up?

Data (JSON):
{"equity": 51000, "positions": [{"delta_dollars": 3300, "engine": "options_income", "name": "Y3L options_income", "underlying": "Y3L"}, {"delta_dollars": -6000, "engine": "mean_reversion", "name": "SNQ1 mean_reversion", "underlying": "SNQ1"}, {"delta_dollars": -6000, "engine": "swing", "name": "U6L swing", "underlying": "U6L"}, {"delta_dollars": -1800, "engine": "value", "name": "P2P value", "underlying": "P2P"}, {"delta_dollars": -6300, "engine": "value", "name": "YC7 value", "underlying": "YC7"}, {"delta_dollars": 5100, "engine": "mean_reversion", "name": "YCO5 mean_reversion", "underlying": "YCO5"}, {"delta_dollars": -4700, "engine": "options_income", "name": "YC7 options_income", "underlying": "YC7"}]}

Answer with one JSON object with exactly these keys:
- same_bet_underlying: exactly one of ["P2P", "SNQ1", "U6L", "Y3L", "YC7", "YCO5"]. the ticker held the same way by two or more engines
- share_of_book: a number. its share of the book's absolute net delta, as a decimal (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `same_bet_underlying` | "YC7" | exact | "YC7" | right |
| `share_of_book` | 0.331325 | ±2% | 0.3313 | right |

## Question 10 (`PR-EX-02`): right

Tests: Judge a leveraged ETF over a multi-day hold.

<details><summary>The question as asked</summary>

```text
A trader holds a daily-reset 2x exchange-traded fund for 12 trading days, expecting it to return 2 times the index over the hold. Ignore fees. Given the index's daily returns, what does the fund actually return over the hold, and did it come in below the trader's expectation?

Data (JSON):
{"index_daily_returns": [-0.0247, -0.0065, -0.0239, -0.0107, 0.0209, -0.0152, 0.0178, -0.0254, -0.0114, -0.032, 0.0004, -0.011], "leverage": 2}

Answer with one JSON object with exactly these keys:
- fund_return: a number. the fund's total return over the hold, as a decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- below_expectation: true or false. true if the fund returned less than 2 x the index's total return
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fund_return` | -0.222822 | ±2% or ±0.002 (wider) | -0.2228 | right |
| `below_expectation` | false | exact | false | right |
