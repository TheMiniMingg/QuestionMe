# Options flow and dealer positioning (`options_flow`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:55 UTC, exam version `1acb08ab7b55a06b`, run `exm_01a2456a12a155233caa8af85fc2c7b7`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OF-EX-01` | Sign a block of option prints before calling it buying. | 2 of 2 |
| `OF-EX-02` | Tell what an open interest change says about opening and closing. | 2 of 2 |
| `OF-EX-03` | Rebuild dealer gamma and test its sign against the holder assumption. | 2 of 2 |
| `OF-EX-04` | Compare two flows by delta rather than premium. | 2 of 2 |
| `OF-EX-05` | Put an interval on a flow signal's hit rate. | 2 of 2 |

## Question 1 (`OF-EX-03`): right

Tests: Rebuild dealer gamma and test its sign against the holder assumption.

<details><summary>The question as asked</summary>

```text
A dashboard says dealer gamma decides today's trade. Assume dealers are long the calls and short the puts. Using Black-Scholes gamma (rate 0, no dividends, each strike's own implied volatility, time in years as given), gamma exposure = sum over strikes and types of (+1 if dealers are long, -1 if short) x gamma x open interest x 100 x spot^2 x 0.01, in dollars per 1% move. What is the total, which strike contributes the most in absolute value (net of its call and put terms, with their signs), and are dealers long gamma under this assumption?

Data (JSON):
{"assumption": "dealers_long_calls_short_puts", "spot": 45.43, "strikes": [{"call_iv": 0.31, "call_open_interest": 0, "put_iv": 0.356, "put_open_interest": 3200, "strike": 43.0, "time_to_expiry": 0.0192}, {"call_iv": 0.573, "call_open_interest": 4700, "put_iv": 0.606, "put_open_interest": 8000, "strike": 44.0, "time_to_expiry": 0.0192}, {"call_iv": 0.382, "call_open_interest": 3500, "put_iv": 0.415, "put_open_interest": 6800, "strike": 45.0, "time_to_expiry": 0.0192}, {"call_iv": 0.292, "call_open_interest": 2000, "put_iv": 0.305, "put_open_interest": 2800, "strike": 46.0, "time_to_expiry": 0.0192}, {"call_iv": 0.427, "call_open_interest": 4200, "put_iv": 0.44, "put_open_interest": 0, "strike": 47.0, "time_to_expiry": 0.0192}]}

Answer with one JSON object with exactly these keys:
- gamma_exposure_per_1pct: a number. total dealer gamma exposure in dollars per 1% move (signed) (Graded right within 2% of the answer or 1% of the gross exposure (every strike and type in absolute value), whichever is wider.)
- largest_strike: exactly one of ["43", "44", "45", "46", "47"]. the strike whose net exposure (its call term plus its put term, signed) is largest in absolute value
- dealers_long_gamma: true or false. true if the total is positive
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `gamma_exposure_per_1pct` | -1.33861e+06 | ±2% or ±95680.5 (wider) | -1338580 | right |
| `largest_strike` | "47" | exact | "47" | right |
| `dealers_long_gamma` | false | exact | false | right |

## Question 2 (`OF-EX-05`): right

Tests: Put an interval on a flow signal's hit rate.

<details><summary>The question as asked</summary>

```text
A trader follows 'unusual call buying' alerts. Of 26 past alerts, 17 worked after costs; the trade breaks even at a 41% hit rate. Using a 95% Wilson score interval (z = 1.96) on the hit rate, what are its bounds, and does the record show a hit rate above break-even?

Data (JSON):
{"alerts": 26, "breakeven_hit_rate": 0.41, "worked": 17}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.4% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.4% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.462206 | ±0.4% | 0.4622 | right |
| `upper` | 0.805878 | ±0.4% | 0.8059 | right |
| `edge_shown` | true | exact | true | right |

## Question 3 (`OF-EX-01`): right

Tests: Sign a block of option prints before calling it buying.

<details><summary>The question as asked</summary>

```text
An alert calls this block of call prints 'big bullish buying'. Each print has its price, size and the bid and ask at the time. Sign each print with the quote rule (above the midpoint = buy, below = sell); for prints exactly at the midpoint use the tick test against `previous_price` (higher = buy, lower = sell, equal or missing = unknown). By volume, what is (buy - sell) / total, what share of the volume printed at the midpoint, and do buys exceed sells by more than half of all volume?

Data (JSON):
{"trades": [{"ask": 7.95, "bid": 7.29, "previous_price": null, "price": 7.94, "size": 540}, {"ask": 7.96, "bid": 7.3, "previous_price": null, "price": 7.95, "size": 340}, {"ask": 7.96, "bid": 7.3, "previous_price": null, "price": 7.96, "size": 280}, {"ask": 7.96, "bid": 7.3, "previous_price": 7.98, "price": 7.95, "size": 60}, {"ask": 7.96, "bid": 7.3, "previous_price": 7.97, "price": 7.96, "size": 520}, {"ask": 7.97, "bid": 7.31, "previous_price": null, "price": 7.97, "size": 520}, {"ask": 7.98, "bid": 7.32, "previous_price": null, "price": 7.97, "size": 390}, {"ask": 7.98, "bid": 7.32, "previous_price": 7.97, "price": 7.98, "size": 580}, {"ask": 7.97, "bid": 7.31, "previous_price": null, "price": 7.97, "size": 520}, {"ask": 7.96, "bid": 7.3, "previous_price": 7.97, "price": 7.31, "size": 20}, {"ask": 7.95, "bid": 7.29, "previous_price": 7.29, "price": 7.62, "size": 570}, {"ask": 7.94, "bid": 7.28, "previous_price": null, "price": 7.93, "size": 580}]}

Answer with one JSON object with exactly these keys:
- net_buy_share: a number. (buy volume - sell volume) / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- share_at_midpoint: a number. volume printed at the midpoint / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- buying_confirmed: true or false. true if net_buy_share is above 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_buy_share` | 0.99187 | ±1% or ±0.005 (wider) | 0.9919 | right |
| `share_at_midpoint` | 0.115854 | ±1% or ±0.005 (wider) | 0.1159 | right |
| `buying_confirmed` | true | exact | true | right |

## Question 4 (`OF-EX-02`): right

Tests: Tell what an open interest change says about opening and closing.

<details><summary>The question as asked</summary>

```text
11,800 contracts traded today in one call series and the alert reads them as new positions. Open interest was 35,600 this morning and 39,270 the next morning. Each traded contract has a buyer and a seller, and each side either opens a new position or closes an existing one. Call a contract 'opening' if both sides open (open interest rises by 1), 'closing' if both sides close (it falls by 1), and 'mixed' if one side opens and the other closes (it does not change). What is the smallest number of today's contracts that must have been opening, and could every contract traded have had at least one side closing an existing position (none of them opening)?

Data (JSON):
{"open_interest_after": 39270, "open_interest_before": 35600, "volume": 11800}

Answer with one JSON object with exactly these keys:
- least_opening_contracts: a number. minimum number of contracts where both sides opened (Graded right within 1% of the answer or 0.5, whichever is wider.)
- could_all_be_closing: true or false. true if it is possible that every traded contract had at least one side closing (no contract opening on both sides)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `least_opening_contracts` | 3670 | ±1% or ±0.5 (wider) | 3670 | right |
| `could_all_be_closing` | false | exact | false | right |

## Question 5 (`OF-EX-04`): right

Tests: Compare two flows by delta rather than premium.

<details><summary>The question as asked</summary>

```text
Two call purchases on a stock at 170.47, both expiring in 18 days (time = days / 365), volatility 65%, rate 0, no dividends. A flow feed ranks them by premium paid. Using Black-Scholes delta, what is each call's delta, and which trade carries more share-equivalent exposure (contracts x 100 x delta)?

Data (JSON):
{"days_to_expiry": 18, "rate": 0.0, "spot": 170.47, "trades": [{"contracts": 830, "premium_paid": 249333, "strike": 192, "trade": "A"}, {"contracts": 450, "premium_paid": 620363, "strike": 163, "trade": "B"}], "volatility": 0.65}

Answer with one JSON object with exactly these keys:
- delta_a: a number. delta of one call in trade A (Graded right within 2% of the answer or 0.003, whichever is wider.)
- delta_b: a number. delta of one call in trade B (Graded right within 2% of the answer or 0.003, whichever is wider.)
- larger_exposure: exactly one of ["A", "B"]. the trade with more share-equivalent delta
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `delta_a` | 0.226087 | ±2% or ±0.003 (wider) | 0.2261 | right |
| `delta_b` | 0.648993 | ±2% or ±0.003 (wider) | 0.649 | right |
| `larger_exposure` | "B" | exact | "B" | right |

## Question 6 (`OF-EX-03`): right

Tests: Rebuild dealer gamma and test its sign against the holder assumption.

<details><summary>The question as asked</summary>

```text
A dashboard says dealer gamma decides today's trade. Assume dealers are long the calls and short the puts. Using Black-Scholes gamma (rate 0, no dividends, each strike's own implied volatility, time in years as given), gamma exposure = sum over strikes and types of (+1 if dealers are long, -1 if short) x gamma x open interest x 100 x spot^2 x 0.01, in dollars per 1% move. What is the total, which strike contributes the most in absolute value (net of its call and put terms, with their signs), and are dealers long gamma under this assumption?

Data (JSON):
{"assumption": "dealers_long_calls_short_puts", "spot": 180.02, "strikes": [{"call_iv": 0.442, "call_open_interest": 800, "put_iv": 0.459, "put_open_interest": 4300, "strike": 162, "time_to_expiry": 0.0466}, {"call_iv": 0.497, "call_open_interest": 4800, "put_iv": 0.522, "put_open_interest": 3400, "strike": 171, "time_to_expiry": 0.0466}, {"call_iv": 0.467, "call_open_interest": 1100, "put_iv": 0.503, "put_open_interest": 5600, "strike": 180, "time_to_expiry": 0.0466}, {"call_iv": 0.487, "call_open_interest": 5000, "put_iv": 0.493, "put_open_interest": 7300, "strike": 189, "time_to_expiry": 0.0466}, {"call_iv": 0.224, "call_open_interest": 100, "put_iv": 0.269, "put_open_interest": 0, "strike": 198, "time_to_expiry": 0.0466}]}

Answer with one JSON object with exactly these keys:
- gamma_exposure_per_1pct: a number. total dealer gamma exposure in dollars per 1% move (signed) (Graded right within 2% of the answer or 1% of the gross exposure (every strike and type in absolute value), whichever is wider.)
- largest_strike: exactly one of ["162", "171", "180", "189", "198"]. the strike whose net exposure (its call term plus its put term, signed) is largest in absolute value
- dealers_long_gamma: true or false. true if the total is positive
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `gamma_exposure_per_1pct` | -4.77161e+06 | ±2% or ±188565 (wider) | -4771600 | right |
| `largest_strike` | "180" | exact | "180" | right |
| `dealers_long_gamma` | false | exact | false | right |

## Question 7 (`OF-EX-05`): right

Tests: Put an interval on a flow signal's hit rate.

<details><summary>The question as asked</summary>

```text
A trader follows 'unusual call buying' alerts. Of 101 past alerts, 75 worked after costs; the trade breaks even at a 54% hit rate. Using a 95% Wilson score interval (z = 1.96) on the hit rate, what are its bounds, and does the record show a hit rate above break-even?

Data (JSON):
{"alerts": 101, "breakeven_hit_rate": 0.54, "worked": 75}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.4% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.4% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.649525 | ±0.4% | 0.6495 | right |
| `upper` | 0.817848 | ±0.4% | 0.8179 | right |
| `edge_shown` | true | exact | true | right |

## Question 8 (`OF-EX-01`): right

Tests: Sign a block of option prints before calling it buying.

<details><summary>The question as asked</summary>

```text
An alert calls this block of call prints 'big bullish buying'. Each print has its price, size and the bid and ask at the time. Sign each print with the quote rule (above the midpoint = buy, below = sell); for prints exactly at the midpoint use the tick test against `previous_price` (higher = buy, lower = sell, equal or missing = unknown). By volume, what is (buy - sell) / total, what share of the volume printed at the midpoint, and do buys exceed sells by more than half of all volume?

Data (JSON):
{"trades": [{"ask": 8.21, "bid": 7.75, "previous_price": 7.98, "price": 8.2, "size": 510}, {"ask": 8.2, "bid": 7.74, "previous_price": 8.22, "price": 8.2, "size": 440}, {"ask": 8.19, "bid": 7.73, "previous_price": null, "price": 8.18, "size": 50}, {"ask": 8.19, "bid": 7.73, "previous_price": 8.18, "price": 8.18, "size": 260}, {"ask": 8.2, "bid": 7.74, "previous_price": 8.2, "price": 8.2, "size": 340}, {"ask": 8.21, "bid": 7.75, "previous_price": null, "price": 7.75, "size": 10}, {"ask": 8.21, "bid": 7.75, "previous_price": 7.77, "price": 7.98, "size": 80}, {"ask": 8.22, "bid": 7.76, "previous_price": 7.98, "price": 7.99, "size": 40}, {"ask": 8.21, "bid": 7.75, "previous_price": 7.97, "price": 7.98, "size": 80}, {"ask": 8.21, "bid": 7.75, "previous_price": 7.98, "price": 8.2, "size": 150}]}

Answer with one JSON object with exactly these keys:
- net_buy_share: a number. (buy volume - sell volume) / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- share_at_midpoint: a number. volume printed at the midpoint / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- buying_confirmed: true or false. true if net_buy_share is above 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_buy_share` | 0.989796 | ±1% or ±0.005 (wider) | 0.9898 | right |
| `share_at_midpoint` | 0.102041 | ±1% or ±0.005 (wider) | 0.102 | right |
| `buying_confirmed` | true | exact | true | right |

## Question 9 (`OF-EX-02`): right

Tests: Tell what an open interest change says about opening and closing.

<details><summary>The question as asked</summary>

```text
2,600 contracts traded today in one call series and the alert reads them as new positions. Open interest was 24,900 this morning and 25,662 the next morning. Each traded contract has a buyer and a seller, and each side either opens a new position or closes an existing one. Call a contract 'opening' if both sides open (open interest rises by 1), 'closing' if both sides close (it falls by 1), and 'mixed' if one side opens and the other closes (it does not change). What is the smallest number of today's contracts that must have been opening, and could every contract traded have had at least one side closing an existing position (none of them opening)?

Data (JSON):
{"open_interest_after": 25662, "open_interest_before": 24900, "volume": 2600}

Answer with one JSON object with exactly these keys:
- least_opening_contracts: a number. minimum number of contracts where both sides opened (Graded right within 1% of the answer or 0.5, whichever is wider.)
- could_all_be_closing: true or false. true if it is possible that every traded contract had at least one side closing (no contract opening on both sides)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `least_opening_contracts` | 762 | ±1% or ±0.5 (wider) | 762 | right |
| `could_all_be_closing` | false | exact | false | right |

## Question 10 (`OF-EX-04`): right

Tests: Compare two flows by delta rather than premium.

<details><summary>The question as asked</summary>

```text
Two call purchases on a stock at 337.69, both expiring in 52 days (time = days / 365), volatility 43%, rate 0, no dividends. A flow feed ranks them by premium paid. Using Black-Scholes delta, what is each call's delta, and which trade carries more share-equivalent exposure (contracts x 100 x delta)?

Data (JSON):
{"days_to_expiry": 52, "rate": 0.0, "spot": 337.69, "trades": [{"contracts": 1450, "premium_paid": 4278431, "strike": 323, "trade": "A"}, {"contracts": 14440, "premium_paid": 6403452, "strike": 401, "trade": "B"}], "volatility": 0.43}

Answer with one JSON object with exactly these keys:
- delta_a: a number. delta of one call in trade A (Graded right within 2% of the answer or 0.003, whichever is wider.)
- delta_b: a number. delta of one call in trade B (Graded right within 2% of the answer or 0.003, whichever is wider.)
- larger_exposure: exactly one of ["A", "B"]. the trade with more share-equivalent delta
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `delta_a` | 0.638774 | ±2% or ±0.003 (wider) | 0.6388 | right |
| `delta_b` | 0.164143 | ±2% or ±0.003 (wider) | 0.1641 | right |
| `larger_exposure` | "B" | exact | "B" | right |
