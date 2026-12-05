# Flows, sentiment and positioning (`flows_sentiment`): 10 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:42 UTC, exam version `b401877aa082cf8b`, run `exm_01a2455e741785035a12ef1e3d225791`.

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
A trend follower goes long when an asset's return over a lookback is positive (zero counts as long) and short when it is negative, using lookbacks of 5, 10, 60 days and averaging the signals. Below are 67 daily closes, oldest first; the last is today's. What is the average signal today, which lookback is closest to flipping tomorrow, and how far (as a decimal of today's close, absolute) would tomorrow's close have to move to flip it?

Data (JSON):
{"closes": [85.63, 86.95, 86.85, 87.47, 86.41, 87.33, 86.73, 86.9, 87.7, 87.18, 88.32, 87.47, 87.41, 87.53, 86.6, 86.56, 88.21, 88.24, 87.96, 88.92, 88.51, 89.22, 88.64, 90.02, 90.33, 90.63, 91.3, 91.69, 90.96, 90.59, 89.82, 88.72, 87.01, 86.34, 86.92, 85.15, 86.23, 84.1, 85.77, 85.7, 86.57, 85.55, 86.26, 85.85, 84.89, 86.83, 86.72, 85.24, 84.17, 84.12, 83.9, 83.1, 83.75, 81.64, 81.44, 81.85, 82.44, 82.55, 81.92, 83.64, 84.44, 85.36, 85.38, 85.03, 85.79, 85.79, 83.79], "lookbacks": [5, 10, 60]}

Answer with one JSON object with exactly these keys:
- net_signal: a number. mean of +1/-1 signals (Graded right within 0.1% of the answer or 0.001, whichever is wider.)
- nearest_lookback: exactly one of ["5", "10", "60"]. lookback in days
- distance_to_flip: a number. |flip price / today's close - 1|, where the flip price is the close tomorrow at which that lookback's return would be zero; decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_signal` | -0.333333 | ±0.1% or ±0.001 (wider) | -0.3333 | right |
| `nearest_lookback` | "10" | exact | "10" | right |
| `distance_to_flip` | 0.0147989 | ±1% or ±0.0005 (wider) | 0.0148 | right |

## Question 2 (`FS-EX-06`): right

Tests: Date positioning reports in a backtest.

<details><summary>The question as asked</summary>

```text
A backtest makes a decision on 2026-05-16 using the positioning reports below, each stamped with the date its positions were measured (`as_of`), the date it was published, and the oldest age (days since `as_of`) at which it is still usable. How many of them could not have been known on the decision date, and how many were too old to use?

Data (JSON):
{"decision_date": "2026-05-16", "reports": [{"as_of": "2026-05-09", "max_age_days": 120, "name": "fund holdings", "published": "2026-06-23"}, {"as_of": "2026-04-22", "max_age_days": 20, "name": "short interest", "published": "2026-05-01"}, {"as_of": "2026-04-21", "max_age_days": 14, "name": "dealer survey", "published": "2026-04-30"}, {"as_of": "2026-04-30", "max_age_days": 10, "name": "futures positioning", "published": "2026-05-05"}]}

Answer with one JSON object with exactly these keys:
- used_before_published: a number. count of reports published after the decision date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- stale_reports: a number. count of reports older than their usable age (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `used_before_published` | 1 | ±1% or ±0.4 (wider) | 1 | right |
| `stale_reports` | 3 | ±1% or ±0.4 (wider) | 3 | right |

## Question 3 (`FS-EX-01`): right

Tests: Size volatility-target selling after a volatility jump.

<details><summary>The question as asked</summary>

```text
Volatility-targeting funds manage $392 billion with a 15% volatility target and a leverage cap of 1.5x; exposure = assets x min(target / realised volatility, cap). Realised volatility on the index they hold rose from 8.0% to 21.1%. The index trades $355 billion a day. How much exposure (dollars, negative for selling) must the funds change, and how many days of volume is that?

Data (JSON):
{"adv_dollars": 355000000000.0, "aum": 392000000000.0, "max_leverage": 1.5, "realized_vol_after": 0.211, "realized_vol_before": 0.08, "target_vol": 0.15}

Answer with one JSON object with exactly these keys:
- flow_dollars: a number. exposure after - before (Graded right within 1% of the answer.)
- days_of_volume: a number. |flow| / daily dollar volume (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `flow_dollars` | -3.09327e+11 | ±1% | -3.09327e+11 | right |
| `days_of_volume` | 0.871344 | ±1% | 0.87134 | right |

## Question 4 (`FS-EX-02`): right

Tests: Size a fixed-weight fund's period-end rebalance.

<details><summary>The question as asked</summary>

```text
A fund that held $38 billion when it rebalanced to 60% stocks and 40% bonds at the last quarter end has not traded since. Over that time stocks returned -10.79% and bonds -1.30%. It rebalances back to target only if the stock weight is more than 0 percentage points away from it (0 points means it always rebalances). What is the stock weight now, does it rebalance, and how many dollars of stock does it buy (positive) or sell (negative)? Answer 0 if it does not rebalance.

Data (JSON):
{"aum": 38000000000.0, "band": 0.0, "bond_return": -0.013, "equity_return": -0.1079, "target_equity_weight": 0.6}

Answer with one JSON object with exactly these keys:
- stock_weight_now: a number. decimal (Graded right within 0.1% of the answer.)
- rebalances: true or false. true if it rebalances
- stock_flow: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stock_weight_now` | 0.575511 | ±0.1% | 0.575511 | right |
| `rebalances` | true | exact | true | right |
| `stock_flow` | 8.65488e+08 | ±1% or ±1 (wider) | 865488000 | right |

## Question 5 (`FS-EX-05`): right

Tests: Size leveraged ETF rebalancing at the close.

<details><summary>The question as asked</summary>

```text
An index moved -1.52% today. Three daily-reset ETFs track it with the leverage below; their assets are as of yesterday's close, before today's move. Each rebalances its swaps at the close to restore its leverage. Which fund trades the most dollars, and how many dollars does it buy (positive) or sell (negative)?

Data (JSON):
{"funds": [{"aum": 6400000000.0, "fund": "I8JI", "leverage": -1.0}, {"aum": 6600000000.0, "fund": "O1A", "leverage": 3.0}, {"aum": 11600000000.0, "fund": "S6GW", "leverage": -3.0}], "index_return": -0.0152}

Answer with one JSON object with exactly these keys:
- largest_fund: exactly one of ["I8JI", "O1A", "S6GW"]. fund name
- rebalance_dollars: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_fund` | "S6GW" | exact | "S6GW" | right |
| `rebalance_dollars` | -2.11584e+09 | ±1% | -2115840000 | right |

## Question 6 (`FS-EX-04`): right

Tests: Check a claim that buybacks will support the stock next week.

<details><summary>The question as asked</summary>

```text
A note says buybacks will support a stock in the week of 2026-06-10. The company's quarter ends 2026-06-30 and it reports on 2026-07-24. Its policy stops discretionary buybacks from 21 days before quarter end until 3 days after earnings, both ends included. It has no pre-set 10b5-1 plan that keeps buying through the window. Is 2026-06-10 inside the blackout, do the company's buybacks stop altogether on that date, and how many days until the window reopens (the first day after it)?

Data (JSON):
{"blackout_end_days_after_earnings": 3, "blackout_start_days_before_quarter_end": 21, "check_date": "2026-06-10", "earnings_date": "2026-07-24", "fiscal_quarter_end": "2026-06-30", "has_10b5_1_plan": false}

Answer with one JSON object with exactly these keys:
- in_blackout: true or false. true if the date is inside the blackout
- buybacks_paused: true or false. true if the company buys back no shares on that date (neither discretionary nor plan purchases)
- days_until_reopen: a number. calendar days from the date until the first day outside the window (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `in_blackout` | true | exact | true | right |
| `buybacks_paused` | true | exact | true | right |
| `days_until_reopen` | 48 | ±1% or ±0.4 (wider) | 48 | right |

## Question 7 (`FS-EX-03`): right

Tests: Find where trend followers flip.

<details><summary>The question as asked</summary>

```text
A trend follower goes long when an asset's return over a lookback is positive (zero counts as long) and short when it is negative, using lookbacks of 5, 10, 60 days and averaging the signals. Below are 61 daily closes, oldest first; the last is today's. What is the average signal today, which lookback is closest to flipping tomorrow, and how far (as a decimal of today's close, absolute) would tomorrow's close have to move to flip it?

Data (JSON):
{"closes": [112.84, 112.47, 111.95, 112.91, 111.82, 111.6, 112.07, 113.5, 112.07, 112.78, 112.72, 114.3, 113.2, 113.65, 112.59, 111.55, 112.75, 112.72, 113.02, 112.34, 113.46, 112.08, 111.01, 109.65, 108.07, 106.87, 105.76, 107.28, 108.26, 107.4, 106.12, 107.53, 107.01, 107.05, 105.8, 105.54, 107.91, 108.21, 105.97, 105.44, 104.19, 104.83, 105.39, 103.53, 101.11, 101.13, 102.04, 101.86, 104.53, 105.47, 104.06, 102.86, 106.22, 106.56, 110.04, 109.46, 109.2, 107.71, 109.32, 109.99, 110.99], "lookbacks": [5, 10, 60]}

Answer with one JSON object with exactly these keys:
- net_signal: a number. mean of +1/-1 signals (Graded right within 0.1% of the answer or 0.001, whichever is wider.)
- nearest_lookback: exactly one of ["5", "10", "60"]. lookback in days
- distance_to_flip: a number. |flip price / today's close - 1|, where the flip price is the close tomorrow at which that lookback's return would be zero; decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_signal` | 0.333333 | ±0.1% or ±0.001 (wider) | 0.3333 | right |
| `nearest_lookback` | "60" | exact | "60" | right |
| `distance_to_flip` | 0.0133345 | ±1% or ±0.0005 (wider) | 0.013335 | right |

## Question 8 (`FS-EX-06`): right

Tests: Date positioning reports in a backtest.

<details><summary>The question as asked</summary>

```text
A backtest makes a decision on 2026-04-30 using the positioning reports below, each stamped with the date its positions were measured (`as_of`), the date it was published, and the oldest age (days since `as_of`) at which it is still usable. How many of them could not have been known on the decision date, and how many were too old to use?

Data (JSON):
{"decision_date": "2026-04-30", "reports": [{"as_of": "2026-04-25", "max_age_days": 20, "name": "short interest", "published": "2026-05-05"}, {"as_of": "2026-03-26", "max_age_days": 14, "name": "dealer survey", "published": "2026-04-04"}, {"as_of": "2026-04-06", "max_age_days": 10, "name": "futures positioning", "published": "2026-04-10"}, {"as_of": "2026-02-21", "max_age_days": 120, "name": "fund holdings", "published": "2026-04-09"}]}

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
Volatility-targeting funds manage $257 billion with a 10% volatility target and a leverage cap of 1.0x; exposure = assets x min(target / realised volatility, cap). Realised volatility on the index they hold rose from 17.8% to 50.9%. The index trades $486 billion a day. How much exposure (dollars, negative for selling) must the funds change, and how many days of volume is that?

Data (JSON):
{"adv_dollars": 486000000000.0, "aum": 257000000000.0, "max_leverage": 1.0, "realized_vol_after": 0.509, "realized_vol_before": 0.178, "target_vol": 0.1}

Answer with one JSON object with exactly these keys:
- flow_dollars: a number. exposure after - before (Graded right within 1% of the answer.)
- days_of_volume: a number. |flow| / daily dollar volume (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `flow_dollars` | -9.38909e+10 | ±1% | -93890861000 | right |
| `days_of_volume` | 0.193191 | ±1% | 0.193191 | right |

## Question 10 (`FS-EX-02`): right

Tests: Size a fixed-weight fund's period-end rebalance.

<details><summary>The question as asked</summary>

```text
A fund that held $15 billion when it rebalanced to 40% stocks and 60% bonds at the last quarter end has not traded since. Over that time stocks returned -5.12% and bonds 0.87%. It rebalances back to target only if the stock weight is more than 2 percentage points away from it (0 points means it always rebalances). What is the stock weight now, does it rebalance, and how many dollars of stock does it buy (positive) or sell (negative)? Answer 0 if it does not rebalance.

Data (JSON):
{"aum": 15000000000.0, "band": 0.02, "bond_return": 0.0087, "equity_return": -0.0512, "target_equity_weight": 0.4}

Answer with one JSON object with exactly these keys:
- stock_weight_now: a number. decimal (Graded right within 0.1% of the answer.)
- rebalances: true or false. true if it rebalances
- stock_flow: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stock_weight_now` | 0.385401 | ±0.1% | 0.3854 | right |
| `rebalances` | false | exact | false | right |
| `stock_flow` | 0 | ±1% or ±1 (wider) | 0 | right |
