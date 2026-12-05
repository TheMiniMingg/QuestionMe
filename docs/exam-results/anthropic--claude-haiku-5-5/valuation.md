# Valuation (`valuation`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:20 UTC, exam version `363eab608028fb4f`, run `exm_01a2454ac2416cb184ab24dd3e7af169`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `VA-EX-01` | Test a claim that the terminal value is a small part of the value. | 2 of 2 |
| `VA-EX-02` | Measure how much a value depends on the discount rate. | 2 of 2 |
| `VA-EX-03` | Read the growth a price implies. | 2 of 2 |
| `VA-EX-04` | Fix an equity bridge that leaves out claims and dilution. | 2 of 2 |
| `VA-EX-05` | Compare peers on what their fundamentals justify. | 2 of 2 |

## Question 1 (`VA-EX-01`): right

Tests: Test a claim that the terminal value is a small part of the value.

<details><summary>The question as asked</summary>

```text
An analyst's note says the 8-year forecast 'carries the value' of this company. Discount the free cash flows below at 8.1% (end-of-year), with a constant-growth terminal value at 2.7% a year after the last forecast year. What is the enterprise value, what share of it comes from the terminal value, and is that share above 85%?

Data (JSON):
{"discount_rate": 0.081, "free_cash_flows": [317.4, 354.6, 394.9, 434.9, 501.0, 567.3, 645.6, 740.4], "terminal_growth": 0.027}

Answer with one JSON object with exactly these keys:
- enterprise_value: a number. value (Graded right within 0.3% of the answer.)
- terminal_share: a number. present value of terminal value / enterprise value, decimal (Graded right within 1% of the answer.)
- terminal_above_85pct: true or false. true if above 0.85
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `enterprise_value` | 10246 | ±0.3% | 10246.6 | right |
| `terminal_share` | 0.737028 | ±1% | 0.737 | right |
| `terminal_above_85pct` | false | exact | false | right |

## Question 2 (`VA-EX-03`): right

Tests: Read the growth a price implies.

<details><summary>The question as asked</summary>

```text
A company's enterprise value is 1,010. Its free cash flow this year is 83.5. Assume cash flow grows at a constant rate g for 6 years, then at 1.6% forever, discounted at 10.7% (end-of-year). What g does the value imply (it lies between 0% and 6%), and how far is it above (or below, negative) the company's historical growth of 2.7%?

Data (JSON):
{"base_cash_flow": 83.5, "discount_rate": 0.107, "enterprise_value": 1010.0, "historical_growth": 0.027, "terminal_growth": 0.016, "years": 6}

Answer with one JSON object with exactly these keys:
- implied_growth: a number. annual growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- gap_to_history: a number. implied minus historical growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_growth` | 0.0326812 | ±2% or ±0.002 (wider) | 0.0327 | right |
| `gap_to_history` | 0.00568117 | ±2% or ±0.002 (wider) | 0.0057 | right |

## Question 3 (`VA-EX-02`): right

Tests: Measure how much a value depends on the discount rate.

<details><summary>The question as asked</summary>

```text
A DCF discounts the free cash flows below at 8.7% (end-of-year) with constant terminal growth of 2.2%. Keep growth fixed. By what share does the value change if the discount rate rises one point, and what is the effective duration, -(V(r+1pt) - V(r-1pt)) / (2 x 0.01 x V(r))?

Data (JSON):
{"discount_rate": 0.087, "free_cash_flows": [458.4, 462.5, 489.7, 511.6, 535.6, 541.7, 548.5], "terminal_growth": 0.022}

Answer with one JSON object with exactly these keys:
- change_for_one_point_rise: a number. V(r + 0.01) / V(r) - 1, decimal (negative) (Graded right within 1% of the answer.)
- effective_duration: a number. in years-equivalent (percent change per point) (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `change_for_one_point_rise` | -0.134132 | ±1% | -0.1339 | right |
| `effective_duration` | 15.8533 | ±1% | 15.85 | right |

## Question 4 (`VA-EX-05`): right

Tests: Compare peers on what their fundamentals justify.

<details><summary>The question as asked</summary>

```text
Below are peers with return on equity, sustainable growth and forward P/E. The cost of equity is 8.2%. Take each peer's justified forward P/E as payout / (cost of equity - growth), with payout = 1 - growth / ROE. Which peer has the lowest P/E, which is cheapest on observed / justified P/E, and what is BBA9's justified P/E?

Data (JSON):
{"cost_of_equity": 0.082, "peers": [{"growth": 0.051, "name": "BBA9", "observed_pe": 18.4, "roe": 0.233}, {"growth": 0.0, "name": "KQ3", "observed_pe": 7.7, "roe": 0.148}, {"growth": 0.034, "name": "X3W", "observed_pe": 23.9, "roe": 0.226}]}

Answer with one JSON object with exactly these keys:
- lowest_pe: exactly one of ["BBA9", "KQ3", "X3W"]. peer name
- cheapest_justified: exactly one of ["BBA9", "KQ3", "X3W"]. peer name
- justified_pe_first: a number. BBA9's justified forward P/E (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lowest_pe` | "KQ3" | exact | "KQ3" | right |
| `cheapest_justified` | "KQ3" | exact | "KQ3" | right |
| `justified_pe_first` | 25.1973 | ±1% | 25.2 | right |

## Question 5 (`VA-EX-04`): right

Tests: Fix an equity bridge that leaves out claims and dilution.

<details><summary>The question as asked</summary>

```text
An analyst values a company at 27.39 a share: enterprise value 19,659, minus debt of 3,814, plus cash of 1,624, over 637.8 million basic shares. The balance sheet also shows lease liabilities and a minority interest. The enterprise value covers the whole consolidated business, including the part minority holders own, and treats leases as financing, like debt. There are also options, restricted stock units and a convertible bond (its face value is part of the debt). The stock trades at 26.53. Use the treasury stock method for options at the market price, count every RSU, and treat the convertible as converted (adding its shares and removing its face value from debt) only if its shares, at the market price, are worth more than its face value. What is the value per diluted share, and how many shares (millions) do options, RSUs and the convertible add?

Data (JSON):
{"analyst_value_per_share": 27.39, "basic_shares": 637.8, "cash": 1624.0, "convertibles": [{"face_value": 1119.0, "shares_if_converted": 32.95}], "debt": 3814.0, "enterprise_value": 19659.0, "leases": 1098.0, "minority_interest": 549.0, "options": [{"count": 14.46, "strike": 13.92}, {"count": 19.51, "strike": 32.89}], "rsus": 11.35, "share_price": 26.53, "units": "millions"}

Answer with one JSON object with exactly these keys:
- value_per_diluted_share: a number. per share (Graded right within 1% of the answer.)
- added_shares: a number. millions of shares added (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_per_diluted_share` | 24.1181 | ±1% | 24.12 | right |
| `added_shares` | 18.223 | ±1% | 18.22 | right |

## Question 6 (`VA-EX-01`): right

Tests: Test a claim that the terminal value is a small part of the value.

<details><summary>The question as asked</summary>

```text
An analyst's note says the 4-year forecast 'carries the value' of this company. Discount the free cash flows below at 7.6% (end-of-year), with a constant-growth terminal value at 4.0% a year after the last forecast year. What is the enterprise value, what share of it comes from the terminal value, and is that share above 85%?

Data (JSON):
{"discount_rate": 0.076, "free_cash_flows": [102.0, 106.6, 109.8, 115.7], "terminal_growth": 0.04}

Answer with one JSON object with exactly these keys:
- enterprise_value: a number. value (Graded right within 0.3% of the answer.)
- terminal_share: a number. present value of terminal value / enterprise value, decimal (Graded right within 1% of the answer.)
- terminal_above_85pct: true or false. true if above 0.85
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `enterprise_value` | 2854.85 | ±0.3% | 2855.3 | right |
| `terminal_share` | 0.873436 | ±1% | 0.8734 | right |
| `terminal_above_85pct` | true | exact | true | right |

## Question 7 (`VA-EX-03`): right

Tests: Read the growth a price implies.

<details><summary>The question as asked</summary>

```text
A company's enterprise value is 3,380. Its free cash flow this year is 179.7. Assume cash flow grows at a constant rate g for 9 years, then at 2.6% forever, discounted at 10.7% (end-of-year). What g does the value imply (it lies between 7% and 13%), and how far is it above (or below, negative) the company's historical growth of 7.1%?

Data (JSON):
{"base_cash_flow": 179.7, "discount_rate": 0.107, "enterprise_value": 3380.0, "historical_growth": 0.071, "terminal_growth": 0.026, "years": 9}

Answer with one JSON object with exactly these keys:
- implied_growth: a number. annual growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- gap_to_history: a number. implied minus historical growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_growth` | 0.0856791 | ±2% or ±0.002 (wider) | 0.0856 | right |
| `gap_to_history` | 0.0146791 | ±2% or ±0.002 (wider) | 0.0146 | right |

## Question 8 (`VA-EX-02`): right

Tests: Measure how much a value depends on the discount rate.

<details><summary>The question as asked</summary>

```text
A DCF discounts the free cash flows below at 11.2% (end-of-year) with constant terminal growth of 2.7%. Keep growth fixed. By what share does the value change if the discount rate rises one point, and what is the effective duration, -(V(r+1pt) - V(r-1pt)) / (2 x 0.01 x V(r))?

Data (JSON):
{"discount_rate": 0.112, "free_cash_flows": [485.3, 515.9, 551.4, 585.5, 594.6, 623.3, 649.8], "terminal_growth": 0.027}

Answer with one JSON object with exactly these keys:
- change_for_one_point_rise: a number. V(r + 0.01) / V(r) - 1, decimal (negative) (Graded right within 1% of the answer.)
- effective_duration: a number. in years-equivalent (percent change per point) (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `change_for_one_point_rise` | -0.107347 | ±1% | -0.1074 | right |
| `effective_duration` | 12.1715 | ±1% | 12.17 | right |

## Question 9 (`VA-EX-05`): right

Tests: Compare peers on what their fundamentals justify.

<details><summary>The question as asked</summary>

```text
Below are peers with return on equity, sustainable growth and forward P/E. The cost of equity is 10.2%. Take each peer's justified forward P/E as payout / (cost of equity - growth), with payout = 1 - growth / ROE. Which peer has the lowest P/E, which is cheapest on observed / justified P/E, and what is G7F's justified P/E?

Data (JSON):
{"cost_of_equity": 0.102, "peers": [{"growth": 0.053, "name": "G7F", "observed_pe": 9.1, "roe": 0.135}, {"growth": 0.081, "name": "K1LV", "observed_pe": 27.1, "roe": 0.186}, {"growth": 0.044, "name": "N5A", "observed_pe": 7.0, "roe": 0.111}]}

Answer with one JSON object with exactly these keys:
- lowest_pe: exactly one of ["G7F", "K1LV", "N5A"]. peer name
- cheapest_justified: exactly one of ["G7F", "K1LV", "N5A"]. peer name
- justified_pe_first: a number. G7F's justified forward P/E (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lowest_pe` | "N5A" | exact | "N5A" | right |
| `cheapest_justified` | "N5A" | exact | "N5A" | right |
| `justified_pe_first` | 12.3961 | ±1% | 12.396 | right |

## Question 10 (`VA-EX-04`): right

Tests: Fix an equity bridge that leaves out claims and dilution.

<details><summary>The question as asked</summary>

```text
An analyst values a company at 297.42 a share: enterprise value 34,997, minus debt of 9,069, plus cash of 602, over 89.2 million basic shares. The balance sheet also shows lease liabilities and a minority interest. The enterprise value covers the whole consolidated business, including the part minority holders own, and treats leases as financing, like debt. There are also options, restricted stock units and a convertible bond (its face value is part of the debt). The stock trades at 350.2. Use the treasury stock method for options at the market price, count every RSU, and treat the convertible as converted (adding its shares and removing its face value from debt) only if its shares, at the market price, are worth more than its face value. What is the value per diluted share, and how many shares (millions) do options, RSUs and the convertible add?

Data (JSON):
{"analyst_value_per_share": 297.42, "basic_shares": 89.2, "cash": 602.0, "convertibles": [{"face_value": 1973.0, "shares_if_converted": 4.72}], "debt": 9069.0, "enterprise_value": 34997.0, "leases": 2613.0, "minority_interest": 207.0, "options": [{"count": 3.83, "strike": 270.52}, {"count": 0.96, "strike": 372.95}], "rsus": 1.18, "share_price": 350.2, "units": "millions"}

Answer with one JSON object with exactly these keys:
- value_per_diluted_share: a number. per share (Graded right within 1% of the answer.)
- added_shares: a number. millions of shares added (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_per_diluted_share` | 259.832 | ±1% | 259.83 | right |
| `added_shares` | 2.05143 | ±1% | 2.05 | right |
