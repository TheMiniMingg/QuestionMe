# Machine learning and data science (`ml_data_science`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:53 UTC, exam version `c2924f3b49e72e45`, run `exm_01a245682eabae3aed236b2d754aa33f`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `ML-EX-01` | Find the leaky split. | 3 of 3 |
| `ML-EX-02` | Compare shuffled and time-ordered cross-validation. | 3 of 3 |
| `ML-EX-03` | Read a calibration table for a classifier. | 3 of 3 |
| `ML-EX-04` | Judge a rare-event classifier. | 3 of 3 |
| `ML-EX-05` | Find the feature that uses later data. | 3 of 3 |

## Question 1 (`ML-EX-02`): right

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 217 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 245.3132, "sst": 365.4629, "test_rows": 43}, {"sse": 164.696, "sst": 304.8417, "test_rows": 43}, {"sse": 230.0134, "sst": 505.3729, "test_rows": 44}, {"sse": 299.5551, "sst": 577.9538, "test_rows": 43}, {"sse": 195.2848, "sst": 225.0684, "test_rows": 44}], "walk_forward": [{"sse": 175.8736, "sst": 99.5295, "test_days": "43-85", "test_rows": 43, "train_days": "0-42"}, {"sse": 363.7262, "sst": 206.516, "test_days": "86-129", "test_rows": 44, "train_days": "0-85"}, {"sse": 299.3773, "sst": 203.8846, "test_days": "130-172", "test_rows": 43, "train_days": "0-129"}, {"sse": 463.0305, "sst": 288.3678, "test_days": "173-216", "test_rows": 44, "train_days": "0-172"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.389008 | ±1% or ±0.01 (wider) | 0.389 | right |
| `walk_forward_score` | -0.650968 | ±1% or ±0.01 (wider) | -0.651 | right |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 2 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 491 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 17, "mean_score": 0.0683, "positives": 5}, {"bin": "[0.1, 0.2)", "count": 31, "mean_score": 0.1563, "positives": 6}, {"bin": "[0.2, 0.3)", "count": 49, "mean_score": 0.246, "positives": 18}, {"bin": "[0.3, 0.4)", "count": 67, "mean_score": 0.3564, "positives": 22}, {"bin": "[0.4, 0.5)", "count": 77, "mean_score": 0.4529, "positives": 37}, {"bin": "[0.5, 0.6)", "count": 68, "mean_score": 0.5488, "positives": 34}, {"bin": "[0.6, 0.7)", "count": 60, "mean_score": 0.646, "positives": 26}, {"bin": "[0.7, 0.8)", "count": 62, "mean_score": 0.7403, "positives": 39}, {"bin": "[0.8, 0.9)", "count": 48, "mean_score": 0.8436, "positives": 30}, {"bin": "[0.9, 1.0]", "count": 12, "mean_score": 0.9372, "positives": 8}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.105232 | ±1% or ±0.003 (wider) | 0.1052 | right |
| `direction` | "overconfident" | exact | "overconfident" | right |

## Question 3 (`ML-EX-01`): right

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..206. Each row's label covers that row and the next 3 rows, so two rows' labels overlap when the rows are 3 or fewer apart. After purging, the team also wants an embargo: no training row in the 3 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [69, 107], "train_row_ranges": [[0, 65], [114, 206]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 3 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 3 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo: more than 3 and at most 6 rows after the last test row (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | true | exact | true | right |
| `label_leaks` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `embargo_violations` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 4 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 42.8% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 45, "flagged_no_move": 1332, "missed_moves": 33, "quiet_days_not_flagged": 977}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.032677 | ±1% or ±0.002 (wider) | 0.03268 | right |
| `precision` | 0.0326797 | ±1% or ±0.005 (wider) | 0.03268 | right |
| `beats_base_rate` | false | exact | false | right |

## Question 5 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 260, "publication_lag_minutes": 229}, "close_price": {"period_ends_minutes_before_decision": 116, "publication_lag_minutes": 5}, "news_sentiment": {"period_ends_minutes_before_decision": 69, "publication_lag_minutes": 8}, "options_volume": {"period_ends_minutes_before_decision": 87, "publication_lag_minutes": 18}, "short_interest": {"period_ends_minutes_before_decision": 402, "publication_lag_minutes": 613}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "short_interest" | exact | "short_interest" | right |
| `max_lead_seconds` | 12660 | ±1% or ±1 (wider) | 12660 | right |

## Question 6 (`ML-EX-02`): right

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 209 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 239.8331, "sst": 945.9911, "test_rows": 41}, {"sse": 308.4194, "sst": 959.3093, "test_rows": 42}, {"sse": 286.2914, "sst": 1096.0565, "test_rows": 42}, {"sse": 248.9578, "sst": 966.7835, "test_rows": 42}, {"sse": 252.8228, "sst": 943.9009, "test_rows": 42}], "walk_forward": [{"sse": 935.5013, "sst": 132.2465, "test_days": "41-82", "test_rows": 42, "train_days": "0-40"}, {"sse": 313.6534, "sst": 989.5151, "test_days": "83-124", "test_rows": 42, "train_days": "0-82"}, {"sse": 259.1267, "sst": 147.6802, "test_days": "125-166", "test_rows": 42, "train_days": "0-124"}, {"sse": 261.5647, "sst": 290.6425, "test_days": "167-208", "test_rows": 42, "train_days": "0-166"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.727592 | ±1% or ±0.01 (wider) | 0.7276 | right |
| `walk_forward_score` | -1.51137 | ±1% or ±0.01 (wider) | -1.5114 | right |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 7 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 412 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 10, "mean_score": 0.0696, "positives": 1}, {"bin": "[0.1, 0.2)", "count": 32, "mean_score": 0.1509, "positives": 10}, {"bin": "[0.2, 0.3)", "count": 41, "mean_score": 0.2565, "positives": 13}, {"bin": "[0.3, 0.4)", "count": 53, "mean_score": 0.3518, "positives": 21}, {"bin": "[0.4, 0.5)", "count": 58, "mean_score": 0.4455, "positives": 23}, {"bin": "[0.5, 0.6)", "count": 65, "mean_score": 0.5554, "positives": 35}, {"bin": "[0.6, 0.7)", "count": 49, "mean_score": 0.6559, "positives": 31}, {"bin": "[0.7, 0.8)", "count": 55, "mean_score": 0.7515, "positives": 33}, {"bin": "[0.8, 0.9)", "count": 41, "mean_score": 0.8492, "positives": 27}, {"bin": "[0.9, 1.0]", "count": 8, "mean_score": 0.9276, "positives": 3}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.0872888 | ±1% or ±0.003 (wider) | 0.0873 | right |
| `direction` | "overconfident" | exact | "overconfident" | right |

## Question 8 (`ML-EX-01`): right

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..195. Each row's label covers that row and the next 9 rows, so two rows' labels overlap when the rows are 9 or fewer apart. After purging, the team also wants an embargo: no training row in the 9 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [57, 93], "train_row_ranges": [[0, 47], [94, 195]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 9 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 9 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo: more than 9 and at most 18 rows after the last test row (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | false | exact | false | right |
| `label_leaks` | 9 | ±1% or ±0.5 (wider) | 9 | right |
| `embargo_violations` | 9 | ±1% or ±0.5 (wider) | 9 | right |

## Question 9 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 95.3% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 34, "flagged_no_move": 126, "missed_moves": 85, "quiet_days_not_flagged": 4248}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.0264856 | ±1% or ±0.002 (wider) | 0.0265 | right |
| `precision` | 0.2125 | ±1% or ±0.005 (wider) | 0.2125 | right |
| `beats_base_rate` | true | exact | true | right |

## Question 10 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 106, "publication_lag_minutes": 275}, "close_price": {"period_ends_minutes_before_decision": 88, "publication_lag_minutes": 5}, "news_sentiment": {"period_ends_minutes_before_decision": 49, "publication_lag_minutes": 15}, "options_volume": {"period_ends_minutes_before_decision": 145, "publication_lag_minutes": 56}, "short_interest": {"period_ends_minutes_before_decision": 1037, "publication_lag_minutes": 1027}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "analyst_revisions" | exact | "analyst_revisions" | right |
| `max_lead_seconds` | 10140 | ±1% or ±1 (wider) | 10140 | right |

## Question 11 (`ML-EX-02`): right

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 303 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 360.7934, "sst": 531.3745, "test_rows": 60}, {"sse": 278.9468, "sst": 462.9782, "test_rows": 61}, {"sse": 238.1407, "sst": 371.9706, "test_rows": 60}, {"sse": 314.797, "sst": 548.9705, "test_rows": 61}, {"sse": 197.8593, "sst": 391.2508, "test_rows": 61}], "walk_forward": [{"sse": 1420.9611, "sst": 202.0635, "test_days": "60-120", "test_rows": 61, "train_days": "0-59"}, {"sse": 360.9108, "sst": 145.2132, "test_days": "121-180", "test_rows": 60, "train_days": "0-120"}, {"sse": 162.3362, "sst": 220.7286, "test_days": "181-241", "test_rows": 61, "train_days": "0-180"}, {"sse": 273.3885, "sst": 280.8195, "test_days": "242-302", "test_rows": 61, "train_days": "0-241"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.400224 | ±1% or ±0.01 (wider) | 0.4002 | right |
| `walk_forward_score` | -1.80798 | ±1% or ±0.01 (wider) | -1.808 | right |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 12 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 340 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 15, "mean_score": 0.0616, "positives": 0}, {"bin": "[0.1, 0.2)", "count": 26, "mean_score": 0.1523, "positives": 0}, {"bin": "[0.2, 0.3)", "count": 26, "mean_score": 0.252, "positives": 3}, {"bin": "[0.3, 0.4)", "count": 47, "mean_score": 0.3517, "positives": 8}, {"bin": "[0.4, 0.5)", "count": 47, "mean_score": 0.4455, "positives": 13}, {"bin": "[0.5, 0.6)", "count": 57, "mean_score": 0.5482, "positives": 37}, {"bin": "[0.6, 0.7)", "count": 55, "mean_score": 0.6473, "positives": 45}, {"bin": "[0.7, 0.8)", "count": 34, "mean_score": 0.7443, "positives": 31}, {"bin": "[0.8, 0.9)", "count": 25, "mean_score": 0.8562, "positives": 25}, {"bin": "[0.9, 1.0]", "count": 8, "mean_score": 0.9591, "positives": 8}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.146094 | ±1% or ±0.003 (wider) | 0.1461 | right |
| `direction` | "underconfident" | exact | "underconfident" | right |

## Question 13 (`ML-EX-01`): right

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..230. Each row's label covers that row and the next 10 rows, so two rows' labels overlap when the rows are 10 or fewer apart. After purging, the team also wants an embargo: no training row in the 10 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [110, 139], "train_row_ranges": [[0, 99], [140, 230]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 10 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 10 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo: more than 10 and at most 20 rows after the last test row (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | false | exact | false | right |
| `label_leaks` | 10 | ±1% or ±0.5 (wider) | 10 | right |
| `embargo_violations` | 10 | ±1% or ±0.5 (wider) | 10 | right |

## Question 14 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 74.5% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 37, "flagged_no_move": 720, "missed_moves": 125, "quiet_days_not_flagged": 2433}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.0488688 | ±1% or ±0.002 (wider) | 0.0489 | right |
| `precision` | 0.0488771 | ±1% or ±0.005 (wider) | 0.0489 | right |
| `beats_base_rate` | false | exact | false | right |

## Question 15 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 555, "publication_lag_minutes": 452}, "close_price": {"period_ends_minutes_before_decision": 116, "publication_lag_minutes": 0}, "news_sentiment": {"period_ends_minutes_before_decision": 105, "publication_lag_minutes": 2}, "options_volume": {"period_ends_minutes_before_decision": 91, "publication_lag_minutes": 48}, "short_interest": {"period_ends_minutes_before_decision": 190, "publication_lag_minutes": 1881}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "short_interest" | exact | "short_interest" | right |
| `max_lead_seconds` | 101460 | ±1% or ±1 (wider) | 101460 | right |
