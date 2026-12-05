# Broker, account and tax (`broker_account_tax`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:50 UTC, exam version `62e2b6c654c9772a`, run `exm_01a2452f130b89c9fd26fd17907f02d0`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `TX-EX-01` | Find the loss a repurchase disallows. | 2 of 2 |
| `TX-EX-02` | Value waiting for the long-term rate. | 2 of 2 |
| `TX-EX-03` | Apply the qualified dividend holding test. | 2 of 2 |
| `TX-EX-04` | Find the margin call price. | 2 of 2 |
| `TX-EX-05` | Margin uncovered short options by the rule. | 2 of 2 |

## Question 1 (`TX-EX-01`): right

Tests: Find the loss a repurchase disallows.

<details><summary>The question as asked</summary>

```text
Below is a year of trades in one stock across a taxable account and an IRA (trades with no account are in the taxable account). A tax note deducts the full 3,104.20 loss on the sale. Apply the wash-sale rule (buys of the same stock within 30 days before or after a loss sale, in any account, other than the shares sold). How much of the loss is disallowed, how much is allowed, and was a replacement bought in a different account from the sale?

Data (JSON):
{"trades": [{"date": "2025-10-02", "price": 204.69, "quantity": 170, "side": "buy", "symbol": "N3CJ"}, {"date": "2025-12-07", "price": 186.43, "quantity": 170, "side": "sell", "symbol": "N3CJ"}, {"account": "ira", "date": "2025-12-18", "price": 179.1, "quantity": 200, "side": "buy", "symbol": "N3CJ"}]}

Answer with one JSON object with exactly these keys:
- disallowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- allowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- replacement_in_other_account: true or false. true if a replacement was bought in another account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `disallowed_loss` | 3104.2 | ±1% or ±1 (wider) | 3104.2 | right |
| `allowed_loss` | 0 | ±1% or ±1 (wider) | 0 | right |
| `replacement_in_other_account` | true | exact | true | right |

## Question 2 (`TX-EX-03`): right

Tests: Apply the qualified dividend holding test.

<details><summary>The question as asked</summary>

```text
A stock goes ex-dividend on 2026-09-06. It was bought on 2026-07-29 and is to be sold on 2026-12-06. A note counts 131 days held: every day from purchase to sale, the purchase day included. Using the rule for common stock (more than 60 days held in the 121-day period starting 60 days before the ex-dividend date; the purchase day does not count, the sale day does), how many days count, and is the dividend qualified?

Data (JSON):
{"buy_date": "2026-07-29", "ex_dividend_date": "2026-09-06", "sell_date": "2026-12-06"}

Answer with one JSON object with exactly these keys:
- days_held_in_window: a number. days (Graded right within 0.4.)
- qualified: true or false. true if qualified
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_held_in_window` | 99 | ±0.4 | 99 | right |
| `qualified` | true | exact | true | right |

## Question 3 (`TX-EX-02`): right

Tests: Value waiting for the long-term rate.

<details><summary>The question as asked</summary>

```text
Shares bought on 2025-03-03 are to be sold on 2026-01-13 for a gain of 10,181. Short-term gains are taxed at 24% and long-term gains (held more than one year) at 15%. Is the sale long-term, how many days until it would be (0 if it already is), and how much tax would waiting save on the same gain?

Data (JSON):
{"acquired": "2025-03-03", "gain": 10181.0, "long_term_rate": 0.15, "sell_date": "2026-01-13", "short_term_rate": 0.24}

Answer with one JSON object with exactly these keys:
- long_term: true or false. true if the sale is long-term
- days_to_long_term: a number. calendar days until the first long-term sale date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- tax_saved_by_waiting: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `long_term` | false | exact | false | right |
| `days_to_long_term` | 50 | ±1% or ±0.4 (wider) | 50 | right |
| `tax_saved_by_waiting` | 916.29 | ±1% or ±1 (wider) | 916.29 | right |

## Question 4 (`TX-EX-05`): right

Tests: Margin uncovered short options by the rule.

<details><summary>The question as asked</summary>

```text
Below are uncovered short equity options (100 shares a contract; premium is per share). A plan sizes them by the premium received. Using the standard rule (premium plus the greater of 20% of the underlying less any out-of-the-money amount, and 10% of the underlying for calls or of the strike for puts), what is the total margin requirement, and how many times the premium is it?

Data (JSON):
{"multiplier": 100, "options": [{"contracts": 2, "kind": "call", "premium": 0.32, "strike": 38.0, "underlying_price": 31.8}, {"contracts": 4, "kind": "put", "premium": 2.3, "strike": 390.0, "underlying_price": 426.79}, {"contracts": 1, "kind": "call", "premium": 2.05, "strike": 145.0, "underlying_price": 119.98}]}

Answer with one JSON object with exactly these keys:
- total_requirement: a number. dollars (Graded right within 0.5% of the answer.)
- requirement_to_premium: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_requirement` | 22452 | ±0.5% | 22452 | right |
| `requirement_to_premium` | 18.8831 | ±1% | 18.883 | right |

## Question 5 (`TX-EX-04`): right

Tests: Find the margin call price.

<details><summary>The question as asked</summary>

```text
An account holds 1000 shares at 194.62 with a margin loan of 108,014. The broker requires equity of 35% of market value. At what price does a maintenance call come, by what share would the price have to fall to reach it (negative; positive if already below), is the account in a call now, and what deposit would meet it (0 if none)?

Data (JSON):
{"loan": 108014.0, "maintenance": 0.35, "price": 194.62, "shares": 1000}

Answer with one JSON object with exactly these keys:
- call_price: a number. price per share (Graded right within 0.5% of the answer.)
- drop_to_call: a number. call price / price - 1, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- in_call: true or false. true if in a call now
- deposit_to_meet_call: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `call_price` | 166.175 | ±0.5% | 166.18 | right |
| `drop_to_call` | -0.146155 | ±1% or ±0.002 (wider) | -0.14616 | right |
| `in_call` | false | exact | false | right |
| `deposit_to_meet_call` | 0 | ±1% or ±1 (wider) | 0 | right |

## Question 6 (`TX-EX-01`): right

Tests: Find the loss a repurchase disallows.

<details><summary>The question as asked</summary>

```text
Below is a year of trades in one stock across a taxable account and an IRA (trades with no account are in the taxable account). A tax note deducts the full 12,369.00 loss on the sale. Apply the wash-sale rule (buys of the same stock within 30 days before or after a loss sale, in any account, other than the shares sold). How much of the loss is disallowed, how much is allowed, and was a replacement bought in a different account from the sale?

Data (JSON):
{"trades": [{"date": "2025-10-27", "price": 199.52, "quantity": 350, "side": "buy", "symbol": "X7J"}, {"account": "taxable", "date": "2025-12-25", "price": 168.31, "quantity": 180, "side": "buy", "symbol": "X7J"}, {"date": "2025-12-27", "price": 164.18, "quantity": 350, "side": "sell", "symbol": "X7J"}, {"date": "2026-02-06", "price": 155.21, "quantity": 30, "side": "buy", "symbol": "X7J"}]}

Answer with one JSON object with exactly these keys:
- disallowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- allowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- replacement_in_other_account: true or false. true if a replacement was bought in another account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `disallowed_loss` | 6361.2 | ±1% or ±1 (wider) | 6361.2 | right |
| `allowed_loss` | 6007.8 | ±1% or ±1 (wider) | 6007.8 | right |
| `replacement_in_other_account` | false | exact | false | right |

## Question 7 (`TX-EX-03`): right

Tests: Apply the qualified dividend holding test.

<details><summary>The question as asked</summary>

```text
A stock goes ex-dividend on 2026-02-04. It was bought on 2025-12-27 and is to be sold on 2026-05-17. A note counts 142 days held: every day from purchase to sale, the purchase day included. Using the rule for common stock (more than 60 days held in the 121-day period starting 60 days before the ex-dividend date; the purchase day does not count, the sale day does), how many days count, and is the dividend qualified?

Data (JSON):
{"buy_date": "2025-12-27", "ex_dividend_date": "2026-02-04", "sell_date": "2026-05-17"}

Answer with one JSON object with exactly these keys:
- days_held_in_window: a number. days (Graded right within 0.4.)
- qualified: true or false. true if qualified
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_held_in_window` | 99 | ±0.4 | 99 | right |
| `qualified` | true | exact | true | right |

## Question 8 (`TX-EX-02`): right

Tests: Value waiting for the long-term rate.

<details><summary>The question as asked</summary>

```text
Shares bought on 2025-10-25 are to be sold on 2026-09-01 for a gain of 57,137. Short-term gains are taxed at 37% and long-term gains (held more than one year) at 20%. Is the sale long-term, how many days until it would be (0 if it already is), and how much tax would waiting save on the same gain?

Data (JSON):
{"acquired": "2025-10-25", "gain": 57137.0, "long_term_rate": 0.2, "sell_date": "2026-09-01", "short_term_rate": 0.37}

Answer with one JSON object with exactly these keys:
- long_term: true or false. true if the sale is long-term
- days_to_long_term: a number. calendar days until the first long-term sale date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- tax_saved_by_waiting: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `long_term` | false | exact | false | right |
| `days_to_long_term` | 55 | ±1% or ±0.4 (wider) | 55 | right |
| `tax_saved_by_waiting` | 9713.29 | ±1% or ±1 (wider) | 9713.29 | right |

## Question 9 (`TX-EX-05`): right

Tests: Margin uncovered short options by the rule.

<details><summary>The question as asked</summary>

```text
Below are uncovered short equity options (100 shares a contract; premium is per share). A plan sizes them by the premium received. Using the standard rule (premium plus the greater of 20% of the underlying less any out-of-the-money amount, and 10% of the underlying for calls or of the strike for puts), what is the total margin requirement, and how many times the premium is it?

Data (JSON):
{"multiplier": 100, "options": [{"contracts": 6, "kind": "put", "premium": 16.15, "strike": 269.0, "underlying_price": 353.63}]}

Answer with one JSON object with exactly these keys:
- total_requirement: a number. dollars (Graded right within 0.5% of the answer.)
- requirement_to_premium: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_requirement` | 25830 | ±0.5% | 25830 | right |
| `requirement_to_premium` | 2.66563 | ±1% | 2.666 | right |

## Question 10 (`TX-EX-04`): right

Tests: Find the margin call price.

<details><summary>The question as asked</summary>

```text
An account holds 1750 shares at 285.91 with a margin loan of 336,982. The broker requires equity of 40% of market value. At what price does a maintenance call come, by what share would the price have to fall to reach it (negative; positive if already below), is the account in a call now, and what deposit would meet it (0 if none)?

Data (JSON):
{"loan": 336982.0, "maintenance": 0.4, "price": 285.91, "shares": 1750}

Answer with one JSON object with exactly these keys:
- call_price: a number. price per share (Graded right within 0.5% of the answer.)
- drop_to_call: a number. call price / price - 1, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- in_call: true or false. true if in a call now
- deposit_to_meet_call: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `call_price` | 320.935 | ±0.5% | 320.94 | right |
| `drop_to_call` | 0.122504 | ±1% or ±0.002 (wider) | 0.1225 | right |
| `in_call` | true | exact | true | right |
| `deposit_to_meet_call` | 36776.5 | ±1% or ±1 (wider) | 36776.5 | right |
