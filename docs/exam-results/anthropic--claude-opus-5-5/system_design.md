# System design and architecture (`system_design`): 15 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:46 UTC, exam version `bed6d60b8324154b`, run `exm_01a2456240025bf192963ad377e452e7`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SD-EX-01` | Find the single points of failure in a generated system diagram. | 3 of 3 |
| `SD-EX-02` | Spot an undeclared shared dependency between two engines. | 3 of 3 |
| `SD-EX-03` | Classify feedback loops as reinforcing or balancing and say whether they settle. | 3 of 3 |
| `SD-EX-04` | Find the repeat-unsafe actions in a retry path. | 3 of 3 |
| `SD-EX-05` | Decide whether clock skew can reverse an ordering. | 3 of 3 |

## Question 1 (`SD-EX-03`): right

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "-", "strength": 1.36}, {"sign": "+", "strength": 1.27}], "L2": [{"sign": "-", "strength": 1.13}, {"sign": "-", "strength": 1.39}, {"sign": "-", "strength": 0.93}, {"sign": "-", "strength": 1.48}], "L3": [{"sign": "+", "strength": 1.02}, {"sign": "+", "strength": 1.22}]}}

Answer with one JSON object with exactly these keys:
- polarity_l1: exactly one of ["reinforcing", "balancing"]. polarity of loop L1
- polarity_l2: exactly one of ["reinforcing", "balancing"]. polarity of loop L2
- polarity_l3: exactly one of ["reinforcing", "balancing"]. polarity of loop L3
- loops_that_settle: a list of every option that applies (possibly empty) from ["L1", "L2", "L3"]. every loop where a one-off shock dies away
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `polarity_l1` | "balancing" | exact | "balancing" | right |
| `polarity_l2` | "reinforcing" | exact | "reinforcing" | right |
| `polarity_l3` | "reinforcing" | exact | "reinforcing" | right |
| `loops_that_settle` | [] | exact set | [] | right |

## Question 2 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 2.33 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 2.33, "pairs": {"P1": {"quote_time_s": 21.39, "signal_time_s": 17.32}, "P2": {"quote_time_s": 21.58, "signal_time_s": 24.65}, "P3": {"quote_time_s": 28.63, "signal_time_s": 31.18}, "P4": {"quote_time_s": 42.76, "signal_time_s": 41.67}, "P5": {"quote_time_s": 2.01, "signal_time_s": 0.33}, "P6": {"quote_time_s": 56.17, "signal_time_s": 59.81}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | ["P4", "P5"] | exact set | ["P4", "P5"] | right |

## Question 3 (`SD-EX-01`): right

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["rates_feed", "fills_feed", "chain_feed", "notify_job", "rank_job", "host_b", "host_a", "mail_token"], "critical_outputs": ["picks_page", "risk_alert"], "requirements": {"morning_digest": ["notify_job + rates_feed", "fills_feed + rank_job OR host_a + host_b", "fills_feed"], "picks_page": ["chain_feed + fills_feed", "fills_feed"], "risk_alert": ["rank_job + rates_feed", "host_a OR mail_token + rates_feed", "fills_feed OR fills_feed + rates_feed"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["rates_feed", "fills_feed", "chain_feed", "notify_job", "rank_job", "host_b", "host_a", "mail_token"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["chain_feed", "fills_feed", "rank_job", "rates_feed"] | exact set | ["rates_feed", "fills_feed", "chain_feed", "rank_job"] | right |

## Question 4 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["holiday_table"], "engine_dependencies": {"breakout": ["iv_helper", "news_index", "score_weights"], "earnings": ["fx_rates", "score_weights"], "macro": ["news_index", "score_weights", "vol_surface"], "momentum": ["holiday_table", "news_index", "price_cache", "score_weights"], "options": ["fx_rates", "holiday_table", "vol_surface"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["fx_rates", "holiday_table", "iv_helper", "news_index", "price_cache", "score_weights", "vol_surface"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options", "breakout", "macro"]. every engine that uses news_index
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["fx_rates", "news_index", "score_weights", "vol_surface"] | exact set | ["fx_rates", "news_index", "score_weights", "vol_surface"] | right |
| `engines_using_planted_item` | ["breakout", "macro", "momentum"] | exact set | ["momentum", "breakout", "macro"] | right |

## Question 5 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "upserts one row per ticker, keyed by (run_id, ticker); each run gets a new run_id", "record_alerts": "upserts one row per ticker, keyed by (ticker, period)", "store_snapshot": "appends one row per ticker on every run, with no key", "write_scores": "upserts one row per ticker, keyed by (ticker, period)"}, "period": "2026-11-13", "tickers": ["CD2", "GH4", "AB1", "EF3"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | ["log_orders", "store_snapshot"] | exact set | ["store_snapshot", "log_orders"] | right |

## Question 6 (`SD-EX-03`): right

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "-", "strength": 1.32}, {"sign": "-", "strength": 1.57}, {"sign": "+", "strength": 1.56}, {"sign": "+", "strength": 0.72}], "L2": [{"sign": "-", "strength": 1.03}, {"sign": "-", "strength": 0.92}], "L3": [{"sign": "+", "strength": 0.63}, {"sign": "+", "strength": 0.86}, {"sign": "-", "strength": 1.53}]}}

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
| `loops_that_settle` | ["L2", "L3"] | exact set | ["L2", "L3"] | right |

## Question 7 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 1.87 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 1.87, "pairs": {"P1": {"quote_time_s": 26.77, "signal_time_s": 23.1}, "P2": {"quote_time_s": 34.99, "signal_time_s": 36.46}, "P3": {"quote_time_s": 42.35, "signal_time_s": 39.84}, "P4": {"quote_time_s": 52.88, "signal_time_s": 51.61}, "P5": {"quote_time_s": 1.04, "signal_time_s": -2.58}, "P6": {"quote_time_s": 19.87, "signal_time_s": 15.29}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | ["P2", "P4"] | exact set | ["P2", "P4"] | right |

## Question 8 (`SD-EX-01`): right

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["fills_feed", "rates_feed", "filings_feed", "score_job", "publish_job", "host_b", "host_a", "broker_token"], "critical_outputs": ["morning_digest", "picks_page"], "requirements": {"morning_digest": ["publish_job + rates_feed", "host_a"], "picks_page": ["host_b + rates_feed", "fills_feed + score_job"], "risk_alert": ["fills_feed + score_job", "filings_feed OR score_job"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["fills_feed", "rates_feed", "filings_feed", "score_job", "publish_job", "host_b", "host_a", "broker_token"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["fills_feed", "host_a", "host_b", "publish_job", "rates_feed", "score_job"] | exact set | ["fills_feed", "rates_feed", "score_job", "publish_job", "host_b", "host_a"] | right |

## Question 9 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["vol_surface"], "engine_dependencies": {"earnings": ["holiday_table", "iv_helper", "universe_list", "vol_surface"], "momentum": ["calendar_util", "holiday_table", "universe_list", "vol_surface"], "options": ["calendar_util", "holiday_table", "sector_map"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["calendar_util", "holiday_table", "iv_helper", "sector_map", "universe_list", "vol_surface"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options"]. every engine that uses holiday_table
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["calendar_util", "holiday_table", "universe_list"] | exact set | ["calendar_util", "holiday_table", "universe_list"] | right |
| `engines_using_planted_item` | ["earnings", "momentum", "options"] | exact set | ["momentum", "earnings", "options"] | right |

## Question 10 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "appends one row per ticker on every run, with no key", "record_alerts": "upserts one row per ticker, keyed by (ticker, period)", "store_snapshot": "upserts one row per ticker, keyed by (run_id, ticker); each run gets a new run_id", "write_scores": "upserts one row per ticker, keyed by (run_id, ticker); each run gets a new run_id"}, "period": "2026-04-19", "tickers": ["LM6", "NP7", "JK5", "AB1"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | ["log_orders", "store_snapshot", "write_scores"] | exact set | ["write_scores", "store_snapshot", "log_orders"] | right |

## Question 11 (`SD-EX-03`): right

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "-", "strength": 1.33}, {"sign": "-", "strength": 0.64}], "L2": [{"sign": "+", "strength": 1.02}, {"sign": "+", "strength": 1.25}, {"sign": "-", "strength": 0.85}, {"sign": "+", "strength": 1.52}], "L3": [{"sign": "+", "strength": 1.39}, {"sign": "-", "strength": 0.89}, {"sign": "+", "strength": 0.49}]}}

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
| `loops_that_settle` | ["L1", "L3"] | exact set | ["L1", "L3"] | right |

## Question 12 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 1.21 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 1.21, "pairs": {"P1": {"quote_time_s": 53.93, "signal_time_s": 52.24}, "P2": {"quote_time_s": 44.84, "signal_time_s": 42.29}, "P3": {"quote_time_s": 43.45, "signal_time_s": 40.86}, "P4": {"quote_time_s": 6.9, "signal_time_s": 7.06}, "P5": {"quote_time_s": 8.77, "signal_time_s": 6.29}, "P6": {"quote_time_s": 59.16, "signal_time_s": 60.37}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | ["P4", "P6"] | exact set | ["P4", "P6"] | right |

## Question 13 (`SD-EX-01`): right

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["quotes_feed", "news_feed", "fills_feed", "notify_job", "score_job", "host_c", "host_b", "broker_token"], "critical_outputs": ["picks_page", "risk_alert"], "requirements": {"morning_digest": ["host_c", "host_b + score_job OR score_job", "host_b + news_feed"], "picks_page": ["fills_feed + notify_job OR host_c + news_feed", "broker_token", "fills_feed OR host_b + host_c"], "risk_alert": ["host_c + news_feed", "score_job", "host_c"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["quotes_feed", "news_feed", "fills_feed", "notify_job", "score_job", "host_c", "host_b", "broker_token"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["broker_token", "host_c", "news_feed", "score_job"] | exact set | ["news_feed", "score_job", "host_c", "broker_token"] | right |

## Question 14 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["fx_rates"], "engine_dependencies": {"breakout": ["calendar_util", "fx_rates", "sector_map", "universe_list"], "earnings": ["calendar_util", "fx_rates", "price_cache", "universe_list"], "momentum": ["news_index", "score_weights"], "options": ["calendar_util", "iv_helper", "price_cache"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["calendar_util", "fx_rates", "iv_helper", "news_index", "price_cache", "score_weights", "sector_map", "universe_list"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options", "breakout"]. every engine that uses calendar_util
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["calendar_util", "price_cache", "universe_list"] | exact set | ["calendar_util", "price_cache", "universe_list"] | right |
| `engines_using_planted_item` | ["breakout", "earnings", "options"] | exact set | ["earnings", "options", "breakout"] | right |

## Question 15 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "upserts one row per ticker, keyed by (ticker, period)", "record_alerts": "appends one row per ticker on every run, with no key", "store_snapshot": "appends one row per ticker on every run, with no key", "write_scores": "inserts one row per ticker unless a row for (ticker, period) already exists"}, "period": "2026-02-24", "tickers": ["NP7", "AB1", "CD2", "EF3"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | ["record_alerts", "store_snapshot"] | exact set | ["record_alerts", "store_snapshot"] | right |
