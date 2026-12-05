# Data quality, integrity and systems (`data_integrity`): 16 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:34 UTC, exam version `f63adfad9714473b`, run `exm_01a24556ff0f163e3ff46e5960734ef6`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `DI-EX-01` | Find a silent feed failure in run logs. | 3 of 3 |
| `DI-EX-02` | Spot missing-as-zero in an aggregation. | 3 of 3 |
| `DI-EX-03` | Spot carried values shown as fresh. | 4 of 4 |
| `DI-EX-04` | Find a unit or scale mismatch. | 3 of 3 |
| `DI-EX-05` | Handle time zones and early closes. | 3 of 3 |

## Question 1 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (45 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [59.14, 59.21, 59.83, 60.06, 59.75, 59.68, 59.85, 60.27, 60.61, 60.47, 60.46, 60.46, 60.46, 60.46, 60.46, 60.61, 60.7, 60.94, 60.82, 60.57, 61.0, 60.78, 60.55, 60.48, 60.31, 60.07, 60.39, 60.83, 60.87, 61.36, 61.32, 61.29, 60.84, 60.65, 60.45, 60.59, 60.35, 60.03, 59.48, 59.76, 59.75, 59.26, 59.45, 59.79, 59.44]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "42", "43", "44"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["10"] | exact set | ["10"] | right |
| `longest_run` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `share_in_runs` | 0.111111 | ±2% or ±0.005 (wider) | 0.1111 | right |

## Question 2 (`DI-EX-05`): right

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 15:15 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {"2026-11-27": "13:00"}, "holidays": ["2026-11-26"], "runs_utc": ["2026-11-24T15:15:00Z", "2026-11-25T15:15:00Z", "2026-11-26T15:15:00Z", "2026-11-27T15:15:00Z", "2026-11-28T15:15:00Z"]}

Answer with one JSON object with exactly these keys:
- bad_runs: a list of every option that applies (possibly empty) from ["2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28"]. run dates (New York) that miss an open regular session
- runs_before_open: a list of every option that applies (possibly empty) from ["2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28"]. run dates whose New York time is before 9:30 (any day, weekends and holidays included)
- outside_session: a number. runs on trading days (early-close days included) before 9:30 or at or after 16:00 New York time (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `bad_runs` | ["2026-11-26", "2026-11-28"] | exact set | ["2026-11-26", "2026-11-28"] | right |
| `runs_before_open` | [] | exact set | [] | right |
| `outside_session` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 3 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 5 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-06-20T13:00:17Z", "2026-06-20T13:05:35Z", "2026-06-20T13:10:32Z", "2026-06-20T13:15:30Z", "2026-06-20T13:20:36Z", "2026-06-20T13:25:27Z", "2026-06-20T13:30:44Z", "2026-06-20T13:35:12Z", "2026-06-20T13:40:26Z", "2026-06-20T13:45:47Z", "2026-06-20T13:50:27Z", "2026-06-20T13:55:12Z", "2026-06-20T14:00:14Z", "2026-06-20T14:05:47Z", "2026-06-20T14:10:37Z", "2026-06-20T14:15:31Z", "2026-06-20T14:20:37Z", "2026-06-20T14:25:40Z", "2026-06-20T14:30:26Z", "2026-06-20T15:05:35Z", "2026-06-20T15:10:31Z", "2026-06-20T15:15:33Z", "2026-06-20T15:20:23Z", "2026-06-20T15:25:08Z", "2026-06-20T15:30:34Z", "2026-06-20T15:35:29Z", "2026-06-20T15:40:31Z", "2026-06-20T15:45:45Z", "2026-06-20T15:50:37Z", "2026-06-20T15:55:19Z", "2026-06-20T16:00:20Z", "2026-06-20T16:05:25Z", "2026-06-20T16:10:24Z", "2026-06-20T16:15:25Z", "2026-06-20T16:20:41Z"], "job_log": {"failed": 0, "first_run": "2026-06-20T13:00:06Z", "last_run": "2026-06-20T16:20:24Z", "rows_written_per_run": [809, 1200], "runs": 41, "succeeded": 41}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-06-20T13:20:36Z", "2026-06-20T13:50:27Z", "2026-06-20T14:25:40Z", "2026-06-20T14:30:26Z", "2026-06-20T15:05:35Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 2109 | ±1% | 2109 | right |
| `missed_updates` | 6 | ±1% or ±1.5 (wider) | 6 | right |
| `stale_after` | "2026-06-20T14:30:26Z" | exact | "2026-06-20T14:30:26Z" | right |

## Question 4 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for Q3RC.

Data (JSON):
{"metrics": {"A4VV": {"growth": -0.74, "momentum": 1.04, "quality": 0.32, "value": 1.85}, "F5I": {"growth": 1.46, "momentum": null, "quality": null, "value": 0.86}, "Q3RC": {"growth": 0.59, "momentum": null, "quality": 2.74, "value": null}, "UMD1": {"growth": null, "momentum": 0.96, "quality": null, "value": 0.84}, "VZ4S": {"growth": -0.85, "momentum": null, "quality": 0.2, "value": 1.58}, "Z4R": {"growth": 1.61, "momentum": null, "quality": 1.1, "value": null}}, "reported_score": {"A4VV": 0.618, "F5I": 0.58, "Q3RC": 0.833, "UMD1": 0.45, "VZ4S": 0.233, "Z4R": 0.677}, "reported_top": "Q3RC"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["A4VV", "F5I", "Q3RC", "UMD1", "VZ4S", "Z4R"]. stocks whose score changes
- corrected_score: a number. Q3RC's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. Q3RC's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["F5I", "Q3RC", "UMD1", "VZ4S", "Z4R"] | exact set | ["F5I", "Q3RC", "UMD1", "VZ4S", "Z4R"] | right |
| `corrected_score` | 1.665 | ±1% or ±0.005 (wider) | 1.665 | right |
| `score_shift` | -0.8325 | ±1% or ±0.005 (wider) | -0.832 | right |

## Question 5 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [0.000589, 0.021614, 0.027855, 0.025039, 0.006783, 0.017292, 0.028884, 0.006271, 0.010595, 0.01841, 0.036563, 0.034006], "implied_vol": [0.823529, 0.681812, 0.32933, 0.977999, 0.996284, 0.854983, 0.284377, 0.209994, 0.87715, 0.145817, 0.164262, 0.370512, 0.5917, 0.579825, 0.295461, 0.253139, 0.411551, 0.272961, 0.864002], "market_cap": [1415976723848.56, 482205293093.72, 999509605331.15, 731356609937.82, 477592277148.12, 1214871934542.78, 1178580071008.61, 667087553714.33, 1340278286175.08, 81664569659.4, 1467950543450.12, 75528732865.18, 1390117889716.53, 1294978471259.73, 1330374916320.77, 1174083996707.68, 1032131616875.52, 587677929580.01, 1268095267288.75, 1490748312992.57, 1107114447404.27, 1004164777244.59, 374466564176.77, 1509872654296.94, 1321207315872.8], "spread_bps": [0.000274, 0.014008, 0.001708, 0.015915, 0.007391, 0.005235, 0.01067, 0.003397, 0.010689, 0.004087, 0.008347, 0.010245]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["spread_bps"] | exact set | ["spread_bps"] | right |
| `values_too_large` | false | exact | false | right |

## Question 6 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (32 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [214.0, 213.72, 213.44, 215.06, 215.66, 214.02, 214.27, 214.25, 214.0, 212.73, 211.83, 212.3, 212.3, 212.3, 212.3, 212.3, 212.3, 212.3, 212.59, 212.0, 211.57, 213.06, 214.54, 214.17, 213.7, 211.81, 211.71, 212.25, 212.06, 212.38, 211.47, 211.81]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["11"] | exact set | ["11"] | right |
| `longest_run` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `share_in_runs` | 0.21875 | ±2% or ±0.005 (wider) | 0.21875 | right |

## Question 7 (`DI-EX-05`): right

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 17:45 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {"2024-11-29": "13:00"}, "holidays": ["2024-11-28"], "runs_utc": ["2024-11-26T17:45:00Z", "2024-11-27T17:45:00Z", "2024-11-28T17:45:00Z", "2024-11-29T17:45:00Z", "2024-11-30T17:45:00Z"]}

Answer with one JSON object with exactly these keys:
- bad_runs: a list of every option that applies (possibly empty) from ["2024-11-26", "2024-11-27", "2024-11-28", "2024-11-29", "2024-11-30"]. run dates (New York) that miss an open regular session
- runs_before_open: a list of every option that applies (possibly empty) from ["2024-11-26", "2024-11-27", "2024-11-28", "2024-11-29", "2024-11-30"]. run dates whose New York time is before 9:30 (any day, weekends and holidays included)
- outside_session: a number. runs on trading days (early-close days included) before 9:30 or at or after 16:00 New York time (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `bad_runs` | ["2024-11-28", "2024-11-30"] | exact set | ["2024-11-28", "2024-11-30"] | right |
| `runs_before_open` | [] | exact set | [] | right |
| `outside_session` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 8 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 60 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-11-08T13:00:21Z", "2026-11-08T14:00:16Z", "2026-11-08T15:00:22Z", "2026-11-08T16:00:47Z", "2026-11-08T17:00:28Z", "2026-11-08T18:00:31Z", "2026-11-08T19:00:04Z", "2026-11-08T20:00:27Z", "2026-11-08T21:00:33Z", "2026-11-08T22:00:46Z", "2026-11-08T23:00:24Z", "2026-11-09T00:00:27Z", "2026-11-09T01:00:32Z", "2026-11-09T02:00:19Z", "2026-11-09T03:00:18Z", "2026-11-09T04:00:23Z", "2026-11-09T05:00:09Z", "2026-11-09T06:00:09Z", "2026-11-09T07:00:47Z", "2026-11-10T03:00:37Z", "2026-11-10T04:00:22Z", "2026-11-10T05:00:12Z", "2026-11-10T06:00:33Z", "2026-11-10T07:00:14Z", "2026-11-10T08:00:46Z", "2026-11-10T09:00:17Z", "2026-11-10T10:00:29Z", "2026-11-10T11:00:15Z", "2026-11-10T12:00:17Z", "2026-11-10T13:00:14Z", "2026-11-10T14:00:24Z", "2026-11-10T15:00:17Z", "2026-11-10T16:00:30Z", "2026-11-10T17:00:16Z"], "job_log": {"failed": 0, "first_run": "2026-11-08T13:00:14Z", "last_run": "2026-11-10T17:00:15Z", "rows_written_per_run": [809, 1196], "runs": 53, "succeeded": 53}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-11-08T13:00:21Z", "2026-11-09T04:00:23Z", "2026-11-09T06:00:09Z", "2026-11-09T07:00:47Z", "2026-11-10T03:00:37Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 71990 | ±1% | 71990 | right |
| `missed_updates` | 19 | ±1% or ±1.5 (wider) | 19 | right |
| `stale_after` | "2026-11-09T07:00:47Z" | exact | "2026-11-09T07:00:47Z" | right |

## Question 9 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for FHT4.

Data (JSON):
{"metrics": {"FHT4": {"growth": null, "momentum": null, "quality": 2.69, "value": 1.14}, "L1U": {"growth": -0.78, "momentum": null, "quality": 1.78, "value": 2.13}, "MM8": {"growth": 0.5, "momentum": 2.64, "quality": null, "value": null}, "RL7A": {"growth": null, "momentum": 2.21, "quality": 1.69, "value": 1.61}, "WG3N": {"growth": 1.39, "momentum": 2.87, "quality": -0.07, "value": 1.27}, "Y8NB": {"growth": 2.85, "momentum": 0.63, "quality": 1.42, "value": 2.95}}, "reported_score": {"FHT4": 0.958, "L1U": 0.782, "MM8": 0.785, "RL7A": 1.377, "WG3N": 1.365, "Y8NB": 1.962}, "reported_top": "Y8NB"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["FHT4", "L1U", "MM8", "RL7A", "WG3N", "Y8NB"]. stocks whose score changes
- corrected_score: a number. FHT4's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. FHT4's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["FHT4", "L1U", "MM8", "RL7A"] | exact set | ["FHT4", "L1U", "MM8", "RL7A"] | right |
| `corrected_score` | 1.915 | ±1% or ±0.005 (wider) | 1.915 | right |
| `score_shift` | -0.9575 | ±1% or ±0.005 (wider) | -0.957 | right |

## Question 10 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [1.6277, 3.1121, 3.7973, 1.6528, 3.6298, 2.4459, 2.1044, 3.8014, 3.5155, 1.0198, 2.948, 0.7864, 0.3018, 1.4775, 2.2117, 2.5771, 2.86, 3.526, 1.3649, 1.2678], "implied_vol": [0.476842, 0.301639, 0.288005, 0.848047, 0.139058, 0.239933, 0.28468, 0.582506, 0.249523, 0.912412, 0.171404, 0.640409, 0.470028, 0.313947, 0.72359, 0.121999, 0.370375, 0.495066], "market_cap": [1570819072557.1, 566828024110.19, 74600606967.87, 489922058729.22, 122796588119.42, 183571884697.24, 1094777330226.51, 1536977078882.34, 714701918102.85, 1415175743578.79, 1304921811029.14, 437745933192.2, 595361061559.48, 437932078825.45, 93462664118.92, 342567538709.89, 617331631154.37], "spread_bps": [36.75, 98.01, 149.96, 151.38, 109.71, 42.2, 48.09, 138.19, 11.18, 138.23, 157.76, 120.76, 66.47, 118.7, 131.3, 21.19, 73.77, 25.2, 45.61, 11.01, 9.48, 27.42, 55.12]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["dividend_yield"] | exact set | ["dividend_yield"] | right |
| `values_too_large` | true | exact | true | right |

## Question 11 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (37 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [53.6, 53.25, 53.11, 52.93, 52.98, 52.72, 52.63, 52.62, 52.54, 52.47, 52.59, 52.59, 52.59, 52.59, 52.59, 52.62, 52.76, 52.73, 52.56, 52.58, 52.73, 52.98, 53.15, 53.25, 53.21, 53.23, 52.92, 52.69, 52.21, 52.38, 52.57, 52.49, 52.54, 52.51, 52.73, 53.05, 52.65]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["10"] | exact set | ["10"] | right |
| `longest_run` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `share_in_runs` | 0.135135 | ±2% or ±0.005 (wider) | 0.1351 | right |

## Question 12 (`DI-EX-05`): right

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 15:45 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {"2025-11-28": "13:00"}, "holidays": ["2025-11-27"], "runs_utc": ["2025-11-25T15:45:00Z", "2025-11-26T15:45:00Z", "2025-11-27T15:45:00Z", "2025-11-28T15:45:00Z", "2025-11-29T15:45:00Z"]}

Answer with one JSON object with exactly these keys:
- bad_runs: a list of every option that applies (possibly empty) from ["2025-11-25", "2025-11-26", "2025-11-27", "2025-11-28", "2025-11-29"]. run dates (New York) that miss an open regular session
- runs_before_open: a list of every option that applies (possibly empty) from ["2025-11-25", "2025-11-26", "2025-11-27", "2025-11-28", "2025-11-29"]. run dates whose New York time is before 9:30 (any day, weekends and holidays included)
- outside_session: a number. runs on trading days (early-close days included) before 9:30 or at or after 16:00 New York time (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `bad_runs` | ["2025-11-27", "2025-11-29"] | exact set | ["2025-11-27", "2025-11-29"] | right |
| `runs_before_open` | [] | exact set | [] | right |
| `outside_session` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 13 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 60 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-10-27T13:00:35Z", "2026-10-27T14:00:40Z", "2026-10-27T15:00:22Z", "2026-10-27T16:00:36Z", "2026-10-27T17:00:32Z", "2026-10-27T18:00:40Z", "2026-10-27T19:00:32Z", "2026-10-27T20:00:30Z", "2026-10-27T21:00:19Z", "2026-10-27T22:00:15Z", "2026-10-27T23:00:17Z", "2026-10-28T00:00:11Z", "2026-10-28T01:00:38Z", "2026-10-28T02:00:39Z", "2026-10-28T21:00:43Z", "2026-10-28T22:00:08Z", "2026-10-28T23:00:37Z", "2026-10-29T00:00:22Z", "2026-10-29T01:00:14Z", "2026-10-29T02:00:34Z", "2026-10-29T03:00:13Z", "2026-10-29T04:00:26Z", "2026-10-29T05:00:15Z", "2026-10-29T06:00:26Z", "2026-10-29T07:00:37Z", "2026-10-29T08:00:25Z", "2026-10-29T09:00:28Z", "2026-10-29T10:00:40Z", "2026-10-29T11:00:34Z", "2026-10-29T12:00:38Z"], "job_log": {"failed": 0, "first_run": "2026-10-27T13:00:20Z", "last_run": "2026-10-29T12:00:29Z", "rows_written_per_run": [801, 1197], "runs": 48, "succeeded": 48}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-10-28T00:00:11Z", "2026-10-28T01:00:38Z", "2026-10-28T02:00:39Z", "2026-10-28T21:00:43Z", "2026-10-29T04:00:26Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 68404 | ±1% | 68404 | right |
| `missed_updates` | 18 | ±1% or ±1.5 (wider) | 18 | right |
| `stale_after` | "2026-10-28T02:00:39Z" | exact | "2026-10-28T02:00:39Z" | right |

## Question 14 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for MFV7.

Data (JSON):
{"metrics": {"LF9": {"growth": -0.99, "momentum": 0.75, "quality": null, "value": null}, "MFV7": {"growth": 2.61, "momentum": null, "quality": null, "value": null}, "RU3H": {"growth": -1.0, "momentum": 2.04, "quality": -0.11, "value": 2.09}, "TF4": {"growth": 2.12, "momentum": -0.25, "quality": -0.91, "value": null}, "U4GL": {"growth": 1.07, "momentum": -0.18, "quality": -0.76, "value": -0.03}, "YK3": {"growth": 2.36, "momentum": null, "quality": 0.43, "value": 2.96}}, "reported_score": {"LF9": -0.06, "MFV7": 0.652, "RU3H": 0.755, "TF4": 0.24, "U4GL": 0.025, "YK3": 1.438}, "reported_top": "YK3"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["LF9", "MFV7", "RU3H", "TF4", "U4GL", "YK3"]. stocks whose score changes
- corrected_score: a number. MFV7's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. MFV7's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["LF9", "MFV7", "TF4", "YK3"] | exact set | ["LF9", "MFV7", "TF4", "YK3"] | right |
| `corrected_score` | 2.61 | ±1% or ±0.005 (wider) | 2.61 | right |
| `score_shift` | -1.9575 | ±1% or ±0.005 (wider) | -1.958 | right |

## Question 15 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [9.3e-05, 0.028165, 0.029076, 0.007663, 0.031837, 0.00132, 0.012416, 0.015451, 0.025664, 0.02361, 0.039439, 0.038111, 0.031195, 0.02348, 0.003901, 0.022257, 0.000542, 0.015489], "implied_vol": [0.525861, 0.230654, 0.929449, 0.243086, 0.174796, 0.277027, 0.841658, 0.151288, 0.623364, 0.818985, 0.824647, 0.659687, 0.206528, 0.827962, 0.673306, 0.909484, 0.563847, 0.711642, 0.313638, 0.958503, 0.208543, 0.65175, 0.420053, 0.827514, 0.777835], "market_cap": [816302.602041, 363428.647469, 762410.877602, 141702.933788, 589430.795742, 233566.052393, 1410771.998025, 553419.910967, 347931.978364, 398222.404395, 863880.601805, 1092586.60941, 945296.838716, 496786.233428, 42597.679312, 932281.962372, 1083987.117952, 334016.736709, 1012774.419488], "spread_bps": [16.06, 148.12, 163.58, 142.6, 89.57, 98.02, 164.74, 115.09, 16.03, 97.34, 40.73, 33.99, 52.27, 150.74, 160.92, 6.59, 12.22, 117.08, 60.68, 138.35, 54.69, 60.54, 63.03, 92.32]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["market_cap"] | exact set | ["market_cap"] | right |
| `values_too_large` | false | exact | false | right |

## Question 16 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (39 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [21.56, 21.76, 21.74, 21.64, 21.64, 21.65, 21.55, 21.52, 21.63, 21.58, 21.57, 21.7, 21.8, 21.75, 21.74, 21.74, 21.74, 21.74, 21.74, 21.74, 21.74, 21.67, 21.62, 21.47, 21.47, 21.47, 21.47, 21.71, 21.58, 21.59, 21.51, 21.25, 21.27, 21.22, 21.2, 21.09, 21.14, 21.11, 21.06]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["14", "23"] | exact set | ["14", "23"] | right |
| `longest_run` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `share_in_runs` | 0.282051 | ±2% or ±0.005 (wider) | 0.2821 | right |
