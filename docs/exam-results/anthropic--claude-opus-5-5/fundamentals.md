# Fundamentals and accounting (`fundamentals`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:43 UTC, exam version `1630ac611887a597`, run `exm_01a2455f21b31607492099d25d200d80`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `FA-EX-01` | Find the 'one-time' charge that recurs. | 2 of 2 |
| `FA-EX-02` | Measure what stock-based pay costs holders. | 2 of 2 |
| `FA-EX-03` | Tell which company's profit is least backed by cash. | 2 of 2 |
| `FA-EX-04` | Spot receivables outgrowing sales. | 2 of 2 |
| `FA-EX-05` | Screen two years of statements for manipulation. | 2 of 2 |

## Question 1 (`FA-EX-03`): right

Tests: Tell which company's profit is least backed by cash.

<details><summary>The question as asked</summary>

```text
For each company below, take accruals as net income minus operating cash flow, scaled by average total assets (start and end of year). Which company's profit is least backed by cash, and what is its accruals ratio?

Data (JSON):
{"companies": [{"company": "G7Z", "net_income": 149.4, "operating_cash_flow": 223.7, "total_assets_end": 2641.0, "total_assets_start": 2383.0}, {"company": "JU6", "net_income": 52.0, "operating_cash_flow": 28.9, "total_assets_end": 1285.0, "total_assets_start": 1091.0}, {"company": "QO4V", "net_income": 443.3, "operating_cash_flow": 178.1, "total_assets_end": 4217.0, "total_assets_start": 4131.0}, {"company": "R9A", "net_income": 116.7, "operating_cash_flow": 136.4, "total_assets_end": 1443.0, "total_assets_start": 1279.0}]}

Answer with one JSON object with exactly these keys:
- company: exactly one of ["G7Z", "JU6", "QO4V", "R9A"]. the company's name
- accruals_ratio: a number. (net income - operating cash flow) / average total assets, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `company` | "QO4V" | exact | "QO4V" | right |
| `accruals_ratio` | 0.0635362 | ±1% or ±0.0005 (wider) | 0.06354 | right |

## Question 2 (`FA-EX-05`): right

Tests: Screen two years of statements for manipulation.

<details><summary>The question as asked</summary>

```text
Compute the Beneish (1999) eight-variable M-score from the two years of statements below (securities are zero; income is from continuing operations). Is it above the -1.78 cut-off, and which index (dsri, gmi, aqi, sgi, depi, sgai, tata, lvgi) contributes most, measured as its weight times its deviation from neutral (1 for the ratios, 0 for tata), signed so that it pushes the score up?

Data (JSON):
{"current_year": {"cost_of_goods_sold": 1179.0, "current_assets": 513.0, "current_liabilities": 212.0, "depreciation": 59.0, "income_continuing_ops": 148.0, "long_term_debt": 388.0, "net_ppe": 626.0, "operating_cash_flow": 229.0, "receivables": 173.0, "sales": 2000.0, "securities": 0.0, "sga": 221.0, "total_assets": 1751.0}, "prior_year": {"cost_of_goods_sold": 883.0, "current_assets": 585.0, "current_liabilities": 327.0, "depreciation": 75.0, "income_continuing_ops": 131.0, "long_term_debt": 567.0, "net_ppe": 630.0, "operating_cash_flow": 189.0, "receivables": 128.0, "sales": 1559.0, "securities": 0.0, "sga": 295.0, "total_assets": 1944.0}}

Answer with one JSON object with exactly these keys:
- m_score: a number. the M-score (Graded right within 2% of the answer or 0.03, whichever is wider.)
- above_cutoff: true or false. true if above -1.78
- largest_contributor: exactly one of ["dsri", "gmi", "aqi", "sgi", "depi", "sgai", "tata", "lvgi"]. index name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `m_score` | -2.21065 | ±2% or ±0.03 (wider) | -2.2107 | right |
| `above_cutoff` | false | exact | false | right |
| `largest_contributor` | "sgi" | exact | "sgi" | right |

## Question 3 (`FA-EX-01`): right

Tests: Find the 'one-time' charge that recurs.

<details><summary>The question as asked</summary>

```text
A company reports adjusted earnings and calls every adjustment except stock-based pay 'one-time'. Below are reported earnings and the adjustments added back each quarter. Over all quarters together, what share of adjusted earnings do the adjustments make up, which 'one-time' category is not one-time (it recurs in three or more quarters), and is stock-based pay added back?

Data (JSON):
{"periods": [{"adjustments": [{"amount": 4.9, "category": "impairment"}, {"amount": 14.2, "category": "stock_based_compensation"}], "label": "Q1", "reported": 81.4}, {"adjustments": [{"amount": 15.4, "category": "impairment"}, {"amount": 18.0, "category": "stock_based_compensation"}], "label": "Q2", "reported": 102.1}, {"adjustments": [{"amount": 6.9, "category": "stock_based_compensation"}, {"amount": 14.5, "category": "impairment"}], "label": "Q3", "reported": 77.8}, {"adjustments": [{"amount": 16.2, "category": "stock_based_compensation"}, {"amount": 8.4, "category": "impairment"}], "label": "Q4", "reported": 87.5}, {"adjustments": [{"amount": 16.5, "category": "impairment"}, {"amount": 10.6, "category": "stock_based_compensation"}, {"amount": 5.6, "category": "integration_costs"}], "label": "Q5", "reported": 106.9}, {"adjustments": [{"amount": 6.1, "category": "stock_based_compensation"}, {"amount": 5.8, "category": "impairment"}], "label": "Q6", "reported": 100.3}, {"adjustments": [{"amount": 10.3, "category": "stock_based_compensation"}, {"amount": 12.5, "category": "impairment"}], "label": "Q7", "reported": 44.1}, {"adjustments": [{"amount": 5.6, "category": "impairment"}, {"amount": 10.0, "category": "stock_based_compensation"}], "label": "Q8", "reported": 94.3}]}

Answer with one JSON object with exactly these keys:
- adjustment_share: a number. (total adjusted - total reported) / total adjusted, decimal (Graded right within 1% of the answer.)
- recurring_category: exactly one of ["impairment", "integration_costs", "severance"]. the 'one-time' category that recurs
- adds_back_stock_pay: true or false. true if it does
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `adjustment_share` | 0.207215 | ±1% | 0.2072 | right |
| `recurring_category` | "impairment" | exact | "impairment" | right |
| `adds_back_stock_pay` | true | exact | true | right |

## Question 4 (`FA-EX-02`): right

Tests: Measure what stock-based pay costs holders.

<details><summary>The question as asked</summary>

```text
Below are a company's diluted share counts, stock-based pay, free cash flow and buyback spending by year (Y0 is the starting share count only). Over Y1 onward, what is stock-based pay as a share of free cash flow, what is free cash flow after stock-based pay, and did the buybacks only absorb dilution (money spent, yet the share count did not fall from Y0)?

Data (JSON):
{"years": [{"diluted_shares": 154.78, "free_cash_flow": 0, "label": "Y0", "sbc": 0}, {"buyback_spend": 447.7, "diluted_shares": 150.13, "free_cash_flow": 795.8, "label": "Y1", "sbc": 354.1}, {"buyback_spend": 232.9, "diluted_shares": 148.11, "free_cash_flow": 688.0, "label": "Y2", "sbc": 182.7}, {"buyback_spend": 129.9, "diluted_shares": 143.86, "free_cash_flow": 699.3, "label": "Y3", "sbc": 112.0}, {"buyback_spend": 26.9, "diluted_shares": 142.19, "free_cash_flow": 202.5, "label": "Y4", "sbc": 30.3}, {"buyback_spend": 70.7, "diluted_shares": 140.57, "free_cash_flow": 271.4, "label": "Y5", "sbc": 72.0}, {"buyback_spend": 95.8, "diluted_shares": 138.28, "free_cash_flow": 412.2, "label": "Y6", "sbc": 118.5}]}

Answer with one JSON object with exactly these keys:
- sbc_share_of_fcf: a number. decimal (Graded right within 1% of the answer.)
- fcf_after_sbc: a number. total free cash flow minus total stock-based pay (Graded right within 1% of the answer.)
- buybacks_only_absorbed_dilution: true or false. true if the share count did not fall despite buybacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `sbc_share_of_fcf` | 0.283331 | ±1% | 0.2833 | right |
| `fcf_after_sbc` | 2199.6 | ±1% | 2199.6 | right |
| `buybacks_only_absorbed_dilution` | false | exact | false | right |

## Question 5 (`FA-EX-04`): right

Tests: Spot receivables outgrowing sales.

<details><summary>The question as asked</summary>

```text
Management says this year's revenue growth was 'high quality'. Below are two years of revenue, cost of sales, receivables, inventory and payables (balances are at year end; DSO = year-end receivables / revenue x 365). How many days did days sales outstanding change by, how many points faster (or slower, negative) did receivables grow than revenue, and did receivables outgrow revenue by more than 10 points?

Data (JSON):
{"years": [{"cost_of_goods_sold": 2301.0, "inventory": 401.0, "label": "last year", "payables": 307.0, "receivables": 497.0, "revenue": 4777.0}, {"cost_of_goods_sold": 2456.0, "inventory": 415.0, "label": "this year", "payables": 330.0, "receivables": 742.0, "revenue": 5136.0}]}

Answer with one JSON object with exactly these keys:
- dso_change_days: a number. this year's DSO minus last year's, in days (Graded right within 2% of the answer or 0.3, whichever is wider.)
- receivables_minus_revenue_growth: a number. receivables growth minus revenue growth, decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- outgrew_by_10_points: true or false. true if the gap is above 0.10
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `dso_change_days` | 14.757 | ±2% or ±0.3 (wider) | 14.757 | right |
| `receivables_minus_revenue_growth` | 0.417806 | ±2% or ±0.003 (wider) | 0.4178 | right |
| `outgrew_by_10_points` | true | exact | true | right |

## Question 6 (`FA-EX-03`): right

Tests: Tell which company's profit is least backed by cash.

<details><summary>The question as asked</summary>

```text
For each company below, take accruals as net income minus operating cash flow, scaled by average total assets (start and end of year). Which company's profit is least backed by cash, and what is its accruals ratio?

Data (JSON):
{"companies": [{"company": "M3M", "net_income": 265.6, "operating_cash_flow": 302.3, "total_assets_end": 4715.0, "total_assets_start": 4261.0}, {"company": "WY4M", "net_income": 65.9, "operating_cash_flow": 41.4, "total_assets_end": 771.0, "total_assets_start": 633.0}, {"company": "X6WW", "net_income": 196.8, "operating_cash_flow": 162.0, "total_assets_end": 4612.0, "total_assets_start": 4349.0}, {"company": "ZD8L", "net_income": 343.1, "operating_cash_flow": 156.9, "total_assets_end": 4193.0, "total_assets_start": 4136.0}]}

Answer with one JSON object with exactly these keys:
- company: exactly one of ["M3M", "WY4M", "X6WW", "ZD8L"]. the company's name
- accruals_ratio: a number. (net income - operating cash flow) / average total assets, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `company` | "ZD8L" | exact | "ZD8L" | right |
| `accruals_ratio` | 0.0447112 | ±1% or ±0.0005 (wider) | 0.04471 | right |

## Question 7 (`FA-EX-05`): right

Tests: Screen two years of statements for manipulation.

<details><summary>The question as asked</summary>

```text
Compute the Beneish (1999) eight-variable M-score from the two years of statements below (securities are zero; income is from continuing operations). Is it above the -1.78 cut-off, and which index (dsri, gmi, aqi, sgi, depi, sgai, tata, lvgi) contributes most, measured as its weight times its deviation from neutral (1 for the ratios, 0 for tata), signed so that it pushes the score up?

Data (JSON):
{"current_year": {"cost_of_goods_sold": 637.0, "current_assets": 604.0, "current_liabilities": 252.0, "depreciation": 59.0, "income_continuing_ops": 47.0, "long_term_debt": 367.0, "net_ppe": 596.0, "operating_cash_flow": 93.0, "receivables": 163.0, "sales": 961.0, "securities": 0.0, "sga": 134.0, "total_assets": 1526.0}, "prior_year": {"cost_of_goods_sold": 429.0, "current_assets": 318.0, "current_liabilities": 89.0, "depreciation": 42.0, "income_continuing_ops": 90.0, "long_term_debt": 104.0, "net_ppe": 350.0, "operating_cash_flow": 51.0, "receivables": 159.0, "sales": 945.0, "securities": 0.0, "sga": 175.0, "total_assets": 850.0}}

Answer with one JSON object with exactly these keys:
- m_score: a number. the M-score (Graded right within 2% of the answer or 0.03, whichever is wider.)
- above_cutoff: true or false. true if above -1.78
- largest_contributor: exactly one of ["dsri", "gmi", "aqi", "sgi", "depi", "sgai", "tata", "lvgi"]. index name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `m_score` | -2.46519 | ±2% or ±0.03 (wider) | -2.465 | right |
| `above_cutoff` | false | exact | false | right |
| `largest_contributor` | "gmi" | exact | "gmi" | right |

## Question 8 (`FA-EX-01`): right

Tests: Find the 'one-time' charge that recurs.

<details><summary>The question as asked</summary>

```text
A company reports adjusted earnings and calls every adjustment except stock-based pay 'one-time'. Below are reported earnings and the adjustments added back each quarter. Over all quarters together, what share of adjusted earnings do the adjustments make up, which 'one-time' category is not one-time (it recurs in three or more quarters), and is stock-based pay added back?

Data (JSON):
{"periods": [{"adjustments": [{"amount": 4.9, "category": "integration_costs"}], "label": "Q1", "reported": 46.7}, {"adjustments": [{"amount": 16.2, "category": "integration_costs"}], "label": "Q2", "reported": 82.9}, {"adjustments": [{"amount": 18.9, "category": "integration_costs"}], "label": "Q3", "reported": 60.2}, {"adjustments": [{"amount": 3.1, "category": "impairment"}, {"amount": 12.4, "category": "integration_costs"}], "label": "Q4", "reported": 71.0}]}

Answer with one JSON object with exactly these keys:
- adjustment_share: a number. (total adjusted - total reported) / total adjusted, decimal (Graded right within 1% of the answer.)
- recurring_category: exactly one of ["impairment", "integration_costs", "restructuring"]. the 'one-time' category that recurs
- adds_back_stock_pay: true or false. true if it does
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `adjustment_share` | 0.175466 | ±1% | 0.1755 | right |
| `recurring_category` | "integration_costs" | exact | "integration_costs" | right |
| `adds_back_stock_pay` | false | exact | false | right |

## Question 9 (`FA-EX-02`): right

Tests: Measure what stock-based pay costs holders.

<details><summary>The question as asked</summary>

```text
Below are a company's diluted share counts, stock-based pay, free cash flow and buyback spending by year (Y0 is the starting share count only). Over Y1 onward, what is stock-based pay as a share of free cash flow, what is free cash flow after stock-based pay, and did the buybacks only absorb dilution (money spent, yet the share count did not fall from Y0)?

Data (JSON):
{"years": [{"diluted_shares": 812.59, "free_cash_flow": 0, "label": "Y0", "sbc": 0}, {"buyback_spend": 109.2, "diluted_shares": 821.92, "free_cash_flow": 728.2, "label": "Y1", "sbc": 83.8}, {"buyback_spend": 38.2, "diluted_shares": 830.55, "free_cash_flow": 448.3, "label": "Y2", "sbc": 50.7}, {"buyback_spend": 40.4, "diluted_shares": 844.94, "free_cash_flow": 364.5, "label": "Y3", "sbc": 42.1}, {"buyback_spend": 111.7, "diluted_shares": 854.42, "free_cash_flow": 807.9, "label": "Y4", "sbc": 168.7}, {"buyback_spend": 293.6, "diluted_shares": 859.47, "free_cash_flow": 802.4, "label": "Y5", "sbc": 256.7}]}

Answer with one JSON object with exactly these keys:
- sbc_share_of_fcf: a number. decimal (Graded right within 1% of the answer.)
- fcf_after_sbc: a number. total free cash flow minus total stock-based pay (Graded right within 1% of the answer.)
- buybacks_only_absorbed_dilution: true or false. true if the share count did not fall despite buybacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `sbc_share_of_fcf` | 0.191032 | ±1% | 0.191 | right |
| `fcf_after_sbc` | 2549.3 | ±1% | 2549.3 | right |
| `buybacks_only_absorbed_dilution` | true | exact | true | right |

## Question 10 (`FA-EX-04`): right

Tests: Spot receivables outgrowing sales.

<details><summary>The question as asked</summary>

```text
Management says this year's revenue growth was 'high quality'. Below are two years of revenue, cost of sales, receivables, inventory and payables (balances are at year end; DSO = year-end receivables / revenue x 365). How many days did days sales outstanding change by, how many points faster (or slower, negative) did receivables grow than revenue, and did receivables outgrow revenue by more than 10 points?

Data (JSON):
{"years": [{"cost_of_goods_sold": 2415.0, "inventory": 546.0, "label": "last year", "payables": 289.0, "receivables": 757.0, "revenue": 4068.0}, {"cost_of_goods_sold": 2820.0, "inventory": 640.0, "label": "this year", "payables": 333.0, "receivables": 1015.0, "revenue": 4687.0}]}

Answer with one JSON object with exactly these keys:
- dso_change_days: a number. this year's DSO minus last year's, in days (Graded right within 2% of the answer or 0.3, whichever is wider.)
- receivables_minus_revenue_growth: a number. receivables growth minus revenue growth, decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- outgrew_by_10_points: true or false. true if the gap is above 0.10
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `dso_change_days` | 11.1215 | ±2% or ±0.3 (wider) | 11.12 | right |
| `receivables_minus_revenue_growth` | 0.188656 | ±2% or ±0.003 (wider) | 0.1887 | right |
| `outgrew_by_10_points` | true | exact | true | right |
