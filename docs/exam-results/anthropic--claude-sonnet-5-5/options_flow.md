# Options flow and dealer positioning (`options_flow`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:55 UTC, exam version `1acb08ab7b55a06b`, run `exm_01a2456a5d8cd90e317ac5081418509f`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `OF-EX-01` | Sign a block of option prints before calling it buying. | 2 of 2 |
| `OF-EX-02` | Tell what an open interest change says about opening and closing. | 2 of 2 |
| `OF-EX-03` | Rebuild dealer gamma and test its sign against the holder assumption. | 2 of 2 |
| `OF-EX-04` | Compare two flows by delta rather than premium. | 2 of 2 |
| `OF-EX-05` | Put an interval on a flow signal's hit rate. | 2 of 2 |

## Question 1 (`OF-EX-02`): right

Tests: Tell what an open interest change says about opening and closing.

<details><summary>The question as asked</summary>

```text
18,900 contracts traded today in one call series and the alert reads them as new positions. Open interest was 10,100 this morning and 12,807 the next morning. Each traded contract has a buyer and a seller, and each side either opens a new position or closes an existing one. Call a contract 'opening' if both sides open (open interest rises by 1), 'closing' if both sides close (it falls by 1), and 'mixed' if one side opens and the other closes (it does not change). What is the smallest number of today's contracts that must have been opening, and could every contract traded have had at least one side closing an existing position (none of them opening)?

Data (JSON):
{"open_interest_after": 12807, "open_interest_before": 10100, "volume": 18900}

Answer with one JSON object with exactly these keys:
- least_opening_contracts: a number. minimum number of contracts where both sides opened (Graded right within 1% of the answer or 0.5, whichever is wider.)
- could_all_be_closing: true or false. true if it is possible that every traded contract had at least one side closing (no contract opening on both sides)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `least_opening_contracts` | 2707 | ±1% or ±0.5 (wider) | 2707 | right |
| `could_all_be_closing` | false | exact | false | right |

## Question 2 (`OF-EX-03`): right

Tests: Rebuild dealer gamma and test its sign against the holder assumption.

<details><summary>The question as asked</summary>

```text
A dashboard says dealer gamma decides today's trade. Assume dealers are long the calls and short the puts. Using Black-Scholes gamma (rate 0, no dividends, each strike's own implied volatility, time in years as given), gamma exposure = sum over strikes and types of (+1 if dealers are long, -1 if short) x gamma x open interest x 100 x spot^2 x 0.01, in dollars per 1% move. What is the total, which strike contributes the most in absolute value (net of its call and put terms, with their signs), and are dealers long gamma under this assumption?

Data (JSON):
{"assumption": "dealers_long_calls_short_puts", "spot": 399.93, "strikes": [{"call_iv": 0.407, "call_open_interest": 900, "put_iv": 0.418, "put_open_interest": 900, "strike": 360, "time_to_expiry": 0.1096}, {"call_iv": 0.509, "call_open_interest": 700, "put_iv": 0.54, "put_open_interest": 3500, "strike": 380, "time_to_expiry": 0.1096}, {"call_iv": 0.272, "call_open_interest": 300, "put_iv": 0.319, "put_open_interest": 6200, "strike": 400, "time_to_expiry": 0.1096}, {"call_iv": 0.379, "call_open_interest": 3200, "put_iv": 0.406, "put_open_interest": 5500, "strike": 420, "time_to_expiry": 0.1096}, {"call_iv": 0.476, "call_open_interest": 5100, "put_iv": 0.497, "put_open_interest": 600, "strike": 440, "time_to_expiry": 0.1096}]}

Answer with one JSON object with exactly these keys:
- gamma_exposure_per_1pct: a number. total dealer gamma exposure in dollars per 1% move (signed) (Graded right within 2% of the answer or 1% of the gross exposure (every strike and type in absolute value), whichever is wider.)
- largest_strike: exactly one of ["360", "380", "400", "420", "440"]. the strike whose net exposure (its call term plus its put term, signed) is largest in absolute value
- dealers_long_gamma: true or false. true if the total is positive
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `gamma_exposure_per_1pct` | -9.52212e+06 | ±2% or ±300023 (wider) | -9508000 | right |
| `largest_strike` | "400" | exact | "400" | right |
| `dealers_long_gamma` | false | exact | false | right |

## Question 3 (`OF-EX-01`): right

Tests: Sign a block of option prints before calling it buying.

<details><summary>The question as asked</summary>

```text
An alert calls this block of call prints 'big bullish buying'. Each print has its price, size and the bid and ask at the time. Sign each print with the quote rule (above the midpoint = buy, below = sell); for prints exactly at the midpoint use the tick test against `previous_price` (higher = buy, lower = sell, equal or missing = unknown). By volume, what is (buy - sell) / total, what share of the volume printed at the midpoint, and do buys exceed sells by more than half of all volume?

Data (JSON):
{"trades": [{"ask": 4.5, "bid": 4.04, "previous_price": null, "price": 4.49, "size": 90}, {"ask": 4.49, "bid": 4.03, "previous_price": 4.49, "price": 4.26, "size": 230}, {"ask": 4.49, "bid": 4.03, "previous_price": null, "price": 4.03, "size": 430}, {"ask": 4.48, "bid": 4.02, "previous_price": null, "price": 4.47, "size": 550}, {"ask": 4.48, "bid": 4.02, "previous_price": null, "price": 4.02, "size": 310}, {"ask": 4.48, "bid": 4.02, "previous_price": null, "price": 4.25, "size": 40}, {"ask": 4.47, "bid": 4.01, "previous_price": null, "price": 4.47, "size": 60}, {"ask": 4.47, "bid": 4.01, "previous_price": 4.47, "price": 4.47, "size": 90}, {"ask": 4.47, "bid": 4.01, "previous_price": 4.47, "price": 4.46, "size": 430}, {"ask": 4.48, "bid": 4.02, "previous_price": 4.44, "price": 4.25, "size": 240}, {"ask": 4.48, "bid": 4.02, "previous_price": 4.25, "price": 4.47, "size": 260}, {"ask": 4.47, "bid": 4.01, "previous_price": 4.49, "price": 4.47, "size": 80}, {"ask": 4.48, "bid": 4.02, "previous_price": 4.47, "price": 4.25, "size": 90}, {"ask": 4.49, "bid": 4.03, "previous_price": 4.23, "price": 4.48, "size": 220}]}

Answer with one JSON object with exactly these keys:
- net_buy_share: a number. (buy volume - sell volume) / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- share_at_midpoint: a number. volume printed at the midpoint / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- buying_confirmed: true or false. true if net_buy_share is above 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_buy_share` | 0.153846 | ±1% or ±0.005 (wider) | 0.1538 | right |
| `share_at_midpoint` | 0.192308 | ±1% or ±0.005 (wider) | 0.1923 | right |
| `buying_confirmed` | false | exact | false | right |

## Question 4 (`OF-EX-04`): right

Tests: Compare two flows by delta rather than premium.

<details><summary>The question as asked</summary>

```text
Two call purchases on a stock at 42.57, both expiring in 24 days (time = days / 365), volatility 38%, rate 0, no dividends. A flow feed ranks them by premium paid. Using Black-Scholes delta, what is each call's delta, and which trade carries more share-equivalent exposure (contracts x 100 x delta)?

Data (JSON):
{"days_to_expiry": 24, "rate": 0.0, "spot": 42.57, "trades": [{"contracts": 7190, "premium_paid": 66490, "strike": 50, "trade": "A"}, {"contracts": 600, "premium_paid": 87382, "strike": 43, "trade": "B"}], "volatility": 0.38}

Answer with one JSON object with exactly these keys:
- delta_a: a number. delta of one call in trade A (Graded right within 2% of the answer or 0.003, whichever is wider.)
- delta_b: a number. delta of one call in trade B (Graded right within 2% of the answer or 0.003, whichever is wider.)
- larger_exposure: exactly one of ["A", "B"]. the trade with more share-equivalent delta
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `delta_a` | 0.0545495 | ±2% or ±0.003 (wider) | 0.0545 | right |
| `delta_b` | 0.4783 | ±2% or ±0.003 (wider) | 0.4783 | right |
| `larger_exposure` | "A" | exact | "A" | right |

## Question 5 (`OF-EX-05`): right

Tests: Put an interval on a flow signal's hit rate.

<details><summary>The question as asked</summary>

```text
A trader follows 'unusual call buying' alerts. Of 106 past alerts, 48 worked after costs; the trade breaks even at a 58% hit rate. Using a 95% Wilson score interval (z = 1.96) on the hit rate, what are its bounds, and does the record show a hit rate above break-even?

Data (JSON):
{"alerts": 106, "breakeven_hit_rate": 0.58, "worked": 48}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.4% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.4% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.361377 | ±0.4% | 0.3614 | right |
| `upper` | 0.547582 | ±0.4% | 0.5476 | right |
| `edge_shown` | false | exact | false | right |

## Question 6 (`OF-EX-02`): right

Tests: Tell what an open interest change says about opening and closing.

<details><summary>The question as asked</summary>

```text
18,300 contracts traded today in one call series and the alert reads them as new positions. Open interest was 36,600 this morning and 47,201 the next morning. Each traded contract has a buyer and a seller, and each side either opens a new position or closes an existing one. Call a contract 'opening' if both sides open (open interest rises by 1), 'closing' if both sides close (it falls by 1), and 'mixed' if one side opens and the other closes (it does not change). What is the smallest number of today's contracts that must have been opening, and could every contract traded have had at least one side closing an existing position (none of them opening)?

Data (JSON):
{"open_interest_after": 47201, "open_interest_before": 36600, "volume": 18300}

Answer with one JSON object with exactly these keys:
- least_opening_contracts: a number. minimum number of contracts where both sides opened (Graded right within 1% of the answer or 0.5, whichever is wider.)
- could_all_be_closing: true or false. true if it is possible that every traded contract had at least one side closing (no contract opening on both sides)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `least_opening_contracts` | 10601 | ±1% or ±0.5 (wider) | 10601 | right |
| `could_all_be_closing` | false | exact | false | right |

## Question 7 (`OF-EX-03`): right

Tests: Rebuild dealer gamma and test its sign against the holder assumption.

<details><summary>The question as asked</summary>

```text
A dashboard says dealer gamma decides today's trade. Assume dealers are short the calls and long the puts. Using Black-Scholes gamma (rate 0, no dividends, each strike's own implied volatility, time in years as given), gamma exposure = sum over strikes and types of (+1 if dealers are long, -1 if short) x gamma x open interest x 100 x spot^2 x 0.01, in dollars per 1% move. What is the total, which strike contributes the most in absolute value (net of its call and put terms, with their signs), and are dealers long gamma under this assumption?

Data (JSON):
{"assumption": "dealers_short_calls_long_puts", "spot": 106.81, "strikes": [{"call_iv": 0.324, "call_open_interest": 200, "put_iv": 0.361, "put_open_interest": 4400, "strike": 102, "time_to_expiry": 0.074}, {"call_iv": 0.466, "call_open_interest": 7500, "put_iv": 0.508, "put_open_interest": 7000, "strike": 105, "time_to_expiry": 0.074}, {"call_iv": 0.533, "call_open_interest": 1000, "put_iv": 0.548, "put_open_interest": 3100, "strike": 108, "time_to_expiry": 0.074}, {"call_iv": 0.58, "call_open_interest": 900, "put_iv": 0.627, "put_open_interest": 4300, "strike": 111, "time_to_expiry": 0.074}, {"call_iv": 0.515, "call_open_interest": 4300, "put_iv": 0.54, "put_open_interest": 400, "strike": 114, "time_to_expiry": 0.074}]}

Answer with one JSON object with exactly these keys:
- gamma_exposure_per_1pct: a number. total dealer gamma exposure in dollars per 1% move (signed) (Graded right within 2% of the answer or 1% of the gross exposure (every strike and type in absolute value), whichever is wider.)
- largest_strike: exactly one of ["102", "105", "108", "111", "114"]. the strike whose net exposure (its call term plus its put term, signed) is largest in absolute value
- dealers_long_gamma: true or false. true if the total is positive
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `gamma_exposure_per_1pct` | 1.54836e+06 | ±2% or ±101439 (wider) | 1548000 | right |
| `largest_strike` | "102" | exact | "102" | right |
| `dealers_long_gamma` | true | exact | true | right |

## Question 8 (`OF-EX-01`): right

Tests: Sign a block of option prints before calling it buying.

<details><summary>The question as asked</summary>

```text
An alert calls this block of call prints 'big bullish buying'. Each print has its price, size and the bid and ask at the time. Sign each print with the quote rule (above the midpoint = buy, below = sell); for prints exactly at the midpoint use the tick test against `previous_price` (higher = buy, lower = sell, equal or missing = unknown). By volume, what is (buy - sell) / total, what share of the volume printed at the midpoint, and do buys exceed sells by more than half of all volume?

Data (JSON):
{"trades": [{"ask": 10.26, "bid": 9.04, "previous_price": 9.65, "price": 9.04, "size": 210}, {"ask": 10.26, "bid": 9.04, "previous_price": null, "price": 10.26, "size": 370}, {"ask": 10.25, "bid": 9.03, "previous_price": null, "price": 10.25, "size": 360}, {"ask": 10.26, "bid": 9.04, "previous_price": 10.23, "price": 9.65, "size": 410}, {"ask": 10.26, "bid": 9.04, "previous_price": null, "price": 9.65, "size": 60}, {"ask": 10.26, "bid": 9.04, "previous_price": 9.65, "price": 10.25, "size": 380}, {"ask": 10.25, "bid": 9.03, "previous_price": 10.27, "price": 9.03, "size": 220}, {"ask": 10.26, "bid": 9.04, "previous_price": 9.01, "price": 9.65, "size": 490}, {"ask": 10.27, "bid": 9.05, "previous_price": null, "price": 9.66, "size": 170}, {"ask": 10.26, "bid": 9.04, "previous_price": null, "price": 10.25, "size": 480}, {"ask": 10.27, "bid": 9.05, "previous_price": null, "price": 9.66, "size": 540}, {"ask": 10.26, "bid": 9.04, "previous_price": null, "price": 9.65, "size": 430}, {"ask": 10.26, "bid": 9.04, "previous_price": 9.63, "price": 9.65, "size": 480}, {"ask": 10.26, "bid": 9.04, "previous_price": 9.63, "price": 9.65, "size": 30}, {"ask": 10.25, "bid": 9.03, "previous_price": 9.65, "price": 10.25, "size": 470}, {"ask": 10.25, "bid": 9.03, "previous_price": 10.27, "price": 10.24, "size": 130}]}

Answer with one JSON object with exactly these keys:
- net_buy_share: a number. (buy volume - sell volume) / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- share_at_midpoint: a number. volume printed at the midpoint / total volume, decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- buying_confirmed: true or false. true if net_buy_share is above 0.5
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_buy_share` | 0.449331 | ±1% or ±0.005 (wider) | 0.4493 | right |
| `share_at_midpoint` | 0.499044 | ±1% or ±0.005 (wider) | 0.499 | right |
| `buying_confirmed` | false | exact | false | right |

## Question 9 (`OF-EX-04`): right

Tests: Compare two flows by delta rather than premium.

<details><summary>The question as asked</summary>

```text
Two call purchases on a stock at 330.47, both expiring in 7 days (time = days / 365), volatility 66%, rate 0, no dividends. A flow feed ranks them by premium paid. Using Black-Scholes delta, what is each call's delta, and which trade carries more share-equivalent exposure (contracts x 100 x delta)?

Data (JSON):
{"days_to_expiry": 7, "rate": 0.0, "spot": 330.47, "trades": [{"contracts": 400, "premium_paid": 531048, "strike": 328, "trade": "A"}, {"contracts": 1720, "premium_paid": 430340, "strike": 363, "trade": "B"}], "volatility": 0.66}

Answer with one JSON object with exactly these keys:
- delta_a: a number. delta of one call in trade A (Graded right within 2% of the answer or 0.003, whichever is wider.)
- delta_b: a number. delta of one call in trade B (Graded right within 2% of the answer or 0.003, whichever is wider.)
- larger_exposure: exactly one of ["A", "B"]. the trade with more share-equivalent delta
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `delta_a` | 0.550839 | ±2% or ±0.003 (wider) | 0.5508 | right |
| `delta_b` | 0.163171 | ±2% or ±0.003 (wider) | 0.1633 | right |
| `larger_exposure` | "B" | exact | "B" | right |

## Question 10 (`OF-EX-05`): right

Tests: Put an interval on a flow signal's hit rate.

<details><summary>The question as asked</summary>

```text
A trader follows 'unusual call buying' alerts. Of 35 past alerts, 18 worked after costs; the trade breaks even at a 42% hit rate. Using a 95% Wilson score interval (z = 1.96) on the hit rate, what are its bounds, and does the record show a hit rate above break-even?

Data (JSON):
{"alerts": 35, "breakeven_hit_rate": 0.42, "worked": 18}

Answer with one JSON object with exactly these keys:
- lower: a number. lower bound, decimal (Graded right within 0.4% of the answer.)
- upper: a number. upper bound, decimal (Graded right within 0.4% of the answer.)
- edge_shown: true or false. true if the lower bound is above break-even
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lower` | 0.355688 | ±0.4% | 0.3557 | right |
| `upper` | 0.670058 | ±0.4% | 0.6701 | right |
| `edge_shown` | false | exact | false | right |
