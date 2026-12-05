# Valuation (`valuation`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:59 UTC, exam version `363eab608028fb4f`, run `exm_01a2456e363a0a58f320482e269f9411`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `VA-EX-01` | Test a claim that the terminal value is a small part of the value. | 2 of 2 |
| `VA-EX-02` | Measure how much a value depends on the discount rate. | 2 of 2 |
| `VA-EX-03` | Read the growth a price implies. | 2 of 2 |
| `VA-EX-04` | Fix an equity bridge that leaves out claims and dilution. | 2 of 2 |
| `VA-EX-05` | Compare peers on what their fundamentals justify. | 2 of 2 |

## Question 1 (`VA-EX-03`): right

Tests: Read the growth a price implies.

<details><summary>The question as asked</summary>

```text
A company's enterprise value is 8,310. Its free cash flow this year is 282.0. Assume cash flow grows at a constant rate g for 9 years, then at 1.9% forever, discounted at 10.3% (end-of-year). What g does the value imply (it lies between 13% and 19%), and how far is it above (or below, negative) the company's historical growth of 5.3%?

Data (JSON):
{"base_cash_flow": 282.0, "discount_rate": 0.103, "enterprise_value": 8310.0, "historical_growth": 0.053, "terminal_growth": 0.019, "years": 9}

Answer with one JSON object with exactly these keys:
- implied_growth: a number. annual growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- gap_to_history: a number. implied minus historical growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_growth` | 0.153423 | ±2% or ±0.002 (wider) | 0.1532 | right |
| `gap_to_history` | 0.100423 | ±2% or ±0.002 (wider) | 0.1002 | right |

## Question 2 (`VA-EX-05`): right

Tests: Compare peers on what their fundamentals justify.

<details><summary>The question as asked</summary>

```text
Below are peers with return on equity, sustainable growth and forward P/E. The cost of equity is 10.9%. Take each peer's justified forward P/E as payout / (cost of equity - growth), with payout = 1 - growth / ROE. Which peer has the lowest P/E, which is cheapest on observed / justified P/E, and what is HUW2's justified P/E?

Data (JSON):
{"cost_of_equity": 0.109, "peers": [{"growth": 0.036, "name": "HUW2", "observed_pe": 15.3, "roe": 0.212}, {"growth": 0.056, "name": "W7ZX", "observed_pe": 11.2, "roe": 0.111}, {"growth": 0.042, "name": "Z4L", "observed_pe": 15.3, "roe": 0.198}]}

Answer with one JSON object with exactly these keys:
- lowest_pe: exactly one of ["HUW2", "W7ZX", "Z4L"]. peer name
- cheapest_justified: exactly one of ["HUW2", "W7ZX", "Z4L"]. peer name
- justified_pe_first: a number. HUW2's justified forward P/E (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lowest_pe` | "W7ZX" | exact | "W7ZX" | right |
| `cheapest_justified` | "W7ZX" | exact | "W7ZX" | right |
| `justified_pe_first` | 11.3724 | ±1% | 11.37 | right |

## Question 3 (`VA-EX-01`): right

Tests: Test a claim that the terminal value is a small part of the value.

<details><summary>The question as asked</summary>

```text
An analyst's note says the 3-year forecast 'carries the value' of this company. Discount the free cash flows below at 7.8% (end-of-year), with a constant-growth terminal value at 4.0% a year after the last forecast year. What is the enterprise value, what share of it comes from the terminal value, and is that share above 85%?

Data (JSON):
{"discount_rate": 0.078, "free_cash_flows": [223.4, 244.4, 268.2], "terminal_growth": 0.04}

Answer with one JSON object with exactly these keys:
- enterprise_value: a number. value (Graded right within 0.3% of the answer.)
- terminal_share: a number. present value of terminal value / enterprise value, decimal (Graded right within 1% of the answer.)
- terminal_above_85pct: true or false. true if above 0.85
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `enterprise_value` | 6491.03 | ±0.3% | 6491.02 | right |
| `terminal_share` | 0.90269 | ±1% | 0.9027 | right |
| `terminal_above_85pct` | true | exact | true | right |

## Question 4 (`VA-EX-02`): right

Tests: Measure how much a value depends on the discount rate.

<details><summary>The question as asked</summary>

```text
A DCF discounts the free cash flows below at 8.7% (end-of-year) with constant terminal growth of 1.4%. Keep growth fixed. By what share does the value change if the discount rate rises one point, and what is the effective duration, -(V(r+1pt) - V(r-1pt)) / (2 x 0.01 x V(r))?

Data (JSON):
{"discount_rate": 0.087, "free_cash_flows": [284.7, 331.3, 379.3, 437.9, 513.3, 600.6, 706.6, 815.9], "terminal_growth": 0.014}

Answer with one JSON object with exactly these keys:
- change_for_one_point_rise: a number. V(r + 0.01) / V(r) - 1, decimal (negative) (Graded right within 1% of the answer.)
- effective_duration: a number. in years-equivalent (percent change per point) (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `change_for_one_point_rise` | -0.138808 | ±1% | -0.1388 | right |
| `effective_duration` | 16.1552 | ±1% | 16.16 | right |

## Question 5 (`VA-EX-04`): right

Tests: Fix an equity bridge that leaves out claims and dilution.

<details><summary>The question as asked</summary>

```text
An analyst values a company at 151.89 a share: enterprise value 45,446, minus debt of 3,952, plus cash of 518, over 276.6 million basic shares. The balance sheet also shows lease liabilities and a minority interest. The enterprise value covers the whole consolidated business, including the part minority holders own, and treats leases as financing, like debt. There are also options, restricted stock units and a convertible bond (its face value is part of the debt). The stock trades at 160.02. Use the treasury stock method for options at the market price, count every RSU, and treat the convertible as converted (adding its shares and removing its face value from debt) only if its shares, at the market price, are worth more than its face value. What is the value per diluted share, and how many shares (millions) do options, RSUs and the convertible add?

Data (JSON):
{"analyst_value_per_share": 151.89, "basic_shares": 276.6, "cash": 518.0, "convertibles": [{"face_value": 800.0, "shares_if_converted": 6.95}], "debt": 3952.0, "enterprise_value": 45446.0, "leases": 1337.0, "minority_interest": 1404.0, "options": [{"count": 10.55, "strike": 71.63}, {"count": 4.72, "strike": 242.58}], "rsus": 3.18, "share_price": 160.02, "units": "millions"}

Answer with one JSON object with exactly these keys:
- value_per_diluted_share: a number. per share (Graded right within 1% of the answer.)
- added_shares: a number. millions of shares added (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_per_diluted_share` | 136.968 | ±1% | 136.97 | right |
| `added_shares` | 15.9575 | ±1% | 15.96 | right |

## Question 6 (`VA-EX-03`): right

Tests: Read the growth a price implies.

<details><summary>The question as asked</summary>

```text
A company's enterprise value is 4,130. Its free cash flow this year is 290.2. Assume cash flow grows at a constant rate g for 6 years, then at 2.4% forever, discounted at 9.8% (end-of-year). What g does the value imply (it lies between 1% and 7%), and how far is it above (or below, negative) the company's historical growth of 4.2%?

Data (JSON):
{"base_cash_flow": 290.2, "discount_rate": 0.098, "enterprise_value": 4130.0, "historical_growth": 0.042, "terminal_growth": 0.024, "years": 6}

Answer with one JSON object with exactly these keys:
- implied_growth: a number. annual growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
- gap_to_history: a number. implied minus historical growth, decimal (Graded right within 2% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_growth` | 0.029668 | ±2% or ±0.002 (wider) | 0.0294 | right |
| `gap_to_history` | -0.012332 | ±2% or ±0.002 (wider) | -0.0126 | right |

## Question 7 (`VA-EX-05`): right

Tests: Compare peers on what their fundamentals justify.

<details><summary>The question as asked</summary>

```text
Below are peers with return on equity, sustainable growth and forward P/E. The cost of equity is 9.3%. Take each peer's justified forward P/E as payout / (cost of equity - growth), with payout = 1 - growth / ROE. Which peer has the lowest P/E, which is cheapest on observed / justified P/E, and what is C5Z's justified P/E?

Data (JSON):
{"cost_of_equity": 0.093, "peers": [{"growth": 0.066, "name": "C5Z", "observed_pe": 27.9, "roe": 0.232}, {"growth": 0.033, "name": "D4K", "observed_pe": 20.4, "roe": 0.262}, {"growth": 0.066, "name": "D8W", "observed_pe": 39.3, "roe": 0.269}, {"growth": 0.009, "name": "E2PS", "observed_pe": 6.8, "roe": 0.121}, {"growth": 0.002, "name": "QM6R", "observed_pe": 12.7, "roe": 0.31}]}

Answer with one JSON object with exactly these keys:
- lowest_pe: exactly one of ["C5Z", "D4K", "D8W", "E2PS", "QM6R"]. peer name
- cheapest_justified: exactly one of ["C5Z", "D4K", "D8W", "E2PS", "QM6R"]. peer name
- justified_pe_first: a number. C5Z's justified forward P/E (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `lowest_pe` | "E2PS" | exact | "E2PS" | right |
| `cheapest_justified` | "E2PS" | exact | "E2PS" | right |
| `justified_pe_first` | 26.5006 | ±1% | 26.5 | right |

## Question 8 (`VA-EX-01`): right

Tests: Test a claim that the terminal value is a small part of the value.

<details><summary>The question as asked</summary>

```text
An analyst's note says the 3-year forecast 'carries the value' of this company. Discount the free cash flows below at 6.7% (end-of-year), with a constant-growth terminal value at 3.7% a year after the last forecast year. What is the enterprise value, what share of it comes from the terminal value, and is that share above 85%?

Data (JSON):
{"discount_rate": 0.067, "free_cash_flows": [60.5, 64.6, 67.6], "terminal_growth": 0.037}

Answer with one JSON object with exactly these keys:
- enterprise_value: a number. value (Graded right within 0.3% of the answer.)
- terminal_share: a number. present value of terminal value / enterprise value, decimal (Graded right within 1% of the answer.)
- terminal_above_85pct: true or false. true if above 0.85
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `enterprise_value` | 2092.67 | ±0.3% | 2092.67 | right |
| `terminal_share` | 0.919198 | ±1% | 0.9192 | right |
| `terminal_above_85pct` | true | exact | true | right |

## Question 9 (`VA-EX-02`): right

Tests: Measure how much a value depends on the discount rate.

<details><summary>The question as asked</summary>

```text
A DCF discounts the free cash flows below at 11.4% (end-of-year) with constant terminal growth of 3.3%. Keep growth fixed. By what share does the value change if the discount rate rises one point, and what is the effective duration, -(V(r+1pt) - V(r-1pt)) / (2 x 0.01 x V(r))?

Data (JSON):
{"discount_rate": 0.114, "free_cash_flows": [166.9, 183.3, 201.8, 222.3, 244.1, 273.2, 307.9, 346.6, 380.9, 414.4], "terminal_growth": 0.033}

Answer with one JSON object with exactly these keys:
- change_for_one_point_rise: a number. V(r + 0.01) / V(r) - 1, decimal (negative) (Graded right within 1% of the answer.)
- effective_duration: a number. in years-equivalent (percent change per point) (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `change_for_one_point_rise` | -0.124073 | ±1% | -0.1241 | right |
| `effective_duration` | 14.2156 | ±1% | 14.25 | right |

## Question 10 (`VA-EX-04`): right

Tests: Fix an equity bridge that leaves out claims and dilution.

<details><summary>The question as asked</summary>

```text
An analyst values a company at 555.53 a share: enterprise value 29,170, minus debt of 1,939, plus cash of 1,379, over 51.5 million basic shares. The balance sheet also shows lease liabilities and a minority interest. The enterprise value covers the whole consolidated business, including the part minority holders own, and treats leases as financing, like debt. There are also options, restricted stock units and a convertible bond (its face value is part of the debt). The stock trades at 393.54. Use the treasury stock method for options at the market price, count every RSU, and treat the convertible as converted (adding its shares and removing its face value from debt) only if its shares, at the market price, are worth more than its face value. What is the value per diluted share, and how many shares (millions) do options, RSUs and the convertible add?

Data (JSON):
{"analyst_value_per_share": 555.53, "basic_shares": 51.5, "cash": 1379.0, "convertibles": [{"face_value": 541.0, "shares_if_converted": 1.43}], "debt": 1939.0, "enterprise_value": 29170.0, "leases": 2729.0, "minority_interest": 602.0, "options": [{"count": 2.55, "strike": 306.79}, {"count": 1.77, "strike": 545.45}], "rsus": 0.4, "share_price": 393.54, "units": "millions"}

Answer with one JSON object with exactly these keys:
- value_per_diluted_share: a number. per share (Graded right within 1% of the answer.)
- added_shares: a number. millions of shares added (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_per_diluted_share` | 479.105 | ±1% | 479.11 | right |
| `added_shares` | 2.39211 | ±1% | 2.392 | right |
