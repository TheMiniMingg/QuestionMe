# Macro and economics (`macro`): 20 of 20 right, passed

Pass mark 80% of 20 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:49 UTC, exam version `958b4878a20bdea1`, run `exm_01a245653e7f31a2db1786744b4712db`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MA-EX-01` | Decide whether a signal backtested on revised data survives on real-time vintages. | 2 of 2 |
| `MA-EX-02` | Read a release as surprise plus revisions. | 2 of 2 |
| `MA-EX-03` | Project bank reserves from the Treasury's cash plans and the Fed's balance sheet. | 2 of 2 |
| `MA-EX-04` | Turn a recession signal's history into lead times. | 3 of 3 |
| `MA-EX-05` | Read what fed funds futures price for a meeting. | 2 of 2 |
| `MA-EX-06` | Separate a base effect from current momentum. | 3 of 3 |
| `MA-EX-07` | Catch a seasonal move read as news. | 2 of 2 |
| `MA-EX-08` | Convert between nominal and real, and back out breakeven inflation. | 2 of 2 |
| `MA-EX-09` | Compute a Taylor-rule prescription and its sensitivity to inputs. | 2 of 2 |

## Question 1 (`MA-EX-06`): right

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.32, 100.834, 101.251, 101.622, 102.081, 102.605, 103.174, 103.507, 103.737, 104.218, 104.625, 106.764, 107.231, 107.645, 108.218, 108.53, 108.83, 109.342, 109.733, 110.044, 110.504, 110.994, 111.262, 111.652]}

Answer with one JSON object with exactly these keys:
- latest_yoy: a number. as a decimal (Graded right within 0.5% of the answer or 0.0001, whichever is wider.)
- previous_yoy: a number. last month's annual rate, as a decimal (Graded right within 0.5% of the answer or 0.0001, whichever is wider.)
- base_effect_share: a number. |dropped| / (|new| + |dropped|), as a decimal (Graded right within 2% of the answer or 0.01, whichever is wider.)
- annualized_3m: a number. (I_t / I_t-3)^4 - 1 (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- annualized_6m: a number. (I_t / I_t-6)^2 - 1 (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- mostly_base_effect: true or false. true if base_effect_share is above 0.5 (most of the move comes from the month dropping out)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `latest_yoy` | 0.0457832 | ±0.5% or ±0.0001 (wider) | 0.045784 | right |
| `previous_yoy` | 0.0634361 | ±0.5% or ±0.0001 (wider) | 0.063436 | right |
| `base_effect_share` | 0.852591 | ±2% or ±0.01 (wider) | 0.8526 | right |
| `annualized_3m` | 0.0422071 | ±1% or ±0.0005 (wider) | 0.0422 | right |
| `annualized_6m` | 0.0426991 | ±1% or ±0.0005 (wider) | 0.0427 | right |
| `mostly_base_effect` | true | exact | true | right |

## Question 2 (`MA-EX-04`): right

Tests: Turn a recession signal's history into lead times.

<details><summary>The question as asked</summary>

```text
A curve inversion signal fired on the dates below; recessions started on the event dates. Match each signal to the first event on or after it within 36 months; a signal with none is false. Measure lead times in months of 365.25/12 days.

Data (JSON):
{"event_dates": ["1985-04-01", "1993-12-01", "2002-11-01", "2010-05-01"], "signal_dates": ["1984-04-01", "1992-11-01", "2001-01-01", "2004-02-01", "2009-11-01", "2014-10-01"]}

Answer with one JSON object with exactly these keys:
- min_lead_months: a number. months (Graded right within 1% of the answer.)
- median_lead_months: a number. months (Graded right within 1% of the answer.)
- max_lead_months: a number. months (Graded right within 1% of the answer.)
- false_signals: a list of every option that applies (possibly empty) from ["1984-04-01", "1992-11-01", "2001-01-01", "2004-02-01", "2009-11-01", "2014-10-01"]. signals with no event within 36 months
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_lead_months` | 5.94661 | ±1% | 5.947 | right |
| `median_lead_months` | 12.4846 | ±1% | 12.485 | right |
| `max_lead_months` | 21.9795 | ±1% | 21.979 | right |
| `false_signals` | ["2004-02-01", "2014-10-01"] | exact set | ["2004-02-01", "2014-10-01"] | right |

## Question 3 (`MA-EX-01`): right

Tests: Decide whether a signal backtested on revised data survives on real-time vintages.

<details><summary>The question as asked</summary>

```text
A rule goes long when a monthly indicator is above 0.125. Its backtest was run on today's revised values. The data give each month's first release and its latest revised value. Revisions are latest minus first release.

Data (JSON):
{"first_release": [0.38, 0.17, -0.16, 0.17, -0.05, -0.04, 0.41, 0.35, 0.13, 0.27, -0.04, 0.27, 0.56, -0.46, 0.05, 0.16, 0.18, -0.18], "latest": [0.19, -0.12, -0.15, 0.19, -0.3, -0.46, 0.35, 0.04, -0.12, 0.13, 0.17, -0.08, -0.02, -0.8, 0.08, 0.09, 0.17, -0.18], "periods": ["2017-01", "2017-02", "2017-03", "2017-04", "2017-05", "2017-06", "2017-07", "2017-08", "2017-09", "2017-10", "2017-11", "2017-12", "2018-01", "2018-02", "2018-03", "2018-04", "2018-05", "2018-06"]}

Answer with one JSON object with exactly these keys:
- mean_revision: a number. average revision, in the indicator's units (Graded right within 1% of the answer or 0.002, whichever is wider.)
- signal_flips: a number. months where the rule's signal differs between the two vintages (Graded right within 1% of the answer or 0.5, whichever is wider.)
- flipped_periods: a list of every option that applies (possibly empty) from ["2017-01", "2017-02", "2017-03", "2017-04", "2017-05", "2017-06", "2017-07", "2017-08", "2017-09", "2017-10", "2017-11", "2017-12", "2018-01", "2018-02", "2018-03", "2018-04", "2018-05", "2018-06"]. the months whose signal differs between the two vintages
- backtest_overstates_live_signal: true or false. true if the backtest used signals that were not known in real time
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_revision` | -0.166111 | ±1% or ±0.002 (wider) | -0.1661 | right |
| `signal_flips` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `flipped_periods` | ["2017-02", "2017-08", "2017-09", "2017-11", "2017-12", "2018-01", "2018-04"] | exact set | ["2017-02", "2017-08", "2017-09", "2017-11", "2017-12", "2018-01", "2018-04"] | right |
| `backtest_overstates_live_signal` | true | exact | true | right |

## Question 4 (`MA-EX-03`): right

Tests: Project bank reserves from the Treasury's cash plans and the Fed's balance sheet.

<details><summary>The question as asked</summary>

```text
Using the central bank balance sheet identity, reserves = total assets - currency - Treasury General Account - reverse repo - other liabilities and capital. The planned changes apply over the next quarter (billions).

Data (JSON):
{"asset_change": -61, "currency": 2319, "currency_change": 31, "other_liabilities": 244, "reverse_repo": 1409, "reverse_repo_change": -8, "tga_change": -136, "total_assets": 7810, "treasury_general_account": 408}

Answer with one JSON object with exactly these keys:
- reserves_now: a number. billions (Graded right within 0.1% of the answer.)
- reserves_projected: a number. billions, after the planned changes (Graded right within 0.1% of the answer.)
- reserve_change_share: a number. change over current reserves, as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reserves_now` | 3430 | ±0.1% | 3430 | right |
| `reserves_projected` | 3482 | ±0.1% | 3482 | right |
| `reserve_change_share` | 0.0151603 | ±1% or ±0.001 (wider) | 0.01516 | right |

## Question 5 (`MA-EX-05`): right

Tests: Read what fed funds futures price for a meeting.

<details><summary>The question as asked</summary>

```text
Fed funds futures: the month before the meeting settles at 98.25, the meeting month at 98.273 (price = 100 - average rate in percent). The decision is on day 12 of a 28-day month and the old rate holds through that day. Take the rate before the meeting from the prior month's contract.

Answer with one JSON object with exactly these keys:
- post_meeting_rate: a number. implied rate after the meeting, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- implied_change_bp: a number. post-meeting minus pre-meeting rate, in bp (Graded right within 2% of the answer or 0.3, whichever is wider.)
- implied_move_probability: a number. implied change over 25bp (negative for a cut) (Graded right within 2% of the answer or 0.012, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `post_meeting_rate` | 0.0170975 | ±0.2% or ±2e-05 (wider) | 0.0170975 | right |
| `implied_change_bp` | -4.025 | ±2% or ±0.3 (wider) | -4.025 | right |
| `implied_move_probability` | -0.161 | ±2% or ±0.012 (wider) | -0.161 | right |

## Question 6 (`MA-EX-08`): right

Tests: Convert between nominal and real, and back out breakeven inflation.

<details><summary>The question as asked</summary>

```text
Nominal GDP grew 10.62% over a year in which prices rose 6.25%. Separately, a nominal bond yields 5.39% and an inflation-linked bond of the same maturity yields 4.09% real. All rates are annually compounded.

Answer with one JSON object with exactly these keys:
- real_growth: a number. exact real growth, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- approximation_error: a number. (nominal - inflation) minus the exact real growth (Graded right within 2% of the answer or 2e-05, whichever is wider.)
- breakeven_inflation: a number. exact breakeven inflation, as a decimal (Graded right within 0.5% of the answer or 2e-05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `real_growth` | 0.0411294 | ±0.2% or ±2e-05 (wider) | 0.0411294 | right |
| `approximation_error` | 0.00257059 | ±2% or ±2e-05 (wider) | 0.0025706 | right |
| `breakeven_inflation` | 0.0124892 | ±0.5% or ±2e-05 (wider) | 0.0124892 | right |

## Question 7 (`MA-EX-02`): right

Tests: Read a release as surprise plus revisions.

<details><summary>The question as asked</summary>

```text
A monthly release came in at 2347.5 against a consensus of 2341.0. The two previous months were revised by -3.7 and -73.5. The history lists past surprises (actual minus consensus); standardise with their sample standard deviation.

Data (JSON):
{"surprise_history": [6.2, 91.9, -15.2, 12.7, -39.8, -38.3, 62.4, -46.8, -62.6, 25.2, -35.6, 21.9, -11.2, -24.1, -63.4, -24.4, -145.4, 34.0]}

Answer with one JSON object with exactly these keys:
- headline_surprise: a number. actual minus consensus (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- standardized_surprise: a number. surprise over the standard deviation of past ones (Graded right within 1% of the answer or 0.002, whichever is wider.)
- net_prior_revision: a number. sum of the revisions to earlier months (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- revisions_outweigh_headline: true or false. true if the net revision is larger in size than the surprise
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `headline_surprise` | 6.5 | ±0.1% or ±0.01 (wider) | 6.5 | right |
| `standardized_surprise` | 0.121834 | ±1% or ±0.002 (wider) | 0.1218 | right |
| `net_prior_revision` | -77.2 | ±0.1% or ±0.01 (wider) | -77.2 | right |
| `revisions_outweigh_headline` | true | exact | true | right |

## Question 8 (`MA-EX-07`): right

Tests: Catch a seasonal move read as news.

<details><summary>The question as asked</summary>

```text
An unadjusted monthly series is listed below, oldest first; the first value is for Sep. A note reads the latest month's (Sep) change as news. Work in log changes. The typical seasonal move is the average change in that calendar month in earlier years minus the average change across all months before the latest one.

Data (JSON):
{"values": [102.29, 100.19, 98.55, 97.11, 96.36, 97.19, 99.28, 101.14, 104.52, 105.52, 106.14, 105.89, 105.24, 102.47, 101.17, 99.74, 99.48, 100.11, 102.44, 104.81, 106.85, 109.72, 109.7, 108.71, 107.34, 106.42, 103.0, 101.98, 102.22, 102.96, 105.23, 106.95, 109.82, 111.84, 112.01, 112.28, 110.54, 108.3, 107.12, 105.44, 104.61, 106.24, 107.73, 110.98, 113.38, 114.71, 115.89, 115.72, 113.63, 111.88, 109.44, 108.03, 107.93, 109.4, 110.5, 113.14, 116.4, 117.86, 118.68, 118.32, 116.63, 114.41, 112.79, 110.56, 110.39, 112.18, 113.08, 116.51, 119.52, 120.81, 121.75, 121.56, 119.9]}

Answer with one JSON object with exactly these keys:
- typical_seasonal_change: a number. log change (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- adjusted_change: a number. latest log change minus the typical seasonal move (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- seasonal_share_of_change: a number. typical seasonal move over the latest change (Graded right within 3% of the answer or 0.02, whichever is wider.)
- mostly_seasonal: true or false. true if the usual seasonal move explains more than half the change
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `typical_seasonal_change` | -0.015845 | ±2% or ±0.0005 (wider) | -0.015845 | right |
| `adjusted_change` | 0.00209508 | ±2% or ±0.0005 (wider) | 0.002096 | right |
| `seasonal_share_of_change` | 1.15237 | ±3% or ±0.02 (wider) | 1.1524 | right |
| `mostly_seasonal` | true | exact | true | right |

## Question 9 (`MA-EX-09`): right

Tests: Compute a Taylor-rule prescription and its sensitivity to inputs.

<details><summary>The question as asked</summary>

```text
Use the Taylor (1993) rule: rate = neutral real rate + inflation + 0.5 x (inflation - target) + 0.5 x output gap. Report the prescription at the central inputs and the lowest and highest across the ranges given (inflation held at its value).

Data (JSON):
{"gap_weight": 0.5, "inflation": 0.0562, "inflation_target": 0.02, "inflation_weight": 0.5, "neutral_rate_range": [0.0034, 0.0057], "neutral_real_rate": 0.0046, "output_gap": 0.0251, "output_gap_range": [0.0232, 0.0267]}

Answer with one JSON object with exactly these keys:
- prescription: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_low: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_high: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- range_over_50bp: true or false. true if the input ranges move the prescription by more than 50bp
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `prescription` | 0.09145 | ±0.2% or ±5e-05 (wider) | 0.09145 | right |
| `prescription_low` | 0.0893 | ±0.2% or ±5e-05 (wider) | 0.0893 | right |
| `prescription_high` | 0.09335 | ±0.2% or ±5e-05 (wider) | 0.09335 | right |
| `range_over_50bp` | false | exact | false | right |

## Question 10 (`MA-EX-06`): right

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.413, 100.655, 100.915, 101.167, 101.398, 101.614, 102.025, 102.341, 102.646, 102.927, 103.202, 105.483, 105.814, 106.101, 106.273, 106.432, 106.643, 107.023, 107.361, 107.541, 107.764, 108.034, 108.331, 108.698]}

Answer with one JSON object with exactly these keys:
- latest_yoy: a number. as a decimal (Graded right within 0.5% of the answer or 0.0001, whichever is wider.)
- previous_yoy: a number. last month's annual rate, as a decimal (Graded right within 0.5% of the answer or 0.0001, whichever is wider.)
- base_effect_share: a number. |dropped| / (|new| + |dropped|), as a decimal (Graded right within 2% of the answer or 0.01, whichever is wider.)
- annualized_3m: a number. (I_t / I_t-3)^4 - 1 (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- annualized_6m: a number. (I_t / I_t-6)^2 - 1 (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- mostly_base_effect: true or false. true if base_effect_share is above 0.5 (most of the move comes from the month dropping out)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `latest_yoy` | 0.0304788 | ±0.5% or ±0.0001 (wider) | 0.03048 | right |
| `previous_yoy` | 0.0496986 | ±0.5% or ±0.0001 (wider) | 0.0497 | right |
| `base_effect_share` | 0.866024 | ±2% or ±0.01 (wider) | 0.866 | right |
| `annualized_3m` | 0.0351217 | ±1% or ±0.0005 (wider) | 0.0351 | right |
| `annualized_6m` | 0.0315466 | ±1% or ±0.0005 (wider) | 0.0316 | right |
| `mostly_base_effect` | true | exact | true | right |

## Question 11 (`MA-EX-04`): right

Tests: Turn a recession signal's history into lead times.

<details><summary>The question as asked</summary>

```text
A curve inversion signal fired on the dates below; recessions started on the event dates. Match each signal to the first event on or after it within 36 months; a signal with none is false. Measure lead times in months of 365.25/12 days.

Data (JSON):
{"event_dates": ["1978-06-01", "1984-07-01", "1993-11-01"], "signal_dates": ["1977-02-01", "1982-10-01", "1992-07-01", "1999-12-01"]}

Answer with one JSON object with exactly these keys:
- min_lead_months: a number. months (Graded right within 1% of the answer.)
- median_lead_months: a number. months (Graded right within 1% of the answer.)
- max_lead_months: a number. months (Graded right within 1% of the answer.)
- false_signals: a list of every option that applies (possibly empty) from ["1977-02-01", "1982-10-01", "1992-07-01", "1999-12-01"]. signals with no event within 36 months
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_lead_months` | 15.9343 | ±1% | 15.934 | right |
| `median_lead_months` | 16.0329 | ±1% | 16.033 | right |
| `max_lead_months` | 20.9938 | ±1% | 20.994 | right |
| `false_signals` | ["1999-12-01"] | exact set | ["1999-12-01"] | right |

## Question 12 (`MA-EX-01`): right

Tests: Decide whether a signal backtested on revised data survives on real-time vintages.

<details><summary>The question as asked</summary>

```text
A rule goes long when a monthly indicator is above -0.105. Its backtest was run on today's revised values. The data give each month's first release and its latest revised value. Revisions are latest minus first release.

Data (JSON):
{"first_release": [-0.07, 0.06, 0.39, 0.63, 0.54, -0.15, 0.16, 0.09, -0.36, -0.33, 0.08, -0.51, -0.56, -0.12, -0.5, 0.5, 0.02, -0.18, -0.38, 0.64, -0.09, 0.33, -0.25], "latest": [-0.34, 0.13, 0.16, 0.69, 0.35, 0.07, 0.16, 0.45, -0.74, -0.24, 0.38, -0.41, -0.64, -0.25, -0.44, 0.48, -0.18, -0.03, -0.4, 0.66, -0.12, 0.48, -0.4], "periods": ["2014-01", "2014-02", "2014-03", "2014-04", "2014-05", "2014-06", "2014-07", "2014-08", "2014-09", "2014-10", "2014-11", "2014-12", "2015-01", "2015-02", "2015-03", "2015-04", "2015-05", "2015-06", "2015-07", "2015-08", "2015-09", "2015-10", "2015-11"]}

Answer with one JSON object with exactly these keys:
- mean_revision: a number. average revision, in the indicator's units (Graded right within 1% of the answer or 0.002, whichever is wider.)
- signal_flips: a number. months where the rule's signal differs between the two vintages (Graded right within 1% of the answer or 0.5, whichever is wider.)
- flipped_periods: a list of every option that applies (possibly empty) from ["2014-01", "2014-02", "2014-03", "2014-04", "2014-05", "2014-06", "2014-07", "2014-08", "2014-09", "2014-10", "2014-11", "2014-12", "2015-01", "2015-02", "2015-03", "2015-04", "2015-05", "2015-06", "2015-07", "2015-08", "2015-09", "2015-10", "2015-11"]. the months whose signal differs between the two vintages
- backtest_overstates_live_signal: true or false. true if the backtest used signals that were not known in real time
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_revision` | -0.00521739 | ±1% or ±0.002 (wider) | -0.00522 | right |
| `signal_flips` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `flipped_periods` | ["2014-01", "2014-06", "2015-05", "2015-06", "2015-09"] | exact set | ["2014-01", "2014-06", "2015-05", "2015-06", "2015-09"] | right |
| `backtest_overstates_live_signal` | true | exact | true | right |

## Question 13 (`MA-EX-03`): right

Tests: Project bank reserves from the Treasury's cash plans and the Fed's balance sheet.

<details><summary>The question as asked</summary>

```text
Using the central bank balance sheet identity, reserves = total assets - currency - Treasury General Account - reverse repo - other liabilities and capital. The planned changes apply over the next quarter (billions).

Data (JSON):
{"asset_change": -527, "currency": 2177, "currency_change": 58, "other_liabilities": 208, "reverse_repo": 538, "reverse_repo_change": -215, "tga_change": -165, "total_assets": 6606, "treasury_general_account": 370}

Answer with one JSON object with exactly these keys:
- reserves_now: a number. billions (Graded right within 0.1% of the answer.)
- reserves_projected: a number. billions, after the planned changes (Graded right within 0.1% of the answer.)
- reserve_change_share: a number. change over current reserves, as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reserves_now` | 3313 | ±0.1% | 3313 | right |
| `reserves_projected` | 3108 | ±0.1% | 3108 | right |
| `reserve_change_share` | -0.0618775 | ±1% or ±0.001 (wider) | -0.06188 | right |

## Question 14 (`MA-EX-05`): right

Tests: Read what fed funds futures price for a meeting.

<details><summary>The question as asked</summary>

```text
Fed funds futures: the month before the meeting settles at 99.0, the meeting month at 98.989 (price = 100 - average rate in percent). The decision is on day 23 of a 31-day month and the old rate holds through that day. Take the rate before the meeting from the prior month's contract.

Answer with one JSON object with exactly these keys:
- post_meeting_rate: a number. implied rate after the meeting, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- implied_change_bp: a number. post-meeting minus pre-meeting rate, in bp (Graded right within 2% of the answer or 0.3, whichever is wider.)
- implied_move_probability: a number. implied change over 25bp (negative for a cut) (Graded right within 2% of the answer or 0.012, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `post_meeting_rate` | 0.0104262 | ±0.2% or ±2e-05 (wider) | 0.0104262 | right |
| `implied_change_bp` | 4.2625 | ±2% or ±0.3 (wider) | 4.2625 | right |
| `implied_move_probability` | 0.1705 | ±2% or ±0.012 (wider) | 0.1705 | right |

## Question 15 (`MA-EX-08`): right

Tests: Convert between nominal and real, and back out breakeven inflation.

<details><summary>The question as asked</summary>

```text
Nominal GDP grew 3.66% over a year in which prices rose 7.05%. Separately, a nominal bond yields 5.53% and an inflation-linked bond of the same maturity yields 3.43% real. All rates are annually compounded.

Answer with one JSON object with exactly these keys:
- real_growth: a number. exact real growth, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- approximation_error: a number. (nominal - inflation) minus the exact real growth (Graded right within 2% of the answer or 2e-05, whichever is wider.)
- breakeven_inflation: a number. exact breakeven inflation, as a decimal (Graded right within 0.5% of the answer or 2e-05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `real_growth` | -0.0316674 | ±0.2% or ±2e-05 (wider) | -0.0316674 | right |
| `approximation_error` | -0.00223255 | ±2% or ±2e-05 (wider) | -0.0022326 | right |
| `breakeven_inflation` | 0.0203036 | ±0.5% or ±2e-05 (wider) | 0.0203036 | right |

## Question 16 (`MA-EX-02`): right

Tests: Read a release as surprise plus revisions.

<details><summary>The question as asked</summary>

```text
A monthly release came in at 443.0 against a consensus of 445.3. The two previous months were revised by 3.8 and -15.4. The history lists past surprises (actual minus consensus); standardise with their sample standard deviation.

Data (JSON):
{"surprise_history": [-7.8, -2.6, 12.2, 2.5, 2.6, -1.5, -3.5, 8.2, 5.1, 14.1, -8.5, 34.8]}

Answer with one JSON object with exactly these keys:
- headline_surprise: a number. actual minus consensus (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- standardized_surprise: a number. surprise over the standard deviation of past ones (Graded right within 1% of the answer or 0.002, whichever is wider.)
- net_prior_revision: a number. sum of the revisions to earlier months (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- revisions_outweigh_headline: true or false. true if the net revision is larger in size than the surprise
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `headline_surprise` | -2.3 | ±0.1% or ±0.01 (wider) | -2.3 | right |
| `standardized_surprise` | -0.193031 | ±1% or ±0.002 (wider) | -0.193 | right |
| `net_prior_revision` | -11.6 | ±0.1% or ±0.01 (wider) | -11.6 | right |
| `revisions_outweigh_headline` | true | exact | true | right |

## Question 17 (`MA-EX-07`): right

Tests: Catch a seasonal move read as news.

<details><summary>The question as asked</summary>

```text
An unadjusted monthly series is listed below, oldest first; the first value is for Jan. A note reads the latest month's (Jan) change as news. Work in log changes. The typical seasonal move is the average change in that calendar month in earlier years minus the average change across all months before the latest one.

Data (JSON):
{"values": [96.26, 93.96, 92.77, 94.17, 97.25, 101.34, 106.69, 109.17, 109.85, 109.22, 106.88, 103.23, 99.23, 97.02, 96.8, 98.15, 102.17, 106.39, 110.33, 113.11, 115.05, 113.3, 111.33, 107.33, 103.8, 101.28, 100.95, 102.62, 104.94, 111.15, 114.2, 117.8, 119.36, 118.02, 114.46, 111.92, 106.8, 104.68, 105.01, 105.87, 109.39, 114.3, 118.54, 122.67, 123.79, 122.49, 119.34, 115.28, 110.85, 108.82, 107.91, 109.9, 113.53, 118.49, 124.47, 125.9, 128.03, 126.98, 123.84, 119.61, 114.73]}

Answer with one JSON object with exactly these keys:
- typical_seasonal_change: a number. log change (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- adjusted_change: a number. latest log change minus the typical seasonal move (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- seasonal_share_of_change: a number. typical seasonal move over the latest change (Graded right within 3% of the answer or 0.02, whichever is wider.)
- mostly_seasonal: true or false. true if the usual seasonal move explains more than half the change
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `typical_seasonal_change` | -0.0434245 | ±2% or ±0.0005 (wider) | -0.04342 | right |
| `adjusted_change` | 0.00176961 | ±2% or ±0.0005 (wider) | 0.00177 | right |
| `seasonal_share_of_change` | 1.04248 | ±3% or ±0.02 (wider) | 1.0425 | right |
| `mostly_seasonal` | true | exact | true | right |

## Question 18 (`MA-EX-09`): right

Tests: Compute a Taylor-rule prescription and its sensitivity to inputs.

<details><summary>The question as asked</summary>

```text
Use the Taylor (1993) rule: rate = neutral real rate + inflation + 0.5 x (inflation - target) + 0.5 x output gap. Report the prescription at the central inputs and the lowest and highest across the ranges given (inflation held at its value).

Data (JSON):
{"gap_weight": 0.5, "inflation": 0.0573, "inflation_target": 0.02, "inflation_weight": 0.5, "neutral_rate_range": [0.0087, 0.0112], "neutral_real_rate": 0.01, "output_gap": -0.0356, "output_gap_range": [-0.0373, -0.0348]}

Answer with one JSON object with exactly these keys:
- prescription: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_low: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_high: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- range_over_50bp: true or false. true if the input ranges move the prescription by more than 50bp
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `prescription` | 0.06815 | ±0.2% or ±5e-05 (wider) | 0.06815 | right |
| `prescription_low` | 0.066 | ±0.2% or ±5e-05 (wider) | 0.066 | right |
| `prescription_high` | 0.06975 | ±0.2% or ±5e-05 (wider) | 0.06975 | right |
| `range_over_50bp` | false | exact | false | right |

## Question 19 (`MA-EX-06`): right

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.319, 100.555, 100.661, 100.755, 100.737, 100.982, 100.995, 101.127, 101.314, 101.507, 101.595, 101.541, 101.611, 101.546, 101.627, 101.906, 102.105, 102.178, 102.274, 102.34, 102.487, 102.405, 102.6, 102.122]}

Answer with one JSON object with exactly these keys:
- latest_yoy: a number. as a decimal (Graded right within 0.5% of the answer or 0.0001, whichever is wider.)
- previous_yoy: a number. last month's annual rate, as a decimal (Graded right within 0.5% of the answer or 0.0001, whichever is wider.)
- base_effect_share: a number. |dropped| / (|new| + |dropped|), as a decimal (Graded right within 2% of the answer or 0.01, whichever is wider.)
- annualized_3m: a number. (I_t / I_t-3)^4 - 1 (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- annualized_6m: a number. (I_t / I_t-6)^2 - 1 (Graded right within 1% of the answer or 0.0005, whichever is wider.)
- mostly_base_effect: true or false. true if base_effect_share is above 0.5 (most of the move comes from the month dropping out)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `latest_yoy` | 0.00572183 | ±0.5% or ±0.0001 (wider) | 0.005722 | right |
| `previous_yoy` | 0.00989222 | ±0.5% or ±0.0001 (wider) | 0.009892 | right |
| `base_effect_share` | 0.102215 | ±2% or ±0.01 (wider) | 0.1022 | right |
| `annualized_3m` | -0.0141698 | ±1% or ±0.0005 (wider) | -0.014172 | right |
| `annualized_6m` | -0.00109583 | ±1% or ±0.0005 (wider) | -0.001095 | right |
| `mostly_base_effect` | false | exact | false | right |

## Question 20 (`MA-EX-04`): right

Tests: Turn a recession signal's history into lead times.

<details><summary>The question as asked</summary>

```text
A curve inversion signal fired on the dates below; recessions started on the event dates. Match each signal to the first event on or after it within 36 months; a signal with none is false. Measure lead times in months of 365.25/12 days.

Data (JSON):
{"event_dates": ["1994-08-01", "2002-02-01", "2008-12-01", "2016-02-01", "2024-07-01"], "signal_dates": ["1992-08-01", "1995-03-01", "2000-05-01", "2008-01-01", "2014-09-01", "2022-08-01", "2030-04-01"]}

Answer with one JSON object with exactly these keys:
- min_lead_months: a number. months (Graded right within 1% of the answer.)
- median_lead_months: a number. months (Graded right within 1% of the answer.)
- max_lead_months: a number. months (Graded right within 1% of the answer.)
- false_signals: a list of every option that applies (possibly empty) from ["1992-08-01", "1995-03-01", "2000-05-01", "2008-01-01", "2014-09-01", "2022-08-01", "2030-04-01"]. signals with no event within 36 months
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_lead_months` | 11.0062 | ±1% | 11.006 | right |
| `median_lead_months` | 21.0595 | ±1% | 21.059 | right |
| `max_lead_months` | 23.9836 | ±1% | 23.984 | right |
| `false_signals` | ["1995-03-01", "2030-04-01"] | exact set | ["1995-03-01", "2030-04-01"] | right |
