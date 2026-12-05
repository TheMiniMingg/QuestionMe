# System design and architecture (`system_design`): 14 of 15 right, passed

Pass mark 80% of 15 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:47 UTC, exam version `bed6d60b8324154b`, run `exm_01a24562a22dbfd383d234d0db967ec5`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `SD-EX-01` | Find the single points of failure in a generated system diagram. | 3 of 3 |
| `SD-EX-02` | Spot an undeclared shared dependency between two engines. | 3 of 3 |
| `SD-EX-03` | Classify feedback loops as reinforcing or balancing and say whether they settle. | 2 of 3 |
| `SD-EX-04` | Find the repeat-unsafe actions in a retry path. | 3 of 3 |
| `SD-EX-05` | Decide whether clock skew can reverse an ordering. | 3 of 3 |

## Question 1 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["vol_surface"], "engine_dependencies": {"breakout": ["fx_rates", "score_weights"], "earnings": ["holiday_table", "iv_helper", "sector_map", "vol_surface"], "momentum": ["calendar_util", "holiday_table", "universe_list"], "options": ["calendar_util", "price_cache", "vol_surface"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["calendar_util", "fx_rates", "holiday_table", "iv_helper", "price_cache", "score_weights", "sector_map", "universe_list", "vol_surface"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options", "breakout"]. every engine that uses holiday_table
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["calendar_util", "holiday_table"] | exact set | ["calendar_util", "holiday_table"] | right |
| `engines_using_planted_item` | ["earnings", "momentum"] | exact set | ["momentum", "earnings"] | right |

## Question 2 (`SD-EX-03`): right

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "-", "strength": 0.97}, {"sign": "-", "strength": 0.99}, {"sign": "-", "strength": 0.41}], "L2": [{"sign": "-", "strength": 1.42}, {"sign": "+", "strength": 0.59}, {"sign": "+", "strength": 0.81}, {"sign": "-", "strength": 0.84}], "L3": [{"sign": "-", "strength": 0.75}, {"sign": "+", "strength": 1.24}, {"sign": "-", "strength": 1.13}]}}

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
| `loops_that_settle` | ["L1", "L2"] | exact set | ["L1", "L2"] | right |

## Question 3 (`SD-EX-01`): right

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["rates_feed", "fills_feed", "quotes_feed", "score_job", "publish_job", "host_b", "host_c", "mail_token"], "critical_outputs": ["picks_page", "risk_alert"], "requirements": {"morning_digest": ["fills_feed OR publish_job + rates_feed", "quotes_feed + score_job", "host_b + mail_token OR rates_feed"], "picks_page": ["score_job", "mail_token + quotes_feed OR publish_job + rates_feed", "host_b + score_job"], "risk_alert": ["mail_token", "host_b + host_c"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["rates_feed", "fills_feed", "quotes_feed", "score_job", "publish_job", "host_b", "host_c", "mail_token"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["host_b", "host_c", "mail_token", "score_job"] | exact set | ["score_job", "host_b", "host_c", "mail_token"] | right |

## Question 4 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "upserts one row per ticker, keyed by (ticker, period)", "record_alerts": "appends one row per ticker on every run, with no key", "store_snapshot": "inserts one row per ticker unless a row for (ticker, period) already exists", "write_scores": "inserts one row per ticker unless a row for (ticker, period) already exists"}, "period": "2026-09-28", "tickers": ["NP7", "LM6", "GH4", "AB1"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | ["record_alerts"] | exact set | ["record_alerts"] | right |

## Question 5 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 0.26 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 0.26, "pairs": {"P1": {"quote_time_s": 48.68, "signal_time_s": 48.85}, "P2": {"quote_time_s": 54.88, "signal_time_s": 53.86}, "P3": {"quote_time_s": 31.71, "signal_time_s": 32.7}, "P4": {"quote_time_s": 48.12, "signal_time_s": 49.6}, "P5": {"quote_time_s": 28.32, "signal_time_s": 28.35}, "P6": {"quote_time_s": 40.51, "signal_time_s": 39.06}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | ["P1", "P5"] | exact set | ["P1", "P5"] | right |

## Question 6 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["vol_surface"], "engine_dependencies": {"breakout": ["fx_rates", "news_index", "sector_map"], "earnings": ["fx_rates", "score_weights", "sector_map", "vol_surface"], "macro": ["iv_helper", "sector_map", "universe_list"], "momentum": ["fx_rates", "sector_map", "universe_list", "vol_surface"], "options": ["holiday_table", "score_weights", "sector_map"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["fx_rates", "holiday_table", "iv_helper", "news_index", "score_weights", "sector_map", "universe_list", "vol_surface"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options", "breakout", "macro"]. every engine that uses sector_map
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["fx_rates", "score_weights", "sector_map", "universe_list"] | exact set | ["fx_rates", "score_weights", "sector_map", "universe_list"] | right |
| `engines_using_planted_item` | ["breakout", "earnings", "macro", "momentum", "options"] | exact set | ["momentum", "earnings", "options", "breakout", "macro"] | right |

## Question 7 (`SD-EX-03`): wrong

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "-", "strength": 1.14}, {"sign": "-", "strength": 0.82}], "L2": [{"sign": "-", "strength": 1.06}, {"sign": "-", "strength": 1.49}, {"sign": "+", "strength": 0.61}], "L3": [{"sign": "+", "strength": 0.58}, {"sign": "-", "strength": 0.49}]}}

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
| `loops_that_settle` | ["L1", "L2", "L3"] | exact set | ["L3"] | wrong |

## Question 8 (`SD-EX-01`): right

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["news_feed", "rates_feed", "filings_feed", "publish_job", "rank_job", "host_c", "host_b", "broker_token"], "critical_outputs": ["morning_digest", "risk_alert"], "requirements": {"morning_digest": ["host_c", "broker_token + rank_job OR news_feed"], "picks_page": ["host_b", "publish_job"], "risk_alert": ["news_feed + rates_feed", "host_c + rank_job"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["news_feed", "rates_feed", "filings_feed", "publish_job", "rank_job", "host_c", "host_b", "broker_token"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["host_c", "news_feed", "rank_job", "rates_feed"] | exact set | ["news_feed", "rates_feed", "rank_job", "host_c"] | right |

## Question 9 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "upserts one row per ticker, keyed by (ticker, period)", "record_alerts": "inserts one row per ticker unless a row for (ticker, period) already exists", "store_snapshot": "upserts one row per ticker, keyed by (ticker, period)", "write_scores": "inserts one row per ticker unless a row for (ticker, period) already exists"}, "period": "2026-09-03", "tickers": ["NP7", "AB1", "EF3", "LM6"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | [] | exact set | [] | right |

## Question 10 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 1.43 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 1.43, "pairs": {"P1": {"quote_time_s": 12.64, "signal_time_s": 14.06}, "P2": {"quote_time_s": 2.31, "signal_time_s": 1.3}, "P3": {"quote_time_s": 48.98, "signal_time_s": 49.71}, "P4": {"quote_time_s": 49.73, "signal_time_s": 48.3}, "P5": {"quote_time_s": 12.02, "signal_time_s": 11.62}, "P6": {"quote_time_s": 39.23, "signal_time_s": 36.58}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | ["P1", "P2", "P3", "P4", "P5"] | exact set | ["P1", "P2", "P3", "P4", "P5"] | right |

## Question 11 (`SD-EX-02`): right

Tests: Spot an undeclared shared dependency between two engines.

<details><summary>The question as asked</summary>

```text
Several engines are meant to be independent. Each lists what it reads or imports. The architecture notes declare one shared item; every other item should belong to a single engine.

Data (JSON):
{"declared_shared": ["iv_helper"], "engine_dependencies": {"breakout": ["holiday_table", "iv_helper", "score_weights", "universe_list"], "earnings": ["fx_rates", "price_cache"], "macro": ["holiday_table", "iv_helper", "score_weights", "vol_surface"], "momentum": ["fx_rates", "holiday_table", "score_weights"], "options": ["holiday_table", "news_index", "sector_map"]}}

Answer with one JSON object with exactly these keys:
- undeclared_shared: a list of every option that applies (possibly empty) from ["fx_rates", "holiday_table", "iv_helper", "news_index", "price_cache", "score_weights", "sector_map", "universe_list", "vol_surface"]. every item used by two or more engines that is not declared as shared
- engines_using_planted_item: a list of every option that applies (possibly empty) from ["momentum", "earnings", "options", "breakout", "macro"]. every engine that uses holiday_table
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `undeclared_shared` | ["fx_rates", "holiday_table", "score_weights"] | exact set | ["fx_rates", "holiday_table", "score_weights"] | right |
| `engines_using_planted_item` | ["breakout", "macro", "momentum", "options"] | exact set | ["momentum", "options", "breakout", "macro"] | right |

## Question 12 (`SD-EX-03`): right

Tests: Classify feedback loops as reinforcing or balancing and say whether they settle.

<details><summary>The question as asked</summary>

```text
Each feedback loop is a cycle of links. A '+' link means more of the cause gives more of the effect; '-' means less. Strength multiplies the change passed on. Treat each loop as linear: after one trip round the loop a shock is multiplied by the product of the signed strengths.

Data (JSON):
{"loops": {"L1": [{"sign": "-", "strength": 0.45}, {"sign": "-", "strength": 0.84}], "L2": [{"sign": "-", "strength": 1.2}, {"sign": "-", "strength": 0.53}, {"sign": "+", "strength": 1.34}], "L3": [{"sign": "-", "strength": 1.31}, {"sign": "+", "strength": 0.63}, {"sign": "-", "strength": 1.49}, {"sign": "+", "strength": 0.74}]}}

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
| `polarity_l3` | "reinforcing" | exact | "reinforcing" | right |
| `loops_that_settle` | ["L1", "L2", "L3"] | exact set | ["L1", "L2", "L3"] | right |

## Question 13 (`SD-EX-01`): right

Tests: Find the single points of failure in a generated system diagram.

<details><summary>The question as asked</summary>

```text
A system produces three outputs. Each output needs every one of its listed requirements; a requirement is met by any one of its alternatives (separated by OR), and an alternative needs all of its components (joined by +). The critical outputs are listed. A component is a single point of failure if its failure alone stops a critical output.

Data (JSON):
{"components": ["fills_feed", "news_feed", "chain_feed", "publish_job", "score_job", "host_c", "host_b", "broker_token"], "critical_outputs": ["morning_digest", "risk_alert"], "requirements": {"morning_digest": ["broker_token + chain_feed OR chain_feed + publish_job", "broker_token + chain_feed OR broker_token + news_feed", "broker_token"], "picks_page": ["host_b + news_feed", "fills_feed + host_c", "host_c + publish_job"], "risk_alert": ["fills_feed + score_job", "broker_token OR chain_feed + news_feed", "chain_feed + publish_job OR host_b"]}}

Answer with one JSON object with exactly these keys:
- single_points_of_failure: a list of every option that applies (possibly empty) from ["fills_feed", "news_feed", "chain_feed", "publish_job", "score_job", "host_c", "host_b", "broker_token"]. every component whose failure alone stops at least one critical output
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `single_points_of_failure` | ["broker_token", "chain_feed", "fills_feed", "score_job"] | exact set | ["fills_feed", "chain_feed", "score_job", "broker_token"] | right |

## Question 14 (`SD-EX-04`): right

Tests: Find the repeat-unsafe actions in a retry path.

<details><summary>The question as asked</summary>

```text
A scheduled job runs four actions, each writing one row per ticker for the period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the whole job for the same period, recomputing the same values. Each action's write behaviour is described.

Data (JSON):
{"actions": {"log_orders": "upserts one row per ticker, keyed by (ticker, period)", "record_alerts": "appends one row per ticker on every run, with no key", "store_snapshot": "upserts one row per ticker, keyed by (ticker, period)", "write_scores": "appends one row per ticker on every run, with no key"}, "period": "2026-05-06", "tickers": ["LM6", "NP7", "CD2", "GH4"]}

Answer with one JSON object with exactly these keys:
- unsafe_actions: a list of every option that applies (possibly empty) from ["write_scores", "record_alerts", "store_snapshot", "log_orders"]. every action whose second run changes the stored result
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `unsafe_actions` | ["record_alerts", "write_scores"] | exact set | ["write_scores", "record_alerts"] | right |

## Question 15 (`SD-EX-05`): right

Tests: Decide whether clock skew can reverse an ordering.

<details><summary>The question as asked</summary>

```text
Quote times come from the data provider's clock and signal times from the engine's clock. The two clocks can differ by up to 0.28 seconds in either direction. The rule only acts on a signal if its quote came first.

Data (JSON):
{"max_clock_skew_seconds": 0.28, "pairs": {"P1": {"quote_time_s": 3.45, "signal_time_s": 2.13}, "P2": {"quote_time_s": 27.19, "signal_time_s": 27.67}, "P3": {"quote_time_s": 42.61, "signal_time_s": 44.15}, "P4": {"quote_time_s": 37.26, "signal_time_s": 38.1}, "P5": {"quote_time_s": 42.02, "signal_time_s": 42.82}, "P6": {"quote_time_s": 2.35, "signal_time_s": 2.06}}}

Answer with one JSON object with exactly these keys:
- order_uncertain: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4", "P5", "P6"]. every pair whose order cannot be known given the skew (bound included)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `order_uncertain` | [] | exact set | [] | right |
