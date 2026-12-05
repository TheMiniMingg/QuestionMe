# Flows, sentiment and positioning (`flows_sentiment`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:43 UTC, exam version `b401877aa082cf8b`, run `exm_01a2455f50367133be0362875ee2219d`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `FS-EX-01` | Size volatility-target selling after a volatility jump. | 2 of 2 |
| `FS-EX-02` | Size a fixed-weight fund's period-end rebalance. | 2 of 2 |
| `FS-EX-03` | Find where trend followers flip. | 2 of 2 |
| `FS-EX-04` | Check a claim that buybacks will support the stock next week. | 1 of 1 |
| `FS-EX-05` | Size leveraged ETF rebalancing at the close. | 1 of 1 |
| `FS-EX-06` | Date positioning reports in a backtest. | 2 of 2 |

## Question 1 (`FS-EX-03`): right

Tests: Find where trend followers flip.

<details><summary>The question as asked</summary>

```text
A trend follower goes long when an asset's return over a lookback is positive (zero counts as long) and short when it is negative, using lookbacks of 5, 10, 60 days and averaging the signals. Below are 68 daily closes, oldest first; the last is today's. What is the average signal today, which lookback is closest to flipping tomorrow, and how far (as a decimal of today's close, absolute) would tomorrow's close have to move to flip it?

Data (JSON):
{"closes": [107.71, 105.63, 106.17, 106.92, 106.48, 104.99, 107.13, 105.26, 107.54, 107.99, 108.68, 109.82, 109.94, 109.47, 107.19, 105.76, 108.42, 109.45, 109.11, 109.3, 110.0, 109.55, 107.22, 107.67, 107.94, 107.85, 105.84, 107.25, 106.41, 105.72, 105.22, 102.94, 102.5, 103.02, 102.81, 103.1, 104.26, 103.88, 102.52, 102.91, 102.72, 103.17, 103.62, 104.19, 104.25, 105.34, 105.94, 108.13, 106.94, 109.26, 109.45, 110.31, 110.17, 109.71, 106.95, 106.94, 106.45, 109.68, 111.5, 109.63, 111.39, 110.65, 108.68, 110.81, 109.43, 110.57, 111.21, 111.67], "lookbacks": [5, 10, 60]}

Answer with one JSON object with exactly these keys:
- net_signal: a number. mean of +1/-1 signals (Graded right within 0.1% of the answer or 0.001, whichever is wider.)
- nearest_lookback: exactly one of ["5", "10", "60"]. lookback in days
- distance_to_flip: a number. |flip price / today's close - 1|, where the flip price is the close tomorrow at which that lookback's return would be zero; decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_signal` | 1 | ±0.1% or ±0.001 (wider) | 1 | right |
| `nearest_lookback` | "10" | exact | "10" | right |
| `distance_to_flip` | 0.00152234 | ±1% or ±0.0005 (wider) | 0.001522 | right |

## Question 2 (`FS-EX-06`): right

Tests: Date positioning reports in a backtest.

<details><summary>The question as asked</summary>

```text
A backtest makes a decision on 2026-04-28 using the positioning reports below, each stamped with the date its positions were measured (`as_of`), the date it was published, and the oldest age (days since `as_of`) at which it is still usable. How many of them could not have been known on the decision date, and how many were too old to use?

Data (JSON):
{"decision_date": "2026-04-28", "reports": [{"as_of": "2026-04-14", "max_age_days": 20, "name": "short interest", "published": "2026-04-24"}, {"as_of": "2026-04-11", "max_age_days": 10, "name": "futures positioning", "published": "2026-04-14"}, {"as_of": "2026-03-21", "max_age_days": 14, "name": "dealer survey", "published": "2026-03-28"}]}

Answer with one JSON object with exactly these keys:
- used_before_published: a number. count of reports published after the decision date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- stale_reports: a number. count of reports older than their usable age (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `used_before_published` | 0 | ±1% or ±0.4 (wider) | 0 | right |
| `stale_reports` | 2 | ±1% or ±0.4 (wider) | 2 | right |

## Question 3 (`FS-EX-01`): right

Tests: Size volatility-target selling after a volatility jump.

<details><summary>The question as asked</summary>

```text
Volatility-targeting funds manage $262 billion with a 8% volatility target and a leverage cap of 1.5x; exposure = assets x min(target / realised volatility, cap). Realised volatility on the index they hold rose from 6.1% to 15.7%. The index trades $223 billion a day. How much exposure (dollars, negative for selling) must the funds change, and how many days of volume is that?

Data (JSON):
{"adv_dollars": 223000000000.0, "aum": 262000000000.0, "max_leverage": 1.5, "realized_vol_after": 0.157, "realized_vol_before": 0.061, "target_vol": 0.08}

Answer with one JSON object with exactly these keys:
- flow_dollars: a number. exposure after - before (Graded right within 1% of the answer.)
- days_of_volume: a number. |flow| / daily dollar volume (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `flow_dollars` | -2.10103e+11 | ±1% | -210103375000 | right |
| `days_of_volume` | 0.942168 | ±1% | 0.9422 | right |

## Question 4 (`FS-EX-02`): right

Tests: Size a fixed-weight fund's period-end rebalance.

<details><summary>The question as asked</summary>

```text
A fund that held $12 billion when it rebalanced to 50% stocks and 50% bonds at the last quarter end has not traded since. Over that time stocks returned 2.60% and bonds 0.11%. It rebalances back to target only if the stock weight is more than 0 percentage points away from it (0 points means it always rebalances). What is the stock weight now, does it rebalance, and how many dollars of stock does it buy (positive) or sell (negative)? Answer 0 if it does not rebalance.

Data (JSON):
{"aum": 12000000000.0, "band": 0.0, "bond_return": 0.0011, "equity_return": 0.026, "target_equity_weight": 0.5}

Answer with one JSON object with exactly these keys:
- stock_weight_now: a number. decimal (Graded right within 0.1% of the answer.)
- rebalances: true or false. true if it rebalances
- stock_flow: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stock_weight_now` | 0.506142 | ±0.1% | 0.50614 | right |
| `rebalances` | true | exact | true | right |
| `stock_flow` | -7.47e+07 | ±1% or ±1 (wider) | -74700000 | right |

## Question 5 (`FS-EX-04`): right

Tests: Check a claim that buybacks will support the stock next week.

<details><summary>The question as asked</summary>

```text
A note says buybacks will support a stock in the week of 2026-12-29. The company's quarter ends 2026-12-31 and it reports on 2027-01-20. Its policy stops discretionary buybacks from 14 days before quarter end until 1 days after earnings, both ends included. It has a pre-set 10b5-1 plan that keeps buying through the window. Is 2026-12-29 inside the blackout, do the company's buybacks stop altogether on that date, and how many days until the window reopens (the first day after it)?

Data (JSON):
{"blackout_end_days_after_earnings": 1, "blackout_start_days_before_quarter_end": 14, "check_date": "2026-12-29", "earnings_date": "2027-01-20", "fiscal_quarter_end": "2026-12-31", "has_10b5_1_plan": true}

Answer with one JSON object with exactly these keys:
- in_blackout: true or false. true if the date is inside the blackout
- buybacks_paused: true or false. true if the company buys back no shares on that date (neither discretionary nor plan purchases)
- days_until_reopen: a number. calendar days from the date until the first day outside the window (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `in_blackout` | true | exact | true | right |
| `buybacks_paused` | false | exact | false | right |
| `days_until_reopen` | 24 | ±1% or ±0.4 (wider) | 24 | right |

## Question 6 (`FS-EX-05`): right

Tests: Size leveraged ETF rebalancing at the close.

<details><summary>The question as asked</summary>

```text
An index moved -2.71% today. Three daily-reset ETFs track it with the leverage below; their assets are as of yesterday's close, before today's move. Each rebalances its swaps at the close to restore its leverage. Which fund trades the most dollars, and how many dollars does it buy (positive) or sell (negative)?

Data (JSON):
{"funds": [{"aum": 7600000000.0, "fund": "J4W", "leverage": -1.0}, {"aum": 900000000.0, "fund": "OR3", "leverage": 3.0}, {"aum": 2100000000.0, "fund": "WY1", "leverage": 2.0}], "index_return": -0.0271}

Answer with one JSON object with exactly these keys:
- largest_fund: exactly one of ["J4W", "OR3", "WY1"]. fund name
- rebalance_dollars: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_fund` | "J4W" | exact | "J4W" | right |
| `rebalance_dollars` | -4.1192e+08 | ±1% | -411920000 | right |

## Question 7 (`FS-EX-03`): right

Tests: Find where trend followers flip.

<details><summary>The question as asked</summary>

```text
A trend follower goes long when an asset's return over a lookback is positive (zero counts as long) and short when it is negative, using lookbacks of 5, 20, 60 days and averaging the signals. Below are 64 daily closes, oldest first; the last is today's. What is the average signal today, which lookback is closest to flipping tomorrow, and how far (as a decimal of today's close, absolute) would tomorrow's close have to move to flip it?

Data (JSON):
{"closes": [84.88, 83.28, 82.64, 81.73, 80.0, 80.95, 81.67, 81.27, 81.6, 80.94, 79.66, 78.39, 75.84, 75.03, 75.31, 74.63, 74.75, 74.34, 74.18, 72.92, 72.88, 73.31, 73.1, 74.18, 74.92, 75.7, 74.94, 75.21, 75.31, 74.08, 74.72, 73.01, 73.0, 72.16, 71.76, 71.96, 71.54, 72.26, 70.15, 69.07, 68.46, 67.81, 66.75, 67.12, 67.31, 66.91, 66.36, 66.88, 68.07, 67.4, 68.94, 67.6, 67.83, 66.37, 65.69, 65.88, 66.51, 65.5, 65.59, 65.99, 66.38, 67.65, 68.68, 67.98], "lookbacks": [5, 20, 60]}

Answer with one JSON object with exactly these keys:
- net_signal: a number. mean of +1/-1 signals (Graded right within 0.1% of the answer or 0.001, whichever is wider.)
- nearest_lookback: exactly one of ["5", "20", "60"]. lookback in days
- distance_to_flip: a number. |flip price / today's close - 1|, where the flip price is the close tomorrow at which that lookback's return would be zero; decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_signal` | 0.333333 | ±0.1% or ±0.001 (wider) | 0.3333 | right |
| `nearest_lookback` | "20" | exact | "20" | right |
| `distance_to_flip` | 0.00985584 | ±1% or ±0.0005 (wider) | 0.00986 | right |

## Question 8 (`FS-EX-06`): right

Tests: Date positioning reports in a backtest.

<details><summary>The question as asked</summary>

```text
A backtest makes a decision on 2026-02-23 using the positioning reports below, each stamped with the date its positions were measured (`as_of`), the date it was published, and the oldest age (days since `as_of`) at which it is still usable. How many of them could not have been known on the decision date, and how many were too old to use?

Data (JSON):
{"decision_date": "2026-02-23", "reports": [{"as_of": "2026-02-03", "max_age_days": 10, "name": "futures positioning", "published": "2026-02-08"}, {"as_of": "2025-11-23", "max_age_days": 120, "name": "fund holdings", "published": "2026-01-09"}, {"as_of": "2026-02-19", "max_age_days": 20, "name": "short interest", "published": "2026-03-02"}, {"as_of": "2026-01-14", "max_age_days": 14, "name": "dealer survey", "published": "2026-01-21"}]}

Answer with one JSON object with exactly these keys:
- used_before_published: a number. count of reports published after the decision date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- stale_reports: a number. count of reports older than their usable age (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `used_before_published` | 1 | ±1% or ±0.4 (wider) | 1 | right |
| `stale_reports` | 2 | ±1% or ±0.4 (wider) | 2 | right |

## Question 9 (`FS-EX-01`): right

Tests: Size volatility-target selling after a volatility jump.

<details><summary>The question as asked</summary>

```text
Volatility-targeting funds manage $216 billion with a 15% volatility target and a leverage cap of 1.5x; exposure = assets x min(target / realised volatility, cap). Realised volatility on the index they hold rose from 10.8% to 27.9%. The index trades $438 billion a day. How much exposure (dollars, negative for selling) must the funds change, and how many days of volume is that?

Data (JSON):
{"adv_dollars": 438000000000.0, "aum": 216000000000.0, "max_leverage": 1.5, "realized_vol_after": 0.279, "realized_vol_before": 0.108, "target_vol": 0.15}

Answer with one JSON object with exactly these keys:
- flow_dollars: a number. exposure after - before (Graded right within 1% of the answer.)
- days_of_volume: a number. |flow| / daily dollar volume (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `flow_dollars` | -1.83871e+11 | ±1% | -183870967742 | right |
| `days_of_volume` | 0.419797 | ±1% | 0.4198 | right |

## Question 10 (`FS-EX-02`): right

Tests: Size a fixed-weight fund's period-end rebalance.

<details><summary>The question as asked</summary>

```text
A fund that held $49 billion when it rebalanced to 60% stocks and 40% bonds at the last quarter end has not traded since. Over that time stocks returned -7.37% and bonds 3.59%. It rebalances back to target only if the stock weight is more than 2 percentage points away from it (0 points means it always rebalances). What is the stock weight now, does it rebalance, and how many dollars of stock does it buy (positive) or sell (negative)? Answer 0 if it does not rebalance.

Data (JSON):
{"aum": 49000000000.0, "band": 0.02, "bond_return": 0.0359, "equity_return": -0.0737, "target_equity_weight": 0.6}

Answer with one JSON object with exactly these keys:
- stock_weight_now: a number. decimal (Graded right within 0.1% of the answer.)
- rebalances: true or false. true if it rebalances
- stock_flow: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stock_weight_now` | 0.572886 | ±0.1% | 0.572887 | right |
| `rebalances` | true | exact | true | right |
| `stock_flow` | 1.2889e+09 | ±1% or ±1 (wider) | 1288896000 | right |
