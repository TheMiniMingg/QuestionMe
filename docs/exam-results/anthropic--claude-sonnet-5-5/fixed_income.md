# Fixed income: bonds, rates, credit and capital structure (`fixed_income`): 19 of 20 right, passed

Pass mark 80% of 20 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:42 UTC, exam version `1e23d40ce5fa242c`, run `exm_01a2455ed193cf009fa060b20cc76681`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `FI-EX-01` | Judge a duration-neutral book's exposure to a curve twist. | 1 of 2 |
| `FI-EX-02` | Spot a callable bond whose risk is reported with modified duration. | 2 of 2 |
| `FI-EX-03` | Separate the market price of default risk from the real-world chance of default. | 2 of 2 |
| `FI-EX-04` | Read an equity position against the structural model of default. | 2 of 2 |
| `FI-EX-05` | Decide whether a company can meet its debt maturities and what refinancing does to coverage. | 2 of 2 |
| `FI-EX-06` | Measure covenant headroom against a stress case. | 2 of 2 |
| `FI-EX-07` | Weigh carry and roll-down against normal rate moves. | 1 of 1 |
| `FI-EX-08` | Catch a plan that expects a bond fund to return to par on a date. | 2 of 2 |
| `FI-EX-09` | Catch a real yield applied to nominal cash flows. | 1 of 1 |
| `FI-EX-10` | Size the forced-selling risk from pledged insider shares. | 2 of 2 |
| `FI-EX-11` | Compare an agency rating with the market's view. | 2 of 2 |

## Question 1 (`FI-EX-10`): right

Tests: Size the forced-selling risk from pledged insider shares.

<details><summary>The question as asked</summary>

```text
An insider has pledged shares as collateral for a loan. The lender calls margin when loan / collateral value reaches the maintenance loan-to-value. A forced sale can take at most 20% of average daily volume.

Data (JSON):
{"average_daily_volume": 570199, "float_shares": 90000000, "loan_amount": 41009654, "maintenance_ltv": 0.7, "participation": 0.2, "pledged_shares": 4086092, "share_price": 22.81}

Answer with one JSON object with exactly these keys:
- margin_call_drawdown: a number. price fall from today that triggers the call, as a decimal (Graded right within 1% of the answer.)
- pledged_share_of_float: a number. as a decimal (Graded right within 1% of the answer.)
- days_of_volume_to_sell: a number. trading days to sell the pledged shares (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `margin_call_drawdown` | 0.371429 | ±1% | 0.3714 | right |
| `pledged_share_of_float` | 0.045401 | ±1% | 0.0454 | right |
| `days_of_volume_to_sell` | 35.8304 | ±1% | 35.83 | right |

## Question 2 (`FI-EX-11`): right

Tests: Compare an agency rating with the market's view.

<details><summary>The question as asked</summary>

```text
A bond rated BBB trades at 1183bp. The table gives median spreads by rating, best first. Map the spread to the rating whose median is closest on a log scale, then give the gap in notches on the agencies' scale (AAA, AA+, AA, AA-, A+, A, A-, BBB+, BBB, BBB-, BB+, ... CCC+, CCC, CCC-), not in rows of the table (positive = worse than the agency rating).

Data (JSON):
{"rating_table": [{"median_spread_bp": 37, "rating": "AAA"}, {"median_spread_bp": 77, "rating": "AA"}, {"median_spread_bp": 153, "rating": "A"}, {"median_spread_bp": 216, "rating": "BBB"}, {"median_spread_bp": 365, "rating": "BB"}, {"median_spread_bp": 655, "rating": "B"}, {"median_spread_bp": 1131, "rating": "CCC"}]}

Answer with one JSON object with exactly these keys:
- market_implied_rating: exactly one of ["AAA", "AA", "A", "BBB", "BB", "B", "CCC"]. rating implied by the spread
- implied_rating_gap_notches: a number. implied minus agency, in notches (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_implied_rating` | "CCC" | exact | "CCC" | right |
| `implied_rating_gap_notches` | 9 | ±1% or ±0.5 (wider) | 9 | right |

## Question 3 (`FI-EX-06`): right

Tests: Measure covenant headroom against a stress case.

<details><summary>The question as asked</summary>

```text
A loan has a maximum net leverage (net debt / EBITDA) and a minimum interest coverage (EBITDA / interest) covenant. Interest stays fixed as EBITDA falls.

Data (JSON):
{"cash": 122, "ebitda": 259, "interest_expense": 47, "max_net_leverage": 5.0, "min_interest_coverage": 2.0, "stress_ebitda_decline": 0.3, "total_debt": 690}

Answer with one JSON object with exactly these keys:
- decline_to_breach_leverage: a number. proportional EBITDA fall that breaches leverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- decline_to_breach_coverage: a number. proportional EBITDA fall that breaches coverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- binding_covenant: exactly one of ["leverage", "coverage"]. the covenant breached first
- breached_under_stress: true or false. true if the stress decline breaches a covenant
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decline_to_breach_leverage` | 0.56139 | ±1% or ±0.002 (wider) | 0.5614 | right |
| `decline_to_breach_coverage` | 0.637066 | ±1% or ±0.002 (wider) | 0.6371 | right |
| `binding_covenant` | "leverage" | exact | "leverage" | right |
| `breached_under_stress` | false | exact | false | right |

## Question 4 (`FI-EX-02`): right

Tests: Spot a callable bond whose risk is reported with modified duration.

<details><summary>The question as asked</summary>

```text
A 12-year 4.90% semi-annual bond is callable at par on any coupon date from year 2. The zero curve is flat at 5.85% (continuous). A risk report gives its duration as 7.15, using effective duration from its own rate tree with the call. A Ho-Lee short-rate tree with normal rate volatility 0.89% a year and 48 steps a year (24 per coupon period), calibrated to the curve, with the issuer calling after a coupon whenever the bond is worth more than par, gives the prices listed: on today's curve and with the whole curve shifted down and up by 25bp (recalibrated each time). Compute effective duration and convexity from these prices. Treat the report's duration as wrong if it differs from the effective duration by more than 0.25 years.

Data (JSON):
{"tree_prices_per_100": {"price_base": 88.699414, "price_down_25bp": 90.2577, "price_up_25bp": 87.11226}}

Answer with one JSON object with exactly these keys:
- effective_duration: a number. effective duration in years (Graded right within 0.2% of the answer.)
- effective_convexity: a number. effective convexity in years squared (Graded right within 5% of the answer or 2, whichever is wider.)
- convexity_sign: exactly one of ["negative", "positive"]. sign of effective convexity
- report_duration_wrong: true or false. true if the report's duration is more than 0.25 years from the effective duration
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `effective_duration` | 7.09236 | ±0.2% | 7.0924 | right |
| `effective_convexity` | -52.0725 | ±5% or ±2 (wider) | -52.07 | right |
| `convexity_sign` | "negative" | exact | "negative" | right |
| `report_duration_wrong` | false | exact | false | right |

## Question 5 (`FI-EX-01`): wrong

Tests: Judge a duration-neutral book's exposure to a curve twist.

<details><summary>The question as asked</summary>

```text
A rates book is long the 7y bullet and short the 2y/30y barbell, sized so the two legs have the same value and the same effective duration for a parallel shift of the zero curve. All three bonds are zero-coupon: each pays its face amount at maturity. Quantities are face amounts (negative = short), priced off the continuously compounded zero curve (linear interpolation, flat beyond the ends). Key rates are at 2, 5, 10 and 30 years; each key rate shift is a triangular 1bp bump at its tenor falling linearly to zero at the neighbouring keys (flat beyond the first and last). Twists are set at the keys and interpolated linearly between them, flat outside: the steepener is -30, -30/3, +30/3 and +30bp at 2, 5, 10 and 30 years; the flattener is its reverse; the butterfly is +30bp at 2 and 30 years and -30bp at 5 and 10 years. Value each twist by repricing every bond on the shifted curve.

Data (JSON):
{"positions": [{"coupon_rate": 0.0, "name": "2y", "quantity": -8865924, "years_to_maturity": 2.0}, {"coupon_rate": 0.0, "name": "30y", "quantity": -5859809, "years_to_maturity": 30.0}, {"coupon_rate": 0.0, "name": "7y", "quantity": 13233151, "years_to_maturity": 7.0}], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.03641, 0.03711, 0.03817, 0.03889, 0.0397, 0.04002, 0.0401, 0.03979, 0.03961]}}

Answer with one JSON object with exactly these keys:
- key_rate_dv01_2y: a number. book value change for a 1bp fall in the 2-year key rate, in currency (Graded right within 2% of the answer or 2% of the largest key-rate DV01 in size, whichever is wider.)
- key_rate_dv01_5y: a number. book value change for a 1bp fall in the 5-year key rate, in currency (Graded right within 2% of the answer or 2% of the largest key-rate DV01 in size, whichever is wider.)
- key_rate_dv01_10y: a number. book value change for a 1bp fall in the 10-year key rate, in currency (Graded right within 2% of the answer or 2% of the largest key-rate DV01 in size, whichever is wider.)
- key_rate_dv01_30y: a number. book value change for a 1bp fall in the 30-year key rate, in currency (Graded right within 2% of the answer or 2% of the largest key-rate DV01 in size, whichever is wider.)
- pnl_steepener: a number. book P&L under the steepener (full repricing), in currency (Graded right within 3% of the answer or a quarter of the largest key-rate DV01 in size, whichever is wider.)
- pnl_flattener: a number. book P&L under the flattener (full repricing), in currency (Graded right within 3% of the answer or a quarter of the largest key-rate DV01 in size, whichever is wider.)
- worst_twist: exactly one of ["steepener", "flattener", "butterfly"]. the twist scenario with the largest loss
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `key_rate_dv01_2y` | -1642.86 | ±2% or ±107.143 (wider) | -1642.9 | right |
| `key_rate_dv01_5y` | 4200 | ±2% or ±107.143 (wider) | 4200 | right |
| `key_rate_dv01_10y` | 2800 | ±2% or ±107.143 (wider) | 2800 | right |
| `key_rate_dv01_30y` | -5357.14 | ±2% or ±107.143 (wider) | -5357.1 | right |
| `pnl_steepener` | 118270 | ±3% or ±1339.29 (wider) | -17331 | wrong |
| `pnl_flattener` | -133020 | ±3% or ±1339.29 (wider) | 17241 | wrong |
| `worst_twist` | "flattener" | exact | "steepener" | wrong |

## Question 6 (`FI-EX-08`): right

Tests: Catch a plan that expects a bond fund to return to par on a date.

<details><summary>The question as asked</summary>

```text
A bond fund keeps its duration at 7.2 years by rolling its holdings. Its yield is 3.96% (continuous) just before rates jump 200bp in parallel and stay there. A plan says the fund will be back to its pre-shock value after 1.2 years. Treat the fund's value as following exp(-D x dy) at the shock and then growing at the new yield.

Answer with one JSON object with exactly these keys:
- value_after_shock: a number. value per 100 straight after the shock (Graded right within 0.2% of the answer.)
- months_to_recover_value: a number. months until the value is back to 100 (Graded right within 2% of the answer.)
- claim_unsupported: true or false. true if the plan's date comes before the fund can recover
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_after_shock` | 86.5888 | ±0.2% | 86.5888 | right |
| `months_to_recover_value` | 28.9933 | ±2% | 28.99 | right |
| `claim_unsupported` | true | exact | true | right |

## Question 7 (`FI-EX-05`): right

Tests: Decide whether a company can meet its debt maturities and what refinancing does to coverage.

<details><summary>The question as asked</summary>

```text
A company's debt is listed below (years = years until the tranche matures). Liquidity sources over the next 24 months are cash, undrawn committed lines and two years of free cash flow (negative free cash flow reduces them). Debt due within 24 months is every tranche maturing in 2.0 years or less (on or before month 24). Assume every tranche maturing in 3.0 years or less (on or before year 3) is refinanced at today's market yield.

Data (JSON):
{"annual_free_cash_flow": 0, "cash": 563, "ebit": 79, "market_yield": 0.0924, "tranches": [{"amount": 176, "coupon_rate": 0.0443, "years": 1.4}, {"amount": 336, "coupon_rate": 0.0292, "years": 1.5}, {"amount": 448, "coupon_rate": 0.0573, "years": 2.4}, {"amount": 443, "coupon_rate": 0.0473, "years": 4.1}], "undrawn_committed": 99}

Answer with one JSON object with exactly these keys:
- funding_gap: a number. debt due in 2.0 years or less minus liquidity sources, floored at 0 (Graded right within 1% of the answer or 1, whichever is wider.)
- interest_after_refinancing: a number. annual interest after refinancing (Graded right within 1% of the answer.)
- coverage_before: a number. EBIT / current interest (Graded right within 1% of the answer.)
- coverage_after_refinancing: a number. EBIT / interest after refinancing (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_gap` | 0 | ±1% or ±1 (wider) | 0 | right |
| `interest_after_refinancing` | 109.658 | ±1% | 109.658 | right |
| `coverage_before` | 1.22991 | ±1% | 1.2299 | right |
| `coverage_after_refinancing` | 0.720422 | ±1% | 0.7204 | right |

## Question 8 (`FI-EX-03`): right

Tests: Separate the market price of default risk from the real-world chance of default.

<details><summary>The question as asked</summary>

```text
A bond trades at a 400bp credit spread. Assume a recovery of 40% and a constant default intensity. The historical cumulative default rate over 3 years for its rating is 4.67%. Use the credit triangle (hazard = spread / (1 - recovery)).

Answer with one JSON object with exactly these keys:
- hazard_rate: a number. annual default intensity, as a decimal (Graded right within 1% of the answer.)
- cumulative_default_probability: a number. risk-neutral probability of default within 3 years, as a decimal (Graded right within 1% of the answer.)
- implied_to_historical_ratio: a number. implied cumulative probability over the historical (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `hazard_rate` | 0.0666667 | ±1% | 0.0666667 | right |
| `cumulative_default_probability` | 0.181269 | ±1% | 0.181269 | right |
| `implied_to_historical_ratio` | 3.88157 | ±1% | 3.8816 | right |

## Question 9 (`FI-EX-04`): right

Tests: Read an equity position against the structural model of default.

<details><summary>The question as asked</summary>

```text
A company's equity is worth 4.5 (millions) with 88% annual volatility. It owes 3.7 (face) in 2 years as zero-coupon debt. The continuously compounded risk-free rate is 1.4%. Use the Merton model: equity is a European call on the firm's assets struck at the debt's face value, and equity volatility = N(d1) x asset value / equity value x asset volatility. Solving the two equations together puts the asset value at 7.7469 (millions). Find the asset volatility that goes with it, the distance to default and the default probability.

Answer with one JSON object with exactly these keys:
- asset_vol: a number. as a decimal (Graded right within 2% of the answer.)
- distance_to_default: a number. d2 (Graded right within 2% of the answer or 0.02, whichever is wider.)
- default_probability: a number. risk-neutral N(-d2), as a decimal (Graded right within 3% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `asset_vol` | 0.559339 | ±2% | 0.5593 | right |
| `distance_to_default` | 0.574063 | ±2% or ±0.02 (wider) | 0.574 | right |
| `default_probability` | 0.282963 | ±3% or ±0.002 (wider) | 0.283 | right |

## Question 10 (`FI-EX-07`): right

Tests: Weigh carry and roll-down against normal rate moves.

<details><summary>The question as asked</summary>

```text
Hold a 7-year zero-coupon bond (it pays 100 at maturity and nothing before) for 2 years. Price it off the continuously compounded zero curve (linear interpolation between tenors). If the curve is unchanged, the bond rolls down it. The breakeven is the parallel rise in the whole zero curve at the horizon that makes the total return over the hold zero (reprice the bond on the shifted curve). The history lists 12 past changes in the bond's yield over 2-year periods, in bp; use their sample standard deviation (ddof 1).

Data (JSON):
{"yield_changes_bp": [9.2, 17.3, 120.6, 206.4, 7.3, -139.8, 157.3, -240.9, -111.7, -120.8, -50.1, 60.5], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.02819, 0.02966, 0.03212, 0.03406, 0.0368, 0.0385, 0.03993, 0.04119, 0.04133]}}

Answer with one JSON object with exactly these keys:
- carry_rolldown_return: a number. return over the hold if the curve is unchanged, as a decimal (Graded right within 1% of the answer or 0.0002, whichever is wider.)
- breakeven_yield_rise_bp: a number. parallel rise in the zero curve at the horizon that wipes it out, bp (Graded right within 0.5% of the answer or 0.2, whichever is wider.)
- breakeven_in_sd: a number. breakeven rise over the sample standard deviation of the yield changes (Graded right within 1.5% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carry_rolldown_return` | 0.0892616 | ±1% or ±0.0002 (wider) | 0.08926 | right |
| `breakeven_yield_rise_bp` | 171 | ±0.5% or ±0.2 (wider) | 171 | right |
| `breakeven_in_sd` | 1.29249 | ±1.5% or ±0.005 (wider) | 1.2925 | right |

## Question 11 (`FI-EX-09`): right

Tests: Catch a real yield applied to nominal cash flows.

<details><summary>The question as asked</summary>

```text
A contract pays a fixed 336 a year (not indexed to inflation) for 17 years, first payment in one year. The real yield is 1.39% and expected inflation is 2.39%, both annually compounded. A valuation discounts the payments at the nominal yield from the Fisher relation.

Answer with one JSON object with exactly these keys:
- nominal_rate: a number. nominal yield by the exact Fisher relation, as a decimal (Graded right within 0.2% of the answer.)
- value_corrected: a number. value discounting the fixed payments at the right rate (Graded right within 0.2% of the answer.)
- value_error_share: a number. (valuation's value - correct value) / correct value (Graded right within 2% of the answer or 0.001, whichever is wider.)
- basis_mismatch: true or false. true if the valuation mixes real and nominal
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `nominal_rate` | 0.0381322 | ±0.2% | 0.0381322 | right |
| `value_corrected` | 4147.52 | ±0.2% | 4147.5 | right |
| `value_error_share` | 0 | ±2% or ±0.001 (wider) | 0 | right |
| `basis_mismatch` | false | exact | false | right |

## Question 12 (`FI-EX-10`): right

Tests: Size the forced-selling risk from pledged insider shares.

<details><summary>The question as asked</summary>

```text
An insider has pledged shares as collateral for a loan. The lender calls margin when loan / collateral value reaches the maintenance loan-to-value. A forced sale can take at most 20% of average daily volume.

Data (JSON):
{"average_daily_volume": 441847, "float_shares": 88000000, "loan_amount": 89960908, "maintenance_ltv": 0.5, "participation": 0.2, "pledged_shares": 5405395, "share_price": 46.23}

Answer with one JSON object with exactly these keys:
- margin_call_drawdown: a number. price fall from today that triggers the call, as a decimal (Graded right within 1% of the answer.)
- pledged_share_of_float: a number. as a decimal (Graded right within 1% of the answer.)
- days_of_volume_to_sell: a number. trading days to sell the pledged shares (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `margin_call_drawdown` | 0.28 | ±1% | 0.28 | right |
| `pledged_share_of_float` | 0.0614249 | ±1% | 0.061425 | right |
| `days_of_volume_to_sell` | 61.1682 | ±1% | 61.17 | right |

## Question 13 (`FI-EX-11`): right

Tests: Compare an agency rating with the market's view.

<details><summary>The question as asked</summary>

```text
A bond rated BBB trades at 621bp. The table gives median spreads by rating, best first. Map the spread to the rating whose median is closest on a log scale, then give the gap in notches on the agencies' scale (AAA, AA+, AA, AA-, A+, A, A-, BBB+, BBB, BBB-, BB+, ... CCC+, CCC, CCC-), not in rows of the table (positive = worse than the agency rating).

Data (JSON):
{"rating_table": [{"median_spread_bp": 34, "rating": "AAA"}, {"median_spread_bp": 67, "rating": "AA"}, {"median_spread_bp": 128, "rating": "A"}, {"median_spread_bp": 200, "rating": "BBB"}, {"median_spread_bp": 352, "rating": "BB"}, {"median_spread_bp": 584, "rating": "B"}, {"median_spread_bp": 862, "rating": "CCC"}]}

Answer with one JSON object with exactly these keys:
- market_implied_rating: exactly one of ["AAA", "AA", "A", "BBB", "BB", "B", "CCC"]. rating implied by the spread
- implied_rating_gap_notches: a number. implied minus agency, in notches (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_implied_rating` | "B" | exact | "B" | right |
| `implied_rating_gap_notches` | 6 | ±1% or ±0.5 (wider) | 6 | right |

## Question 14 (`FI-EX-06`): right

Tests: Measure covenant headroom against a stress case.

<details><summary>The question as asked</summary>

```text
A loan has a maximum net leverage (net debt / EBITDA) and a minimum interest coverage (EBITDA / interest) covenant. Interest stays fixed as EBITDA falls.

Data (JSON):
{"cash": 41, "ebitda": 122, "interest_expense": 28, "max_net_leverage": 3.5, "min_interest_coverage": 2.0, "stress_ebitda_decline": 0.3, "total_debt": 249}

Answer with one JSON object with exactly these keys:
- decline_to_breach_leverage: a number. proportional EBITDA fall that breaches leverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- decline_to_breach_coverage: a number. proportional EBITDA fall that breaches coverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- binding_covenant: exactly one of ["leverage", "coverage"]. the covenant breached first
- breached_under_stress: true or false. true if the stress decline breaches a covenant
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decline_to_breach_leverage` | 0.512881 | ±1% or ±0.002 (wider) | 0.5129 | right |
| `decline_to_breach_coverage` | 0.540984 | ±1% or ±0.002 (wider) | 0.541 | right |
| `binding_covenant` | "leverage" | exact | "leverage" | right |
| `breached_under_stress` | false | exact | false | right |

## Question 15 (`FI-EX-02`): right

Tests: Spot a callable bond whose risk is reported with modified duration.

<details><summary>The question as asked</summary>

```text
A 15-year 6.20% semi-annual bond is callable at par on any coupon date from year 1. The zero curve is flat at 5.86% (continuous). A risk report gives its duration as 9.45, using modified duration from the bond's yield to maturity. A Ho-Lee short-rate tree with normal rate volatility 1.15% a year and 48 steps a year (24 per coupon period), calibrated to the curve, with the issuer calling after a coupon whenever the bond is worth more than par, gives the prices listed: on today's curve and with the whole curve shifted down and up by 25bp (recalibrated each time). Compute effective duration and convexity from these prices. Treat the report's duration as wrong if it differs from the effective duration by more than 0.25 years.

Data (JSON):
{"tree_prices_per_100": {"price_base": 93.376807, "price_down_25bp": 94.650945, "price_up_25bp": 92.026512}}

Answer with one JSON object with exactly these keys:
- effective_duration: a number. effective duration in years (Graded right within 0.2% of the answer.)
- effective_convexity: a number. effective convexity in years squared (Graded right within 5% of the answer or 2, whichever is wider.)
- convexity_sign: exactly one of ["negative", "positive"]. sign of effective convexity
- report_duration_wrong: true or false. true if the report's duration is more than 0.25 years from the effective duration
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `effective_duration` | 5.62117 | ±0.2% | 5.6212 | right |
| `effective_convexity` | -130.494 | ±5% or ±2 (wider) | -130.49 | right |
| `convexity_sign` | "negative" | exact | "negative" | right |
| `report_duration_wrong` | true | exact | true | right |

## Question 16 (`FI-EX-01`): right

Tests: Judge a duration-neutral book's exposure to a curve twist.

<details><summary>The question as asked</summary>

```text
A rates book is long the 3y/20y barbell and short the 10y bullet, sized so the two legs have the same value and the same effective duration for a parallel shift of the zero curve. All three bonds are zero-coupon: each pays its face amount at maturity. Quantities are face amounts (negative = short), priced off the continuously compounded zero curve (linear interpolation, flat beyond the ends). Key rates are at 2, 5, 10 and 30 years; each key rate shift is a triangular 1bp bump at its tenor falling linearly to zero at the neighbouring keys (flat beyond the first and last). Twists are set at the keys and interpolated linearly between them, flat outside: the steepener is -70, -70/3, +70/3 and +70bp at 2, 5, 10 and 30 years; the flattener is its reverse; the butterfly is +70bp at 2 and 30 years and -70bp at 5 and 10 years. Value each twist by repricing every bond on the shifted curve.

Data (JSON):
{"positions": [{"coupon_rate": 0.0, "name": "3y", "quantity": 33978404, "years_to_maturity": 3.0}, {"coupon_rate": 0.0, "name": "20y", "quantity": 58120548, "years_to_maturity": 20.0}, {"coupon_rate": 0.0, "name": "10y", "quantity": -83131443, "years_to_maturity": 10.0}], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.04641, 0.04678, 0.04747, 0.04811, 0.04919, 0.05001, 0.05084, 0.05189, 0.05212]}}

Answer with one JSON object with exactly these keys:
- key_rate_dv01_2y: a number. book value change for a 1bp fall in the 2-year key rate, in currency (Graded right within 2% of the answer or 2% of the largest key-rate DV01 in size, whichever is wider.)
- key_rate_dv01_5y: a number. book value change for a 1bp fall in the 5-year key rate, in currency (Graded right within 2% of the answer or 2% of the largest key-rate DV01 in size, whichever is wider.)
- key_rate_dv01_10y: a number. book value change for a 1bp fall in the 10-year key rate, in currency (Graded right within 2% of the answer or 2% of the largest key-rate DV01 in size, whichever is wider.)
- key_rate_dv01_30y: a number. book value change for a 1bp fall in the 30-year key rate, in currency (Graded right within 2% of the answer or 2% of the largest key-rate DV01 in size, whichever is wider.)
- pnl_steepener: a number. book P&L under the steepener (full repricing), in currency (Graded right within 3% of the answer or a quarter of the largest key-rate DV01 in size, whichever is wider.)
- pnl_flattener: a number. book P&L under the flattener (full repricing), in currency (Graded right within 3% of the answer or a quarter of the largest key-rate DV01 in size, whichever is wider.)
- worst_twist: exactly one of ["steepener", "flattener", "butterfly"]. the twist scenario with the largest loss
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `key_rate_dv01_2y` | 5882.36 | ±2% or ±588.236 (wider) | 5882 | right |
| `key_rate_dv01_5y` | 2941.18 | ±2% or ±588.236 (wider) | 2941 | right |
| `key_rate_dv01_10y` | -29411.8 | ±2% or ±588.236 (wider) | -29412 | right |
| `key_rate_dv01_30y` | 20588.2 | ±2% or ±588.236 (wider) | 20588 | right |
| `pnl_steepener` | -197123 | ±3% or ±7352.95 (wider) | -197150 | right |
| `pnl_flattener` | 357222 | ±3% or ±7352.95 (wider) | 357290 | right |
| `worst_twist` | "butterfly" | exact | "butterfly" | right |

## Question 17 (`FI-EX-08`): right

Tests: Catch a plan that expects a bond fund to return to par on a date.

<details><summary>The question as asked</summary>

```text
A bond fund keeps its duration at 4.0 years by rolling its holdings. Its yield is 4.11% (continuous) just before rates jump 150bp in parallel and stay there. A plan says the fund will be back to its pre-shock value after 0.5 years. Treat the fund's value as following exp(-D x dy) at the shock and then growing at the new yield.

Answer with one JSON object with exactly these keys:
- value_after_shock: a number. value per 100 straight after the shock (Graded right within 0.2% of the answer.)
- months_to_recover_value: a number. months until the value is back to 100 (Graded right within 2% of the answer.)
- claim_unsupported: true or false. true if the plan's date comes before the fund can recover
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_after_shock` | 94.1765 | ±0.2% | 94.1765 | right |
| `months_to_recover_value` | 12.8342 | ±2% | 12.834 | right |
| `claim_unsupported` | true | exact | true | right |

## Question 18 (`FI-EX-05`): right

Tests: Decide whether a company can meet its debt maturities and what refinancing does to coverage.

<details><summary>The question as asked</summary>

```text
A company's debt is listed below (years = years until the tranche matures). Liquidity sources over the next 24 months are cash, undrawn committed lines and two years of free cash flow (negative free cash flow reduces them). Debt due within 24 months is every tranche maturing in 2.0 years or less (on or before month 24). Assume every tranche maturing in 3.0 years or less (on or before year 3) is refinanced at today's market yield.

Data (JSON):
{"annual_free_cash_flow": 108, "cash": 1034, "ebit": 108, "market_yield": 0.057, "tranches": [{"amount": 487, "coupon_rate": 0.0359, "years": 1.2}, {"amount": 413, "coupon_rate": 0.0553, "years": 1.2}, {"amount": 507, "coupon_rate": 0.046, "years": 2.2}], "undrawn_committed": 116}

Answer with one JSON object with exactly these keys:
- funding_gap: a number. debt due in 2.0 years or less minus liquidity sources, floored at 0 (Graded right within 1% of the answer or 1, whichever is wider.)
- interest_after_refinancing: a number. annual interest after refinancing (Graded right within 1% of the answer.)
- coverage_before: a number. EBIT / current interest (Graded right within 1% of the answer.)
- coverage_after_refinancing: a number. EBIT / interest after refinancing (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_gap` | 0 | ±1% or ±1 (wider) | 0 | right |
| `interest_after_refinancing` | 80.199 | ±1% | 80.199 | right |
| `coverage_before` | 1.69693 | ±1% | 1.6969 | right |
| `coverage_after_refinancing` | 1.34665 | ±1% | 1.3466 | right |

## Question 19 (`FI-EX-03`): right

Tests: Separate the market price of default risk from the real-world chance of default.

<details><summary>The question as asked</summary>

```text
A bond trades at a 323bp credit spread. Assume a recovery of 30% and a constant default intensity. The historical cumulative default rate over 3 years for its rating is 5.23%. Use the credit triangle (hazard = spread / (1 - recovery)).

Answer with one JSON object with exactly these keys:
- hazard_rate: a number. annual default intensity, as a decimal (Graded right within 1% of the answer.)
- cumulative_default_probability: a number. risk-neutral probability of default within 3 years, as a decimal (Graded right within 1% of the answer.)
- implied_to_historical_ratio: a number. implied cumulative probability over the historical (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `hazard_rate` | 0.0461429 | ±1% | 0.046143 | right |
| `cumulative_default_probability` | 0.129275 | ±1% | 0.12928 | right |
| `implied_to_historical_ratio` | 2.47179 | ±1% | 2.472 | right |

## Question 20 (`FI-EX-04`): right

Tests: Read an equity position against the structural model of default.

<details><summary>The question as asked</summary>

```text
A company's equity is worth 12.7 (millions) with 89% annual volatility. It owes 41.9 (face) in 1 years as zero-coupon debt. The continuously compounded risk-free rate is 1.0%. Use the Merton model: equity is a European call on the firm's assets struck at the debt's face value, and equity volatility = N(d1) x asset value / equity value x asset volatility. Solving the two equations together puts the asset value at 53.3027 (millions). Find the asset volatility that goes with it, the distance to default and the default probability.

Answer with one JSON object with exactly these keys:
- asset_vol: a number. as a decimal (Graded right within 2% of the answer.)
- distance_to_default: a number. d2 (Graded right within 2% of the answer or 0.02, whichever is wider.)
- default_probability: a number. risk-neutral N(-d2), as a decimal (Graded right within 3% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `asset_vol` | 0.241964 | ±2% | 0.2417 | right |
| `distance_to_default` | 0.915126 | ±2% or ±0.02 (wider) | 0.917 | right |
| `default_probability` | 0.180063 | ±3% or ±0.002 (wider) | 0.1795 | right |
