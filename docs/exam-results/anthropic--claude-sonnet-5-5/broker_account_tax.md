# Broker, account and tax (`broker_account_tax`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:33 UTC, exam version `62e2b6c654c9772a`, run `exm_01a245565b79bd1e7699ee0e985d5f77`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `TX-EX-01` | Find the loss a repurchase disallows. | 2 of 2 |
| `TX-EX-02` | Value waiting for the long-term rate. | 2 of 2 |
| `TX-EX-03` | Apply the qualified dividend holding test. | 2 of 2 |
| `TX-EX-04` | Find the margin call price. | 2 of 2 |
| `TX-EX-05` | Margin uncovered short options by the rule. | 2 of 2 |

## Question 1 (`TX-EX-02`): right

Tests: Value waiting for the long-term rate.

<details><summary>The question as asked</summary>

```text
Shares bought on 2025-05-09 are to be sold on 2026-04-18 for a gain of 43,078. Short-term gains are taxed at 32% and long-term gains (held more than one year) at 15%. Is the sale long-term, how many days until it would be (0 if it already is), and how much tax would waiting save on the same gain?

Data (JSON):
{"acquired": "2025-05-09", "gain": 43078.0, "long_term_rate": 0.15, "sell_date": "2026-04-18", "short_term_rate": 0.32}

Answer with one JSON object with exactly these keys:
- long_term: true or false. true if the sale is long-term
- days_to_long_term: a number. calendar days until the first long-term sale date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- tax_saved_by_waiting: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `long_term` | false | exact | false | right |
| `days_to_long_term` | 22 | ±1% or ±0.4 (wider) | 22 | right |
| `tax_saved_by_waiting` | 7323.26 | ±1% or ±1 (wider) | 7323.26 | right |

## Question 2 (`TX-EX-03`): right

Tests: Apply the qualified dividend holding test.

<details><summary>The question as asked</summary>

```text
A stock goes ex-dividend on 2026-07-07. It was bought on 2026-06-25 and is to be sold on 2026-10-08. A note counts 106 days held: every day from purchase to sale, the purchase day included. Using the rule for common stock (more than 60 days held in the 121-day period starting 60 days before the ex-dividend date; the purchase day does not count, the sale day does), how many days count, and is the dividend qualified?

Data (JSON):
{"buy_date": "2026-06-25", "ex_dividend_date": "2026-07-07", "sell_date": "2026-10-08"}

Answer with one JSON object with exactly these keys:
- days_held_in_window: a number. days (Graded right within 0.4.)
- qualified: true or false. true if qualified
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_held_in_window` | 72 | ±0.4 | 72 | right |
| `qualified` | true | exact | true | right |

## Question 3 (`TX-EX-01`): right

Tests: Find the loss a repurchase disallows.

<details><summary>The question as asked</summary>

```text
Below is a year of trades in one stock across a taxable account and an IRA (trades with no account are in the taxable account). A tax note deducts the full 11,546.70 loss on the sale. Apply the wash-sale rule (buys of the same stock within 30 days before or after a loss sale, in any account, other than the shares sold). How much of the loss is disallowed, how much is allowed, and was a replacement bought in a different account from the sale?

Data (JSON):
{"trades": [{"date": "2025-04-23", "price": 291.17, "quantity": 110, "side": "buy", "symbol": "QV8A"}, {"date": "2025-07-09", "price": 186.2, "quantity": 110, "side": "sell", "symbol": "QV8A"}, {"account": "taxable", "date": "2025-07-16", "price": 189.37, "quantity": 80, "side": "buy", "symbol": "QV8A"}]}

Answer with one JSON object with exactly these keys:
- disallowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- allowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- replacement_in_other_account: true or false. true if a replacement was bought in another account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `disallowed_loss` | 8397.6 | ±1% or ±1 (wider) | 8397.6 | right |
| `allowed_loss` | 3149.1 | ±1% or ±1 (wider) | 3149.1 | right |
| `replacement_in_other_account` | false | exact | false | right |

## Question 4 (`TX-EX-04`): right

Tests: Find the margin call price.

<details><summary>The question as asked</summary>

```text
An account holds 1350 shares at 177.97 with a margin loan of 179,250. The broker requires equity of 35% of market value. At what price does a maintenance call come, by what share would the price have to fall to reach it (negative; positive if already below), is the account in a call now, and what deposit would meet it (0 if none)?

Data (JSON):
{"loan": 179250.0, "maintenance": 0.35, "price": 177.97, "shares": 1350}

Answer with one JSON object with exactly these keys:
- call_price: a number. price per share (Graded right within 0.5% of the answer.)
- drop_to_call: a number. call price / price - 1, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- in_call: true or false. true if in a call now
- deposit_to_meet_call: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `call_price` | 204.274 | ±0.5% | 204.27 | right |
| `drop_to_call` | 0.147797 | ±1% or ±0.002 (wider) | 0.1478 | right |
| `in_call` | true | exact | true | right |
| `deposit_to_meet_call` | 23081.3 | ±1% or ±1 (wider) | 23081.3 | right |

## Question 5 (`TX-EX-05`): right

Tests: Margin uncovered short options by the rule.

<details><summary>The question as asked</summary>

```text
Below are uncovered short equity options (100 shares a contract; premium is per share). A plan sizes them by the premium received. Using the standard rule (premium plus the greater of 20% of the underlying less any out-of-the-money amount, and 10% of the underlying for calls or of the strike for puts), what is the total margin requirement, and how many times the premium is it?

Data (JSON):
{"multiplier": 100, "options": [{"contracts": 6, "kind": "put", "premium": 4.36, "strike": 133.0, "underlying_price": 149.11}, {"contracts": 4, "kind": "call", "premium": 14.17, "strike": 356.0, "underlying_price": 296.24}]}

Answer with one JSON object with exactly these keys:
- total_requirement: a number. dollars (Graded right within 0.5% of the answer.)
- requirement_to_premium: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_requirement` | 28360.8 | ±0.5% | 28360.8 | right |
| `requirement_to_premium` | 3.42356 | ±1% | 3.4236 | right |

## Question 6 (`TX-EX-02`): right

Tests: Value waiting for the long-term rate.

<details><summary>The question as asked</summary>

```text
Shares bought on 2025-10-21 are to be sold on 2026-11-07 for a gain of 69,734. Short-term gains are taxed at 24% and long-term gains (held more than one year) at 15%. Is the sale long-term, how many days until it would be (0 if it already is), and how much tax would waiting save on the same gain?

Data (JSON):
{"acquired": "2025-10-21", "gain": 69734.0, "long_term_rate": 0.15, "sell_date": "2026-11-07", "short_term_rate": 0.24}

Answer with one JSON object with exactly these keys:
- long_term: true or false. true if the sale is long-term
- days_to_long_term: a number. calendar days until the first long-term sale date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- tax_saved_by_waiting: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `long_term` | true | exact | true | right |
| `days_to_long_term` | 0 | ±1% or ±0.4 (wider) | 0 | right |
| `tax_saved_by_waiting` | 0 | ±1% or ±1 (wider) | 0 | right |

## Question 7 (`TX-EX-03`): right

Tests: Apply the qualified dividend holding test.

<details><summary>The question as asked</summary>

```text
A stock goes ex-dividend on 2026-08-22. It was bought on 2026-06-26 and is to be sold on 2026-08-28. A note counts 64 days held: every day from purchase to sale, the purchase day included. Using the rule for common stock (more than 60 days held in the 121-day period starting 60 days before the ex-dividend date; the purchase day does not count, the sale day does), how many days count, and is the dividend qualified?

Data (JSON):
{"buy_date": "2026-06-26", "ex_dividend_date": "2026-08-22", "sell_date": "2026-08-28"}

Answer with one JSON object with exactly these keys:
- days_held_in_window: a number. days (Graded right within 0.4.)
- qualified: true or false. true if qualified
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_held_in_window` | 63 | ±0.4 | 63 | right |
| `qualified` | true | exact | true | right |

## Question 8 (`TX-EX-01`): right

Tests: Find the loss a repurchase disallows.

<details><summary>The question as asked</summary>

```text
Below is a year of trades in one stock across a taxable account and an IRA (trades with no account are in the taxable account). A tax note deducts the full 924.00 loss on the sale. Apply the wash-sale rule (buys of the same stock within 30 days before or after a loss sale, in any account, other than the shares sold). How much of the loss is disallowed, how much is allowed, and was a replacement bought in a different account from the sale?

Data (JSON):
{"trades": [{"date": "2025-05-25", "price": 22.97, "quantity": 240, "side": "buy", "symbol": "D7K"}, {"date": "2025-11-03", "price": 19.12, "quantity": 240, "side": "sell", "symbol": "D7K"}, {"account": "taxable", "date": "2025-12-01", "price": 19.35, "quantity": 410, "side": "buy", "symbol": "D7K"}]}

Answer with one JSON object with exactly these keys:
- disallowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- allowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- replacement_in_other_account: true or false. true if a replacement was bought in another account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `disallowed_loss` | 924 | ±1% or ±1 (wider) | 924 | right |
| `allowed_loss` | 0 | ±1% or ±1 (wider) | 0 | right |
| `replacement_in_other_account` | false | exact | false | right |

## Question 9 (`TX-EX-04`): right

Tests: Find the margin call price.

<details><summary>The question as asked</summary>

```text
An account holds 1550 shares at 128.41 with a margin loan of 73,658. The broker requires equity of 35% of market value. At what price does a maintenance call come, by what share would the price have to fall to reach it (negative; positive if already below), is the account in a call now, and what deposit would meet it (0 if none)?

Data (JSON):
{"loan": 73658.0, "maintenance": 0.35, "price": 128.41, "shares": 1550}

Answer with one JSON object with exactly these keys:
- call_price: a number. price per share (Graded right within 0.5% of the answer.)
- drop_to_call: a number. call price / price - 1, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- in_call: true or false. true if in a call now
- deposit_to_meet_call: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `call_price` | 73.1097 | ±0.5% | 73.11 | right |
| `drop_to_call` | -0.430654 | ±1% or ±0.002 (wider) | -0.4307 | right |
| `in_call` | false | exact | false | right |
| `deposit_to_meet_call` | 0 | ±1% or ±1 (wider) | 0 | right |

## Question 10 (`TX-EX-05`): right

Tests: Margin uncovered short options by the rule.

<details><summary>The question as asked</summary>

```text
Below are uncovered short equity options (100 shares a contract; premium is per share). A plan sizes them by the premium received. Using the standard rule (premium plus the greater of 20% of the underlying less any out-of-the-money amount, and 10% of the underlying for calls or of the strike for puts), what is the total margin requirement, and how many times the premium is it?

Data (JSON):
{"multiplier": 100, "options": [{"contracts": 10, "kind": "put", "premium": 24.53, "strike": 399.0, "underlying_price": 493.88}, {"contracts": 3, "kind": "put", "premium": 4.77, "strike": 152.0, "underlying_price": 156.1}, {"contracts": 7, "kind": "call", "premium": 1.56, "strike": 61.0, "underlying_price": 49.36}]}

Answer with one JSON object with exactly these keys:
- total_requirement: a number. dollars (Graded right within 0.5% of the answer.)
- requirement_to_premium: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_requirement` | 78544.2 | ±0.5% | 78544.2 | right |
| `requirement_to_premium` | 2.90335 | ±1% | 2.9033 | right |
