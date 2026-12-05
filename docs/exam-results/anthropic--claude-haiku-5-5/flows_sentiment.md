# Flows, sentiment and positioning (`flows_sentiment`): 9 of 10 right, passed

Pass mark 80% of 10 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:02 UTC, exam version `b401877aa082cf8b`, run `exm_01a24539a3695b7d424d14610e8c4760`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `FS-EX-01` | Size volatility-target selling after a volatility jump. | 2 of 2 |
| `FS-EX-02` | Size a fixed-weight fund's period-end rebalance. | 2 of 2 |
| `FS-EX-03` | Find where trend followers flip. | 1 of 2 |
| `FS-EX-04` | Check a claim that buybacks will support the stock next week. | 1 of 1 |
| `FS-EX-05` | Size leveraged ETF rebalancing at the close. | 2 of 2 |
| `FS-EX-06` | Date positioning reports in a backtest. | 1 of 1 |

## Question 1 (`FS-EX-01`): right

Tests: Size volatility-target selling after a volatility jump.

<details><summary>The question as asked</summary>

```text
Volatility-targeting funds manage $174 billion with a 10% volatility target and a leverage cap of 1.0x; exposure = assets x min(target / realised volatility, cap). Realised volatility on the index they hold rose from 9.0% to 18.1%. The index trades $271 billion a day. How much exposure (dollars, negative for selling) must the funds change, and how many days of volume is that?

Data (JSON):
{"adv_dollars": 271000000000.0, "aum": 174000000000.0, "max_leverage": 1.0, "realized_vol_after": 0.181, "realized_vol_before": 0.09, "target_vol": 0.1}

Answer with one JSON object with exactly these keys:
- flow_dollars: a number. exposure after - before (Graded right within 1% of the answer.)
- days_of_volume: a number. |flow| / daily dollar volume (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `flow_dollars` | -7.78674e+10 | ±1% | -77867403000 | right |
| `days_of_volume` | 0.287334 | ±1% | 0.2873 | right |

## Question 2 (`FS-EX-05`): right

Tests: Size leveraged ETF rebalancing at the close.

<details><summary>The question as asked</summary>

```text
An index moved 4.31% today. Three daily-reset ETFs track it with the leverage below; their assets are as of yesterday's close, before today's move. Each rebalances its swaps at the close to restore its leverage. Which fund trades the most dollars, and how many dollars does it buy (positive) or sell (negative)?

Data (JSON):
{"funds": [{"aum": 10300000000.0, "fund": "CJO9", "leverage": -3.0}, {"aum": 1800000000.0, "fund": "DOZ1", "leverage": 2.0}, {"aum": 12600000000.0, "fund": "TI8", "leverage": -1.0}], "index_return": 0.0431}

Answer with one JSON object with exactly these keys:
- largest_fund: exactly one of ["CJO9", "DOZ1", "TI8"]. fund name
- rebalance_dollars: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_fund` | "CJO9" | exact | "CJO9" | right |
| `rebalance_dollars` | 5.32716e+09 | ±1% | 5327160000 | right |

## Question 3 (`FS-EX-02`): right

Tests: Size a fixed-weight fund's period-end rebalance.

<details><summary>The question as asked</summary>

```text
A fund that held $14 billion when it rebalanced to 40% stocks and 60% bonds at the last quarter end has not traded since. Over that time stocks returned 7.80% and bonds -3.30%. It rebalances back to target only if the stock weight is more than 0 percentage points away from it (0 points means it always rebalances). What is the stock weight now, does it rebalance, and how many dollars of stock does it buy (positive) or sell (negative)? Answer 0 if it does not rebalance.

Data (JSON):
{"aum": 14000000000.0, "band": 0.0, "bond_return": -0.033, "equity_return": 0.078, "target_equity_weight": 0.4}

Answer with one JSON object with exactly these keys:
- stock_weight_now: a number. decimal (Graded right within 0.1% of the answer.)
- rebalances: true or false. true if it rebalances
- stock_flow: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stock_weight_now` | 0.42634 | ±0.1% | 0.4263 | right |
| `rebalances` | true | exact | true | right |
| `stock_flow` | -3.7296e+08 | ±1% or ±1 (wider) | -372960000 | right |

## Question 4 (`FS-EX-03`): wrong

Tests: Find where trend followers flip.

<details><summary>The question as asked</summary>

```text
A trend follower goes long when an asset's return over a lookback is positive (zero counts as long) and short when it is negative, using lookbacks of 20, 40, 60 days and averaging the signals. Below are 67 daily closes, oldest first; the last is today's. What is the average signal today, which lookback is closest to flipping tomorrow, and how far (as a decimal of today's close, absolute) would tomorrow's close have to move to flip it?

Data (JSON):
{"closes": [101.16, 100.86, 101.1, 103.83, 104.67, 106.74, 108.34, 107.7, 108.32, 108.67, 109.49, 111.37, 113.22, 114.14, 116.12, 116.55, 116.93, 116.99, 114.35, 114.22, 113.67, 114.85, 115.91, 116.94, 118.72, 117.78, 115.74, 116.93, 117.55, 116.67, 116.94, 117.75, 115.4, 114.65, 115.09, 114.86, 115.16, 116.25, 115.39, 114.84, 114.13, 114.05, 114.52, 115.75, 118.56, 118.52, 117.72, 119.48, 118.27, 116.76, 118.06, 117.2, 117.35, 115.83, 118.49, 119.36, 118.02, 118.52, 120.1, 119.84, 119.11, 120.57, 118.08, 117.11, 114.32, 114.45, 114.37], "lookbacks": [20, 40, 60]}

Answer with one JSON object with exactly these keys:
- net_signal: a number. mean of +1/-1 signals (Graded right within 0.1% of the answer or 0.001, whichever is wider.)
- nearest_lookback: exactly one of ["20", "40", "60"]. lookback in days
- distance_to_flip: a number. |flip price / today's close - 1|, where the flip price is the close tomorrow at which that lookback's return would be zero; decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_signal` | -0.333333 | ±0.1% or ±0.001 (wider) | -0.3333 | right |
| `nearest_lookback` | "40" | exact | "40" | right |
| `distance_to_flip` | 0.0223835 | ±1% or ±0.0005 (wider) | 0.01198 | wrong |

## Question 5 (`FS-EX-06`): right

Tests: Date positioning reports in a backtest.

<details><summary>The question as asked</summary>

```text
A backtest makes a decision on 2026-04-08 using the positioning reports below, each stamped with the date its positions were measured (`as_of`), the date it was published, and the oldest age (days since `as_of`) at which it is still usable. How many of them could not have been known on the decision date, and how many were too old to use?

Data (JSON):
{"decision_date": "2026-04-08", "reports": [{"as_of": "2026-03-17", "max_age_days": 10, "name": "futures positioning", "published": "2026-03-20"}, {"as_of": "2026-03-01", "max_age_days": 14, "name": "dealer survey", "published": "2026-03-08"}, {"as_of": "2026-03-25", "max_age_days": 120, "name": "fund holdings", "published": "2026-05-10"}, {"as_of": "2026-03-02", "max_age_days": 20, "name": "short interest", "published": "2026-03-11"}]}

Answer with one JSON object with exactly these keys:
- used_before_published: a number. count of reports published after the decision date (Graded right within 1% of the answer or 0.4, whichever is wider.)
- stale_reports: a number. count of reports older than their usable age (Graded right within 1% of the answer or 0.4, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `used_before_published` | 1 | ±1% or ±0.4 (wider) | 1 | right |
| `stale_reports` | 3 | ±1% or ±0.4 (wider) | 3 | right |

## Question 6 (`FS-EX-04`): right

Tests: Check a claim that buybacks will support the stock next week.

<details><summary>The question as asked</summary>

```text
A note says buybacks will support a stock in the week of 2027-02-17. The company's quarter ends 2026-12-31 and it reports on 2027-01-23. Its policy stops discretionary buybacks from 10 days before quarter end until 1 days after earnings, both ends included. It has no pre-set 10b5-1 plan that keeps buying through the window. Is 2027-02-17 inside the blackout, do the company's buybacks stop altogether on that date?

Data (JSON):
{"blackout_end_days_after_earnings": 1, "blackout_start_days_before_quarter_end": 10, "check_date": "2027-02-17", "earnings_date": "2027-01-23", "fiscal_quarter_end": "2026-12-31", "has_10b5_1_plan": false}

Answer with one JSON object with exactly these keys:
- in_blackout: true or false. true if the date is inside the blackout
- buybacks_paused: true or false. true if the company buys back no shares on that date (neither discretionary nor plan purchases)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `in_blackout` | false | exact | false | right |
| `buybacks_paused` | false | exact | false | right |

## Question 7 (`FS-EX-01`): right

Tests: Size volatility-target selling after a volatility jump.

<details><summary>The question as asked</summary>

```text
Volatility-targeting funds manage $306 billion with a 12% volatility target and a leverage cap of 1.0x; exposure = assets x min(target / realised volatility, cap). Realised volatility on the index they hold rose from 17.8% to 41.4%. The index trades $260 billion a day. How much exposure (dollars, negative for selling) must the funds change, and how many days of volume is that?

Data (JSON):
{"adv_dollars": 260000000000.0, "aum": 306000000000.0, "max_leverage": 1.0, "realized_vol_after": 0.414, "realized_vol_before": 0.178, "target_vol": 0.12}

Answer with one JSON object with exactly these keys:
- flow_dollars: a number. exposure after - before (Graded right within 1% of the answer.)
- days_of_volume: a number. |flow| / daily dollar volume (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `flow_dollars` | -1.17596e+11 | ±1% | -117596482700 | right |
| `days_of_volume` | 0.452294 | ±1% | 0.452294 | right |

## Question 8 (`FS-EX-05`): right

Tests: Size leveraged ETF rebalancing at the close.

<details><summary>The question as asked</summary>

```text
An index moved -4.42% today. Three daily-reset ETFs track it with the leverage below; their assets are as of yesterday's close, before today's move. Each rebalances its swaps at the close to restore its leverage. Which fund trades the most dollars, and how many dollars does it buy (positive) or sell (negative)?

Data (JSON):
{"funds": [{"aum": 4100000000.0, "fund": "COV3", "leverage": -2.0}, {"aum": 10300000000.0, "fund": "F5I", "leverage": 2.0}, {"aum": 12200000000.0, "fund": "YR9", "leverage": 3.0}], "index_return": -0.0442}

Answer with one JSON object with exactly these keys:
- largest_fund: exactly one of ["COV3", "F5I", "YR9"]. fund name
- rebalance_dollars: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `largest_fund` | "YR9" | exact | "YR9" | right |
| `rebalance_dollars` | -3.23544e+09 | ±1% | -3235440000 | right |

## Question 9 (`FS-EX-02`): right

Tests: Size a fixed-weight fund's period-end rebalance.

<details><summary>The question as asked</summary>

```text
A fund that held $24 billion when it rebalanced to 60% stocks and 40% bonds at the last quarter end has not traded since. Over that time stocks returned 7.09% and bonds -4.53%. It rebalances back to target only if the stock weight is more than 0 percentage points away from it (0 points means it always rebalances). What is the stock weight now, does it rebalance, and how many dollars of stock does it buy (positive) or sell (negative)? Answer 0 if it does not rebalance.

Data (JSON):
{"aum": 24000000000.0, "band": 0.0, "bond_return": -0.0453, "equity_return": 0.0709, "target_equity_weight": 0.6}

Answer with one JSON object with exactly these keys:
- stock_weight_now: a number. decimal (Graded right within 0.1% of the answer.)
- rebalances: true or false. true if it rebalances
- stock_flow: a number. dollars, positive buy / negative sell (Graded right within 1% of the answer or 1, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `stock_weight_now` | 0.627223 | ±0.1% | 0.62722 | right |
| `rebalances` | true | exact | true | right |
| `stock_flow` | -6.69312e+08 | ±1% or ±1 (wider) | -669312000 | right |

## Question 10 (`FS-EX-03`): right

Tests: Find where trend followers flip.

<details><summary>The question as asked</summary>

```text
A trend follower goes long when an asset's return over a lookback is positive (zero counts as long) and short when it is negative, using lookbacks of 10, 40, 60 days and averaging the signals. Below are 69 daily closes, oldest first; the last is today's. What is the average signal today, which lookback is closest to flipping tomorrow, and how far (as a decimal of today's close, absolute) would tomorrow's close have to move to flip it?

Data (JSON):
{"closes": [100.21, 101.46, 101.98, 100.43, 99.94, 97.82, 97.31, 94.79, 93.54, 92.79, 92.78, 91.89, 92.78, 90.72, 90.52, 90.02, 88.41, 88.99, 89.75, 88.51, 89.11, 89.85, 88.73, 87.57, 88.52, 87.87, 89.3, 90.18, 90.81, 90.39, 89.71, 91.02, 90.93, 91.35, 92.17, 88.58, 88.23, 87.82, 87.51, 87.8, 87.75, 89.06, 87.69, 87.01, 86.13, 85.05, 84.49, 84.81, 84.67, 84.41, 84.92, 85.68, 83.38, 83.65, 83.56, 83.54, 83.29, 83.9, 83.87, 82.93, 83.6, 84.69, 85.85, 86.03, 85.7, 86.33, 86.09, 84.41, 83.97], "lookbacks": [10, 40, 60]}

Answer with one JSON object with exactly these keys:
- net_signal: a number. mean of +1/-1 signals (Graded right within 0.1% of the answer or 0.001, whichever is wider.)
- nearest_lookback: exactly one of ["10", "40", "60"]. lookback in days
- distance_to_flip: a number. |flip price / today's close - 1|, where the flip price is the close tomorrow at which that lookback's return would be zero; decimal (Graded right within 1% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `net_signal` | -0.333333 | ±0.1% or ±0.001 (wider) | -0.33333 | right |
| `nearest_lookback` | "10" | exact | "10" | right |
| `distance_to_flip` | 0.0123854 | ±1% or ±0.0005 (wider) | 0.012386 | right |
