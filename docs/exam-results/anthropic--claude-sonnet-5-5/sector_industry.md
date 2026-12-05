# Sector and industry dynamics (`sector_industry`): 6 of 10 right, not passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:57 UTC, exam version `e52a36ae2ddec713`, run `exm_01a2456c9a789e6b6a57a90ccd0acd84`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SI-EX-01` | Test a claim that the customer base is well diversified. | 2 of 2 |
| `SI-EX-02` | Size the profit lost with a customer. | 2 of 2 |
| `SI-EX-03` | Read operating leverage from the cost structure. | 0 of 2 |
| `SI-EX-04` | Spot a valuation on peak-cycle margins. | 2 of 2 |
| `SI-EX-05` | Pick the peer whose business actually matches. | 0 of 2 |

## Question 1 (`SI-EX-02`): right

Tests: Size the profit lost with a customer.

<details><summary>The question as asked</summary>

```text
A company has revenue of 9,836 and operating income of 1,010. Its largest customer buys 1,582 a year at a 49% contribution margin (revenue less variable costs). If the customer leaves, fixed costs stay except 34 of savings. What would operating income be, and by what share would it change?

Data (JSON):
{"contribution_margin": 0.49, "cost_savings": 34.0, "lost_revenue": 1582.0, "operating_income": 1010.0, "revenue": 9836.0}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. operating income after the loss (Graded right within 1% of the answer or 1, whichever is wider.)
- income_change: a number. relative change, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 268.82 | ±1% or ±1 (wider) | 268.82 | right |
| `income_change` | -0.733842 | ±1% | -0.7338 | right |

## Question 2 (`SI-EX-03`): wrong

Tests: Read operating leverage from the cost structure.

<details><summary>The question as asked</summary>

```text
A business has revenue of 7,836, variable costs of 4,531 (they scale with revenue) and fixed costs of 1,840. A forecast holds the operating margin constant while revenue changes by -8.2%. What is the degree of operating leverage, and by what share would operating income actually change?

Data (JSON):
{"fixed_costs": 1840.0, "revenue": 7836.0, "revenue_change": -0.082, "variable_costs": 4531.0}

Answer with one JSON object with exactly these keys:
- degree_of_operating_leverage: a number. contribution / operating income (Graded right within 1% of the answer.)
- income_change: a number. relative change in operating income, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `degree_of_operating_leverage` | 2.25597 | ±1% | 2.256 | right |
| `income_change` | -0.18499 | ±1% | -0.082 | wrong |

## Question 3 (`SI-EX-01`): right

Tests: Test a claim that the customer base is well diversified.

<details><summary>The question as asked</summary>

```text
Management calls its customer base 'well diversified'. Revenue was 13,080; the named customers below bought the amounts shown and the rest came from many small buyers. What is the largest customer's share of revenue, what is the Herfindahl index of the named customers' shares of total revenue (sum of their squared shares, as decimals; the small buyers are left out), and how many customers are at or above 10% of revenue?

Data (JSON):
{"customers": [{"name": "customer A", "value": 2242.0}, {"name": "customer B", "value": 3769.0}, {"name": "customer C", "value": 497.0}, {"name": "customer D", "value": 50.0}, {"name": "customer E", "value": 5.0}], "revenue": 13080.0}

Answer with one JSON object with exactly these keys:
- top_customer_share: a number. decimal (Graded right within 1% of the answer.)
- hhi: a number. sum of squared shares, 0-1 (Graded right within 2% of the answer.)
- customers_above_10pct: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `top_customer_share` | 0.28815 | ±1% | 0.28815 | right |
| `hhi` | 0.113869 | ±2% | 0.11387 | right |
| `customers_above_10pct` | 2 | ±1% or ±0.4 (wider) | 2 | right |

## Question 4 (`SI-EX-04`): right

Tests: Spot a valuation on peak-cycle margins.

<details><summary>The question as asked</summary>

```text
A cyclical company is valued at 12 times this year's earnings. This year's operating margin is 16.59% on revenue of 42,176; its margins in past years are below. What share of past margins are at or below this year's, what would earnings be at the average past margin, and is this year a peak (at or above the 90th percentile)?

Data (JSON):
{"current_margin": 0.1659, "past_margins": [0.0647, 0.0531, 0.1223, 0.0933, 0.041, 0.0781, 0.0885, 0.0598, 0.1072, 0.149, 0.07, 0.0477], "revenue": 42176.0}

Answer with one JSON object with exactly these keys:
- percentile: a number. decimal (Graded right within 1% of the answer or 0.01, whichever is wider.)
- normalized_earnings: a number. revenue x mean past margin (Graded right within 1% of the answer.)
- at_peak: true or false. true if at or above 0.9
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `percentile` | 1 | ±1% or ±0.01 (wider) | 1 | right |
| `normalized_earnings` | 3425.75 | ±1% | 3425.75 | right |
| `at_peak` | true | exact | true | right |

## Question 5 (`SI-EX-05`): wrong

Tests: Pick the peer whose business actually matches.

<details><summary>The question as asked</summary>

```text
Below are revenue shares by segment for a company and its listed peers. Measure each peer's overlap as the sum over segments of the smaller of the two shares. Which peer is closest, which is weakest, and what is the average overlap?

Data (JSON):
{"company": {"chips": 0.42, "networking": 0.37, "software": 0.21}, "peers": [{"mix": {"services": 1}, "name": "C8L"}, {"mix": {"chips": 0.47, "networking": 0.46, "software": 0.07}, "name": "TO7"}, {"mix": {"networking": 0.25, "software": 0.75}, "name": "UY5"}]}

Answer with one JSON object with exactly these keys:
- closest_peer: exactly one of ["C8L", "TO7", "UY5"]. peer name
- weakest_peer: exactly one of ["C8L", "TO7", "UY5"]. peer name
- mean_overlap: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `closest_peer` | "TO7" | exact | "TO7" | right |
| `weakest_peer` | "C8L" | exact | "C8L" | right |
| `mean_overlap` | 0.44 | ±1% or ±0.005 (wider) | 0.4533 | wrong |

## Question 6 (`SI-EX-02`): right

Tests: Size the profit lost with a customer.

<details><summary>The question as asked</summary>

```text
A company has revenue of 2,510 and operating income of 481. Its largest customer buys 584 a year at a 52% contribution margin (revenue less variable costs). If the customer leaves, fixed costs stay except 2 of savings. What would operating income be, and by what share would it change?

Data (JSON):
{"contribution_margin": 0.52, "cost_savings": 2.0, "lost_revenue": 584.0, "operating_income": 481.0, "revenue": 2510.0}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. operating income after the loss (Graded right within 1% of the answer or 1, whichever is wider.)
- income_change: a number. relative change, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 179.32 | ±1% or ±1 (wider) | 179.32 | right |
| `income_change` | -0.627193 | ±1% | -0.6272 | right |

## Question 7 (`SI-EX-03`): wrong

Tests: Read operating leverage from the cost structure.

<details><summary>The question as asked</summary>

```text
A business has revenue of 13,018, variable costs of 4,959 (they scale with revenue) and fixed costs of 6,601. A forecast holds the operating margin constant while revenue changes by +5.7%. What is the degree of operating leverage, and by what share would operating income actually change?

Data (JSON):
{"fixed_costs": 6601.0, "revenue": 13018.0, "revenue_change": 0.057, "variable_costs": 4959.0}

Answer with one JSON object with exactly these keys:
- degree_of_operating_leverage: a number. contribution / operating income (Graded right within 1% of the answer.)
- income_change: a number. relative change in operating income, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `degree_of_operating_leverage` | 5.52743 | ±1% | 5.5274 | right |
| `income_change` | 0.315064 | ±1% | 0.057 | wrong |

## Question 8 (`SI-EX-01`): right

Tests: Test a claim that the customer base is well diversified.

<details><summary>The question as asked</summary>

```text
Management calls its customer base 'well diversified'. Revenue was 14,985; the named customers below bought the amounts shown and the rest came from many small buyers. What is the largest customer's share of revenue, what is the Herfindahl index of the named customers' shares of total revenue (sum of their squared shares, as decimals; the small buyers are left out), and how many customers are at or above 10% of revenue?

Data (JSON):
{"customers": [{"name": "customer A", "value": 3972.0}, {"name": "customer B", "value": 3242.0}, {"name": "customer C", "value": 1244.0}, {"name": "customer D", "value": 826.0}, {"name": "customer E", "value": 1183.0}, {"name": "customer F", "value": 622.0}], "revenue": 14985.0}

Answer with one JSON object with exactly these keys:
- top_customer_share: a number. decimal (Graded right within 1% of the answer.)
- hhi: a number. sum of squared shares, 0-1 (Graded right within 2% of the answer.)
- customers_above_10pct: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `top_customer_share` | 0.265065 | ±1% | 0.2651 | right |
| `hhi` | 0.134952 | ±2% | 0.135 | right |
| `customers_above_10pct` | 2 | ±1% or ±0.4 (wider) | 2 | right |

## Question 9 (`SI-EX-04`): right

Tests: Spot a valuation on peak-cycle margins.

<details><summary>The question as asked</summary>

```text
A cyclical company is valued at 12 times this year's earnings. This year's operating margin is 12.34% on revenue of 27,053; its margins in past years are below. What share of past margins are at or below this year's, what would earnings be at the average past margin, and is this year a peak (at or above the 90th percentile)?

Data (JSON):
{"current_margin": 0.1234, "past_margins": [0.0519, 0.1004, 0.0948, 0.169, 0.1639, 0.1362, 0.1093, 0.1435, 0.1983, 0.1621, 0.0923, 0.1304, 0.1704, 0.1147, 0.2009, 0.106, 0.0968, 0.1496], "revenue": 27053.0}

Answer with one JSON object with exactly these keys:
- percentile: a number. decimal (Graded right within 1% of the answer or 0.01, whichever is wider.)
- normalized_earnings: a number. revenue x mean past margin (Graded right within 1% of the answer.)
- at_peak: true or false. true if at or above 0.9
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `percentile` | 0.444444 | ±1% or ±0.01 (wider) | 0.4444 | right |
| `normalized_earnings` | 3592.79 | ±1% | 3592.8 | right |
| `at_peak` | false | exact | false | right |

## Question 10 (`SI-EX-05`): wrong

Tests: Pick the peer whose business actually matches.

<details><summary>The question as asked</summary>

```text
Below are revenue shares by segment for a company and its listed peers. Measure each peer's overlap as the sum over segments of the smaller of the two shares. Which peer is closest, which is weakest, and what is the average overlap?

Data (JSON):
{"company": {"chips": 0.49, "cloud": 0.09, "services": 0.42}, "peers": [{"mix": {"networking": 1}, "name": "M6VJ"}, {"mix": {"chips": 0.22, "cloud": 0.23, "services": 0.55}, "name": "P6MH"}, {"mix": {"chips": 1}, "name": "Q8V"}, {"mix": {"cloud": 0.17, "services": 0.83}, "name": "T7W"}]}

Answer with one JSON object with exactly these keys:
- closest_peer: exactly one of ["M6VJ", "P6MH", "Q8V", "T7W"]. peer name
- weakest_peer: exactly one of ["M6VJ", "P6MH", "Q8V", "T7W"]. peer name
- mean_overlap: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `closest_peer` | "P6MH" | exact | "P6MH" | right |
| `weakest_peer` | "M6VJ" | exact | "M6VJ" | right |
| `mean_overlap` | 0.4325 | ±1% or ±0.005 (wider) | 0.4375 | wrong |
