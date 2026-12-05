# Data engineering and data stack (`data_engineering`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:52 UTC, exam version `5d2c6d019fcf9364`, run `exm_01a245310d6824c4638ba6075526ab30`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `DE-EX-01` | Find the join that changes the totals. | 3 of 3 |
| `DE-EX-02` | Spot the stale cache hit. | 3 of 3 |
| `DE-EX-03` | Recompute window totals with late records. | 3 of 3 |
| `DE-EX-04` | Trace a number to its source. | 3 of 3 |
| `DE-EX-05` | Find values a CSV or JSON round trip changes. | 3 of 3 |

## Question 1 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": 14.4, "ticker": "AB1"}, {"pnl": 22.4, "ticker": "LM6"}, {"pnl": -168.0, "ticker": "JK5"}, {"pnl": -183.6, "ticker": "JK5"}, {"pnl": 120.8, "ticker": "NP7"}, {"pnl": -49.6, "ticker": "GH4"}], "marks": [{"pnl_per_share": 0.56, "ticker": "LM6"}, {"pnl_per_share": 0.08, "ticker": "AB1"}, {"pnl_per_share": -1.4, "ticker": "JK5"}, {"pnl_per_share": -0.31, "ticker": "GH4"}, {"pnl_per_share": -1.53, "ticker": "JK5"}, {"pnl_per_share": 1.51, "ticker": "NP7"}], "positions": [{"qty": 180, "ticker": "AB1"}, {"qty": 40, "ticker": "LM6"}, {"qty": 120, "ticker": "JK5"}, {"qty": 80, "ticker": "NP7"}, {"qty": 160, "ticker": "GH4"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["AB1", "LM6", "JK5", "NP7", "GH4"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "JK5" | exact | "JK5" | right |
| `reported_total` | -243.6 | ±1% or ±0.01 (wider) | -243.6 | right |
| `total_first_mark` | -60 | ±1% or ±0.01 (wider) | -60 | right |

## Question 2 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 60 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": 57.49, "W2": -261.34, "W3": -13.71}, "records": [{"amount": -205.32, "arrival_s": 859, "event_s": 820, "window": "W1"}, {"amount": 237.66, "arrival_s": 697, "event_s": 664, "window": "W1"}, {"amount": -275.3, "arrival_s": 842, "event_s": 804, "window": "W1"}, {"amount": -410.56, "arrival_s": 4280, "event_s": 999, "window": "W1"}, {"amount": 300.45, "arrival_s": 1996, "event_s": 1990, "window": "W1"}, {"amount": -63.42, "arrival_s": 7927, "event_s": 6942, "window": "W2"}, {"amount": 327.82, "arrival_s": 5963, "event_s": 5956, "window": "W2"}, {"amount": -459.09, "arrival_s": 4137, "event_s": 4115, "window": "W2"}, {"amount": 105.22, "arrival_s": 3937, "event_s": 3903, "window": "W2"}, {"amount": -127.38, "arrival_s": 5992, "event_s": 5990, "window": "W2"}, {"amount": -123.56, "arrival_s": 6773, "event_s": 6743, "window": "W2"}, {"amount": 15.65, "arrival_s": 4294, "event_s": 4236, "window": "W2"}, {"amount": -13.74, "arrival_s": 8565, "event_s": 8512, "window": "W3"}, {"amount": -297.28, "arrival_s": 11065, "event_s": 8094, "window": "W3"}, {"amount": 0.03, "arrival_s": 7341, "event_s": 7311, "window": "W3"}, {"amount": -165.3, "arrival_s": 11536, "event_s": 10518, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | -353.07 | ±1% or ±0.01 (wider) | -353.07 | right |
| `total_w2` | -324.76 | ±1% or ±0.01 (wider) | -324.76 | right |
| `total_w3` | -476.29 | ±1% or ±0.01 (wider) | -476.29 | right |
| `wrong_windows` | ["W1", "W2", "W3"] | exact set | ["W1", "W2", "W3"] | right |

## Question 3 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [175.44, 176.59, 177.15, 177.12, 176.92, 176.85, 175.66, 175.42, 175.02, 173.69, 174.48, 174.97, 174.8, 174.04, 173.82, 173.35, 172.89, 172.55, 172.22, 172.27, 172.48, 172.48, 172.48, 172.48, 172.48, 172.48, 169.28, 169.34, 168.89, 168.12, 168.25, 168.91, 168.79, 169.47, 169.83, 169.4, 169.24, 169.15, 168.94, 169.82, 170.74, 170.47, 170.81]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 20 | ±1% or ±0.5 (wider) | 20 | right |
| `stale_length` | 6 | ±1% or ±0.5 (wider) | 6 | right |

## Question 4 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are sent as JSON to a client that reads every number as an IEEE 754 double (as JavaScript does). A field counts as changed if the number read back, written out again in the shortest form that reads back to the same double (as JavaScript prints numbers), is not the number that was sent.

Data (JSON):
{"format": "json", "record": {"account": 582408288291511, "order_id": 367955933120920, "shares": 3493, "symbol": "JK5"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["order_id", "shares", "account", "symbol"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | [] | exact set | [] | right |

## Question 5 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"event_flags": ["news"], "iv_table": ["news", "rates"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["filings", "news", "quotes", "rates"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["filings", "news", "quotes", "rates"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "clean_prices" | exact | "clean_prices" | right |
| `traceable_raw_inputs` | ["news", "rates"] | exact set | ["news", "rates"] | right |

## Question 6 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": 258.5, "ticker": "CD2"}, {"pnl": 178.5, "ticker": "QR8"}, {"pnl": -2.0, "ticker": "LM6"}, {"pnl": 500.0, "ticker": "NP7"}, {"pnl": 283.4, "ticker": "GH4"}, {"pnl": 273.0, "ticker": "GH4"}], "marks": [{"pnl_per_share": 2.18, "ticker": "GH4"}, {"pnl_per_share": -0.04, "ticker": "LM6"}, {"pnl_per_share": 2.5, "ticker": "NP7"}, {"pnl_per_share": 2.1, "ticker": "GH4"}, {"pnl_per_share": 2.35, "ticker": "CD2"}, {"pnl_per_share": 2.55, "ticker": "QR8"}], "positions": [{"qty": 110, "ticker": "CD2"}, {"qty": 70, "ticker": "QR8"}, {"qty": 50, "ticker": "LM6"}, {"qty": 200, "ticker": "NP7"}, {"qty": 130, "ticker": "GH4"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["CD2", "QR8", "LM6", "NP7", "GH4"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "GH4" | exact | "GH4" | right |
| `reported_total` | 1491.4 | ±1% or ±0.01 (wider) | 1491.4 | right |
| `total_first_mark` | 1218.4 | ±1% or ±0.01 (wider) | 1218.4 | right |

## Question 7 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 120 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": 249.33, "W2": -114.27, "W3": 104.29}, "records": [{"amount": -390.89, "arrival_s": 1252, "event_s": 1220, "window": "W1"}, {"amount": 183.88, "arrival_s": 1227, "event_s": 1183, "window": "W1"}, {"amount": 497.12, "arrival_s": 521, "event_s": 414, "window": "W1"}, {"amount": -40.78, "arrival_s": 1196, "event_s": 1120, "window": "W1"}, {"amount": -218.33, "arrival_s": 7938, "event_s": 6982, "window": "W2"}, {"amount": -28.02, "arrival_s": 6929, "event_s": 6820, "window": "W2"}, {"amount": 439.73, "arrival_s": 7115, "event_s": 7096, "window": "W2"}, {"amount": -479.0, "arrival_s": 6271, "event_s": 6188, "window": "W2"}, {"amount": 129.09, "arrival_s": 5885, "event_s": 5800, "window": "W2"}, {"amount": -176.07, "arrival_s": 4165, "event_s": 4069, "window": "W2"}, {"amount": 230.28, "arrival_s": 10101, "event_s": 10081, "window": "W3"}, {"amount": -446.67, "arrival_s": 11223, "event_s": 7354, "window": "W3"}, {"amount": -260.72, "arrival_s": 10131, "event_s": 10109, "window": "W3"}, {"amount": 184.51, "arrival_s": 11654, "event_s": 7501, "window": "W3"}, {"amount": 134.73, "arrival_s": 9280, "event_s": 9267, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | 249.33 | ±1% or ±0.01 (wider) | 249.33 | right |
| `total_w2` | -332.6 | ±1% or ±0.01 (wider) | -332.6 | right |
| `total_w3` | -157.87 | ±1% or ±0.01 (wider) | -157.87 | right |
| `wrong_windows` | ["W2", "W3"] | exact set | ["W2", "W3"] | right |

## Question 8 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [135.07, 135.43, 135.88, 135.9, 135.74, 136.37, 136.33, 135.81, 136.27, 136.04, 136.18, 136.54, 136.67, 136.22, 136.01, 136.42, 136.73, 136.59, 136.85, 136.84, 136.81, 136.81, 136.81, 136.81, 137.36, 137.08, 137.66, 137.41, 137.24, 136.84, 136.86, 137.37, 137.17]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 20 | ±1% or ±0.5 (wider) | 20 | right |
| `stale_length` | 4 | ±1% or ±0.5 (wider) | 4 | right |

## Question 9 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are written to CSV as text and read back by a reader that turns blank cells into missing, integers and decimals into numbers, and timestamps into local times with any UTC offset dropped. A field counts as changed if the value read back, written as text, differs from what was written (blank to missing is not a change).

Data (JSON):
{"format": "csv", "record": {"account": "0063479", "cusip": "09058874X", "filled_at": "2026-09-10T13:30:00-05:00", "price": "297.21", "qty": "783"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["cusip", "account", "price", "filled_at", "qty"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | ["account", "filled_at"] | exact set | ["account", "filled_at"] | right |

## Question 10 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"event_flags": ["filings"], "iv_table": ["news", "rates"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["rates", "news", "chains", "filings"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["rates", "news", "chains", "filings"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "clean_prices" | exact | "clean_prices" | right |
| `traceable_raw_inputs` | ["filings", "news", "rates"] | exact set | ["rates", "news", "filings"] | right |

## Question 11 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": 23.5, "ticker": "JK5"}, {"pnl": -180.0, "ticker": "GH4"}, {"pnl": -118.8, "ticker": "GH4"}, {"pnl": -379.6, "ticker": "LM6"}, {"pnl": 297.0, "ticker": "NP7"}, {"pnl": 300.3, "ticker": "EF3"}], "marks": [{"pnl_per_share": 2.73, "ticker": "EF3"}, {"pnl_per_share": 2.7, "ticker": "NP7"}, {"pnl_per_share": -1.0, "ticker": "GH4"}, {"pnl_per_share": -0.66, "ticker": "GH4"}, {"pnl_per_share": 0.47, "ticker": "JK5"}, {"pnl_per_share": -2.92, "ticker": "LM6"}], "positions": [{"qty": 50, "ticker": "JK5"}, {"qty": 180, "ticker": "GH4"}, {"qty": 130, "ticker": "LM6"}, {"qty": 110, "ticker": "NP7"}, {"qty": 110, "ticker": "EF3"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["JK5", "GH4", "LM6", "NP7", "EF3"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "GH4" | exact | "GH4" | right |
| `reported_total` | -57.6 | ±1% or ±0.01 (wider) | -57.6 | right |
| `total_first_mark` | 61.2 | ±1% or ±0.01 (wider) | 61.2 | right |

## Question 12 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 30 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": -336.58, "W2": 467.33, "W3": -201.1}, "records": [{"amount": -398.17, "arrival_s": 579, "event_s": 554, "window": "W1"}, {"amount": 298.11, "arrival_s": 2273, "event_s": 2256, "window": "W1"}, {"amount": -411.96, "arrival_s": 2607, "event_s": 2579, "window": "W1"}, {"amount": 175.44, "arrival_s": 2837, "event_s": 2816, "window": "W1"}, {"amount": 317.21, "arrival_s": 5499, "event_s": 5495, "window": "W2"}, {"amount": -407.76, "arrival_s": 7548, "event_s": 6317, "window": "W2"}, {"amount": -329.5, "arrival_s": 7411, "event_s": 4147, "window": "W2"}, {"amount": 266.66, "arrival_s": 7285, "event_s": 5279, "window": "W2"}, {"amount": 150.12, "arrival_s": 6787, "event_s": 6785, "window": "W2"}, {"amount": -186.87, "arrival_s": 9819, "event_s": 9800, "window": "W3"}, {"amount": 182.41, "arrival_s": 7850, "event_s": 7844, "window": "W3"}, {"amount": -235.21, "arrival_s": 9914, "event_s": 9902, "window": "W3"}, {"amount": -462.2, "arrival_s": 8755, "event_s": 8750, "window": "W3"}, {"amount": 47.35, "arrival_s": 8362, "event_s": 8333, "window": "W3"}, {"amount": 453.42, "arrival_s": 7553, "event_s": 7549, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | -336.58 | ±1% or ±0.01 (wider) | -336.58 | right |
| `total_w2` | -3.27 | ±1% or ±0.01 (wider) | -3.27 | right |
| `total_w3` | -201.1 | ±1% or ±0.01 (wider) | -201.1 | right |
| `wrong_windows` | ["W2"] | exact set | ["W2"] | right |

## Question 13 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [109.75, 109.97, 110.55, 110.53, 110.35, 110.23, 109.66, 109.49, 109.41, 109.06, 108.74, 108.67, 108.82, 108.92, 108.99, 108.98, 108.92, 108.92, 108.92, 108.92, 109.3, 108.59, 108.46, 108.38, 108.33, 108.27, 108.51, 108.47, 108.97, 108.86, 108.73, 108.84, 108.74, 108.41, 108.89, 108.71, 108.78, 108.57, 108.54, 108.66, 108.46, 108.27, 108.3, 108.14, 108.02, 107.94, 107.93]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 16 | ±1% or ±0.5 (wider) | 16 | right |
| `stale_length` | 4 | ±1% or ±0.5 (wider) | 4 | right |

## Question 14 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are sent as JSON to a client that reads every number as an IEEE 754 double (as JavaScript does). A field counts as changed if the number read back, written out again in the shortest form that reads back to the same double (as JavaScript prints numbers), is not the number that was sent.

Data (JSON):
{"format": "json", "record": {"account": 20806466801641457, "order_id": 1196679968828105945, "price": 24.04, "shares": 773, "symbol": "CD2"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["order_id", "shares", "account", "price", "symbol"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | ["account", "order_id"] | exact set | ["order_id", "account"] | right |

## Question 15 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"clean_prices": ["chains", "filings"], "event_flags": ["chains"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["filings", "rates", "chains", "news"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["filings", "rates", "chains", "news"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "iv_table" | exact | "iv_table" | right |
| `traceable_raw_inputs` | ["chains", "filings"] | exact set | ["filings", "chains"] | right |
