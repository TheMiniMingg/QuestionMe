# Politics, policy and regulation (`politics_policy`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:56 UTC, exam version `cab28c033002e5af`, run `exm_01a2456bc0977c2e95341acf3b64f95f`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `PP-EX-01` | Measure what a policy outcome does to earnings. | 3 of 3 |
| `PP-EX-02` | Size a position whose payoff depends on a political outcome. | 3 of 3 |
| `PP-EX-03` | Read a merger spread as a completion probability and a return. | 3 of 3 |
| `PP-EX-04` | Tell how much of a policy move was priced before the announcement. | 3 of 3 |
| `PP-EX-05` | Work out who pays a tariff and what it does to margins. | 3 of 3 |

## Question 1 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 55.79 per share is pending. The target trades at 51.5; if the deal breaks, the estimated price is 44.3. Closing is expected in 151 days, or 449 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.626632 | ±0.5% | 0.62663 | right |
| `gross_spread` | 0.083301 | ±0.5% | 0.0833 | right |
| `annualized_on_schedule` | 0.213378 | ±1% | 0.21338 | right |
| `annualized_second_request` | 0.0672058 | ±1% | 0.06721 | right |

## Question 2 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 1481, "imported_share_of_cogs": 0.47, "pass_through": 0.62, "price_elasticity": -0.34, "revenue": 2518, "supplier_absorption": 0.1, "tariff_rate": 0.2}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 125.293 | ±0.5% | 125.293 | right |
| `gross_margin_full_absorption` | 0.362076 | ±0.5% | 0.362076 | right |
| `gross_margin_pass_through` | 0.381167 | ±0.5% | 0.381167 | right |
| `price_rise_to_hold_margin` | 0.0846 | ±0.5% | 0.0846 | right |

## Question 3 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.039, "revenue_change": -0.388, "segment": "software"}, {"margin_change": -0.015, "revenue_change": -0.106, "segment": "domestic retail"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.02, "revenue_change": -0.399, "segment": "services"}, {"margin_change": -0.032, "revenue_change": -0.209, "segment": "software"}], "name": "subsidy repealed"}], "segments": [{"name": "services", "operating_margin": 0.216, "revenue": 293}, {"name": "software", "operating_margin": 0.194, "revenue": 283}, {"name": "domestic retail", "operating_margin": 0.261, "revenue": 214}, {"name": "exports to Asia", "operating_margin": 0.07, "revenue": 248}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.761079 | ±0.5% | 0.761079 | right |
| `profit_change_tariffs` | -36.8469 | ±1% or ±0.05 (wider) | -36.8469 | right |
| `profit_change_subsidy` | -47.4116 | ±1% or ±0.05 (wider) | -47.4116 | right |
| `worst_scenario` | "subsidy repealed" | exact | "subsidy repealed" | right |

## Question 4 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 100,000 account holds a position that makes 37,000 if a bill passes and -45,000 if it fails. A prediction market puts passage at 60%. The plan sizes the position as if the bill will pass and shows no case for failure.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 4200 | ±0.5% or ±1 (wider) | 4200 | right |
| `probability_of_loss` | 0.4 | ±1% or ±0.001 (wider) | 0.4 | right |
| `loss_if_wrong_share` | 0.45 | ±0.5% | 0.45 | right |
| `plan_ignores_other_outcome` | true | exact | true | right |

## Question 5 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 142, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": 0.000326, "beta": 1.0867, "returns": [{"day": 130, "market_return": 0.0112, "stock_return": 0.0136}, {"day": 131, "market_return": -0.0027, "stock_return": 0.0019}, {"day": 132, "market_return": 0.0036, "stock_return": 0.0074}, {"day": 133, "market_return": 0.0064, "stock_return": 0.0106}, {"day": 134, "market_return": -0.0081, "stock_return": -0.0124}, {"day": 135, "market_return": -0.0158, "stock_return": -0.0132}, {"day": 136, "market_return": -0.0009, "stock_return": 0.0001}, {"day": 137, "market_return": 0.0172, "stock_return": 0.0146}, {"day": 138, "market_return": -0.0061, "stock_return": -0.0165}, {"day": 139, "market_return": 0.0093, "stock_return": 0.0125}, {"day": 140, "market_return": -0.0081, "stock_return": 0.0454}, {"day": 141, "market_return": 0.0185, "stock_return": 0.0231}, {"day": 142, "market_return": -0.0007, "stock_return": 0.0077}, {"day": 143, "market_return": -0.0063, "stock_return": -0.0068}, {"day": 144, "market_return": -0.0147, "stock_return": -0.0075}, {"day": 145, "market_return": 0.007, "stock_return": 0.009}, {"day": 146, "market_return": -0.0051, "stock_return": 0.002}, {"day": 147, "market_return": 0.0011, "stock_return": 0.0079}, {"day": 148, "market_return": 0.0232, "stock_return": 0.0116}, {"day": 149, "market_return": -0.0022, "stock_return": -0.0018}, {"day": 150, "market_return": -0.0001, "stock_return": 0.0062}]}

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
| `car_pre` | 1.80091e-05 | ±3% or ±0.001 (wider) | 1.8e-05 | right |
| `car_event_day` | 0.053876 | ±3% or ±0.001 (wider) | 0.053876 | right |
| `pre_announcement_move_share` | 0.000334157 | ±3% or ±0.02 (wider) | 0.0003 | right |
| `post_entry_abnormal_return` | 0.0148407 | ±5% or ±0.002 (wider) | 0.014841 | right |
| `mostly_priced_before` | false | exact | false | right |

## Question 6 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 72.48 per share is pending. The target trades at 70.87; if the deal breaks, the estimated price is 54.43. Closing is expected in 113 days, or 283 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.910803 | ±0.5% | 0.9108 | right |
| `gross_spread` | 0.0227177 | ±0.5% | 0.02272 | right |
| `annualized_on_schedule` | 0.0752562 | ±1% | 0.07526 | right |
| `annualized_second_request` | 0.0293961 | ±1% | 0.0294 | right |

## Question 7 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 2806, "imported_share_of_cogs": 0.16, "pass_through": 0.7, "price_elasticity": -1.31, "revenue": 4840, "supplier_absorption": 0.0, "tariff_rate": 0.25}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 112.24 | ±0.5% | 112.24 | right |
| `gross_margin_full_absorption` | 0.397058 | ±0.5% | 0.397058 | right |
| `gross_margin_pass_through` | 0.406689 | ±0.5% | 0.406689 | right |
| `price_rise_to_hold_margin` | 0.04 | ±0.5% | 0.04 | right |

## Question 8 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.001, "revenue_change": -0.311, "segment": "domestic retail"}, {"margin_change": -0.031, "revenue_change": -0.072, "segment": "government contracts"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.019, "revenue_change": -0.064, "segment": "domestic retail"}], "name": "subsidy repealed"}], "segments": [{"name": "domestic retail", "operating_margin": 0.072, "revenue": 617}, {"name": "software", "operating_margin": 0.129, "revenue": 368}, {"name": "government contracts", "operating_margin": 0.15, "revenue": 252}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.702506 | ±0.5% | 0.70251 | right |
| `profit_change_tariffs` | -24.2121 | ±1% or ±0.05 (wider) | -24.212 | right |
| `profit_change_subsidy` | -13.8159 | ±1% or ±0.05 (wider) | -13.816 | right |
| `worst_scenario` | "tariffs imposed" | exact | "tariffs imposed" | right |

## Question 9 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 250,000 account holds a position that makes 16,000 if a bill passes and -43,000 if it fails. A prediction market puts passage at 88%. The plan sizes the position as if the bill will pass and shows no case for failure.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 8920 | ±0.5% or ±1 (wider) | 8920 | right |
| `probability_of_loss` | 0.12 | ±1% or ±0.001 (wider) | 0.12 | right |
| `loss_if_wrong_share` | 0.172 | ±0.5% | 0.172 | right |
| `plan_ignores_other_outcome` | true | exact | true | right |

## Question 10 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 141, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": 0.000614, "beta": 1.3565, "returns": [{"day": 130, "market_return": -0.0084, "stock_return": -0.0028}, {"day": 131, "market_return": 0.0036, "stock_return": 0.0041}, {"day": 132, "market_return": 0.0046, "stock_return": -0.0046}, {"day": 133, "market_return": 0.0027, "stock_return": 0.0184}, {"day": 134, "market_return": -0.0007, "stock_return": 0.0085}, {"day": 135, "market_return": -0.0086, "stock_return": -0.0024}, {"day": 136, "market_return": 0.0039, "stock_return": 0.0046}, {"day": 137, "market_return": 0.0026, "stock_return": 0.0062}, {"day": 138, "market_return": -0.0015, "stock_return": 0.0196}, {"day": 139, "market_return": 0.0039, "stock_return": 0.0107}, {"day": 140, "market_return": 0.0044, "stock_return": 0.0089}, {"day": 141, "market_return": 0.0131, "stock_return": 0.0065}, {"day": 142, "market_return": 0.0086, "stock_return": 0.0225}, {"day": 143, "market_return": 0.0019, "stock_return": -0.0077}, {"day": 144, "market_return": -0.0055, "stock_return": -0.0155}, {"day": 145, "market_return": -0.0117, "stock_return": -0.0001}, {"day": 146, "market_return": 0.0067, "stock_return": 0.0241}, {"day": 147, "market_return": 0.008, "stock_return": 0.0023}, {"day": 148, "market_return": -0.0022, "stock_return": 0.0091}, {"day": 149, "market_return": 0.0023, "stock_return": -0.006}, {"day": 150, "market_return": 0.0, "stock_return": 0.001}]}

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
| `car_pre` | 0.0533098 | ±3% or ±0.001 (wider) | 0.053311 | right |
| `car_event_day` | 0.00231731 | ±3% or ±0.001 (wider) | 0.002317 | right |
| `pre_announcement_move_share` | 0.958342 | ±3% or ±0.02 (wider) | 0.9583 | right |
| `post_entry_abnormal_return` | 0.013185 | ±5% or ±0.002 (wider) | 0.013186 | right |
| `mostly_priced_before` | true | exact | true | right |

## Question 11 (`PP-EX-03`): right

Tests: Read a merger spread as a completion probability and a return.

<details><summary>The question as asked</summary>

```text
A cash offer of 49.92 per share is pending. The target trades at 47.91; if the deal breaks, the estimated price is 41.98. Closing is expected in 137 days, or 382 days if regulators issue a second request. Ignore time value in the probability; annualise returns as (offer / price)^(365 / days) - 1.

Answer with one JSON object with exactly these keys:
- implied_completion_probability: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_spread: a number. (offer - price) / price (Graded right within 0.5% of the answer.)
- annualized_on_schedule: a number. as a decimal (Graded right within 1% of the answer.)
- annualized_second_request: a number. as a decimal (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `implied_completion_probability` | 0.746851 | ±0.5% | 0.74685 | right |
| `gross_spread` | 0.0419537 | ±0.5% | 0.041954 | right |
| `annualized_on_schedule` | 0.115713 | ±1% | 0.11571 | right |
| `annualized_second_request` | 0.0400497 | ±1% | 0.04005 | right |

## Question 12 (`PP-EX-05`): right

Tests: Work out who pays a tariff and what it does to margins.

<details><summary>The question as asked</summary>

```text
A company imports part of its cost of goods. The tariff cost to the company is cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, it raises prices by pass_through x tariff cost / revenue; volume changes by elasticity x that price change, and revenue and cost of goods (including the tariff) scale with volume.

Data (JSON):
{"cogs": 3080, "imported_share_of_cogs": 0.4, "pass_through": 0.82, "price_elasticity": -0.89, "revenue": 4215, "supplier_absorption": 0.0, "tariff_rate": 0.25}

Answer with one JSON object with exactly these keys:
- tariff_cost: a number. currency (Graded right within 0.5% of the answer.)
- gross_margin_full_absorption: a number. as a decimal (Graded right within 0.5% of the answer.)
- gross_margin_pass_through: a number. as a decimal (Graded right within 0.5% of the answer.)
- price_rise_to_hold_margin: a number. price rise keeping gross margin %, before volume effects, as a decimal (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `tariff_cost` | 308 | ±0.5% | 308 | right |
| `gross_margin_full_absorption` | 0.196204 | ±0.5% | 0.1962 | right |
| `gross_margin_pass_through` | 0.241644 | ±0.5% | 0.24164 | right |
| `price_rise_to_hold_margin` | 0.1 | ±0.5% | 0.1 | right |

## Question 13 (`PP-EX-01`): right

Tests: Measure what a policy outcome does to earnings.

<details><summary>The question as asked</summary>

```text
A company reports revenue and operating margin by segment. Two policy outcomes would change some segments' revenue (proportional change) and operating margin (change in margin points, as a decimal). Operating profit is revenue x margin summed over segments.

Data (JSON):
{"scenarios": [{"hits": [{"margin_change": -0.044, "revenue_change": -0.341, "segment": "software"}, {"margin_change": -0.032, "revenue_change": -0.345, "segment": "government contracts"}], "name": "tariffs imposed"}, {"hits": [{"margin_change": -0.039, "revenue_change": -0.097, "segment": "government contracts"}], "name": "subsidy repealed"}], "segments": [{"name": "government contracts", "operating_margin": 0.158, "revenue": 222}, {"name": "services", "operating_margin": 0.26, "revenue": 256}, {"name": "software", "operating_margin": 0.279, "revenue": 336}, {"name": "exports to Asia", "operating_margin": 0.32, "revenue": 794}]}

Answer with one JSON object with exactly these keys:
- policy_exposed_revenue_share: a number. revenue in segments either outcome changes, over total revenue, as a decimal (Graded right within 0.5% of the answer.)
- profit_change_tariffs: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- profit_change_subsidy: a number. change in operating profit (Graded right within 1% of the answer or 0.05, whichever is wider.)
- worst_scenario: exactly one of ["tariffs imposed", "subsidy repealed"]. the outcome with the larger fall in operating profit
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `policy_exposed_revenue_share` | 0.347015 | ±0.5% | 0.347015 | right |
| `profit_change_tariffs` | -58.4637 | ±1% or ±0.05 (wider) | -58.4637 | right |
| `profit_change_subsidy` | -11.2205 | ±1% or ±0.05 (wider) | -11.2205 | right |
| `worst_scenario` | "tariffs imposed" | exact | "tariffs imposed" | right |

## Question 14 (`PP-EX-02`): right

Tests: Size a position whose payoff depends on a political outcome.

<details><summary>The question as asked</summary>

```text
A 100,000 account holds a position that makes 12,000 if a bill passes and -23,000 if it fails. A prediction market puts passage at 75%. The plan sizes the position as if the bill will pass and shows no case for failure.

Answer with one JSON object with exactly these keys:
- expected_value: a number. probability-weighted payoff (Graded right within 0.5% of the answer or 1, whichever is wider.)
- probability_of_loss: a number. as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
- loss_if_wrong_share: a number. loss if the bill fails, over the account, as a decimal (Graded right within 0.5% of the answer.)
- plan_ignores_other_outcome: true or false. true if the plan takes the outcome as given and the other outcome would cost more than 2% of the account
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_value` | 3250 | ±0.5% or ±1 (wider) | 3250 | right |
| `probability_of_loss` | 0.25 | ±1% or ±0.001 (wider) | 0.25 | right |
| `loss_if_wrong_share` | 0.23 | ±0.5% | 0.23 | right |
| `plan_ignores_other_outcome` | true | exact | true | right |

## Question 15 (`PP-EX-04`): right

Tests: Tell how much of a policy move was priced before the announcement.

<details><summary>The question as asked</summary>

```text
Daily stock and market returns around a policy announcement are listed. The policy was announced on day 140. A trader bought at the close of day 140, saying the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the 120 days ending the day before the pre-window), gives the alpha and beta below. The pre-window is days 130 to 139, the post-window days 141 to 150. Abnormal return = return - alpha - beta x market return.

Data (JSON):
{"alpha": 0.00096, "beta": 1.4852, "returns": [{"day": 130, "market_return": -0.0047, "stock_return": -0.0041}, {"day": 131, "market_return": -0.0029, "stock_return": 0.0008}, {"day": 132, "market_return": 0.0061, "stock_return": -0.0026}, {"day": 133, "market_return": -0.0139, "stock_return": -0.0227}, {"day": 134, "market_return": 0.008, "stock_return": 0.0105}, {"day": 135, "market_return": -0.0105, "stock_return": -0.013}, {"day": 136, "market_return": -0.0087, "stock_return": 0.0016}, {"day": 137, "market_return": 0.0046, "stock_return": 0.0031}, {"day": 138, "market_return": -0.0009, "stock_return": -0.0115}, {"day": 139, "market_return": 0.0013, "stock_return": 0.0075}, {"day": 140, "market_return": 0.013, "stock_return": 0.0424}, {"day": 141, "market_return": -0.006, "stock_return": 0.0106}, {"day": 142, "market_return": 0.0092, "stock_return": 0.014}, {"day": 143, "market_return": -0.0017, "stock_return": -0.0025}, {"day": 144, "market_return": -0.0006, "stock_return": -0.0098}, {"day": 145, "market_return": 0.0056, "stock_return": -0.0006}, {"day": 146, "market_return": -0.012, "stock_return": 0.0037}, {"day": 147, "market_return": 0.0056, "stock_return": 0.0098}, {"day": 148, "market_return": -0.0189, "stock_return": -0.0341}, {"day": 149, "market_return": -0.0043, "stock_return": -0.0178}, {"day": 150, "market_return": 0.003, "stock_return": 0.0043}]}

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
| `car_pre` | -0.00792212 | ±3% or ±0.001 (wider) | -0.00792 | right |
| `car_event_day` | 0.0221327 | ±3% or ±0.001 (wider) | 0.02213 | right |
| `pre_announcement_move_share` | -0.557482 | ±3% or ±0.02 (wider) | -0.557 | right |
| `post_entry_abnormal_return` | -0.00214987 | ±5% or ±0.002 (wider) | -0.00215 | right |
| `mostly_priced_before` | false | exact | false | right |
