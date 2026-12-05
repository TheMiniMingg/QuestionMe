# Other markets (`other_markets`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:55 UTC, exam version `54db4b09c5362f2b`, run `exm_01a2456aa6d3a06092a271651b9ffca1`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OM-EX-01` | Remove the bookmaker's margin before reading odds as probabilities. | 2 of 2 |
| `OM-EX-02` | Price a parlay against its fair odds. | 2 of 2 |
| `OM-EX-03` | Compare a prediction-market position with cash. | 2 of 2 |
| `OM-EX-04` | Find where a leveraged perpetual is liquidated. | 2 of 2 |
| `OM-EX-05` | Add up perpetual funding. | 2 of 2 |

## Question 1 (`OM-EX-03`): right

Tests: Compare a prediction-market position with cash.

<details><summary>The question as asked</summary>

```text
A contract that pays 1 if an event happens costs 0.78. You put the chance at 84%. The venue keeps 7% of any profit, and the event resolves in 238 days. Cash earns 4.9% a year. What probability breaks even after the fee, what is the expected return annualised over the days to resolution ((1 + expected return) ^ (365 / days) - 1), and does it beat cash?

Data (JSON):
{"cash_rate": 0.049, "days_to_resolution": 238, "fee_on_profit": 0.07, "price": 0.78, "probability": 0.84}

Answer with one JSON object with exactly these keys:
- breakeven_probability: a number. decimal (Graded right within 0.5% of the answer.)
- annualized_return: a number. decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- beats_cash: true or false. true if above the cash rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `breakeven_probability` | 0.7922 | ±0.5% | 0.7922 | right |
| `annualized_return` | 0.0940119 | ±2% or ±0.002 (wider) | 0.094 | right |
| `beats_cash` | true | exact | true | right |

## Question 2 (`OM-EX-05`): right

Tests: Add up perpetual funding.

<details><summary>The question as asked</summary>

```text
A short perpetual position of 305,706 notional is held through the funding rates below (3 funding intervals a day; positive means longs pay shorts). How much funding did the position pay (positive) or receive (negative), and what is the mean rate annualised (mean x intervals a day x 365, as paid by longs)?

Data (JSON):
{"funding_rates": [0.000874, -0.000166, 0.000829, 0.000285, -4.4e-05, 0.000245, 0.000133, 0.00064, 0.000503, 0.000647, 0.000219, 0.000508, 0.00074, 0.000772, 0.001236, 0.000285, 0.000973], "intervals_per_day": 3, "notional": 305706.0, "side": "short"}

Answer with one JSON object with exactly these keys:
- funding_paid: a number. currency units (Graded right within 1% of the answer or 0.5, whichever is wider.)
- annualized_rate: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_paid` | -2653.22 | ±1% or ±0.5 (wider) | -2653.22 | right |
| `annualized_rate` | 0.55903 | ±1% or ±0.002 (wider) | 0.55903 | right |

## Question 3 (`OM-EX-01`): right

Tests: Remove the bookmaker's margin before reading odds as probabilities.

<details><summary>The question as asked</summary>

```text
A bookmaker prices every outcome of a market at the american odds below. A note says the market gives the first outcome a 12.7% chance. What is the overround (sum of implied probabilities minus one), and what is the first outcome's probability once the margin is removed by scaling the implied probabilities to sum to one?

Data (JSON):
{"format": "american", "odds": [685, -140, 195]}

Answer with one JSON object with exactly these keys:
- overround: a number. decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- fair_probability_first: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `overround` | 0.0497049 | ±2% or ±0.001 (wider) | 0.0497 | right |
| `fair_probability_first` | 0.121357 | ±0.5% | 0.12136 | right |

## Question 4 (`OM-EX-02`): right

Tests: Price a parlay against its fair odds.

<details><summary>The question as asked</summary>

```text
A parlay combines the legs below (offered decimal odds, and each leg's probability with the margin removed). The book offers 81.76 for the parlay. Treating the legs as independent, what are the fair parlay odds, and what is the expected value per unit staked at the offered price?

Data (JSON):
{"legs": [{"decimal_odds": 2.86, "fair_probability": 0.336}, {"decimal_odds": 2.49, "fair_probability": 0.387}, {"decimal_odds": 3.1, "fair_probability": 0.307}, {"decimal_odds": 2.24, "fair_probability": 0.424}, {"decimal_odds": 1.78, "fair_probability": 0.535}], "offered_decimal_odds": 81.76}

Answer with one JSON object with exactly these keys:
- fair_odds: a number. decimal odds (Graded right within 0.5% of the answer.)
- expected_value: a number. per unit staked, decimal (negative = loss) (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fair_odds` | 110.431 | ±0.5% | 110.431 | right |
| `expected_value` | -0.259629 | ±1% or ±0.002 (wider) | -0.25963 | right |

## Question 5 (`OM-EX-04`): right

Tests: Find where a leveraged perpetual is liquidated.

<details><summary>The question as asked</summary>

```text
A long perpetual futures position opens at 6333.23 with 2x leverage on isolated margin (initial margin = entry value / leverage). It is liquidated when its margin (initial margin plus unrealised profit or loss) falls to the maintenance margin, 0.5% of the position's value at the liquidation price (fees and funding aside). A note says it survives any move smaller than 50.0%. Daily volatility is 3.8%. What is the liquidation price, its distance from entry (liquidation / entry - 1), and the chance of touching it within 25 days, using 2 x N(-|ln(liquidation / entry)| / (daily volatility x sqrt(days)))?

Data (JSON):
{"daily_volatility": 0.038, "entry": 6333.23, "horizon_days": 25, "leverage": 2, "maintenance_margin_rate": 0.005, "side": "long"}

Answer with one JSON object with exactly these keys:
- liquidation_price: a number. price (Graded right within 0.2% of the answer.)
- distance: a number. decimal (Graded right within 1% of the answer.)
- touch_probability: a number. decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `liquidation_price` | 3182.53 | ±0.2% | 3182.53 | right |
| `distance` | -0.497487 | ±1% | -0.497487 | right |
| `touch_probability` | 0.000292604 | ±2% or ±0.003 (wider) | 0.000292 | right |

## Question 6 (`OM-EX-03`): right

Tests: Compare a prediction-market position with cash.

<details><summary>The question as asked</summary>

```text
A contract that pays 1 if an event happens costs 0.83. You put the chance at 87%. The venue keeps 5% of any profit, and the event resolves in 131 days. Cash earns 3.2% a year. What probability breaks even after the fee, what is the expected return annualised over the days to resolution ((1 + expected return) ^ (365 / days) - 1), and does it beat cash?

Data (JSON):
{"cash_rate": 0.032, "days_to_resolution": 131, "fee_on_profit": 0.05, "price": 0.83, "probability": 0.87}

Answer with one JSON object with exactly these keys:
- breakeven_probability: a number. decimal (Graded right within 0.5% of the answer.)
- annualized_return: a number. decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- beats_cash: true or false. true if above the cash rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `breakeven_probability` | 0.837115 | ±0.5% | 0.8371 | right |
| `annualized_return` | 0.113333 | ±2% or ±0.002 (wider) | 0.1133 | right |
| `beats_cash` | true | exact | true | right |

## Question 7 (`OM-EX-05`): right

Tests: Add up perpetual funding.

<details><summary>The question as asked</summary>

```text
A long perpetual position of 447,238 notional is held through the funding rates below (3 funding intervals a day; positive means longs pay shorts). How much funding did the position pay (positive) or receive (negative), and what is the mean rate annualised (mean x intervals a day x 365, as paid by longs)?

Data (JSON):
{"funding_rates": [0.000325, 0.000171, -3e-05, -7e-05, 0.000192, 0.00013, 5.3e-05, 5.8e-05, 0.000224, -1.7e-05, -0.000235, 0.000466, 0.000142, 0.000219, 0.000176, 0.000111, 0.000296, -0.000183, 4.6e-05, 0.000176, 5.6e-05, -1e-06, 0.000218], "intervals_per_day": 3, "notional": 447238.0, "side": "long"}

Answer with one JSON object with exactly these keys:
- funding_paid: a number. currency units (Graded right within 1% of the answer or 0.5, whichever is wider.)
- annualized_rate: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_paid` | 1128.38 | ±1% or ±0.5 (wider) | 1128.38 | right |
| `annualized_rate` | 0.120117 | ±1% or ±0.002 (wider) | 0.120117 | right |

## Question 8 (`OM-EX-01`): right

Tests: Remove the bookmaker's margin before reading odds as probabilities.

<details><summary>The question as asked</summary>

```text
A bookmaker prices every outcome of a market at the american odds below. A note says the market gives the first outcome a 47.6% chance. What is the overround (sum of implied probabilities minus one), and what is the first outcome's probability once the margin is removed by scaling the implied probabilities to sum to one?

Data (JSON):
{"format": "american", "odds": [110, -155]}

Answer with one JSON object with exactly these keys:
- overround: a number. decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- fair_probability_first: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `overround` | 0.0840336 | ±2% or ±0.001 (wider) | 0.084034 | right |
| `fair_probability_first` | 0.439276 | ±0.5% | 0.43928 | right |

## Question 9 (`OM-EX-02`): right

Tests: Price a parlay against its fair odds.

<details><summary>The question as asked</summary>

```text
A parlay combines the legs below (offered decimal odds, and each leg's probability with the margin removed). The book offers 13.76 for the parlay. Treating the legs as independent, what are the fair parlay odds, and what is the expected value per unit staked at the offered price?

Data (JSON):
{"legs": [{"decimal_odds": 2.89, "fair_probability": 0.334}, {"decimal_odds": 1.69, "fair_probability": 0.57}, {"decimal_odds": 3.2, "fair_probability": 0.303}], "offered_decimal_odds": 13.76}

Answer with one JSON object with exactly these keys:
- fair_odds: a number. decimal odds (Graded right within 0.5% of the answer.)
- expected_value: a number. per unit staked, decimal (negative = loss) (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fair_odds` | 17.3355 | ±0.5% | 17.3355 | right |
| `expected_value` | -0.206252 | ±1% or ±0.002 (wider) | -0.2063 | right |

## Question 10 (`OM-EX-04`): right

Tests: Find where a leveraged perpetual is liquidated.

<details><summary>The question as asked</summary>

```text
A long perpetual futures position opens at 23805.69 with 5x leverage on isolated margin (initial margin = entry value / leverage). It is liquidated when its margin (initial margin plus unrealised profit or loss) falls to the maintenance margin, 0.4% of the position's value at the liquidation price (fees and funding aside). A note says it survives any move smaller than 20.0%. Daily volatility is 5.7%. What is the liquidation price, its distance from entry (liquidation / entry - 1), and the chance of touching it within 1 days, using 2 x N(-|ln(liquidation / entry)| / (daily volatility x sqrt(days)))?

Data (JSON):
{"daily_volatility": 0.057, "entry": 23805.69, "horizon_days": 1, "leverage": 5, "maintenance_margin_rate": 0.004, "side": "long"}

Answer with one JSON object with exactly these keys:
- liquidation_price: a number. price (Graded right within 0.2% of the answer.)
- distance: a number. decimal (Graded right within 1% of the answer.)
- touch_probability: a number. decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `liquidation_price` | 19121 | ±0.2% | 19121 | right |
| `distance` | -0.196787 | ±1% | -0.196787 | right |
| `touch_probability` | 0.000120807 | ±2% or ±0.003 (wider) | 0.000121 | right |
