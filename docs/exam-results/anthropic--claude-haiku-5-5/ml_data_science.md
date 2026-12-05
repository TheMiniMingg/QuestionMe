# Machine learning and data science (`ml_data_science`): 13 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:13 UTC, exam version `c2924f3b49e72e45`, run `exm_01a24543f5cc531e112a836cae125f29`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `ML-EX-01` | Find the leaky split. | 2 of 3 |
| `ML-EX-02` | Compare shuffled and time-ordered cross-validation. | 2 of 3 |
| `ML-EX-03` | Read a calibration table for a classifier. | 3 of 3 |
| `ML-EX-04` | Judge a rare-event classifier. | 3 of 3 |
| `ML-EX-05` | Find the feature that uses later data. | 3 of 3 |

## Question 1 (`ML-EX-01`): wrong

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..264. Each row's label covers that row and the next 10 rows, so two rows' labels overlap when the rows are 10 or fewer apart. After purging, the team also wants an embargo: no training row in the 0 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [97, 162], "train_row_ranges": [[0, 86], [163, 264]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 10 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 10 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo (here 0 rows long) (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | false | exact | false | right |
| `label_leaks` | 10 | ±1% or ±0.5 (wider) | 11 | wrong |
| `embargo_violations` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 2 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 312 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 9, "mean_score": 0.0671, "positives": 0}, {"bin": "[0.1, 0.2)", "count": 23, "mean_score": 0.1525, "positives": 0}, {"bin": "[0.2, 0.3)", "count": 40, "mean_score": 0.256, "positives": 2}, {"bin": "[0.3, 0.4)", "count": 39, "mean_score": 0.3507, "positives": 4}, {"bin": "[0.4, 0.5)", "count": 49, "mean_score": 0.4487, "positives": 19}, {"bin": "[0.5, 0.6)", "count": 34, "mean_score": 0.5456, "positives": 18}, {"bin": "[0.6, 0.7)", "count": 46, "mean_score": 0.6455, "positives": 32}, {"bin": "[0.7, 0.8)", "count": 38, "mean_score": 0.7423, "positives": 35}, {"bin": "[0.8, 0.9)", "count": 27, "mean_score": 0.8442, "positives": 27}, {"bin": "[0.9, 1.0]", "count": 7, "mean_score": 0.9476, "positives": 7}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.125756 | ±1% or ±0.003 (wider) | 0.1258 | right |
| `direction` | "underconfident" | exact | "underconfident" | right |

## Question 3 (`ML-EX-02`): right

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 262 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 269.7578, "sst": 636.2562, "test_rows": 52}, {"sse": 262.0003, "sst": 634.1834, "test_rows": 52}, {"sse": 332.4317, "sst": 626.9098, "test_rows": 53}, {"sse": 360.8097, "sst": 635.5255, "test_rows": 52}, {"sse": 424.6082, "sst": 625.0252, "test_rows": 53}], "walk_forward": [{"sse": 586.2406, "sst": 448.1173, "test_days": "52-103", "test_rows": 52, "train_days": "0-51"}, {"sse": 883.3562, "sst": 91.8575, "test_days": "104-156", "test_rows": 53, "train_days": "0-103"}, {"sse": 385.758, "sst": 205.9102, "test_days": "157-208", "test_rows": 52, "train_days": "0-156"}, {"sse": 280.7296, "sst": 307.5722, "test_days": "209-261", "test_rows": 53, "train_days": "0-208"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.476483 | ±1% or ±0.01 (wider) | 0.4765 | right |
| `walk_forward_score` | -2.44524 | ±1% or ±0.01 (wider) | -2.4457 | right |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 4 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 407, "publication_lag_minutes": 413}, "close_price": {"period_ends_minutes_before_decision": 34, "publication_lag_minutes": 1}, "news_sentiment": {"period_ends_minutes_before_decision": 107, "publication_lag_minutes": 1}, "options_volume": {"period_ends_minutes_before_decision": 24, "publication_lag_minutes": 17}, "short_interest": {"period_ends_minutes_before_decision": 1293, "publication_lag_minutes": 1209}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "analyst_revisions" | exact | "analyst_revisions" | right |
| `max_lead_seconds` | 360 | ±1% or ±1 (wider) | 360 | right |

## Question 5 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 92.9% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 47, "flagged_no_move": 230, "missed_moves": 31, "quiet_days_not_flagged": 3369}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.0212129 | ±1% or ±0.002 (wider) | 0.0212 | right |
| `precision` | 0.169675 | ±1% or ±0.005 (wider) | 0.1697 | right |
| `beats_base_rate` | true | exact | true | right |

## Question 6 (`ML-EX-01`): right

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..163. Each row's label covers that row and the next 10 rows, so two rows' labels overlap when the rows are 10 or fewer apart. After purging, the team also wants an embargo: no training row in the 0 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [49, 88], "train_row_ranges": [[0, 38], [89, 163]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 10 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 10 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo (here 0 rows long) (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | false | exact | false | right |
| `label_leaks` | 10 | ±1% or ±0.5 (wider) | 10 | right |
| `embargo_violations` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 7 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 371 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 9, "mean_score": 0.0713, "positives": 4}, {"bin": "[0.1, 0.2)", "count": 20, "mean_score": 0.1438, "positives": 7}, {"bin": "[0.2, 0.3)", "count": 42, "mean_score": 0.2547, "positives": 16}, {"bin": "[0.3, 0.4)", "count": 49, "mean_score": 0.3556, "positives": 22}, {"bin": "[0.4, 0.5)", "count": 50, "mean_score": 0.4414, "positives": 25}, {"bin": "[0.5, 0.6)", "count": 61, "mean_score": 0.5469, "positives": 34}, {"bin": "[0.6, 0.7)", "count": 49, "mean_score": 0.6575, "positives": 31}, {"bin": "[0.7, 0.8)", "count": 47, "mean_score": 0.7475, "positives": 29}, {"bin": "[0.8, 0.9)", "count": 34, "mean_score": 0.8463, "positives": 21}, {"bin": "[0.9, 1.0]", "count": 10, "mean_score": 0.935, "positives": 9}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.0981105 | ±1% or ±0.003 (wider) | 0.0981 | right |
| `direction` | "overconfident" | exact | "overconfident" | right |

## Question 8 (`ML-EX-02`): right

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 220 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 222.0639, "sst": 375.2528, "test_rows": 44}, {"sse": 234.6768, "sst": 385.9746, "test_rows": 44}, {"sse": 240.6967, "sst": 411.2594, "test_rows": 44}, {"sse": 128.693, "sst": 190.252, "test_rows": 44}, {"sse": 162.3641, "sst": 359.8169, "test_rows": 44}], "walk_forward": [{"sse": 258.791, "sst": 190.8013, "test_days": "44-87", "test_rows": 44, "train_days": "0-43"}, {"sse": 156.4476, "sst": 246.4963, "test_days": "88-131", "test_rows": 44, "train_days": "0-87"}, {"sse": 151.9544, "sst": 127.0599, "test_days": "132-175", "test_rows": 44, "train_days": "0-131"}, {"sse": 290.905, "sst": 222.7875, "test_days": "176-219", "test_rows": 44, "train_days": "0-175"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.417455 | ±1% or ±0.01 (wider) | 0.4175 | right |
| `walk_forward_score` | -0.123175 | ±1% or ±0.01 (wider) | -0.1232 | right |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 9 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 45, "publication_lag_minutes": 90}, "close_price": {"period_ends_minutes_before_decision": 82, "publication_lag_minutes": 0}, "news_sentiment": {"period_ends_minutes_before_decision": 81, "publication_lag_minutes": 6}, "options_volume": {"period_ends_minutes_before_decision": 133, "publication_lag_minutes": 29}, "short_interest": {"period_ends_minutes_before_decision": 655, "publication_lag_minutes": 626}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "analyst_revisions" | exact | "analyst_revisions" | right |
| `max_lead_seconds` | 2700 | ±1% or ±1 (wider) | 2700 | right |

## Question 10 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 38.1% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 90, "flagged_no_move": 2124, "missed_moves": 53, "quiet_days_not_flagged": 1251}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.0406481 | ±1% or ±0.002 (wider) | 0.0407 | right |
| `precision` | 0.0406504 | ±1% or ±0.005 (wider) | 0.0406 | right |
| `beats_base_rate` | false | exact | false | right |

## Question 11 (`ML-EX-01`): right

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..292. Each row's label covers that row and the next 10 rows, so two rows' labels overlap when the rows are 10 or fewer apart. After purging, the team also wants an embargo: no training row in the 0 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [94, 158], "train_row_ranges": [[0, 83], [159, 292]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 10 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 10 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo (here 0 rows long) (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | false | exact | false | right |
| `label_leaks` | 10 | ±1% or ±0.5 (wider) | 10 | right |
| `embargo_violations` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 12 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 450 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 12, "mean_score": 0.0632, "positives": 3}, {"bin": "[0.1, 0.2)", "count": 27, "mean_score": 0.1558, "positives": 7}, {"bin": "[0.2, 0.3)", "count": 42, "mean_score": 0.256, "positives": 18}, {"bin": "[0.3, 0.4)", "count": 67, "mean_score": 0.352, "positives": 30}, {"bin": "[0.4, 0.5)", "count": 69, "mean_score": 0.4514, "positives": 29}, {"bin": "[0.5, 0.6)", "count": 72, "mean_score": 0.5455, "positives": 39}, {"bin": "[0.6, 0.7)", "count": 57, "mean_score": 0.6448, "positives": 29}, {"bin": "[0.7, 0.8)", "count": 55, "mean_score": 0.749, "positives": 37}, {"bin": "[0.8, 0.9)", "count": 35, "mean_score": 0.8509, "positives": 26}, {"bin": "[0.9, 1.0]", "count": 14, "mean_score": 0.9394, "positives": 9}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.0911178 | ±1% or ±0.003 (wider) | 0.0911 | right |
| `direction` | "overconfident" | exact | "overconfident" | right |

## Question 13 (`ML-EX-02`): wrong

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 276 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 450.5988, "sst": 1173.1918, "test_rows": 55}, {"sse": 396.1207, "sst": 996.2753, "test_rows": 55}, {"sse": 403.8712, "sst": 1086.9466, "test_rows": 55}, {"sse": 280.2546, "sst": 800.3167, "test_rows": 55}, {"sse": 294.0584, "sst": 814.9425, "test_rows": 56}], "walk_forward": [{"sse": 1639.1934, "sst": 599.4183, "test_days": "55-109", "test_rows": 55, "train_days": "0-54"}, {"sse": 475.17, "sst": 270.1171, "test_days": "110-164", "test_rows": 55, "train_days": "0-109"}, {"sse": 602.9508, "sst": 194.5587, "test_days": "165-219", "test_rows": 55, "train_days": "0-164"}, {"sse": 306.6422, "sst": 334.85, "test_days": "220-275", "test_rows": 56, "train_days": "0-219"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.627192 | ±1% or ±0.01 (wider) | 0.6272 | right |
| `walk_forward_score` | -1.12167 | ±1% or ±0.01 (wider) | -0.8981 | wrong |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 14 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 63, "publication_lag_minutes": 131}, "close_price": {"period_ends_minutes_before_decision": 66, "publication_lag_minutes": 3}, "news_sentiment": {"period_ends_minutes_before_decision": 23, "publication_lag_minutes": 16}, "options_volume": {"period_ends_minutes_before_decision": 22, "publication_lag_minutes": 16}, "short_interest": {"period_ends_minutes_before_decision": 2436, "publication_lag_minutes": 2417}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "analyst_revisions" | exact | "analyst_revisions" | right |
| `max_lead_seconds` | 4080 | ±1% or ±1 (wider) | 4080 | right |

## Question 15 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 71.0% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 56, "flagged_no_move": 1138, "missed_moves": 39, "quiet_days_not_flagged": 2819}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.0234452 | ±1% or ±0.002 (wider) | 0.0234 | right |
| `precision` | 0.0469012 | ±1% or ±0.005 (wider) | 0.0469 | right |
| `beats_base_rate` | true | exact | true | right |
