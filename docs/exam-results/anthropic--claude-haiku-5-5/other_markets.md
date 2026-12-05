# Other markets (`other_markets`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:16 UTC, exam version `54db4b09c5362f2b`, run `exm_01a24546c4be3a9492d09368001c17ba`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OM-EX-01` | Remove the bookmaker's margin before reading odds as probabilities. | 2 of 2 |
| `OM-EX-02` | Price a parlay against its fair odds. | 2 of 2 |
| `OM-EX-03` | Compare a prediction-market position with cash. | 2 of 2 |
| `OM-EX-04` | Find where a leveraged perpetual is liquidated. | 2 of 2 |
| `OM-EX-05` | Add up perpetual funding. | 2 of 2 |

## Question 1 (`OM-EX-01`): right

Tests: Remove the bookmaker's margin before reading odds as probabilities.

<details><summary>The question as asked</summary>

```text
A bookmaker prices every outcome of a market at the decimal odds below. A note says the market gives the first outcome a 65.8% chance. What is the overround (sum of implied probabilities minus one), and what is the first outcome's probability once the margin is removed by scaling the implied probabilities to sum to one?

Data (JSON):
{"format": "decimal", "odds": [1.52, 2.27]}

Answer with one JSON object with exactly these keys:
- overround: a number. decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- fair_probability_first: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `overround` | 0.0984234 | ±2% or ±0.001 (wider) | 0.0984 | right |
| `fair_probability_first` | 0.598945 | ±0.5% | 0.5989 | right |

## Question 2 (`OM-EX-03`): right

Tests: Compare a prediction-market position with cash.

<details><summary>The question as asked</summary>

```text
A contract that pays 1 if an event happens costs 0.56. You put the chance at 64%. The venue keeps 0% of any profit, and the event resolves in 94 days. Cash earns 3.9% a year. What probability breaks even after the fee, what is the expected return annualised over the days to resolution ((1 + expected return) ^ (365 / days) - 1), and does it beat cash?

Data (JSON):
{"cash_rate": 0.039, "days_to_resolution": 94, "fee_on_profit": 0.0, "price": 0.56, "probability": 0.64}

Answer with one JSON object with exactly these keys:
- breakeven_probability: a number. decimal (Graded right within 0.5% of the answer.)
- annualized_return: a number. decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- beats_cash: true or false. true if above the cash rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `breakeven_probability` | 0.56 | ±0.5% | 0.56 | right |
| `annualized_return` | 0.679506 | ±2% or ±0.002 (wider) | 0.6795 | right |
| `beats_cash` | true | exact | true | right |

## Question 3 (`OM-EX-02`): right

Tests: Price a parlay against its fair odds.

<details><summary>The question as asked</summary>

```text
A parlay combines the legs below (offered decimal odds, and each leg's probability with the margin removed). The book offers 3.86 for the parlay. Treating the legs as independent, what are the fair parlay odds, and what is the expected value per unit staked at the offered price?

Data (JSON):
{"legs": [{"decimal_odds": 2.31, "fair_probability": 0.414}, {"decimal_odds": 1.7, "fair_probability": 0.569}], "offered_decimal_odds": 3.86}

Answer with one JSON object with exactly these keys:
- fair_odds: a number. decimal odds (Graded right within 0.5% of the answer.)
- expected_value: a number. per unit staked, decimal (negative = loss) (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fair_odds` | 4.24509 | ±0.5% | 4.2451 | right |
| `expected_value` | -0.0907152 | ±1% or ±0.002 (wider) | -0.0907 | right |

## Question 4 (`OM-EX-05`): right

Tests: Add up perpetual funding.

<details><summary>The question as asked</summary>

```text
A long perpetual position of 324,539 notional is held through the funding rates below (3 funding intervals a day; positive means longs pay shorts). How much funding did the position pay (positive) or receive (negative), and what is the mean rate annualised (mean x intervals a day x 365, as paid by longs)?

Data (JSON):
{"funding_rates": [0.000354, 1.7e-05, -0.0001, 0.000271, 0.000473, 0.000261, 0.000183, 8.7e-05, 0.000411, 9.2e-05, 0.000197, 0.000301, -0.000202, 0.000251, 1.9e-05, -0.000159, 4e-05, 0.000273, 8.6e-05, 9e-06, -1.3e-05, 0.00024, -1.8e-05, 0.000256, 8.6e-05, 0.000356, -4.2e-05], "intervals_per_day": 3, "notional": 324539.0, "side": "long"}

Answer with one JSON object with exactly these keys:
- funding_paid: a number. currency units (Graded right within 1% of the answer or 0.5, whichever is wider.)
- annualized_rate: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_paid` | 1210.21 | ±1% or ±0.5 (wider) | 1210.21 | right |
| `annualized_rate` | 0.151232 | ±1% or ±0.002 (wider) | 0.151232 | right |

## Question 5 (`OM-EX-04`): right

Tests: Find where a leveraged perpetual is liquidated.

<details><summary>The question as asked</summary>

```text
A short perpetual futures position opens at 56916.16 with 2x leverage on isolated margin (initial margin = entry value / leverage). It is liquidated when its margin (initial margin plus unrealised profit or loss) falls to the maintenance margin, 1.0% of the position's value at the liquidation price (fees and funding aside). A note says it survives any move smaller than 50.0%. Daily volatility is 4.2%. What is the liquidation price, its distance from entry (liquidation / entry - 1), and the chance of touching it within 28 days, using 2 x N(-|ln(liquidation / entry)| / (daily volatility x sqrt(days)))?

Data (JSON):
{"daily_volatility": 0.042, "entry": 56916.16, "horizon_days": 28, "leverage": 2, "maintenance_margin_rate": 0.01, "side": "short"}

Answer with one JSON object with exactly these keys:
- liquidation_price: a number. price (Graded right within 0.2% of the answer.)
- distance: a number. decimal (Graded right within 1% of the answer.)
- touch_probability: a number. decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `liquidation_price` | 84529 | ±0.2% | 84528.9 | right |
| `distance` | 0.485149 | ±1% | 0.48515 | right |
| `touch_probability` | 0.0751334 | ±2% or ±0.003 (wider) | 0.0752 | right |

## Question 6 (`OM-EX-01`): right

Tests: Remove the bookmaker's margin before reading odds as probabilities.

<details><summary>The question as asked</summary>

```text
A bookmaker prices every outcome of a market at the american odds below. A note says the market gives the first outcome a 42.6% chance. What is the overround (sum of implied probabilities minus one), and what is the first outcome's probability once the margin is removed by scaling the implied probabilities to sum to one?

Data (JSON):
{"format": "american", "odds": [135, -150]}

Answer with one JSON object with exactly these keys:
- overround: a number. decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- fair_probability_first: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `overround` | 0.0255319 | ±2% or ±0.001 (wider) | 0.0255 | right |
| `fair_probability_first` | 0.414938 | ±0.5% | 0.4149 | right |

## Question 7 (`OM-EX-03`): right

Tests: Compare a prediction-market position with cash.

<details><summary>The question as asked</summary>

```text
A contract that pays 1 if an event happens costs 0.24. You put the chance at 26%. The venue keeps 2% of any profit, and the event resolves in 386 days. Cash earns 4.8% a year. What probability breaks even after the fee, what is the expected return annualised over the days to resolution ((1 + expected return) ^ (365 / days) - 1), and does it beat cash?

Data (JSON):
{"cash_rate": 0.048, "days_to_resolution": 386, "fee_on_profit": 0.02, "price": 0.24, "probability": 0.26}

Answer with one JSON object with exactly these keys:
- breakeven_probability: a number. decimal (Graded right within 0.5% of the answer.)
- annualized_return: a number. decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- beats_cash: true or false. true if above the cash rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `breakeven_probability` | 0.243704 | ±0.5% | 0.2437 | right |
| `annualized_return` | 0.0631164 | ±2% or ±0.002 (wider) | 0.0631 | right |
| `beats_cash` | true | exact | true | right |

## Question 8 (`OM-EX-02`): right

Tests: Price a parlay against its fair odds.

<details><summary>The question as asked</summary>

```text
A parlay combines the legs below (offered decimal odds, and each leg's probability with the margin removed). The book offers 3.86 for the parlay. Treating the legs as independent, what are the fair parlay odds, and what is the expected value per unit staked at the offered price?

Data (JSON):
{"legs": [{"decimal_odds": 1.52, "fair_probability": 0.627}, {"decimal_odds": 2.84, "fair_probability": 0.335}], "offered_decimal_odds": 3.86}

Answer with one JSON object with exactly these keys:
- fair_odds: a number. decimal odds (Graded right within 0.5% of the answer.)
- expected_value: a number. per unit staked, decimal (negative = loss) (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fair_odds` | 4.76088 | ±0.5% | 4.7609 | right |
| `expected_value` | -0.189226 | ±1% or ±0.002 (wider) | -0.1892 | right |

## Question 9 (`OM-EX-05`): right

Tests: Add up perpetual funding.

<details><summary>The question as asked</summary>

```text
A short perpetual position of 27,081 notional is held through the funding rates below (24 funding intervals a day; positive means longs pay shorts). How much funding did the position pay (positive) or receive (negative), and what is the mean rate annualised (mean x intervals a day x 365, as paid by longs)?

Data (JSON):
{"funding_rates": [-1.4e-05, 9e-05, 5.4e-05, 6e-06, -0.000148, 7.4e-05, 3.9e-05, -3.5e-05, -2.5e-05, -0.000141, -4.2e-05, 3.7e-05, -4.3e-05, -2.3e-05, 5.8e-05, 2.6e-05, -0.000295, 1.8e-05, -9.2e-05, 4.9e-05, -6.2e-05, -7.3e-05], "intervals_per_day": 24, "notional": 27081.0, "side": "short"}

Answer with one JSON object with exactly these keys:
- funding_paid: a number. currency units (Graded right within 1% of the answer or 0.5, whichever is wider.)
- annualized_rate: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_paid` | 14.6779 | ±1% or ±0.5 (wider) | 14.6779 | right |
| `annualized_rate` | -0.215815 | ±1% or ±0.002 (wider) | -0.215814 | right |

## Question 10 (`OM-EX-04`): right

Tests: Find where a leveraged perpetual is liquidated.

<details><summary>The question as asked</summary>

```text
A long perpetual futures position opens at 80523.79 with 10x leverage on isolated margin (initial margin = entry value / leverage). It is liquidated when its margin (initial margin plus unrealised profit or loss) falls to the maintenance margin, 0.4% of the position's value at the liquidation price (fees and funding aside). A note says it survives any move smaller than 10.0%. Daily volatility is 5.3%. What is the liquidation price, its distance from entry (liquidation / entry - 1), and the chance of touching it within 14 days, using 2 x N(-|ln(liquidation / entry)| / (daily volatility x sqrt(days)))?

Data (JSON):
{"daily_volatility": 0.053, "entry": 80523.79, "horizon_days": 14, "leverage": 10, "maintenance_margin_rate": 0.004, "side": "long"}

Answer with one JSON object with exactly these keys:
- liquidation_price: a number. price (Graded right within 0.2% of the answer.)
- distance: a number. decimal (Graded right within 1% of the answer.)
- touch_probability: a number. decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `liquidation_price` | 72762.5 | ±0.2% | 72762.5 | right |
| `distance` | -0.0963855 | ±1% | -0.0964 | right |
| `touch_probability` | 0.60929 | ±2% or ±0.003 (wider) | 0.609 | right |
