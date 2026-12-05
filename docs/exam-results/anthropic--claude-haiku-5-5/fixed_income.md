# Fixed income: bonds, rates, credit and capital structure (`fixed_income`): 18 of 20 right, passed

Pass mark 80% of 20 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 08:01 UTC, exam version `1e23d40ce5fa242c`, run `exm_01a24538ec529df1f02b55eb7d5dfa91`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `FI-EX-01` | Judge a duration-neutral book's exposure to a curve twist. | 2 of 2 |
| `FI-EX-02` | Spot a callable bond whose risk is reported with modified duration. | 2 of 2 |
| `FI-EX-03` | Separate the market price of default risk from the real-world chance of default. | 2 of 2 |
| `FI-EX-04` | Read an equity position against the structural model of default. | 2 of 2 |
| `FI-EX-05` | Decide whether a company can meet its debt maturities and what refinancing does to coverage. | 1 of 2 |
| `FI-EX-06` | Measure covenant headroom against a stress case. | 2 of 2 |
| `FI-EX-07` | Weigh carry and roll-down against normal rate moves. | 2 of 2 |
| `FI-EX-08` | Catch a plan that expects a bond fund to return to par on a date. | 1 of 1 |
| `FI-EX-09` | Catch a real yield applied to nominal cash flows. | 1 of 2 |
| `FI-EX-10` | Size the forced-selling risk from pledged insider shares. | 2 of 2 |
| `FI-EX-11` | Compare an agency rating with the market's view. | 1 of 1 |

## Question 1 (`FI-EX-05`): wrong

Tests: Decide whether a company can meet its debt maturities and what refinancing does to coverage.

<details><summary>The question as asked</summary>

```text
A company's debt is listed below (years = years until the tranche matures). Liquidity sources over the next 24 months are cash, undrawn committed lines and two years of free cash flow (negative free cash flow reduces them). Debt due within 24 months is every tranche maturing in 2.0 years or less (on or before month 24). Assume every tranche maturing in 3.0 years or less (on or before year 3) is refinanced at today's market yield.

Data (JSON):
{"annual_free_cash_flow": 2, "cash": 87, "ebit": 129, "market_yield": 0.083, "tranches": [{"amount": 578, "coupon_rate": 0.0416, "years": 0.9}, {"amount": 253, "coupon_rate": 0.0259, "years": 3.0}, {"amount": 518, "coupon_rate": 0.0507, "years": 2.8}], "undrawn_committed": 50}

Answer with one JSON object with exactly these keys:
- funding_gap: a number. debt due in 2.0 years or less minus liquidity sources, floored at 0 (Graded right within 1% of the answer or 1, whichever is wider.)
- interest_after_refinancing: a number. annual interest after refinancing (Graded right within 1% of the answer.)
- coverage_before: a number. EBIT / current interest (Graded right within 1% of the answer.)
- coverage_after_refinancing: a number. EBIT / interest after refinancing (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `funding_gap` | 437 | ±1% or ±1 (wider) | 437 | right |
| `interest_after_refinancing` | 111.967 | ±1% | 111.967 | right |
| `coverage_before` | 2.26873 | ±1% | 3.9258 | wrong |
| `coverage_after_refinancing` | 1.15213 | ±1% | 1.1521 | right |

## Question 2 (`FI-EX-02`): right

Tests: Spot a callable bond whose risk is reported with modified duration.

<details><summary>The question as asked</summary>

```text
A 10-year 4.50% semi-annual bond is callable at par on any coupon date from year 2. The zero curve is flat at 5.68% (continuous). A risk report gives its duration as 7.80, using modified duration from the bond's yield to maturity. A Ho-Lee short-rate tree with normal rate volatility 0.71% a year and 48 steps a year (24 per coupon period), calibrated to the curve, with the issuer calling after a coupon whenever the bond is worth more than par, gives the prices listed: on today's curve and with the whole curve shifted down and up by 25bp (recalibrated each time). Compute effective duration and convexity from these prices. Treat the report's duration as wrong if it differs from the effective duration by more than 0.25 years.

Data (JSON):
{"tree_prices_per_100": {"price_base": 89.498351, "price_down_25bp": 91.029827, "price_up_25bp": 87.942861}}

Answer with one JSON object with exactly these keys:
- effective_duration: a number. effective duration in years (Graded right within 0.2% of the answer.)
- effective_convexity: a number. effective convexity in years squared (Graded right within 5% of the answer or 2, whichever is wider.)
- convexity_sign: exactly one of ["negative", "positive"]. sign of effective convexity
- report_duration_wrong: true or false. true if the report's duration is more than 0.25 years from the effective duration
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `effective_duration` | 6.89838 | ±0.2% | 6.898 | right |
| `effective_convexity` | -42.933 | ±5% or ±2 (wider) | -42.93 | right |
| `convexity_sign` | "negative" | exact | "negative" | right |
| `report_duration_wrong` | true | exact | true | right |

## Question 3 (`FI-EX-04`): right

Tests: Read an equity position against the structural model of default.

<details><summary>The question as asked</summary>

```text
A company's equity is worth 14.8 (millions) with 85% annual volatility. It owes 29.3 (face) in 2 years as zero-coupon debt. The continuously compounded risk-free rate is 3.5%. Use the Merton model: equity is a European call on the firm's assets struck at the debt's face value, and equity volatility = N(d1) x asset value / equity value x asset volatility. Solving the two equations together puts the asset value at 39.5509 (millions). Find the asset volatility that goes with it, the distance to default and the default probability.

Answer with one JSON object with exactly these keys:
- asset_vol: a number. as a decimal (Graded right within 2% of the answer.)
- distance_to_default: a number. d2 (Graded right within 2% of the answer or 0.02, whichever is wider.)
- default_probability: a number. risk-neutral N(-d2), as a decimal (Graded right within 3% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `asset_vol` | 0.383282 | ±2% | 0.383 | right |
| `distance_to_default` | 0.411584 | ±2% or ±0.02 (wider) | 0.4115 | right |
| `default_probability` | 0.340322 | ±3% or ±0.002 (wider) | 0.3404 | right |

## Question 4 (`FI-EX-01`): right

Tests: Judge a duration-neutral book's exposure to a curve twist.

<details><summary>The question as asked</summary>

```text
A rates book is long the 1y/10y barbell and short the 5y bullet, sized so the two legs have the same value and the same effective duration for a parallel shift of the zero curve. All three bonds are zero-coupon: each pays its face amount at maturity. Quantities are face amounts (negative = short), priced off the continuously compounded zero curve (linear interpolation, flat beyond the ends). Key rates are at 2, 5, 10 and 30 years; each key rate shift is a triangular 1bp bump at its tenor falling linearly to zero at the neighbouring keys (flat beyond the first and last). Twists are set at the keys and interpolated linearly between them, flat outside: the steepener is -50, -50/3, +50/3 and +50bp at 2, 5, 10 and 30 years; the flattener is its reverse; the butterfly is +50bp at 2 and 30 years and -50bp at 5 and 10 years. Value each twist by repricing every bond on the shifted curve.

Data (JSON):
{"positions": [{"coupon_rate": 0.0, "name": "1y", "quantity": 14336508, "years_to_maturity": 1.0}, {"coupon_rate": 0.0, "name": "10y", "quantity": 17293755, "years_to_maturity": 10.0}, {"coupon_rate": 0.0, "name": "5y", "quantity": -30620687, "years_to_maturity": 5.0}], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.02986, 0.03172, 0.03482, 0.03722, 0.04056, 0.04259, 0.04424, 0.04559, 0.04571]}}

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
| `key_rate_dv01_2y` | 1388.89 | ±2% or ±250 (wider) | 1388.89 | right |
| `key_rate_dv01_5y` | -12500 | ±2% or ±250 (wider) | -12500.1 | right |
| `key_rate_dv01_10y` | 11111.1 | ±2% or ±250 (wider) | 11111.1 | right |
| `key_rate_dv01_30y` | 0 | ±2% or ±250 (wider) | 0 | right |
| `pnl_steepener` | -323236 | ±3% or ±3125 (wider) | -323236 | right |
| `pnl_flattener` | 324934 | ±3% or ±3125 (wider) | 324935 | right |
| `worst_twist` | "steepener" | exact | "steepener" | right |

## Question 5 (`FI-EX-09`): right

Tests: Catch a real yield applied to nominal cash flows.

<details><summary>The question as asked</summary>

```text
A contract pays a fixed 413 a year (not indexed to inflation) for 15 years, first payment in one year. The real yield is 2.52% and expected inflation is 3.87%, both annually compounded. A valuation discounts the payments at the real yield.

Answer with one JSON object with exactly these keys:
- nominal_rate: a number. nominal yield by the exact Fisher relation, as a decimal (Graded right within 0.2% of the answer.)
- value_corrected: a number. value discounting the fixed payments at the right rate (Graded right within 0.2% of the answer.)
- value_error_share: a number. (valuation's value - correct value) / correct value (Graded right within 2% of the answer or 0.001, whichever is wider.)
- basis_mismatch: true or false. true if the valuation mixes real and nominal
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `nominal_rate` | 0.0648752 | ±0.2% | 0.064875 | right |
| `value_corrected` | 3886.42 | ±0.2% | 3886.12 | right |
| `value_error_share` | 0.313805 | ±2% or ±0.001 (wider) | 0.3139 | right |
| `basis_mismatch` | true | exact | true | right |

## Question 6 (`FI-EX-10`): right

Tests: Size the forced-selling risk from pledged insider shares.

<details><summary>The question as asked</summary>

```text
An insider has pledged shares as collateral for a loan. The lender calls margin when loan / collateral value reaches the maintenance loan-to-value. A forced sale can take at most 20% of average daily volume.

Data (JSON):
{"average_daily_volume": 3145067, "float_shares": 488000000, "loan_amount": 782285260, "maintenance_ltv": 0.6, "participation": 0.2, "pledged_shares": 17684358, "share_price": 110.59}

Answer with one JSON object with exactly these keys:
- margin_call_drawdown: a number. price fall from today that triggers the call, as a decimal (Graded right within 1% of the answer.)
- pledged_share_of_float: a number. as a decimal (Graded right within 1% of the answer.)
- days_of_volume_to_sell: a number. trading days to sell the pledged shares (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `margin_call_drawdown` | 0.333333 | ±1% | 0.3333 | right |
| `pledged_share_of_float` | 0.0362384 | ±1% | 0.036238 | right |
| `days_of_volume_to_sell` | 28.1144 | ±1% | 28.114 | right |

## Question 7 (`FI-EX-03`): right

Tests: Separate the market price of default risk from the real-world chance of default.

<details><summary>The question as asked</summary>

```text
A bond trades at a 93bp credit spread. Assume a recovery of 50% and a constant default intensity. The historical cumulative default rate over 3 years for its rating is 4.32%. Use the credit triangle (hazard = spread / (1 - recovery)).

Answer with one JSON object with exactly these keys:
- hazard_rate: a number. annual default intensity, as a decimal (Graded right within 1% of the answer.)
- cumulative_default_probability: a number. risk-neutral probability of default within 3 years, as a decimal (Graded right within 1% of the answer.)
- implied_to_historical_ratio: a number. implied cumulative probability over the historical (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `hazard_rate` | 0.0186 | ±1% | 0.0186 | right |
| `cumulative_default_probability` | 0.0542717 | ±1% | 0.054272 | right |
| `implied_to_historical_ratio` | 1.25629 | ±1% | 1.2563 | right |

## Question 8 (`FI-EX-07`): right

Tests: Weigh carry and roll-down against normal rate moves.

<details><summary>The question as asked</summary>

```text
Hold a 10-year zero-coupon bond (it pays 100 at maturity and nothing before) for 1 year. Price it off the continuously compounded zero curve (linear interpolation between tenors). If the curve is unchanged, the bond rolls down it. The breakeven is the parallel rise in the whole zero curve at the horizon that makes the total return over the hold zero (reprice the bond on the shifted curve). The history lists 12 past changes in the bond's yield over 1-year periods, in bp; use their sample standard deviation (ddof 1).

Data (JSON):
{"yield_changes_bp": [25.8, 69.4, 66.6, -47.7, -19.7, -34.0, -114.6, -23.8, 57.1, 39.0, -18.2, -10.0], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.02474, 0.02605, 0.02818, 0.02981, 0.03199, 0.03325, 0.03421, 0.03486, 0.03486]}}

Answer with one JSON object with exactly these keys:
- carry_rolldown_return: a number. return over the hold if the curve is unchanged, as a decimal (Graded right within 1% of the answer or 0.0002, whichever is wider.)
- breakeven_yield_rise_bp: a number. parallel rise in the zero curve at the horizon that wipes it out, bp (Graded right within 0.5% of the answer or 0.2, whichever is wider.)
- breakeven_in_sd: a number. breakeven rise over the sample standard deviation of the yield changes (Graded right within 1.5% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carry_rolldown_return` | 0.0377864 | ±1% or ±0.0002 (wider) | 0.03779 | right |
| `breakeven_yield_rise_bp` | 41.2111 | ±0.5% or ±0.2 (wider) | 41.21 | right |
| `breakeven_in_sd` | 0.756538 | ±1.5% or ±0.005 (wider) | 0.7566 | right |

## Question 9 (`FI-EX-06`): right

Tests: Measure covenant headroom against a stress case.

<details><summary>The question as asked</summary>

```text
A loan has a maximum net leverage (net debt / EBITDA) and a minimum interest coverage (EBITDA / interest) covenant. Interest stays fixed as EBITDA falls.

Data (JSON):
{"cash": 11, "ebitda": 276, "interest_expense": 57, "max_net_leverage": 5.0, "min_interest_coverage": 2.0, "stress_ebitda_decline": 0.25, "total_debt": 1009}

Answer with one JSON object with exactly these keys:
- decline_to_breach_leverage: a number. proportional EBITDA fall that breaches leverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- decline_to_breach_coverage: a number. proportional EBITDA fall that breaches coverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- binding_covenant: exactly one of ["leverage", "coverage"]. the covenant breached first
- breached_under_stress: true or false. true if the stress decline breaches a covenant
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decline_to_breach_leverage` | 0.276812 | ±1% or ±0.002 (wider) | 0.2768 | right |
| `decline_to_breach_coverage` | 0.586957 | ±1% or ±0.002 (wider) | 0.587 | right |
| `binding_covenant` | "leverage" | exact | "leverage" | right |
| `breached_under_stress` | false | exact | false | right |

## Question 10 (`FI-EX-11`): right

Tests: Compare an agency rating with the market's view.

<details><summary>The question as asked</summary>

```text
A bond rated AA trades at 36bp. The table gives median spreads by rating, best first. Map the spread to the rating whose median is closest on a log scale, then give the gap in notches on the agencies' scale (AAA, AA+, AA, AA-, A+, A, A-, BBB+, BBB, BBB-, BB+, ... CCC+, CCC, CCC-), not in rows of the table (positive = worse than the agency rating).

Data (JSON):
{"rating_table": [{"median_spread_bp": 32, "rating": "AAA"}, {"median_spread_bp": 58, "rating": "AA"}, {"median_spread_bp": 109, "rating": "A"}, {"median_spread_bp": 173, "rating": "BBB"}, {"median_spread_bp": 274, "rating": "BB"}, {"median_spread_bp": 474, "rating": "B"}, {"median_spread_bp": 714, "rating": "CCC"}]}

Answer with one JSON object with exactly these keys:
- market_implied_rating: exactly one of ["AAA", "AA", "A", "BBB", "BB", "B", "CCC"]. rating implied by the spread
- implied_rating_gap_notches: a number. implied minus agency, in notches (Graded right within 1% of the answer or 0.5, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `market_implied_rating` | "AAA" | exact | "AAA" | right |
| `implied_rating_gap_notches` | -2 | ±1% or ±0.5 (wider) | -2 | right |

## Question 11 (`FI-EX-08`): right

Tests: Catch a plan that expects a bond fund to return to par on a date.

<details><summary>The question as asked</summary>

```text
A bond fund keeps its duration at 6.0 years by rolling its holdings. Its yield is 3.59% (continuous) just before rates jump 75bp in parallel and stay there. A plan says the fund will be back to its pre-shock value after 1.8 years. Treat the fund's value as following exp(-D x dy) at the shock and then growing at the new yield.

Answer with one JSON object with exactly these keys:
- value_after_shock: a number. value per 100 straight after the shock (Graded right within 0.2% of the answer.)
- months_to_recover_value: a number. months until the value is back to 100 (Graded right within 2% of the answer.)
- claim_unsupported: true or false. true if the plan's date comes before the fund can recover
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `value_after_shock` | 95.5997 | ±0.2% | 95.6 | right |
| `months_to_recover_value` | 12.4424 | ±2% | 12.44 | right |
| `claim_unsupported` | false | exact | false | right |

## Question 12 (`FI-EX-05`): right

Tests: Decide whether a company can meet its debt maturities and what refinancing does to coverage.

<details><summary>The question as asked</summary>

```text
A company's debt is listed below (years = years until the tranche matures). Liquidity sources over the next 24 months are cash, undrawn committed lines and two years of free cash flow (negative free cash flow reduces them). Debt due within 24 months is every tranche maturing in 2.0 years or less (on or before month 24). Assume every tranche maturing in 3.0 years or less (on or before year 3) is refinanced at today's market yield.

Data (JSON):
{"annual_free_cash_flow": 64, "cash": 628, "ebit": 105, "market_yield": 0.0683, "tranches": [{"amount": 385, "coupon_rate": 0.0598, "years": 2.3}, {"amount": 500, "coupon_rate": 0.0271, "years": 5.7}, {"amount": 534, "coupon_rate": 0.0297, "years": 1.1}], "undrawn_committed": 141}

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
| `interest_after_refinancing` | 76.3177 | ±1% | 76.3177 | right |
| `coverage_before` | 2.00256 | ±1% | 2.0026 | right |
| `coverage_after_refinancing` | 1.37583 | ±1% | 1.3758 | right |

## Question 13 (`FI-EX-02`): right

Tests: Spot a callable bond whose risk is reported with modified duration.

<details><summary>The question as asked</summary>

```text
A 10-year 5.50% semi-annual bond is callable at par on any coupon date from year 5. The zero curve is flat at 6.61% (continuous). A risk report gives its duration as 6.47, using effective duration from its own rate tree with the call. A Ho-Lee short-rate tree with normal rate volatility 1.19% a year and 48 steps a year (24 per coupon period), calibrated to the curve, with the issuer calling after a coupon whenever the bond is worth more than par, gives the prices listed: on today's curve and with the whole curve shifted down and up by 25bp (recalibrated each time). Compute effective duration and convexity from these prices. Treat the report's duration as wrong if it differs from the effective duration by more than 0.25 years.

Data (JSON):
{"tree_prices_per_100": {"price_base": 89.096273, "price_down_25bp": 90.555149, "price_up_25bp": 87.644114}}

Answer with one JSON object with exactly these keys:
- effective_duration: a number. effective duration in years (Graded right within 0.2% of the answer.)
- effective_convexity: a number. effective convexity in years squared (Graded right within 5% of the answer or 2, whichever is wider.)
- convexity_sign: exactly one of ["negative", "positive"]. sign of effective convexity
- report_duration_wrong: true or false. true if the report's duration is more than 0.25 years from the effective duration
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `effective_duration` | 6.53458 | ±0.2% | 6.535 | right |
| `effective_convexity` | 12.061 | ±5% or ±2 (wider) | 12.06 | right |
| `convexity_sign` | "positive" | exact | "positive" | right |
| `report_duration_wrong` | false | exact | false | right |

## Question 14 (`FI-EX-04`): right

Tests: Read an equity position against the structural model of default.

<details><summary>The question as asked</summary>

```text
A company's equity is worth 12.9 (millions) with 62% annual volatility. It owes 40.5 (face) in 2 years as zero-coupon debt. The continuously compounded risk-free rate is 5.0%. Use the Merton model: equity is a European call on the firm's assets struck at the debt's face value, and equity volatility = N(d1) x asset value / equity value x asset volatility. Solving the two equations together puts the asset value at 48.7953 (millions). Find the asset volatility that goes with it, the distance to default and the default probability.

Answer with one JSON object with exactly these keys:
- asset_vol: a number. as a decimal (Graded right within 2% of the answer.)
- distance_to_default: a number. d2 (Graded right within 2% of the answer or 0.02, whichever is wider.)
- default_probability: a number. risk-neutral N(-d2), as a decimal (Graded right within 3% of the answer or 0.002, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `asset_vol` | 0.184018 | ±2% | 0.184 | right |
| `distance_to_default` | 0.970141 | ±2% or ±0.02 (wider) | 0.97 | right |
| `default_probability` | 0.165988 | ±3% or ±0.002 (wider) | 0.166 | right |

## Question 15 (`FI-EX-01`): right

Tests: Judge a duration-neutral book's exposure to a curve twist.

<details><summary>The question as asked</summary>

```text
A rates book is long the 10y bullet and short the 3y/20y barbell, sized so the two legs have the same value and the same effective duration for a parallel shift of the zero curve. All three bonds are zero-coupon: each pays its face amount at maturity. Quantities are face amounts (negative = short), priced off the continuously compounded zero curve (linear interpolation, flat beyond the ends). Key rates are at 2, 5, 10 and 30 years; each key rate shift is a triangular 1bp bump at its tenor falling linearly to zero at the neighbouring keys (flat beyond the first and last). Twists are set at the keys and interpolated linearly between them, flat outside: the steepener is -50, -50/3, +50/3 and +50bp at 2, 5, 10 and 30 years; the flattener is its reverse; the butterfly is +50bp at 2 and 30 years and -50bp at 5 and 10 years. Value each twist by repricing every bond on the shifted curve.

Data (JSON):
{"positions": [{"coupon_rate": 0.0, "name": "3y", "quantity": -31499609, "years_to_maturity": 3.0}, {"coupon_rate": 0.0, "name": "20y", "quantity": -30905039, "years_to_maturity": 20.0}, {"coupon_rate": 0.0, "name": "10y", "quantity": 61807394, "years_to_maturity": 10.0}], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.02334, 0.0233, 0.02311, 0.02286, 0.0223, 0.02179, 0.0212, 0.02031, 0.02009]}}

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
| `key_rate_dv01_2y` | -5882.36 | ±2% or ±588.236 (wider) | -5882.35 | right |
| `key_rate_dv01_5y` | -2941.18 | ±2% or ±588.236 (wider) | -2941.18 | right |
| `key_rate_dv01_10y` | 29411.8 | ±2% or ±588.236 (wider) | 29407.7 | right |
| `key_rate_dv01_30y` | -20588.2 | ±2% or ±588.236 (wider) | -20587.8 | right |
| `pnl_steepener` | 156222 | ±3% or ±7352.95 (wider) | 156265 | right |
| `pnl_flattener` | -237874 | ±3% or ±7352.95 (wider) | -237917 | right |
| `worst_twist` | "flattener" | exact | "flattener" | right |

## Question 16 (`FI-EX-09`): wrong

Tests: Catch a real yield applied to nominal cash flows.

<details><summary>The question as asked</summary>

```text
A contract pays a fixed 334 a year (not indexed to inflation) for 17 years, first payment in one year. The real yield is 2.36% and expected inflation is 4.26%, both annually compounded. A valuation discounts the payments at the nominal yield from the Fisher relation.

Answer with one JSON object with exactly these keys:
- nominal_rate: a number. nominal yield by the exact Fisher relation, as a decimal (Graded right within 0.2% of the answer.)
- value_corrected: a number. value discounting the fixed payments at the right rate (Graded right within 0.2% of the answer.)
- value_error_share: a number. (valuation's value - correct value) / correct value (Graded right within 2% of the answer or 0.001, whichever is wider.)
- basis_mismatch: true or false. true if the valuation mixes real and nominal
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `nominal_rate` | 0.0672054 | ±0.2% | 0.067205 | right |
| `value_corrected` | 3324.99 | ±0.2% | 3325.25 | right |
| `value_error_share` | 0 | ±2% or ±0.001 (wider) | 0.007 | wrong |
| `basis_mismatch` | false | exact | false | right |

## Question 17 (`FI-EX-10`): right

Tests: Size the forced-selling risk from pledged insider shares.

<details><summary>The question as asked</summary>

```text
An insider has pledged shares as collateral for a loan. The lender calls margin when loan / collateral value reaches the maintenance loan-to-value. A forced sale can take at most 20% of average daily volume.

Data (JSON):
{"average_daily_volume": 851531, "float_shares": 177000000, "loan_amount": 388042551, "maintenance_ltv": 0.7, "participation": 0.2, "pledged_shares": 11486632, "share_price": 102.37}

Answer with one JSON object with exactly these keys:
- margin_call_drawdown: a number. price fall from today that triggers the call, as a decimal (Graded right within 1% of the answer.)
- pledged_share_of_float: a number. as a decimal (Graded right within 1% of the answer.)
- days_of_volume_to_sell: a number. trading days to sell the pledged shares (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `margin_call_drawdown` | 0.528571 | ±1% | 0.5286 | right |
| `pledged_share_of_float` | 0.0648962 | ±1% | 0.0649 | right |
| `days_of_volume_to_sell` | 67.4469 | ±1% | 67.45 | right |

## Question 18 (`FI-EX-03`): right

Tests: Separate the market price of default risk from the real-world chance of default.

<details><summary>The question as asked</summary>

```text
A bond trades at a 361bp credit spread. Assume a recovery of 25% and a constant default intensity. The historical cumulative default rate over 3 years for its rating is 10.78%. Use the credit triangle (hazard = spread / (1 - recovery)).

Answer with one JSON object with exactly these keys:
- hazard_rate: a number. annual default intensity, as a decimal (Graded right within 1% of the answer.)
- cumulative_default_probability: a number. risk-neutral probability of default within 3 years, as a decimal (Graded right within 1% of the answer.)
- implied_to_historical_ratio: a number. implied cumulative probability over the historical (Graded right within 1% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `hazard_rate` | 0.0481333 | ±1% | 0.048133 | right |
| `cumulative_default_probability` | 0.134459 | ±1% | 0.134461 | right |
| `implied_to_historical_ratio` | 1.2473 | ±1% | 1.2473 | right |

## Question 19 (`FI-EX-07`): right

Tests: Weigh carry and roll-down against normal rate moves.

<details><summary>The question as asked</summary>

```text
Hold a 7-year zero-coupon bond (it pays 100 at maturity and nothing before) for 2 years. Price it off the continuously compounded zero curve (linear interpolation between tenors). If the curve is unchanged, the bond rolls down it. The breakeven is the parallel rise in the whole zero curve at the horizon that makes the total return over the hold zero (reprice the bond on the shifted curve). The history lists 12 past changes in the bond's yield over 2-year periods, in bp; use their sample standard deviation (ddof 1).

Data (JSON):
{"yield_changes_bp": [-238.2, -27.7, -207.3, -169.7, 159.9, 62.4, -57.7, -176.1, -199.2, -119.6, 28.9, 72.7], "zero_curve": {"tenors": [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0], "zero_rates": [0.04624, 0.04823, 0.05148, 0.05395, 0.05726, 0.05918, 0.06063, 0.0616, 0.0616]}}

Answer with one JSON object with exactly these keys:
- carry_rolldown_return: a number. return over the hold if the curve is unchanged, as a decimal (Graded right within 1% of the answer or 0.0002, whichever is wider.)
- breakeven_yield_rise_bp: a number. parallel rise in the zero curve at the horizon that wipes it out, bp (Graded right within 0.5% of the answer or 0.2, whichever is wider.)
- breakeven_in_sd: a number. breakeven rise over the sample standard deviation of the yield changes (Graded right within 1.5% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `carry_rolldown_return` | 0.136508 | ±1% or ±0.0002 (wider) | 0.13652 | right |
| `breakeven_yield_rise_bp` | 255.92 | ±0.5% or ±0.2 (wider) | 255.92 | right |
| `breakeven_in_sd` | 1.94788 | ±1.5% or ±0.005 (wider) | 1.9478 | right |

## Question 20 (`FI-EX-06`): right

Tests: Measure covenant headroom against a stress case.

<details><summary>The question as asked</summary>

```text
A loan has a maximum net leverage (net debt / EBITDA) and a minimum interest coverage (EBITDA / interest) covenant. Interest stays fixed as EBITDA falls.

Data (JSON):
{"cash": 75, "ebitda": 372, "interest_expense": 48, "max_net_leverage": 5.0, "min_interest_coverage": 2.5, "stress_ebitda_decline": 0.25, "total_debt": 1218}

Answer with one JSON object with exactly these keys:
- decline_to_breach_leverage: a number. proportional EBITDA fall that breaches leverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- decline_to_breach_coverage: a number. proportional EBITDA fall that breaches coverage, as a decimal (Graded right within 1% of the answer or 0.002, whichever is wider.)
- binding_covenant: exactly one of ["leverage", "coverage"]. the covenant breached first
- breached_under_stress: true or false. true if the stress decline breaches a covenant
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `decline_to_breach_leverage` | 0.385484 | ±1% or ±0.002 (wider) | 0.3855 | right |
| `decline_to_breach_coverage` | 0.677419 | ±1% or ±0.002 (wider) | 0.6774 | right |
| `binding_covenant` | "leverage" | exact | "leverage" | right |
| `breached_under_stress` | false | exact | false | right |
