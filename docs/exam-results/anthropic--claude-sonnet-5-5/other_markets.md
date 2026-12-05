# Other markets (`other_markets`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:56 UTC, exam version `54db4b09c5362f2b`, run `exm_01a2456af715d563483b305c5f024a2b`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OM-EX-01` | Remove the bookmaker's margin before reading odds as probabilities. | 2 of 2 |
| `OM-EX-02` | Price a parlay against its fair odds. | 2 of 2 |
| `OM-EX-03` | Compare a prediction-market position with cash. | 2 of 2 |
| `OM-EX-04` | Find where a leveraged perpetual is liquidated. | 2 of 2 |
| `OM-EX-05` | Add up perpetual funding. | 2 of 2 |

## Question 1 (`OM-EX-02`): right

Tests: Price a parlay against its fair odds.

<details><summary>The question as asked</summary>

```text
A parlay combines the legs below (offered decimal odds, and each leg's probability with the margin removed). The book offers 17.26 for the parlay. Treating the legs as independent, what are the fair parlay odds, and what is the expected value per unit staked at the offered price?

Data (JSON):
{"legs": [{"decimal_odds": 2.22, "fair_probability": 0.431}, {"decimal_odds": 1.68, "fair_probability": 0.568}, {"decimal_odds": 1.81, "fair_probability": 0.522}, {"decimal_odds": 1.81, "fair_probability": 0.527}, {"decimal_odds": 1.64, "fair_probability": 0.589}], "offered_decimal_odds": 17.26}

Answer with one JSON object with exactly these keys:
- fair_odds: a number. decimal odds (Graded right within 0.5% of the answer.)
- expected_value: a number. per unit staked, decimal (negative = loss) (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fair_odds` | 25.2103 | ±0.5% | 25.21 | right |
| `expected_value` | -0.315359 | ±1% or ±0.002 (wider) | -0.3154 | right |

## Question 2 (`OM-EX-03`): right

Tests: Compare a prediction-market position with cash.

<details><summary>The question as asked</summary>

```text
A contract that pays 1 if an event happens costs 0.73. You put the chance at 75%. The venue keeps 5% of any profit, and the event resolves in 55 days. Cash earns 4.4% a year. What probability breaks even after the fee, what is the expected return annualised over the days to resolution ((1 + expected return) ^ (365 / days) - 1), and does it beat cash?

Data (JSON):
{"cash_rate": 0.044, "days_to_resolution": 55, "fee_on_profit": 0.05, "price": 0.73, "probability": 0.75}

Answer with one JSON object with exactly these keys:
- breakeven_probability: a number. decimal (Graded right within 0.5% of the answer.)
- annualized_return: a number. decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- beats_cash: true or false. true if above the cash rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `breakeven_probability` | 0.73999 | ±0.5% | 0.73999 | right |
| `annualized_return` | 0.0932675 | ±2% or ±0.002 (wider) | 0.09327 | right |
| `beats_cash` | true | exact | true | right |

## Question 3 (`OM-EX-01`): right

Tests: Remove the bookmaker's margin before reading odds as probabilities.

<details><summary>The question as asked</summary>

```text
A bookmaker prices every outcome of a market at the american odds below. A note says the market gives the first outcome a 42.6% chance. What is the overround (sum of implied probabilities minus one), and what is the first outcome's probability once the margin is removed by scaling the implied probabilities to sum to one?

Data (JSON):
{"format": "american", "odds": [135, -175]}

Answer with one JSON object with exactly these keys:
- overround: a number. decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- fair_probability_first: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `overround` | 0.0618956 | ±2% or ±0.001 (wider) | 0.061896 | right |
| `fair_probability_first` | 0.400729 | ±0.5% | 0.40073 | right |

## Question 4 (`OM-EX-04`): right

Tests: Find where a leveraged perpetual is liquidated.

<details><summary>The question as asked</summary>

```text
A long perpetual futures position opens at 14741.0 with 25x leverage on isolated margin (initial margin = entry value / leverage). It is liquidated when its margin (initial margin plus unrealised profit or loss) falls to the maintenance margin, 1.0% of the position's value at the liquidation price (fees and funding aside). A note says it survives any move smaller than 4.0%. Daily volatility is 5.1%. What is the liquidation price, its distance from entry (liquidation / entry - 1), and the chance of touching it within 10 days, using 2 x N(-|ln(liquidation / entry)| / (daily volatility x sqrt(days)))?

Data (JSON):
{"daily_volatility": 0.051, "entry": 14741.0, "horizon_days": 10, "leverage": 25, "maintenance_margin_rate": 0.01, "side": "long"}

Answer with one JSON object with exactly these keys:
- liquidation_price: a number. price (Graded right within 0.2% of the answer.)
- distance: a number. decimal (Graded right within 1% of the answer.)
- touch_probability: a number. decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `liquidation_price` | 14294.3 | ±0.2% | 14294.3 | right |
| `distance` | -0.030303 | ±1% | -0.030303 | right |
| `touch_probability` | 0.848681 | ±2% or ±0.003 (wider) | 0.8487 | right |

## Question 5 (`OM-EX-05`): right

Tests: Add up perpetual funding.

<details><summary>The question as asked</summary>

```text
A long perpetual position of 80,331 notional is held through the funding rates below (24 funding intervals a day; positive means longs pay shorts). How much funding did the position pay (positive) or receive (negative), and what is the mean rate annualised (mean x intervals a day x 365, as paid by longs)?

Data (JSON):
{"funding_rates": [2.5e-05, -0.000141, 3.4e-05, -0.000133, 4.4e-05, 6.4e-05, 9e-05, 8.2e-05, -0.000112, 2.1e-05, 2e-06, 1.9e-05, 2.6e-05, -1.5e-05, 8.5e-05, -0.000152, -1e-06, -0.000155, -0.000125, 5e-05, -4.8e-05, 4.1e-05, -3.9e-05], "intervals_per_day": 24, "notional": 80331.0, "side": "long"}

Answer with one JSON object with exactly these keys:
- funding_paid: a number. currency units (Graded right within 1% of the answer or 0.5, whichever is wider.)
- annualized_rate: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_paid` | -27.1519 | ±1% or ±0.5 (wider) | -27.15 | right |
| `annualized_rate` | -0.128734 | ±1% or ±0.002 (wider) | -0.1287 | right |

## Question 6 (`OM-EX-02`): right

Tests: Price a parlay against its fair odds.

<details><summary>The question as asked</summary>

```text
A parlay combines the legs below (offered decimal odds, and each leg's probability with the margin removed). The book offers 15.81 for the parlay. Treating the legs as independent, what are the fair parlay odds, and what is the expected value per unit staked at the offered price?

Data (JSON):
{"legs": [{"decimal_odds": 1.92, "fair_probability": 0.502}, {"decimal_odds": 1.38, "fair_probability": 0.687}, {"decimal_odds": 2.0, "fair_probability": 0.483}, {"decimal_odds": 1.47, "fair_probability": 0.644}, {"decimal_odds": 2.28, "fair_probability": 0.422}], "offered_decimal_odds": 15.81}

Answer with one JSON object with exactly these keys:
- fair_odds: a number. decimal odds (Graded right within 0.5% of the answer.)
- expected_value: a number. per unit staked, decimal (negative = loss) (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `fair_odds` | 22.0899 | ±0.5% | 22.09 | right |
| `expected_value` | -0.284289 | ±1% or ±0.002 (wider) | -0.2843 | right |

## Question 7 (`OM-EX-03`): right

Tests: Compare a prediction-market position with cash.

<details><summary>The question as asked</summary>

```text
A contract that pays 1 if an event happens costs 0.33. You put the chance at 33%. The venue keeps 5% of any profit, and the event resolves in 377 days. Cash earns 4.8% a year. What probability breaks even after the fee, what is the expected return annualised over the days to resolution ((1 + expected return) ^ (365 / days) - 1), and does it beat cash?

Data (JSON):
{"cash_rate": 0.048, "days_to_resolution": 377, "fee_on_profit": 0.05, "price": 0.33, "probability": 0.33}

Answer with one JSON object with exactly these keys:
- breakeven_probability: a number. decimal (Graded right within 0.5% of the answer.)
- annualized_return: a number. decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- beats_cash: true or false. true if above the cash rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `breakeven_probability` | 0.341438 | ±0.5% | 0.34144 | right |
| `annualized_return` | -0.0324512 | ±2% or ±0.002 (wider) | -0.03245 | right |
| `beats_cash` | false | exact | false | right |

## Question 8 (`OM-EX-01`): right

Tests: Remove the bookmaker's margin before reading odds as probabilities.

<details><summary>The question as asked</summary>

```text
A bookmaker prices every outcome of a market at the decimal odds below. A note says the market gives the first outcome a 64.9% chance. What is the overround (sum of implied probabilities minus one), and what is the first outcome's probability once the margin is removed by scaling the implied probabilities to sum to one?

Data (JSON):
{"format": "decimal", "odds": [1.54, 2.44]}

Answer with one JSON object with exactly these keys:
- overround: a number. decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- fair_probability_first: a number. decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `overround` | 0.0591867 | ±2% or ±0.001 (wider) | 0.0592 | right |
| `fair_probability_first` | 0.613065 | ±0.5% | 0.6131 | right |

## Question 9 (`OM-EX-04`): right

Tests: Find where a leveraged perpetual is liquidated.

<details><summary>The question as asked</summary>

```text
A short perpetual futures position opens at 13145.87 with 3x leverage on isolated margin (initial margin = entry value / leverage). It is liquidated when its margin (initial margin plus unrealised profit or loss) falls to the maintenance margin, 1.0% of the position's value at the liquidation price (fees and funding aside). A note says it survives any move smaller than 33.3%. Daily volatility is 5.2%. What is the liquidation price, its distance from entry (liquidation / entry - 1), and the chance of touching it within 3 days, using 2 x N(-|ln(liquidation / entry)| / (daily volatility x sqrt(days)))?

Data (JSON):
{"daily_volatility": 0.052, "entry": 13145.87, "horizon_days": 3, "leverage": 3, "maintenance_margin_rate": 0.01, "side": "short"}

Answer with one JSON object with exactly these keys:
- liquidation_price: a number. price (Graded right within 0.2% of the answer.)
- distance: a number. decimal (Graded right within 1% of the answer.)
- touch_probability: a number. decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `liquidation_price` | 17354.3 | ±0.2% | 17354.4 | right |
| `distance` | 0.320132 | ±1% | 0.320132 | right |
| `touch_probability` | 0.00204495 | ±2% or ±0.003 (wider) | 0.00204 | right |

## Question 10 (`OM-EX-05`): right

Tests: Add up perpetual funding.

<details><summary>The question as asked</summary>

```text
A short perpetual position of 442,221 notional is held through the funding rates below (24 funding intervals a day; positive means longs pay shorts). How much funding did the position pay (positive) or receive (negative), and what is the mean rate annualised (mean x intervals a day x 365, as paid by longs)?

Data (JSON):
{"funding_rates": [0.000249, -5e-05, 1.1e-05, 6.4e-05, 0.000136, 4.9e-05, -0.000122, -0.000146, -1.1e-05, 0.000152, 6.6e-05, -9e-05, 9.8e-05, -9.2e-05, 5.6e-05, 4.3e-05, 9.2e-05, 3e-05, -7e-06, -1.8e-05, 1.1e-05, 0.000105, -9.3e-05, 0.000105, -8.2e-05], "intervals_per_day": 24, "notional": 442221.0, "side": "short"}

Answer with one JSON object with exactly these keys:
- funding_paid: a number. currency units (Graded right within 1% of the answer or 0.5, whichever is wider.)
- annualized_rate: a number. decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_paid` | -245.875 | ±1% or ±0.5 (wider) | -245.88 | right |
| `annualized_rate` | 0.194822 | ±1% or ±0.002 (wider) | 0.1948 | right |
