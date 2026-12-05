# Infrastructure, operations and cost (`infra_operations_cost`): 8 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:07 UTC, exam version `728d5229c277f9ba`, run `exm_01a2453eb1d543c018809e0b60daa645`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `IO-EX-01` | Replay a UTC schedule against the market close. | 2 of 2 |
| `IO-EX-02` | Size retry amplification across layers. | 2 of 2 |
| `IO-EX-03` | Combine component availability. | 1 of 2 |
| `IO-EX-04` | Project costs that grow at different rates. | 1 of 2 |
| `IO-EX-05` | Check a job against API rate limits. | 2 of 2 |

## Question 1 (`IO-EX-01`): right

Tests: Replay a UTC schedule against the market close.

<details><summary>The question as asked</summary>

```text
A job runs every weekday at 21:15 UTC from 2026-09-24 to 2026-11-21 (both dates included). It needs the New York close (4:00 p.m. New York time) plus 60 minutes for the data to settle; a run exactly at that time counts as on time, not before. New York daylight saving time in 2026 runs from 2026-03-08 to 2026-11-01. A note says it always runs after the data is ready. Using the exchange holidays below, and taking every weekday that is not one of them as a full trading day closing at 4:00 p.m. New York time (ignore early-close days), how many runs fire on a trading day before the data is ready, and how many fire on a day the market is shut?

Data (JSON):
{"data_ready_minutes": 60, "end": "2026-11-21", "market_close": "16:00", "market_holidays": ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"], "market_timezone": "America/New_York", "run_time": "21:15", "run_timezone": "UTC", "start": "2026-09-24"}

Answer with one JSON object with exactly these keys:
- runs_before_data_ready: a number. count of runs (Graded right within 0.4.)
- runs_on_closed_days: a number. count of runs (Graded right within 0.4.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `runs_before_data_ready` | 15 | ±0.4 | 15 | right |
| `runs_on_closed_days` | 0 | ±0.4 | 0 | right |

## Question 2 (`IO-EX-03`): wrong

Tests: Combine component availability.

<details><summary>The question as asked</summary>

```text
Every run needs all the components below; a component with several copies is up if any copy is (copies fail independently). A note gives the system's availability as that of its weakest component. What is the system's availability, its expected downtime in minutes per 30-day month, its weakest component, and does it meet the 99.9% target?

Data (JSON):
{"components": [{"availability": 0.99, "name": "database", "replicas": 3}, {"availability": 0.98, "name": "message queue", "replicas": 1}, {"availability": 0.999, "name": "data vendor", "replicas": 1}, {"availability": 0.9995, "name": "model API", "replicas": 1}], "target": 0.999}

Answer with one JSON object with exactly these keys:
- availability: a number. decimal (Graded right within 0.02% of the answer.)
- downtime_minutes_per_month: a number. minutes (Graded right within 2% of the answer or 1, whichever is wider.)
- weakest_component: exactly one of ["database", "message queue", "data vendor", "model API"]. component name
- meets_target: true or false. true if at or above
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `availability` | 0.97853 | ±0.02% | 0.98 | wrong |
| `downtime_minutes_per_month` | 927.525 | ±2% or ±1 (wider) | 864 | wrong |
| `weakest_component` | "message queue" | exact | "message queue" | right |
| `meets_target` | false | exact | false | right |

## Question 3 (`IO-EX-02`): right

Tests: Size retry amplification across layers.

<details><summary>The question as asked</summary>

```text
Requests pass through 4 service layer(s); each layer calls the one below it, and the last layer calls the bottom service. Each call a layer makes fails with probability 0.22, independently of every other call and of what happens in the layers below, and each failed call is retried up to 5 time(s). 237 requests a second arrive at the top. What is the expected number of attempts reaching the bottom service per top-level request (retries included), the worst case when every attempt fails, and the expected request rate at the bottom?

Data (JSON):
{"base_rate": 237, "failure_probability": 0.22, "layers": 4, "max_retries": 5}

Answer with one JSON object with exactly these keys:
- expected_load_multiplier: a number. attempts per top-level request (Graded right within 0.5% of the answer.)
- worst_case_multiplier: a number. attempts per top-level request (Graded right within 0.1% of the answer.)
- bottom_rate: a number. requests per second (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_load_multiplier` | 2.70038 | ±0.5% | 2.70038 | right |
| `worst_case_multiplier` | 1296 | ±0.1% | 1296 | right |
| `bottom_rate` | 639.99 | ±0.5% | 639.99 | right |

## Question 4 (`IO-EX-05`): right

Tests: Check a job against API rate limits.

<details><summary>The question as asked</summary>

```text
A job makes 1 API calls per item for 661 items, plus 20% extra calls from retries, spread evenly over a 46-minute run, 3 times a day. The API allows 300 calls a minute and 100,000 a day. What is the peak rate in calls a minute, does it exceed the minute limit, and how many items per run fit under both limits at this pace?

Data (JSON):
{"calls_per_item": 1, "items_per_run": 661, "limit_per_day": 100000, "limit_per_minute": 300, "retry_share": 0.2, "run_minutes": 46, "runs_per_day": 3}

Answer with one JSON object with exactly these keys:
- peak_per_minute: a number. calls (Graded right within 0.5% of the answer.)
- over_minute_limit: true or false. true if above the minute limit
- max_items_per_run: a number. items (Graded right within 0.5% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `peak_per_minute` | 17.2435 | ±0.5% | 17.2457 | right |
| `over_minute_limit` | false | exact | false | right |
| `max_items_per_run` | 11500 | ±0.5% or ±1 (wider) | 11500 | right |

## Question 5 (`IO-EX-04`): right

Tests: Project costs that grow at different rates.

<details><summary>The question as asked</summary>

```text
Below are monthly running costs and each item's monthly growth rate. Month 1 is the costs as given; each later month grows by its rate. The monthly budget is 2,002. Over 21 months, in which month does the total first exceed the budget, what is the final month's total, and which item is largest then?

Data (JSON):
{"items": [{"monthly_cost": 489.0, "monthly_growth": 0.113, "name": "bandwidth"}, {"monthly_cost": 134.0, "monthly_growth": 0.019, "name": "monitoring"}, {"monthly_cost": 138.0, "monthly_growth": 0.063, "name": "model calls"}, {"monthly_cost": 267.0, "monthly_growth": 0.117, "name": "storage"}, {"monthly_cost": 105.0, "monthly_growth": 0.081, "name": "data feed"}], "monthly_budget": 2002.0, "months": 21}

Answer with one JSON object with exactly these keys:
- first_month_over_budget: a number. month number, 1-based (Graded right within 1% of the answer or 0.4, whichever is wider.)
- final_month: a number. currency units (Graded right within 0.5% of the answer.)
- largest_item: exactly one of ["bandwidth", "monitoring", "model calls", "storage", "data feed"]. item name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `first_month_over_budget` | 8 | ±1% or ±0.4 (wider) | 8 | right |
| `final_month` | 7764.29 | ±0.5% | 7764.3 | right |
| `largest_item` | "bandwidth" | exact | "bandwidth" | right |

## Question 6 (`IO-EX-01`): right

Tests: Replay a UTC schedule against the market close.

<details><summary>The question as asked</summary>

```text
A job runs every weekday at 21:30 UTC from 2026-01-02 to 2026-03-27 (both dates included). It needs the New York close (4:00 p.m. New York time) plus 60 minutes for the data to settle; a run exactly at that time counts as on time, not before. New York daylight saving time in 2026 runs from 2026-03-08 to 2026-11-01. A note says it always runs after the data is ready. Using the exchange holidays below, and taking every weekday that is not one of them as a full trading day closing at 4:00 p.m. New York time (ignore early-close days), how many runs fire on a trading day before the data is ready, and how many fire on a day the market is shut?

Data (JSON):
{"data_ready_minutes": 60, "end": "2026-03-27", "market_close": "16:00", "market_holidays": ["2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"], "market_timezone": "America/New_York", "run_time": "21:30", "run_timezone": "UTC", "start": "2026-01-02"}

Answer with one JSON object with exactly these keys:
- runs_before_data_ready: a number. count of runs (Graded right within 0.4.)
- runs_on_closed_days: a number. count of runs (Graded right within 0.4.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `runs_before_data_ready` | 44 | ±0.4 | 44 | right |
| `runs_on_closed_days` | 2 | ±0.4 | 2 | right |

## Question 7 (`IO-EX-03`): right

Tests: Combine component availability.

<details><summary>The question as asked</summary>

```text
Every run needs all the components below; a component with several copies is up if any copy is (copies fail independently). A note gives the system's availability as that of its weakest component. What is the system's availability, its expected downtime in minutes per 30-day month, its weakest component, and does it meet the 99.9% target?

Data (JSON):
{"components": [{"availability": 0.999, "name": "broker API", "replicas": 3}, {"availability": 0.995, "name": "database", "replicas": 3}, {"availability": 0.98, "name": "data vendor", "replicas": 1}, {"availability": 0.995, "name": "scheduler", "replicas": 3}, {"availability": 0.99, "name": "model API", "replicas": 2}], "target": 0.999}

Answer with one JSON object with exactly these keys:
- availability: a number. decimal (Graded right within 0.02% of the answer.)
- downtime_minutes_per_month: a number. minutes (Graded right within 2% of the answer or 1, whichever is wider.)
- weakest_component: exactly one of ["broker API", "database", "data vendor", "scheduler", "model API"]. component name
- meets_target: true or false. true if at or above
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `availability` | 0.979902 | ±0.02% | 0.98 | right |
| `downtime_minutes_per_month` | 868.244 | ±2% or ±1 (wider) | 864 | right |
| `weakest_component` | "data vendor" | exact | "data vendor" | right |
| `meets_target` | false | exact | false | right |

## Question 8 (`IO-EX-02`): right

Tests: Size retry amplification across layers.

<details><summary>The question as asked</summary>

```text
Requests pass through 3 service layer(s); each layer calls the one below it, and the last layer calls the bottom service. Each call a layer makes fails with probability 0.14, independently of every other call and of what happens in the layers below, and each failed call is retried up to 4 time(s). 107 requests a second arrive at the top. What is the expected number of attempts reaching the bottom service per top-level request (retries included), the worst case when every attempt fails, and the expected request rate at the bottom?

Data (JSON):
{"base_rate": 107, "failure_probability": 0.14, "layers": 3, "max_retries": 4}

Answer with one JSON object with exactly these keys:
- expected_load_multiplier: a number. attempts per top-level request (Graded right within 0.5% of the answer.)
- worst_case_multiplier: a number. attempts per top-level request (Graded right within 0.1% of the answer.)
- bottom_rate: a number. requests per second (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `expected_load_multiplier` | 1.57193 | ±0.5% | 1.57193 | right |
| `worst_case_multiplier` | 125 | ±0.1% | 125 | right |
| `bottom_rate` | 168.197 | ±0.5% | 168.197 | right |

## Question 9 (`IO-EX-05`): right

Tests: Check a job against API rate limits.

<details><summary>The question as asked</summary>

```text
A job makes 3 API calls per item for 1750 items, plus 16% extra calls from retries, spread evenly over a 48-minute run, 6 times a day. The API allows 600 calls a minute and 25,000 a day. What is the peak rate in calls a minute, does it exceed the minute limit, and how many items per run fit under both limits at this pace?

Data (JSON):
{"calls_per_item": 3, "items_per_run": 1750, "limit_per_day": 25000, "limit_per_minute": 600, "retry_share": 0.16, "run_minutes": 48, "runs_per_day": 6}

Answer with one JSON object with exactly these keys:
- peak_per_minute: a number. calls (Graded right within 0.5% of the answer.)
- over_minute_limit: true or false. true if above the minute limit
- max_items_per_run: a number. items (Graded right within 0.5% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `peak_per_minute` | 126.875 | ±0.5% | 126.875 | right |
| `over_minute_limit` | false | exact | false | right |
| `max_items_per_run` | 1197 | ±0.5% or ±1 (wider) | 1197.13 | right |

## Question 10 (`IO-EX-04`): wrong

Tests: Project costs that grow at different rates.

<details><summary>The question as asked</summary>

```text
Below are monthly running costs and each item's monthly growth rate. Month 1 is the costs as given; each later month grows by its rate. The monthly budget is 2,257. Over 17 months, in which month does the total first exceed the budget, what is the final month's total, and which item is largest then?

Data (JSON):
{"items": [{"monthly_cost": 269.0, "monthly_growth": 0.023, "name": "storage"}, {"monthly_cost": 390.0, "monthly_growth": 0.076, "name": "bandwidth"}, {"monthly_cost": 304.0, "monthly_growth": 0.001, "name": "monitoring"}, {"monthly_cost": 272.0, "monthly_growth": 0.005, "name": "data feed"}, {"monthly_cost": 98.0, "monthly_growth": -0.02, "name": "model calls"}], "monthly_budget": 2257.0, "months": 17}

Answer with one JSON object with exactly these keys:
- first_month_over_budget: a number. month number, 1-based (Graded right within 1% of the answer or 0.4, whichever is wider.)
- final_month: a number. currency units (Graded right within 0.5% of the answer.)
- largest_item: exactly one of ["storage", "bandwidth", "monitoring", "data feed", "model calls"]. item name
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `first_month_over_budget` | 17 | ±1% or ±0.4 (wider) | 17 | right |
| `final_month` | 2320.58 | ±0.5% | 2342.8 | wrong |
| `largest_item` | "bandwidth" | exact | "bandwidth" | right |
