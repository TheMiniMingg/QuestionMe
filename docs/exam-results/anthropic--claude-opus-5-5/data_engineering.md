# Data engineering and data stack (`data_engineering`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:34 UTC, exam version `5d2c6d019fcf9364`, run `exm_01a245578c71fb08c3412127865902d1`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `DE-EX-01` | Find the join that changes the totals. | 3 of 3 |
| `DE-EX-02` | Spot the stale cache hit. | 3 of 3 |
| `DE-EX-03` | Recompute window totals with late records. | 3 of 3 |
| `DE-EX-04` | Trace a number to its source. | 3 of 3 |
| `DE-EX-05` | Find values a CSV or JSON round trip changes. | 3 of 3 |

## Question 1 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 60 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": 491.34, "W2": -245.51, "W3": 146.3}, "records": [{"amount": 349.75, "arrival_s": 3536, "event_s": 3487, "window": "W1"}, {"amount": 108.24, "arrival_s": 235, "event_s": 218, "window": "W1"}, {"amount": 325.85, "arrival_s": 4233, "event_s": 2978, "window": "W1"}, {"amount": -171.2, "arrival_s": 43, "event_s": 2, "window": "W1"}, {"amount": 204.55, "arrival_s": 1059, "event_s": 1006, "window": "W1"}, {"amount": -343.37, "arrival_s": 4265, "event_s": 4256, "window": "W2"}, {"amount": 446.35, "arrival_s": 5364, "event_s": 5353, "window": "W2"}, {"amount": -348.49, "arrival_s": 4423, "event_s": 4401, "window": "W2"}, {"amount": 330.21, "arrival_s": 7496, "event_s": 5129, "window": "W2"}, {"amount": 493.74, "arrival_s": 10942, "event_s": 8930, "window": "W3"}, {"amount": -364.11, "arrival_s": 9758, "event_s": 9721, "window": "W3"}, {"amount": 334.27, "arrival_s": 7673, "event_s": 7665, "window": "W3"}, {"amount": 440.2, "arrival_s": 7444, "event_s": 7443, "window": "W3"}, {"amount": 72.3, "arrival_s": 10232, "event_s": 10198, "window": "W3"}, {"amount": -336.36, "arrival_s": 8935, "event_s": 8885, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | 817.19 | ±1% or ±0.01 (wider) | 817.19 | right |
| `total_w2` | 84.7 | ±1% or ±0.01 (wider) | 84.7 | right |
| `total_w3` | 640.04 | ±1% or ±0.01 (wider) | 640.04 | right |
| `wrong_windows` | ["W1", "W2", "W3"] | exact set | ["W1", "W2", "W3"] | right |

## Question 2 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are written to CSV as text and read back by a reader that turns blank cells into missing, integers and decimals into numbers, and timestamps into local times with any UTC offset dropped. A field counts as changed if the value read back, written as text, differs from what was written (blank to missing is not a change).

Data (JSON):
{"format": "csv", "record": {"account": "0011137", "cusip": "03747174X", "filled_at": "2026-08-10T11:30:00-05:00", "note": "", "qty": "621"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["cusip", "account", "filled_at", "note", "qty"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | ["account", "filled_at"] | exact set | ["account", "filled_at"] | right |

## Question 3 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": -526.3, "ticker": "EF3"}, {"pnl": 28.9, "ticker": "CD2"}, {"pnl": 105.4, "ticker": "CD2"}, {"pnl": -33.4, "ticker": "LM6"}, {"pnl": 466.0, "ticker": "AB1"}, {"pnl": 13.5, "ticker": "QR8"}], "marks": [{"pnl_per_share": 0.17, "ticker": "CD2"}, {"pnl_per_share": -1.67, "ticker": "LM6"}, {"pnl_per_share": 0.62, "ticker": "CD2"}, {"pnl_per_share": -2.77, "ticker": "EF3"}, {"pnl_per_share": 1.35, "ticker": "QR8"}, {"pnl_per_share": 2.33, "ticker": "AB1"}], "positions": [{"qty": 190, "ticker": "EF3"}, {"qty": 170, "ticker": "CD2"}, {"qty": 20, "ticker": "LM6"}, {"qty": 200, "ticker": "AB1"}, {"qty": 10, "ticker": "QR8"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["EF3", "CD2", "LM6", "AB1", "QR8"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "CD2" | exact | "CD2" | right |
| `reported_total` | 54.1 | ±1% or ±0.01 (wider) | 54.1 | right |
| `total_first_mark` | -51.3 | ±1% or ±0.01 (wider) | -51.3 | right |

## Question 4 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [81.14, 81.62, 81.83, 81.99, 82.29, 81.99, 82.0, 82.23, 82.08, 81.91, 81.83, 81.95, 81.95, 81.95, 81.95, 82.55, 82.65, 82.47, 82.81, 82.58, 82.6, 82.67, 82.6, 82.85, 82.88, 82.71, 82.77, 82.66, 82.63, 82.87, 82.68, 82.51, 82.68, 82.43, 82.24, 82.02, 81.95, 81.75]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 11 | ±1% or ±0.5 (wider) | 11 | right |
| `stale_length` | 4 | ±1% or ±0.5 (wider) | 4 | right |

## Question 5 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"clean_prices": ["filings", "rates"], "iv_table": ["chains", "news"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["filings", "rates", "news", "chains"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["filings", "rates", "news", "chains"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "event_flags" | exact | "event_flags" | right |
| `traceable_raw_inputs` | ["chains", "filings", "news", "rates"] | exact set | ["filings", "rates", "news", "chains"] | right |

## Question 6 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 120 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": 141.57, "W2": -1271.14, "W3": 931.93}, "records": [{"amount": 182.64, "arrival_s": 431, "event_s": 352, "window": "W1"}, {"amount": 436.63, "arrival_s": 2073, "event_s": 2020, "window": "W1"}, {"amount": -477.7, "arrival_s": 749, "event_s": 691, "window": "W1"}, {"amount": 148.25, "arrival_s": 4408, "event_s": 1766, "window": "W1"}, {"amount": -450.53, "arrival_s": 5381, "event_s": 5344, "window": "W2"}, {"amount": -147.52, "arrival_s": 7770, "event_s": 4935, "window": "W2"}, {"amount": -27.79, "arrival_s": 3716, "event_s": 3714, "window": "W2"}, {"amount": -325.46, "arrival_s": 4168, "event_s": 4108, "window": "W2"}, {"amount": -467.36, "arrival_s": 6726, "event_s": 6725, "window": "W2"}, {"amount": 288.28, "arrival_s": 9609, "event_s": 9550, "window": "W3"}, {"amount": 149.88, "arrival_s": 9554, "event_s": 9480, "window": "W3"}, {"amount": 493.77, "arrival_s": 8469, "event_s": 8418, "window": "W3"}, {"amount": 164.8, "arrival_s": 11271, "event_s": 9405, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | 289.82 | ±1% or ±0.01 (wider) | 289.82 | right |
| `total_w2` | -1418.66 | ±1% or ±0.01 (wider) | -1418.66 | right |
| `total_w3` | 1096.73 | ±1% or ±0.01 (wider) | 1096.73 | right |
| `wrong_windows` | ["W1", "W2", "W3"] | exact set | ["W1", "W2", "W3"] | right |

## Question 7 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are sent as JSON to a client that reads every number as an IEEE 754 double (as JavaScript does). A field counts as changed if the number read back, written out again in the shortest form that reads back to the same double (as JavaScript prints numbers), is not the number that was sent.

Data (JSON):
{"format": "json", "record": {"account": 555682167636347, "price": 308.68, "shares": 1741, "symbol": "CD2"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["shares", "account", "price", "symbol"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | [] | exact set | [] | right |

## Question 8 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": 66.3, "ticker": "JK5"}, {"pnl": 183.6, "ticker": "CD2"}, {"pnl": 175.5, "ticker": "CD2"}, {"pnl": -326.3, "ticker": "LM6"}, {"pnl": 249.2, "ticker": "AB1"}, {"pnl": -31.2, "ticker": "GH4"}], "marks": [{"pnl_per_share": -2.51, "ticker": "LM6"}, {"pnl_per_share": 1.78, "ticker": "AB1"}, {"pnl_per_share": 2.04, "ticker": "CD2"}, {"pnl_per_share": 2.21, "ticker": "JK5"}, {"pnl_per_share": -0.26, "ticker": "GH4"}, {"pnl_per_share": 1.95, "ticker": "CD2"}], "positions": [{"qty": 30, "ticker": "JK5"}, {"qty": 90, "ticker": "CD2"}, {"qty": 130, "ticker": "LM6"}, {"qty": 140, "ticker": "AB1"}, {"qty": 120, "ticker": "GH4"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["JK5", "CD2", "LM6", "AB1", "GH4"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "CD2" | exact | "CD2" | right |
| `reported_total` | 317.1 | ±1% or ±0.01 (wider) | 317.1 | right |
| `total_first_mark` | 141.6 | ±1% or ±0.01 (wider) | 141.6 | right |

## Question 9 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [131.18, 131.86, 131.63, 131.74, 131.5, 131.65, 131.62, 131.85, 131.85, 131.85, 131.85, 131.85, 131.85, 131.51, 131.31, 131.63, 131.07, 130.72, 131.58, 131.09, 131.56, 131.64, 131.78, 131.7, 132.0, 132.16, 131.89, 131.31, 131.45, 131.05, 131.47, 131.09, 131.05]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `stale_length` | 6 | ±1% or ±0.5 (wider) | 6 | right |

## Question 10 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"event_flags": ["quotes"], "iv_table": ["chains", "quotes"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["quotes", "chains", "filings", "news"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["quotes", "chains", "filings", "news"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "clean_prices" | exact | "clean_prices" | right |
| `traceable_raw_inputs` | ["chains", "quotes"] | exact set | ["quotes", "chains"] | right |

## Question 11 (`DE-EX-03`): right

Tests: Recompute window totals with late records.

<details><summary>The question as asked</summary>

```text
Each window is one hour (W1 is 0-3600 s, W2 3600-7200 s, W3 7200-10800 s, by event time). The job publishes a window's total 120 s after the window ends and ignores records that arrive later.

Data (JSON):
{"published_totals": {"W1": -324.66, "W2": 180.86, "W3": 732.46}, "records": [{"amount": 230.88, "arrival_s": 2071, "event_s": 1959, "window": "W1"}, {"amount": 228.37, "arrival_s": 133, "event_s": 87, "window": "W1"}, {"amount": -487.85, "arrival_s": 819, "event_s": 779, "window": "W1"}, {"amount": 357.06, "arrival_s": 3073, "event_s": 2970, "window": "W1"}, {"amount": -324.11, "arrival_s": 3387, "event_s": 3277, "window": "W1"}, {"amount": -329.01, "arrival_s": 760, "event_s": 698, "window": "W1"}, {"amount": -314.2, "arrival_s": 4000, "event_s": 2838, "window": "W1"}, {"amount": 280.5, "arrival_s": 3733, "event_s": 3674, "window": "W2"}, {"amount": 476.13, "arrival_s": 6084, "event_s": 6074, "window": "W2"}, {"amount": 155.93, "arrival_s": 4272, "event_s": 4209, "window": "W2"}, {"amount": -344.55, "arrival_s": 4839, "event_s": 4781, "window": "W2"}, {"amount": -387.15, "arrival_s": 4708, "event_s": 4681, "window": "W2"}, {"amount": 388.31, "arrival_s": 7840, "event_s": 7771, "window": "W3"}, {"amount": 74.44, "arrival_s": 11681, "event_s": 9212, "window": "W3"}, {"amount": -125.28, "arrival_s": 10698, "event_s": 10604, "window": "W3"}, {"amount": -185.77, "arrival_s": 7945, "event_s": 7939, "window": "W3"}, {"amount": 223.36, "arrival_s": 7637, "event_s": 7520, "window": "W3"}, {"amount": 431.84, "arrival_s": 9983, "event_s": 9894, "window": "W3"}]}

Answer with one JSON object with exactly these keys:
- total_w1: a number. correct total for W1 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w2: a number. correct total for W2 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_w3: a number. correct total for W3 including late records, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- wrong_windows: a list of every option that applies (possibly empty) from ["W1", "W2", "W3"]. every window whose published total is wrong
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `total_w1` | -638.86 | ±1% or ±0.01 (wider) | -638.86 | right |
| `total_w2` | 180.86 | ±1% or ±0.01 (wider) | 180.86 | right |
| `total_w3` | 806.9 | ±1% or ±0.01 (wider) | 806.9 | right |
| `wrong_windows` | ["W1", "W3"] | exact set | ["W1", "W3"] | right |

## Question 12 (`DE-EX-05`): right

Tests: Find values a CSV or JSON round trip changes.

<details><summary>The question as asked</summary>

```text
These fields are written to CSV as text and read back by a reader that turns blank cells into missing, integers and decimals into numbers, and timestamps into local times with any UTC offset dropped. A field counts as changed if the value read back, written as text, differs from what was written (blank to missing is not a change).

Data (JSON):
{"format": "csv", "record": {"account": "0098612", "cusip": "02005621X", "filled_at": "2026-09-14T13:30:00-05:00", "note": "", "price": "224.87", "qty": "895"}}

Answer with one JSON object with exactly these keys:
- changed_fields: a list of every option that applies (possibly empty) from ["cusip", "account", "price", "filled_at", "note", "qty"]. every field whose value does not survive the round trip
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `changed_fields` | ["account", "filled_at"] | exact set | ["account", "filled_at"] | right |

## Question 13 (`DE-EX-01`): right

Tests: Find the join that changes the totals.

<details><summary>The question as asked</summary>

```text
Daily P/L is computed by joining positions to per-share marks on ticker and summing qty x pnl_per_share. Positions has one row per ticker; marks is supposed to. The joined rows are shown.

Data (JSON):
{"joined": [{"pnl": -340.8, "ticker": "JK5"}, {"pnl": 496.0, "ticker": "LM6"}, {"pnl": -75.2, "ticker": "GH4"}, {"pnl": -371.0, "ticker": "EF3"}, {"pnl": -310.8, "ticker": "EF3"}, {"pnl": -162.0, "ticker": "AB1"}], "marks": [{"pnl_per_share": -2.84, "ticker": "JK5"}, {"pnl_per_share": -2.65, "ticker": "EF3"}, {"pnl_per_share": -1.88, "ticker": "GH4"}, {"pnl_per_share": -2.22, "ticker": "EF3"}, {"pnl_per_share": -1.62, "ticker": "AB1"}, {"pnl_per_share": 2.48, "ticker": "LM6"}], "positions": [{"qty": 120, "ticker": "JK5"}, {"qty": 200, "ticker": "LM6"}, {"qty": 40, "ticker": "GH4"}, {"qty": 140, "ticker": "EF3"}, {"qty": 100, "ticker": "AB1"}]}

Answer with one JSON object with exactly these keys:
- duplicated_ticker: exactly one of ["JK5", "LM6", "GH4", "EF3", "AB1"]. the ticker the join duplicated
- reported_total: a number. the P/L total over all joined rows, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
- total_first_mark: a number. the total counting only the first joined row per ticker, in dollars (Graded right within 1% of the answer or 0.01, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `duplicated_ticker` | "EF3" | exact | "EF3" | right |
| `reported_total` | -763.8 | ±1% or ±0.01 (wider) | -763.8 | right |
| `total_first_mark` | -453 | ±1% or ±0.01 (wider) | -453 | right |

## Question 14 (`DE-EX-02`): right

Tests: Spot the stale cache hit.

<details><summary>The question as asked</summary>

```text
A price cache serves one value per minute for a liquid stock whose source price changes every minute. Find where the cache kept serving the same value. Index the minutes from 0.

Data (JSON):
{"served_prices": [90.82, 90.94, 91.2, 91.38, 91.22, 91.09, 90.66, 91.0, 91.43, 91.76, 91.73, 91.52, 91.05, 90.85, 90.5, 90.37, 90.22, 90.16, 90.25, 89.97, 89.97, 89.97, 89.97, 89.97, 89.97, 90.23, 90.42, 90.44, 90.63, 90.72, 90.74, 90.66]}

Answer with one JSON object with exactly these keys:
- stale_start: a number. index of the first minute of the repeated run (Graded right within 1% of the answer or 0.5, whichever is wider.)
- stale_length: a number. number of consecutive minutes showing the same value (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stale_start` | 19 | ±1% or ±0.5 (wider) | 19 | right |
| `stale_length` | 6 | ±1% or ±0.5 (wider) | 6 | right |

## Question 15 (`DE-EX-04`): right

Tests: Trace a number to its source.

<details><summary>The question as asked</summary>

```text
This lineage store records, for each derived table, the tables it was built from. Raw feeds have no parents. One derived table used by the score has no lineage record.

Data (JSON):
{"lineage_records": {"clean_prices": ["quotes", "rates"], "event_flags": ["news"], "score": ["clean_prices", "iv_table", "event_flags"]}, "raw_feeds": ["chains", "news", "rates", "quotes"], "score_built_from": ["clean_prices", "iv_table", "event_flags"]}

Answer with one JSON object with exactly these keys:
- missing_record: exactly one of ["clean_prices", "iv_table", "event_flags"]. the derived table with no lineage record
- traceable_raw_inputs: a list of every option that applies (possibly empty) from ["chains", "news", "rates", "quotes"]. every raw feed the score can be traced to through the recorded links
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `missing_record` | "iv_table" | exact | "iv_table" | right |
| `traceable_raw_inputs` | ["news", "quotes", "rates"] | exact set | ["news", "rates", "quotes"] | right |
