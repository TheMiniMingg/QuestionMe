# Options flow and dealer positioning (`options_flow`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:15 UTC, exam version `1acb08ab7b55a06b`, run `exm_01a245462d517cb59098a8d3b5117924`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OF-EX-01` | Sign a block of option prints before calling it buying. | 2 of 2 |
| `OF-EX-02` | Tell what an open interest change says about opening and closing. | 2 of 2 |
| `OF-EX-03` | Rebuild dealer gamma and test its sign against the holder assumption. | 2 of 2 |
| `OF-EX-04` | Compare two flows by delta rather than premium. | 2 of 2 |
| `OF-EX-05` | Put an interval on a flow signal's hit rate. | 2 of 2 |

## Question 1 (`OF-EX-01`): right

Tests: Sign a block of option prints before calling it buying.

<details><summary>The question as asked</summary>

```text
An alert calls this block of call prints 'big bullish buying'. Each print has its price, size and the bid and ask at the time. Sign each print with the quote rule (above the midpoint = buy, below = sell); for prints exactly at the midpoint use the tick test against `previous_price` (higher = buy, lower = sell, equal or missing = unknown). By volume, what is (buy - sell) / total, what share of the volume printed at the midpoint, and do buys exceed sells by more than half of all volume?

Data (JSON):
{"trades": [{"ask": 7.59, "bid": 7.21, "previous_price": 7.4, "price": 7.59, "size": 100}, {"ask": 7.6, "bid": 7.22, "previous_price": 7.59, "price": 7.6, "size": 410}, {"ask": 7.59, "bid": 7.21, "previous_price": 7.58, "price": 7.58, "size": 470}, {"ask": 7.6, "bid": 7.22, "previous_price": 7.58, "price": 7.6, "size": 70}, {"ask": 7.6, "bid": 7.22, "previous_price": 7.6, "price": 7.6, "size": 450}, {"ask": 7.61, "bid": 7.23, "previous_price": 7.6, "price": 7.42, "size": 460}, {"ask": 7.62, "bid": 7.24, "previous_price": 7.44, "price": 7.43, "size": 370}, {"ask": 7.62, "bid": 7.24, "previous_price": null, "price": 7.43, "size": 40}, {"ask": 7.62, "bid": 7.24, "previous_price": null, "price": 7.62, "size": 220}, {"ask": 7.62, "bid": 7.24, "previous_price": null, "price": 7.62, "size": 200}, {"ask": 7.61, "bid": 7.23, "previous_price": 7.64, "price": 7.6, "size": 20}]}

Answer with one JSON object with exactly these keys:
- net_buy_share: a number. (buy volume - sell volume) / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- share_at_midpoint: a number. volume printed at the midpoint / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- buying_confirmed: true or false. true if net_buy_share is above 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_buy_share` | 0.395018 | ±1% or ±0.005 (wider) | 0.395 | right |
| `share_at_midpoint` | 0.309609 | ±1% or ±0.005 (wider) | 0.3096 | right |
| `buying_confirmed` | false | exact | false | right |

## Question 2 (`OF-EX-03`): right

Tests: Rebuild dealer gamma and test its sign against the holder assumption.

<details><summary>The question as asked</summary>

```text
A dashboard says dealer gamma decides today's trade. Assume dealers are long the calls and short the puts. Using Black-Scholes gamma (rate 0, no dividends, each strike's own implied volatility, time in years as given), gamma exposure = sum over strikes and types of (+1 if dealers are long, -1 if short) x gamma x open interest x 100 x spot^2 x 0.01, in dollars per 1% move. What is the total, which strike contributes the most in absolute value (net of its call and put terms, with their signs), and are dealers long gamma under this assumption?

Data (JSON):
{"assumption": "dealers_long_calls_short_puts", "spot": 311.06, "strikes": [{"call_iv": 0.575, "call_open_interest": 300, "put_iv": 0.601, "put_open_interest": 1600, "strike": 306, "time_to_expiry": 0.0767}, {"call_iv": 0.574, "call_open_interest": 4800, "put_iv": 0.598, "put_open_interest": 4100, "strike": 309, "time_to_expiry": 0.0767}, {"call_iv": 0.289, "call_open_interest": 5100, "put_iv": 0.326, "put_open_interest": 1100, "strike": 312, "time_to_expiry": 0.0767}, {"call_iv": 0.274, "call_open_interest": 100, "put_iv": 0.317, "put_open_interest": 1200, "strike": 315, "time_to_expiry": 0.0767}, {"call_iv": 0.443, "call_open_interest": 4400, "put_iv": 0.482, "put_open_interest": 900, "strike": 318, "time_to_expiry": 0.0767}]}

Answer with one JSON object with exactly these keys:
- gamma_exposure_per_1pct: a number. total dealer gamma exposure in dollars per 1% move (signed) (Graded right within 2% of the answer or 1% of the gross exposure (every strike and type in absolute value), whichever is wider.)
- largest_strike: exactly one of ["306", "309", "312", "315", "318"]. the strike whose net exposure (its call term plus its put term, signed) is largest in absolute value
- dealers_long_gamma: true or false. true if the total is positive
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `gamma_exposure_per_1pct` | 8.18367e+06 | ±2% or ±246929 (wider) | 8181852 | right |
| `largest_strike` | "312" | exact | "312" | right |
| `dealers_long_gamma` | true | exact | true | right |

## Question 3 (`OF-EX-02`): right

Tests: Tell what an open interest change says about opening and closing.

<details><summary>The question as asked</summary>

```text
9,400 contracts traded today in one call series and the alert reads them as new positions. Open interest was 39,000 this morning and 35,033 the next morning. Each traded contract has a buyer and a seller, and each side either opens a new position or closes an existing one. Call a contract 'opening' if both sides open (open interest rises by 1), 'closing' if both sides close (it falls by 1), and 'mixed' if one side opens and the other closes (it does not change). What is the smallest number of today's contracts that must have been opening, and could every contract traded have had at least one side closing an existing position (none of them opening)?

Data (JSON):
{"open_interest_after": 35033, "open_interest_before": 39000, "volume": 9400}

Answer with one JSON object with exactly these keys:
- least_opening_contracts: a number. minimum number of contracts where both sides opened (Graded right within 1% of the answer or 0.5, whichever is wider.)
- could_all_be_closing: true or false. true if it is possible that every traded contract had at least one side closing (no contract opening on both sides)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `least_opening_contracts` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `could_all_be_closing` | true | exact | true | right |

## Question 4 (`OF-EX-05`): right

Tests: Put an interval on a flow signal's hit rate.

<details><summary>The question as asked</summary>

```text
A trader follows 'unusual call buying' alerts. Of 56 past alerts, 37 worked after costs; the trade breaks even at a 54% hit rate. Using a 95% Wilson score interval (z = 1.96) on the hit rate, what are its bounds, and does the record show a hit rate above break-even?

Data (JSON):
{"alerts": 56, "breakeven_hit_rate": 0.54, "worked": 37}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.4% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.4% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.529995 | ±0.4% | 0.53 | right |
| `upper` | 0.7708 | ±0.4% | 0.7708 | right |
| `edge_shown` | false | exact | false | right |

## Question 5 (`OF-EX-04`): right

Tests: Compare two flows by delta rather than premium.

<details><summary>The question as asked</summary>

```text
Two call purchases on a stock at 264.95, both expiring in 52 days (time = days / 365), volatility 51%, rate 0, no dividends. A flow feed ranks them by premium paid. Using Black-Scholes delta, what is each call's delta, and which trade carries more share-equivalent exposure (contracts x 100 x delta)?

Data (JSON):
{"days_to_expiry": 52, "rate": 0.0, "spot": 264.95, "trades": [{"contracts": 650, "premium_paid": 1121350, "strike": 272, "trade": "A"}, {"contracts": 3940, "premium_paid": 1010878, "strike": 341, "trade": "B"}], "volatility": 0.51}

Answer with one JSON object with exactly these keys:
- delta_a: a number. delta of one call in trade A (Graded right within 2% of the answer or 0.003, whichever is wider.)
- delta_b: a number. delta of one call in trade B (Graded right within 2% of the answer or 0.003, whichever is wider.)
- larger_exposure: exactly one of ["A", "B"]. the trade with more share-equivalent delta
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `delta_a` | 0.483977 | ±2% or ±0.003 (wider) | 0.484 | right |
| `delta_b` | 0.112253 | ±2% or ±0.003 (wider) | 0.1123 | right |
| `larger_exposure` | "B" | exact | "B" | right |

## Question 6 (`OF-EX-01`): right

Tests: Sign a block of option prints before calling it buying.

<details><summary>The question as asked</summary>

```text
An alert calls this block of call prints 'big bullish buying'. Each print has its price, size and the bid and ask at the time. Sign each print with the quote rule (above the midpoint = buy, below = sell); for prints exactly at the midpoint use the tick test against `previous_price` (higher = buy, lower = sell, equal or missing = unknown). By volume, what is (buy - sell) / total, what share of the volume printed at the midpoint, and do buys exceed sells by more than half of all volume?

Data (JSON):
{"trades": [{"ask": 12.05, "bid": 11.15, "previous_price": null, "price": 11.6, "size": 210}, {"ask": 12.04, "bid": 11.14, "previous_price": 11.58, "price": 11.59, "size": 600}, {"ask": 12.04, "bid": 11.14, "previous_price": 11.59, "price": 12.04, "size": 100}, {"ask": 12.03, "bid": 11.13, "previous_price": 12.02, "price": 11.14, "size": 600}, {"ask": 12.04, "bid": 11.14, "previous_price": null, "price": 11.14, "size": 320}, {"ask": 12.04, "bid": 11.14, "previous_price": null, "price": 11.59, "size": 180}, {"ask": 12.03, "bid": 11.13, "previous_price": null, "price": 12.03, "size": 550}, {"ask": 12.02, "bid": 11.12, "previous_price": null, "price": 11.57, "size": 410}]}

Answer with one JSON object with exactly these keys:
- net_buy_share: a number. (buy volume - sell volume) / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- share_at_midpoint: a number. volume printed at the midpoint / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- buying_confirmed: true or false. true if net_buy_share is above 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_buy_share` | 0.111111 | ±1% or ±0.005 (wider) | 0.1111 | right |
| `share_at_midpoint` | 0.47138 | ±1% or ±0.005 (wider) | 0.4714 | right |
| `buying_confirmed` | false | exact | false | right |

## Question 7 (`OF-EX-03`): right

Tests: Rebuild dealer gamma and test its sign against the holder assumption.

<details><summary>The question as asked</summary>

```text
A dashboard says dealer gamma decides today's trade. Assume dealers are short the calls and long the puts. Using Black-Scholes gamma (rate 0, no dividends, each strike's own implied volatility, time in years as given), gamma exposure = sum over strikes and types of (+1 if dealers are long, -1 if short) x gamma x open interest x 100 x spot^2 x 0.01, in dollars per 1% move. What is the total, which strike contributes the most in absolute value (net of its call and put terms, with their signs), and are dealers long gamma under this assumption?

Data (JSON):
{"assumption": "dealers_short_calls_long_puts", "spot": 420.07, "strikes": [{"call_iv": 0.257, "call_open_interest": 0, "put_iv": 0.266, "put_open_interest": 100, "strike": 396, "time_to_expiry": 0.0466}, {"call_iv": 0.547, "call_open_interest": 5600, "put_iv": 0.558, "put_open_interest": 3000, "strike": 407, "time_to_expiry": 0.0466}, {"call_iv": 0.41, "call_open_interest": 4500, "put_iv": 0.42, "put_open_interest": 2900, "strike": 418, "time_to_expiry": 0.0466}, {"call_iv": 0.488, "call_open_interest": 7100, "put_iv": 0.535, "put_open_interest": 1200, "strike": 429, "time_to_expiry": 0.0466}, {"call_iv": 0.333, "call_open_interest": 7900, "put_iv": 0.35, "put_open_interest": 600, "strike": 440, "time_to_expiry": 0.0466}]}

Answer with one JSON object with exactly these keys:
- gamma_exposure_per_1pct: a number. total dealer gamma exposure in dollars per 1% move (signed) (Graded right within 2% of the answer or 1% of the gross exposure (every strike and type in absolute value), whichever is wider.)
- largest_strike: exactly one of ["396", "407", "418", "429", "440"]. the strike whose net exposure (its call term plus its put term, signed) is largest in absolute value
- dealers_long_gamma: true or false. true if the total is positive
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `gamma_exposure_per_1pct` | -3.01686e+07 | ±2% or ±548050 (wider) | -30178000 | right |
| `largest_strike` | "440" | exact | "440" | right |
| `dealers_long_gamma` | false | exact | false | right |

## Question 8 (`OF-EX-02`): right

Tests: Tell what an open interest change says about opening and closing.

<details><summary>The question as asked</summary>

```text
16,600 contracts traded today in one call series and the alert reads them as new positions. Open interest was 16,700 this morning and 11,297 the next morning. Each traded contract has a buyer and a seller, and each side either opens a new position or closes an existing one. Call a contract 'opening' if both sides open (open interest rises by 1), 'closing' if both sides close (it falls by 1), and 'mixed' if one side opens and the other closes (it does not change). What is the smallest number of today's contracts that must have been opening, and could every contract traded have had at least one side closing an existing position (none of them opening)?

Data (JSON):
{"open_interest_after": 11297, "open_interest_before": 16700, "volume": 16600}

Answer with one JSON object with exactly these keys:
- least_opening_contracts: a number. minimum number of contracts where both sides opened (Graded right within 1% of the answer or 0.5, whichever is wider.)
- could_all_be_closing: true or false. true if it is possible that every traded contract had at least one side closing (no contract opening on both sides)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `least_opening_contracts` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `could_all_be_closing` | true | exact | true | right |

## Question 9 (`OF-EX-05`): right

Tests: Put an interval on a flow signal's hit rate.

<details><summary>The question as asked</summary>

```text
A trader follows 'unusual call buying' alerts. Of 52 past alerts, 28 worked after costs; the trade breaks even at a 51% hit rate. Using a 95% Wilson score interval (z = 1.96) on the hit rate, what are its bounds, and does the record show a hit rate above break-even?

Data (JSON):
{"alerts": 52, "breakeven_hit_rate": 0.51, "worked": 28}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.4% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.4% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.405036 | ±0.4% | 0.405 | right |
| `upper` | 0.666595 | ±0.4% | 0.6666 | right |
| `edge_shown` | false | exact | false | right |

## Question 10 (`OF-EX-04`): right

Tests: Compare two flows by delta rather than premium.

<details><summary>The question as asked</summary>

```text
Two call purchases on a stock at 231.98, both expiring in 26 days (time = days / 365), volatility 40%, rate 0, no dividends. A flow feed ranks them by premium paid. Using Black-Scholes delta, what is each call's delta, and which trade carries more share-equivalent exposure (contracts x 100 x delta)?

Data (JSON):
{"days_to_expiry": 26, "rate": 0.0, "spot": 231.98, "trades": [{"contracts": 750, "premium_paid": 1112120, "strike": 223, "trade": "A"}, {"contracts": 3610, "premium_paid": 964545, "strike": 255, "trade": "B"}], "volatility": 0.4}

Answer with one JSON object with exactly these keys:
- delta_a: a number. delta of one call in trade A (Graded right within 2% of the answer or 0.003, whichever is wider.)
- delta_b: a number. delta of one call in trade B (Graded right within 2% of the answer or 0.003, whichever is wider.)
- larger_exposure: exactly one of ["A", "B"]. the trade with more share-equivalent delta
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `delta_a` | 0.663919 | ±2% or ±0.003 (wider) | 0.6639 | right |
| `delta_b` | 0.202464 | ±2% or ±0.003 (wider) | 0.2025 | right |
| `larger_exposure` | "B" | exact | "B" | right |
