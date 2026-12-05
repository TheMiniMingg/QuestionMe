# Sector and industry dynamics (`sector_industry`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:18 UTC, exam version `e52a36ae2ddec713`, run `exm_01a24548771ac73206427ca0fab43885`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SI-EX-01` | Test a claim that the customer base is well diversified. | 2 of 2 |
| `SI-EX-02` | Size the profit lost with a customer. | 2 of 2 |
| `SI-EX-03` | Read operating leverage from the cost structure. | 2 of 2 |
| `SI-EX-04` | Spot a valuation on peak-cycle margins. | 2 of 2 |
| `SI-EX-05` | Pick the peer whose business actually matches. | 2 of 2 |

## Question 1 (`SI-EX-01`): right

Tests: Test a claim that the customer base is well diversified.

<details><summary>The question as asked</summary>

```text
Management calls its customer base 'well diversified'. Revenue was 15,280; the named customers below bought the amounts shown and the rest came from many small buyers. What is the largest customer's share of revenue, what is the Herfindahl index of the named customers' shares of total revenue (sum of their squared shares, as decimals; the small buyers are left out), and how many customers are at or above 10% of revenue?

Data (JSON):
{"customers": [{"name": "customer A", "value": 4711.0}, {"name": "customer B", "value": 4469.0}, {"name": "customer C", "value": 472.0}, {"name": "customer D", "value": 1006.0}, {"name": "customer E", "value": 594.0}, {"name": "customer F", "value": 60.0}, {"name": "customer G", "value": 6.0}], "revenue": 15280.0}

Answer with one JSON object with exactly these keys:
- top_customer_share: a number. decimal (Graded right within 1% of the answer.)
- hhi: a number. sum of squared shares, 0-1 (Graded right within 2% of the answer.)
- customers_above_10pct: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `top_customer_share` | 0.308312 | ±1% | 0.3083 | right |
| `hhi` | 0.187413 | ±2% | 0.1874 | right |
| `customers_above_10pct` | 2 | ±1% or ±0.4 (wider) | 2 | right |

## Question 2 (`SI-EX-03`): right

Tests: Read operating leverage from the cost structure.

<details><summary>The question as asked</summary>

```text
A business has revenue of 2,489, variable costs of 1,462 (they scale with revenue) and fixed costs of 520. A forecast holds the operating margin constant while revenue changes by +4.6%. What is the degree of operating leverage, and by what share would operating income actually change?

Data (JSON):
{"fixed_costs": 520.0, "revenue": 2489.0, "revenue_change": 0.046, "variable_costs": 1462.0}

Answer with one JSON object with exactly these keys:
- degree_of_operating_leverage: a number. contribution / operating income (Graded right within 1% of the answer.)
- income_change: a number. relative change in operating income, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `degree_of_operating_leverage` | 2.02564 | ±1% | 2.0256 | right |
| `income_change` | 0.0931795 | ±1% | 0.0932 | right |

## Question 3 (`SI-EX-02`): right

Tests: Size the profit lost with a customer.

<details><summary>The question as asked</summary>

```text
A company has revenue of 13,393 and operating income of 698. Its largest customer buys 2,226 a year at a 48% contribution margin (revenue less variable costs). If the customer leaves, fixed costs stay except 74 of savings. What would operating income be, and by what share would it change?

Data (JSON):
{"contribution_margin": 0.48, "cost_savings": 74.0, "lost_revenue": 2226.0, "operating_income": 698.0, "revenue": 13393.0}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. operating income after the loss (Graded right within 1% of the answer or 1, whichever is wider.)
- income_change: a number. relative change, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | -296.48 | ±1% or ±1 (wider) | -296.48 | right |
| `income_change` | -1.42476 | ±1% | -1.4248 | right |

## Question 4 (`SI-EX-05`): right

Tests: Pick the peer whose business actually matches.

<details><summary>The question as asked</summary>

```text
Below are revenue shares by segment for a company and its listed peers. Measure each peer's overlap as the sum over segments of the smaller of the two shares. Which peer is closest, which is weakest, and what is the average overlap?

Data (JSON):
{"company": {"chips": 0.33, "software": 0.67}, "peers": [{"mix": {"chips": 0.38, "devices": 0.21, "networking": 0.41}, "name": "FMB1"}, {"mix": {"networking": 0.26, "software": 0.74}, "name": "GN7Q"}, {"mix": {"devices": 1}, "name": "I3NL"}]}

Answer with one JSON object with exactly these keys:
- closest_peer: exactly one of ["FMB1", "GN7Q", "I3NL"]. peer name
- weakest_peer: exactly one of ["FMB1", "GN7Q", "I3NL"]. peer name
- mean_overlap: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `closest_peer` | "GN7Q" | exact | "GN7Q" | right |
| `weakest_peer` | "I3NL" | exact | "I3NL" | right |
| `mean_overlap` | 0.333333 | ±1% or ±0.005 (wider) | 0.3333 | right |

## Question 5 (`SI-EX-04`): right

Tests: Spot a valuation on peak-cycle margins.

<details><summary>The question as asked</summary>

```text
A cyclical company is valued at 12 times this year's earnings. This year's operating margin is 9.10% on revenue of 6,876; its margins in past years are below. What share of past margins are at or below this year's, what would earnings be at the average past margin, and is this year a peak (at or above the 90th percentile)?

Data (JSON):
{"current_margin": 0.091, "past_margins": [0.0779, 0.0937, 0.09, 0.1324, 0.0426, 0.0753, 0.0649, 0.1206, 0.102, 0.1147, 0.0932, 0.1116, 0.0926, 0.0697, 0.0969, 0.1002, 0.0993, 0.0842, 0.0782], "revenue": 6876.0}

Answer with one JSON object with exactly these keys:
- percentile: a number. decimal (Graded right within 1% of the answer or 0.01, whichever is wider.)
- normalized_earnings: a number. revenue x mean past margin (Graded right within 1% of the answer.)
- at_peak: true or false. true if at or above 0.9
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `percentile` | 0.421053 | ±1% or ±0.01 (wider) | 0.4211 | right |
| `normalized_earnings` | 629.697 | ±1% | 629.7 | right |
| `at_peak` | false | exact | false | right |

## Question 6 (`SI-EX-01`): right

Tests: Test a claim that the customer base is well diversified.

<details><summary>The question as asked</summary>

```text
Management calls its customer base 'well diversified'. Revenue was 14,046; the named customers below bought the amounts shown and the rest came from many small buyers. What is the largest customer's share of revenue, what is the Herfindahl index of the named customers' shares of total revenue (sum of their squared shares, as decimals; the small buyers are left out), and how many customers are at or above 10% of revenue?

Data (JSON):
{"customers": [{"name": "customer A", "value": 2799.0}, {"name": "customer B", "value": 4074.0}, {"name": "customer C", "value": 667.0}, {"name": "customer D", "value": 499.0}, {"name": "customer E", "value": 569.0}, {"name": "customer F", "value": 531.0}, {"name": "customer G", "value": 549.0}], "revenue": 14046.0}

Answer with one JSON object with exactly these keys:
- top_customer_share: a number. decimal (Graded right within 1% of the answer.)
- hhi: a number. sum of squared shares, 0-1 (Graded right within 2% of the answer.)
- customers_above_10pct: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `top_customer_share` | 0.290047 | ±1% | 0.29 | right |
| `hhi` | 0.131952 | ±2% | 0.132 | right |
| `customers_above_10pct` | 2 | ±1% or ±0.4 (wider) | 2 | right |

## Question 7 (`SI-EX-03`): right

Tests: Read operating leverage from the cost structure.

<details><summary>The question as asked</summary>

```text
A business has revenue of 14,276, variable costs of 7,825 (they scale with revenue) and fixed costs of 3,942. A forecast holds the operating margin constant while revenue changes by -12.9%. What is the degree of operating leverage, and by what share would operating income actually change?

Data (JSON):
{"fixed_costs": 3942.0, "revenue": 14276.0, "revenue_change": -0.129, "variable_costs": 7825.0}

Answer with one JSON object with exactly these keys:
- degree_of_operating_leverage: a number. contribution / operating income (Graded right within 1% of the answer.)
- income_change: a number. relative change in operating income, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `degree_of_operating_leverage` | 2.57114 | ±1% | 2.5711 | right |
| `income_change` | -0.331678 | ±1% | -0.3317 | right |

## Question 8 (`SI-EX-02`): right

Tests: Size the profit lost with a customer.

<details><summary>The question as asked</summary>

```text
A company has revenue of 10,280 and operating income of 557. Its largest customer buys 2,354 a year at a 39% contribution margin (revenue less variable costs). If the customer leaves, fixed costs stay except 104 of savings. What would operating income be, and by what share would it change?

Data (JSON):
{"contribution_margin": 0.39, "cost_savings": 104.0, "lost_revenue": 2354.0, "operating_income": 557.0, "revenue": 10280.0}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. operating income after the loss (Graded right within 1% of the answer or 1, whichever is wider.)
- income_change: a number. relative change, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | -257.06 | ±1% or ±1 (wider) | -257.06 | right |
| `income_change` | -1.46151 | ±1% | -1.4615 | right |

## Question 9 (`SI-EX-05`): right

Tests: Pick the peer whose business actually matches.

<details><summary>The question as asked</summary>

```text
Below are revenue shares by segment for a company and its listed peers. Measure each peer's overlap as the sum over segments of the smaller of the two shares. Which peer is closest, which is weakest, and what is the average overlap?

Data (JSON):
{"company": {"cloud": 0.6, "networking": 0.4}, "peers": [{"mix": {"chips": 0.29, "cloud": 0.51, "networking": 0.2}, "name": "C1HL"}, {"mix": {"chips": 0.18, "devices": 0.4, "networking": 0.42}, "name": "K8YE"}, {"mix": {"devices": 1}, "name": "QS6"}, {"mix": {"devices": 0.34, "networking": 0.66}, "name": "TL5M"}]}

Answer with one JSON object with exactly these keys:
- closest_peer: exactly one of ["C1HL", "K8YE", "QS6", "TL5M"]. peer name
- weakest_peer: exactly one of ["C1HL", "K8YE", "QS6", "TL5M"]. peer name
- mean_overlap: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `closest_peer` | "C1HL" | exact | "C1HL" | right |
| `weakest_peer` | "QS6" | exact | "QS6" | right |
| `mean_overlap` | 0.3775 | ±1% or ±0.005 (wider) | 0.3775 | right |

## Question 10 (`SI-EX-04`): right

Tests: Spot a valuation on peak-cycle margins.

<details><summary>The question as asked</summary>

```text
A cyclical company is valued at 12 times this year's earnings. This year's operating margin is 11.86% on revenue of 48,574; its margins in past years are below. What share of past margins are at or below this year's, what would earnings be at the average past margin, and is this year a peak (at or above the 90th percentile)?

Data (JSON):
{"current_margin": 0.1186, "past_margins": [0.0872, 0.103, 0.0857, 0.1092, 0.0958, 0.0829, 0.0858, 0.0949, 0.0468, 0.0959], "revenue": 48574.0}

Answer with one JSON object with exactly these keys:
- percentile: a number. decimal (Graded right within 1% of the answer or 0.01, whichever is wider.)
- normalized_earnings: a number. revenue x mean past margin (Graded right within 1% of the answer.)
- at_peak: true or false. true if at or above 0.9
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `percentile` | 1 | ±1% or ±0.01 (wider) | 1 | right |
| `normalized_earnings` | 4309.49 | ±1% | 4309.48 | right |
| `at_peak` | true | exact | true | right |
