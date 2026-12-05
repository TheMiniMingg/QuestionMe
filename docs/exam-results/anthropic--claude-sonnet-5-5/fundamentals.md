# Fundamentals and accounting (`fundamentals`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:44 UTC, exam version `1630ac611887a597`, run `exm_01a2455ff0c0fc26d8f8b4ac2c6bb38a`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `FA-EX-01` | Find the 'one-time' charge that recurs. | 2 of 2 |
| `FA-EX-02` | Measure what stock-based pay costs holders. | 2 of 2 |
| `FA-EX-03` | Tell which company's profit is least backed by cash. | 2 of 2 |
| `FA-EX-04` | Spot receivables outgrowing sales. | 2 of 2 |
| `FA-EX-05` | Screen two years of statements for manipulation. | 2 of 2 |

## Question 1 (`FA-EX-02`): right

Tests: Measure what stock-based pay costs holders.

<details><summary>The question as asked</summary>

```text
Below are a company's diluted share counts, stock-based pay, free cash flow and buyback spending by year (Y0 is the starting share count only). Over Y1 onward, what is stock-based pay as a share of free cash flow, what is free cash flow after stock-based pay, and did the buybacks only absorb dilution (money spent, yet the share count did not fall from Y0)?

Data (JSON):
{"years": [{"diluted_shares": 694.64, "free_cash_flow": 0, "label": "Y0", "sbc": 0}, {"buyback_spend": 130.0, "diluted_shares": 678.18, "free_cash_flow": 252.9, "label": "Y1", "sbc": 111.0}, {"buyback_spend": 447.7, "diluted_shares": 666.67, "free_cash_flow": 754.2, "label": "Y2", "sbc": 331.9}, {"buyback_spend": 163.1, "diluted_shares": 653.8, "free_cash_flow": 330.9, "label": "Y3", "sbc": 122.0}, {"buyback_spend": 333.5, "diluted_shares": 641.09, "free_cash_flow": 670.9, "label": "Y4", "sbc": 241.6}]}

Answer with one JSON object with exactly these keys:
- sbc_share_of_fcf: a number. decimal (Graded right within 1% of the answer.)
- fcf_after_sbc: a number. total free cash flow minus total stock-based pay (Graded right within 1% of the answer.)
- buybacks_only_absorbed_dilution: true or false. true if the share count did not fall despite buybacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `sbc_share_of_fcf` | 0.401463 | ±1% | 0.4015 | right |
| `fcf_after_sbc` | 1202.4 | ±1% | 1202.4 | right |
| `buybacks_only_absorbed_dilution` | false | exact | false | right |

## Question 2 (`FA-EX-03`): right

Tests: Tell which company's profit is least backed by cash.

<details><summary>The question as asked</summary>

```text
For each company below, take accruals as net income minus operating cash flow, scaled by average total assets (start and end of year). Which company's profit is least backed by cash, and what is its accruals ratio?

Data (JSON):
{"companies": [{"company": "BD4K", "net_income": 240.7, "operating_cash_flow": 279.7, "total_assets_end": 4105.0, "total_assets_start": 4179.0}, {"company": "C7D", "net_income": 243.5, "operating_cash_flow": 186.6, "total_assets_end": 2489.0, "total_assets_start": 2095.0}, {"company": "W1ID", "net_income": 412.9, "operating_cash_flow": 477.7, "total_assets_end": 3444.0, "total_assets_start": 2807.0}]}

Answer with one JSON object with exactly these keys:
- company: exactly one of ["BD4K", "C7D", "W1ID"]. the company's name
- accruals_ratio: a number. (net income - operating cash flow) / average total assets, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `company` | "C7D" | exact | "C7D" | right |
| `accruals_ratio` | 0.0248255 | ±1% or ±0.0005 (wider) | 0.0248 | right |

## Question 3 (`FA-EX-01`): right

Tests: Find the 'one-time' charge that recurs.

<details><summary>The question as asked</summary>

```text
A company reports adjusted earnings and calls every adjustment except stock-based pay 'one-time'. Below are reported earnings and the adjustments added back each quarter. Over all quarters together, what share of adjusted earnings do the adjustments make up, which 'one-time' category is not one-time (it recurs in three or more quarters), and is stock-based pay added back?

Data (JSON):
{"periods": [{"adjustments": [{"amount": 17.5, "category": "restructuring"}, {"amount": 14.6, "category": "impairment"}], "label": "Q1", "reported": 79.9}, {"adjustments": [{"amount": 10.1, "category": "litigation"}, {"amount": 5.1, "category": "restructuring"}], "label": "Q2", "reported": 104.6}, {"adjustments": [{"amount": 5.6, "category": "restructuring"}], "label": "Q3", "reported": 56.7}, {"adjustments": [{"amount": 12.5, "category": "restructuring"}], "label": "Q4", "reported": 29.5}]}

Answer with one JSON object with exactly these keys:
- adjustment_share: a number. (total adjusted - total reported) / total adjusted, decimal (Graded right within 1% of the answer.)
- recurring_category: exactly one of ["impairment", "litigation", "restructuring"]. the 'one-time' category that recurs
- adds_back_stock_pay: true or false. true if it does
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `adjustment_share` | 0.194585 | ±1% | 0.1946 | right |
| `recurring_category` | "restructuring" | exact | "restructuring" | right |
| `adds_back_stock_pay` | false | exact | false | right |

## Question 4 (`FA-EX-04`): right

Tests: Spot receivables outgrowing sales.

<details><summary>The question as asked</summary>

```text
Management says this year's revenue growth was 'high quality'. Below are two years of revenue, cost of sales, receivables, inventory and payables (balances are at year end; DSO = year-end receivables / revenue x 365). How many days did days sales outstanding change by, how many points faster (or slower, negative) did receivables grow than revenue, and did receivables outgrow revenue by more than 10 points?

Data (JSON):
{"years": [{"cost_of_goods_sold": 2137.0, "inventory": 240.0, "label": "last year", "payables": 209.0, "receivables": 735.0, "revenue": 3703.0}, {"cost_of_goods_sold": 2283.0, "inventory": 262.0, "label": "this year", "payables": 223.0, "receivables": 783.0, "revenue": 3959.0}]}

Answer with one JSON object with exactly these keys:
- dso_change_days: a number. this year's DSO minus last year's, in days (Graded right within 2% of the answer or 0.3, whichever is wider.)
- receivables_minus_revenue_growth: a number. receivables growth minus revenue growth, decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- outgrew_by_10_points: true or false. true if the gap is above 0.10
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `dso_change_days` | -0.259331 | ±2% or ±0.3 (wider) | -0.26 | right |
| `receivables_minus_revenue_growth` | -0.00382701 | ±2% or ±0.003 (wider) | -0.0038 | right |
| `outgrew_by_10_points` | false | exact | false | right |

## Question 5 (`FA-EX-05`): right

Tests: Screen two years of statements for manipulation.

<details><summary>The question as asked</summary>

```text
Compute the Beneish (1999) eight-variable M-score from the two years of statements below (securities are zero; income is from continuing operations). Is it above the -1.78 cut-off, and which index (dsri, gmi, aqi, sgi, depi, sgai, tata, lvgi) contributes most, measured as its weight times its deviation from neutral (1 for the ratios, 0 for tata), signed so that it pushes the score up?

Data (JSON):
{"current_year": {"cost_of_goods_sold": 2031.0, "current_assets": 1492.0, "current_liabilities": 710.0, "depreciation": 202.0, "income_continuing_ops": 404.0, "long_term_debt": 569.0, "net_ppe": 1314.0, "operating_cash_flow": 224.0, "receivables": 450.0, "sales": 3686.0, "securities": 0.0, "sga": 400.0, "total_assets": 3959.0}, "prior_year": {"cost_of_goods_sold": 1535.0, "current_assets": 576.0, "current_liabilities": 250.0, "depreciation": 108.0, "income_continuing_ops": 166.0, "long_term_debt": 310.0, "net_ppe": 742.0, "operating_cash_flow": 271.0, "receivables": 264.0, "sales": 2632.0, "securities": 0.0, "sga": 391.0, "total_assets": 2166.0}}

Answer with one JSON object with exactly these keys:
- m_score: a number. the M-score (Graded right within 2% of the answer or 0.03, whichever is wider.)
- above_cutoff: true or false. true if above -1.78
- largest_contributor: exactly one of ["dsri", "gmi", "aqi", "sgi", "depi", "sgai", "tata", "lvgi"]. index name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `m_score` | -1.89222 | ±2% or ±0.03 (wider) | -1.892 | right |
| `above_cutoff` | false | exact | false | right |
| `largest_contributor` | "sgi" | exact | "sgi" | right |

## Question 6 (`FA-EX-02`): right

Tests: Measure what stock-based pay costs holders.

<details><summary>The question as asked</summary>

```text
Below are a company's diluted share counts, stock-based pay, free cash flow and buyback spending by year (Y0 is the starting share count only). Over Y1 onward, what is stock-based pay as a share of free cash flow, what is free cash flow after stock-based pay, and did the buybacks only absorb dilution (money spent, yet the share count did not fall from Y0)?

Data (JSON):
{"years": [{"diluted_shares": 818.39, "free_cash_flow": 0, "label": "Y0", "sbc": 0}, {"buyback_spend": 310.6, "diluted_shares": 832.65, "free_cash_flow": 766.1, "label": "Y1", "sbc": 320.4}, {"buyback_spend": 94.7, "diluted_shares": 836.34, "free_cash_flow": 760.3, "label": "Y2", "sbc": 129.0}, {"buyback_spend": 186.7, "diluted_shares": 850.52, "free_cash_flow": 589.3, "label": "Y3", "sbc": 184.6}, {"buyback_spend": 101.3, "diluted_shares": 866.1, "free_cash_flow": 686.2, "label": "Y4", "sbc": 134.7}, {"buyback_spend": 84.9, "diluted_shares": 878.67, "free_cash_flow": 226.1, "label": "Y5", "sbc": 95.5}, {"buyback_spend": 285.8, "diluted_shares": 893.38, "free_cash_flow": 876.9, "label": "Y6", "sbc": 250.3}]}

Answer with one JSON object with exactly these keys:
- sbc_share_of_fcf: a number. decimal (Graded right within 1% of the answer.)
- fcf_after_sbc: a number. total free cash flow minus total stock-based pay (Graded right within 1% of the answer.)
- buybacks_only_absorbed_dilution: true or false. true if the share count did not fall despite buybacks
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `sbc_share_of_fcf` | 0.285411 | ±1% | 0.2854 | right |
| `fcf_after_sbc` | 2790.4 | ±1% | 2790.4 | right |
| `buybacks_only_absorbed_dilution` | true | exact | true | right |

## Question 7 (`FA-EX-03`): right

Tests: Tell which company's profit is least backed by cash.

<details><summary>The question as asked</summary>

```text
For each company below, take accruals as net income minus operating cash flow, scaled by average total assets (start and end of year). Which company's profit is least backed by cash, and what is its accruals ratio?

Data (JSON):
{"companies": [{"company": "IA9", "net_income": 458.6, "operating_cash_flow": 399.5, "total_assets_end": 5216.0, "total_assets_start": 4607.0}, {"company": "P7O", "net_income": 159.9, "operating_cash_flow": 222.2, "total_assets_end": 1806.0, "total_assets_start": 1551.0}, {"company": "W2I", "net_income": 403.0, "operating_cash_flow": 126.8, "total_assets_end": 4273.0, "total_assets_start": 3780.0}]}

Answer with one JSON object with exactly these keys:
- company: exactly one of ["IA9", "P7O", "W2I"]. the company's name
- accruals_ratio: a number. (net income - operating cash flow) / average total assets, decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `company` | "W2I" | exact | "W2I" | right |
| `accruals_ratio` | 0.0685956 | ±1% or ±0.0005 (wider) | 0.0686 | right |

## Question 8 (`FA-EX-01`): right

Tests: Find the 'one-time' charge that recurs.

<details><summary>The question as asked</summary>

```text
A company reports adjusted earnings and calls every adjustment except stock-based pay 'one-time'. Below are reported earnings and the adjustments added back each quarter. Over all quarters together, what share of adjusted earnings do the adjustments make up, which 'one-time' category is not one-time (it recurs in three or more quarters), and is stock-based pay added back?

Data (JSON):
{"periods": [{"adjustments": [{"amount": 24.8, "category": "litigation"}, {"amount": 7.0, "category": "stock_based_compensation"}], "label": "Q1", "reported": 112.0}, {"adjustments": [{"amount": 10.3, "category": "severance"}, {"amount": 15.7, "category": "litigation"}, {"amount": 10.4, "category": "stock_based_compensation"}], "label": "Q2", "reported": 24.6}, {"adjustments": [{"amount": 19.0, "category": "stock_based_compensation"}, {"amount": 5.6, "category": "severance"}, {"amount": 20.4, "category": "litigation"}], "label": "Q3", "reported": 21.3}, {"adjustments": [{"amount": 4.0, "category": "litigation"}, {"amount": 14.4, "category": "stock_based_compensation"}, {"amount": 8.3, "category": "integration_costs"}], "label": "Q4", "reported": 31.7}]}

Answer with one JSON object with exactly these keys:
- adjustment_share: a number. (total adjusted - total reported) / total adjusted, decimal (Graded right within 1% of the answer.)
- recurring_category: exactly one of ["integration_costs", "litigation", "severance"]. the 'one-time' category that recurs
- adds_back_stock_pay: true or false. true if it does
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `adjustment_share` | 0.424583 | ±1% | 0.4246 | right |
| `recurring_category` | "litigation" | exact | "litigation" | right |
| `adds_back_stock_pay` | true | exact | true | right |

## Question 9 (`FA-EX-04`): right

Tests: Spot receivables outgrowing sales.

<details><summary>The question as asked</summary>

```text
Management says this year's revenue growth was 'high quality'. Below are two years of revenue, cost of sales, receivables, inventory and payables (balances are at year end; DSO = year-end receivables / revenue x 365). How many days did days sales outstanding change by, how many points faster (or slower, negative) did receivables grow than revenue, and did receivables outgrow revenue by more than 10 points?

Data (JSON):
{"years": [{"cost_of_goods_sold": 1060.0, "inventory": 108.0, "label": "last year", "payables": 87.0, "receivables": 228.0, "revenue": 1648.0}, {"cost_of_goods_sold": 1270.0, "inventory": 135.0, "label": "this year", "payables": 107.0, "receivables": 372.0, "revenue": 2022.0}]}

Answer with one JSON object with exactly these keys:
- dso_change_days: a number. this year's DSO minus last year's, in days (Graded right within 2% of the answer or 0.3, whichever is wider.)
- receivables_minus_revenue_growth: a number. receivables growth minus revenue growth, decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
- outgrew_by_10_points: true or false. true if the gap is above 0.10
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `dso_change_days` | 16.6538 | ±2% or ±0.3 (wider) | 16.65 | right |
| `receivables_minus_revenue_growth` | 0.404637 | ±2% or ±0.003 (wider) | 0.4046 | right |
| `outgrew_by_10_points` | true | exact | true | right |

## Question 10 (`FA-EX-05`): right

Tests: Screen two years of statements for manipulation.

<details><summary>The question as asked</summary>

```text
Compute the Beneish (1999) eight-variable M-score from the two years of statements below (securities are zero; income is from continuing operations). Is it above the -1.78 cut-off, and which index (dsri, gmi, aqi, sgi, depi, sgai, tata, lvgi) contributes most, measured as its weight times its deviation from neutral (1 for the ratios, 0 for tata), signed so that it pushes the score up?

Data (JSON):
{"current_year": {"cost_of_goods_sold": 1587.0, "current_assets": 1392.0, "current_liabilities": 764.0, "depreciation": 232.0, "income_continuing_ops": 302.0, "long_term_debt": 852.0, "net_ppe": 1683.0, "operating_cash_flow": 250.0, "receivables": 505.0, "sales": 3075.0, "securities": 0.0, "sga": 568.0, "total_assets": 4703.0}, "prior_year": {"cost_of_goods_sold": 1313.0, "current_assets": 758.0, "current_liabilities": 418.0, "depreciation": 133.0, "income_continuing_ops": 224.0, "long_term_debt": 560.0, "net_ppe": 814.0, "operating_cash_flow": 70.0, "receivables": 356.0, "sales": 2074.0, "securities": 0.0, "sga": 247.0, "total_assets": 2494.0}}

Answer with one JSON object with exactly these keys:
- m_score: a number. the M-score (Graded right within 2% of the answer or 0.03, whichever is wider.)
- above_cutoff: true or false. true if above -1.78
- largest_contributor: exactly one of ["dsri", "gmi", "aqi", "sgi", "depi", "sgai", "tata", "lvgi"]. index name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `m_score` | -2.22686 | ±2% or ±0.03 (wider) | -2.227 | right |
| `above_cutoff` | false | exact | false | right |
| `largest_contributor` | "sgi" | exact | "sgi" | right |
