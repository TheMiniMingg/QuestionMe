# Politics, policy and regulation (`politics_policy`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:17 UTC, exam version `cab28c033002e5af`, run `exm_01a24547ee6f4247ec648ab4f35cbbe6`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `PP-EX-01` | Measure what a policy outcome does to earnings. | 3 of 3 |
| `PP-EX-02` | Size a position whose payoff depends on a political outcome. | 3 of 3 |
| `PP-EX-03` | Read a merger spread as a completion probability and a return. | 3 of 3 |
| `PP-EX-04` | Tell how much of a policy move was priced before the announcement. | 3 of 3 |
| `PP-EX-05` | Work out who pays a tariff and what it does to margins. | 3 of 3 |

## Question 1 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.032, "revenue_change": -0.377, "segment": "services"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.02, "revenue_change": -0.06, "segment": "services"}, {"margin_change": -0.024, "revenue_change": -0.2, "segment": "government contracts"}], "name": "subsidy repealed"}], "segments": [{"name": "government contracts", "operating_margin": 0.162, "revenue": 546}, {"name": "domestic retail", "operating_margin": 0.305, "revenue": 287}, {"name": "services", "operating_margin": 0.2, "revenue": 746}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.818239 | ±0.5% | 0.8182 | right |
| `profit_change_tariffs` | -71.1207 | ±1% or ±0.05 (wider) | -71.1207 | right |
| `profit_change_subsidy` | -51.1504 | ±1% or ±0.05 (wider) | -51.1504 | right |
| `worst_scenario` | "tariffs imposed" | exact | "tariffs imposed" | right |

## Question 2 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 95.87 per share is pending. The target trades at 92.92; if the deal breaks, the estimated price is 65.72. Closing is expected in 62 days, or 281 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.902156 | ±0.5% | 0.902156 | right |
| `gross_spread` | 0.0317477 | ±0.5% | 0.031748 | right |
| `annualized_on_schedule` | 0.202012 | ±1% | 0.202 | right |
| `annualized_second_request` | 0.0414324 | ±1% | 0.04143 | right |

## Question 3 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 500,000 account holds a position that makes 21,000 if a bill passes and -20,000 if it fails. A prediction market puts passage at 78%. The plan sizes the position as if the bill will pass and shows no case for failure.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 11980 | ±0.5% or ±1 (wider) | 11980 | right |
| `probability_of_loss` | 0.22 | ±1% or ±0.001 (wider) | 0.22 | right |
| `loss_if_wrong_share` | 0.04 | ±0.5% | 0.04 | right |
| `plan_ignores_other_outcome` | true | exact | true | right |

## Question 4 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 2114, "imported_share_of_cogs": 0.23, "pass_through": 0.84, "price_elasticity": -0.77, "revenue": 2721, "supplier_absorption": 0.0, "tariff_rate": 0.15}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 72.933 | ±0.5% | 72.933 | right |
| `gross_margin_full_absorption` | 0.196276 | ±0.5% | 0.196276 | right |
| `gross_margin_pass_through` | 0.213974 | ±0.5% | 0.213962 | right |
| `price_rise_to_hold_margin` | 0.0345 | ±0.5% | 0.0345 | right |

## Question 5 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 142, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": -0.001146, "beta": 0.717, "returns": [{"day": 130, "market_return": -0.0079, "stock_return": -0.0041}, {"day": 131, "market_return": -0.0131, "stock_return": -0.0096}, {"day": 132, "market_return": 0.0121, "stock_return": 0.0025}, {"day": 133, "market_return": 0.0018, "stock_return": 0.0104}, {"day": 134, "market_return": 0.0048, "stock_return": 0.0141}, {"day": 135, "market_return": 0.0135, "stock_return": 0.0298}, {"day": 136, "market_return": 0.0004, "stock_return": 0.0206}, {"day": 137, "market_return": -0.0145, "stock_return": 0.0052}, {"day": 138, "market_return": 0.0218, "stock_return": 0.0384}, {"day": 139, "market_return": -0.0044, "stock_return": 0.0019}, {"day": 140, "market_return": 0.0292, "stock_return": 0.0449}, {"day": 141, "market_return": -0.0005, "stock_return": -0.0045}, {"day": 142, "market_return": 0.0068, "stock_return": 0.0101}, {"day": 143, "market_return": -0.0077, "stock_return": -0.002}, {"day": 144, "market_return": 0.0053, "stock_return": 0.0125}, {"day": 145, "market_return": -0.009, "stock_return": -0.0323}, {"day": 146, "market_return": 0.0056, "stock_return": -0.0032}, {"day": 147, "market_return": 0.0125, "stock_return": 0.0074}, {"day": 148, "market_return": -0.0096, "stock_return": -0.0114}, {"day": 149, "market_return": 0.0048, "stock_return": 0.0037}, {"day": 150, "market_return": 0.0073, "stock_return": 0.0045}]}

Answer with one JSON object with exactly these keys:
- car_pre: a number. sum of abnormal returns over the pre-window (Graded right within 3% of the answer or 0.001, whichever is wider.)
- car_event_day: a number. abnormal return on the announcement day (Graded right within 3% of the answer or 0.001, whichever is wider.)
- pre_announcement_move_share: a number. car_pre / (car_pre + car_event_day) (Graded right within 3% of the answer or 0.02, whichever is wider.)
- post_entry_abnormal_return: a number. sum of abnormal returns from the day after entry to day 150 (Graded right within 5% of the answer or 0.002, whichever is wider.)
- mostly_priced_before: true or false. true if more than half the move came before the announcement
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `car_pre` | 0.11026 | ±3% or ±0.001 (wider) | 0.11026 | right |
| `car_event_day` | 0.0251093 | ±3% or ±0.001 (wider) | 0.02511 | right |
| `pre_announcement_move_share` | 0.814513 | ±3% or ±0.02 (wider) | 0.8145 | right |
| `post_entry_abnormal_return` | -0.018231 | ±5% or ±0.002 (wider) | -0.01823 | right |
| `mostly_priced_before` | true | exact | true | right |

## Question 6 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.05, "revenue_change": -0.395, "segment": "government contracts"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.046, "revenue_change": -0.256, "segment": "services"}], "name": "subsidy repealed"}], "segments": [{"name": "software", "operating_margin": 0.18, "revenue": 456}, {"name": "services", "operating_margin": 0.138, "revenue": 457}, {"name": "government contracts", "operating_margin": 0.125, "revenue": 499}, {"name": "exports to Asia", "operating_margin": 0.226, "revenue": 367}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.537381 | ±0.5% | 0.5374 | right |
| `profit_change_tariffs` | -39.7329 | ±1% or ±0.05 (wider) | -39.7329 | right |
| `profit_change_subsidy` | -31.7853 | ±1% or ±0.05 (wider) | -31.7853 | right |
| `worst_scenario` | "tariffs imposed" | exact | "tariffs imposed" | right |

## Question 7 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 92.16 per share is pending. The target trades at 88.32; if the deal breaks, the estimated price is 65.82. Closing is expected in 132 days, or 256 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.854214 | ±0.5% | 0.8542 | right |
| `gross_spread` | 0.0434783 | ±0.5% | 0.0435 | right |
| `annualized_on_schedule` | 0.124888 | ±1% | 0.1249 | right |
| `annualized_second_request` | 0.0625596 | ±1% | 0.0626 | right |

## Question 8 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 100,000 account holds a position that makes 23,000 if a bill passes and -9,000 if it fails. A prediction market puts passage at 82%. The plan sizes the position as if the bill will pass and shows no case for failure.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 17240 | ±0.5% or ±1 (wider) | 17240 | right |
| `probability_of_loss` | 0.18 | ±1% or ±0.001 (wider) | 0.18 | right |
| `loss_if_wrong_share` | 0.09 | ±0.5% | 0.09 | right |
| `plan_ignores_other_outcome` | true | exact | true | right |

## Question 9 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 1348, "imported_share_of_cogs": 0.59, "pass_through": 0.45, "price_elasticity": -0.45, "revenue": 1823, "supplier_absorption": 0.0, "tariff_rate": 0.5}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 397.66 | ±0.5% | 397.66 | right |
| `gross_margin_full_absorption` | 0.0424246 | ±0.5% | 0.042425 | right |
| `gross_margin_pass_through` | 0.128019 | ±0.5% | 0.128019 | right |
| `price_rise_to_hold_margin` | 0.295 | ±0.5% | 0.295 | right |

## Question 10 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 140, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": -0.000292, "beta": 1.3916, "returns": [{"day": 130, "market_return": 0.0036, "stock_return": 0.0026}, {"day": 131, "market_return": 0.0113, "stock_return": 0.0132}, {"day": 132, "market_return": -0.0026, "stock_return": -0.0046}, {"day": 133, "market_return": 0.007, "stock_return": 0.0148}, {"day": 134, "market_return": -0.0127, "stock_return": -0.0212}, {"day": 135, "market_return": -0.0089, "stock_return": 0.0026}, {"day": 136, "market_return": -0.0301, "stock_return": -0.0473}, {"day": 137, "market_return": -0.0056, "stock_return": 0.0048}, {"day": 138, "market_return": -0.0108, "stock_return": 0.005}, {"day": 139, "market_return": -0.0164, "stock_return": -0.0084}, {"day": 140, "market_return": 0.0124, "stock_return": 0.0212}, {"day": 141, "market_return": 0.0238, "stock_return": 0.0402}, {"day": 142, "market_return": 0.0024, "stock_return": 0.0113}, {"day": 143, "market_return": -0.0101, "stock_return": -0.0263}, {"day": 144, "market_return": -0.0132, "stock_return": -0.0069}, {"day": 145, "market_return": -0.0013, "stock_return": 0.0019}, {"day": 146, "market_return": -0.006, "stock_return": -0.0099}, {"day": 147, "market_return": 0.0203, "stock_return": 0.0248}, {"day": 148, "market_return": 0.0109, "stock_return": 0.0244}, {"day": 149, "market_return": 0.0093, "stock_return": 0.0163}, {"day": 150, "market_return": -0.0187, "stock_return": -0.0402}]}

Answer with one JSON object with exactly these keys:
- car_pre: a number. sum of abnormal returns over the pre-window (Graded right within 3% of the answer or 0.001, whichever is wider.)
- car_event_day: a number. abnormal return on the announcement day (Graded right within 3% of the answer or 0.001, whichever is wider.)
- pre_announcement_move_share: a number. car_pre / (car_pre + car_event_day) (Graded right within 3% of the answer or 0.02, whichever is wider.)
- post_entry_abnormal_return: a number. sum of abnormal returns from the day after entry to day 150 (Graded right within 5% of the answer or 0.002, whichever is wider.)
- mostly_priced_before: true or false. true if more than half the move came before the announcement
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `car_pre` | 0.0551548 | ±3% or ±0.001 (wider) | 0.05515 | right |
| `car_event_day` | 0.00423604 | ±3% or ±0.001 (wider) | 0.00424 | right |
| `pre_announcement_move_share` | 0.928675 | ±3% or ±0.02 (wider) | 0.9286 | right |
| `post_entry_abnormal_return` | 0.014307 | ±5% or ±0.002 (wider) | 0.01431 | right |
| `mostly_priced_before` | true | exact | true | right |

## Question 11 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.051, "revenue_change": -0.386, "segment": "exports to Asia"}, {"margin_change": -0.011, "revenue_change": -0.245, "segment": "government contracts"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.033, "revenue_change": -0.066, "segment": "government contracts"}], "name": "subsidy repealed"}], "segments": [{"name": "government contracts", "operating_margin": 0.169, "revenue": 405}, {"name": "exports to Asia", "operating_margin": 0.184, "revenue": 172}, {"name": "software", "operating_margin": 0.278, "revenue": 569}, {"name": "services", "operating_margin": 0.192, "revenue": 644}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.322346 | ±0.5% | 0.3223 | right |
| `profit_change_tariffs` | -37.7347 | ±1% or ±0.05 (wider) | -37.73 | right |
| `profit_change_subsidy` | -17.0003 | ±1% or ±0.05 (wider) | -17 | right |
| `worst_scenario` | "tariffs imposed" | exact | "tariffs imposed" | right |

## Question 12 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 62.06 per share is pending. The target trades at 59.27; if the deal breaks, the estimated price is 41.47. Closing is expected in 66 days, or 357 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.864497 | ±0.5% | 0.8645 | right |
| `gross_spread` | 0.0470727 | ±0.5% | 0.04707 | right |
| `annualized_on_schedule` | 0.289668 | ±1% | 0.2897 | right |
| `annualized_second_request` | 0.0481526 | ±1% | 0.04815 | right |

## Question 13 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 100,000 account holds a position that makes 38,000 if a bill passes and -47,000 if it fails. A prediction market puts passage at 71%. The plan sizes the position as if the bill will pass and shows no case for failure.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 13350 | ±0.5% or ±1 (wider) | 13350 | right |
| `probability_of_loss` | 0.29 | ±1% or ±0.001 (wider) | 0.29 | right |
| `loss_if_wrong_share` | 0.47 | ±0.5% | 0.47 | right |
| `plan_ignores_other_outcome` | true | exact | true | right |

## Question 14 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 841, "imported_share_of_cogs": 0.22, "pass_through": 0.76, "price_elasticity": -0.79, "revenue": 1372, "supplier_absorption": 0.1, "tariff_rate": 0.5}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 83.259 | ±0.5% | 83.259 | right |
| `gross_margin_full_absorption` | 0.326342 | ±0.5% | 0.32634 | right |
| `gross_margin_pass_through` | 0.356041 | ±0.5% | 0.35604 | right |
| `price_rise_to_hold_margin` | 0.099 | ±0.5% | 0.099 | right |

## Question 15 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 140, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": -0.000272, "beta": 1.1768, "returns": [{"day": 130, "market_return": -0.0, "stock_return": 0.0059}, {"day": 131, "market_return": -0.0212, "stock_return": -0.0277}, {"day": 132, "market_return": 0.0189, "stock_return": 0.0254}, {"day": 133, "market_return": -0.0124, "stock_return": -0.0135}, {"day": 134, "market_return": 0.0006, "stock_return": 0.0008}, {"day": 135, "market_return": -0.0024, "stock_return": 0.0137}, {"day": 136, "market_return": -0.015, "stock_return": -0.0046}, {"day": 137, "market_return": -0.0159, "stock_return": -0.0118}, {"day": 138, "market_return": 0.0065, "stock_return": 0.0125}, {"day": 139, "market_return": 0.0001, "stock_return": 0.0042}, {"day": 140, "market_return": 0.0047, "stock_return": 0.0414}, {"day": 141, "market_return": 0.0106, "stock_return": 0.018}, {"day": 142, "market_return": 0.0178, "stock_return": 0.025}, {"day": 143, "market_return": -0.0099, "stock_return": -0.0156}, {"day": 144, "market_return": -0.0075, "stock_return": -0.0025}, {"day": 145, "market_return": 0.001, "stock_return": -0.0041}, {"day": 146, "market_return": -0.0149, "stock_return": -0.0179}, {"day": 147, "market_return": -0.005, "stock_return": 0.0012}, {"day": 148, "market_return": 0.0081, "stock_return": 0.0065}, {"day": 149, "market_return": -0.0142, "stock_return": -0.0127}, {"day": 150, "market_return": -0.0113, "stock_return": -0.0082}]}

Answer with one JSON object with exactly these keys:
- car_pre: a number. sum of abnormal returns over the pre-window (Graded right within 3% of the answer or 0.001, whichever is wider.)
- car_event_day: a number. abnormal return on the announcement day (Graded right within 3% of the answer or 0.001, whichever is wider.)
- pre_announcement_move_share: a number. car_pre / (car_pre + car_event_day) (Graded right within 3% of the answer or 0.02, whichever is wider.)
- post_entry_abnormal_return: a number. sum of abnormal returns from the day after entry to day 150 (Graded right within 5% of the answer or 0.002, whichever is wider.)
- mostly_priced_before: true or false. true if more than half the move came before the announcement
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `car_pre` | 0.05563 | ±3% or ±0.001 (wider) | 0.05564 | right |
| `car_event_day` | 0.0361407 | ±3% or ±0.001 (wider) | 0.03614 | right |
| `pre_announcement_move_share` | 0.606185 | ±3% or ±0.02 (wider) | 0.606 | right |
| `post_entry_abnormal_return` | 0.0221896 | ±5% or ±0.002 (wider) | 0.0222 | right |
| `mostly_priced_before` | true | exact | true | right |
