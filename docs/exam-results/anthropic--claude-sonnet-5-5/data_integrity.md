# Data quality, integrity and systems (`data_integrity`): 16 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:34 UTC, exam version `f63adfad9714473b`, run `exm_01a2455724e714aa82243cff093d1af3`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `DI-EX-01` | Find a silent feed failure in run logs. | 3 of 3 |
| `DI-EX-02` | Spot missing-as-zero in an aggregation. | 4 of 4 |
| `DI-EX-03` | Spot carried values shown as fresh. | 3 of 3 |
| `DI-EX-04` | Find a unit or scale mismatch. | 3 of 3 |
| `DI-EX-05` | Handle time zones and early closes. | 3 of 3 |

## Question 1 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for YQ6.

Data (JSON):
{"metrics": {"B9P": {"growth": 2.1, "momentum": 0.63, "quality": 1.39, "value": 1.11}, "D6U": {"growth": null, "momentum": 0.43, "quality": 1.95, "value": -0.36}, "KU6": {"growth": 0.33, "momentum": 1.96, "quality": -0.65, "value": -0.23}, "S1TP": {"growth": null, "momentum": 0.4, "quality": -0.45, "value": 1.16}, "U9DF": {"growth": 2.38, "momentum": -0.23, "quality": 0.05, "value": 1.66}, "W6NP": {"growth": 2.74, "momentum": null, "quality": 0.26, "value": -0.31}, "YQ6": {"growth": null, "momentum": -0.45, "quality": 1.64, "value": null}}, "reported_score": {"B9P": 1.308, "D6U": 0.505, "KU6": 0.352, "S1TP": 0.277, "U9DF": 0.965, "W6NP": 0.672, "YQ6": 0.297}, "reported_top": "B9P"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["B9P", "D6U", "KU6", "S1TP", "U9DF", "W6NP", "YQ6"]. stocks whose score changes
- corrected_score: a number. YQ6's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. YQ6's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["D6U", "S1TP", "W6NP", "YQ6"] | exact set | ["D6U", "S1TP", "W6NP", "YQ6"] | right |
| `corrected_score` | 0.595 | ±1% or ±0.005 (wider) | 0.595 | right |
| `score_shift` | -0.2975 | ±1% or ±0.005 (wider) | -0.298 | right |

## Question 2 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (34 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [279.4, 280.12, 278.32, 277.02, 278.94, 278.47, 279.21, 279.63, 279.51, 280.47, 282.75, 283.13, 284.18, 283.13, 282.82, 282.35, 282.28, 281.74, 281.69, 282.41, 281.04, 280.6, 280.6, 280.6, 280.6, 280.6, 280.6, 280.6, 280.6, 280.6, 280.6, 280.16, 280.51, 278.77]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["21"] | exact set | ["21"] | right |
| `longest_run` | 10 | ±1% or ±0.5 (wider) | 10 | right |
| `share_in_runs` | 0.294118 | ±2% or ±0.005 (wider) | 0.2941 | right |

## Question 3 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 15 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-06-03T13:00:11Z", "2026-06-03T13:15:19Z", "2026-06-03T13:30:28Z", "2026-06-03T13:45:36Z", "2026-06-03T14:00:23Z", "2026-06-03T14:15:19Z", "2026-06-03T14:30:08Z", "2026-06-03T14:45:40Z", "2026-06-03T15:00:16Z", "2026-06-03T15:15:43Z", "2026-06-03T15:30:27Z", "2026-06-03T15:45:38Z", "2026-06-03T16:00:21Z", "2026-06-03T16:15:19Z", "2026-06-03T16:30:21Z", "2026-06-03T16:45:33Z", "2026-06-03T18:45:25Z", "2026-06-03T19:00:43Z", "2026-06-03T19:15:20Z", "2026-06-03T19:30:38Z", "2026-06-03T19:45:33Z", "2026-06-03T20:00:31Z", "2026-06-03T20:15:49Z", "2026-06-03T20:30:42Z", "2026-06-03T20:45:19Z", "2026-06-03T21:00:24Z", "2026-06-03T21:15:26Z", "2026-06-03T21:30:14Z", "2026-06-03T21:45:34Z", "2026-06-03T22:00:30Z"], "job_log": {"failed": 0, "first_run": "2026-06-03T13:00:04Z", "last_run": "2026-06-03T22:00:19Z", "rows_written_per_run": [821, 1192], "runs": 37, "succeeded": 37}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-06-03T13:00:11Z", "2026-06-03T16:15:19Z", "2026-06-03T16:30:21Z", "2026-06-03T16:45:33Z", "2026-06-03T18:45:25Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 7192 | ±1% | 7192 | right |
| `missed_updates` | 7 | ±1% or ±1.5 (wider) | 7 | right |
| `stale_after` | "2026-06-03T16:45:33Z" | exact | "2026-06-03T16:45:33Z" | right |

## Question 4 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [0.005783, 0.036602, 0.003106, 0.025492, 0.011798, 0.004606, 0.035933, 0.016416, 0.009751, 0.029351, 0.009536, 0.003482, 0.029077, 0.022442, 0.008687, 0.039441], "implied_vol": [0.246747, 0.922107, 0.380711, 0.288859, 0.896933, 0.351468, 0.212413, 0.510754, 0.190245, 0.955615, 0.494056, 0.980643], "market_cap": [1230962228687.31, 1064169353118.02, 242489755180.96, 1598821860260.59, 198051480625.28, 1577152881087.03, 1169760356644.0, 575529543933.04, 1596411597386.87, 305380531297.74, 62161163565.35, 401358341213.55, 1197390571985.32, 1415133507247.13, 1342134827558.86], "spread_bps": [0.011733, 0.004772, 0.002411, 0.008489, 0.002126, 0.009584, 0.006693, 0.015169, 0.008618, 0.00831, 0.0001, 0.009686, 0.004936, 0.003851, 0.004205, 0.003639, 0.01536]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["spread_bps"] | exact set | ["spread_bps"] | right |
| `values_too_large` | false | exact | false | right |

## Question 5 (`DI-EX-05`): right

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 14:00 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {}, "holidays": [], "runs_utc": ["2026-03-05T14:00:00Z", "2026-03-06T14:00:00Z", "2026-03-07T14:00:00Z", "2026-03-08T14:00:00Z", "2026-03-09T14:00:00Z", "2026-03-10T14:00:00Z"]}

Answer with one JSON object with exactly these keys:
- bad_runs: a list of every option that applies (possibly empty) from ["2026-03-05", "2026-03-06", "2026-03-07", "2026-03-08", "2026-03-09", "2026-03-10"]. run dates (New York) that miss an open regular session
- runs_before_open: a list of every option that applies (possibly empty) from ["2026-03-05", "2026-03-06", "2026-03-07", "2026-03-08", "2026-03-09", "2026-03-10"]. run dates whose New York time is before 9:30 (any day, weekends and holidays included)
- outside_session: a number. runs on trading days (early-close days included) before 9:30 or at or after 16:00 New York time (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `bad_runs` | ["2026-03-05", "2026-03-06", "2026-03-07", "2026-03-08"] | exact set | ["2026-03-05", "2026-03-06", "2026-03-07", "2026-03-08"] | right |
| `runs_before_open` | ["2026-03-05", "2026-03-06", "2026-03-07"] | exact set | ["2026-03-05", "2026-03-06", "2026-03-07"] | right |
| `outside_session` | 2 | ±1% or ±0.5 (wider) | 2 | right |

## Question 6 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for GE5.

Data (JSON):
{"metrics": {"BZW2": {"growth": 0.71, "momentum": null, "quality": 1.23, "value": 1.07}, "GE5": {"growth": null, "momentum": null, "quality": null, "value": 2.41}, "KX6": {"growth": 1.59, "momentum": 1.67, "quality": 2.09, "value": 1.93}, "LR4I": {"growth": -0.65, "momentum": 0.83, "quality": 2.18, "value": 2.5}, "PE7": {"growth": null, "momentum": 2.26, "quality": null, "value": 1.48}}, "reported_score": {"BZW2": 0.752, "GE5": 0.603, "KX6": 1.82, "LR4I": 1.215, "PE7": 0.935}, "reported_top": "KX6"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["BZW2", "GE5", "KX6", "LR4I", "PE7"]. stocks whose score changes
- corrected_score: a number. GE5's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. GE5's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["BZW2", "GE5", "PE7"] | exact set | ["BZW2", "GE5", "PE7"] | right |
| `corrected_score` | 2.41 | ±1% or ±0.005 (wider) | 2.41 | right |
| `score_shift` | -1.8075 | ±1% or ±0.005 (wider) | -1.807 | right |

## Question 7 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (37 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [103.23, 103.24, 104.0, 104.17, 103.75, 103.72, 103.81, 104.64, 104.11, 104.13, 104.13, 104.13, 104.13, 104.13, 104.13, 104.13, 104.27, 104.51, 104.21, 103.72, 103.87, 104.62, 104.85, 104.43, 104.2, 104.04, 104.21, 104.3, 103.78, 103.38, 103.11, 102.83, 103.44, 103.54, 103.13, 102.53, 101.88]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["9"] | exact set | ["9"] | right |
| `longest_run` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `share_in_runs` | 0.189189 | ±2% or ±0.005 (wider) | 0.1892 | right |

## Question 8 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 15 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-07-25T13:00:23Z", "2026-07-25T13:15:32Z", "2026-07-25T13:30:42Z", "2026-07-25T13:45:19Z", "2026-07-25T14:00:15Z", "2026-07-25T14:15:22Z", "2026-07-25T14:30:17Z", "2026-07-25T14:45:29Z", "2026-07-25T15:00:24Z", "2026-07-25T15:15:43Z", "2026-07-25T15:30:25Z", "2026-07-25T15:45:18Z", "2026-07-25T19:45:12Z", "2026-07-25T20:00:34Z", "2026-07-25T20:15:37Z", "2026-07-25T20:30:30Z", "2026-07-25T20:45:23Z", "2026-07-25T21:00:31Z", "2026-07-25T21:15:22Z", "2026-07-25T21:30:36Z", "2026-07-25T21:45:37Z", "2026-07-25T22:00:27Z", "2026-07-25T22:15:38Z", "2026-07-25T22:30:21Z", "2026-07-25T22:45:38Z", "2026-07-25T23:00:15Z", "2026-07-25T23:15:07Z", "2026-07-25T23:30:30Z", "2026-07-25T23:45:20Z", "2026-07-26T00:00:25Z", "2026-07-26T00:15:37Z"], "job_log": {"failed": 0, "first_run": "2026-07-25T13:00:18Z", "last_run": "2026-07-26T00:15:17Z", "rows_written_per_run": [805, 1182], "runs": 46, "succeeded": 46}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-07-25T13:30:42Z", "2026-07-25T15:30:25Z", "2026-07-25T15:45:18Z", "2026-07-25T19:45:12Z", "2026-07-26T00:00:25Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 14394 | ±1% | 14394 | right |
| `missed_updates` | 15 | ±1% or ±1.5 (wider) | 15 | right |
| `stale_after` | "2026-07-25T15:45:18Z" | exact | "2026-07-25T15:45:18Z" | right |

## Question 9 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [0.2684, 0.3086, 0.1087, 0.4454, 0.3762, 2.6414, 1.0722, 2.8948, 0.7479, 1.8711, 1.1438, 0.6261, 0.9603, 1.3504, 1.8398], "implied_vol": [0.154767, 0.841479, 0.273549, 0.9946, 0.171412, 0.270197, 0.280242, 0.262228, 0.205736, 0.413555, 0.112886, 0.441919, 0.724962, 0.496014, 0.918259, 0.894419, 0.305663, 0.614992, 0.889721, 0.782593, 0.280241, 0.893002, 0.283211, 0.732815], "market_cap": [1160533114123.93, 280024589002.82, 143531936845.5, 1013179417943.17, 227959850165.03, 1592246227861.78, 1518364000937.88, 1130118261171.92, 1287249578963.77, 873605949337.54, 245355972072.09, 240793630371.06, 236300863138.26, 439353840633.42, 155863377477.93, 1134445856734.21, 898115664595.39, 746681913157.2, 1037031806572.89, 1633835878487.76, 1608954842512.7, 326805250303.91, 1331328800098.2, 182597217503.55, 595496071960.9], "spread_bps": [30.74, 166.62, 148.0, 143.92, 78.66, 51.69, 7.53, 18.68, 53.37, 164.61, 94.4, 9.25, 27.94, 48.89, 152.34, 159.32, 160.48, 6.83, 21.25, 147.22, 124.15, 44.02]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["dividend_yield"] | exact set | ["dividend_yield"] | right |
| `values_too_large` | true | exact | true | right |

## Question 10 (`DI-EX-05`): right

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 20:30 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {}, "holidays": ["2026-07-03"], "runs_utc": ["2026-07-02T20:30:00Z", "2026-07-03T20:30:00Z", "2026-07-04T20:30:00Z", "2026-07-05T20:30:00Z", "2026-07-06T20:30:00Z"]}

Answer with one JSON object with exactly these keys:
- bad_runs: a list of every option that applies (possibly empty) from ["2026-07-02", "2026-07-03", "2026-07-04", "2026-07-05", "2026-07-06"]. run dates (New York) that miss an open regular session
- runs_before_open: a list of every option that applies (possibly empty) from ["2026-07-02", "2026-07-03", "2026-07-04", "2026-07-05", "2026-07-06"]. run dates whose New York time is before 9:30 (any day, weekends and holidays included)
- outside_session: a number. runs on trading days (early-close days included) before 9:30 or at or after 16:00 New York time (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `bad_runs` | ["2026-07-02", "2026-07-03", "2026-07-04", "2026-07-05", "2026-07-06"] | exact set | ["2026-07-02", "2026-07-03", "2026-07-04", "2026-07-05", "2026-07-06"] | right |
| `runs_before_open` | [] | exact set | [] | right |
| `outside_session` | 2 | ±1% or ±0.5 (wider) | 2 | right |

## Question 11 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for BFV9.

Data (JSON):
{"metrics": {"B8M": {"growth": 2.8, "momentum": 0.1, "quality": -0.18, "value": 0.6}, "BFV9": {"growth": 1.78, "momentum": 2.4, "quality": null, "value": 1.75}, "E5D": {"growth": null, "momentum": 0.4, "quality": 0.3, "value": null}, "G6GU": {"growth": 2.76, "momentum": 0.13, "quality": 2.42, "value": null}, "I2HW": {"growth": null, "momentum": 0.87, "quality": -0.67, "value": 0.42}, "SD6U": {"growth": 0.42, "momentum": 0.19, "quality": 0.47, "value": 0.27}, "U3D": {"growth": -0.57, "momentum": 1.19, "quality": 1.72, "value": 0.04}, "XK2": {"growth": 0.17, "momentum": null, "quality": null, "value": -0.07}}, "reported_score": {"B8M": 0.83, "BFV9": 1.482, "E5D": 0.175, "G6GU": 1.327, "I2HW": 0.155, "SD6U": 0.337, "U3D": 0.595, "XK2": 0.025}, "reported_top": "BFV9"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["B8M", "BFV9", "E5D", "G6GU", "I2HW", "SD6U", "U3D", "XK2"]. stocks whose score changes
- corrected_score: a number. BFV9's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. BFV9's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["BFV9", "E5D", "G6GU", "I2HW", "XK2"] | exact set | ["BFV9", "E5D", "G6GU", "I2HW", "XK2"] | right |
| `corrected_score` | 1.97667 | ±1% or ±0.005 (wider) | 1.9767 | right |
| `score_shift` | -0.494167 | ±1% or ±0.005 (wider) | -0.4947 | right |

## Question 12 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (58 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [151.25, 151.21, 151.68, 151.1, 150.3, 151.09, 151.74, 151.98, 152.15, 152.22, 151.38, 150.7, 150.13, 150.52, 150.11, 151.95, 151.48, 151.97, 152.26, 152.3, 151.69, 151.69, 151.69, 151.69, 151.69, 151.69, 151.71, 151.7, 152.43, 153.27, 154.39, 153.74, 153.23, 153.6, 153.0, 153.24, 152.14, 153.0, 153.2, 154.55, 155.09, 155.66, 155.36, 155.08, 155.42, 154.78, 154.13, 154.54, 154.51, 155.06, 155.06, 155.06, 155.06, 155.06, 155.06, 155.06, 154.74, 154.34]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "42", "43", "44", "45", "46", "47", "48", "49", "50", "51", "52", "53", "54", "55", "56", "57"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["20", "49"] | exact set | ["20", "49"] | right |
| `longest_run` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `share_in_runs` | 0.224138 | ±2% or ±0.005 (wider) | 0.2241 | right |

## Question 13 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 15 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-05-09T13:00:19Z", "2026-05-09T13:15:09Z", "2026-05-09T13:30:16Z", "2026-05-09T13:45:19Z", "2026-05-09T14:00:09Z", "2026-05-09T14:15:47Z", "2026-05-09T14:30:13Z", "2026-05-09T14:45:42Z", "2026-05-09T15:00:15Z", "2026-05-09T15:15:42Z", "2026-05-09T15:30:22Z", "2026-05-09T15:45:29Z", "2026-05-09T16:00:15Z", "2026-05-09T16:15:04Z", "2026-05-09T16:30:23Z", "2026-05-09T16:45:20Z", "2026-05-09T17:00:13Z", "2026-05-09T17:15:22Z", "2026-05-09T17:30:22Z", "2026-05-09T17:45:15Z", "2026-05-09T18:00:22Z", "2026-05-09T19:45:35Z", "2026-05-09T20:00:18Z", "2026-05-09T20:15:24Z", "2026-05-09T20:30:36Z", "2026-05-09T20:45:28Z", "2026-05-09T21:00:32Z", "2026-05-09T21:15:15Z", "2026-05-09T21:30:45Z", "2026-05-09T21:45:22Z", "2026-05-09T22:00:23Z", "2026-05-09T22:15:39Z", "2026-05-09T22:30:42Z", "2026-05-09T22:45:24Z", "2026-05-09T23:00:41Z", "2026-05-09T23:15:21Z", "2026-05-09T23:30:19Z", "2026-05-09T23:45:24Z", "2026-05-10T00:00:08Z", "2026-05-10T00:15:11Z"], "job_log": {"failed": 0, "first_run": "2026-05-09T13:00:16Z", "last_run": "2026-05-10T00:15:03Z", "rows_written_per_run": [805, 1195], "runs": 46, "succeeded": 46}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-05-09T17:45:15Z", "2026-05-09T18:00:22Z", "2026-05-09T19:45:35Z", "2026-05-09T21:30:45Z", "2026-05-10T00:15:11Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 6313 | ±1% | 6313 | right |
| `missed_updates` | 6 | ±1% or ±1.5 (wider) | 6 | right |
| `stale_after` | "2026-05-09T18:00:22Z" | exact | "2026-05-09T18:00:22Z" | right |

## Question 14 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [0.004136, 0.037867, 0.020834, 0.001381, 0.02246, 0.018966, 0.014061, 0.002449, 0.012474, 0.031185, 0.009062, 0.017825, 0.008882, 0.00745, 0.016584, 0.017581, 0.029644, 0.009366, 0.02605, 0.020415, 0.021338, 0.00159, 0.006272], "implied_vol": [0.370173, 0.384322, 0.836245, 0.847522, 0.874748, 0.592867, 0.130861, 0.328001, 0.967057, 0.558923, 0.397104, 0.232155, 0.821902, 0.733292, 0.140347, 0.26441, 0.734123, 0.977905, 0.607037, 0.85425, 0.176829, 0.102155, 0.162855], "market_cap": [1003085654309.01, 1202045500774.15, 261838565296.39, 827758630421.34, 559184669704.38, 1511614209561.05, 439558022330.4, 585348672185.39, 1589644343903.03, 1175311411312.41, 363533027869.12, 1661947144449.54, 639987509985.75, 1535541730631.64, 707955015569.96, 882787306578.16, 1361460627469.21], "spread_bps": [0.005404, 0.009564, 0.014873, 0.00307, 0.015878, 0.004219, 0.013436, 0.012072, 0.008719, 0.014963, 0.012637, 0.003004, 0.00605, 0.00452, 0.005149, 0.007616]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["spread_bps"] | exact set | ["spread_bps"] | right |
| `values_too_large` | false | exact | false | right |

## Question 15 (`DI-EX-05`): right

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 13:30 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {}, "holidays": [], "runs_utc": ["2024-03-07T13:30:00Z", "2024-03-08T13:30:00Z", "2024-03-09T13:30:00Z", "2024-03-10T13:30:00Z", "2024-03-11T13:30:00Z", "2024-03-12T13:30:00Z"]}

Answer with one JSON object with exactly these keys:
- bad_runs: a list of every option that applies (possibly empty) from ["2024-03-07", "2024-03-08", "2024-03-09", "2024-03-10", "2024-03-11", "2024-03-12"]. run dates (New York) that miss an open regular session
- runs_before_open: a list of every option that applies (possibly empty) from ["2024-03-07", "2024-03-08", "2024-03-09", "2024-03-10", "2024-03-11", "2024-03-12"]. run dates whose New York time is before 9:30 (any day, weekends and holidays included)
- outside_session: a number. runs on trading days (early-close days included) before 9:30 or at or after 16:00 New York time (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `bad_runs` | ["2024-03-07", "2024-03-08", "2024-03-09", "2024-03-10"] | exact set | ["2024-03-07", "2024-03-08", "2024-03-09", "2024-03-10"] | right |
| `runs_before_open` | ["2024-03-07", "2024-03-08", "2024-03-09"] | exact set | ["2024-03-07", "2024-03-08", "2024-03-09"] | right |
| `outside_session` | 2 | ±1% or ±0.5 (wider) | 2 | right |

## Question 16 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for TM4T.

Data (JSON):
{"metrics": {"A2D": {"growth": null, "momentum": 0.74, "quality": 0.88, "value": -0.84}, "GTZ4": {"growth": 1.32, "momentum": -0.78, "quality": 1.22, "value": 2.8}, "PU6": {"growth": 1.01, "momentum": 2.92, "quality": null, "value": -0.82}, "Q8E": {"growth": 1.43, "momentum": 2.87, "quality": 2.43, "value": null}, "SC5": {"growth": 2.53, "momentum": 0.67, "quality": null, "value": 0.3}, "T2M": {"growth": null, "momentum": 1.45, "quality": 0.03, "value": -0.48}, "TM4T": {"growth": null, "momentum": null, "quality": 0.73, "value": 1.82}}, "reported_score": {"A2D": 0.195, "GTZ4": 1.14, "PU6": 0.777, "Q8E": 1.683, "SC5": 0.875, "T2M": 0.25, "TM4T": 0.637}, "reported_top": "Q8E"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["A2D", "GTZ4", "PU6", "Q8E", "SC5", "T2M", "TM4T"]. stocks whose score changes
- corrected_score: a number. TM4T's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. TM4T's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["A2D", "PU6", "Q8E", "SC5", "T2M", "TM4T"] | exact set | ["A2D", "PU6", "Q8E", "SC5", "T2M", "TM4T"] | right |
| `corrected_score` | 1.275 | ±1% or ±0.005 (wider) | 1.275 | right |
| `score_shift` | -0.6375 | ±1% or ±0.005 (wider) | -0.638 | right |
