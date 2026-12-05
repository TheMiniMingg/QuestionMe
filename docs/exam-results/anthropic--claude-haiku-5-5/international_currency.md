# International and currency (`international_currency`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:08 UTC, exam version `37905d4d16be01e1`, run `exm_01a2453f4e860249af87ef9d82a69078`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `IC-EX-01` | Split a foreign return into local and currency parts when the rate is quoted the other way. | 2 of 2 |
| `IC-EX-02` | Price a currency hedge from interest rates. | 2 of 2 |
| `IC-EX-03` | Check a receipt against its shares. | 2 of 2 |
| `IC-EX-04` | Size how a currency move hits operating income. | 2 of 2 |
| `IC-EX-05` | Measure control against ownership. | 2 of 2 |

## Question 1 (`IC-EX-01`): right

Tests: Split a foreign return into local and currency parts when the rate is quoted the other way.

<details><summary>The question as asked</summary>

```text
A home-currency investor bought a foreign stock at 447.33 (local currency) and it is now 538.56. The exchange rate, quoted as local currency per one unit of home currency, went from 127.3594 to 136.9923. An analyst wrote that the currency added 7.6%. What is the investor's return in home currency, and how much did the currency add to (or take from, negative) the local return?

Data (JSON):
{"fx_end": 136.9923, "fx_quote": "foreign_per_home", "fx_start": 127.3594, "price_end_local": 538.56, "price_start_local": 447.33}

Answer with one JSON object with exactly these keys:
- home_return: a number. decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- currency_contribution: a number. home return minus local return, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `home_return` | 0.119286 | ±1% or ±0.0005 (wider) | 0.1193 | right |
| `currency_contribution` | -0.0846578 | ±1% or ±0.0005 (wider) | -0.0846 | right |

## Question 2 (`IC-EX-03`): right

Tests: Check a receipt against its shares.

<details><summary>The question as asked</summary>

```text
Each depositary receipt represents 4 ordinary shares. The ordinary shares trade at 712.54 local currency and one local unit is worth 0.94529 home currency. The receipt trades at 2655.57. A note divides by the ratio instead of multiplying and reports a +1477% premium. What is the receipt's parity price, its premium (negative for a discount), and is it more than 3% from parity?

Data (JSON):
{"adr_price": 2655.57, "fx": 0.94529, "ordinary_per_adr": 4, "ordinary_price": 712.54}

Answer with one JSON object with exactly these keys:
- parity_price: a number. home currency (Graded right within 0.5% of the answer.)
- premium: a number. receipt / parity - 1, decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- beyond_3pct: true or false. true if |premium| > 0.03
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `parity_price` | 2694.23 | ±0.5% | 2694.23 | right |
| `premium` | -0.0143484 | ±2% or ±0.001 (wider) | -0.01435 | right |
| `beyond_3pct` | false | exact | false | right |

## Question 3 (`IC-EX-02`): right

Tests: Price a currency hedge from interest rates.

<details><summary>The question as asked</summary>

```text
Spot is 1.70795 home-currency units per foreign unit. Simple annual money-market rates are 0.33% at home and 7.36% abroad. Using covered interest parity, what is the 0.25-year forward, and what annualised return does a holder earn (positive) or pay (negative) by selling the foreign currency forward to hedge?

Data (JSON):
{"foreign_rate": 0.0736, "home_rate": 0.0033, "spot": 1.70795, "tenor_years": 0.25}

Answer with one JSON object with exactly these keys:
- forward: a number. home per foreign, to 6 significant figures (Graded right within 0.01% of the answer.)
- hedge_return_annualized: a number. (forward / spot - 1) / tenor, decimal (Graded right within 2% of the answer or 0.0003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `forward` | 1.67848 | ±0.01% | 1.67848 | right |
| `hedge_return_annualized` | -0.0690299 | ±2% or ±0.0003 (wider) | -0.06903 | right |

## Question 4 (`IC-EX-05`): right

Tests: Measure control against ownership.

<details><summary>The question as asked</summary>

```text
Below are a company's share classes (millions of shares), the votes each share carries and how many shares insiders hold. What share of the votes do insiders hold, how many points above their economic ownership is that, and do they control the vote (more than half)?

Data (JSON):
{"classes": [{"insider_shares": 2, "name": "A", "shares": 969, "votes_per_share": 1}, {"insider_shares": 92, "name": "B", "shares": 183, "votes_per_share": 10}]}

Answer with one JSON object with exactly these keys:
- insider_voting_share: a number. decimal (Graded right within 1% of the answer.)
- control_wedge: a number. voting share - economic share, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- insiders_control: true or false. true if > 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `insider_voting_share` | 0.329403 | ±1% | 0.3294 | right |
| `control_wedge` | 0.247806 | ±1% or ±0.002 (wider) | 0.2478 | right |
| `insiders_control` | false | exact | false | right |

## Question 5 (`IC-EX-04`): right

Tests: Size how a currency move hits operating income.

<details><summary>The question as asked</summary>

```text
A company reports in USD. Below are its revenue and costs by currency, converted at today's rates. If the dollar moves -8.8% against every other currency (foreign amounts become amount / (1 + move) in dollars), what is operating income after the move, and what share of foreign revenue is offset by foreign costs (1 - |foreign revenue - foreign costs| / foreign revenue)?

Data (JSON):
{"lines": [{"costs": 719.0, "currency": "USD", "revenue": 603.0}, {"costs": 250.0, "currency": "CNY", "revenue": 450.0}, {"costs": 300.0, "currency": "MXN", "revenue": 385.0}], "reporting_currency": "USD", "reporting_currency_move": -0.088}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. dollars (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- natural_hedge_share: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 196.5 | ±0.5% or ±0.5 (wider) | 196.5 | right |
| `natural_hedge_share` | 0.658683 | ±1% or ±0.005 (wider) | 0.6587 | right |

## Question 6 (`IC-EX-01`): right

Tests: Split a foreign return into local and currency parts when the rate is quoted the other way.

<details><summary>The question as asked</summary>

```text
A home-currency investor bought a foreign stock at 217.45 (local currency) and it is now 202.93. The exchange rate, quoted as local currency per one unit of home currency, went from 45.0805 to 41.4696. An analyst wrote that the currency cost 8.0%. What is the investor's return in home currency, and how much did the currency add to (or take from, negative) the local return?

Data (JSON):
{"fx_end": 41.4696, "fx_quote": "foreign_per_home", "fx_start": 45.0805, "price_end_local": 202.93, "price_start_local": 217.45}

Answer with one JSON object with exactly these keys:
- home_return: a number. decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- currency_contribution: a number. home return minus local return, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `home_return` | 0.0144852 | ±1% or ±0.0005 (wider) | 0.014485 | right |
| `currency_contribution` | 0.0812592 | ±1% or ±0.0005 (wider) | 0.081259 | right |

## Question 7 (`IC-EX-03`): right

Tests: Check a receipt against its shares.

<details><summary>The question as asked</summary>

```text
Each depositary receipt represents 4 ordinary shares. The ordinary shares trade at 1067.08 local currency and one local unit is worth 0.19993 home currency. The receipt trades at 812.84. A note divides by the ratio instead of multiplying and reports a +1424% premium. What is the receipt's parity price, its premium (negative for a discount), and is it more than 3% from parity?

Data (JSON):
{"adr_price": 812.84, "fx": 0.19993, "ordinary_per_adr": 4, "ordinary_price": 1067.08}

Answer with one JSON object with exactly these keys:
- parity_price: a number. home currency (Graded right within 0.5% of the answer.)
- premium: a number. receipt / parity - 1, decimal (Graded right within 2% of the answer or 0.001, whichever is wider.)
- beyond_3pct: true or false. true if |premium| > 0.03
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `parity_price` | 853.365 | ±0.5% | 853.37 | right |
| `premium` | -0.0474887 | ±2% or ±0.001 (wider) | -0.0475 | right |
| `beyond_3pct` | true | exact | true | right |

## Question 8 (`IC-EX-02`): right

Tests: Price a currency hedge from interest rates.

<details><summary>The question as asked</summary>

```text
Spot is 1.87812 home-currency units per foreign unit. Simple annual money-market rates are 4.61% at home and 1.40% abroad. Using covered interest parity, what is the 0.5-year forward, and what annualised return does a holder earn (positive) or pay (negative) by selling the foreign currency forward to hedge?

Data (JSON):
{"foreign_rate": 0.014, "home_rate": 0.0461, "spot": 1.87812, "tenor_years": 0.5}

Answer with one JSON object with exactly these keys:
- forward: a number. home per foreign, to 6 significant figures (Graded right within 0.01% of the answer.)
- hedge_return_annualized: a number. (forward / spot - 1) / tenor, decimal (Graded right within 2% of the answer or 0.0003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `forward` | 1.90805 | ±0.01% | 1.90805 | right |
| `hedge_return_annualized` | 0.0318769 | ±2% or ±0.0003 (wider) | 0.031877 | right |

## Question 9 (`IC-EX-05`): right

Tests: Measure control against ownership.

<details><summary>The question as asked</summary>

```text
Below are a company's share classes (millions of shares), the votes each share carries and how many shares insiders hold. What share of the votes do insiders hold, how many points above their economic ownership is that, and do they control the vote (more than half)?

Data (JSON):
{"classes": [{"insider_shares": 29, "name": "A", "shares": 513, "votes_per_share": 1}, {"insider_shares": 115, "name": "B", "shares": 201, "votes_per_share": 10}]}

Answer with one JSON object with exactly these keys:
- insider_voting_share: a number. decimal (Graded right within 1% of the answer.)
- control_wedge: a number. voting share - economic share, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- insiders_control: true or false. true if > 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `insider_voting_share` | 0.467301 | ±1% | 0.4673 | right |
| `control_wedge` | 0.26562 | ±1% or ±0.002 (wider) | 0.2657 | right |
| `insiders_control` | false | exact | false | right |

## Question 10 (`IC-EX-04`): right

Tests: Size how a currency move hits operating income.

<details><summary>The question as asked</summary>

```text
A company reports in USD. Below are its revenue and costs by currency, converted at today's rates. If the dollar moves -16.9% against every other currency (foreign amounts become amount / (1 + move) in dollars), what is operating income after the move, and what share of foreign revenue is offset by foreign costs (1 - |foreign revenue - foreign costs| / foreign revenue)?

Data (JSON):
{"lines": [{"costs": 780.0, "currency": "USD", "revenue": 729.0}, {"costs": 383.0, "currency": "JPY", "revenue": 151.0}, {"costs": 245.0, "currency": "INR", "revenue": 576.0}, {"costs": 308.0, "currency": "EUR", "revenue": 282.0}], "reporting_currency": "USD", "reporting_currency_move": -0.169}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. dollars (Graded right within 0.5% of the answer or 0.5, whichever is wider.)
- natural_hedge_share: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 36.846 | ±0.5% or ±0.5 (wider) | 36.85 | right |
| `natural_hedge_share` | 0.927651 | ±1% or ±0.005 (wider) | 0.9277 | right |
