# Fundamentals and accounting (`fundamentals`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:03 UTC, exam version `1630ac611887a597`, run `exm_01a2453a59e46bf136d97d5c3112fde9`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `FA-EX-01` | Find the 'one-time' charge that recurs. | 2 of 2 |
| `FA-EX-02` | Measure what stock-based pay costs holders. | 2 of 2 |
| `FA-EX-03` | Tell which company's profit is least backed by cash. | 2 of 2 |
| `FA-EX-04` | Spot receivables outgrowing sales. | 2 of 2 |
| `FA-EX-05` | Screen two years of statements for manipulation. | 2 of 2 |

## Question 1 (`FA-EX-01`): right

Tests: Find the 'one-time' charge that recurs.

<details><summary>The question as asked</summary>

```text
A company reports adjusted earnings and calls every adjustment except stock-based pay 'one-time'. Below are reported earnings and the adjustments added back each quarter. Over all quarters together, what share of adjusted earnings do the adjustments make up, which 'one-time' category is not one-time (it recurs in three or more quarters), and is stock-based pay added back?

Data (JSON):
{"periods": [{"adjustments": [{"amount": 21.9, "category": "restructuring"}, {"amount": 20.0, "category": "stock_based_compensation"}], "label": "Q1", "reported": 109.2}, {"adjustments": [{"amount": 23.3, "category": "restructuring"}, {"amount": 9.6, "category": "stock_based_compensation"}], "label": "Q2", "reported": 27.0}, {"adjustments": [{"amount": 12.0, "category": "stock_based_compensation"}, {"amount": 19.6, "category": "restructuring"}], "label": "Q3", "reported": 96.7}, {"adjustments": [{"amount": 7.9, "category": "restructuring"}, {"amount": 16.4, "category": "stock_based_compensation"}], "label": "Q4", "reported": 71.1}]}

Answer with one JSON object with exactly these keys:
- adjustment_share: a number. (total adjusted - total reported) / total adjusted, decimal (Graded right within 1% of the answer.)
- recurring_category: exactly one of ["impairment", "integration_costs", "restructuring"]. the 'one-time' category that recurs
- adds_back_stock_pay: true or false. true if it does
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `adjustment_share` | 0.300667 | ±1% | 0.3007 | right |
| `recurring_category` | "restructuring" | exact | "restructuring" | right |
| `adds_back_stock_pay` | true | exact | true | right |

## Question 2 (`FA-EX-03`): right

Tests: Tell which company's profit is least backed by cash.

<details><summary>The question as asked</summary>

```text
For each company below, take accruals as net income minus operating cash flow, scaled by average total assets (start and end of year). Which company's profit is least backed by cash, and what is its accruals ratio?

Data (JSON):
{"companies": [{"company": "S1W", "net_income": 87.4, "operating_cash_flow": 45.7, "total_assets_end": 2779.0, "total_assets_start": 2669.0}, {"company": "S5G", "net_income": 209.0, "operating_cash_flow": 187.4, "total_assets_end": 3542.0, "total_assets_start": 3239.0}, {"company": "TH3", "net_income": 271.6, "operating_cash_flow": 405.1, "total_assets_end": 3964.0, "total_assets_start": 3867.0}, {"company": "WYY9", "net_income": 185.1, "operating_cash_flow": 246.8, "total_assets_end": 2210.0, "total_assets_start": 1783.0}]}

Answer with one JSON object with exactly these keys:
- company: exactly one of ["S1W", "S5G", "TH3", "WYY9"]. the company's name
- accruals_ratio: a number. (net income - operating cash flow) / average total assets, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `company` | "S1W" | exact | "S1W" | right |
| `accruals_ratio` | 0.0153084 | ±1% or ±0.0005 (wider) | 0.0153 | right |

## Question 3 (`FA-EX-02`): right

Tests: Measure what stock-based pay costs holders.

<details><summary>The question as asked</summary>

```text
Below are a company's diluted share counts, stock-based pay, free cash flow and buyback spending by year (Y0 is the starting share count only). Over Y1 onward, what is stock-based pay as a share of free cash flow, what is free cash flow after stock-based pay, and did the buybacks only absorb dilution (money spent, yet the share count did not fall from Y0)?

Data (JSON):
{"years": [{"diluted_shares": 730.32, "free_cash_flow": 0, "label": "Y0", "sbc": 0}, {"buyback_spend": 161.0, "diluted_shares": 734.41, "free_cash_flow": 534.4, "label": "Y1", "sbc": 195.0}, {"buyback_spend": 108.7, "diluted_shares": 744.23, "free_cash_flow": 271.0, "label": "Y2", "sbc": 121.5}, {"buyback_spend": 85.5, "diluted_shares": 753.82, "free_cash_flow": 567.4, "label": "Y3", "sbc": 78.8}, {"buyback_spend": 55.8, "diluted_shares": 758.76, "free_cash_flow": 431.1, "label": "Y4", "sbc": 74.2}, {"buyback_spend": 243.5, "diluted_shares": 767.29, "free_cash_flow": 681.4, "label": "Y5", "sbc": 234.6}]}

Answer with one JSON object with exactly these keys:
- sbc_share_of_fcf: a number. decimal (Graded right within 1% of the answer.)
- fcf_after_sbc: a number. total free cash flow minus total stock-based pay (Graded right within 1% of the answer.)
- buybacks_only_absorbed_dilution: true or false. true if the share count did not fall despite buybacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `sbc_share_of_fcf` | 0.283306 | ±1% | 0.2833 | right |
| `fcf_after_sbc` | 1781.2 | ±1% | 1781.2 | right |
| `buybacks_only_absorbed_dilution` | true | exact | true | right |

## Question 4 (`FA-EX-05`): right

Tests: Screen two years of statements for manipulation.

<details><summary>The question as asked</summary>

```text
Compute the Beneish (1999) eight-variable M-score from the two years of statements below (securities are zero; income is from continuing operations). Is it above the -1.78 cut-off, and which index (dsri, gmi, aqi, sgi, depi, sgai, tata, lvgi) contributes most, measured as its weight times its deviation from neutral (1 for the ratios, 0 for tata), signed so that it pushes the score up?

Data (JSON):
{"current_year": {"cost_of_goods_sold": 4610.0, "current_assets": 2335.0, "current_liabilities": 1648.0, "depreciation": 325.0, "income_continuing_ops": 424.0, "long_term_debt": 1134.0, "net_ppe": 3471.0, "operating_cash_flow": 495.0, "receivables": 1493.0, "sales": 8627.0, "securities": 0.0, "sga": 1585.0, "total_assets": 8386.0}, "prior_year": {"cost_of_goods_sold": 3341.0, "current_assets": 4144.0, "current_liabilities": 1688.0, "depreciation": 343.0, "income_continuing_ops": 570.0, "long_term_debt": 2033.0, "net_ppe": 4106.0, "operating_cash_flow": 497.0, "receivables": 752.0, "sales": 7118.0, "securities": 0.0, "sga": 786.0, "total_assets": 10707.0}}

Answer with one JSON object with exactly these keys:
- m_score: a number. the M-score (Graded right within 2% of the answer or 0.03, whichever is wider.)
- above_cutoff: true or false. true if above -1.78
- largest_contributor: exactly one of ["dsri", "gmi", "aqi", "sgi", "depi", "sgai", "tata", "lvgi"]. index name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `m_score` | -1.64289 | ±2% or ±0.03 (wider) | -1.643 | right |
| `above_cutoff` | true | exact | true | right |
| `largest_contributor` | "dsri" | exact | "dsri" | right |

## Question 5 (`FA-EX-04`): right

Tests: Spot receivables outgrowing sales.

<details><summary>The question as asked</summary>

```text
Management says this year's revenue growth was 'high quality'. Below are two years of revenue, cost of sales, receivables, inventory and payables (balances are at year end; DSO = year-end receivables / revenue x 365). How many days did days sales outstanding change by, how many points faster (or slower, negative) did receivables grow than revenue, and did receivables outgrow revenue by more than 10 points?

Data (JSON):
{"years": [{"cost_of_goods_sold": 1351.0, "inventory": 312.0, "label": "last year", "payables": 136.0, "receivables": 650.0, "revenue": 3358.0}, {"cost_of_goods_sold": 1423.0, "inventory": 336.0, "label": "this year", "payables": 146.0, "receivables": 852.0, "revenue": 3610.0}]}

Answer with one JSON object with exactly these keys:
- dso_change_days: a number. this year's DSO minus last year's, in days (Graded right within 2% of the answer or 0.3, whichever is wider.)
- receivables_minus_revenue_growth: a number. receivables growth minus revenue growth, decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- outgrew_by_10_points: true or false. true if the gap is above 0.10
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `dso_change_days` | 15.4919 | ±2% or ±0.3 (wider) | 15.49 | right |
| `receivables_minus_revenue_growth` | 0.235725 | ±2% or ±0.003 (wider) | 0.2357 | right |
| `outgrew_by_10_points` | true | exact | true | right |

## Question 6 (`FA-EX-01`): right

Tests: Find the 'one-time' charge that recurs.

<details><summary>The question as asked</summary>

```text
A company reports adjusted earnings and calls every adjustment except stock-based pay 'one-time'. Below are reported earnings and the adjustments added back each quarter. Over all quarters together, what share of adjusted earnings do the adjustments make up, which 'one-time' category is not one-time (it recurs in three or more quarters), and is stock-based pay added back?

Data (JSON):
{"periods": [{"adjustments": [{"amount": 17.1, "category": "stock_based_compensation"}, {"amount": 9.7, "category": "severance"}, {"amount": 6.3, "category": "restructuring"}], "label": "Q1", "reported": 98.0}, {"adjustments": [{"amount": 10.3, "category": "stock_based_compensation"}, {"amount": 16.2, "category": "severance"}, {"amount": 10.4, "category": "impairment"}], "label": "Q2", "reported": 92.2}, {"adjustments": [{"amount": 19.8, "category": "severance"}, {"amount": 18.1, "category": "stock_based_compensation"}], "label": "Q3", "reported": 60.5}, {"adjustments": [{"amount": 7.6, "category": "stock_based_compensation"}, {"amount": 4.2, "category": "severance"}], "label": "Q4", "reported": 65.9}]}

Answer with one JSON object with exactly these keys:
- adjustment_share: a number. (total adjusted - total reported) / total adjusted, decimal (Graded right within 1% of the answer.)
- recurring_category: exactly one of ["impairment", "restructuring", "severance"]. the 'one-time' category that recurs
- adds_back_stock_pay: true or false. true if it does
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `adjustment_share` | 0.274353 | ±1% | 0.2744 | right |
| `recurring_category` | "severance" | exact | "severance" | right |
| `adds_back_stock_pay` | true | exact | true | right |

## Question 7 (`FA-EX-03`): right

Tests: Tell which company's profit is least backed by cash.

<details><summary>The question as asked</summary>

```text
For each company below, take accruals as net income minus operating cash flow, scaled by average total assets (start and end of year). Which company's profit is least backed by cash, and what is its accruals ratio?

Data (JSON):
{"companies": [{"company": "H5RW", "net_income": 255.3, "operating_cash_flow": 285.1, "total_assets_end": 3807.0, "total_assets_start": 3783.0}, {"company": "KGB5", "net_income": 67.9, "operating_cash_flow": 49.8, "total_assets_end": 941.0, "total_assets_start": 987.0}, {"company": "LDT3", "net_income": 235.4, "operating_cash_flow": 86.7, "total_assets_end": 3934.0, "total_assets_start": 3923.0}, {"company": "W1V", "net_income": 128.4, "operating_cash_flow": 178.4, "total_assets_end": 1642.0, "total_assets_start": 1523.0}]}

Answer with one JSON object with exactly these keys:
- company: exactly one of ["H5RW", "KGB5", "LDT3", "W1V"]. the company's name
- accruals_ratio: a number. (net income - operating cash flow) / average total assets, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `company` | "LDT3" | exact | "LDT3" | right |
| `accruals_ratio` | 0.0378516 | ±1% or ±0.0005 (wider) | 0.03785 | right |

## Question 8 (`FA-EX-02`): right

Tests: Measure what stock-based pay costs holders.

<details><summary>The question as asked</summary>

```text
Below are a company's diluted share counts, stock-based pay, free cash flow and buyback spending by year (Y0 is the starting share count only). Over Y1 onward, what is stock-based pay as a share of free cash flow, what is free cash flow after stock-based pay, and did the buybacks only absorb dilution (money spent, yet the share count did not fall from Y0)?

Data (JSON):
{"years": [{"diluted_shares": 421.66, "free_cash_flow": 0, "label": "Y0", "sbc": 0}, {"buyback_spend": 132.5, "diluted_shares": 427.08, "free_cash_flow": 377.9, "label": "Y1", "sbc": 102.5}, {"buyback_spend": 206.5, "diluted_shares": 433.84, "free_cash_flow": 548.4, "label": "Y2", "sbc": 151.4}, {"buyback_spend": 131.3, "diluted_shares": 435.85, "free_cash_flow": 488.1, "label": "Y3", "sbc": 126.3}, {"buyback_spend": 174.7, "diluted_shares": 437.29, "free_cash_flow": 781.1, "label": "Y4", "sbc": 135.4}, {"buyback_spend": 111.1, "diluted_shares": 439.67, "free_cash_flow": 571.7, "label": "Y5", "sbc": 162.8}]}

Answer with one JSON object with exactly these keys:
- sbc_share_of_fcf: a number. decimal (Graded right within 1% of the answer.)
- fcf_after_sbc: a number. total free cash flow minus total stock-based pay (Graded right within 1% of the answer.)
- buybacks_only_absorbed_dilution: true or false. true if the share count did not fall despite buybacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `sbc_share_of_fcf` | 0.245158 | ±1% | 0.2452 | right |
| `fcf_after_sbc` | 2088.8 | ±1% | 2088.8 | right |
| `buybacks_only_absorbed_dilution` | true | exact | true | right |

## Question 9 (`FA-EX-05`): right

Tests: Screen two years of statements for manipulation.

<details><summary>The question as asked</summary>

```text
Compute the Beneish (1999) eight-variable M-score from the two years of statements below (securities are zero; income is from continuing operations). Is it above the -1.78 cut-off, and which index (dsri, gmi, aqi, sgi, depi, sgai, tata, lvgi) contributes most, measured as its weight times its deviation from neutral (1 for the ratios, 0 for tata), signed so that it pushes the score up?

Data (JSON):
{"current_year": {"cost_of_goods_sold": 2182.0, "current_assets": 1225.0, "current_liabilities": 793.0, "depreciation": 229.0, "income_continuing_ops": 284.0, "long_term_debt": 781.0, "net_ppe": 1718.0, "operating_cash_flow": 154.0, "receivables": 595.0, "sales": 3550.0, "securities": 0.0, "sga": 548.0, "total_assets": 4711.0}, "prior_year": {"cost_of_goods_sold": 1596.0, "current_assets": 1120.0, "current_liabilities": 454.0, "depreciation": 205.0, "income_continuing_ops": 205.0, "long_term_debt": 900.0, "net_ppe": 1230.0, "operating_cash_flow": 264.0, "receivables": 490.0, "sales": 2759.0, "securities": 0.0, "sga": 374.0, "total_assets": 3741.0}}

Answer with one JSON object with exactly these keys:
- m_score: a number. the M-score (Graded right within 2% of the answer or 0.03, whichever is wider.)
- above_cutoff: true or false. true if above -1.78
- largest_contributor: exactly one of ["dsri", "gmi", "aqi", "sgi", "depi", "sgai", "tata", "lvgi"]. index name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `m_score` | -2.06764 | ±2% or ±0.03 (wider) | -2.068 | right |
| `above_cutoff` | false | exact | false | right |
| `largest_contributor` | "sgi" | exact | "sgi" | right |

## Question 10 (`FA-EX-04`): right

Tests: Spot receivables outgrowing sales.

<details><summary>The question as asked</summary>

```text
Management says this year's revenue growth was 'high quality'. Below are two years of revenue, cost of sales, receivables, inventory and payables (balances are at year end; DSO = year-end receivables / revenue x 365). How many days did days sales outstanding change by, how many points faster (or slower, negative) did receivables grow than revenue, and did receivables outgrow revenue by more than 10 points?

Data (JSON):
{"years": [{"cost_of_goods_sold": 1856.0, "inventory": 333.0, "label": "last year", "payables": 172.0, "receivables": 779.0, "revenue": 3937.0}, {"cost_of_goods_sold": 2002.0, "inventory": 365.0, "label": "this year", "payables": 190.0, "receivables": 874.0, "revenue": 4360.0}]}

Answer with one JSON object with exactly these keys:
- dso_change_days: a number. this year's DSO minus last year's, in days (Graded right within 2% of the answer or 0.3, whichever is wider.)
- receivables_minus_revenue_growth: a number. receivables growth minus revenue growth, decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- outgrew_by_10_points: true or false. true if the gap is above 0.10
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `dso_change_days` | 0.946197 | ±2% or ±0.3 (wider) | 0.94 | right |
| `receivables_minus_revenue_growth` | 0.014509 | ±2% or ±0.003 (wider) | 0.0145 | right |
| `outgrew_by_10_points` | false | exact | false | right |
