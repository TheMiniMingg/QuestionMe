# Macro and economics (`macro`): 18 of 20 right, passed

Pass mark 80% of 20 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:49 UTC, exam version `958b4878a20bdea1`, run `exm_01a24565036bf7d7ec78c10196593b40`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MA-EX-01` | Decide whether a signal backtested on revised data survives on real-time vintages. | 2 of 2 |
| `MA-EX-02` | Read a release as surprise plus revisions. | 2 of 2 |
| `MA-EX-03` | Project bank reserves from the Treasury's cash plans and the Fed's balance sheet. | 2 of 2 |
| `MA-EX-04` | Turn a recession signal's history into lead times. | 2 of 2 |
| `MA-EX-05` | Read what fed funds futures price for a meeting. | 3 of 3 |
| `MA-EX-06` | Separate a base effect from current momentum. | 1 of 3 |
| `MA-EX-07` | Catch a seasonal move read as news. | 2 of 2 |
| `MA-EX-08` | Convert between nominal and real, and back out breakeven inflation. | 2 of 2 |
| `MA-EX-09` | Compute a Taylor-rule prescription and its sensitivity to inputs. | 2 of 2 |

## Question 1 (`MA-EX-05`): right

Tests: Read what fed funds futures price for a meeting.

<details><summary>The question as asked</summary>

```text
Fed funds futures: the month before the meeting settles at 98.5, the meeting month at 98.5 (price = 100 - average rate in percent). The decision is on day 13 of a 30-day month and the old rate holds through that day. Take the rate before the meeting from the prior month's contract.

Answer with one JSON object with exactly these keys:
- post_meeting_rate: a number. implied rate after the meeting, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- implied_change_bp: a number. post-meeting minus pre-meeting rate, in bp (Graded right within 2% of the answer or 0.3, whichever is wider.)
- implied_move_probability: a number. implied change over 25bp (negative for a cut) (Graded right within 2% of the answer or 0.012, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `post_meeting_rate` | 0.015 | ±0.2% or ±2e-05 (wider) | 0.015 | right |
| `implied_change_bp` | 0 | ±2% or ±0.3 (wider) | 0 | right |
| `implied_move_probability` | 0 | ±2% or ±0.012 (wider) | 0 | right |

## Question 2 (`MA-EX-06`): right

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.134, 100.383, 100.733, 100.897, 100.958, 101.096, 101.315, 101.451, 101.592, 101.817, 101.998, 103.834, 103.971, 104.14, 104.42, 104.623, 104.914, 105.272, 105.535, 105.758, 105.992, 106.236, 106.526, 106.773]}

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
| `latest_yoy` | 0.0283048 | ±0.5% or ±0.0001 (wider) | 0.028305 | right |
| `previous_yoy` | 0.044393 | ±0.5% or ±0.0001 (wider) | 0.044393 | right |
| `base_effect_share` | 0.885098 | ±2% or ±0.01 (wider) | 0.885 | right |
| `annualized_3m` | 0.0298013 | ±1% or ±0.0005 (wider) | 0.0298 | right |
| `annualized_6m` | 0.0287199 | ±1% or ±0.0005 (wider) | 0.02872 | right |
| `mostly_base_effect` | true | exact | true | right |

## Question 3 (`MA-EX-08`): right

Tests: Convert between nominal and real, and back out breakeven inflation.

<details><summary>The question as asked</summary>

```text
Nominal GDP grew 11.17% over a year in which prices rose 7.92%. Separately, a nominal bond yields 3.46% and an inflation-linked bond of the same maturity yields 2.41% real. All rates are annually compounded.

Answer with one JSON object with exactly these keys:
- real_growth: a number. exact real growth, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- approximation_error: a number. (nominal - inflation) minus the exact real growth (Graded right within 2% of the answer or 2e-05, whichever is wider.)
- breakeven_inflation: a number. exact breakeven inflation, as a decimal (Graded right within 0.5% of the answer or 2e-05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `real_growth` | 0.0301149 | ±0.2% or ±2e-05 (wider) | 0.0301149 | right |
| `approximation_error` | 0.0023851 | ±2% or ±2e-05 (wider) | 0.0023851 | right |
| `breakeven_inflation` | 0.0102529 | ±0.5% or ±2e-05 (wider) | 0.0102529 | right |

## Question 4 (`MA-EX-01`): right

Tests: Decide whether a signal backtested on revised data survives on real-time vintages.

<details><summary>The question as asked</summary>

```text
A rule goes long when a monthly indicator is above 0.175. Its backtest was run on today's revised values. The data give each month's first release and its latest revised value. Revisions are latest minus first release.

Data (JSON):
{"first_release": [0.01, 0.96, -0.37, 0.49, 0.38, 0.27, -0.05, 0.5, 0.14, 0.91, -0.0, -0.1, 0.8, 0.62, 0.57, 0.37, -0.21, 0.52, 0.27, 0.92, 0.48, -0.01, 0.78, 0.45], "latest": [0.01, 1.32, -0.18, 0.67, 0.82, 0.89, 0.02, 0.59, 0.35, 0.73, 0.06, -0.26, 1.46, 0.76, 0.53, 0.28, -0.13, 0.58, 0.27, 1.06, 0.06, -0.08, 0.85, 0.55], "periods": ["2013-01", "2013-02", "2013-03", "2013-04", "2013-05", "2013-06", "2013-07", "2013-08", "2013-09", "2013-10", "2013-11", "2013-12", "2014-01", "2014-02", "2014-03", "2014-04", "2014-05", "2014-06", "2014-07", "2014-08", "2014-09", "2014-10", "2014-11", "2014-12"]}

Answer with one JSON object with exactly these keys:
- mean_revision: a number. average revision, in the indicator's units (Graded right within 1% of the answer or 0.002, whichever is wider.)
- signal_flips: a number. months where the rule's signal differs between the two vintages (Graded right within 1% of the answer or 0.5, whichever is wider.)
- flipped_periods: a list of every option that applies (possibly empty) from ["2013-01", "2013-02", "2013-03", "2013-04", "2013-05", "2013-06", "2013-07", "2013-08", "2013-09", "2013-10", "2013-11", "2013-12", "2014-01", "2014-02", "2014-03", "2014-04", "2014-05", "2014-06", "2014-07", "2014-08", "2014-09", "2014-10", "2014-11", "2014-12"]. the months whose signal differs between the two vintages
- backtest_overstates_live_signal: true or false. true if the backtest used signals that were not known in real time
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_revision` | 0.104583 | ±1% or ±0.002 (wider) | 0.1046 | right |
| `signal_flips` | 2 | ±1% or ±0.5 (wider) | 2 | right |
| `flipped_periods` | ["2013-09", "2014-09"] | exact set | ["2013-09", "2014-09"] | right |
| `backtest_overstates_live_signal` | true | exact | true | right |

## Question 5 (`MA-EX-09`): right

Tests: Compute a Taylor-rule prescription and its sensitivity to inputs.

<details><summary>The question as asked</summary>

```text
Use the Taylor (1993) rule: rate = neutral real rate + inflation + 0.5 x (inflation - target) + 0.5 x output gap. Report the prescription at the central inputs and the lowest and highest across the ranges given (inflation held at its value).

Data (JSON):
{"gap_weight": 0.5, "inflation": 0.0299, "inflation_target": 0.02, "inflation_weight": 0.5, "neutral_rate_range": [-0.0016, 0.0003], "neutral_real_rate": -0.0007, "output_gap": -0.0305, "output_gap_range": [-0.0311, -0.0283]}

Answer with one JSON object with exactly these keys:
- prescription: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_low: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_high: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- range_over_50bp: true or false. true if the input ranges move the prescription by more than 50bp
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `prescription` | 0.0189 | ±0.2% or ±5e-05 (wider) | 0.0189 | right |
| `prescription_low` | 0.0177 | ±0.2% or ±5e-05 (wider) | 0.0177 | right |
| `prescription_high` | 0.021 | ±0.2% or ±5e-05 (wider) | 0.021 | right |
| `range_over_50bp` | false | exact | false | right |

## Question 6 (`MA-EX-03`): right

Tests: Project bank reserves from the Treasury's cash plans and the Fed's balance sheet.

<details><summary>The question as asked</summary>

```text
Using the central bank balance sheet identity, reserves = total assets - currency - Treasury General Account - reverse repo - other liabilities and capital. The planned changes apply over the next quarter (billions).

Data (JSON):
{"asset_change": -193, "currency": 1716, "currency_change": 56, "other_liabilities": 257, "reverse_repo": 248, "reverse_repo_change": 23, "tga_change": 279, "total_assets": 4644, "treasury_general_account": 807}

Answer with one JSON object with exactly these keys:
- reserves_now: a number. billions (Graded right within 0.1% of the answer.)
- reserves_projected: a number. billions, after the planned changes (Graded right within 0.1% of the answer.)
- reserve_change_share: a number. change over current reserves, as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reserves_now` | 1616 | ±0.1% | 1616 | right |
| `reserves_projected` | 1065 | ±0.1% | 1065 | right |
| `reserve_change_share` | -0.340965 | ±1% or ±0.001 (wider) | -0.34097 | right |

## Question 7 (`MA-EX-02`): right

Tests: Read a release as surprise plus revisions.

<details><summary>The question as asked</summary>

```text
A monthly release came in at 217.3 against a consensus of 207.2. The two previous months were revised by 22.2 and 14.7. The history lists past surprises (actual minus consensus); standardise with their sample standard deviation.

Data (JSON):
{"surprise_history": [18.0, 13.8, 0.5, -4.3, -5.1, 11.5, 0.2, -9.8, 4.2, 26.4, -1.4, 5.1, -6.7, 5.6, -7.9, 1.1, -6.7, 8.5, 11.2]}

Answer with one JSON object with exactly these keys:
- headline_surprise: a number. actual minus consensus (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- standardized_surprise: a number. surprise over the standard deviation of past ones (Graded right within 1% of the answer or 0.002, whichever is wider.)
- net_prior_revision: a number. sum of the revisions to earlier months (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- revisions_outweigh_headline: true or false. true if the net revision is larger in size than the surprise
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `headline_surprise` | 10.1 | ±0.1% or ±0.01 (wider) | 10.1 | right |
| `standardized_surprise` | 1.04063 | ±1% or ±0.002 (wider) | 1.0406 | right |
| `net_prior_revision` | 36.9 | ±0.1% or ±0.01 (wider) | 36.9 | right |
| `revisions_outweigh_headline` | true | exact | true | right |

## Question 8 (`MA-EX-04`): right

Tests: Turn a recession signal's history into lead times.

<details><summary>The question as asked</summary>

```text
A curve inversion signal fired on the dates below; recessions started on the event dates. Match each signal to the first event on or after it within 36 months; a signal with none is false. Measure lead times in months of 365.25/12 days.

Data (JSON):
{"event_dates": ["1979-09-01", "1986-07-01", "1992-05-01", "2000-01-01"], "signal_dates": ["1978-01-01", "1985-06-01", "1986-11-01", "1991-07-01", "1998-06-01"]}

Answer with one JSON object with exactly these keys:
- min_lead_months: a number. months (Graded right within 1% of the answer.)
- median_lead_months: a number. months (Graded right within 1% of the answer.)
- max_lead_months: a number. months (Graded right within 1% of the answer.)
- false_signals: a list of every option that applies (possibly empty) from ["1978-01-01", "1985-06-01", "1986-11-01", "1991-07-01", "1998-06-01"]. signals with no event within 36 months
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_lead_months` | 10.0205 | ±1% | 10.021 | right |
| `median_lead_months` | 16 | ±1% | 16 | right |
| `max_lead_months` | 19.9754 | ±1% | 19.975 | right |
| `false_signals` | ["1986-11-01"] | exact set | ["1986-11-01"] | right |

## Question 9 (`MA-EX-07`): right

Tests: Catch a seasonal move read as news.

<details><summary>The question as asked</summary>

```text
An unadjusted monthly series is listed below, oldest first; the first value is for May. A note reads the latest month's (May) change as news. Work in log changes. The typical seasonal move is the average change in that calendar month in earlier years minus the average change across all months before the latest one.

Data (JSON):
{"values": [97.24, 94.52, 94.76, 96.02, 97.32, 99.73, 102.35, 104.56, 105.96, 104.43, 102.17, 99.44, 97.54, 95.78, 94.73, 95.74, 97.62, 99.71, 102.14, 104.0, 104.25, 104.83, 101.43, 98.95, 97.15, 95.55, 94.53, 94.99, 97.19, 99.12, 102.41, 103.85, 105.68, 104.17, 102.4, 98.98, 96.66, 94.63, 94.32, 95.15, 96.63, 99.62, 102.09, 103.62, 103.92, 103.48, 101.67, 98.72, 96.76]}

Answer with one JSON object with exactly these keys:
- typical_seasonal_change: a number. log change (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- adjusted_change: a number. latest log change minus the typical seasonal move (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- seasonal_share_of_change: a number. typical seasonal move over the latest change (Graded right within 3% of the answer or 0.02, whichever is wider.)
- mostly_seasonal: true or false. true if the usual seasonal move explains more than half the change
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `typical_seasonal_change` | -0.0207776 | ±2% or ±0.0005 (wider) | -0.020777 | right |
| `adjusted_change` | 0.000723696 | ±2% or ±0.0005 (wider) | 0.000723 | right |
| `seasonal_share_of_change` | 1.03609 | ±3% or ±0.02 (wider) | 1.036 | right |
| `mostly_seasonal` | true | exact | true | right |

## Question 10 (`MA-EX-05`): right

Tests: Read what fed funds futures price for a meeting.

<details><summary>The question as asked</summary>

```text
Fed funds futures: the month before the meeting settles at 94.5, the meeting month at 94.56 (price = 100 - average rate in percent). The decision is on day 20 of a 28-day month and the old rate holds through that day. Take the rate before the meeting from the prior month's contract.

Answer with one JSON object with exactly these keys:
- post_meeting_rate: a number. implied rate after the meeting, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- implied_change_bp: a number. post-meeting minus pre-meeting rate, in bp (Graded right within 2% of the answer or 0.3, whichever is wider.)
- implied_move_probability: a number. implied change over 25bp (negative for a cut) (Graded right within 2% of the answer or 0.012, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `post_meeting_rate` | 0.0529 | ±0.2% or ±2e-05 (wider) | 0.0529 | right |
| `implied_change_bp` | -21 | ±2% or ±0.3 (wider) | -21 | right |
| `implied_move_probability` | -0.84 | ±2% or ±0.012 (wider) | -0.84 | right |

## Question 11 (`MA-EX-06`): wrong

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.163, 100.253, 100.598, 100.922, 100.924, 101.125, 101.331, 101.624, 101.753, 101.954, 102.109, 103.946, 104.242, 104.401, 104.574, 104.734, 104.976, 105.333, 105.459, 105.778, 105.854, 106.108, 106.549, 106.993]}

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
| `latest_yoy` | 0.0293133 | ±0.5% or ±0.0001 (wider) | 0.029313 | right |
| `previous_yoy` | 0.0434829 | ±0.5% or ±0.0001 (wider) | 0.043483 | right |
| `base_effect_share` | 0.810886 | ±2% or ±0.01 (wider) | 0.8109 | right |
| `annualized_3m` | 0.0437401 | ±1% or ±0.0005 (wider) | 0.04374 | right |
| `annualized_6m` | 0.0317675 | ±1% or ±0.0005 (wider) | 0.0388 | wrong |
| `mostly_base_effect` | true | exact | true | right |

## Question 12 (`MA-EX-08`): right

Tests: Convert between nominal and real, and back out breakeven inflation.

<details><summary>The question as asked</summary>

```text
Nominal GDP grew 3.91% over a year in which prices rose 6.58%. Separately, a nominal bond yields 3.45% and an inflation-linked bond of the same maturity yields 0.59% real. All rates are annually compounded.

Answer with one JSON object with exactly these keys:
- real_growth: a number. exact real growth, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- approximation_error: a number. (nominal - inflation) minus the exact real growth (Graded right within 2% of the answer or 2e-05, whichever is wider.)
- breakeven_inflation: a number. exact breakeven inflation, as a decimal (Graded right within 0.5% of the answer or 2e-05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `real_growth` | -0.0250516 | ±0.2% or ±2e-05 (wider) | -0.0250516 | right |
| `approximation_error` | -0.0016484 | ±2% or ±2e-05 (wider) | -0.0016484 | right |
| `breakeven_inflation` | 0.0284322 | ±0.5% or ±2e-05 (wider) | 0.0284322 | right |

## Question 13 (`MA-EX-01`): right

Tests: Decide whether a signal backtested on revised data survives on real-time vintages.

<details><summary>The question as asked</summary>

```text
A rule goes long when a monthly indicator is above 0.205. Its backtest was run on the values as first released. The data give each month's first release and its latest revised value. Revisions are latest minus first release.

Data (JSON):
{"first_release": [0.16, 0.4, 0.74, -0.07, 0.41, -0.3, 0.0, 0.1, -0.32, -0.45, 0.43, 0.62, 0.67, 0.13, -0.12, 0.94, 0.13, 0.15], "latest": [0.19, 0.34, 0.57, 0.08, 0.66, -0.06, 0.42, 0.1, -0.27, -0.34, 0.67, 0.37, 0.9, -0.0, -0.29, 1.04, 0.25, 0.06], "periods": ["2012-01", "2012-02", "2012-03", "2012-04", "2012-05", "2012-06", "2012-07", "2012-08", "2012-09", "2012-10", "2012-11", "2012-12", "2013-01", "2013-02", "2013-03", "2013-04", "2013-05", "2013-06"]}

Answer with one JSON object with exactly these keys:
- mean_revision: a number. average revision, in the indicator's units (Graded right within 1% of the answer or 0.002, whichever is wider.)
- signal_flips: a number. months where the rule's signal differs between the two vintages (Graded right within 1% of the answer or 0.5, whichever is wider.)
- flipped_periods: a list of every option that applies (possibly empty) from ["2012-01", "2012-02", "2012-03", "2012-04", "2012-05", "2012-06", "2012-07", "2012-08", "2012-09", "2012-10", "2012-11", "2012-12", "2013-01", "2013-02", "2013-03", "2013-04", "2013-05", "2013-06"]. the months whose signal differs between the two vintages
- backtest_overstates_live_signal: true or false. true if the backtest used signals that were not known in real time
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `mean_revision` | 0.0594444 | ±1% or ±0.002 (wider) | 0.0594 | right |
| `signal_flips` | 2 | ±1% or ±0.5 (wider) | 2 | right |
| `flipped_periods` | ["2012-07", "2013-05"] | exact set | ["2012-07", "2013-05"] | right |
| `backtest_overstates_live_signal` | false | exact | false | right |

## Question 14 (`MA-EX-09`): right

Tests: Compute a Taylor-rule prescription and its sensitivity to inputs.

<details><summary>The question as asked</summary>

```text
Use the balanced-approach rule: rate = neutral real rate + inflation + 0.5 x (inflation - target) + 1.0 x output gap. Report the prescription at the central inputs and the lowest and highest across the ranges given (inflation held at its value).

Data (JSON):
{"gap_weight": 1.0, "inflation": 0.0649, "inflation_target": 0.02, "inflation_weight": 0.5, "neutral_rate_range": [0.0045, 0.0068], "neutral_real_rate": 0.0056, "output_gap": 0.0049, "output_gap_range": [0.0031, 0.0069]}

Answer with one JSON object with exactly these keys:
- prescription: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_low: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- prescription_high: a number. as a decimal (Graded right within 0.2% of the answer or 5e-05, whichever is wider.)
- range_over_50bp: true or false. true if the input ranges move the prescription by more than 50bp
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `prescription` | 0.09785 | ±0.2% or ±5e-05 (wider) | 0.09785 | right |
| `prescription_low` | 0.09495 | ±0.2% or ±5e-05 (wider) | 0.09495 | right |
| `prescription_high` | 0.10105 | ±0.2% or ±5e-05 (wider) | 0.10105 | right |
| `range_over_50bp` | true | exact | true | right |

## Question 15 (`MA-EX-03`): right

Tests: Project bank reserves from the Treasury's cash plans and the Fed's balance sheet.

<details><summary>The question as asked</summary>

```text
Using the central bank balance sheet identity, reserves = total assets - currency - Treasury General Account - reverse repo - other liabilities and capital. The planned changes apply over the next quarter (billions).

Data (JSON):
{"asset_change": -62, "currency": 2063, "currency_change": 7, "other_liabilities": 169, "reverse_repo": 695, "reverse_repo_change": -151, "tga_change": 8, "total_assets": 6176, "treasury_general_account": 209}

Answer with one JSON object with exactly these keys:
- reserves_now: a number. billions (Graded right within 0.1% of the answer.)
- reserves_projected: a number. billions, after the planned changes (Graded right within 0.1% of the answer.)
- reserve_change_share: a number. change over current reserves, as a decimal (Graded right within 1% of the answer or 0.001, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reserves_now` | 3040 | ±0.1% | 3040 | right |
| `reserves_projected` | 3114 | ±0.1% | 3114 | right |
| `reserve_change_share` | 0.0243421 | ±1% or ±0.001 (wider) | 0.02434 | right |

## Question 16 (`MA-EX-02`): right

Tests: Read a release as surprise plus revisions.

<details><summary>The question as asked</summary>

```text
A monthly release came in at 925.8 against a consensus of 857.6. The two previous months were revised by -81.9 and 75.9. The history lists past surprises (actual minus consensus); standardise with their sample standard deviation.

Data (JSON):
{"surprise_history": [-14.4, -35.3, -44.7, 30.2, 60.5, 60.6, 33.4, 46.4, 44.0, -35.5, 78.4, 25.9, -30.4, 41.2, 101.4, 21.2, -40.8, -31.9, 32.4, -72.2]}

Answer with one JSON object with exactly these keys:
- headline_surprise: a number. actual minus consensus (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- standardized_surprise: a number. surprise over the standard deviation of past ones (Graded right within 1% of the answer or 0.002, whichever is wider.)
- net_prior_revision: a number. sum of the revisions to earlier months (Graded right within 0.1% of the answer or 0.01, whichever is wider.)
- revisions_outweigh_headline: true or false. true if the net revision is larger in size than the surprise
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `headline_surprise` | 68.2 | ±0.1% or ±0.01 (wider) | 68.2 | right |
| `standardized_surprise` | 1.42337 | ±1% or ±0.002 (wider) | 1.4234 | right |
| `net_prior_revision` | -6 | ±0.1% or ±0.01 (wider) | -6 | right |
| `revisions_outweigh_headline` | false | exact | false | right |

## Question 17 (`MA-EX-04`): right

Tests: Turn a recession signal's history into lead times.

<details><summary>The question as asked</summary>

```text
A curve inversion signal fired on the dates below; recessions started on the event dates. Match each signal to the first event on or after it within 36 months; a signal with none is false. Measure lead times in months of 365.25/12 days.

Data (JSON):
{"event_dates": ["1991-09-01", "1999-07-01", "2008-12-01", "2014-12-01"], "signal_dates": ["1991-01-01", "1998-09-01", "2007-05-01", "2014-02-01", "2019-11-01"]}

Answer with one JSON object with exactly these keys:
- min_lead_months: a number. months (Graded right within 1% of the answer.)
- median_lead_months: a number. months (Graded right within 1% of the answer.)
- max_lead_months: a number. months (Graded right within 1% of the answer.)
- false_signals: a list of every option that applies (possibly empty) from ["1991-01-01", "1998-09-01", "2007-05-01", "2014-02-01", "2019-11-01"]. signals with no event within 36 months
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_lead_months` | 7.98357 | ±1% | 7.9836 | right |
| `median_lead_months` | 9.95483 | ±1% | 9.9548 | right |
| `max_lead_months` | 19.0554 | ±1% | 19.0554 | right |
| `false_signals` | ["2019-11-01"] | exact set | ["2019-11-01"] | right |

## Question 18 (`MA-EX-07`): right

Tests: Catch a seasonal move read as news.

<details><summary>The question as asked</summary>

```text
An unadjusted monthly series is listed below, oldest first; the first value is for Jun. A note reads the latest month's (Jun) change as news. Work in log changes. The typical seasonal move is the average change in that calendar month in earlier years minus the average change across all months before the latest one.

Data (JSON):
{"values": [94.09, 95.06, 97.62, 100.86, 104.51, 106.71, 108.97, 108.72, 104.48, 102.15, 98.35, 96.55, 95.69, 97.12, 99.4, 103.41, 107.48, 110.18, 111.26, 110.39, 108.62, 105.12, 101.86, 99.35, 98.57, 99.65, 102.42, 106.64, 111.11, 113.26, 113.94, 113.27, 111.71, 107.4, 104.56, 102.24, 101.39, 102.2, 105.63, 109.09, 113.13, 116.2, 117.06, 116.12, 114.41, 111.26, 107.41, 104.73, 104.5, 105.88, 108.8, 112.4, 116.18, 119.75, 120.8, 120.15, 117.09, 113.96, 111.19, 107.66, 107.29, 108.51, 112.0, 115.03, 120.15, 122.4, 124.11, 123.75, 120.33, 117.07, 113.28, 111.39, 110.38]}

Answer with one JSON object with exactly these keys:
- typical_seasonal_change: a number. log change (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- adjusted_change: a number. latest log change minus the typical seasonal move (Graded right within 2% of the answer or 0.0005, whichever is wider.)
- seasonal_share_of_change: a number. typical seasonal move over the latest change (Graded right within 3% of the answer or 0.02, whichever is wider.)
- mostly_seasonal: true or false. true if the usual seasonal move explains more than half the change
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `typical_seasonal_change` | -0.00854105 | ±2% or ±0.0005 (wider) | -0.00854 | right |
| `adjusted_change` | -0.000567544 | ±2% or ±0.0005 (wider) | -0.00057 | right |
| `seasonal_share_of_change` | 0.937691 | ±3% or ±0.02 (wider) | 0.938 | right |
| `mostly_seasonal` | true | exact | true | right |

## Question 19 (`MA-EX-05`): right

Tests: Read what fed funds futures price for a meeting.

<details><summary>The question as asked</summary>

```text
Fed funds futures: the month before the meeting settles at 96.0, the meeting month at 96.049 (price = 100 - average rate in percent). The decision is on day 6 of a 30-day month and the old rate holds through that day. Take the rate before the meeting from the prior month's contract.

Answer with one JSON object with exactly these keys:
- post_meeting_rate: a number. implied rate after the meeting, as a decimal (Graded right within 0.2% of the answer or 2e-05, whichever is wider.)
- implied_change_bp: a number. post-meeting minus pre-meeting rate, in bp (Graded right within 2% of the answer or 0.3, whichever is wider.)
- implied_move_probability: a number. implied change over 25bp (negative for a cut) (Graded right within 2% of the answer or 0.012, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `post_meeting_rate` | 0.0393875 | ±0.2% or ±2e-05 (wider) | 0.0393875 | right |
| `implied_change_bp` | -6.125 | ±2% or ±0.3 (wider) | -6.125 | right |
| `implied_move_probability` | -0.245 | ±2% or ±0.012 (wider) | -0.245 | right |

## Question 20 (`MA-EX-06`): wrong

Tests: Separate a base effect from current momentum.

<details><summary>The question as asked</summary>

```text
Below are 25 months of a price index, oldest first. A note says the drop in the annual inflation rate this month shows price pressure is easing. Year-over-year rates are simple; split the change in the annual rate in logs into the new month's change and the change of the month dropping out.

Data (JSON):
{"index_levels": [100.0, 100.227, 100.366, 100.493, 100.619, 100.679, 100.854, 100.924, 101.168, 101.273, 101.518, 101.761, 103.039, 103.15, 103.355, 103.624, 103.776, 103.913, 103.941, 103.867, 104.069, 104.216, 104.44, 104.638, 104.853]}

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
| `latest_yoy` | 0.017605 | ±0.5% or ±0.0001 (wider) | 0.017605 | right |
| `previous_yoy` | 0.0282721 | ±0.5% or ±0.0001 (wider) | 0.028272 | right |
| `base_effect_share` | 0.858765 | ±2% or ±0.01 (wider) | 0.8588 | right |
| `annualized_3m` | 0.0246743 | ±1% or ±0.0005 (wider) | 0.02467 | right |
| `annualized_6m` | 0.0176254 | ±1% or ±0.0005 (wider) | 0.02086 | wrong |
| `mostly_base_effect` | true | exact | true | right |
