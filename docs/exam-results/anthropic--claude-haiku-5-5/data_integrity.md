# Data quality, integrity and systems (`data_integrity`): 15 of 16 right, passed

Pass mark 80% of 16 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:51 UTC, exam version `f63adfad9714473b`, run `exm_01a24530333f0df7a94e64af00956c55`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `DI-EX-01` | Find a silent feed failure in run logs. | 4 of 4 |
| `DI-EX-02` | Spot missing-as-zero in an aggregation. | 3 of 3 |
| `DI-EX-03` | Spot carried values shown as fresh. | 3 of 3 |
| `DI-EX-04` | Find a unit or scale mismatch. | 3 of 3 |
| `DI-EX-05` | Handle time zones and early closes. | 2 of 3 |

## Question 1 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 5 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-07-06T13:00:13Z", "2026-07-06T13:05:38Z", "2026-07-06T13:10:40Z", "2026-07-06T13:15:32Z", "2026-07-06T13:20:28Z", "2026-07-06T13:25:28Z", "2026-07-06T13:30:15Z", "2026-07-06T13:35:23Z", "2026-07-06T13:40:31Z", "2026-07-06T13:45:16Z", "2026-07-06T13:50:28Z", "2026-07-06T13:55:27Z", "2026-07-06T14:00:40Z", "2026-07-06T14:05:26Z", "2026-07-06T14:10:28Z", "2026-07-06T14:15:23Z", "2026-07-06T14:20:31Z", "2026-07-06T14:25:12Z", "2026-07-06T14:30:20Z", "2026-07-06T14:35:26Z", "2026-07-06T14:40:18Z", "2026-07-06T14:45:08Z", "2026-07-06T14:50:33Z", "2026-07-06T15:50:18Z", "2026-07-06T15:55:42Z", "2026-07-06T16:00:45Z", "2026-07-06T16:05:22Z", "2026-07-06T16:10:31Z", "2026-07-06T16:15:38Z", "2026-07-06T16:20:34Z", "2026-07-06T16:25:31Z", "2026-07-06T16:30:36Z", "2026-07-06T16:35:08Z", "2026-07-06T16:40:31Z", "2026-07-06T16:45:35Z", "2026-07-06T16:50:34Z", "2026-07-06T16:55:28Z", "2026-07-06T17:00:03Z", "2026-07-06T17:05:27Z", "2026-07-06T17:10:17Z"], "job_log": {"failed": 0, "first_run": "2026-07-06T13:00:08Z", "last_run": "2026-07-06T17:10:14Z", "rows_written_per_run": [810, 1193], "runs": 51, "succeeded": 51}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-07-06T14:10:28Z", "2026-07-06T14:45:08Z", "2026-07-06T14:50:33Z", "2026-07-06T15:50:18Z", "2026-07-06T16:55:28Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 3585 | ±1% | 3585 | right |
| `missed_updates` | 11 | ±1% or ±1.5 (wider) | 11 | right |
| `stale_after` | "2026-07-06T14:50:33Z" | exact | "2026-07-06T14:50:33Z" | right |

## Question 2 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (43 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [102.88, 103.99, 103.56, 103.41, 102.92, 103.19, 102.59, 102.43, 102.72, 102.94, 102.67, 103.19, 103.03, 103.11, 102.94, 102.73, 103.42, 103.22, 103.27, 102.74, 102.54, 102.09, 102.61, 102.95, 102.73, 102.44, 102.93, 103.09, 103.9, 104.29, 104.42, 104.36, 104.36, 104.36, 104.36, 104.36, 104.36, 104.36, 104.95, 104.46, 104.48, 103.8, 103.12]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "42"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["31"] | exact set | ["31"] | right |
| `longest_run` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `share_in_runs` | 0.162791 | ±2% or ±0.005 (wider) | 0.1628 | right |

## Question 3 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for VG2.

Data (JSON):
{"metrics": {"KS1": {"growth": 2.9, "momentum": null, "quality": -0.71, "value": 1.33}, "PND1": {"growth": null, "momentum": 0.94, "quality": 1.06, "value": 0.66}, "PR5": {"growth": 0.3, "momentum": null, "quality": null, "value": null}, "VG2": {"growth": 2.77, "momentum": 1.32, "quality": null, "value": 2.6}, "YF3D": {"growth": 0.72, "momentum": null, "quality": 0.68, "value": 1.55}}, "reported_score": {"KS1": 0.88, "PND1": 0.665, "PR5": 0.075, "VG2": 1.672, "YF3D": 0.738}, "reported_top": "VG2"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["KS1", "PND1", "PR5", "VG2", "YF3D"]. stocks whose score changes
- corrected_score: a number. VG2's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. VG2's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["KS1", "PND1", "PR5", "VG2", "YF3D"] | exact set | ["KS1", "PND1", "PR5", "VG2", "YF3D"] | right |
| `corrected_score` | 2.23 | ±1% or ±0.005 (wider) | 2.23 | right |
| `score_shift` | -0.5575 | ±1% or ±0.005 (wider) | -0.558 | right |

## Question 4 (`DI-EX-05`): right

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 20:15 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {}, "holidays": [], "runs_utc": ["2024-03-07T20:15:00Z", "2024-03-08T20:15:00Z", "2024-03-09T20:15:00Z", "2024-03-10T20:15:00Z", "2024-03-11T20:15:00Z", "2024-03-12T20:15:00Z"]}

Answer with one JSON object with exactly these keys:
- bad_runs: a list of every option that applies (possibly empty) from ["2024-03-07", "2024-03-08", "2024-03-09", "2024-03-10", "2024-03-11", "2024-03-12"]. run dates (New York) that miss an open regular session
- runs_before_open: a list of every option that applies (possibly empty) from ["2024-03-07", "2024-03-08", "2024-03-09", "2024-03-10", "2024-03-11", "2024-03-12"]. run dates whose New York time is before 9:30 (any day, weekends and holidays included)
- outside_session: a number. runs on trading days (early-close days included) before 9:30 or at or after 16:00 New York time (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `bad_runs` | ["2024-03-09", "2024-03-10", "2024-03-11", "2024-03-12"] | exact set | ["2024-03-09", "2024-03-10", "2024-03-11", "2024-03-12"] | right |
| `runs_before_open` | [] | exact set | [] | right |
| `outside_session` | 2 | ±1% or ±0.5 (wider) | 2 | right |

## Question 5 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [1.0794, 2.8993, 3.9952, 2.7613, 3.0915, 1.8021, 2.8495, 0.9586, 0.0873, 1.0484, 3.849, 1.7801, 3.0917], "implied_vol": [0.399823, 0.735037, 0.159808, 0.836989, 0.985024, 0.842461, 0.5028, 0.591165, 0.937901, 0.659773, 0.810927, 0.193759, 0.132227, 0.126635, 0.600005, 0.438025, 0.731257, 0.676137], "market_cap": [167250122915.97, 993862071667.82, 459383385945.81, 563586089299.56, 792899172473.67, 546390913757.5, 1071660368540.67, 1461594329044.58, 23960963073.68, 66994234893.66, 296964154754.31, 358173720560.56, 117955621753.62, 922682949089.26, 868237516691.05, 145509991576.0, 1557711937372.47, 15424018584.88, 1369212217791.98, 1217117847442.47, 468536120738.97], "spread_bps": [144.03, 131.15, 64.93, 17.35, 105.76, 141.1, 102.38, 46.93, 113.16, 82.09, 37.22, 112.13, 75.18, 41.79, 90.2, 116.55, 160.0, 69.09, 142.01, 7.8, 7.22, 134.76]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["dividend_yield"] | exact set | ["dividend_yield"] | right |
| `values_too_large` | true | exact | true | right |

## Question 6 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 5 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-03-04T13:00:08Z", "2026-03-04T13:05:35Z", "2026-03-04T13:10:14Z", "2026-03-04T13:15:39Z", "2026-03-04T13:20:21Z", "2026-03-04T13:25:05Z", "2026-03-04T13:30:10Z", "2026-03-04T13:35:25Z", "2026-03-04T13:40:20Z", "2026-03-04T13:45:46Z", "2026-03-04T13:50:26Z", "2026-03-04T13:55:28Z", "2026-03-04T14:00:14Z", "2026-03-04T14:05:14Z", "2026-03-04T14:10:29Z", "2026-03-04T14:15:26Z", "2026-03-04T14:20:33Z", "2026-03-04T14:25:13Z", "2026-03-04T14:30:06Z", "2026-03-04T15:05:27Z", "2026-03-04T15:10:17Z", "2026-03-04T15:15:20Z", "2026-03-04T15:20:22Z", "2026-03-04T15:25:36Z", "2026-03-04T15:30:35Z", "2026-03-04T15:35:29Z", "2026-03-04T15:40:15Z", "2026-03-04T15:45:05Z", "2026-03-04T15:50:11Z", "2026-03-04T15:55:21Z", "2026-03-04T16:00:25Z", "2026-03-04T16:05:35Z", "2026-03-04T16:10:26Z", "2026-03-04T16:15:37Z", "2026-03-04T16:20:41Z", "2026-03-04T16:25:35Z", "2026-03-04T16:30:34Z", "2026-03-04T16:35:40Z"], "job_log": {"failed": 0, "first_run": "2026-03-04T13:00:07Z", "last_run": "2026-03-04T16:35:22Z", "rows_written_per_run": [803, 1199], "runs": 44, "succeeded": 44}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-03-04T13:25:05Z", "2026-03-04T14:25:13Z", "2026-03-04T14:30:06Z", "2026-03-04T15:05:27Z", "2026-03-04T15:50:11Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 2121 | ±1% | 2121 | right |
| `missed_updates` | 6 | ±1% or ±1.5 (wider) | 6 | right |
| `stale_after` | "2026-03-04T14:30:06Z" | exact | "2026-03-04T14:30:06Z" | right |

## Question 7 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (47 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [209.42, 210.24, 211.16, 212.78, 214.5, 215.27, 216.09, 216.11, 215.16, 215.47, 215.09, 216.23, 214.72, 214.08, 214.15, 214.75, 214.83, 216.09, 214.99, 214.56, 215.12, 215.28, 215.45, 216.21, 215.32, 214.62, 213.97, 213.08, 212.26, 212.26, 212.26, 212.26, 212.26, 212.26, 213.32, 213.35, 213.91, 215.16, 214.34, 213.52, 212.37, 213.04, 214.12, 213.36, 212.84, 212.33, 211.76]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "42", "43", "44", "45", "46"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["28"] | exact set | ["28"] | right |
| `longest_run` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `share_in_runs` | 0.12766 | ±2% or ±0.005 (wider) | 0.1277 | right |

## Question 8 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for LQ5D.

Data (JSON):
{"metrics": {"F8MQ": {"growth": 2.79, "momentum": 2.07, "quality": -0.8, "value": null}, "G7Z": {"growth": 0.67, "momentum": null, "quality": 1.68, "value": -0.88}, "HT6E": {"growth": 1.77, "momentum": null, "quality": 2.65, "value": -0.38}, "LD8B": {"growth": 2.21, "momentum": 1.17, "quality": 1.47, "value": 1.5}, "LQ5D": {"growth": null, "momentum": 2.4, "quality": null, "value": 1.76}, "SL4": {"growth": 2.29, "momentum": null, "quality": null, "value": 0.15}, "Y4AM": {"growth": null, "momentum": -0.63, "quality": 2.83, "value": 2.43}, "Y5K": {"growth": null, "momentum": null, "quality": 0.21, "value": 0.88}}, "reported_score": {"F8MQ": 1.015, "G7Z": 0.368, "HT6E": 1.01, "LD8B": 1.587, "LQ5D": 1.04, "SL4": 0.61, "Y4AM": 1.158, "Y5K": 0.273}, "reported_top": "LD8B"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["F8MQ", "G7Z", "HT6E", "LD8B", "LQ5D", "SL4", "Y4AM", "Y5K"]. stocks whose score changes
- corrected_score: a number. LQ5D's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. LQ5D's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["F8MQ", "G7Z", "HT6E", "LQ5D", "SL4", "Y4AM", "Y5K"] | exact set | ["F8MQ", "G7Z", "HT6E", "LQ5D", "SL4", "Y4AM", "Y5K"] | right |
| `corrected_score` | 2.08 | ±1% or ±0.005 (wider) | 2.08 | right |
| `score_shift` | -1.04 | ±1% or ±0.005 (wider) | -1.04 | right |

## Question 9 (`DI-EX-05`): wrong

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 17:15 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {"2024-07-03": "13:00"}, "holidays": ["2024-07-04"], "runs_utc": ["2024-07-02T17:15:00Z", "2024-07-03T17:15:00Z", "2024-07-04T17:15:00Z", "2024-07-05T17:15:00Z", "2024-07-06T17:15:00Z"]}

Answer with one JSON object with exactly these keys:
- bad_runs: a list of every option that applies (possibly empty) from ["2024-07-02", "2024-07-03", "2024-07-04", "2024-07-05", "2024-07-06"]. run dates (New York) that miss an open regular session
- runs_before_open: a list of every option that applies (possibly empty) from ["2024-07-02", "2024-07-03", "2024-07-04", "2024-07-05", "2024-07-06"]. run dates whose New York time is before 9:30 (any day, weekends and holidays included)
- outside_session: a number. runs on trading days (early-close days included) before 9:30 or at or after 16:00 New York time (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `bad_runs` | ["2024-07-03", "2024-07-04", "2024-07-06"] | exact set | ["2024-07-03", "2024-07-04", "2024-07-06"] | right |
| `runs_before_open` | [] | exact set | [] | right |
| `outside_session` | 0 | ±1% or ±0.5 (wider) | 1 | wrong |

## Question 10 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [0.036419, 0.036027, 0.002386, 0.03269, 0.029867, 0.008415, 0.011324, 0.02102, 0.035182, 0.023623, 0.007816, 0.018662, 0.025994, 0.00945, 0.028793, 0.010944, 0.011499, 0.017267, 0.023788], "implied_vol": [0.848227, 0.401243, 0.733186, 0.308429, 0.262188, 0.686033, 0.44574, 0.119197, 0.572475, 0.780275, 0.233552, 0.625198, 0.607263, 0.295734, 0.956712, 0.810945, 0.533595], "market_cap": [739752173083.57, 1451676132650.49, 418114801788.55, 1016761241432.13, 1077080856718.61, 1434312262807.83, 1665970130746.66, 179874608324.31, 128013254660.66, 707017662120.2, 611449094142.84, 357584656625.0, 268675036850.59, 377183159706.84, 1523327539204.95, 696565983765.81, 637212032549.52, 1270046554084.08, 70964930032.6], "spread_bps": [0.00561, 0.016424, 0.012377, 0.01353, 0.002631, 0.000203, 0.010103, 0.000631, 0.004169, 0.014005, 0.010298, 0.001942, 0.005478, 0.009101, 0.000632, 0.010918, 0.010429, 0.006736, 0.013775, 0.0085, 0.006117, 0.004906]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["spread_bps"] | exact set | ["spread_bps"] | right |
| `values_too_large` | false | exact | false | right |

## Question 11 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 5 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-10-19T13:00:36Z", "2026-10-19T13:05:34Z", "2026-10-19T13:10:16Z", "2026-10-19T13:15:17Z", "2026-10-19T13:20:37Z", "2026-10-19T13:25:06Z", "2026-10-19T13:30:42Z", "2026-10-19T13:35:34Z", "2026-10-19T13:40:39Z", "2026-10-19T13:45:13Z", "2026-10-19T13:50:19Z", "2026-10-19T13:55:21Z", "2026-10-19T14:00:04Z", "2026-10-19T14:05:07Z", "2026-10-19T14:10:08Z", "2026-10-19T14:35:35Z", "2026-10-19T14:40:28Z", "2026-10-19T14:45:33Z", "2026-10-19T14:50:21Z", "2026-10-19T14:55:04Z", "2026-10-19T15:00:20Z", "2026-10-19T15:05:32Z", "2026-10-19T15:10:26Z", "2026-10-19T15:15:27Z", "2026-10-19T15:20:25Z", "2026-10-19T15:25:18Z", "2026-10-19T15:30:27Z", "2026-10-19T15:35:44Z", "2026-10-19T15:40:26Z", "2026-10-19T15:45:30Z", "2026-10-19T15:50:36Z", "2026-10-19T15:55:29Z"], "job_log": {"failed": 0, "first_run": "2026-10-19T13:00:24Z", "last_run": "2026-10-19T15:55:28Z", "rows_written_per_run": [832, 1188], "runs": 36, "succeeded": 36}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-10-19T13:35:34Z", "2026-10-19T14:00:04Z", "2026-10-19T14:05:07Z", "2026-10-19T14:10:08Z", "2026-10-19T14:35:35Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 1527 | ±1% | 1527 | right |
| `missed_updates` | 4 | ±1% or ±1.5 (wider) | 4 | right |
| `stale_after` | "2026-10-19T14:10:08Z" | exact | "2026-10-19T14:10:08Z" | right |

## Question 12 (`DI-EX-03`): right

Tests: Spot carried values shown as fresh.

<details><summary>The question as asked</summary>

```text
A dashboard shows a stock's last price every minute (50 snapshots, listed by index). Each is labelled fresh at page-fetch time. Find stretches of three or more identical values, which mean the source stopped updating.

Data (JSON):
{"price_by_minute": [197.85, 198.74, 198.39, 199.94, 200.55, 200.65, 202.0, 200.84, 199.67, 199.88, 200.66, 201.39, 201.06, 200.76, 199.63, 200.25, 200.72, 199.85, 199.89, 199.26, 199.73, 198.88, 198.88, 198.88, 198.88, 198.88, 198.88, 199.58, 199.21, 200.38, 200.52, 200.38, 199.69, 199.55, 198.08, 199.56, 200.49, 199.62, 199.7, 201.05, 201.49, 201.45, 201.29, 201.41, 201.42, 201.72, 201.56, 200.91, 200.38, 201.0]}

Answer with one JSON object with exactly these keys:
- carried_run_starts: a list of every option that applies (possibly empty) from ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "42", "43", "44", "45", "46", "47", "48", "49"]. index where each carried stretch starts
- longest_run: a number. longest stretch of identical values, in snapshots (Graded right within 1% of the answer or 0.5, whichever is wider.)
- share_in_runs: a number. share of snapshots inside such stretches, as a decimal (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carried_run_starts` | ["21"] | exact set | ["21"] | right |
| `longest_run` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `share_in_runs` | 0.12 | ±2% or ±0.005 (wider) | 0.12 | right |

## Question 13 (`DI-EX-02`): right

Tests: Spot missing-as-zero in an aggregation.

<details><summary>The question as asked</summary>

```text
A screen scores each stock as the plain average of four metrics, filling a missing metric with 0. The metric table is listed (null = missing). Rerun the scores with missing values left out of the average, and give the corrected score and the shift for DR6U.

Data (JSON):
{"metrics": {"DR6U": {"growth": null, "momentum": 2.31, "quality": null, "value": 2.06}, "ME3P": {"growth": 1.31, "momentum": 1.96, "quality": null, "value": -0.73}, "O5R": {"growth": 2.91, "momentum": 0.58, "quality": -0.01, "value": -0.08}, "QD4": {"growth": 2.2, "momentum": 0.49, "quality": 1.24, "value": -0.12}, "QX9": {"growth": null, "momentum": 1.11, "quality": 1.79, "value": 0.7}, "X1G": {"growth": -0.22, "momentum": 0.9, "quality": 0.6, "value": 2.65}, "XS1H": {"growth": null, "momentum": -0.01, "quality": 0.38, "value": 1.89}}, "reported_score": {"DR6U": 1.093, "ME3P": 0.635, "O5R": 0.85, "QD4": 0.953, "QX9": 0.9, "X1G": 0.982, "XS1H": 0.565}, "reported_top": "DR6U"}

Answer with one JSON object with exactly these keys:
- scores_that_change: a list of every option that applies (possibly empty) from ["DR6U", "ME3P", "O5R", "QD4", "QX9", "X1G", "XS1H"]. stocks whose score changes
- corrected_score: a number. DR6U's score with missing values left out (Graded right within 1% of the answer or 0.005, whichever is wider.)
- score_shift: a number. DR6U's reported score minus its corrected one (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `scores_that_change` | ["DR6U", "ME3P", "QX9", "XS1H"] | exact set | ["DR6U", "ME3P", "QX9", "XS1H"] | right |
| `corrected_score` | 2.185 | ±1% or ±0.005 (wider) | 2.185 | right |
| `score_shift` | -1.0925 | ±1% or ±0.005 (wider) | -1.092 | right |

## Question 14 (`DI-EX-05`): right

Tests: Handle time zones and early closes.

<details><summary>The question as asked</summary>

```text
A job that must run during the regular New York session (open from 9:30:00; closed from 16:00:00, or from the listed early-close time, so a run at exactly the close misses it) is scheduled daily at 14:45 UTC. Its runs for one week are listed with the week's holidays and early closes. Convert each run to New York time (watch daylight saving) and name the runs that would not hit an open regular session.

Data (JSON):
{"early_closes_new_york": {"2026-11-27": "13:00"}, "holidays": ["2026-11-26"], "runs_utc": ["2026-11-24T14:45:00Z", "2026-11-25T14:45:00Z", "2026-11-26T14:45:00Z", "2026-11-27T14:45:00Z", "2026-11-28T14:45:00Z"]}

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

## Question 15 (`DI-EX-04`): right

Tests: Find a unit or scale mismatch.

<details><summary>The question as asked</summary>

```text
A producer publishes four fields and a consumer expects them in the units below. Sample values from the producer are listed. Find the field whose unit does not match, and say whether the producer's numbers are too large or too small.

Data (JSON):
{"consumer_ranges": {"dividend_yield": [0.0, 0.12], "implied_vol": [0.05, 3.0], "market_cap": [100000000.0, 5000000000000.0], "spread_bps": [0.1, 500.0]}, "producer_samples": {"dividend_yield": [0.015028, 0.019343, 0.0297, 0.009557, 0.029024, 0.010813, 0.025216, 0.028259, 0.008479, 0.01763, 0.016223, 0.027004, 0.017009, 0.028308, 0.0191, 0.039823, 0.020512, 0.006261, 0.031237, 0.028097, 0.0085, 0.009951, 0.009904, 0.012421], "implied_vol": [0.881671, 0.725502, 0.615123, 0.744727, 0.983278, 0.887012, 0.653279, 0.910342, 0.884301, 0.296013, 0.860488, 0.195789, 0.673272, 0.514581], "market_cap": [1442874697214.32, 1237251303989.37, 581719953587.65, 1071539299864.94, 594865675383.26, 652304505531.3, 749562755385.94, 117877416602.96, 349909557481.5, 1190159682809.87, 907588503710.43, 209554394048.1, 442462180528.1, 846538870919.56, 882691048830.67, 294231249466.18, 17923629137.27, 972425107348.93, 1033163780064.05], "spread_bps": [0.005129, 0.015413, 0.004887, 0.013509, 0.000906, 0.004988, 0.003145, 0.006248, 0.00732, 0.013983, 0.001943, 0.001073, 0.01426, 0.016389, 0.016328, 0.005121, 0.000369, 0.008024, 0.01123, 0.011899, 0.013544, 0.008282]}}

Answer with one JSON object with exactly these keys:
- mismatched_fields: a list of every option that applies (possibly empty) from ["dividend_yield", "implied_vol", "market_cap", "spread_bps"]. fields outside the consumer's expected range
- values_too_large: true or false. true if the producer's numbers are larger than the consumer expects
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mismatched_fields` | ["spread_bps"] | exact set | ["spread_bps"] | right |
| `values_too_large` | false | exact | false | right |

## Question 16 (`DI-EX-01`): right

Tests: Find a silent feed failure in run logs.

<details><summary>The question as asked</summary>

```text
A feed job runs every 60 minutes. Its log (summarised) shows every run succeeded. The data's own update timestamps are listed beside it. Alerts fire only on failed runs. Treat a gap above 1.5 times the schedule as missed.

Data (JSON):
{"data_update_times": ["2026-02-13T13:00:20Z", "2026-02-13T14:00:27Z", "2026-02-13T15:00:40Z", "2026-02-13T16:00:15Z", "2026-02-13T17:00:13Z", "2026-02-13T18:00:27Z", "2026-02-13T19:00:05Z", "2026-02-13T20:00:28Z", "2026-02-13T21:00:30Z", "2026-02-13T22:00:34Z", "2026-02-13T23:00:10Z", "2026-02-14T00:00:16Z", "2026-02-14T01:00:40Z", "2026-02-14T02:00:25Z", "2026-02-14T03:00:14Z", "2026-02-14T04:00:43Z", "2026-02-14T05:00:24Z", "2026-02-14T06:00:13Z", "2026-02-14T19:00:37Z", "2026-02-14T20:00:24Z", "2026-02-14T21:00:17Z", "2026-02-14T22:00:35Z", "2026-02-14T23:00:15Z", "2026-02-15T00:00:36Z", "2026-02-15T01:00:21Z", "2026-02-15T02:00:24Z", "2026-02-15T03:00:35Z", "2026-02-15T04:00:41Z", "2026-02-15T05:00:30Z", "2026-02-15T06:00:16Z", "2026-02-15T07:00:33Z", "2026-02-15T08:00:16Z", "2026-02-15T09:00:17Z", "2026-02-15T10:00:33Z"], "job_log": {"failed": 0, "first_run": "2026-02-13T13:00:13Z", "last_run": "2026-02-15T10:00:15Z", "rows_written_per_run": [804, 1182], "runs": 46, "succeeded": 46}}

Answer with one JSON object with exactly these keys:
- longest_gap_seconds: a number. longest gap between data updates, in seconds (Graded right within 1% of the answer.)
- missed_updates: a number. updates missed in that gap (Graded right within 1% of the answer or 1.5, whichever is wider.)
- stale_after: exactly one of ["2026-02-14T05:00:24Z", "2026-02-14T06:00:13Z", "2026-02-14T19:00:37Z", "2026-02-15T05:00:30Z", "2026-02-15T06:00:16Z"]. the last update before the stale stretch
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `longest_gap_seconds` | 46824 | ±1% | 46824 | right |
| `missed_updates` | 12 | ±1% or ±1.5 (wider) | 12 | right |
| `stale_after` | "2026-02-14T06:00:13Z" | exact | "2026-02-14T06:00:13Z" | right |
