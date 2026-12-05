# Sector and industry dynamics (`sector_industry`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:57 UTC, exam version `e52a36ae2ddec713`, run `exm_01a2456c35c2adfea6f2c9ce5c0e85aa`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SI-EX-01` | Test a claim that the customer base is well diversified. | 2 of 2 |
| `SI-EX-02` | Size the profit lost with a customer. | 2 of 2 |
| `SI-EX-03` | Read operating leverage from the cost structure. | 2 of 2 |
| `SI-EX-04` | Spot a valuation on peak-cycle margins. | 2 of 2 |
| `SI-EX-05` | Pick the peer whose business actually matches. | 2 of 2 |

## Question 1 (`SI-EX-03`): right

Tests: Read operating leverage from the cost structure.

<details><summary>The question as asked</summary>

```text
A business has revenue of 8,331, variable costs of 3,050 (they scale with revenue) and fixed costs of 2,755. A forecast holds the operating margin constant while revenue changes by -14.1%. What is the degree of operating leverage, and by what share would operating income actually change?

Data (JSON):
{"fixed_costs": 2755.0, "revenue": 8331.0, "revenue_change": -0.141, "variable_costs": 3050.0}

Answer with one JSON object with exactly these keys:
- degree_of_operating_leverage: a number. contribution / operating income (Graded right within 1% of the answer.)
- income_change: a number. relative change in operating income, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `degree_of_operating_leverage` | 2.09066 | ±1% | 2.09066 | right |
| `income_change` | -0.294783 | ±1% | -0.294783 | right |

## Question 2 (`SI-EX-05`): right

Tests: Pick the peer whose business actually matches.

<details><summary>The question as asked</summary>

```text
Below are revenue shares by segment for a company and its listed peers. Measure each peer's overlap as the sum over segments of the smaller of the two shares. Which peer is closest, which is weakest, and what is the average overlap?

Data (JSON):
{"company": {"chips": 0.57, "services": 0.43}, "peers": [{"mix": {"services": 1}, "name": "C3L"}, {"mix": {"devices": 0.36, "services": 0.14, "software": 0.5}, "name": "C3N"}, {"mix": {"chips": 1}, "name": "FMY4"}, {"mix": {"chips": 0.45, "services": 0.55}, "name": "N7F"}, {"mix": {"services": 1}, "name": "TJ4"}]}

Answer with one JSON object with exactly these keys:
- closest_peer: exactly one of ["C3L", "C3N", "FMY4", "N7F", "TJ4"]. peer name
- weakest_peer: exactly one of ["C3L", "C3N", "FMY4", "N7F", "TJ4"]. peer name
- mean_overlap: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `closest_peer` | "N7F" | exact | "N7F" | right |
| `weakest_peer` | "C3N" | exact | "C3N" | right |
| `mean_overlap` | 0.49 | ±1% or ±0.005 (wider) | 0.49 | right |

## Question 3 (`SI-EX-01`): right

Tests: Test a claim that the customer base is well diversified.

<details><summary>The question as asked</summary>

```text
Management calls its customer base 'well diversified'. Revenue was 12,737; the named customers below bought the amounts shown and the rest came from many small buyers. What is the largest customer's share of revenue, what is the Herfindahl index of the named customers' shares of total revenue (sum of their squared shares, as decimals; the small buyers are left out), and how many customers are at or above 10% of revenue?

Data (JSON):
{"customers": [{"name": "customer A", "value": 2364.0}, {"name": "customer B", "value": 3132.0}, {"name": "customer C", "value": 295.0}, {"name": "customer D", "value": 598.0}, {"name": "customer E", "value": 1145.0}, {"name": "customer F", "value": 901.0}, {"name": "customer G", "value": 640.0}], "revenue": 12737.0}

Answer with one JSON object with exactly these keys:
- top_customer_share: a number. decimal (Graded right within 1% of the answer.)
- hhi: a number. sum of squared shares, 0-1 (Graded right within 2% of the answer.)
- customers_above_10pct: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `top_customer_share` | 0.245898 | ±1% | 0.2459 | right |
| `hhi` | 0.113264 | ±2% | 0.1133 | right |
| `customers_above_10pct` | 2 | ±1% or ±0.4 (wider) | 2 | right |

## Question 4 (`SI-EX-02`): right

Tests: Size the profit lost with a customer.

<details><summary>The question as asked</summary>

```text
A company has revenue of 6,206 and operating income of 980. Its largest customer buys 1,184 a year at a 42% contribution margin (revenue less variable costs). If the customer leaves, fixed costs stay except 37 of savings. What would operating income be, and by what share would it change?

Data (JSON):
{"contribution_margin": 0.42, "cost_savings": 37.0, "lost_revenue": 1184.0, "operating_income": 980.0, "revenue": 6206.0}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. operating income after the loss (Graded right within 1% of the answer or 1, whichever is wider.)
- income_change: a number. relative change, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 519.72 | ±1% or ±1 (wider) | 519.72 | right |
| `income_change` | -0.469673 | ±1% | -0.4697 | right |

## Question 5 (`SI-EX-04`): right

Tests: Spot a valuation on peak-cycle margins.

<details><summary>The question as asked</summary>

```text
A cyclical company is valued at 12 times this year's earnings. This year's operating margin is 7.33% on revenue of 10,575; its margins in past years are below. What share of past margins are at or below this year's, what would earnings be at the average past margin, and is this year a peak (at or above the 90th percentile)?

Data (JSON):
{"current_margin": 0.0733, "past_margins": [0.0823, 0.0557, 0.0797, 0.1245, 0.0569, 0.0746, 0.0908, 0.1342, 0.0913, 0.0491, 0.0398, 0.1023, 0.0865, 0.0775, 0.0474, 0.0811, 0.041], "revenue": 10575.0}

Answer with one JSON object with exactly these keys:
- percentile: a number. decimal (Graded right within 1% of the answer or 0.01, whichever is wider.)
- normalized_earnings: a number. revenue x mean past margin (Graded right within 1% of the answer.)
- at_peak: true or false. true if at or above 0.9
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `percentile` | 0.352941 | ±1% or ±0.01 (wider) | 0.3529 | right |
| `normalized_earnings` | 817.821 | ±1% | 817.82 | right |
| `at_peak` | false | exact | false | right |

## Question 6 (`SI-EX-03`): right

Tests: Read operating leverage from the cost structure.

<details><summary>The question as asked</summary>

```text
A business has revenue of 11,825, variable costs of 4,696 (they scale with revenue) and fixed costs of 5,841. A forecast holds the operating margin constant while revenue changes by +9.6%. What is the degree of operating leverage, and by what share would operating income actually change?

Data (JSON):
{"fixed_costs": 5841.0, "revenue": 11825.0, "revenue_change": 0.096, "variable_costs": 4696.0}

Answer with one JSON object with exactly these keys:
- degree_of_operating_leverage: a number. contribution / operating income (Graded right within 1% of the answer.)
- income_change: a number. relative change in operating income, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `degree_of_operating_leverage` | 5.53494 | ±1% | 5.53494 | right |
| `income_change` | 0.531354 | ±1% | 0.531354 | right |

## Question 7 (`SI-EX-05`): right

Tests: Pick the peer whose business actually matches.

<details><summary>The question as asked</summary>

```text
Below are revenue shares by segment for a company and its listed peers. Measure each peer's overlap as the sum over segments of the smaller of the two shares. Which peer is closest, which is weakest, and what is the average overlap?

Data (JSON):
{"company": {"networking": 0.53, "software": 0.47}, "peers": [{"mix": {"software": 1}, "name": "BIY7"}, {"mix": {"cloud": 0.22, "networking": 0.45, "software": 0.33}, "name": "GQ1"}, {"mix": {"cloud": 1}, "name": "LWG2"}, {"mix": {"devices": 0.86, "networking": 0.14}, "name": "Q8M"}, {"mix": {"cloud": 0.53, "networking": 0.25, "software": 0.22}, "name": "V3L"}]}

Answer with one JSON object with exactly these keys:
- closest_peer: exactly one of ["BIY7", "GQ1", "LWG2", "Q8M", "V3L"]. peer name
- weakest_peer: exactly one of ["BIY7", "GQ1", "LWG2", "Q8M", "V3L"]. peer name
- mean_overlap: a number. decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `closest_peer` | "GQ1" | exact | "GQ1" | right |
| `weakest_peer` | "LWG2" | exact | "LWG2" | right |
| `mean_overlap` | 0.372 | ±1% or ±0.005 (wider) | 0.372 | right |

## Question 8 (`SI-EX-01`): right

Tests: Test a claim that the customer base is well diversified.

<details><summary>The question as asked</summary>

```text
Management calls its customer base 'well diversified'. Revenue was 15,131; the named customers below bought the amounts shown and the rest came from many small buyers. What is the largest customer's share of revenue, what is the Herfindahl index of the named customers' shares of total revenue (sum of their squared shares, as decimals; the small buyers are left out), and how many customers are at or above 10% of revenue?

Data (JSON):
{"customers": [{"name": "customer A", "value": 1024.0}, {"name": "customer B", "value": 424.0}, {"name": "customer C", "value": 859.0}, {"name": "customer D", "value": 444.0}, {"name": "customer E", "value": 974.0}, {"name": "customer F", "value": 664.0}], "revenue": 15131.0}

Answer with one JSON object with exactly these keys:
- top_customer_share: a number. decimal (Graded right within 1% of the answer.)
- hhi: a number. sum of squared shares, 0-1 (Graded right within 2% of the answer.)
- customers_above_10pct: a number. count (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `top_customer_share` | 0.0676756 | ±1% | 0.06768 | right |
| `hhi` | 0.0155186 | ±2% | 0.01552 | right |
| `customers_above_10pct` | 0 | ±1% or ±0.4 (wider) | 0 | right |

## Question 9 (`SI-EX-02`): right

Tests: Size the profit lost with a customer.

<details><summary>The question as asked</summary>

```text
A company has revenue of 13,072 and operating income of 1,818. Its largest customer buys 2,188 a year at a 34% contribution margin (revenue less variable costs). If the customer leaves, fixed costs stay except 84 of savings. What would operating income be, and by what share would it change?

Data (JSON):
{"contribution_margin": 0.34, "cost_savings": 84.0, "lost_revenue": 2188.0, "operating_income": 1818.0, "revenue": 13072.0}

Answer with one JSON object with exactly these keys:
- operating_income_after: a number. operating income after the loss (Graded right within 1% of the answer or 1, whichever is wider.)
- income_change: a number. relative change, decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `operating_income_after` | 1158.08 | ±1% or ±1 (wider) | 1158.08 | right |
| `income_change` | -0.362992 | ±1% | -0.36299 | right |

## Question 10 (`SI-EX-04`): right

Tests: Spot a valuation on peak-cycle margins.

<details><summary>The question as asked</summary>

```text
A cyclical company is valued at 12 times this year's earnings. This year's operating margin is 7.66% on revenue of 33,920; its margins in past years are below. What share of past margins are at or below this year's, what would earnings be at the average past margin, and is this year a peak (at or above the 90th percentile)?

Data (JSON):
{"current_margin": 0.0766, "past_margins": [0.0761, 0.1164, 0.0816, 0.047, 0.0689, 0.0683, 0.0495, 0.1009, 0.0406, 0.069, 0.1115, 0.0817, 0.0476, 0.0998, 0.1132, 0.1111, 0.1099, 0.1176, 0.0651], "revenue": 33920.0}

Answer with one JSON object with exactly these keys:
- percentile: a number. decimal (Graded right within 1% of the answer or 0.01, whichever is wider.)
- normalized_earnings: a number. revenue x mean past margin (Graded right within 1% of the answer.)
- at_peak: true or false. true if at or above 0.9
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `percentile` | 0.473684 | ±1% or ±0.01 (wider) | 0.4737 | right |
| `normalized_earnings` | 2813.22 | ±1% | 2813.22 | right |
| `at_peak` | false | exact | false | right |
