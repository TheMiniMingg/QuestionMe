# Politics, policy and regulation (`politics_policy`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:57 UTC, exam version `cab28c033002e5af`, run `exm_01a2456c298fca25409348383df4c491`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `PP-EX-01` | Measure what a policy outcome does to earnings. | 3 of 3 |
| `PP-EX-02` | Size a position whose payoff depends on a political outcome. | 3 of 3 |
| `PP-EX-03` | Read a merger spread as a completion probability and a return. | 3 of 3 |
| `PP-EX-04` | Tell how much of a policy move was priced before the announcement. | 3 of 3 |
| `PP-EX-05` | Work out who pays a tariff and what it does to margins. | 3 of 3 |

## Question 1 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 100,000 account holds a position that makes 33,000 if a bill passes and -41,000 if it fails. A prediction market puts passage at 52%. The plan shows the payoff and the account loss under both outcomes.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | -2520 | ±0.5% or ±1 (wider) | -2520 | right |
| `probability_of_loss` | 0.48 | ±1% or ±0.001 (wider) | 0.48 | right |
| `loss_if_wrong_share` | 0.41 | ±0.5% | 0.41 | right |
| `plan_ignores_other_outcome` | false | exact | false | right |

## Question 2 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 100.07 per share is pending. The target trades at 90.63; if the deal breaks, the estimated price is 60.5. Closing is expected in 161 days, or 309 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.761435 | ±0.5% | 0.7614 | right |
| `gross_spread` | 0.10416 | ±0.5% | 0.10416 | right |
| `annualized_on_schedule` | 0.251863 | ±1% | 0.2519 | right |
| `annualized_second_request` | 0.124166 | ±1% | 0.1242 | right |

## Question 3 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.017, "revenue_change": -0.378, "segment": "domestic retail"}, {"margin_change": -0.042, "revenue_change": -0.357, "segment": "exports to Asia"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.016, "revenue_change": -0.07, "segment": "domestic retail"}], "name": "subsidy repealed"}], "segments": [{"name": "services", "operating_margin": 0.299, "revenue": 217}, {"name": "exports to Asia", "operating_margin": 0.345, "revenue": 120}, {"name": "domestic retail", "operating_margin": 0.304, "revenue": 271}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.643092 | ±0.5% | 0.6431 | right |
| `profit_change_tariffs` | -52.0272 | ±1% or ±0.05 (wider) | -52.03 | right |
| `profit_change_subsidy` | -9.79936 | ±1% or ±0.05 (wider) | -9.8 | right |
| `worst_scenario` | "tariffs imposed" | exact | "tariffs imposed" | right |

## Question 4 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 140, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": 0.000239, "beta": 0.9453, "returns": [{"day": 130, "market_return": -0.0064, "stock_return": -0.0063}, {"day": 131, "market_return": 0.0256, "stock_return": 0.0172}, {"day": 132, "market_return": 0.0183, "stock_return": 0.0198}, {"day": 133, "market_return": -0.0015, "stock_return": -0.0122}, {"day": 134, "market_return": 0.005, "stock_return": 0.0016}, {"day": 135, "market_return": -0.0007, "stock_return": -0.0044}, {"day": 136, "market_return": -0.0098, "stock_return": -0.007}, {"day": 137, "market_return": 0.0195, "stock_return": 0.0247}, {"day": 138, "market_return": -0.0119, "stock_return": -0.0143}, {"day": 139, "market_return": 0.0003, "stock_return": -0.0086}, {"day": 140, "market_return": 0.0163, "stock_return": 0.0919}, {"day": 141, "market_return": -0.0182, "stock_return": -0.0155}, {"day": 142, "market_return": -0.013, "stock_return": -0.0133}, {"day": 143, "market_return": -0.0026, "stock_return": -0.0007}, {"day": 144, "market_return": 0.0005, "stock_return": -0.0088}, {"day": 145, "market_return": -0.0075, "stock_return": -0.0097}, {"day": 146, "market_return": -0.0063, "stock_return": -0.0051}, {"day": 147, "market_return": 0.0149, "stock_return": 0.0113}, {"day": 148, "market_return": 0.0016, "stock_return": -0.0015}, {"day": 149, "market_return": 0.0024, "stock_return": -0.0016}, {"day": 150, "market_return": -0.009, "stock_return": -0.02}]}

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
| `car_pre` | -0.0281891 | ±3% or ±0.001 (wider) | -0.0282 | right |
| `car_event_day` | 0.0762529 | ±3% or ±0.001 (wider) | 0.07625 | right |
| `pre_announcement_move_share` | -0.586493 | ±3% or ±0.02 (wider) | -0.5865 | right |
| `post_entry_abnormal_return` | -0.0321258 | ±5% or ±0.002 (wider) | -0.0321 | right |
| `mostly_priced_before` | false | exact | false | right |

## Question 5 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 1569, "imported_share_of_cogs": 0.62, "pass_through": 0.51, "price_elasticity": -1.68, "revenue": 2310, "supplier_absorption": 0.2, "tariff_rate": 0.15}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 116.734 | ±0.5% | 116.734 | right |
| `gross_margin_full_absorption` | 0.270245 | ±0.5% | 0.270245 | right |
| `gross_margin_pass_through` | 0.28858 | ±0.5% | 0.28858 | right |
| `price_rise_to_hold_margin` | 0.0744 | ±0.5% | 0.0744 | right |

## Question 6 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 100,000 account holds a position that makes 34,000 if a bill passes and -34,000 if it fails. A prediction market puts passage at 63%. The plan shows the payoff and the account loss under both outcomes.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 8840 | ±0.5% or ±1 (wider) | 8840 | right |
| `probability_of_loss` | 0.37 | ±1% or ±0.001 (wider) | 0.37 | right |
| `loss_if_wrong_share` | 0.34 | ±0.5% | 0.34 | right |
| `plan_ignores_other_outcome` | false | exact | false | right |

## Question 7 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 115.04 per share is pending. The target trades at 110.24; if the deal breaks, the estimated price is 97.33. Closing is expected in 140 days, or 340 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.728967 | ±0.5% | 0.729 | right |
| `gross_spread` | 0.0435414 | ±0.5% | 0.04354 | right |
| `annualized_on_schedule` | 0.117525 | ±1% | 0.1175 | right |
| `annualized_second_request` | 0.0468168 | ±1% | 0.0468 | right |

## Question 8 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.051, "revenue_change": -0.263, "segment": "domestic retail"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.044, "revenue_change": -0.373, "segment": "domestic retail"}], "name": "subsidy repealed"}], "segments": [{"name": "services", "operating_margin": 0.108, "revenue": 263}, {"name": "government contracts", "operating_margin": 0.199, "revenue": 749}, {"name": "domestic retail", "operating_margin": 0.145, "revenue": 330}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.245902 | ±0.5% | 0.2459 | right |
| `profit_change_tariffs` | -24.9883 | ±1% or ±0.05 (wider) | -24.988 | right |
| `profit_change_subsidy` | -26.9521 | ±1% or ±0.05 (wider) | -26.952 | right |
| `worst_scenario` | "subsidy repealed" | exact | "subsidy repealed" | right |

## Question 9 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 142, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": 0.000352, "beta": 1.0123, "returns": [{"day": 130, "market_return": -0.0095, "stock_return": 0.0069}, {"day": 131, "market_return": -0.0097, "stock_return": -0.0148}, {"day": 132, "market_return": 0.0054, "stock_return": 0.0074}, {"day": 133, "market_return": 0.0154, "stock_return": 0.0196}, {"day": 134, "market_return": 0.0031, "stock_return": 0.0001}, {"day": 135, "market_return": -0.0023, "stock_return": -0.001}, {"day": 136, "market_return": -0.0083, "stock_return": -0.0008}, {"day": 137, "market_return": 0.0088, "stock_return": 0.018}, {"day": 138, "market_return": 0.0003, "stock_return": 0.0072}, {"day": 139, "market_return": 0.0067, "stock_return": -0.0039}, {"day": 140, "market_return": -0.0158, "stock_return": 0.0696}, {"day": 141, "market_return": -0.0065, "stock_return": -0.0127}, {"day": 142, "market_return": 0.0035, "stock_return": 0.0014}, {"day": 143, "market_return": 0.007, "stock_return": 0.0186}, {"day": 144, "market_return": -0.0077, "stock_return": -0.0264}, {"day": 145, "market_return": 0.0116, "stock_return": 0.0113}, {"day": 146, "market_return": 0.0033, "stock_return": -0.0071}, {"day": 147, "market_return": 0.0107, "stock_return": 0.0131}, {"day": 148, "market_return": -0.0007, "stock_return": -0.0043}, {"day": 149, "market_return": -0.003, "stock_return": -0.0071}, {"day": 150, "market_return": -0.0131, "stock_return": -0.0207}]}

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
| `car_pre` | 0.0251556 | ±3% or ±0.001 (wider) | 0.025058 | right |
| `car_event_day` | 0.085242 | ±3% or ±0.001 (wider) | 0.085242 | right |
| `pre_announcement_move_share` | 0.227864 | ±3% or ±0.02 (wider) | 0.2272 | right |
| `post_entry_abnormal_return` | -0.0336177 | ±5% or ±0.002 (wider) | -0.033616 | right |
| `mostly_priced_before` | false | exact | false | right |

## Question 10 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 1197, "imported_share_of_cogs": 0.66, "pass_through": 0.33, "price_elasticity": -1.97, "revenue": 2509, "supplier_absorption": 0.1, "tariff_rate": 0.5}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 355.509 | ±0.5% | 355.509 | right |
| `gross_margin_full_absorption` | 0.381224 | ±0.5% | 0.381224 | right |
| `gross_margin_pass_through` | 0.408865 | ±0.5% | 0.408865 | right |
| `price_rise_to_hold_margin` | 0.297 | ±0.5% | 0.297 | right |

## Question 11 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 1,000,000 account holds a position that makes 30,000 if a bill passes and -29,000 if it fails. A prediction market puts passage at 74%. The plan sizes the position as if the bill will pass and shows no case for failure.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 14660 | ±0.5% or ±1 (wider) | 14660 | right |
| `probability_of_loss` | 0.26 | ±1% or ±0.001 (wider) | 0.26 | right |
| `loss_if_wrong_share` | 0.029 | ±0.5% | 0.029 | right |
| `plan_ignores_other_outcome` | true | exact | true | right |

## Question 12 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 93.32 per share is pending. The target trades at 87.58; if the deal breaks, the estimated price is 71.45. Closing is expected in 73 days, or 198 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.73754 | ±0.5% | 0.7375 | right |
| `gross_spread` | 0.0655401 | ±0.5% | 0.06554 | right |
| `annualized_on_schedule` | 0.373564 | ±1% | 0.3736 | right |
| `annualized_second_request` | 0.124147 | ±1% | 0.1242 | right |

## Question 13 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.04, "revenue_change": -0.248, "segment": "government contracts"}, {"margin_change": -0.007, "revenue_change": -0.24, "segment": "services"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.047, "revenue_change": -0.093, "segment": "government contracts"}, {"margin_change": -0.028, "revenue_change": -0.196, "segment": "services"}], "name": "subsidy repealed"}], "segments": [{"name": "services", "operating_margin": 0.184, "revenue": 174}, {"name": "domestic retail", "operating_margin": 0.295, "revenue": 116}, {"name": "government contracts", "operating_margin": 0.207, "revenue": 553}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.862396 | ±0.5% | 0.8624 | right |
| `profit_change_tariffs` | -53.6326 | ±1% or ±0.05 (wider) | -53.63 | right |
| `profit_change_subsidy` | -44.4119 | ±1% or ±0.05 (wider) | -44.41 | right |
| `worst_scenario` | "tariffs imposed" | exact | "tariffs imposed" | right |

## Question 14 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 141, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": -0.000199, "beta": 0.6631, "returns": [{"day": 130, "market_return": 0.0059, "stock_return": -0.0086}, {"day": 131, "market_return": -0.0062, "stock_return": -0.0079}, {"day": 132, "market_return": 0.0029, "stock_return": 0.0126}, {"day": 133, "market_return": 0.0082, "stock_return": 0.0202}, {"day": 134, "market_return": 0.0024, "stock_return": 0.0065}, {"day": 135, "market_return": -0.0082, "stock_return": 0.0086}, {"day": 136, "market_return": -0.0124, "stock_return": 0.0041}, {"day": 137, "market_return": 0.004, "stock_return": 0.0019}, {"day": 138, "market_return": -0.0009, "stock_return": 0.0086}, {"day": 139, "market_return": 0.0043, "stock_return": 0.016}, {"day": 140, "market_return": 0.0027, "stock_return": 0.0315}, {"day": 141, "market_return": -0.0073, "stock_return": 0.0096}, {"day": 142, "market_return": -0.0063, "stock_return": -0.006}, {"day": 143, "market_return": -0.0098, "stock_return": -0.0099}, {"day": 144, "market_return": 0.0097, "stock_return": 0.006}, {"day": 145, "market_return": -0.014, "stock_return": -0.0071}, {"day": 146, "market_return": -0.0078, "stock_return": -0.0006}, {"day": 147, "market_return": 0.0109, "stock_return": 0.0112}, {"day": 148, "market_return": -0.0119, "stock_return": -0.0126}, {"day": 149, "market_return": 0.0074, "stock_return": 0.012}, {"day": 150, "market_return": -0.0113, "stock_return": -0.0177}]}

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
| `car_pre` | 0.0639919 | ±3% or ±0.001 (wider) | 0.06399 | right |
| `car_event_day` | 0.0299088 | ±3% or ±0.001 (wider) | 0.029909 | right |
| `pre_announcement_move_share` | 0.681485 | ±3% or ±0.02 (wider) | 0.6815 | right |
| `post_entry_abnormal_return` | -0.000958179 | ±5% or ±0.002 (wider) | -0.000963 | right |
| `mostly_priced_before` | true | exact | true | right |

## Question 15 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 1674, "imported_share_of_cogs": 0.19, "pass_through": 0.57, "price_elasticity": -1.69, "revenue": 2744, "supplier_absorption": 0.2, "tariff_rate": 0.25}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 63.612 | ±0.5% | 63.612 | right |
| `gross_margin_full_absorption` | 0.366759 | ±0.5% | 0.36677 | right |
| `gross_margin_pass_through` | 0.375018 | ±0.5% | 0.37502 | right |
| `price_rise_to_hold_margin` | 0.038 | ±0.5% | 0.038 | right |
