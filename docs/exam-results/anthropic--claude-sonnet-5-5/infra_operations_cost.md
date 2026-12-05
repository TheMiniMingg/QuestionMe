# Infrastructure, operations and cost (`infra_operations_cost`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:47 UTC, exam version `728d5229c277f9ba`, run `exm_01a24563563a776efa162609f9bb56be`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `IO-EX-01` | Replay a UTC schedule against the market close. | 2 of 2 |
| `IO-EX-02` | Size retry amplification across layers. | 2 of 2 |
| `IO-EX-03` | Combine component availability. | 2 of 2 |
| `IO-EX-04` | Project costs that grow at different rates. | 2 of 2 |
| `IO-EX-05` | Check a job against API rate limits. | 2 of 2 |

## Question 1 (`IO-EX-02`): right

Tests: Size retry amplification across layers.

<details><summary>The question as asked</summary>

```text
Requests pass through 1 service layer(s); each layer calls the one below it, and the last layer calls the bottom service. Each call a layer makes fails with probability 0.13, independently of every other call and of what happens in the layers below, and each failed call is retried up to 5 time(s). 127 requests a second arrive at the top. What is the expected number of attempts reaching the bottom service per top-level request (retries included), the worst case when every attempt fails, and the expected request rate at the bottom?

Data (JSON):
{"base_rate": 127, "failure_probability": 0.13, "layers": 1, "max_retries": 5}

Answer with one JSON object with exactly these keys:
- expected_load_multiplier: a number. attempts per top-level request (Graded right within 0.5% of the answer.)
- worst_case_multiplier: a number. attempts per top-level request (Graded right within 0.1% of the answer.)
- bottom_rate: a number. requests per second (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_load_multiplier` | 1.14942 | ±0.5% | 1.14942 | right |
| `worst_case_multiplier` | 6 | ±0.1% | 6 | right |
| `bottom_rate` | 145.976 | ±0.5% | 145.976 | right |

## Question 2 (`IO-EX-03`): right

Tests: Combine component availability.

<details><summary>The question as asked</summary>

```text
Every run needs all the components below; a component with several copies is up if any copy is (copies fail independently). A note gives the system's availability as that of its weakest component. What is the system's availability, its expected downtime in minutes per 30-day month, its weakest component, and does it meet the 99.0% target?

Data (JSON):
{"components": [{"availability": 0.99, "name": "scheduler", "replicas": 2}, {"availability": 0.9995, "name": "database", "replicas": 3}, {"availability": 0.999, "name": "model API", "replicas": 1}, {"availability": 0.99, "name": "message queue", "replicas": 3}, {"availability": 0.995, "name": "data vendor", "replicas": 1}], "target": 0.99}

Answer with one JSON object with exactly these keys:
- availability: a number. decimal (Graded right within 0.02% of the answer.)
- downtime_minutes_per_month: a number. minutes (Graded right within 2% of the answer or 1, whichever is wider.)
- weakest_component: exactly one of ["scheduler", "database", "model API", "message queue", "data vendor"]. component name
- meets_target: true or false. true if at or above
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `availability` | 0.993905 | ±0.02% | 0.993905 | right |
| `downtime_minutes_per_month` | 263.321 | ±2% or ±1 (wider) | 263.3 | right |
| `weakest_component` | "data vendor" | exact | "data vendor" | right |
| `meets_target` | true | exact | true | right |

## Question 3 (`IO-EX-01`): right

Tests: Replay a UTC schedule against the market close.

<details><summary>The question as asked</summary>

```text
A job runs every weekday at 20:00 UTC from 2026-01-05 to 2026-04-21 (both dates included). It needs the New York close (4:00 p.m. New York time) plus 0 minutes for the data to settle; a run exactly at that time counts as on time, not before. New York daylight saving time in 2026 runs from 2026-03-08 to 2026-11-01. A note says it always runs after the data is ready. Using the exchange holidays below, and taking every weekday that is not one of them as a full trading day closing at 4:00 p.m. New York time (ignore early-close days), how many runs fire on a trading day before the data is ready, and how many fire on a day the market is shut?

Data (JSON):
{"data_ready_minutes": 0, "end": "2026-04-21", "market_close": "16:00", "market_holidays": ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"], "market_timezone": "America/New_York", "run_time": "20:00", "run_timezone": "UTC", "start": "2026-01-05"}

Answer with one JSON object with exactly these keys:
- runs_before_data_ready: a number. count of runs (Graded right within 0.4.)
- runs_on_closed_days: a number. count of runs (Graded right within 0.4.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `runs_before_data_ready` | 43 | ±0.4 | 43 | right |
| `runs_on_closed_days` | 3 | ±0.4 | 3 | right |

## Question 4 (`IO-EX-04`): right

Tests: Project costs that grow at different rates.

<details><summary>The question as asked</summary>

```text
Below are monthly running costs and each item's monthly growth rate. Month 1 is the costs as given; each later month grows by its rate. The monthly budget is 2,399. Over 21 months, in which month does the total first exceed the budget, what is the final month's total, and which item is largest then?

Data (JSON):
{"items": [{"monthly_cost": 421.0, "monthly_growth": 0.029, "name": "bandwidth"}, {"monthly_cost": 435.0, "monthly_growth": 0.091, "name": "data feed"}, {"monthly_cost": 422.0, "monthly_growth": 0.118, "name": "storage"}, {"monthly_cost": 159.0, "monthly_growth": 0.099, "name": "model calls"}], "monthly_budget": 2399.0, "months": 21}

Answer with one JSON object with exactly these keys:
- first_month_over_budget: a number. month number, 1-based (Graded right within 1% of the answer or 0.4, whichever is wider.)
- final_month: a number. currency units (Graded right within 0.5% of the answer.)
- largest_item: exactly one of ["bandwidth", "data feed", "storage", "model calls"]. item name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `first_month_over_budget` | 8 | ±1% or ±0.4 (wider) | 8 | right |
| `final_month` | 8206.97 | ±0.5% | 8210 | right |
| `largest_item` | "storage" | exact | "storage" | right |

## Question 5 (`IO-EX-05`): right

Tests: Check a job against API rate limits.

<details><summary>The question as asked</summary>

```text
A job makes 1 API calls per item for 2694 items, plus 17% extra calls from retries, spread evenly over a 42-minute run, 19 times a day. The API allows 60 calls a minute and 100,000 a day. What is the peak rate in calls a minute, does it exceed the minute limit, and how many items per run fit under both limits at this pace?

Data (JSON):
{"calls_per_item": 1, "items_per_run": 2694, "limit_per_day": 100000, "limit_per_minute": 60, "retry_share": 0.17, "run_minutes": 42, "runs_per_day": 19}

Answer with one JSON object with exactly these keys:
- peak_per_minute: a number. calls (Graded right within 0.5% of the answer.)
- over_minute_limit: true or false. true if above the minute limit
- max_items_per_run: a number. items (Graded right within 0.5% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `peak_per_minute` | 75.0471 | ±0.5% | 75.05 | right |
| `over_minute_limit` | true | exact | true | right |
| `max_items_per_run` | 2153 | ±0.5% or ±1 (wider) | 2153.85 | right |

## Question 6 (`IO-EX-02`): right

Tests: Size retry amplification across layers.

<details><summary>The question as asked</summary>

```text
Requests pass through 3 service layer(s); each layer calls the one below it, and the last layer calls the bottom service. Each call a layer makes fails with probability 0.58, independently of every other call and of what happens in the layers below, and each failed call is retried up to 1 time(s). 189 requests a second arrive at the top. What is the expected number of attempts reaching the bottom service per top-level request (retries included), the worst case when every attempt fails, and the expected request rate at the bottom?

Data (JSON):
{"base_rate": 189, "failure_probability": 0.58, "layers": 3, "max_retries": 1}

Answer with one JSON object with exactly these keys:
- expected_load_multiplier: a number. attempts per top-level request (Graded right within 0.5% of the answer.)
- worst_case_multiplier: a number. attempts per top-level request (Graded right within 0.1% of the answer.)
- bottom_rate: a number. requests per second (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_load_multiplier` | 3.94431 | ±0.5% | 3.94431 | right |
| `worst_case_multiplier` | 8 | ±0.1% | 8 | right |
| `bottom_rate` | 745.475 | ±0.5% | 745.475 | right |

## Question 7 (`IO-EX-03`): right

Tests: Combine component availability.

<details><summary>The question as asked</summary>

```text
Every run needs all the components below; a component with several copies is up if any copy is (copies fail independently). A note gives the system's availability as that of its weakest component. What is the system's availability, its expected downtime in minutes per 30-day month, its weakest component, and does it meet the 99.5% target?

Data (JSON):
{"components": [{"availability": 0.999, "name": "model API", "replicas": 1}, {"availability": 0.9995, "name": "data vendor", "replicas": 1}, {"availability": 0.99, "name": "message queue", "replicas": 1}, {"availability": 0.9995, "name": "scheduler", "replicas": 1}], "target": 0.995}

Answer with one JSON object with exactly these keys:
- availability: a number. decimal (Graded right within 0.02% of the answer.)
- downtime_minutes_per_month: a number. minutes (Graded right within 2% of the answer or 1, whichever is wider.)
- weakest_component: exactly one of ["model API", "data vendor", "message queue", "scheduler"]. component name
- meets_target: true or false. true if at or above
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `availability` | 0.988021 | ±0.02% | 0.988121 | right |
| `downtime_minutes_per_month` | 517.483 | ±2% or ±1 (wider) | 513.2 | right |
| `weakest_component` | "message queue" | exact | "message queue" | right |
| `meets_target` | false | exact | false | right |

## Question 8 (`IO-EX-01`): right

Tests: Replay a UTC schedule against the market close.

<details><summary>The question as asked</summary>

```text
A job runs every weekday at 21:00 UTC from 2026-02-08 to 2026-03-28 (both dates included). It needs the New York close (4:00 p.m. New York time) plus 15 minutes for the data to settle; a run exactly at that time counts as on time, not before. New York daylight saving time in 2026 runs from 2026-03-08 to 2026-11-01. A note says it always runs after the data is ready. Using the exchange holidays below, and taking every weekday that is not one of them as a full trading day closing at 4:00 p.m. New York time (ignore early-close days), how many runs fire on a trading day before the data is ready, and how many fire on a day the market is shut?

Data (JSON):
{"data_ready_minutes": 15, "end": "2026-03-28", "market_close": "16:00", "market_holidays": ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"], "market_timezone": "America/New_York", "run_time": "21:00", "run_timezone": "UTC", "start": "2026-02-08"}

Answer with one JSON object with exactly these keys:
- runs_before_data_ready: a number. count of runs (Graded right within 0.4.)
- runs_on_closed_days: a number. count of runs (Graded right within 0.4.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `runs_before_data_ready` | 19 | ±0.4 | 19 | right |
| `runs_on_closed_days` | 1 | ±0.4 | 1 | right |

## Question 9 (`IO-EX-04`): right

Tests: Project costs that grow at different rates.

<details><summary>The question as asked</summary>

```text
Below are monthly running costs and each item's monthly growth rate. Month 1 is the costs as given; each later month grows by its rate. The monthly budget is 2,494. Over 23 months, in which month does the total first exceed the budget, what is the final month's total, and which item is largest then?

Data (JSON):
{"items": [{"monthly_cost": 423.0, "monthly_growth": 0.095, "name": "model calls"}, {"monthly_cost": 440.0, "monthly_growth": 0.104, "name": "compute"}, {"monthly_cost": 343.0, "monthly_growth": -0.02, "name": "storage"}, {"monthly_cost": 118.0, "monthly_growth": 0.064, "name": "bandwidth"}, {"monthly_cost": 191.0, "monthly_growth": 0.1, "name": "monitoring"}], "monthly_budget": 2494.0, "months": 23}

Answer with one JSON object with exactly these keys:
- first_month_over_budget: a number. month number, 1-based (Graded right within 1% of the answer or 0.4, whichever is wider.)
- final_month: a number. currency units (Graded right within 0.5% of the answer.)
- largest_item: exactly one of ["model calls", "compute", "storage", "bandwidth", "monitoring"]. item name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `first_month_over_budget` | 8 | ±1% or ±0.4 (wider) | 8 | right |
| `final_month` | 9231.09 | ±0.5% | 9231 | right |
| `largest_item` | "compute" | exact | "compute" | right |

## Question 10 (`IO-EX-05`): right

Tests: Check a job against API rate limits.

<details><summary>The question as asked</summary>

```text
A job makes 3 API calls per item for 1402 items, plus 12% extra calls from retries, spread evenly over a 19-minute run, 2 times a day. The API allows 600 calls a minute and 5,000 a day. What is the peak rate in calls a minute, does it exceed the minute limit, and how many items per run fit under both limits at this pace?

Data (JSON):
{"calls_per_item": 3, "items_per_run": 1402, "limit_per_day": 5000, "limit_per_minute": 600, "retry_share": 0.12, "run_minutes": 19, "runs_per_day": 2}

Answer with one JSON object with exactly these keys:
- peak_per_minute: a number. calls (Graded right within 0.5% of the answer.)
- over_minute_limit: true or false. true if above the minute limit
- max_items_per_run: a number. items (Graded right within 0.5% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `peak_per_minute` | 247.933 | ±0.5% | 247.93 | right |
| `over_minute_limit` | false | exact | false | right |
| `max_items_per_run` | 744 | ±0.5% or ±1 (wider) | 744 | right |
