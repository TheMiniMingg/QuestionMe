# International and currency (`international_currency`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:48 UTC, exam version `37905d4d16be01e1`, run `exm_01a24563d0d82d468a1449abd4ee3523`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `IC-EX-01` | Split a foreign return into local and currency parts when the rate is quoted the other way. | 2 of 2 |
| `IC-EX-02` | Price a currency hedge from interest rates. | 2 of 2 |
| `IC-EX-03` | Check a receipt against its shares. | 2 of 2 |
| `IC-EX-04` | Size how a currency move hits operating income. | 2 of 2 |
| `IC-EX-05` | Measure control against ownership. | 2 of 2 |

## Question 1 (`IC-EX-02`): right

Tests: Price a currency hedge from interest rates.

<details><summary>The question as asked</summary>

```text
Spot is 1.31089 home-currency units per foreign unit. Simple annual money-market rates are 4.44% at home and 2.81% abroad. Using covered interest parity, what is the 0.25-year forward, and what annualised return does a holder earn (positive) or pay (negative) by selling the foreign currency forward to hedge?

Data (JSON):
{"foreign_rate": 0.0281, "home_rate": 0.0444, "spot": 1.31089, "tenor_years": 0.25}

Answer with one JSON object with exactly these keys:
- forward: a number. home per foreign, to 6 significant figures (Graded right within 0.01% of the answer.)
- hedge_return_annualized: a number. (forward / spot - 1) / tenor, decimal (Graded right within 2% of the answer or 0.0003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `forward` | 1.31619 | ±0.01% | 1.31619 | right |
| `hedge_return_annualized` | 0.0161863 | ±2% or ±0.0003 (wider) | 0.016187 | right |

## Question 2 (`IC-EX-03`): right

Tests: Check a receipt against its shares.

<details><summary>The question as asked</summary>

```text
Each depositary receipt represents 0.5 ordinary shares. The ordinary shares trade at 873.73 local currency and one local unit is worth 1.31338 home currency. The receipt trades at 563.58. A note divides by the ratio instead of multiplying and reports a -75% premium. What is the receipt's parity price, its premium (negative for a discount), and is it more than 3% from parity?

Data (JSON):
{"adr_price": 563.58, "fx": 1.31338, "ordinary_per_adr": 0.5, "ordinary_price": 873.73}

Answer with one JSON object with exactly these keys:
- parity_price: a number. home currency (Graded right within 0.5% of the answer.)
- premium: a number. receipt / parity - 1, decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- beyond_3pct: true or false. true if |premium| > 0.03
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `parity_price` | 573.77 | ±0.5% | 573.77 | right |
| `premium` | -0.0177593 | ±2% or ±0.001 (wider) | -0.01776 | right |
| `beyond_3pct` | false | exact | false | right |

## Question 3 (`IC-EX-01`): right

Tests: Split a foreign return into local and currency parts when the rate is quoted the other way.

<details><summary>The question as asked</summary>

```text
A home-currency investor bought a foreign stock at 123.75 (local currency) and it is now 144.49. The exchange rate, quoted as local currency per one unit of home currency, went from 102.857 to 91.3385. An analyst wrote that the currency cost 11.2%. What is the investor's return in home currency, and how much did the currency add to (or take from, negative) the local return?

Data (JSON):
{"fx_end": 91.3385, "fx_quote": "foreign_per_home", "fx_start": 102.857, "price_end_local": 144.49, "price_start_local": 123.75}

Answer with one JSON object with exactly these keys:
- home_return: a number. decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- currency_contribution: a number. home return minus local return, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `home_return` | 0.314839 | ±1% or ±0.0005 (wider) | 0.3148 | right |
| `currency_contribution` | 0.147243 | ±1% or ±0.0005 (wider) | 0.1472 | right |

## Question 4 (`IC-EX-04`): right

Tests: Size how a currency move hits operating income.

<details><summary>The question as asked</summary>

```text
A company reports in USD. Below are its revenue and costs by currency, converted at today's rates. If the dollar moves -5.6% against every other currency (foreign amounts become amount / (1 + move) in dollars), what is operating income after the move, and what share of foreign revenue is offset by foreign costs (1 - |foreign revenue - foreign costs| / foreign revenue)?

Data (JSON):
{"lines": [{"costs": 765.0, "currency": "USD", "revenue": 707.0}, {"costs": 107.0, "currency": "JPY", "revenue": 216.0}, {"costs": 242.0, "currency": "MXN", "revenue": 537.0}], "reporting_currency": "USD", "reporting_currency_move": -0.056}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. dollars (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- natural_hedge_share: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 369.966 | ±0.5% or ±0.5 (wider) | 369.97 | right |
| `natural_hedge_share` | 0.463479 | ±1% or ±0.005 (wider) | 0.4635 | right |

## Question 5 (`IC-EX-05`): right

Tests: Measure control against ownership.

<details><summary>The question as asked</summary>

```text
Below are a company's share classes (millions of shares), the votes each share carries and how many shares insiders hold. What share of the votes do insiders hold, how many points above their economic ownership is that, and do they control the vote (more than half)?

Data (JSON):
{"classes": [{"insider_shares": 105, "name": "A", "shares": 1476, "votes_per_share": 1}, {"insider_shares": 135, "name": "B", "shares": 195, "votes_per_share": 5}]}

Answer with one JSON object with exactly these keys:
- insider_voting_share: a number. decimal (Graded right within 1% of the answer.)
- control_wedge: a number. voting share - economic share, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- insiders_control: true or false. true if > 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `insider_voting_share` | 0.318237 | ±1% | 0.31825 | right |
| `control_wedge` | 0.174611 | ±1% or ±0.002 (wider) | 0.17462 | right |
| `insiders_control` | false | exact | false | right |

## Question 6 (`IC-EX-02`): right

Tests: Price a currency hedge from interest rates.

<details><summary>The question as asked</summary>

```text
Spot is 0.97875 home-currency units per foreign unit. Simple annual money-market rates are 2.92% at home and 3.35% abroad. Using covered interest parity, what is the 1-year forward, and what annualised return does a holder earn (positive) or pay (negative) by selling the foreign currency forward to hedge?

Data (JSON):
{"foreign_rate": 0.0335, "home_rate": 0.0292, "spot": 0.97875, "tenor_years": 1.0}

Answer with one JSON object with exactly these keys:
- forward: a number. home per foreign, to 6 significant figures (Graded right within 0.01% of the answer.)
- hedge_return_annualized: a number. (forward / spot - 1) / tenor, decimal (Graded right within 2% of the answer or 0.0003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `forward` | 0.974678 | ±0.01% | 0.974678 | right |
| `hedge_return_annualized` | -0.00416062 | ±2% or ±0.0003 (wider) | -0.00416062 | right |

## Question 7 (`IC-EX-03`): right

Tests: Check a receipt against its shares.

<details><summary>The question as asked</summary>

```text
Each depositary receipt represents 10 ordinary shares. The ordinary shares trade at 2906.58 local currency and one local unit is worth 0.22264 home currency. The receipt trades at 6528.39. A note divides by the ratio instead of multiplying and reports a +9988% premium. What is the receipt's parity price, its premium (negative for a discount), and is it more than 3% from parity?

Data (JSON):
{"adr_price": 6528.39, "fx": 0.22264, "ordinary_per_adr": 10, "ordinary_price": 2906.58}

Answer with one JSON object with exactly these keys:
- parity_price: a number. home currency (Graded right within 0.5% of the answer.)
- premium: a number. receipt / parity - 1, decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- beyond_3pct: true or false. true if |premium| > 0.03
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `parity_price` | 6471.21 | ±0.5% | 6471.21 | right |
| `premium` | 0.0088361 | ±2% or ±0.001 (wider) | 0.008836 | right |
| `beyond_3pct` | false | exact | false | right |

## Question 8 (`IC-EX-01`): right

Tests: Split a foreign return into local and currency parts when the rate is quoted the other way.

<details><summary>The question as asked</summary>

```text
A home-currency investor bought a foreign stock at 259.16 (local currency) and it is now 220.07. The exchange rate, quoted as local currency per one unit of home currency, went from 44.9589 to 44.4243. An analyst wrote that the currency cost 1.2%. What is the investor's return in home currency, and how much did the currency add to (or take from, negative) the local return?

Data (JSON):
{"fx_end": 44.4243, "fx_quote": "foreign_per_home", "fx_start": 44.9589, "price_end_local": 220.07, "price_start_local": 259.16}

Answer with one JSON object with exactly these keys:
- home_return: a number. decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- currency_contribution: a number. home return minus local return, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `home_return` | -0.140615 | ±1% or ±0.0005 (wider) | -0.1406 | right |
| `currency_contribution` | 0.0102188 | ±1% or ±0.0005 (wider) | 0.01022 | right |

## Question 9 (`IC-EX-04`): right

Tests: Size how a currency move hits operating income.

<details><summary>The question as asked</summary>

```text
A company reports in USD. Below are its revenue and costs by currency, converted at today's rates. If the dollar moves -9.8% against every other currency (foreign amounts become amount / (1 + move) in dollars), what is operating income after the move, and what share of foreign revenue is offset by foreign costs (1 - |foreign revenue - foreign costs| / foreign revenue)?

Data (JSON):
{"lines": [{"costs": 842.0, "currency": "USD", "revenue": 467.0}, {"costs": 83.0, "currency": "CNY", "revenue": 505.0}, {"costs": 164.0, "currency": "MXN", "revenue": 150.0}, {"costs": 73.0, "currency": "JPY", "revenue": 238.0}], "reporting_currency": "USD", "reporting_currency_move": -0.098}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. dollars (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- natural_hedge_share: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 260.255 | ±0.5% or ±0.5 (wider) | 260.255 | right |
| `natural_hedge_share` | 0.358343 | ±1% or ±0.005 (wider) | 0.35834 | right |

## Question 10 (`IC-EX-05`): right

Tests: Measure control against ownership.

<details><summary>The question as asked</summary>

```text
Below are a company's share classes (millions of shares), the votes each share carries and how many shares insiders hold. What share of the votes do insiders hold, how many points above their economic ownership is that, and do they control the vote (more than half)?

Data (JSON):
{"classes": [{"insider_shares": 145, "name": "A", "shares": 1927, "votes_per_share": 1}, {"insider_shares": 45, "name": "B", "shares": 48, "votes_per_share": 10}]}

Answer with one JSON object with exactly these keys:
- insider_voting_share: a number. decimal (Graded right within 1% of the answer.)
- control_wedge: a number. voting share - economic share, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- insiders_control: true or false. true if > 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `insider_voting_share` | 0.247196 | ±1% | 0.2472 | right |
| `control_wedge` | 0.150993 | ±1% or ±0.002 (wider) | 0.151 | right |
| `insiders_control` | false | exact | false | right |
