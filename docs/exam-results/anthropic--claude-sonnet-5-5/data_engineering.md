# Data engineering and data stack (`data_engineering`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:35 UTC, exam version `5d2c6d019fcf9364`, run `exm_01a24557f6ed484dcea35078d57c03f2`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `DE-EX-01` | Find the join that changes the totals. | 3 of 3 |
| `DE-EX-02` | Spot the stale cache hit. | 3 of 3 |
| `DE-EX-03` | Recompute window totals with late records. | 3 of 3 |
| `DE-EX-04` | Trace a number to its source. | 3 of 3 |
| `DE-EX-05` | Find values a CSV or JSON round trip changes. | 3 of 3 |

## Question 1 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [186.33, 187.65, 187.47, 186.56, 186.23, 186.61, 185.73, 185.26, 185.36, 184.83, 184.07, 183.86, 183.71, 183.15, 182.6, 182.39, 182.39, 182.39, 182.39, 182.39, 182.39, 182.39, 185.95, 186.92, 186.0, 186.86, 187.4, 187.33, 186.78, 187.18, 186.82, 187.02, 187.15, 187.31, 187.15, 186.2, 186.35, 186.45, 186.71, 186.44, 186.23, 186.77, 187.02, 187.03, 185.87]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 15 | ±1% or ±0.5 (wider) | 15 | right |
| `stale_length` | 7 | ±1% or ±0.5 (wider) | 7 | right |

## Question 2 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 60 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": 453.6, "W2": -852.41, "W3": -701.12}, "records": [{"amount": -275.41, "arrival_s": 4311, "event_s": 3320, "window": "W1"}, {"amount": 46.63, "arrival_s": 2108, "event_s": 2078, "window": "W1"}, {"amount": -242.58, "arrival_s": 3133, "event_s": 3083, "window": "W1"}, {"amount": -77.41, "arrival_s": 3126, "event_s": 3113, "window": "W1"}, {"amount": 299.88, "arrival_s": 308, "event_s": 252, "window": "W1"}, {"amount": 427.08, "arrival_s": 317, "event_s": 276, "window": "W1"}, {"amount": -467.1, "arrival_s": 4266, "event_s": 3286, "window": "W1"}, {"amount": -387.96, "arrival_s": 5600, "event_s": 5595, "window": "W2"}, {"amount": 433.46, "arrival_s": 7996, "event_s": 6348, "window": "W2"}, {"amount": -121.23, "arrival_s": 5469, "event_s": 5418, "window": "W2"}, {"amount": -453.82, "arrival_s": 5535, "event_s": 5524, "window": "W2"}, {"amount": 110.6, "arrival_s": 4384, "event_s": 4382, "window": "W2"}, {"amount": -183.53, "arrival_s": 7856, "event_s": 7846, "window": "W3"}, {"amount": -222.28, "arrival_s": 11000, "event_s": 7954, "window": "W3"}, {"amount": -99.97, "arrival_s": 9980, "event_s": 9936, "window": "W3"}, {"amount": 464.76, "arrival_s": 11210, "event_s": 7808, "window": "W3"}, {"amount": 447.06, "arrival_s": 11688, "event_s": 8767, "window": "W3"}, {"amount": -417.62, "arrival_s": 9338, "event_s": 9300, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | -288.91 | ±1% or ±0.01 (wider) | -288.91 | right |
| `total_w2` | -418.95 | ±1% or ±0.01 (wider) | -418.95 | right |
| `total_w3` | -11.58 | ±1% or ±0.01 (wider) | -11.58 | right |
| `wrong_windows` | ["W1", "W2", "W3"] | exact set | ["W1", "W2", "W3"] | right |

## Question 3 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": 28.5, "ticker": "GH4"}, {"pnl": 24.5, "ticker": "GH4"}, {"pnl": -309.6, "ticker": "LM6"}, {"pnl": -487.9, "ticker": "NP7"}, {"pnl": 82.0, "ticker": "CD2"}, {"pnl": 151.2, "ticker": "JK5"}], "marks": [{"pnl_per_share": -2.87, "ticker": "NP7"}, {"pnl_per_share": 2.05, "ticker": "CD2"}, {"pnl_per_share": 0.84, "ticker": "JK5"}, {"pnl_per_share": -1.72, "ticker": "LM6"}, {"pnl_per_share": 2.85, "ticker": "GH4"}, {"pnl_per_share": 2.45, "ticker": "GH4"}], "positions": [{"qty": 10, "ticker": "GH4"}, {"qty": 180, "ticker": "LM6"}, {"qty": 170, "ticker": "NP7"}, {"qty": 40, "ticker": "CD2"}, {"qty": 180, "ticker": "JK5"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["GH4", "LM6", "NP7", "CD2", "JK5"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "GH4" | exact | "GH4" | right |
| `reported_total` | -511.3 | ±1% or ±0.01 (wider) | -511.3 | right |
| `total_first_mark` | -535.8 | ±1% or ±0.01 (wider) | -535.8 | right |

## Question 4 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"clean_prices": ["news", "rates"], "event_flags": ["chains"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["news", "rates", "chains", "quotes"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["news", "rates", "chains", "quotes"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "iv_table" | exact | "iv_table" | right |
| `traceable_raw_inputs` | ["chains", "news", "rates"] | exact set | ["news", "rates", "chains"] | right |

## Question 5 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are sent as JSON to a client that reads every number as an IEEE 754 double (as JavaScript does). A field counts as changed if the number read back, written out again in the shortest form that reads back to the same double (as JavaScript prints numbers), is not the number that was sent.

Data (JSON):
{"format": "json", "record": {"account": 35626473305635789, "order_id": 2607238366767080403, "symbol": "EF3"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["order_id", "account", "symbol"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | ["account", "order_id"] | exact set | ["order_id", "account"] | right |

## Question 6 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [134.96, 135.29, 135.24, 134.86, 135.14, 135.79, 135.61, 135.55, 135.49, 135.66, 135.52, 135.91, 135.75, 134.97, 134.7, 134.37, 133.66, 133.82, 133.76, 133.76, 133.76, 133.76, 133.76, 134.7, 134.38, 133.87, 133.13, 133.39, 133.54, 133.83, 133.74, 133.6, 133.73, 133.06, 132.46, 132.65, 132.63, 133.15, 133.56, 134.18, 134.06, 134.56, 133.94, 133.47, 133.74, 133.17, 133.13]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 18 | ±1% or ±0.5 (wider) | 18 | right |
| `stale_length` | 5 | ±1% or ±0.5 (wider) | 5 | right |

## Question 7 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 30 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": 649.51, "W2": -395.41, "W3": 165.4}, "records": [{"amount": 353.4, "arrival_s": 458, "event_s": 435, "window": "W1"}, {"amount": 487.03, "arrival_s": 4386, "event_s": 2356, "window": "W1"}, {"amount": 300.97, "arrival_s": 3089, "event_s": 3064, "window": "W1"}, {"amount": 113.95, "arrival_s": 2757, "event_s": 2735, "window": "W1"}, {"amount": -118.81, "arrival_s": 2311, "event_s": 2291, "window": "W1"}, {"amount": 156.78, "arrival_s": 4448, "event_s": 320, "window": "W1"}, {"amount": -139.19, "arrival_s": 4708, "event_s": 4702, "window": "W2"}, {"amount": -148.54, "arrival_s": 6142, "event_s": 6112, "window": "W2"}, {"amount": -161.4, "arrival_s": 7911, "event_s": 6631, "window": "W2"}, {"amount": -26.8, "arrival_s": 7522, "event_s": 6837, "window": "W2"}, {"amount": -107.68, "arrival_s": 6344, "event_s": 6322, "window": "W2"}, {"amount": -71.16, "arrival_s": 8820, "event_s": 8791, "window": "W3"}, {"amount": -200.98, "arrival_s": 10722, "event_s": 10705, "window": "W3"}, {"amount": 419.2, "arrival_s": 7554, "event_s": 7552, "window": "W3"}, {"amount": 18.34, "arrival_s": 10179, "event_s": 10150, "window": "W3"}, {"amount": 194.79, "arrival_s": 11319, "event_s": 9536, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | 1293.32 | ±1% or ±0.01 (wider) | 1293.32 | right |
| `total_w2` | -583.61 | ±1% or ±0.01 (wider) | -583.61 | right |
| `total_w3` | 360.19 | ±1% or ±0.01 (wider) | 360.19 | right |
| `wrong_windows` | ["W1", "W2", "W3"] | exact set | ["W1", "W2", "W3"] | right |

## Question 8 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": 47.6, "ticker": "NP7"}, {"pnl": 70.0, "ticker": "NP7"}, {"pnl": 118.8, "ticker": "CD2"}, {"pnl": 438.9, "ticker": "EF3"}, {"pnl": -154.4, "ticker": "JK5"}, {"pnl": -224.0, "ticker": "QR8"}], "marks": [{"pnl_per_share": 0.68, "ticker": "NP7"}, {"pnl_per_share": 0.66, "ticker": "CD2"}, {"pnl_per_share": -1.93, "ticker": "JK5"}, {"pnl_per_share": 1.0, "ticker": "NP7"}, {"pnl_per_share": 2.31, "ticker": "EF3"}, {"pnl_per_share": -1.4, "ticker": "QR8"}], "positions": [{"qty": 70, "ticker": "NP7"}, {"qty": 180, "ticker": "CD2"}, {"qty": 190, "ticker": "EF3"}, {"qty": 80, "ticker": "JK5"}, {"qty": 160, "ticker": "QR8"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["NP7", "CD2", "EF3", "JK5", "QR8"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "NP7" | exact | "NP7" | right |
| `reported_total` | 296.9 | ±1% or ±0.01 (wider) | 296.9 | right |
| `total_first_mark` | 226.9 | ±1% or ±0.01 (wider) | 226.9 | right |

## Question 9 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"clean_prices": ["news", "rates"], "iv_table": ["chains", "quotes"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["chains", "rates", "quotes", "news"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["chains", "rates", "quotes", "news"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "event_flags" | exact | "event_flags" | right |
| `traceable_raw_inputs` | ["chains", "news", "quotes", "rates"] | exact set | ["chains", "rates", "quotes", "news"] | right |

## Question 10 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are sent as JSON to a client that reads every number as an IEEE 754 double (as JavaScript does). A field counts as changed if the number read back, written out again in the shortest form that reads back to the same double (as JavaScript prints numbers), is not the number that was sent.

Data (JSON):
{"format": "json", "record": {"account": 194241875628322, "order_id": 8475016090271494, "price": 376.03, "shares": 3263, "symbol": "QR8"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["order_id", "shares", "account", "price", "symbol"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | [] | exact set | [] | right |

## Question 11 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [157.93, 158.36, 158.63, 158.3, 158.26, 158.11, 157.82, 157.88, 157.52, 157.08, 157.69, 157.53, 157.1, 157.82, 157.69, 158.05, 158.1, 158.57, 158.44, 159.46, 158.87, 159.13, 159.13, 159.13, 159.13, 159.13, 159.13, 159.13, 160.48, 161.34, 160.99, 160.5, 160.67, 160.17, 159.93, 160.5, 160.8, 160.54, 160.28, 160.39, 160.03, 159.58, 159.61, 159.39, 158.84]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 21 | ±1% or ±0.5 (wider) | 21 | right |
| `stale_length` | 7 | ±1% or ±0.5 (wider) | 7 | right |

## Question 12 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 30 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": 154.3, "W2": 390.45, "W3": -654.6}, "records": [{"amount": -118.4, "arrival_s": 2479, "event_s": 2460, "window": "W1"}, {"amount": 128.46, "arrival_s": 2183, "event_s": 2164, "window": "W1"}, {"amount": 167.58, "arrival_s": 3461, "event_s": 3432, "window": "W1"}, {"amount": -23.34, "arrival_s": 262, "event_s": 238, "window": "W1"}, {"amount": 490.42, "arrival_s": 5886, "event_s": 5857, "window": "W2"}, {"amount": 257.37, "arrival_s": 6356, "event_s": 6336, "window": "W2"}, {"amount": 499.55, "arrival_s": 7441, "event_s": 6875, "window": "W2"}, {"amount": -114.11, "arrival_s": 5483, "event_s": 5468, "window": "W2"}, {"amount": 62.0, "arrival_s": 7027, "event_s": 7004, "window": "W2"}, {"amount": 291.42, "arrival_s": 7570, "event_s": 3961, "window": "W2"}, {"amount": -305.23, "arrival_s": 6001, "event_s": 5993, "window": "W2"}, {"amount": 251.48, "arrival_s": 9323, "event_s": 9311, "window": "W3"}, {"amount": -261.63, "arrival_s": 7639, "event_s": 7633, "window": "W3"}, {"amount": -284.25, "arrival_s": 7858, "event_s": 7838, "window": "W3"}, {"amount": -81.48, "arrival_s": 10969, "event_s": 10183, "window": "W3"}, {"amount": -360.2, "arrival_s": 9059, "event_s": 9037, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | 154.3 | ±1% or ±0.01 (wider) | 154.3 | right |
| `total_w2` | 1181.42 | ±1% or ±0.01 (wider) | 1181.42 | right |
| `total_w3` | -736.08 | ±1% or ±0.01 (wider) | -736.08 | right |
| `wrong_windows` | ["W2", "W3"] | exact set | ["W2", "W3"] | right |

## Question 13 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": 49.5, "ticker": "AB1"}, {"pnl": 44.1, "ticker": "GH4"}, {"pnl": 70.0, "ticker": "GH4"}, {"pnl": 7.5, "ticker": "QR8"}, {"pnl": 234.6, "ticker": "JK5"}, {"pnl": 264.0, "ticker": "CD2"}], "marks": [{"pnl_per_share": 1.38, "ticker": "JK5"}, {"pnl_per_share": 0.33, "ticker": "AB1"}, {"pnl_per_share": 0.15, "ticker": "QR8"}, {"pnl_per_share": 1.76, "ticker": "CD2"}, {"pnl_per_share": 0.63, "ticker": "GH4"}, {"pnl_per_share": 1.0, "ticker": "GH4"}], "positions": [{"qty": 150, "ticker": "AB1"}, {"qty": 70, "ticker": "GH4"}, {"qty": 50, "ticker": "QR8"}, {"qty": 170, "ticker": "JK5"}, {"qty": 150, "ticker": "CD2"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["AB1", "GH4", "QR8", "JK5", "CD2"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "GH4" | exact | "GH4" | right |
| `reported_total` | 669.7 | ±1% or ±0.01 (wider) | 669.7 | right |
| `total_first_mark` | 599.7 | ±1% or ±0.01 (wider) | 599.7 | right |

## Question 14 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"clean_prices": ["news", "quotes"], "event_flags": ["news"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["filings", "chains", "news", "quotes"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["filings", "chains", "news", "quotes"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "iv_table" | exact | "iv_table" | right |
| `traceable_raw_inputs` | ["news", "quotes"] | exact set | ["news", "quotes"] | right |

## Question 15 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are sent as JSON to a client that reads every number as an IEEE 754 double (as JavaScript does). A field counts as changed if the number read back, written out again in the shortest form that reads back to the same double (as JavaScript prints numbers), is not the number that was sent.

Data (JSON):
{"format": "json", "record": {"order_id": 1737155144018387, "price": 430.93, "symbol": "LM6"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["order_id", "price", "symbol"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | [] | exact set | [] | right |
