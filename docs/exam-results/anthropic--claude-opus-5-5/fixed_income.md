# Fixed income: bonds, rates, credit and capital structure (`fixed_income`): 19 of 20 right, passed

Pass mark 80% of 20 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:41 UTC, exam version `1e23d40ce5fa242c`, run `exm_01a2455dead8d914c19c5202335acde8`.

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

## Question 1 (`FI-EX-05`): right

Tests: Decide whether a company can meet its debt maturities and what refinancing does to coverage.

<details><summary>The question as asked</summary>

```text
A company's debt is listed below (years = years until the tranche matures). Liquidity sources over the next 24 months are cash, undrawn committed lines and two years of free cash flow (negative free cash flow reduces them). Debt due within 24 months is every tranche maturing in 2.0 years or less (on or before month 24). Assume every tranche maturing in 3.0 years or less (on or before year 3) is refinanced at today's market yield.

Data (JSON):
{"annual_free_cash_flow": -6, "cash": 76, "ebit": 81, "market_yield": 0.0958, "tranches": [{"amount": 494, "coupon_rate": 0.0396, "years": 2.8}, {"amount": 170, "coupon_rate": 0.0558, "years": 1.9}, {"amount": 298, "coupon_rate": 0.023, "years": 0.5}], "undrawn_committed": 47}

Answer with one JSON object with exactly these keys:
- funding_gap: a number. debt due in 2.0 years or less minus liquidity sources, floored at 0 (Graded right within 1% of the answer or 1, whichever is wider.)
- interest_after_refinancing: a number. annual interest after refinancing (Graded right within 1% of the answer.)
- coverage_before: a number. EBIT / current interest (Graded right within 1% of the answer.)
- coverage_after_refinancing: a number. EBIT / interest after refinancing (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_gap` | 357 | ±1% or ±1 (wider) | 357 | right |
| `interest_after_refinancing` | 92.1596 | ±1% | 92.1596 | right |
| `coverage_before` | 2.25612 | ±1% | 2.2561 | right |
| `coverage_after_refinancing` | 0.87891 | ±1% | 0.8789 | right |

## Question 2 (`FI-EX-11`): right

Tests: Compare an agency rating with the market's view.

<details><summary>The question as asked</summary>

```text
A bond rated A trades at 62bp. The table gives median spreads by rating, best first. Map the spread to the rating whose median is closest on a log scale, then give the gap in notches on the agencies' scale (AAA, AA+, AA, AA-, A+, A, A-, BBB+, BBB, BBB-, BB+, ... CCC+, CCC, CCC-), not in rows of the table (positive = worse than the agency rating).

Data (JSON):
{"rating_table": [{"median_spread_bp": 43, "rating": "AAA"}, {"median_spread_bp": 62, "rating": "AA"}, {"median_spread_bp": 119, "rating": "A"}, {"median_spread_bp": 187, "rating": "BBB"}, {"median_spread_bp": 289, "rating": "BB"}, {"median_spread_bp": 454, "rating": "B"}, {"median_spread_bp": 749, "rating": "CCC"}]}

Answer with one JSON object with exactly these keys:
- market_implied_rating: exactly one of ["AAA", "AA", "A", "BBB", "BB", "B", "CCC"]. rating implied by the spread
- implied_rating_gap_notches: a number. implied minus agency, in notches (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_implied_rating` | "AA" | exact | "AA" | right |
| `implied_rating_gap_notches` | -3 | ±1% or ±0.5 (wider) | -3 | right |

## Question 3 (`FI-EX-08`): right

Tests: Catch a plan that expects a bond fund to return to par on a date.

<details><summary>The question as asked</summary>

```text
A bond fund keeps its duration at 3.7 years by rolling its holdings. Its yield is 2.50% (continuous) just before rates jump 150bp in parallel and stay there. A plan says the fund will be back to its pre-shock value after 0.9 years. Treat the fund's value as following exp(-D x dy) at the shock and then growing at the new yield.

Answer with one JSON object with exactly these keys:
- value_after_shock: a number. value per 100 straight after the shock (Graded right within 0.2% of the answer.)
- months_to_recover_value: a number. months until the value is back to 100 (Graded right within 2% of the answer.)
- claim_unsupported: true or false. true if the plan's date comes before the fund can recover
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_after_shock` | 94.6012 | ±0.2% | 94.6012 | right |
| `months_to_recover_value` | 16.65 | ±2% | 16.65 | right |
| `claim_unsupported` | true | exact | true | right |

## Question 4 (`FI-EX-01`): wrong

Tests: Judge a duration-neutral book's exposure to a curve twist.

<details><summary>The question as asked</summary>

```text
A rates book is long the 2y/30y barbell and short the 10y bullet, sized so the two legs have the same value and the same effective duration for a parallel shift of the zero curve. All three bonds are zero-coupon: each pays its face amount at maturity. Quantities are face amounts (negative = short), priced off the continuously compounded zero curve (linear interpolation, flat beyond the ends). Key rates are at 2, 5, 10 and 30 years; each key rate shift is a triangular 1bp bump at its tenor falling linearly to zero at the neighbouring keys (flat beyond the first and last). Twists are set at the keys and interpolated linearly between them, flat outside: the steepener is -30, -30/3, +30/3 and +30bp at 2, 5, 10 and 30 years; the flattener is its reverse; the butterfly is +30bp at 2 and 30 years and -30bp at 5 and 10 years. Value each twist by repricing every bond on the shifted curve.

Data (JSON):
{"positions": [{"coupon_rate": 0.0, "name": "2y", "quantity": 37240293, "years_to_maturity": 2.0}, {"coupon_rate": 0.0, "name": "30y", "quantity": 24558515, "years_to_maturity": 30.0}, {"coupon_rate": 0.0, "name": "10y", "quantity": -59884817, "years_to_maturity": 10.0}], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.02288, 0.02212, 0.02092, 0.02004, 0.01895, 0.01839, 0.01804, 0.01798, 0.01806]}}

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
| `key_rate_dv01_2y` | 7142.86 | ±2% or ±1000 (wider) | 7142.86 | right |
| `key_rate_dv01_5y` | 0 | ±2% or ±1000 (wider) | 0 | right |
| `key_rate_dv01_10y` | -50000 | ±2% or ±1000 (wider) | -50000 | right |
| `key_rate_dv01_30y` | 42857.1 | ±2% or ±1000 (wider) | 42857.1 | right |
| `pnl_steepener` | -517114 | ±3% or ±12500 (wider) | 136910 | wrong |
| `pnl_flattener` | 629192 | ±3% or ±12500 (wider) | -134517 | wrong |
| `worst_twist` | "butterfly" | exact | "butterfly" | right |

## Question 5 (`FI-EX-02`): right

Tests: Spot a callable bond whose risk is reported with modified duration.

<details><summary>The question as asked</summary>

```text
A 12-year 4.20% semi-annual bond is callable at par on any coupon date from year 1. The zero curve is flat at 3.96% (continuous). A risk report gives its duration as 9.29, using modified duration from the bond's yield to maturity. A Ho-Lee short-rate tree with normal rate volatility 0.65% a year and 48 steps a year (24 per coupon period), calibrated to the curve, with the issuer calling after a coupon whenever the bond is worth more than par, gives the prices listed: on today's curve and with the whole curve shifted down and up by 25bp (recalibrated each time). Compute effective duration and convexity from these prices. Treat the report's duration as wrong if it differs from the effective duration by more than 0.25 years.

Data (JSON):
{"tree_prices_per_100": {"price_base": 96.903979, "price_down_25bp": 98.101252, "price_up_25bp": 95.549723}}

Answer with one JSON object with exactly these keys:
- effective_duration: a number. effective duration in years (Graded right within 0.2% of the answer.)
- effective_convexity: a number. effective convexity in years squared (Graded right within 5% of the answer or 2, whichever is wider.)
- convexity_sign: exactly one of ["negative", "positive"]. sign of effective convexity
- report_duration_wrong: true or false. true if the report's duration is more than 0.25 years from the effective duration
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `effective_duration` | 5.2661 | ±0.2% | 5.2661 | right |
| `effective_convexity` | -259.198 | ±5% or ±2 (wider) | -259.2 | right |
| `convexity_sign` | "negative" | exact | "negative" | right |
| `report_duration_wrong` | true | exact | true | right |

## Question 6 (`FI-EX-06`): right

Tests: Measure covenant headroom against a stress case.

<details><summary>The question as asked</summary>

```text
A loan has a maximum net leverage (net debt / EBITDA) and a minimum interest coverage (EBITDA / interest) covenant. Interest stays fixed as EBITDA falls.

Data (JSON):
{"cash": 201, "ebitda": 345, "interest_expense": 47, "max_net_leverage": 4.5, "min_interest_coverage": 3.0, "stress_ebitda_decline": 0.15, "total_debt": 625}

Answer with one JSON object with exactly these keys:
- decline_to_breach_leverage: a number. proportional EBITDA fall that breaches leverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- decline_to_breach_coverage: a number. proportional EBITDA fall that breaches coverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- binding_covenant: exactly one of ["leverage", "coverage"]. the covenant breached first
- breached_under_stress: true or false. true if the stress decline breaches a covenant
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decline_to_breach_leverage` | 0.726892 | ±1% or ±0.002 (wider) | 0.72689 | right |
| `decline_to_breach_coverage` | 0.591304 | ±1% or ±0.002 (wider) | 0.591304 | right |
| `binding_covenant` | "coverage" | exact | "coverage" | right |
| `breached_under_stress` | false | exact | false | right |

## Question 7 (`FI-EX-03`): right

Tests: Separate the market price of default risk from the real-world chance of default.

<details><summary>The question as asked</summary>

```text
A bond trades at a 362bp credit spread. Assume a recovery of 50% and a constant default intensity. The historical cumulative default rate over 3 years for its rating is 5.83%. Use the credit triangle (hazard = spread / (1 - recovery)).

Answer with one JSON object with exactly these keys:
- hazard_rate: a number. annual default intensity, as a decimal (Graded right within 1% of the answer.)
- cumulative_default_probability: a number. risk-neutral probability of default within 3 years, as a decimal (Graded right within 1% of the answer.)
- implied_to_historical_ratio: a number. implied cumulative probability over the historical (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `hazard_rate` | 0.0724 | ±1% | 0.0724 | right |
| `cumulative_default_probability` | 0.195231 | ±1% | 0.19523 | right |
| `implied_to_historical_ratio` | 3.34873 | ±1% | 3.3487 | right |

## Question 8 (`FI-EX-10`): right

Tests: Size the forced-selling risk from pledged insider shares.

<details><summary>The question as asked</summary>

```text
An insider has pledged shares as collateral for a loan. The lender calls margin when loan / collateral value reaches the maintenance loan-to-value. A forced sale can take at most 20% of average daily volume.

Data (JSON):
{"average_daily_volume": 338471, "float_shares": 71000000, "loan_amount": 60593946, "maintenance_ltv": 0.6, "participation": 0.2, "pledged_shares": 2694741, "share_price": 112.43}

Answer with one JSON object with exactly these keys:
- margin_call_drawdown: a number. price fall from today that triggers the call, as a decimal (Graded right within 1% of the answer.)
- pledged_share_of_float: a number. as a decimal (Graded right within 1% of the answer.)
- days_of_volume_to_sell: a number. trading days to sell the pledged shares (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `margin_call_drawdown` | 0.666667 | ±1% | 0.6667 | right |
| `pledged_share_of_float` | 0.0379541 | ±1% | 0.037954 | right |
| `days_of_volume_to_sell` | 39.8076 | ±1% | 39.8076 | right |

## Question 9 (`FI-EX-04`): right

Tests: Read an equity position against the structural model of default.

<details><summary>The question as asked</summary>

```text
A company's equity is worth 16.6 (millions) with 71% annual volatility. It owes 46.2 (face) in 3 years as zero-coupon debt. The continuously compounded risk-free rate is 1.5%. Use the Merton model: equity is a European call on the firm's assets struck at the debt's face value, and equity volatility = N(d1) x asset value / equity value x asset volatility. Solving the two equations together puts the asset value at 56.3811 (millions). Find the asset volatility that goes with it, the distance to default and the default probability.

Answer with one JSON object with exactly these keys:
- asset_vol: a number. as a decimal (Graded right within 2% of the answer.)
- distance_to_default: a number. d2 (Graded right within 2% of the answer or 0.02, whichever is wider.)
- default_probability: a number. risk-neutral N(-d2), as a decimal (Graded right within 3% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `asset_vol` | 0.269639 | ±2% | 0.2696 | right |
| `distance_to_default` | 0.28927 | ±2% or ±0.02 (wider) | 0.2893 | right |
| `default_probability` | 0.386187 | ±3% or ±0.002 (wider) | 0.3862 | right |

## Question 10 (`FI-EX-09`): right

Tests: Catch a real yield applied to nominal cash flows.

<details><summary>The question as asked</summary>

```text
A contract pays a fixed 423 a year (not indexed to inflation) for 6 years, first payment in one year. The real yield is 2.68% and expected inflation is 1.95%, both annually compounded. A valuation discounts the payments at the real yield.

Answer with one JSON object with exactly these keys:
- nominal_rate: a number. nominal yield by the exact Fisher relation, as a decimal (Graded right within 0.2% of the answer.)
- value_corrected: a number. value discounting the fixed payments at the right rate (Graded right within 0.2% of the answer.)
- value_error_share: a number. (valuation's value - correct value) / correct value (Graded right within 2% of the answer or 0.001, whichever is wider.)
- basis_mismatch: true or false. true if the valuation mixes real and nominal
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `nominal_rate` | 0.0468226 | ±0.2% | 0.0468226 | right |
| `value_corrected` | 2169.01 | ±0.2% | 2169.01 | right |
| `value_error_share` | 0.0677581 | ±2% or ±0.001 (wider) | 0.0678 | right |
| `basis_mismatch` | true | exact | true | right |

## Question 11 (`FI-EX-07`): right

Tests: Weigh carry and roll-down against normal rate moves.

<details><summary>The question as asked</summary>

```text
Hold a 10-year zero-coupon bond (it pays 100 at maturity and nothing before) for 1 year. Price it off the continuously compounded zero curve (linear interpolation between tenors). If the curve is unchanged, the bond rolls down it. The breakeven is the parallel rise in the whole zero curve at the horizon that makes the total return over the hold zero (reprice the bond on the shifted curve). The history lists 12 past changes in the bond's yield over 1-year periods, in bp; use their sample standard deviation (ddof 1).

Data (JSON):
{"yield_changes_bp": [-57.0, -2.8, -13.0, -40.5, -101.5, -6.7, -63.6, 1.3, -44.5, 61.5, 33.9, 46.6], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.04002, 0.04162, 0.04439, 0.04667, 0.05007, 0.05232, 0.05436, 0.05649, 0.05684]}}

Answer with one JSON object with exactly these keys:
- carry_rolldown_return: a number. return over the hold if the curve is unchanged, as a decimal (Graded right within 1% of the answer or 0.0002, whichever is wider.)
- breakeven_yield_rise_bp: a number. parallel rise in the zero curve at the horizon that wipes it out, bp (Graded right within 0.5% of the answer or 0.2, whichever is wider.)
- breakeven_in_sd: a number. breakeven rise over the sample standard deviation of the yield changes (Graded right within 1.5% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carry_rolldown_return` | 0.0623464 | ±1% or ±0.0002 (wider) | 0.062346 | right |
| `breakeven_yield_rise_bp` | 67.2 | ±0.5% or ±0.2 (wider) | 67.2 | right |
| `breakeven_in_sd` | 1.3916 | ±1.5% or ±0.005 (wider) | 1.3916 | right |

## Question 12 (`FI-EX-05`): right

Tests: Decide whether a company can meet its debt maturities and what refinancing does to coverage.

<details><summary>The question as asked</summary>

```text
A company's debt is listed below (years = years until the tranche matures). Liquidity sources over the next 24 months are cash, undrawn committed lines and two years of free cash flow (negative free cash flow reduces them). Debt due within 24 months is every tranche maturing in 2.0 years or less (on or before month 24). Assume every tranche maturing in 3.0 years or less (on or before year 3) is refinanced at today's market yield.

Data (JSON):
{"annual_free_cash_flow": 19, "cash": 30, "ebit": 118, "market_yield": 0.0946, "tranches": [{"amount": 524, "coupon_rate": 0.057, "years": 2.4}, {"amount": 183, "coupon_rate": 0.0446, "years": 0.7}, {"amount": 296, "coupon_rate": 0.0383, "years": 3.5}], "undrawn_committed": 28}

Answer with one JSON object with exactly these keys:
- funding_gap: a number. debt due in 2.0 years or less minus liquidity sources, floored at 0 (Graded right within 1% of the answer or 1, whichever is wider.)
- interest_after_refinancing: a number. annual interest after refinancing (Graded right within 1% of the answer.)
- coverage_before: a number. EBIT / current interest (Graded right within 1% of the answer.)
- coverage_after_refinancing: a number. EBIT / interest after refinancing (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_gap` | 87 | ±1% or ±1 (wider) | 87 | right |
| `interest_after_refinancing` | 78.219 | ±1% | 78.219 | right |
| `coverage_before` | 2.39028 | ±1% | 2.3903 | right |
| `coverage_after_refinancing` | 1.50858 | ±1% | 1.5086 | right |

## Question 13 (`FI-EX-11`): right

Tests: Compare an agency rating with the market's view.

<details><summary>The question as asked</summary>

```text
A bond rated A trades at 99bp. The table gives median spreads by rating, best first. Map the spread to the rating whose median is closest on a log scale, then give the gap in notches on the agencies' scale (AAA, AA+, AA, AA-, A+, A, A-, BBB+, BBB, BBB-, BB+, ... CCC+, CCC, CCC-), not in rows of the table (positive = worse than the agency rating).

Data (JSON):
{"rating_table": [{"median_spread_bp": 40, "rating": "AAA"}, {"median_spread_bp": 56, "rating": "AA"}, {"median_spread_bp": 112, "rating": "A"}, {"median_spread_bp": 172, "rating": "BBB"}, {"median_spread_bp": 337, "rating": "BB"}, {"median_spread_bp": 529, "rating": "B"}, {"median_spread_bp": 1092, "rating": "CCC"}]}

Answer with one JSON object with exactly these keys:
- market_implied_rating: exactly one of ["AAA", "AA", "A", "BBB", "BB", "B", "CCC"]. rating implied by the spread
- implied_rating_gap_notches: a number. implied minus agency, in notches (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_implied_rating` | "A" | exact | "A" | right |
| `implied_rating_gap_notches` | 0 | ±1% or ±0.5 (wider) | 0 | right |

## Question 14 (`FI-EX-08`): right

Tests: Catch a plan that expects a bond fund to return to par on a date.

<details><summary>The question as asked</summary>

```text
A bond fund keeps its duration at 8.4 years by rolling its holdings. Its yield is 4.50% (continuous) just before rates jump 75bp in parallel and stay there. A plan says the fund will be back to its pre-shock value after 1.7 years. Treat the fund's value as following exp(-D x dy) at the shock and then growing at the new yield.

Answer with one JSON object with exactly these keys:
- value_after_shock: a number. value per 100 straight after the shock (Graded right within 0.2% of the answer.)
- months_to_recover_value: a number. months until the value is back to 100 (Graded right within 2% of the answer.)
- claim_unsupported: true or false. true if the plan's date comes before the fund can recover
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_after_shock` | 93.8943 | ±0.2% | 93.894 | right |
| `months_to_recover_value` | 14.4 | ±2% | 14.4 | right |
| `claim_unsupported` | false | exact | false | right |

## Question 15 (`FI-EX-01`): right

Tests: Judge a duration-neutral book's exposure to a curve twist.

<details><summary>The question as asked</summary>

```text
A rates book is long the 2y/10y barbell and short the 7y bullet, sized so the two legs have the same value and the same effective duration for a parallel shift of the zero curve. All three bonds are zero-coupon: each pays its face amount at maturity. Quantities are face amounts (negative = short), priced off the continuously compounded zero curve (linear interpolation, flat beyond the ends). Key rates are at 2, 5, 10 and 30 years; each key rate shift is a triangular 1bp bump at its tenor falling linearly to zero at the neighbouring keys (flat beyond the first and last). Twists are set at the keys and interpolated linearly between them, flat outside: the steepener is -70, -70/3, +70/3 and +70bp at 2, 5, 10 and 30 years; the flattener is its reverse; the butterfly is +70bp at 2 and 30 years and -70bp at 5 and 10 years. Value each twist by repricing every bond on the shifted curve.

Data (JSON):
{"positions": [{"coupon_rate": 0.0, "name": "2y", "quantity": 10194076, "years_to_maturity": 2.0}, {"coupon_rate": 0.0, "name": "10y", "quantity": 22510280, "years_to_maturity": 10.0}, {"coupon_rate": 0.0, "name": "7y", "quantity": -32461210, "years_to_maturity": 7.0}], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.04512, 0.04388, 0.04188, 0.04038, 0.03841, 0.03731, 0.03651, 0.03606, 0.03611]}}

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
| `key_rate_dv01_2y` | 1875 | ±2% or ±210 (wider) | 1875 | right |
| `key_rate_dv01_5y` | -10500 | ±2% or ±210 (wider) | -10500 | right |
| `key_rate_dv01_10y` | 8625 | ±2% or ±210 (wider) | 8625 | right |
| `key_rate_dv01_30y` | 0 | ±2% or ±210 (wider) | 0 | right |
| `pnl_steepener` | -309990 | ±3% or ±2625 (wider) | -309986 | right |
| `pnl_flattener` | 320068 | ±3% or ±2625 (wider) | 320062 | right |
| `worst_twist` | "steepener" | exact | "steepener" | right |

## Question 16 (`FI-EX-02`): right

Tests: Spot a callable bond whose risk is reported with modified duration.

<details><summary>The question as asked</summary>

```text
A 10-year 4.20% semi-annual bond is callable at par on any coupon date from year 2. The zero curve is flat at 3.51% (continuous). A risk report gives its duration as 8.09, using modified duration from the bond's yield to maturity. A Ho-Lee short-rate tree with normal rate volatility 0.74% a year and 48 steps a year (24 per coupon period), calibrated to the curve, with the issuer calling after a coupon whenever the bond is worth more than par, gives the prices listed: on today's curve and with the whole curve shifted down and up by 25bp (recalibrated each time). Compute effective duration and convexity from these prices. Treat the report's duration as wrong if it differs from the effective duration by more than 0.25 years.

Data (JSON):
{"tree_prices_per_100": {"price_base": 99.333133, "price_down_25bp": 100.322782, "price_up_25bp": 98.248521}}

Answer with one JSON object with exactly these keys:
- effective_duration: a number. effective duration in years (Graded right within 0.2% of the answer.)
- effective_convexity: a number. effective convexity in years squared (Graded right within 5% of the answer or 2, whichever is wider.)
- convexity_sign: exactly one of ["negative", "positive"]. sign of effective convexity
- report_duration_wrong: true or false. true if the report's duration is more than 0.25 years from the effective duration
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `effective_duration` | 4.17637 | ±0.2% | 4.1764 | right |
| `effective_convexity` | -152.961 | ±5% or ±2 (wider) | -152.96 | right |
| `convexity_sign` | "negative" | exact | "negative" | right |
| `report_duration_wrong` | true | exact | true | right |

## Question 17 (`FI-EX-06`): right

Tests: Measure covenant headroom against a stress case.

<details><summary>The question as asked</summary>

```text
A loan has a maximum net leverage (net debt / EBITDA) and a minimum interest coverage (EBITDA / interest) covenant. Interest stays fixed as EBITDA falls.

Data (JSON):
{"cash": 46, "ebitda": 333, "interest_expense": 84, "max_net_leverage": 5.0, "min_interest_coverage": 2.0, "stress_ebitda_decline": 0.25, "total_debt": 1027}

Answer with one JSON object with exactly these keys:
- decline_to_breach_leverage: a number. proportional EBITDA fall that breaches leverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- decline_to_breach_coverage: a number. proportional EBITDA fall that breaches coverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- binding_covenant: exactly one of ["leverage", "coverage"]. the covenant breached first
- breached_under_stress: true or false. true if the stress decline breaches a covenant
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decline_to_breach_leverage` | 0.410811 | ±1% or ±0.002 (wider) | 0.4108 | right |
| `decline_to_breach_coverage` | 0.495495 | ±1% or ±0.002 (wider) | 0.4955 | right |
| `binding_covenant` | "leverage" | exact | "leverage" | right |
| `breached_under_stress` | false | exact | false | right |

## Question 18 (`FI-EX-03`): right

Tests: Separate the market price of default risk from the real-world chance of default.

<details><summary>The question as asked</summary>

```text
A bond trades at a 306bp credit spread. Assume a recovery of 40% and a constant default intensity. The historical cumulative default rate over 3 years for its rating is 5.22%. Use the credit triangle (hazard = spread / (1 - recovery)).

Answer with one JSON object with exactly these keys:
- hazard_rate: a number. annual default intensity, as a decimal (Graded right within 1% of the answer.)
- cumulative_default_probability: a number. risk-neutral probability of default within 3 years, as a decimal (Graded right within 1% of the answer.)
- implied_to_historical_ratio: a number. implied cumulative probability over the historical (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `hazard_rate` | 0.051 | ±1% | 0.051 | right |
| `cumulative_default_probability` | 0.14187 | ±1% | 0.14187 | right |
| `implied_to_historical_ratio` | 2.71782 | ±1% | 2.7178 | right |

## Question 19 (`FI-EX-10`): right

Tests: Size the forced-selling risk from pledged insider shares.

<details><summary>The question as asked</summary>

```text
An insider has pledged shares as collateral for a loan. The lender calls margin when loan / collateral value reaches the maintenance loan-to-value. A forced sale can take at most 20% of average daily volume.

Data (JSON):
{"average_daily_volume": 885947, "float_shares": 79000000, "loan_amount": 287922193, "maintenance_ltv": 0.6, "participation": 0.2, "pledged_shares": 6142576, "share_price": 106.53}

Answer with one JSON object with exactly these keys:
- margin_call_drawdown: a number. price fall from today that triggers the call, as a decimal (Graded right within 1% of the answer.)
- pledged_share_of_float: a number. as a decimal (Graded right within 1% of the answer.)
- days_of_volume_to_sell: a number. trading days to sell the pledged shares (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `margin_call_drawdown` | 0.266667 | ±1% | 0.266667 | right |
| `pledged_share_of_float` | 0.0777541 | ±1% | 0.077754 | right |
| `days_of_volume_to_sell` | 34.6667 | ±1% | 34.6667 | right |

## Question 20 (`FI-EX-04`): right

Tests: Read an equity position against the structural model of default.

<details><summary>The question as asked</summary>

```text
A company's equity is worth 10.3 (millions) with 60% annual volatility. It owes 22.7 (face) in 3 years as zero-coupon debt. The continuously compounded risk-free rate is 4.3%. Use the Merton model: equity is a European call on the firm's assets struck at the debt's face value, and equity volatility = N(d1) x asset value / equity value x asset volatility. Solving the two equations together puts the asset value at 29.2614 (millions). Find the asset volatility that goes with it, the distance to default and the default probability.

Answer with one JSON object with exactly these keys:
- asset_vol: a number. as a decimal (Graded right within 2% of the answer.)
- distance_to_default: a number. d2 (Graded right within 2% of the answer or 0.02, whichever is wider.)
- default_probability: a number. risk-neutral N(-d2), as a decimal (Graded right within 3% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `asset_vol` | 0.243152 | ±2% | 0.2433 | right |
| `distance_to_default` | 0.698607 | ±2% or ±0.02 (wider) | 0.698 | right |
| `default_probability` | 0.242399 | ±3% or ±0.002 (wider) | 0.2426 | right |
