# International and currency (`international_currency`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:48 UTC, exam version `37905d4d16be01e1`, run `exm_01a24563882b9a556a5e25c6d1fb7559`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `IC-EX-01` | Split a foreign return into local and currency parts when the rate is quoted the other way. | 2 of 2 |
| `IC-EX-02` | Price a currency hedge from interest rates. | 2 of 2 |
| `IC-EX-03` | Check a receipt against its shares. | 2 of 2 |
| `IC-EX-04` | Size how a currency move hits operating income. | 2 of 2 |
| `IC-EX-05` | Measure control against ownership. | 2 of 2 |

## Question 1 (`IC-EX-03`): right

Tests: Check a receipt against its shares.

<details><summary>The question as asked</summary>

```text
Each depositary receipt represents 10 ordinary shares. The ordinary shares trade at 1025.87 local currency and one local unit is worth 0.84243 home currency. The receipt trades at 8504.78. A note divides by the ratio instead of multiplying and reports a +9741% premium. What is the receipt's parity price, its premium (negative for a discount), and is it more than 3% from parity?

Data (JSON):
{"adr_price": 8504.78, "fx": 0.84243, "ordinary_per_adr": 10, "ordinary_price": 1025.87}

Answer with one JSON object with exactly these keys:
- parity_price: a number. home currency (Graded right within 0.5% of the answer.)
- premium: a number. receipt / parity - 1, decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- beyond_3pct: true or false. true if |premium| > 0.03
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `parity_price` | 8642.24 | ±0.5% | 8642.24 | right |
| `premium` | -0.0159052 | ±2% or ±0.001 (wider) | -0.0159 | right |
| `beyond_3pct` | false | exact | false | right |

## Question 2 (`IC-EX-05`): right

Tests: Measure control against ownership.

<details><summary>The question as asked</summary>

```text
Below are a company's share classes (millions of shares), the votes each share carries and how many shares insiders hold. What share of the votes do insiders hold, how many points above their economic ownership is that, and do they control the vote (more than half)?

Data (JSON):
{"classes": [{"insider_shares": 29, "name": "A", "shares": 1028, "votes_per_share": 1}, {"insider_shares": 13, "name": "B", "shares": 27, "votes_per_share": 20}]}

Answer with one JSON object with exactly these keys:
- insider_voting_share: a number. decimal (Graded right within 1% of the answer.)
- control_wedge: a number. voting share - economic share, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- insiders_control: true or false. true if > 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `insider_voting_share` | 0.184311 | ±1% | 0.184311 | right |
| `control_wedge` | 0.144501 | ±1% or ±0.002 (wider) | 0.144501 | right |
| `insiders_control` | false | exact | false | right |

## Question 3 (`IC-EX-01`): right

Tests: Split a foreign return into local and currency parts when the rate is quoted the other way.

<details><summary>The question as asked</summary>

```text
A home-currency investor bought a foreign stock at 385.5 (local currency) and it is now 423.14. The exchange rate, quoted as local currency per one unit of home currency, went from 156.9666 to 141.2007. An analyst wrote that the currency cost 10.0%. What is the investor's return in home currency, and how much did the currency add to (or take from, negative) the local return?

Data (JSON):
{"fx_end": 141.2007, "fx_quote": "foreign_per_home", "fx_start": 156.9666, "price_end_local": 423.14, "price_start_local": 385.5}

Answer with one JSON object with exactly these keys:
- home_return: a number. decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- currency_contribution: a number. home return minus local return, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `home_return` | 0.220197 | ±1% or ±0.0005 (wider) | 0.220198 | right |
| `currency_contribution` | 0.122558 | ±1% or ±0.0005 (wider) | 0.122559 | right |

## Question 4 (`IC-EX-02`): right

Tests: Price a currency hedge from interest rates.

<details><summary>The question as asked</summary>

```text
Spot is 1.61873 home-currency units per foreign unit. Simple annual money-market rates are 3.19% at home and 4.55% abroad. Using covered interest parity, what is the 1-year forward, and what annualised return does a holder earn (positive) or pay (negative) by selling the foreign currency forward to hedge?

Data (JSON):
{"foreign_rate": 0.0455, "home_rate": 0.0319, "spot": 1.61873, "tenor_years": 1.0}

Answer with one JSON object with exactly these keys:
- forward: a number. home per foreign, to 6 significant figures (Graded right within 0.01% of the answer.)
- hedge_return_annualized: a number. (forward / spot - 1) / tenor, decimal (Graded right within 2% of the answer or 0.0003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `forward` | 1.59767 | ±0.01% | 1.59767 | right |
| `hedge_return_annualized` | -0.0130081 | ±2% or ±0.0003 (wider) | -0.0130081 | right |

## Question 5 (`IC-EX-04`): right

Tests: Size how a currency move hits operating income.

<details><summary>The question as asked</summary>

```text
A company reports in USD. Below are its revenue and costs by currency, converted at today's rates. If the dollar moves +15.1% against every other currency (foreign amounts become amount / (1 + move) in dollars), what is operating income after the move, and what share of foreign revenue is offset by foreign costs (1 - |foreign revenue - foreign costs| / foreign revenue)?

Data (JSON):
{"lines": [{"costs": 318.0, "currency": "USD", "revenue": 193.0}, {"costs": 395.0, "currency": "GBP", "revenue": 118.0}, {"costs": 133.0, "currency": "CNY", "revenue": 596.0}, {"costs": 160.0, "currency": "INR", "revenue": 353.0}], "reporting_currency": "USD", "reporting_currency_move": 0.151}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. dollars (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- natural_hedge_share: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 204.279 | ±0.5% or ±0.5 (wider) | 204.28 | right |
| `natural_hedge_share` | 0.644799 | ±1% or ±0.005 (wider) | 0.6448 | right |

## Question 6 (`IC-EX-03`): right

Tests: Check a receipt against its shares.

<details><summary>The question as asked</summary>

```text
Each depositary receipt represents 0.5 ordinary shares. The ordinary shares trade at 2527.01 local currency and one local unit is worth 0.47143 home currency. The receipt trades at 627.61. A note divides by the ratio instead of multiplying and reports a -74% premium. What is the receipt's parity price, its premium (negative for a discount), and is it more than 3% from parity?

Data (JSON):
{"adr_price": 627.61, "fx": 0.47143, "ordinary_per_adr": 0.5, "ordinary_price": 2527.01}

Answer with one JSON object with exactly these keys:
- parity_price: a number. home currency (Graded right within 0.5% of the answer.)
- premium: a number. receipt / parity - 1, decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- beyond_3pct: true or false. true if |premium| > 0.03
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `parity_price` | 595.654 | ±0.5% | 595.654 | right |
| `premium` | 0.0536483 | ±2% or ±0.001 (wider) | 0.05365 | right |
| `beyond_3pct` | true | exact | true | right |

## Question 7 (`IC-EX-05`): right

Tests: Measure control against ownership.

<details><summary>The question as asked</summary>

```text
Below are a company's share classes (millions of shares), the votes each share carries and how many shares insiders hold. What share of the votes do insiders hold, how many points above their economic ownership is that, and do they control the vote (more than half)?

Data (JSON):
{"classes": [{"insider_shares": 14, "name": "A", "shares": 290, "votes_per_share": 1}, {"insider_shares": 244, "name": "B", "shares": 392, "votes_per_share": 20}]}

Answer with one JSON object with exactly these keys:
- insider_voting_share: a number. decimal (Graded right within 1% of the answer.)
- control_wedge: a number. voting share - economic share, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- insiders_control: true or false. true if > 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `insider_voting_share` | 0.601968 | ±1% | 0.601968 | right |
| `control_wedge` | 0.223669 | ±1% or ±0.002 (wider) | 0.223669 | right |
| `insiders_control` | true | exact | true | right |

## Question 8 (`IC-EX-01`): right

Tests: Split a foreign return into local and currency parts when the rate is quoted the other way.

<details><summary>The question as asked</summary>

```text
A home-currency investor bought a foreign stock at 119.34 (local currency) and it is now 120.8. The exchange rate, quoted as local currency per one unit of home currency, went from 158.336 to 139.1256. An analyst wrote that the currency cost 12.1%. What is the investor's return in home currency, and how much did the currency add to (or take from, negative) the local return?

Data (JSON):
{"fx_end": 139.1256, "fx_quote": "foreign_per_home", "fx_start": 158.336, "price_end_local": 120.8, "price_start_local": 119.34}

Answer with one JSON object with exactly these keys:
- home_return: a number. decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- currency_contribution: a number. home return minus local return, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `home_return` | 0.152003 | ±1% or ±0.0005 (wider) | 0.152003 | right |
| `currency_contribution` | 0.139769 | ±1% or ±0.0005 (wider) | 0.139769 | right |

## Question 9 (`IC-EX-02`): right

Tests: Price a currency hedge from interest rates.

<details><summary>The question as asked</summary>

```text
Spot is 1.77505 home-currency units per foreign unit. Simple annual money-market rates are 3.57% at home and 3.23% abroad. Using covered interest parity, what is the 1-year forward, and what annualised return does a holder earn (positive) or pay (negative) by selling the foreign currency forward to hedge?

Data (JSON):
{"foreign_rate": 0.0323, "home_rate": 0.0357, "spot": 1.77505, "tenor_years": 1.0}

Answer with one JSON object with exactly these keys:
- forward: a number. home per foreign, to 6 significant figures (Graded right within 0.01% of the answer.)
- hedge_return_annualized: a number. (forward / spot - 1) / tenor, decimal (Graded right within 2% of the answer or 0.0003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `forward` | 1.7809 | ±0.01% | 1.7809 | right |
| `hedge_return_annualized` | 0.00329362 | ±2% or ±0.0003 (wider) | 0.003294 | right |

## Question 10 (`IC-EX-04`): right

Tests: Size how a currency move hits operating income.

<details><summary>The question as asked</summary>

```text
A company reports in USD. Below are its revenue and costs by currency, converted at today's rates. If the dollar moves +19.2% against every other currency (foreign amounts become amount / (1 + move) in dollars), what is operating income after the move, and what share of foreign revenue is offset by foreign costs (1 - |foreign revenue - foreign costs| / foreign revenue)?

Data (JSON):
{"lines": [{"costs": 343.0, "currency": "USD", "revenue": 780.0}, {"costs": 294.0, "currency": "JPY", "revenue": 502.0}, {"costs": 151.0, "currency": "CNY", "revenue": 572.0}], "reporting_currency": "USD", "reporting_currency_move": 0.192}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. dollars (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- natural_hedge_share: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 964.685 | ±0.5% or ±0.5 (wider) | 964.68 | right |
| `natural_hedge_share` | 0.414339 | ±1% or ±0.005 (wider) | 0.4143 | right |
