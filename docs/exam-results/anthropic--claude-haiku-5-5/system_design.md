# System design and architecture (`system_design`): 14 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:06 UTC, exam version `bed6d60b8324154b`, run `exm_01a2453d9f4366346be55d8669073369`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SD-EX-01` | Find the single points of failure in a generated system diagram. | 2 of 3 |
| `SD-EX-02` | Spot an undeclared shared dependency between two engines. | 3 of 3 |
| `SD-EX-03` | Classify feedback loops as reinforcing or balancing and say whether they settle. | 3 of 3 |
| `SD-EX-04` | Find the repeat-unsafe actions in a retry path. | 3 of 3 |
| `SD-EX-05` | Decide whether clock skew can reverse an ordering. | 3 of 3 |

## Question 1 (`SD-EX-01`): right

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["quotes_feed", "filings_feed", "chain_feed", "notify_job", "score_job", "host_b", "host_c", "data_key"], "critical_outputs": ["morning_digest", "risk_alert"], "requirements": {"morning_digest": ["chain_feed + notify_job", "chain_feed", "filings_feed + score_job"], "picks_page": ["quotes_feed + score_job", "chain_feed + filings_feed"], "risk_alert": ["score_job", "chain_feed + filings_feed"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["quotes_feed", "filings_feed", "chain_feed", "notify_job", "score_job", "host_b", "host_c", "data_key"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["chain_feed", "filings_feed", "notify_job", "score_job"] | exact set | ["chain_feed", "notify_job", "filings_feed", "score_job"] | right |

## Question 2 (`SD-EX-03`): right

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "-", "strength": 1.06}, {"sign": "-", "strength": 0.49}, {"sign": "+", "strength": 1.4}], "L2": [{"sign": "+", "strength": 1.11}, {"sign": "+", "strength": 1.46}, {"sign": "+", "strength": 0.75}, {"sign": "-", "strength": 1.58}], "L3": [{"sign": "-", "strength": 1.45}, {"sign": "+", "strength": 1.41}]}}

Answer with one JSON object with exactly these keys:
- polarity_l1: exactly one of ["reinforcing", "balancing"]. polarity of loop L1
- polarity_l2: exactly one of ["reinforcing", "balancing"]. polarity of loop L2
- polarity_l3: exactly one of ["reinforcing", "balancing"]. polarity of loop L3
- loops_that_settle: a list of every option that applies (possibly empty) from ["L1", "L2", "L3"]. every loop where a one-off shock dies away
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `polarity_l1` | "reinforcing" | exact | "reinforcing" | right |
| `polarity_l2` | "balancing" | exact | "balancing" | right |
| `polarity_l3` | "balancing" | exact | "balancing" | right |
| `loops_that_settle` | ["L1"] | exact set | ["L1"] | right |

## Question 3 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["score_weights"], "engine_dependencies": {"breakout": ["holiday_table", "score_weights", "sector_map", "vol_surface"], "earnings": ["calendar_util", "holiday_table", "vol_surface"], "momentum": ["calendar_util", "universe_list", "vol_surface"], "options": ["iv_helper", "score_weights", "sector_map", "vol_surface"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["calendar_util", "holiday_table", "iv_helper", "score_weights", "sector_map", "universe_list", "vol_surface"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options", "breakout"]. every engine that uses vol_surface
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["calendar_util", "holiday_table", "sector_map", "vol_surface"] | exact set | ["calendar_util", "holiday_table", "sector_map", "vol_surface"] | right |
| `engines_using_planted_item` | ["breakout", "earnings", "momentum", "options"] | exact set | ["momentum", "earnings", "options", "breakout"] | right |

## Question 4 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 2.28 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 2.28, "pairs": {"P1": {"quote_time_s": 36.42, "signal_time_s": 38.7}, "P2": {"quote_time_s": 7.81, "signal_time_s": 10.09}, "P3": {"quote_time_s": 22.17, "signal_time_s": 19.86}, "P4": {"quote_time_s": 35.62, "signal_time_s": 31.08}, "P5": {"quote_time_s": 55.09, "signal_time_s": 58.13}, "P6": {"quote_time_s": 3.53, "signal_time_s": 5.81}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | ["P1", "P2", "P6"] | exact set | ["P1", "P2", "P6"] | right |

## Question 5 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "appends one row per ticker on every run, with no key", "record_alerts": "appends one row per ticker on every run, with no key", "store_snapshot": "upserts one row per ticker, keyed by (run_id, ticker); each run gets a new run_id", "write_scores": "upserts one row per ticker, keyed by (ticker, period)"}, "period": "2026-09-18", "tickers": ["GH4", "LM6", "AB1", "CD2"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | ["log_orders", "record_alerts", "store_snapshot"] | exact set | ["record_alerts", "store_snapshot", "log_orders"] | right |

## Question 6 (`SD-EX-01`): wrong

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["fills_feed", "quotes_feed", "news_feed", "fetch_job", "publish_job", "host_b", "host_a", "mail_token"], "critical_outputs": ["picks_page", "risk_alert"], "requirements": {"morning_digest": ["mail_token + news_feed", "quotes_feed", "fetch_job + publish_job OR host_b + publish_job"], "picks_page": ["host_b OR publish_job", "host_a"], "risk_alert": ["publish_job", "news_feed + publish_job", "fills_feed + host_a OR news_feed + quotes_feed"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["fills_feed", "quotes_feed", "news_feed", "fetch_job", "publish_job", "host_b", "host_a", "mail_token"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["host_a", "news_feed", "publish_job"] | exact set | ["host_a", "publish_job"] | wrong |

## Question 7 (`SD-EX-03`): right

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "+", "strength": 0.82}, {"sign": "+", "strength": 0.49}], "L2": [{"sign": "-", "strength": 1.46}, {"sign": "-", "strength": 0.64}, {"sign": "-", "strength": 1.43}], "L3": [{"sign": "-", "strength": 1.41}, {"sign": "-", "strength": 1.01}, {"sign": "+", "strength": 0.55}]}}

Answer with one JSON object with exactly these keys:
- polarity_l1: exactly one of ["reinforcing", "balancing"]. polarity of loop L1
- polarity_l2: exactly one of ["reinforcing", "balancing"]. polarity of loop L2
- polarity_l3: exactly one of ["reinforcing", "balancing"]. polarity of loop L3
- loops_that_settle: a list of every option that applies (possibly empty) from ["L1", "L2", "L3"]. every loop where a one-off shock dies away
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `polarity_l1` | "reinforcing" | exact | "reinforcing" | right |
| `polarity_l2` | "balancing" | exact | "balancing" | right |
| `polarity_l3` | "reinforcing" | exact | "reinforcing" | right |
| `loops_that_settle` | ["L1", "L3"] | exact set | ["L1", "L3"] | right |

## Question 8 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["news_index"], "engine_dependencies": {"breakout": ["iv_helper", "news_index", "universe_list"], "earnings": ["holiday_table", "price_cache", "sector_map"], "momentum": ["calendar_util", "holiday_table", "universe_list"], "options": ["fx_rates", "holiday_table", "news_index", "sector_map"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["calendar_util", "fx_rates", "holiday_table", "iv_helper", "news_index", "price_cache", "sector_map", "universe_list"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options", "breakout"]. every engine that uses holiday_table
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["holiday_table", "sector_map", "universe_list"] | exact set | ["holiday_table", "sector_map", "universe_list"] | right |
| `engines_using_planted_item` | ["earnings", "momentum", "options"] | exact set | ["momentum", "earnings", "options"] | right |

## Question 9 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 2.32 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 2.32, "pairs": {"P1": {"quote_time_s": 48.61, "signal_time_s": 51.61}, "P2": {"quote_time_s": 11.87, "signal_time_s": 17.34}, "P3": {"quote_time_s": 52.04, "signal_time_s": 54.36}, "P4": {"quote_time_s": 44.63, "signal_time_s": 49.1}, "P5": {"quote_time_s": 32.54, "signal_time_s": 27.47}, "P6": {"quote_time_s": 18.14, "signal_time_s": 18.24}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | ["P3", "P6"] | exact set | ["P3", "P6"] | right |

## Question 10 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "upserts one row per ticker, keyed by (ticker, period)", "record_alerts": "inserts one row per ticker unless a row for (ticker, period) already exists", "store_snapshot": "upserts one row per ticker, keyed by (run_id, ticker); each run gets a new run_id", "write_scores": "inserts one row per ticker unless a row for (ticker, period) already exists"}, "period": "2026-06-27", "tickers": ["GH4", "AB1", "EF3", "LM6"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | ["store_snapshot"] | exact set | ["store_snapshot"] | right |

## Question 11 (`SD-EX-01`): right

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["quotes_feed", "news_feed", "fills_feed", "score_job", "fetch_job", "host_a", "host_c", "mail_token"], "critical_outputs": ["morning_digest", "risk_alert"], "requirements": {"morning_digest": ["fetch_job + mail_token", "mail_token + news_feed", "host_a + score_job"], "picks_page": ["host_c", "fetch_job + host_a", "mail_token + score_job"], "risk_alert": ["mail_token", "fills_feed + host_a OR host_c + mail_token", "host_a + score_job"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["quotes_feed", "news_feed", "fills_feed", "score_job", "fetch_job", "host_a", "host_c", "mail_token"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["fetch_job", "host_a", "mail_token", "news_feed", "score_job"] | exact set | ["mail_token", "fetch_job", "news_feed", "host_a", "score_job"] | right |

## Question 12 (`SD-EX-03`): right

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "+", "strength": 0.81}, {"sign": "-", "strength": 0.95}, {"sign": "-", "strength": 0.66}], "L2": [{"sign": "-", "strength": 0.6}, {"sign": "-", "strength": 1.45}], "L3": [{"sign": "-", "strength": 1.47}, {"sign": "+", "strength": 0.95}]}}

Answer with one JSON object with exactly these keys:
- polarity_l1: exactly one of ["reinforcing", "balancing"]. polarity of loop L1
- polarity_l2: exactly one of ["reinforcing", "balancing"]. polarity of loop L2
- polarity_l3: exactly one of ["reinforcing", "balancing"]. polarity of loop L3
- loops_that_settle: a list of every option that applies (possibly empty) from ["L1", "L2", "L3"]. every loop where a one-off shock dies away
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `polarity_l1` | "reinforcing" | exact | "reinforcing" | right |
| `polarity_l2` | "reinforcing" | exact | "reinforcing" | right |
| `polarity_l3` | "balancing" | exact | "balancing" | right |
| `loops_that_settle` | ["L1", "L2"] | exact set | ["L1", "L2"] | right |

## Question 13 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["holiday_table"], "engine_dependencies": {"earnings": ["price_cache", "sector_map", "vol_surface"], "momentum": ["holiday_table", "news_index", "price_cache"], "options": ["holiday_table", "price_cache", "score_weights", "sector_map"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["holiday_table", "news_index", "price_cache", "score_weights", "sector_map", "vol_surface"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options"]. every engine that uses sector_map
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["price_cache", "sector_map"] | exact set | ["price_cache", "sector_map"] | right |
| `engines_using_planted_item` | ["earnings", "options"] | exact set | ["earnings", "options"] | right |

## Question 14 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 1.53 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 1.53, "pairs": {"P1": {"quote_time_s": 59.45, "signal_time_s": 57.91}, "P2": {"quote_time_s": 47.74, "signal_time_s": 50.25}, "P3": {"quote_time_s": 35.16, "signal_time_s": 36.7}, "P4": {"quote_time_s": 34.4, "signal_time_s": 32.87}, "P5": {"quote_time_s": 26.62, "signal_time_s": 26.17}, "P6": {"quote_time_s": 53.91, "signal_time_s": 50.02}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | ["P4", "P5"] | exact set | ["P4", "P5"] | right |

## Question 15 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "inserts one row per ticker unless a row for (ticker, period) already exists", "record_alerts": "inserts one row per ticker unless a row for (ticker, period) already exists", "store_snapshot": "upserts one row per ticker, keyed by (ticker, period)", "write_scores": "inserts one row per ticker unless a row for (ticker, period) already exists"}, "period": "2026-12-09", "tickers": ["LM6", "AB1", "EF3", "GH4"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | [] | exact set | [] | right |
