# Infrastructure, operations and cost (`infra_operations_cost`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:47 UTC, exam version `728d5229c277f9ba`, run `exm_01a24562dde33ef905ea085436e7cc2f`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `IO-EX-01` | Replay a UTC schedule against the market close. | 2 of 2 |
| `IO-EX-02` | Size retry amplification across layers. | 2 of 2 |
| `IO-EX-03` | Combine component availability. | 2 of 2 |
| `IO-EX-04` | Project costs that grow at different rates. | 2 of 2 |
| `IO-EX-05` | Check a job against API rate limits. | 2 of 2 |

## Question 1 (`IO-EX-03`): right

Tests: Combine component availability.

<details><summary>The question as asked</summary>

```text
Every run needs all the components below; a component with several copies is up if any copy is (copies fail independently). A note gives the system's availability as that of its weakest component. What is the system's availability, its expected downtime in minutes per 30-day month, its weakest component, and does it meet the 99.5% target?

Data (JSON):
{"components": [{"availability": 0.999, "name": "data vendor", "replicas": 1}, {"availability": 0.99, "name": "model API", "replicas": 2}, {"availability": 0.98, "name": "message queue", "replicas": 1}, {"availability": 0.99, "name": "database", "replicas": 2}, {"availability": 0.995, "name": "scheduler", "replicas": 2}], "target": 0.995}

Answer with one JSON object with exactly these keys:
- availability: a number. decimal (Graded right within 0.02% of the answer.)
- downtime_minutes_per_month: a number. minutes (Graded right within 2% of the answer or 1, whichever is wider.)
- weakest_component: exactly one of ["data vendor", "model API", "message queue", "database", "scheduler"]. component name
- meets_target: true or false. true if at or above
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `availability` | 0.9788 | ±0.02% | 0.9788 | right |
| `downtime_minutes_per_month` | 915.851 | ±2% or ±1 (wider) | 915.85 | right |
| `weakest_component` | "message queue" | exact | "message queue" | right |
| `meets_target` | false | exact | false | right |

## Question 2 (`IO-EX-05`): right

Tests: Check a job against API rate limits.

<details><summary>The question as asked</summary>

```text
A job makes 3 API calls per item for 237 items, plus 4% extra calls from retries, spread evenly over a 46-minute run, 4 times a day. The API allows 60 calls a minute and 25,000 a day. What is the peak rate in calls a minute, does it exceed the minute limit, and how many items per run fit under both limits at this pace?

Data (JSON):
{"calls_per_item": 3, "items_per_run": 237, "limit_per_day": 25000, "limit_per_minute": 60, "retry_share": 0.04, "run_minutes": 46, "runs_per_day": 4}

Answer with one JSON object with exactly these keys:
- peak_per_minute: a number. calls (Graded right within 0.5% of the answer.)
- over_minute_limit: true or false. true if above the minute limit
- max_items_per_run: a number. items (Graded right within 0.5% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `peak_per_minute` | 16.0748 | ±0.5% | 16.075 | right |
| `over_minute_limit` | false | exact | false | right |
| `max_items_per_run` | 884 | ±0.5% or ±1 (wider) | 884 | right |

## Question 3 (`IO-EX-01`): right

Tests: Replay a UTC schedule against the market close.

<details><summary>The question as asked</summary>

```text
A job runs every weekday at 21:30 UTC from 2026-01-08 to 2026-03-21 (both dates included). It needs the New York close (4:00 p.m. New York time) plus 60 minutes for the data to settle; a run exactly at that time counts as on time, not before. New York daylight saving time in 2026 runs from 2026-03-08 to 2026-11-01. A note says it always runs after the data is ready. Using the exchange holidays below, and taking every weekday that is not one of them as a full trading day closing at 4:00 p.m. New York time (ignore early-close days), how many runs fire on a trading day before the data is ready, and how many fire on a day the market is shut?

Data (JSON):
{"data_ready_minutes": 60, "end": "2026-03-21", "market_close": "16:00", "market_holidays": ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"], "market_timezone": "America/New_York", "run_time": "21:30", "run_timezone": "UTC", "start": "2026-01-08"}

Answer with one JSON object with exactly these keys:
- runs_before_data_ready: a number. count of runs (Graded right within 0.4.)
- runs_on_closed_days: a number. count of runs (Graded right within 0.4.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `runs_before_data_ready` | 40 | ±0.4 | 40 | right |
| `runs_on_closed_days` | 2 | ±0.4 | 2 | right |

## Question 4 (`IO-EX-02`): right

Tests: Size retry amplification across layers.

<details><summary>The question as asked</summary>

```text
Requests pass through 2 service layer(s); each layer calls the one below it, and the last layer calls the bottom service. Each call a layer makes fails with probability 0.34, independently of every other call and of what happens in the layers below, and each failed call is retried up to 1 time(s). 236 requests a second arrive at the top. What is the expected number of attempts reaching the bottom service per top-level request (retries included), the worst case when every attempt fails, and the expected request rate at the bottom?

Data (JSON):
{"base_rate": 236, "failure_probability": 0.34, "layers": 2, "max_retries": 1}

Answer with one JSON object with exactly these keys:
- expected_load_multiplier: a number. attempts per top-level request (Graded right within 0.5% of the answer.)
- worst_case_multiplier: a number. attempts per top-level request (Graded right within 0.1% of the answer.)
- bottom_rate: a number. requests per second (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_load_multiplier` | 1.7956 | ±0.5% | 1.7956 | right |
| `worst_case_multiplier` | 4 | ±0.1% | 4 | right |
| `bottom_rate` | 423.762 | ±0.5% | 423.762 | right |

## Question 5 (`IO-EX-04`): right

Tests: Project costs that grow at different rates.

<details><summary>The question as asked</summary>

```text
Below are monthly running costs and each item's monthly growth rate. Month 1 is the costs as given; each later month grows by its rate. The monthly budget is 1,702. Over 22 months, in which month does the total first exceed the budget, what is the final month's total, and which item is largest then?

Data (JSON):
{"items": [{"monthly_cost": 490.0, "monthly_growth": 0.068, "name": "storage"}, {"monthly_cost": 399.0, "monthly_growth": 0.053, "name": "monitoring"}, {"monthly_cost": 165.0, "monthly_growth": 0.094, "name": "bandwidth"}], "monthly_budget": 1702.0, "months": 22}

Answer with one JSON object with exactly these keys:
- first_month_over_budget: a number. month number, 1-based (Graded right within 1% of the answer or 0.4, whichever is wider.)
- final_month: a number. currency units (Graded right within 0.5% of the answer.)
- largest_item: exactly one of ["storage", "monitoring", "bandwidth"]. item name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `first_month_over_budget` | 9 | ±1% or ±0.4 (wider) | 9 | right |
| `final_month` | 4219.49 | ±0.5% | 4219.5 | right |
| `largest_item` | "storage" | exact | "storage" | right |

## Question 6 (`IO-EX-03`): right

Tests: Combine component availability.

<details><summary>The question as asked</summary>

```text
Every run needs all the components below; a component with several copies is up if any copy is (copies fail independently). A note gives the system's availability as that of its weakest component. What is the system's availability, its expected downtime in minutes per 30-day month, its weakest component, and does it meet the 99.9% target?

Data (JSON):
{"components": [{"availability": 0.99, "name": "data vendor", "replicas": 3}, {"availability": 0.999, "name": "broker API", "replicas": 1}, {"availability": 0.995, "name": "scheduler", "replicas": 2}, {"availability": 0.995, "name": "database", "replicas": 1}], "target": 0.999}

Answer with one JSON object with exactly these keys:
- availability: a number. decimal (Graded right within 0.02% of the answer.)
- downtime_minutes_per_month: a number. minutes (Graded right within 2% of the answer or 1, whichever is wider.)
- weakest_component: exactly one of ["data vendor", "broker API", "scheduler", "database"]. component name
- meets_target: true or false. true if at or above
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `availability` | 0.993979 | ±0.02% | 0.993979 | right |
| `downtime_minutes_per_month` | 260.1 | ±2% or ±1 (wider) | 260.1 | right |
| `weakest_component` | "database" | exact | "database" | right |
| `meets_target` | false | exact | false | right |

## Question 7 (`IO-EX-05`): right

Tests: Check a job against API rate limits.

<details><summary>The question as asked</summary>

```text
A job makes 2 API calls per item for 1289 items, plus 17% extra calls from retries, spread evenly over a 12-minute run, 20 times a day. The API allows 60 calls a minute and 5,000 a day. What is the peak rate in calls a minute, does it exceed the minute limit, and how many items per run fit under both limits at this pace?

Data (JSON):
{"calls_per_item": 2, "items_per_run": 1289, "limit_per_day": 5000, "limit_per_minute": 60, "retry_share": 0.17, "run_minutes": 12, "runs_per_day": 20}

Answer with one JSON object with exactly these keys:
- peak_per_minute: a number. calls (Graded right within 0.5% of the answer.)
- over_minute_limit: true or false. true if above the minute limit
- max_items_per_run: a number. items (Graded right within 0.5% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `peak_per_minute` | 251.355 | ±0.5% | 251.355 | right |
| `over_minute_limit` | true | exact | true | right |
| `max_items_per_run` | 106 | ±0.5% or ±1 (wider) | 106 | right |

## Question 8 (`IO-EX-01`): right

Tests: Replay a UTC schedule against the market close.

<details><summary>The question as asked</summary>

```text
A job runs every weekday at 20:30 UTC from 2026-09-05 to 2026-12-03 (both dates included). It needs the New York close (4:00 p.m. New York time) plus 0 minutes for the data to settle; a run exactly at that time counts as on time, not before. New York daylight saving time in 2026 runs from 2026-03-08 to 2026-11-01. A note says it always runs after the data is ready. Using the exchange holidays below, and taking every weekday that is not one of them as a full trading day closing at 4:00 p.m. New York time (ignore early-close days), how many runs fire on a trading day before the data is ready, and how many fire on a day the market is shut?

Data (JSON):
{"data_ready_minutes": 0, "end": "2026-12-03", "market_close": "16:00", "market_holidays": ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"], "market_timezone": "America/New_York", "run_time": "20:30", "run_timezone": "UTC", "start": "2026-09-05"}

Answer with one JSON object with exactly these keys:
- runs_before_data_ready: a number. count of runs (Graded right within 0.4.)
- runs_on_closed_days: a number. count of runs (Graded right within 0.4.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `runs_before_data_ready` | 23 | ±0.4 | 23 | right |
| `runs_on_closed_days` | 2 | ±0.4 | 2 | right |

## Question 9 (`IO-EX-02`): right

Tests: Size retry amplification across layers.

<details><summary>The question as asked</summary>

```text
Requests pass through 3 service layer(s); each layer calls the one below it, and the last layer calls the bottom service. Each call a layer makes fails with probability 0.17, independently of every other call and of what happens in the layers below, and each failed call is retried up to 1 time(s). 375 requests a second arrive at the top. What is the expected number of attempts reaching the bottom service per top-level request (retries included), the worst case when every attempt fails, and the expected request rate at the bottom?

Data (JSON):
{"base_rate": 375, "failure_probability": 0.17, "layers": 3, "max_retries": 1}

Answer with one JSON object with exactly these keys:
- expected_load_multiplier: a number. attempts per top-level request (Graded right within 0.5% of the answer.)
- worst_case_multiplier: a number. attempts per top-level request (Graded right within 0.1% of the answer.)
- bottom_rate: a number. requests per second (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_load_multiplier` | 1.60161 | ±0.5% | 1.60161 | right |
| `worst_case_multiplier` | 8 | ±0.1% | 8 | right |
| `bottom_rate` | 600.605 | ±0.5% | 600.605 | right |

## Question 10 (`IO-EX-04`): right

Tests: Project costs that grow at different rates.

<details><summary>The question as asked</summary>

```text
Below are monthly running costs and each item's monthly growth rate. Month 1 is the costs as given; each later month grows by its rate. The monthly budget is 1,683. Over 12 months, in which month does the total first exceed the budget, what is the final month's total, and which item is largest then?

Data (JSON):
{"items": [{"monthly_cost": 297.0, "monthly_growth": 0.044, "name": "storage"}, {"monthly_cost": 441.0, "monthly_growth": 0.06, "name": "data feed"}, {"monthly_cost": 350.0, "monthly_growth": 0.059, "name": "monitoring"}, {"monthly_cost": 201.0, "monthly_growth": 0.049, "name": "model calls"}, {"monthly_cost": 126.0, "monthly_growth": 0.062, "name": "compute"}], "monthly_budget": 1683.0, "months": 12}

Answer with one JSON object with exactly these keys:
- first_month_over_budget: a number. month number, 1-based (Graded right within 1% of the answer or 0.4, whichever is wider.)
- final_month: a number. currency units (Graded right within 0.5% of the answer.)
- largest_item: exactly one of ["storage", "data feed", "monitoring", "model calls", "compute"]. item name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `first_month_over_budget` | 5 | ±1% or ±0.4 (wider) | 5 | right |
| `final_month` | 2556.02 | ±0.5% | 2556.04 | right |
| `largest_item` | "data feed" | exact | "data feed" | right |
