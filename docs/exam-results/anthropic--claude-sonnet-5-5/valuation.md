# Valuation (`valuation`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 09:00 UTC, exam version `363eab608028fb4f`, run `exm_01a2456eb6050b3cbfa1fce56db30e0b`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `VA-EX-01` | Test a claim that the terminal value is a small part of the value. | 2 of 2 |
| `VA-EX-02` | Measure how much a value depends on the discount rate. | 2 of 2 |
| `VA-EX-03` | Read the growth a price implies. | 2 of 2 |
| `VA-EX-04` | Fix an equity bridge that leaves out claims and dilution. | 2 of 2 |
| `VA-EX-05` | Compare peers on what their fundamentals justify. | 2 of 2 |

## Question 1 (`VA-EX-02`): right

Tests: Measure how much a value depends on the discount rate.

<details><summary>The question as asked</summary>

```text
A DCF discounts the free cash flows below at 7.3% (end-of-year) with constant terminal growth of 3.1%. Keep growth fixed. By what share does the value change if the discount rate rises one point, and what is the effective duration, -(V(r+1pt) - V(r-1pt)) / (2 x 0.01 x V(r))?

Data (JSON):
{"discount_rate": 0.073, "free_cash_flows": [501.4, 499.0, 507.9, 521.4, 517.4, 519.4, 522.9], "terminal_growth": 0.031}

Answer with one JSON object with exactly these keys:
- change_for_one_point_rise: a number. V(r + 0.01) / V(r) - 1, decimal (negative) (Graded right within 1% of the answer.)
- effective_duration: a number. in years-equivalent (percent change per point) (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `change_for_one_point_rise` | -0.189109 | ±1% | -0.1891 | right |
| `effective_duration` | 24.8072 | ±1% | 24.81 | right |

## Question 2 (`VA-EX-03`): right

Tests: Read the growth a price implies.

<details><summary>The question as asked</summary>

```text
A company's enterprise value is 2,300. Its free cash flow this year is 93.0. Assume cash flow grows at a constant rate g for 8 years, then at 2.2% forever, discounted at 7.4% (end-of-year). What g does the value imply (it lies between 3% and 9%), and how far is it above (or below, negative) the company's historical growth of 10.8%?

Data (JSON):
{"base_cash_flow": 93.0, "discount_rate": 0.074, "enterprise_value": 2300.0, "historical_growth": 0.108, "terminal_growth": 0.022, "years": 8}

Answer with one JSON object with exactly these keys:
- implied_growth: a number. annual growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- gap_to_history: a number. implied minus historical growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_growth` | 0.0568875 | ±2% or ±0.002 (wider) | 0.0569 | right |
| `gap_to_history` | -0.0511125 | ±2% or ±0.002 (wider) | -0.0511 | right |

## Question 3 (`VA-EX-01`): right

Tests: Test a claim that the terminal value is a small part of the value.

<details><summary>The question as asked</summary>

```text
An analyst's note says the 4-year forecast 'carries the value' of this company. Discount the free cash flows below at 6.7% (end-of-year), with a constant-growth terminal value at 3.4% a year after the last forecast year. What is the enterprise value, what share of it comes from the terminal value, and is that share above 85%?

Data (JSON):
{"discount_rate": 0.067, "free_cash_flows": [230.2, 244.8, 258.2, 264.4], "terminal_growth": 0.034}

Answer with one JSON object with exactly these keys:
- enterprise_value: a number. value (Graded right within 0.3% of the answer.)
- terminal_share: a number. present value of terminal value / enterprise value, decimal (Graded right within 1% of the answer.)
- terminal_above_85pct: true or false. true if above 0.85
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `enterprise_value` | 7238.92 | ±0.3% | 7238.9 | right |
| `terminal_share` | 0.882951 | ±1% | 0.883 | right |
| `terminal_above_85pct` | true | exact | true | right |

## Question 4 (`VA-EX-04`): right

Tests: Fix an equity bridge that leaves out claims and dilution.

<details><summary>The question as asked</summary>

```text
An analyst values a company at 16.2 a share: enterprise value 3,034, minus debt of 754, plus cash of 219, over 154.3 million basic shares. The balance sheet also shows lease liabilities and a minority interest. The enterprise value covers the whole consolidated business, including the part minority holders own, and treats leases as financing, like debt. There are also options, restricted stock units and a convertible bond (its face value is part of the debt). The stock trades at 18.03. Use the treasury stock method for options at the market price, count every RSU, and treat the convertible as converted (adding its shares and removing its face value from debt) only if its shares, at the market price, are worth more than its face value. What is the value per diluted share, and how many shares (millions) do options, RSUs and the convertible add?

Data (JSON):
{"analyst_value_per_share": 16.2, "basic_shares": 154.3, "cash": 219.0, "convertibles": [{"face_value": 129.0, "shares_if_converted": 7.78}], "debt": 754.0, "enterprise_value": 3034.0, "leases": 229.0, "minority_interest": 84.0, "options": [{"count": 4.79, "strike": 9.72}, {"count": 4.22, "strike": 24.36}], "rsus": 2.68, "share_price": 18.03, "units": "millions"}

Answer with one JSON object with exactly these keys:
- value_per_diluted_share: a number. per share (Graded right within 1% of the answer.)
- added_shares: a number. millions of shares added (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_per_diluted_share` | 13.865 | ±1% | 13.865 | right |
| `added_shares` | 12.6677 | ±1% | 12.668 | right |

## Question 5 (`VA-EX-05`): right

Tests: Compare peers on what their fundamentals justify.

<details><summary>The question as asked</summary>

```text
Below are peers with return on equity, sustainable growth and forward P/E. The cost of equity is 9.6%. Take each peer's justified forward P/E as payout / (cost of equity - growth), with payout = 1 - growth / ROE. Which peer has the lowest P/E, which is cheapest on observed / justified P/E, and what is FAC6's justified P/E?

Data (JSON):
{"cost_of_equity": 0.096, "peers": [{"growth": 0.053, "name": "FAC6", "observed_pe": 18.0, "roe": 0.129}, {"growth": 0.054, "name": "FGA2", "observed_pe": 11.9, "roe": 0.165}, {"growth": 0.041, "name": "XWY9", "observed_pe": 10.4, "roe": 0.128}]}

Answer with one JSON object with exactly these keys:
- lowest_pe: exactly one of ["FAC6", "FGA2", "XWY9"]. peer name
- cheapest_justified: exactly one of ["FAC6", "FGA2", "XWY9"]. peer name
- justified_pe_first: a number. FAC6's justified forward P/E (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lowest_pe` | "XWY9" | exact | "XWY9" | right |
| `cheapest_justified` | "FGA2" | exact | "FGA2" | right |
| `justified_pe_first` | 13.7011 | ±1% | 13.7 | right |

## Question 6 (`VA-EX-02`): right

Tests: Measure how much a value depends on the discount rate.

<details><summary>The question as asked</summary>

```text
A DCF discounts the free cash flows below at 11.1% (end-of-year) with constant terminal growth of 2.4%. Keep growth fixed. By what share does the value change if the discount rate rises one point, and what is the effective duration, -(V(r+1pt) - V(r-1pt)) / (2 x 0.01 x V(r))?

Data (JSON):
{"discount_rate": 0.111, "free_cash_flows": [129.7, 131.5, 136.3, 139.3, 141.0, 146.5, 143.8, 141.7], "terminal_growth": 0.024}

Answer with one JSON object with exactly these keys:
- change_for_one_point_rise: a number. V(r + 0.01) / V(r) - 1, decimal (negative) (Graded right within 1% of the answer.)
- effective_duration: a number. in years-equivalent (percent change per point) (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `change_for_one_point_rise` | -0.100849 | ±1% | -0.1009 | right |
| `effective_duration` | 11.3847 | ±1% | 11.38 | right |

## Question 7 (`VA-EX-03`): right

Tests: Read the growth a price implies.

<details><summary>The question as asked</summary>

```text
A company's enterprise value is 4,230. Its free cash flow this year is 72.1. Assume cash flow grows at a constant rate g for 7 years, then at 2.2% forever, discounted at 7.9% (end-of-year). What g does the value imply (it lies between 20% and 26%), and how far is it above (or below, negative) the company's historical growth of 6.0%?

Data (JSON):
{"base_cash_flow": 72.1, "discount_rate": 0.079, "enterprise_value": 4230.0, "historical_growth": 0.06, "terminal_growth": 0.022, "years": 7}

Answer with one JSON object with exactly these keys:
- implied_growth: a number. annual growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- gap_to_history: a number. implied minus historical growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_growth` | 0.235228 | ±2% or ±0.002 (wider) | 0.2352 | right |
| `gap_to_history` | 0.175228 | ±2% or ±0.002 (wider) | 0.1752 | right |

## Question 8 (`VA-EX-01`): right

Tests: Test a claim that the terminal value is a small part of the value.

<details><summary>The question as asked</summary>

```text
An analyst's note says the 7-year forecast 'carries the value' of this company. Discount the free cash flows below at 11.4% (end-of-year), with a constant-growth terminal value at 2.2% a year after the last forecast year. What is the enterprise value, what share of it comes from the terminal value, and is that share above 85%?

Data (JSON):
{"discount_rate": 0.114, "free_cash_flows": [99.9, 104.4, 112.9, 118.7, 127.9, 134.0, 140.3], "terminal_growth": 0.022}

Answer with one JSON object with exactly these keys:
- enterprise_value: a number. value (Graded right within 0.3% of the answer.)
- terminal_share: a number. present value of terminal value / enterprise value, decimal (Graded right within 1% of the answer.)
- terminal_above_85pct: true or false. true if above 0.85
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `enterprise_value` | 1275.12 | ±0.3% | 1275.1 | right |
| `terminal_share` | 0.57408 | ±1% | 0.574 | right |
| `terminal_above_85pct` | false | exact | false | right |

## Question 9 (`VA-EX-04`): right

Tests: Fix an equity bridge that leaves out claims and dilution.

<details><summary>The question as asked</summary>

```text
An analyst values a company at 93.94 a share: enterprise value 15,812, minus debt of 3,203, plus cash of 1,689, over 152.2 million basic shares. The balance sheet also shows lease liabilities and a minority interest. The enterprise value covers the whole consolidated business, including the part minority holders own, and treats leases as financing, like debt. There are also options, restricted stock units and a convertible bond (its face value is part of the debt). The stock trades at 111.43. Use the treasury stock method for options at the market price, count every RSU, and treat the convertible as converted (adding its shares and removing its face value from debt) only if its shares, at the market price, are worth more than its face value. What is the value per diluted share, and how many shares (millions) do options, RSUs and the convertible add?

Data (JSON):
{"analyst_value_per_share": 93.94, "basic_shares": 152.2, "cash": 1689.0, "convertibles": [{"face_value": 541.0, "shares_if_converted": 4.21}], "debt": 3203.0, "enterprise_value": 15812.0, "leases": 454.0, "minority_interest": 24.0, "options": [{"count": 2.12, "strike": 93.92}, {"count": 2.83, "strike": 122.31}], "rsus": 4.25, "share_price": 111.43, "units": "millions"}

Answer with one JSON object with exactly these keys:
- value_per_diluted_share: a number. per share (Graded right within 1% of the answer.)
- added_shares: a number. millions of shares added (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_per_diluted_share` | 88.1472 | ±1% | 88.15 | right |
| `added_shares` | 4.58313 | ±1% | 4.583 | right |

## Question 10 (`VA-EX-05`): right

Tests: Compare peers on what their fundamentals justify.

<details><summary>The question as asked</summary>

```text
Below are peers with return on equity, sustainable growth and forward P/E. The cost of equity is 10.7%. Take each peer's justified forward P/E as payout / (cost of equity - growth), with payout = 1 - growth / ROE. Which peer has the lowest P/E, which is cheapest on observed / justified P/E, and what is IME7's justified P/E?

Data (JSON):
{"cost_of_equity": 0.107, "peers": [{"growth": 0.031, "name": "IME7", "observed_pe": 13.5, "roe": 0.335}, {"growth": 0.079, "name": "L3U", "observed_pe": 39.8, "roe": 0.349}, {"growth": 0.038, "name": "UH4", "observed_pe": 12.5, "roe": 0.26}, {"growth": 0.023, "name": "X7W", "observed_pe": 16.2, "roe": 0.287}, {"growth": 0.062, "name": "Y9S", "observed_pe": 19.2, "roe": 0.276}]}

Answer with one JSON object with exactly these keys:
- lowest_pe: exactly one of ["IME7", "L3U", "UH4", "X7W", "Y9S"]. peer name
- cheapest_justified: exactly one of ["IME7", "L3U", "UH4", "X7W", "Y9S"]. peer name
- justified_pe_first: a number. IME7's justified forward P/E (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lowest_pe` | "UH4" | exact | "UH4" | right |
| `cheapest_justified` | "UH4" | exact | "UH4" | right |
| `justified_pe_first` | 11.9403 | ±1% | 11.94 | right |
