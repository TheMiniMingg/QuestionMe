# Macro and economics (`macro`): 18 of 20 right, passed

Pass mark 80% of 20 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:10 UTC, exam version `958b4878a20bdea1`, run `exm_01a24540e7fe974050a53d8855feb7db`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MA-EX-01` | Decide whether a signal backtested on revised data survives on real-time vintages. | 2 of 3 |
| `MA-EX-02` | Read a release as surprise plus revisions. | 2 of 2 |
| `MA-EX-03` | Project bank reserves from the Treasury's cash plans and the Fed's balance sheet. | 2 of 2 |
| `MA-EX-04` | Turn a recession signal's history into lead times. | 2 of 2 |
| `MA-EX-05` | Read what fed funds futures price for a meeting. | 2 of 2 |
| `MA-EX-06` | Separate a base effect from current momentum. | 2 of 3 |
| `MA-EX-07` | Catch a seasonal move read as news. | 2 of 2 |
| `MA-EX-08` | Convert between nominal and real, and back out breakeven inflation. | 2 of 2 |
| `MA-EX-09` | Compute a Taylor-rule prescription and its sensitivity to inputs. | 2 of 2 |

## Question 1 (`MA-EX-06`): right

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.237, 100.48, 100.733, 100.845, 101.141, 101.237, 101.299, 101.396, 101.495, 101.881, 102.254, 102.37, 102.829, 103.035, 103.388, 103.684, 103.937, 104.246, 104.498, 104.796, 104.882, 105.125, 105.536, 105.146]}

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
| `latest_yoy` | 0.0271173 | ±0.5% or ±0.0001 (wider) | 0.027117 | right |
| `previous_yoy` | 0.0320965 | ±0.5% or ±0.0001 (wider) | 0.032096 | right |
| `base_effect_share` | 0.234445 | ±2% or ±0.01 (wider) | 0.2344 | right |
| `annualized_3m` | 0.0101065 | ±1% or ±0.0005 (wider) | 0.010106 | right |
| `annualized_6m` | 0.0173414 | ±1% or ±0.0005 (wider) | 0.017342 | right |
| `mostly_base_effect` | false | exact | false | right |

## Question 2 (`MA-EX-01`): right

Tests: Decide whether a signal backtested on revised data survives on real-time vintages.

<details><summary>The question as asked</summary>

```text
A rule goes long when a monthly indicator is above 0.145. Its backtest was run on the values as first released. The data give each month's first release and its latest revised value. Revisions are latest minus first release.

Data (JSON):
{"first_release": [0.63, 0.54, 0.12, 0.06, 0.38, 0.28, 0.54, -0.61, 0.06, 0.36, -0.15, 0.52, 0.05, 0.01, -0.3, 0.29, 0.69, 0.4, 0.54, -0.18, 0.26, 0.25, 0.29, 0.06, -0.22], "latest": [0.81, 0.47, 0.21, -0.33, 0.33, 0.14, 0.61, -0.81, -0.07, 0.4, -0.03, 0.6, -0.19, 0.35, -0.45, 0.52, 0.55, 0.29, 0.39, -0.31, 0.06, 0.23, 0.15, 0.24, -0.26], "periods": ["2015-01", "2015-02", "2015-03", "2015-04", "2015-05", "2015-06", "2015-07", "2015-08", "2015-09", "2015-10", "2015-11", "2015-12", "2016-01", "2016-02", "2016-03", "2016-04", "2016-05", "2016-06", "2016-07", "2016-08", "2016-09", "2016-10", "2016-11", "2016-12", "2017-01"]}

Answer with one JSON object with exactly these keys:
- mean_revision: a number. average revision, in the indicator's units (Graded right within 1% of the answer or 0.002, whichever is wider.)
- signal_flips: a number. months where the rule's signal differs between the two vintages (Graded right within 1% of the answer or 0.5, whichever is wider.)
- flipped_periods: a list of every option that applies (possibly empty) from ["2015-01", "2015-02", "2015-03", "2015-04", "2015-05", "2015-06", "2015-07", "2015-08", "2015-09", "2015-10", "2015-11", "2015-12", "2016-01", "2016-02", "2016-03", "2016-04", "2016-05", "2016-06", "2016-07", "2016-08", "2016-09", "2016-10", "2016-11", "2016-12", "2017-01"]. the months whose signal differs between the two vintages
- backtest_overstates_live_signal: true or false. true if the backtest used signals that were not known in real time
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_revision` | -0.0388 | ±1% or ±0.002 (wider) | -0.0388 | right |
| `signal_flips` | 5 | ±1% or ±0.5 (wider) | 5 | right |
| `flipped_periods` | ["2015-03", "2015-06", "2016-02", "2016-09", "2016-12"] | exact set | ["2015-03", "2015-06", "2016-02", "2016-09", "2016-12"] | right |
| `backtest_overstates_live_signal` | false | exact | false | right |

## Question 3 (`MA-EX-02`): right

Tests: Read a release as surprise plus revisions.

<details><summary>The question as asked</summary>

```text
A monthly release came in at 213.9 against a consensus of 191.7. The two previous months were revised by -0.8 and -2.3. The history lists past surprises (actual minus consensus); standardise with their sample standard deviation.

Data (JSON):
{"surprise_history": [-7.0, 13.5, 1.7, -6.2, -9.0, 4.0, 0.9, -6.8, -16.3, -10.3, 6.4, 1.7, -8.5, 0.1, 4.5, -20.5, 15.0, 10.5, -3.2, -3.8]}

Answer with one JSON object with exactly these keys:
- headline_surprise: a number. actual minus consensus (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- standardized_surprise: a number. surprise over the standard deviation of past ones (Graded right within 1% of the answer or 0.002, whichever is wider.)
- net_prior_revision: a number. sum of the revisions to earlier months (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- revisions_outweigh_headline: true or false. true if the net revision is larger in size than the surprise
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `headline_surprise` | 22.2 | ±0.1% or ±0.01 (wider) | 22.2 | right |
| `standardized_surprise` | 2.38261 | ±1% or ±0.002 (wider) | 2.3824 | right |
| `net_prior_revision` | -3.1 | ±0.1% or ±0.01 (wider) | -3.1 | right |
| `revisions_outweigh_headline` | false | exact | false | right |

## Question 4 (`MA-EX-05`): right

Tests: Read what fed funds futures price for a meeting.

<details><summary>The question as asked</summary>

```text
Fed funds futures: the month before the meeting settles at 95.0, the meeting month at 95.0 (price = 100 - average rate in percent). The decision is on day 17 of a 30-day month and the old rate holds through that day. Take the rate before the meeting from the prior month's contract.

Answer with one JSON object with exactly these keys:
- post_meeting_rate: a number. implied rate after the meeting, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- implied_change_bp: a number. post-meeting minus pre-meeting rate, in bp (Graded right within 2% of the answer or 0.3, whichever is wider.)
- implied_move_probability: a number. implied change over 25bp (negative for a cut) (Graded right within 2% of the answer or 0.012, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `post_meeting_rate` | 0.05 | ±0.2% or ±2e-05 (wider) | 0.05 | right |
| `implied_change_bp` | 0 | ±2% or ±0.3 (wider) | 0 | right |
| `implied_move_probability` | 0 | ±2% or ±0.012 (wider) | 0 | right |

## Question 5 (`MA-EX-07`): right

Tests: Catch a seasonal move read as news.

<details><summary>The question as asked</summary>

```text
An unadjusted monthly series is listed below, oldest first; the first value is for Nov. A note reads the latest month's (Nov) change as news. Work in log changes. The typical seasonal move is the average change in that calendar month in earlier years minus the average change across all months before the latest one.

Data (JSON):
{"values": [103.15, 105.4, 107.02, 106.82, 104.59, 101.41, 99.31, 97.37, 96.36, 96.49, 99.61, 102.27, 106.67, 109.65, 111.64, 110.76, 108.0, 105.34, 103.22, 99.39, 99.1, 101.14, 102.88, 106.06, 110.23, 112.62, 114.84, 114.1, 112.47, 108.42, 106.8, 103.61, 103.18, 103.61, 107.26, 110.16, 114.51, 116.58, 118.65, 118.19, 116.56, 112.86, 109.74, 107.27, 106.07, 107.31, 110.66, 113.76, 119.09, 121.95, 122.71, 122.06, 121.2, 117.75, 112.74, 111.14, 110.95, 111.39, 114.06, 118.66, 123.98]}

Answer with one JSON object with exactly these keys:
- typical_seasonal_change: a number. log change (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- adjusted_change: a number. latest log change minus the typical seasonal move (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- seasonal_share_of_change: a number. typical seasonal move over the latest change (Graded right within 3% of the answer or 0.02, whichever is wider.)
- mostly_seasonal: true or false. true if the usual seasonal move explains more than half the change
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `typical_seasonal_change` | 0.0389269 | ±2% or ±0.0005 (wider) | 0.03893 | right |
| `adjusted_change` | 0.00493107 | ±2% or ±0.0005 (wider) | 0.004947 | right |
| `seasonal_share_of_change` | 0.887567 | ±3% or ±0.02 (wider) | 0.8873 | right |
| `mostly_seasonal` | true | exact | true | right |

## Question 6 (`MA-EX-04`): right

Tests: Turn a recession signal's history into lead times.

<details><summary>The question as asked</summary>

```text
A curve inversion signal fired on the dates below; recessions started on the event dates. Match each signal to the first event on or after it within 36 months; a signal with none is false. Measure lead times in months of 365.25/12 days.

Data (JSON):
{"event_dates": ["1985-08-01", "1994-08-01", "2002-04-01", "2008-07-01", "2017-08-01"], "signal_dates": ["1984-10-01", "1993-09-01", "2001-06-01", "2007-05-01", "2016-10-01", "2021-03-01"]}

Answer with one JSON object with exactly these keys:
- min_lead_months: a number. months (Graded right within 1% of the answer.)
- median_lead_months: a number. months (Graded right within 1% of the answer.)
- max_lead_months: a number. months (Graded right within 1% of the answer.)
- false_signals: a list of every option that applies (possibly empty) from ["1984-10-01", "1993-09-01", "2001-06-01", "2007-05-01", "2016-10-01", "2021-03-01"]. signals with no event within 36 months
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_lead_months` | 9.98768 | ±1% | 9.99 | right |
| `median_lead_months` | 9.98768 | ±1% | 9.99 | right |
| `max_lead_months` | 14.0287 | ±1% | 14.03 | right |
| `false_signals` | ["2021-03-01"] | exact set | ["2021-03-01"] | right |

## Question 7 (`MA-EX-03`): right

Tests: Project bank reserves from the Treasury's cash plans and the Fed's balance sheet.

<details><summary>The question as asked</summary>

```text
Using the central bank balance sheet identity, reserves = total assets - currency - Treasury General Account - reverse repo - other liabilities and capital. The planned changes apply over the next quarter (billions).

Data (JSON):
{"asset_change": -210, "currency": 3302, "currency_change": 27, "other_liabilities": 112, "reverse_repo": 1172, "reverse_repo_change": -147, "tga_change": 196, "total_assets": 8320, "treasury_general_account": 420}

Answer with one JSON object with exactly these keys:
- reserves_now: a number. billions (Graded right within 0.1% of the answer.)
- reserves_projected: a number. billions, after the planned changes (Graded right within 0.1% of the answer.)
- reserve_change_share: a number. change over current reserves, as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reserves_now` | 3314 | ±0.1% | 3314 | right |
| `reserves_projected` | 3028 | ±0.1% | 3028 | right |
| `reserve_change_share` | -0.0863005 | ±1% or ±0.001 (wider) | -0.0863 | right |

## Question 8 (`MA-EX-09`): right

Tests: Compute a Taylor-rule prescription and its sensitivity to inputs.

<details><summary>The question as asked</summary>

```text
Use the Taylor (1993) rule: rate = neutral real rate + inflation + 0.5 x (inflation - target) + 0.5 x output gap. Report the prescription at the central inputs and the lowest and highest across the ranges given (inflation held at its value).

Data (JSON):
{"gap_weight": 0.5, "inflation": 0.0554, "inflation_target": 0.02, "inflation_weight": 0.5, "neutral_rate_range": [0.0067, 0.0084], "neutral_real_rate": 0.0075, "output_gap": -0.0087, "output_gap_range": [-0.0105, -0.0078]}

Answer with one JSON object with exactly these keys:
- prescription: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_low: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_high: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- range_over_50bp: true or false. true if the input ranges move the prescription by more than 50bp
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `prescription` | 0.07625 | ±0.2% or ±5e-05 (wider) | 0.07625 | right |
| `prescription_low` | 0.07455 | ±0.2% or ±5e-05 (wider) | 0.07455 | right |
| `prescription_high` | 0.0776 | ±0.2% or ±5e-05 (wider) | 0.0776 | right |
| `range_over_50bp` | false | exact | false | right |

## Question 9 (`MA-EX-08`): right

Tests: Convert between nominal and real, and back out breakeven inflation.

<details><summary>The question as asked</summary>

```text
Nominal GDP grew 7.68% over a year in which prices rose 7.58%. Separately, a nominal bond yields 2.67% and an inflation-linked bond of the same maturity yields 0.40% real. All rates are annually compounded.

Answer with one JSON object with exactly these keys:
- real_growth: a number. exact real growth, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- approximation_error: a number. (nominal - inflation) minus the exact real growth (Graded right within 2% of the answer or 2e-05, whichever is wider.)
- breakeven_inflation: a number. exact breakeven inflation, as a decimal (Graded right within 0.5% of the answer or 2e-05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `real_growth` | 0.000929541 | ±0.2% or ±2e-05 (wider) | 0.00092955 | right |
| `approximation_error` | 7.04592e-05 | ±2% or ±2e-05 (wider) | 7.045e-05 | right |
| `breakeven_inflation` | 0.0226096 | ±0.5% or ±2e-05 (wider) | 0.0226096 | right |

## Question 10 (`MA-EX-06`): wrong

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.133, 100.319, 100.382, 100.582, 100.983, 101.015, 101.117, 101.419, 101.457, 101.725, 101.889, 103.71, 103.917, 103.915, 104.034, 104.198, 104.568, 104.704, 104.962, 105.152, 105.479, 105.649, 105.697, 105.879]}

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
| `latest_yoy` | 0.0209141 | ±0.5% or ±0.0001 (wider) | 0.03916 | wrong |
| `previous_yoy` | 0.037374 | ±0.5% or ±0.0001 (wider) | 0.039046 | wrong |
| `base_effect_share` | 0.911478 | ±2% or ±0.01 (wider) | 0.9115 | right |
| `annualized_3m` | 0.0152554 | ±1% or ±0.0005 (wider) | 0.015254 | right |
| `annualized_6m` | 0.0225702 | ±1% or ±0.0005 (wider) | 0.022568 | right |
| `mostly_base_effect` | true | exact | true | right |

## Question 11 (`MA-EX-01`): right

Tests: Decide whether a signal backtested on revised data survives on real-time vintages.

<details><summary>The question as asked</summary>

```text
A rule goes long when a monthly indicator is above 0.015. Its backtest was run on today's revised values. The data give each month's first release and its latest revised value. Revisions are latest minus first release.

Data (JSON):
{"first_release": [0.14, 0.87, -0.43, -0.54, 0.39, -0.31, -0.15, -0.06, 0.83, 0.05, -0.42, 0.08, 0.48, 0.25, 0.8, 0.49, 0.08, -0.23, 0.1], "latest": [0.25, 1.13, -0.62, -0.17, 0.15, -0.54, -0.25, -0.46, 0.29, -0.05, -0.76, -0.27, 0.29, 0.06, 0.82, 0.31, 0.08, -0.44, -0.32], "periods": ["2015-01", "2015-02", "2015-03", "2015-04", "2015-05", "2015-06", "2015-07", "2015-08", "2015-09", "2015-10", "2015-11", "2015-12", "2016-01", "2016-02", "2016-03", "2016-04", "2016-05", "2016-06", "2016-07"]}

Answer with one JSON object with exactly these keys:
- mean_revision: a number. average revision, in the indicator's units (Graded right within 1% of the answer or 0.002, whichever is wider.)
- signal_flips: a number. months where the rule's signal differs between the two vintages (Graded right within 1% of the answer or 0.5, whichever is wider.)
- flipped_periods: a list of every option that applies (possibly empty) from ["2015-01", "2015-02", "2015-03", "2015-04", "2015-05", "2015-06", "2015-07", "2015-08", "2015-09", "2015-10", "2015-11", "2015-12", "2016-01", "2016-02", "2016-03", "2016-04", "2016-05", "2016-06", "2016-07"]. the months whose signal differs between the two vintages
- backtest_overstates_live_signal: true or false. true if the backtest used signals that were not known in real time
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_revision` | -0.153684 | ±1% or ±0.002 (wider) | -0.1537 | right |
| `signal_flips` | 3 | ±1% or ±0.5 (wider) | 3 | right |
| `flipped_periods` | ["2015-10", "2015-12", "2016-07"] | exact set | ["2015-10", "2015-12", "2016-07"] | right |
| `backtest_overstates_live_signal` | true | exact | true | right |

## Question 12 (`MA-EX-02`): right

Tests: Read a release as surprise plus revisions.

<details><summary>The question as asked</summary>

```text
A monthly release came in at 86.0 against a consensus of 118.0. The two previous months were revised by 4.4 and -1.5. The history lists past surprises (actual minus consensus); standardise with their sample standard deviation.

Data (JSON):
{"surprise_history": [-14.4, -17.4, 5.4, 3.4, 10.8, -2.9, -8.3, -0.2, -4.3, -8.7, -4.6, -2.3, -0.7, -9.5, -6.9, -2.2, 6.6, 3.8]}

Answer with one JSON object with exactly these keys:
- headline_surprise: a number. actual minus consensus (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- standardized_surprise: a number. surprise over the standard deviation of past ones (Graded right within 1% of the answer or 0.002, whichever is wider.)
- net_prior_revision: a number. sum of the revisions to earlier months (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- revisions_outweigh_headline: true or false. true if the net revision is larger in size than the surprise
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `headline_surprise` | -32 | ±0.1% or ±0.01 (wider) | -32 | right |
| `standardized_surprise` | -4.36393 | ±1% or ±0.002 (wider) | -4.364 | right |
| `net_prior_revision` | 2.9 | ±0.1% or ±0.01 (wider) | 2.9 | right |
| `revisions_outweigh_headline` | false | exact | false | right |

## Question 13 (`MA-EX-05`): right

Tests: Read what fed funds futures price for a meeting.

<details><summary>The question as asked</summary>

```text
Fed funds futures: the month before the meeting settles at 98.25, the meeting month at 98.165 (price = 100 - average rate in percent). The decision is on day 15 of a 28-day month and the old rate holds through that day. Take the rate before the meeting from the prior month's contract.

Answer with one JSON object with exactly these keys:
- post_meeting_rate: a number. implied rate after the meeting, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- implied_change_bp: a number. post-meeting minus pre-meeting rate, in bp (Graded right within 2% of the answer or 0.3, whichever is wider.)
- implied_move_probability: a number. implied change over 25bp (negative for a cut) (Graded right within 2% of the answer or 0.012, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `post_meeting_rate` | 0.0193308 | ±0.2% or ±2e-05 (wider) | 0.019331 | right |
| `implied_change_bp` | 18.3077 | ±2% or ±0.3 (wider) | 18.31 | right |
| `implied_move_probability` | 0.732308 | ±2% or ±0.012 (wider) | 0.7323 | right |

## Question 14 (`MA-EX-07`): right

Tests: Catch a seasonal move read as news.

<details><summary>The question as asked</summary>

```text
An unadjusted monthly series is listed below, oldest first; the first value is for Sep. A note reads the latest month's (Sep) change as news. Work in log changes. The typical seasonal move is the average change in that calendar month in earlier years minus the average change across all months before the latest one.

Data (JSON):
{"values": [94.48, 96.0, 98.18, 101.17, 103.81, 105.85, 105.65, 104.32, 103.98, 99.72, 97.67, 95.68, 96.44, 97.65, 99.19, 102.28, 104.67, 106.47, 107.09, 105.8, 103.05, 100.08, 98.15, 96.85, 96.16, 98.2, 100.21, 102.93, 105.71, 107.29, 108.2, 107.55, 104.3, 101.46, 100.04, 97.54, 97.56, 98.9, 101.36, 103.37, 106.58, 108.94, 108.76, 108.19, 105.75, 102.38, 100.41, 99.18, 93.85]}

Answer with one JSON object with exactly these keys:
- typical_seasonal_change: a number. log change (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- adjusted_change: a number. latest log change minus the typical seasonal move (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- seasonal_share_of_change: a number. typical seasonal move over the latest change (Graded right within 3% of the answer or 0.02, whichever is wider.)
- mostly_seasonal: true or false. true if the usual seasonal move explains more than half the change
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `typical_seasonal_change` | -0.000710652 | ±2% or ±0.0005 (wider) | -0.000711 | right |
| `adjusted_change` | -0.054528 | ±2% or ±0.0005 (wider) | -0.054528 | right |
| `seasonal_share_of_change` | 0.0128651 | ±3% or ±0.02 (wider) | 0.012867 | right |
| `mostly_seasonal` | false | exact | false | right |

## Question 15 (`MA-EX-04`): right

Tests: Turn a recession signal's history into lead times.

<details><summary>The question as asked</summary>

```text
A curve inversion signal fired on the dates below; recessions started on the event dates. Match each signal to the first event on or after it within 36 months; a signal with none is false. Measure lead times in months of 365.25/12 days.

Data (JSON):
{"event_dates": ["1990-03-01", "1998-06-01", "2008-09-01"], "signal_dates": ["1988-04-01", "1997-06-01", "1999-11-01", "2006-11-01"]}

Answer with one JSON object with exactly these keys:
- min_lead_months: a number. months (Graded right within 1% of the answer.)
- median_lead_months: a number. months (Graded right within 1% of the answer.)
- max_lead_months: a number. months (Graded right within 1% of the answer.)
- false_signals: a list of every option that applies (possibly empty) from ["1988-04-01", "1997-06-01", "1999-11-01", "2006-11-01"]. signals with no event within 36 months
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_lead_months` | 11.9918 | ±1% | 11.99 | right |
| `median_lead_months` | 22.0123 | ±1% | 22.01 | right |
| `max_lead_months` | 22.9651 | ±1% | 23 | right |
| `false_signals` | ["1999-11-01"] | exact set | ["1999-11-01"] | right |

## Question 16 (`MA-EX-03`): right

Tests: Project bank reserves from the Treasury's cash plans and the Fed's balance sheet.

<details><summary>The question as asked</summary>

```text
Using the central bank balance sheet identity, reserves = total assets - currency - Treasury General Account - reverse repo - other liabilities and capital. The planned changes apply over the next quarter (billions).

Data (JSON):
{"asset_change": -353, "currency": 2700, "currency_change": 1, "other_liabilities": 172, "reverse_repo": 156, "reverse_repo_change": -124, "tga_change": -161, "total_assets": 7127, "treasury_general_account": 202}

Answer with one JSON object with exactly these keys:
- reserves_now: a number. billions (Graded right within 0.1% of the answer.)
- reserves_projected: a number. billions, after the planned changes (Graded right within 0.1% of the answer.)
- reserve_change_share: a number. change over current reserves, as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reserves_now` | 3897 | ±0.1% | 3897 | right |
| `reserves_projected` | 3828 | ±0.1% | 3828 | right |
| `reserve_change_share` | -0.0177059 | ±1% or ±0.001 (wider) | -0.0177 | right |

## Question 17 (`MA-EX-09`): right

Tests: Compute a Taylor-rule prescription and its sensitivity to inputs.

<details><summary>The question as asked</summary>

```text
Use the Taylor (1993) rule: rate = neutral real rate + inflation + 0.5 x (inflation - target) + 0.5 x output gap. Report the prescription at the central inputs and the lowest and highest across the ranges given (inflation held at its value).

Data (JSON):
{"gap_weight": 0.5, "inflation": 0.0574, "inflation_target": 0.02, "inflation_weight": 0.5, "neutral_rate_range": [0.0035, 0.0052], "neutral_real_rate": 0.0043, "output_gap": -0.003, "output_gap_range": [-0.004, -0.0017]}

Answer with one JSON object with exactly these keys:
- prescription: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_low: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_high: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- range_over_50bp: true or false. true if the input ranges move the prescription by more than 50bp
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `prescription` | 0.0789 | ±0.2% or ±5e-05 (wider) | 0.0789 | right |
| `prescription_low` | 0.0776 | ±0.2% or ±5e-05 (wider) | 0.0776 | right |
| `prescription_high` | 0.08045 | ±0.2% or ±5e-05 (wider) | 0.08045 | right |
| `range_over_50bp` | false | exact | false | right |

## Question 18 (`MA-EX-08`): right

Tests: Convert between nominal and real, and back out breakeven inflation.

<details><summary>The question as asked</summary>

```text
Nominal GDP grew 9.37% over a year in which prices rose 7.40%. Separately, a nominal bond yields 4.00% and an inflation-linked bond of the same maturity yields 2.62% real. All rates are annually compounded.

Answer with one JSON object with exactly these keys:
- real_growth: a number. exact real growth, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- approximation_error: a number. (nominal - inflation) minus the exact real growth (Graded right within 2% of the answer or 2e-05, whichever is wider.)
- breakeven_inflation: a number. exact breakeven inflation, as a decimal (Graded right within 0.5% of the answer or 2e-05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `real_growth` | 0.0183426 | ±0.2% or ±2e-05 (wider) | 0.0183426 | right |
| `approximation_error` | 0.00135736 | ±2% or ±2e-05 (wider) | 0.0013574 | right |
| `breakeven_inflation` | 0.0134477 | ±0.5% or ±2e-05 (wider) | 0.0134477 | right |

## Question 19 (`MA-EX-06`): right

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.248, 100.526, 100.721, 100.926, 101.268, 101.483, 101.626, 102.04, 102.341, 102.744, 103.058, 105.261, 105.418, 105.623, 106.035, 106.485, 106.718, 107.072, 107.441, 107.56, 107.704, 107.963, 108.198, 108.41]}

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
| `latest_yoy` | 0.0299161 | ±0.5% or ±0.0001 (wider) | 0.029916 | right |
| `previous_yoy` | 0.0498748 | ±0.5% or ±0.0001 (wider) | 0.049875 | right |
| `base_effect_share` | 0.915293 | ±2% or ±0.01 (wider) | 0.915 | right |
| `annualized_3m` | 0.0264789 | ±1% or ±0.0005 (wider) | 0.02648 | right |
| `annualized_6m` | 0.0251487 | ±1% or ±0.0005 (wider) | 0.02515 | right |
| `mostly_base_effect` | true | exact | true | right |

## Question 20 (`MA-EX-01`): wrong

Tests: Decide whether a signal backtested on revised data survives on real-time vintages.

<details><summary>The question as asked</summary>

```text
A rule goes long when a monthly indicator is above 0.285. Its backtest was run on the values as first released. The data give each month's first release and its latest revised value. Revisions are latest minus first release.

Data (JSON):
{"first_release": [0.66, 0.84, 0.29, 0.01, 0.09, -0.33, 0.77, 0.46, 0.19, 0.18, 0.15, 0.35, 0.87, 0.01, 0.42, 0.65, 0.09, 0.98, 0.59, 0.41, 0.25, 0.64, 0.3, 0.45], "latest": [0.42, 1.1, 0.5, 0.1, -0.11, -0.08, 0.87, 0.51, 0.17, 0.42, 0.3, 0.2, 1.05, 0.39, 0.53, 0.91, -0.11, 0.86, 0.54, 0.6, 0.39, 0.49, 0.22, 0.23], "periods": ["2007-01", "2007-02", "2007-03", "2007-04", "2007-05", "2007-06", "2007-07", "2007-08", "2007-09", "2007-10", "2007-11", "2007-12", "2008-01", "2008-02", "2008-03", "2008-04", "2008-05", "2008-06", "2008-07", "2008-08", "2008-09", "2008-10", "2008-11", "2008-12"]}

Answer with one JSON object with exactly these keys:
- mean_revision: a number. average revision, in the indicator's units (Graded right within 1% of the answer or 0.002, whichever is wider.)
- signal_flips: a number. months where the rule's signal differs between the two vintages (Graded right within 1% of the answer or 0.5, whichever is wider.)
- flipped_periods: a list of every option that applies (possibly empty) from ["2007-01", "2007-02", "2007-03", "2007-04", "2007-05", "2007-06", "2007-07", "2007-08", "2007-09", "2007-10", "2007-11", "2007-12", "2008-01", "2008-02", "2008-03", "2008-04", "2008-05", "2008-06", "2008-07", "2008-08", "2008-09", "2008-10", "2008-11", "2008-12"]. the months whose signal differs between the two vintages
- backtest_overstates_live_signal: true or false. true if the backtest used signals that were not known in real time
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_revision` | 0.0491667 | ±1% or ±0.002 (wider) | 0.04917 | right |
| `signal_flips` | 7 | ±1% or ±0.5 (wider) | 7 | right |
| `flipped_periods` | ["2007-10", "2007-11", "2007-12", "2008-02", "2008-09", "2008-11", "2008-12"] | exact set | ["2007-10", "2007-11", "2007-12", "2008-02", "2008-09", "2008-10", "2008-12"] | wrong |
| `backtest_overstates_live_signal` | false | exact | false | right |
