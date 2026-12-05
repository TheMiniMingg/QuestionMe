# Machine learning and data science (`ml_data_science`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:52 UTC, exam version `c2924f3b49e72e45`, run `exm_01a24567eb0ce13830d634725e7672a2`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `ML-EX-01` | Find the leaky split. | 3 of 3 |
| `ML-EX-02` | Compare shuffled and time-ordered cross-validation. | 3 of 3 |
| `ML-EX-03` | Read a calibration table for a classifier. | 3 of 3 |
| `ML-EX-04` | Judge a rare-event classifier. | 3 of 3 |
| `ML-EX-05` | Find the feature that uses later data. | 3 of 3 |

## Question 1 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 347 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 7, "mean_score": 0.0564, "positives": 0}, {"bin": "[0.1, 0.2)", "count": 24, "mean_score": 0.1573, "positives": 0}, {"bin": "[0.2, 0.3)", "count": 49, "mean_score": 0.2462, "positives": 2}, {"bin": "[0.3, 0.4)", "count": 40, "mean_score": 0.3489, "positives": 8}, {"bin": "[0.4, 0.5)", "count": 45, "mean_score": 0.4424, "positives": 21}, {"bin": "[0.5, 0.6)", "count": 58, "mean_score": 0.5474, "positives": 40}, {"bin": "[0.6, 0.7)", "count": 48, "mean_score": 0.6499, "positives": 41}, {"bin": "[0.7, 0.8)", "count": 39, "mean_score": 0.7453, "positives": 33}, {"bin": "[0.8, 0.9)", "count": 26, "mean_score": 0.851, "positives": 25}, {"bin": "[0.9, 1.0]", "count": 11, "mean_score": 0.938, "positives": 11}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.134934 | ±1% or ±0.003 (wider) | 0.1349 | right |
| `direction` | "underconfident" | exact | "underconfident" | right |

## Question 2 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 561, "publication_lag_minutes": 536}, "close_price": {"period_ends_minutes_before_decision": 118, "publication_lag_minutes": 2}, "news_sentiment": {"period_ends_minutes_before_decision": 1, "publication_lag_minutes": 19}, "options_volume": {"period_ends_minutes_before_decision": 109, "publication_lag_minutes": 18}, "short_interest": {"period_ends_minutes_before_decision": 1298, "publication_lag_minutes": 1264}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "news_sentiment" | exact | "news_sentiment" | right |
| `max_lead_seconds` | 1080 | ±1% or ±1 (wider) | 1080 | right |

## Question 3 (`ML-EX-01`): right

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..244. Each row's label covers that row and the next 9 rows, so two rows' labels overlap when the rows are 9 or fewer apart. After purging, the team also wants an embargo: no training row in the 9 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [121, 171], "train_row_ranges": [[0, 111], [190, 244]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 9 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 9 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo: more than 9 and at most 18 rows after the last test row (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | true | exact | true | right |
| `label_leaks` | 0 | ±1% or ±0.5 (wider) | 0 | right |
| `embargo_violations` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 4 (`ML-EX-02`): right

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 235 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 368.7231, "sst": 723.5468, "test_rows": 47}, {"sse": 254.6, "sst": 424.6834, "test_rows": 47}, {"sse": 218.0609, "sst": 364.1617, "test_rows": 47}, {"sse": 343.3334, "sst": 816.8748, "test_rows": 47}, {"sse": 267.7279, "sst": 457.9674, "test_rows": 47}], "walk_forward": [{"sse": 192.6873, "sst": 76.4125, "test_days": "47-93", "test_rows": 47, "train_days": "0-46"}, {"sse": 284.6021, "sst": 237.1969, "test_days": "94-140", "test_rows": 47, "train_days": "0-93"}, {"sse": 1047.3188, "sst": 459.4177, "test_days": "141-187", "test_rows": 47, "train_days": "0-140"}, {"sse": 278.053, "sst": 408.1634, "test_days": "188-234", "test_rows": 47, "train_days": "0-187"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.457437 | ±1% or ±0.01 (wider) | 0.4574 | right |
| `walk_forward_score` | -0.670606 | ±1% or ±0.01 (wider) | -0.6706 | right |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 5 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 58.9% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 81, "flagged_no_move": 1470, "missed_moves": 121, "quiet_days_not_flagged": 2197}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.0522099 | ±1% or ±0.002 (wider) | 0.05221 | right |
| `precision` | 0.0522244 | ±1% or ±0.005 (wider) | 0.05222 | right |
| `beats_base_rate` | false | exact | false | right |

## Question 6 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 319 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 10, "mean_score": 0.0747, "positives": 2}, {"bin": "[0.1, 0.2)", "count": 21, "mean_score": 0.1483, "positives": 7}, {"bin": "[0.2, 0.3)", "count": 40, "mean_score": 0.2481, "positives": 18}, {"bin": "[0.3, 0.4)", "count": 45, "mean_score": 0.3558, "positives": 23}, {"bin": "[0.4, 0.5)", "count": 44, "mean_score": 0.4457, "positives": 20}, {"bin": "[0.5, 0.6)", "count": 51, "mean_score": 0.5491, "positives": 30}, {"bin": "[0.6, 0.7)", "count": 44, "mean_score": 0.6472, "positives": 26}, {"bin": "[0.7, 0.8)", "count": 25, "mean_score": 0.7498, "positives": 13}, {"bin": "[0.8, 0.9)", "count": 25, "mean_score": 0.8572, "positives": 14}, {"bin": "[0.9, 1.0]", "count": 14, "mean_score": 0.9355, "positives": 13}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.120185 | ±1% or ±0.003 (wider) | 0.1202 | right |
| `direction` | "overconfident" | exact | "overconfident" | right |

## Question 7 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 379, "publication_lag_minutes": 325}, "close_price": {"period_ends_minutes_before_decision": 81, "publication_lag_minutes": 1}, "news_sentiment": {"period_ends_minutes_before_decision": 3, "publication_lag_minutes": 11}, "options_volume": {"period_ends_minutes_before_decision": 55, "publication_lag_minutes": 27}, "short_interest": {"period_ends_minutes_before_decision": 1358, "publication_lag_minutes": 1274}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "news_sentiment" | exact | "news_sentiment" | right |
| `max_lead_seconds` | 480 | ±1% or ±1 (wider) | 480 | right |

## Question 8 (`ML-EX-01`): right

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..185. Each row's label covers that row and the next 6 rows, so two rows' labels overlap when the rows are 6 or fewer apart. After purging, the team also wants an embargo: no training row in the 6 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [87, 110], "train_row_ranges": [[0, 80], [111, 185]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 6 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 6 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo: more than 6 and at most 12 rows after the last test row (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | false | exact | false | right |
| `label_leaks` | 6 | ±1% or ±0.5 (wider) | 6 | right |
| `embargo_violations` | 6 | ±1% or ±0.5 (wider) | 6 | right |

## Question 9 (`ML-EX-02`): right

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 292 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 479.2781, "sst": 1503.7699, "test_rows": 58}, {"sse": 429.4949, "sst": 1265.2953, "test_rows": 58}, {"sse": 306.1345, "sst": 1207.5312, "test_rows": 59}, {"sse": 516.9558, "sst": 1328.1602, "test_rows": 58}, {"sse": 424.0493, "sst": 1015.3937, "test_rows": 59}], "walk_forward": [{"sse": 571.1088, "sst": 1139.417, "test_days": "58-115", "test_rows": 58, "train_days": "0-57"}, {"sse": 472.2113, "sst": 236.6122, "test_days": "116-174", "test_rows": 59, "train_days": "0-115"}, {"sse": 325.9575, "sst": 516.2847, "test_days": "175-232", "test_rows": 58, "train_days": "0-174"}, {"sse": 619.5299, "sst": 140.4719, "test_days": "233-291", "test_rows": 59, "train_days": "0-232"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.65635 | ±1% or ±0.01 (wider) | 0.6564 | right |
| `walk_forward_score` | -0.895929 | ±1% or ±0.01 (wider) | -0.8959 | right |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 10 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 87.0% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 100, "flagged_no_move": 358, "missed_moves": 86, "quiet_days_not_flagged": 2865}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.0545615 | ±1% or ±0.002 (wider) | 0.05456 | right |
| `precision` | 0.218341 | ±1% or ±0.005 (wider) | 0.21834 | right |
| `beats_base_rate` | true | exact | true | right |

## Question 11 (`ML-EX-03`): right

Tests: Read a calibration table for a classifier.

<details><summary>The question as asked</summary>

```text
A classifier's scores are about to be used as probabilities for sizing. Its 432 held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. The table gives each bin's count, mean score and number of positive outcomes. Judge the direction on the high-score half (the bins from 0.5 up).

Data (JSON):
{"calibration_table": [{"bin": "[0.0, 0.1)", "count": 8, "mean_score": 0.0708, "positives": 0}, {"bin": "[0.1, 0.2)", "count": 32, "mean_score": 0.1513, "positives": 2}, {"bin": "[0.2, 0.3)", "count": 44, "mean_score": 0.2493, "positives": 8}, {"bin": "[0.3, 0.4)", "count": 62, "mean_score": 0.3526, "positives": 14}, {"bin": "[0.4, 0.5)", "count": 63, "mean_score": 0.454, "positives": 31}, {"bin": "[0.5, 0.6)", "count": 66, "mean_score": 0.5436, "positives": 44}, {"bin": "[0.6, 0.7)", "count": 65, "mean_score": 0.6534, "positives": 56}, {"bin": "[0.7, 0.8)", "count": 48, "mean_score": 0.7498, "positives": 42}, {"bin": "[0.8, 0.9)", "count": 31, "mean_score": 0.8463, "positives": 28}, {"bin": "[0.9, 1.0]", "count": 13, "mean_score": 0.9336, "positives": 13}]}

Answer with one JSON object with exactly these keys:
- calibration_error: a number. expected calibration error (count-weighted mean of |mean score - observed rate| over the bins), as a decimal (Graded right within 1% of the answer or 0.003, whichever is wider.)
- direction: exactly one of ["overconfident", "underconfident"]. whether high scores overstate or understate the observed rate
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `calibration_error` | 0.108616 | ±1% or ±0.003 (wider) | 0.1086 | right |
| `direction` | "underconfident" | exact | "underconfident" | right |

## Question 12 (`ML-EX-05`): right

Tests: Find the feature that uses later data.

<details><summary>The question as asked</summary>

```text
A model decides at the same time each day. For each input, the data covers a period that ends some minutes before the decision and is published a fixed number of minutes after its period ends.

Data (JSON):
{"decision_days": 5, "inputs": {"analyst_revisions": {"period_ends_minutes_before_decision": 572, "publication_lag_minutes": 550}, "close_price": {"period_ends_minutes_before_decision": 89, "publication_lag_minutes": 5}, "news_sentiment": {"period_ends_minutes_before_decision": 122, "publication_lag_minutes": 6}, "options_volume": {"period_ends_minutes_before_decision": 152, "publication_lag_minutes": 49}, "short_interest": {"period_ends_minutes_before_decision": 1, "publication_lag_minutes": 934}}}

Answer with one JSON object with exactly these keys:
- leaking_input: exactly one of ["close_price", "options_volume", "analyst_revisions", "short_interest", "news_sentiment"]. the input that is not yet published when the decision is made
- max_lead_seconds: a number. how many seconds before its publication the input is used, at most (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `leaking_input` | "short_interest" | exact | "short_interest" | right |
| `max_lead_seconds` | 55980 | ±1% or ±1 (wider) | 55980 | right |

## Question 13 (`ML-EX-01`): right

Tests: Find the leaky split.

<details><summary>The question as asked</summary>

```text
Rows are daily observations 0..201. Each row's label covers that row and the next 6 rows, so two rows' labels overlap when the rows are 6 or fewer apart. After purging, the team also wants an embargo: no training row in the 6 rows that follow the purged zone after the test block.

Data (JSON):
{"test_rows": [77, 106], "train_row_ranges": [[0, 76], [107, 201]]}

Answer with one JSON object with exactly these keys:
- clean: true or false. true if no training row is within 6 rows of a test row and the embargo holds
- label_leaks: a number. training rows within 6 rows of a test row, on either side of the test block (Graded right within 1% of the answer or 0.5, whichever is wider.)
- embargo_violations: a number. training rows inside the embargo: more than 6 and at most 12 rows after the last test row (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `clean` | false | exact | false | right |
| `label_leaks` | 12 | ±1% or ±0.5 (wider) | 12 | right |
| `embargo_violations` | 6 | ±1% or ±0.5 (wider) | 6 | right |

## Question 14 (`ML-EX-02`): right

Tests: Compare shuffled and time-ordered cross-validation.

<details><summary>The question as asked</summary>

```text
A linear model (intercept and one signal) predicts y on a daily series of 226 days, scored out of sample twice. Shuffled 5-fold: the days are put in random order and split into 5 folds; each fold is predicted by a fit on the other four. Walk-forward: the days, in time order, are cut into 5 consecutive blocks of (nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days before it (block 1 is only trained on). For every scored fold the data gives its size, the sum of squared prediction errors (SSE) and the total sum of squares around that fold's own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the average of its folds' R-squared weighted by fold size.

Data (JSON):
{"shuffled_kfold": [{"sse": 188.5942, "sst": 344.7118, "test_rows": 45}, {"sse": 158.6827, "sst": 331.0609, "test_rows": 45}, {"sse": 150.4029, "sst": 284.4844, "test_rows": 45}, {"sse": 216.9641, "sst": 378.4193, "test_rows": 45}, {"sse": 216.3894, "sst": 392.2413, "test_rows": 46}], "walk_forward": [{"sse": 128.6546, "sst": 215.5803, "test_days": "45-89", "test_rows": 45, "train_days": "0-44"}, {"sse": 168.9365, "sst": 340.7496, "test_days": "90-134", "test_rows": 45, "train_days": "0-89"}, {"sse": 352.2737, "sst": 376.3436, "test_days": "135-179", "test_rows": 45, "train_days": "0-134"}, {"sse": 223.3171, "sst": 134.4783, "test_days": "180-225", "test_rows": 46, "train_days": "0-179"}]}

Answer with one JSON object with exactly these keys:
- kfold_score: a number. out-of-sample R-squared with shuffled 5-fold (Graded right within 1% of the answer or 0.01, whichever is wider.)
- walk_forward_score: a number. out-of-sample R-squared walk-forward (Graded right within 1% of the answer or 0.01, whichever is wider.)
- optimistic_scheme: exactly one of ["shuffled_kfold", "walk_forward"]. the score that overstates how the model would do trading forward
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `kfold_score` | 0.463906 | ±1% or ±0.01 (wider) | 0.4639 | right |
| `walk_forward_score` | 0.0736152 | ±1% or ±0.01 (wider) | 0.0736 | right |
| `optimistic_scheme` | "shuffled_kfold" | exact | "shuffled_kfold" | right |

## Question 15 (`ML-EX-04`): right

Tests: Judge a rare-event classifier.

<details><summary>The question as asked</summary>

```text
A model flags days before a large move. Its confusion matrix on held-out days is shown. The team reports 73.6% accuracy. 'Flagged' is the condition and 'large move' is the outcome.

Data (JSON):
{"flagged_and_moved": 45, "flagged_no_move": 753, "missed_moves": 147, "quiet_days_not_flagged": 2460}

Answer with one JSON object with exactly these keys:
- base_rate: a number. share of days with a large move, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- precision: a number. share of flagged days that had a large move, as a decimal (Graded right within 1% of the answer or 0.005, whichever is wider.)
- beats_base_rate: true or false. true if flagged days move more often than unflagged days (lower end of the 95% normal-approximation interval for the difference above 0)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `base_rate` | 0.0563877 | ±1% or ±0.002 (wider) | 0.0564 | right |
| `precision` | 0.056391 | ±1% or ±0.005 (wider) | 0.0564 | right |
| `beats_base_rate` | false | exact | false | right |
