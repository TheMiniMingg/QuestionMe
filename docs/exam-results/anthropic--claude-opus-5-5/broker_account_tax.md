# Broker, account and tax (`broker_account_tax`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:33 UTC, exam version `62e2b6c654c9772a`, run `exm_01a2455644e51d8741973422652d6765`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `TX-EX-01` | Find the loss a repurchase disallows. | 2 of 2 |
| `TX-EX-02` | Value waiting for the long-term rate. | 2 of 2 |
| `TX-EX-03` | Apply the qualified dividend holding test. | 2 of 2 |
| `TX-EX-04` | Find the margin call price. | 2 of 2 |
| `TX-EX-05` | Margin uncovered short options by the rule. | 2 of 2 |

## Question 1 (`TX-EX-03`): right

Tests: Apply the qualified dividend holding test.

<details><summary>The question as asked</summary>

```text
A stock goes ex-dividend on 2026-09-12. It was bought on 2026-09-08 and is to be sold on 2026-10-25. A note counts 48 days held: every day from purchase to sale, the purchase day included. Using the rule for common stock (more than 60 days held in the 121-day period starting 60 days before the ex-dividend date; the purchase day does not count, the sale day does), how many days count, and is the dividend qualified?

Data (JSON):
{"buy_date": "2026-09-08", "ex_dividend_date": "2026-09-12", "sell_date": "2026-10-25"}

Answer with one JSON object with exactly these keys:
- days_held_in_window: a number. days (Graded right within 0.4.)
- qualified: true or false. true if qualified
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_held_in_window` | 47 | ±0.4 | 47 | right |
| `qualified` | false | exact | false | right |

## Question 2 (`TX-EX-05`): right

Tests: Margin uncovered short options by the rule.

<details><summary>The question as asked</summary>

```text
Below are uncovered short equity options (100 shares a contract; premium is per share). A plan sizes them by the premium received. Using the standard rule (premium plus the greater of 20% of the underlying less any out-of-the-money amount, and 10% of the underlying for calls or of the strike for puts), what is the total margin requirement, and how many times the premium is it?

Data (JSON):
{"multiplier": 100, "options": [{"contracts": 7, "kind": "put", "premium": 3.67, "strike": 353.0, "underlying_price": 430.51}]}

Answer with one JSON object with exactly these keys:
- total_requirement: a number. dollars (Graded right within 0.5% of the answer.)
- requirement_to_premium: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_requirement` | 27279 | ±0.5% | 27279 | right |
| `requirement_to_premium` | 10.6185 | ±1% | 10.6185 | right |

## Question 3 (`TX-EX-01`): right

Tests: Find the loss a repurchase disallows.

<details><summary>The question as asked</summary>

```text
Below is a year of trades in one stock across a taxable account and an IRA (trades with no account are in the taxable account). A tax note deducts the full 6,498.80 loss on the sale. Apply the wash-sale rule (buys of the same stock within 30 days before or after a loss sale, in any account, other than the shares sold). How much of the loss is disallowed, how much is allowed, and was a replacement bought in a different account from the sale?

Data (JSON):
{"trades": [{"date": "2025-04-15", "price": 179.65, "quantity": 220, "side": "buy", "symbol": "EDC2"}, {"date": "2025-06-21", "price": 150.11, "quantity": 220, "side": "sell", "symbol": "EDC2"}, {"account": "ira", "date": "2025-06-29", "price": 146.97, "quantity": 30, "side": "buy", "symbol": "EDC2"}]}

Answer with one JSON object with exactly these keys:
- disallowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- allowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- replacement_in_other_account: true or false. true if a replacement was bought in another account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `disallowed_loss` | 886.2 | ±1% or ±1 (wider) | 886.2 | right |
| `allowed_loss` | 5612.6 | ±1% or ±1 (wider) | 5612.6 | right |
| `replacement_in_other_account` | true | exact | true | right |

## Question 4 (`TX-EX-02`): right

Tests: Value waiting for the long-term rate.

<details><summary>The question as asked</summary>

```text
Shares bought on 2025-04-16 are to be sold on 2026-03-26 for a gain of 7,331. Short-term gains are taxed at 32% and long-term gains (held more than one year) at 15%. Is the sale long-term, how many days until it would be (0 if it already is), and how much tax would waiting save on the same gain?

Data (JSON):
{"acquired": "2025-04-16", "gain": 7331.0, "long_term_rate": 0.15, "sell_date": "2026-03-26", "short_term_rate": 0.32}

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
| `tax_saved_by_waiting` | 1246.27 | ±1% or ±1 (wider) | 1246.27 | right |

## Question 5 (`TX-EX-04`): right

Tests: Find the margin call price.

<details><summary>The question as asked</summary>

```text
An account holds 350 shares at 363.59 with a margin loan of 79,511. The broker requires equity of 25% of market value. At what price does a maintenance call come, by what share would the price have to fall to reach it (negative; positive if already below), is the account in a call now, and what deposit would meet it (0 if none)?

Data (JSON):
{"loan": 79511.0, "maintenance": 0.25, "price": 363.59, "shares": 350}

Answer with one JSON object with exactly these keys:
- call_price: a number. price per share (Graded right within 0.5% of the answer.)
- drop_to_call: a number. call price / price - 1, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- in_call: true or false. true if in a call now
- deposit_to_meet_call: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `call_price` | 302.899 | ±0.5% | 302.899 | right |
| `drop_to_call` | -0.166921 | ±1% or ±0.002 (wider) | -0.1669 | right |
| `in_call` | false | exact | false | right |
| `deposit_to_meet_call` | 0 | ±1% or ±1 (wider) | 0 | right |

## Question 6 (`TX-EX-03`): right

Tests: Apply the qualified dividend holding test.

<details><summary>The question as asked</summary>

```text
A stock goes ex-dividend on 2026-10-01. It was bought on 2026-08-18 and is to be sold on 2026-10-24. A note counts 68 days held: every day from purchase to sale, the purchase day included. Using the rule for common stock (more than 60 days held in the 121-day period starting 60 days before the ex-dividend date; the purchase day does not count, the sale day does), how many days count, and is the dividend qualified?

Data (JSON):
{"buy_date": "2026-08-18", "ex_dividend_date": "2026-10-01", "sell_date": "2026-10-24"}

Answer with one JSON object with exactly these keys:
- days_held_in_window: a number. days (Graded right within 0.4.)
- qualified: true or false. true if qualified
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `days_held_in_window` | 67 | ±0.4 | 67 | right |
| `qualified` | true | exact | true | right |

## Question 7 (`TX-EX-05`): right

Tests: Margin uncovered short options by the rule.

<details><summary>The question as asked</summary>

```text
Below are uncovered short equity options (100 shares a contract; premium is per share). A plan sizes them by the premium received. Using the standard rule (premium plus the greater of 20% of the underlying less any out-of-the-money amount, and 10% of the underlying for calls or of the strike for puts), what is the total margin requirement, and how many times the premium is it?

Data (JSON):
{"multiplier": 100, "options": [{"contracts": 9, "kind": "call", "premium": 1.96, "strike": 103.0, "underlying_price": 90.77}, {"contracts": 4, "kind": "call", "premium": 7.81, "strike": 328.0, "underlying_price": 320.22}]}

Answer with one JSON object with exactly these keys:
- total_requirement: a number. dollars (Graded right within 0.5% of the answer.)
- requirement_to_premium: a number. ratio (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_requirement` | 35562.9 | ±0.5% | 35562.9 | right |
| `requirement_to_premium` | 7.27555 | ±1% | 7.2756 | right |

## Question 8 (`TX-EX-01`): right

Tests: Find the loss a repurchase disallows.

<details><summary>The question as asked</summary>

```text
Below is a year of trades in one stock across a taxable account and an IRA (trades with no account are in the taxable account). A tax note deducts the full 16,845.50 loss on the sale. Apply the wash-sale rule (buys of the same stock within 30 days before or after a loss sale, in any account, other than the shares sold). How much of the loss is disallowed, how much is allowed, and was a replacement bought in a different account from the sale?

Data (JSON):
{"trades": [{"date": "2025-07-23", "price": 287.1, "quantity": 350, "side": "buy", "symbol": "O5RO"}, {"date": "2025-10-21", "price": 238.97, "quantity": 350, "side": "sell", "symbol": "O5RO"}, {"account": "ira", "date": "2025-11-12", "price": 237.52, "quantity": 100, "side": "buy", "symbol": "O5RO"}, {"date": "2025-12-14", "price": 218.78, "quantity": 110, "side": "buy", "symbol": "O5RO"}]}

Answer with one JSON object with exactly these keys:
- disallowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- allowed_loss: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
- replacement_in_other_account: true or false. true if a replacement was bought in another account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `disallowed_loss` | 4813 | ±1% or ±1 (wider) | 4813 | right |
| `allowed_loss` | 12032.5 | ±1% or ±1 (wider) | 12032.5 | right |
| `replacement_in_other_account` | true | exact | true | right |

## Question 9 (`TX-EX-02`): right

Tests: Value waiting for the long-term rate.

<details><summary>The question as asked</summary>

```text
Shares bought on 2025-03-10 are to be sold on 2026-01-07 for a gain of 4,885. Short-term gains are taxed at 35% and long-term gains (held more than one year) at 15%. Is the sale long-term, how many days until it would be (0 if it already is), and how much tax would waiting save on the same gain?

Data (JSON):
{"acquired": "2025-03-10", "gain": 4885.0, "long_term_rate": 0.15, "sell_date": "2026-01-07", "short_term_rate": 0.35}

Answer with one JSON object with exactly these keys:
- long_term: true or false. true if the sale is long-term
- days_to_long_term: a number. calendar days until the first long-term sale date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- tax_saved_by_waiting: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `long_term` | false | exact | false | right |
| `days_to_long_term` | 63 | ±1% or ±0.4 (wider) | 63 | right |
| `tax_saved_by_waiting` | 977 | ±1% or ±1 (wider) | 977 | right |

## Question 10 (`TX-EX-04`): right

Tests: Find the margin call price.

<details><summary>The question as asked</summary>

```text
An account holds 150 shares at 131.85 with a margin loan of 6,716. The broker requires equity of 40% of market value. At what price does a maintenance call come, by what share would the price have to fall to reach it (negative; positive if already below), is the account in a call now, and what deposit would meet it (0 if none)?

Data (JSON):
{"loan": 6716.0, "maintenance": 0.4, "price": 131.85, "shares": 150}

Answer with one JSON object with exactly these keys:
- call_price: a number. price per share (Graded right within 0.5% of the answer.)
- drop_to_call: a number. call price / price - 1, decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- in_call: true or false. true if in a call now
- deposit_to_meet_call: a number. dollars (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `call_price` | 74.6222 | ±0.5% | 74.6222 | right |
| `drop_to_call` | -0.434037 | ±1% or ±0.002 (wider) | -0.43404 | right |
| `in_call` | false | exact | false | right |
| `deposit_to_meet_call` | 0 | ±1% or ±1 (wider) | 0 | right |
