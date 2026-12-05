# Linear algebra, calculus, optimization and numerical methods (`math_numerical`): 23 of 24 right, passed

Pass mark 80% of 24 questions. Model `claude-sonnet-5-5` (anthropic), seed 735047349, taken 2026-12-05 08:41 UTC, exam version `b431b80c371d6230`, run `exm_01a2455d31cede5e8df31e2003f7b103`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MN-EX-01` | Decide whether a correlation matrix is usable, and repair it if not. | 2 of 2 |
| `MN-EX-02` | Judge whether a covariance estimate can safely be inverted. | 1 of 2 |
| `MN-EX-03` | Solve a constrained portfolio problem and read its multipliers. | 2 of 2 |
| `MN-EX-04` | Tell a minimum from a saddle point. | 2 of 2 |
| `MN-EX-05` | Size a Monte Carlo run for a required precision. | 2 of 2 |
| `MN-EX-06` | Choose a tree step count from a convergence table. | 2 of 2 |
| `MN-EX-07` | Pick a bump size for finite-difference Greeks. | 1 of 1 |
| `MN-EX-08` | Back out implied volatilities and flag impossible inputs. | 2 of 2 |
| `MN-EX-09` | Convert a rate between conventions and discount with it. | 1 of 1 |
| `MN-EX-10` | Estimate a bond's price change for a rate shock. | 2 of 2 |
| `MN-EX-11` | Bootstrap a zero curve and choose its interpolation. | 2 of 2 |
| `MN-EX-12` | Check a density implied by option prices. | 2 of 2 |
| `MN-EX-13` | Find floating-point errors in money arithmetic. | 2 of 2 |

## Question 1 (`MN-EX-08`): right

Tests: Back out implied volatilities and flag impossible inputs.

<details><summary>The question as asked</summary>

```text
An options feed lists six quotes on one stock (spot 80.8, rate 0.048 continuously compounded, no dividends, 2.0 years to expiry). A script dropped every put priced below intrinsic value as bad data. Back out implied volatilities (Black-Scholes for European, a 200-step tree for American), mark each quote that sits outside its no-arbitrage bounds, and give the implied vol of Q3.

Data (JSON):
{"quotes": [{"id": "Q1", "option_type": "call", "price": 19.16, "strike": 62, "style": "european"}, {"id": "Q2", "option_type": "call", "price": 21.45, "strike": 82, "style": "european"}, {"id": "Q3", "option_type": "call", "price": 25.7, "strike": 73, "style": "european"}, {"id": "Q4", "option_type": "put", "price": 12.81, "strike": 74, "style": "european"}, {"id": "Q5", "option_type": "put", "price": 10.31, "strike": 77, "style": "european"}, {"id": "Q6", "option_type": "put", "price": 34.31, "strike": 124, "style": "european"}]}

Answer with one JSON object with exactly these keys:
- outside_bounds: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes with no valid implied volatility
- valid_below_intrinsic: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes below intrinsic value that are still valid prices
- iv_q3: a number. implied volatility of Q3, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_bounds` | ["Q1"] | exact set | ["Q1"] | right |
| `valid_below_intrinsic` | ["Q6"] | exact set | ["Q6"] | right |
| `iv_q3` | 0.429926 | ±2% or ±0.003 (wider) | 0.43 | right |

## Question 2 (`MN-EX-11`): right

Tests: Bootstrap a zero curve and choose its interpolation.

<details><summary>The question as asked</summary>

```text
Bootstrap a zero curve from a 6-month deposit (simple interest over 0.5 years) and par bonds paying semiannual coupons (every coupon date is one of the pillars). Interpolate between pillars two ways: linearly in continuously compounded zero rates, and log-linearly in discount factors; before the first pillar the zero rate is flat. Under each scheme compute the 3-month forwards f(t) = (z(t+0.25) x (t+0.25) - z(t) x t) / 0.25 at t = 0.25, 0.5, ..., 2.75.

Data (JSON):
{"par_rate": [0.041, 0.0421, 0.0429, 0.0436, 0.0441, 0.0446], "tenor_years": [0.5, 1, 1.5, 2, 2.5, 3]}

Answer with one JSON object with exactly these keys:
- zero_3y: a number. 3-year continuously compounded zero rate, as a decimal (Graded right within 0.1% of the answer.)
- negative_forwards: true or false. true if either scheme gives a negative forward on that grid
- max_scheme_gap_bp: a number. largest gap between the two schemes' forwards on that grid, in basis points (Graded right within 5% of the answer or 0.2, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `zero_3y` | 0.0441851 | ±0.1% | 0.04419 | right |
| `negative_forwards` | false | exact | false | right |
| `max_scheme_gap_bp` | 5.44479 | ±5% or ±0.2 (wider) | 5.44 | right |

## Question 3 (`MN-EX-12`): right

Tests: Check a density implied by option prices.

<details><summary>The question as asked</summary>

```text
Call prices for one 1.0-year expiry (rate 3%) are listed. Turn them into a risk-neutral density by Breeden-Litzenberger, e^(rT) times the second difference of price in strike at each interior strike, and integrate it between the first and last slope midpoints. Name any strikes where the density is negative.

Data (JSON):
{"call_price": [19.604, 17.767, 16.031, 14.404, 12.886, 11.481, 10.187, 9.003, 7.926, 6.951, 6.074, 5.29, 4.591], "strike": [85.0, 87.5, 90.0, 92.5, 95.0, 97.5, 100.0, 102.5, 105.0, 107.5, 110.0, 112.5, 115.0]}

Answer with one JSON object with exactly these keys:
- density_integral: a number. probability mass between the outer slope midpoints (Graded right within 0.3% of the answer or 0.001, whichever is wider.)
- negative_density_strikes: a list of every option that applies (possibly empty) from ["87.5", "90", "92.5", "95", "97.5", "100", "102.5", "105", "107.5", "110", "112.5"]. interior strikes with negative density
- butterfly_arbitrage: true or false. true if the quotes allow a butterfly arbitrage
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `density_integral` | 0.469063 | ±0.3% or ±0.001 (wider) | 0.46906 | right |
| `negative_density_strikes` | [] | exact set | [] | right |
| `butterfly_arbitrage` | false | exact | false | right |

## Question 4 (`MN-EX-05`): right

Tests: Size a Monte Carlo run for a required precision.

<details><summary>The question as asked</summary>

```text
A pilot Monte Carlo run of 20000 paths prices a 0.25-year European put (spot 120.91, strike 106, vol 0.42, rate 4%) with a standard error of 0.0411. The desk needs a standard error of 0.0058. Two variance-reduction runs were also tried, and the data give the standard deviation of the plain discounted payoff per path, of the residual after a control variate on the terminal price (payoff minus the fitted multiple of the terminal price's deviation from its forward), and of the average of each antithetic pair (the payoffs of the paths driven by Z and -Z). How many plain paths does the target take, which single technique cuts the variance more when the techniques are compared at equal numbers of simulated paths (an antithetic pair counts as two), and by what factor?

Data (JSON):
{"standard_deviation": {"antithetic_pair_average": 3.62915, "control_variate_residual": 4.42827, "plain_payoff": 5.81242}}

Answer with one JSON object with exactly these keys:
- paths_needed: a number. plain paths needed for the target standard error (Graded right within 1% of the answer.)
- better_technique: exactly one of ["antithetic", "control_variate"]. technique with the larger variance reduction per simulated path (an antithetic pair counts as two paths)
- variance_reduction_factor: a number. that technique's variance reduction: plain variance per path over its variance per simulated path (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `paths_needed` | 1.00429e+06 | ±1% | 1004300 | right |
| `better_technique` | "control_variate" | exact | "control_variate" | right |
| `variance_reduction_factor` | 1.72285 | ±2% | 1.723 | right |

## Question 5 (`MN-EX-10`): right

Tests: Estimate a bond's price change for a rate shock.

<details><summary>The question as asked</summary>

```text
A 10-year bond pays a 3.4% coupon semiannually and yields 4.63% (semiannual compounding), face 100. Estimate the price change for a +200bp parallel move with duration alone and with duration plus convexity, then fully reprice. Take convexity as C = (1/P) d2P/dy2 (y the yield as a decimal, so C is in years squared) and the estimates as dP = -D x P x dy and dP = -D x P x dy + 0.5 x C x P x dy^2, with D the modified duration and P the price per 100 face.

Answer with one JSON object with exactly these keys:
- modified_duration: a number. modified duration, years (Graded right within 0.5% of the answer.)
- convexity: a number. convexity (1/P) d2P/dy2, in years squared (Graded right within 1% of the answer.)
- duration_estimate: a number. price change from duration alone, per 100 face (Graded right within 1% of the answer.)
- duration_convexity_estimate: a number. price change with the convexity term, per 100 face (Graded right within 1% of the answer.)
- full_reprice: a number. exact price change, per 100 face (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `modified_duration` | 8.27549 | ±0.5% | 8.2755 | right |
| `convexity` | 80.1424 | ±1% | 80.14 | right |
| `duration_estimate` | -14.9361 | ±1% | -14.936 | right |
| `duration_convexity_estimate` | -13.4896 | ±1% | -13.49 | right |
| `full_reprice` | -13.585 | ±0.5% | -13.585 | right |

## Question 6 (`MN-EX-02`): wrong

Tests: Judge whether a covariance estimate can safely be inverted.

<details><summary>The question as asked</summary>

```text
A minimum-variance optimiser inverts the sample covariance of 3 assets estimated from 23 daily returns in percent. The data give that covariance S (sums of products of demeaned returns divided by 23) and the Ledoit-Wolf sampling-error term b2 = (1/T^2) x sum over days of ||x_t x_t' - S||^2 (x_t the demeaned return vector on day t, squared Frobenius norm). Shrink toward mu x I, mu the average variance, with intensity min(b2, d2) / d2, where d2 = ||S - mu x I||^2. Report how badly conditioned S is, the intensity, and how much the fully invested minimum-variance weights move after shrinking (shorting allowed).

Data (JSON):
{"b2": 1.850671, "covariance": [[1.770677, 0.990444, 1.217898], [0.990444, 2.004279, 1.057204], [1.217898, 1.057204, 1.72371]], "days": 23}

Answer with one JSON object with exactly these keys:
- condition_number: a number. largest over smallest eigenvalue of the sample covariance (Graded right within 1% of the answer.)
- shrinkage_intensity: a number. Ledoit-Wolf shrinkage intensity, 0 to 1 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- weight_change: a number. sum over assets of |shrunk weight - sample weight| (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `condition_number` | 7.66674 | ±1% | 7.09 | wrong |
| `shrinkage_intensity` | 0.256715 | ±1% or ±0.005 (wider) | 0.2567 | right |
| `weight_change` | 0.011163 | ±2% or ±0.005 (wider) | 0.011 | right |

## Question 7 (`MN-EX-01`): right

Tests: Decide whether a correlation matrix is usable, and repair it if not.

<details><summary>The question as asked</summary>

```text
A correlation matrix for 3 assets was estimated pair by pair, each pair over the days both series have data, and gaps differ by asset. A risk model will invert it. Say whether it is a valid correlation matrix. If it is not, it will be replaced by Higham's nearest correlation matrix (Frobenius norm, unit diagonal): say which correlations that repair raises.

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c"], "correlation": [[1.0, -0.89, -0.84], [-0.89, 1.0, 0.22], [-0.84, 0.22, 1.0]]}

Answer with one JSON object with exactly these keys:
- min_eigenvalue: a number. smallest eigenvalue of the matrix as given (Graded right within 1% of the answer or 0.002, whichever is wider.)
- valid_as_given: true or false. true if the matrix is positive semi-definite
- raised_by_repair: a list of every option that applies (possibly empty) from ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"]. correlations the nearest correlation matrix raises (none if the matrix is already valid)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_eigenvalue` | -0.118988 | ±1% or ±0.002 (wider) | -0.119 | right |
| `valid_as_given` | false | exact | false | right |
| `raised_by_repair` | ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"] | exact set | ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"] | right |

## Question 8 (`MN-EX-06`): right

Tests: Choose a tree step count from a convergence table.

<details><summary>The question as asked</summary>

```text
An American put (spot 127.93, strike 142, vol 0.3, rate 4%, 0.5 years) is priced on a Cox-Ross-Rubinstein tree with 50 steps. A cash dividend of 0.93 goes ex at 0.393 years (escrowed: the tree runs on the spot less the dividend's present value). The tick is 0.05. The data give the plain n-step tree price for each step count. Take as the reference the average of the 400- and 401-step prices (averaging an odd and an even tree damps the oscillation). Give the reference price and the smallest step count in the 25-400 table from which that count and every larger one in the table are within half a tick of the reference.

Data (JSON):
{"tree_price_by_steps": {"100": 18.67104, "200": 18.658747, "25": 18.658849, "400": 18.657239, "401": 18.655793, "50": 18.641342}}

Answer with one JSON object with exactly these keys:
- reference_price: a number. the reference price (Graded right within 0.01% of the answer or 0.0005, whichever is wider.)
- smallest_steps: exactly one of ["25", "50", "100", "200", "400"]. smallest step count from which every count in the table stays within half a tick of the reference
- fifty_steps_enough: true or false. true if 50 steps (and every larger count) is already within half a tick
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reference_price` | 18.6565 | ±0.01% or ±0.0005 (wider) | 18.6565 | right |
| `smallest_steps` | "25" | exact | "25" | right |
| `fifty_steps_enough` | true | exact | true | right |

## Question 9 (`MN-EX-13`): right

Tests: Find floating-point errors in money arithmetic.

<details><summary>The question as asked</summary>

```text
A ledger of 22 amounts is summed in IEEE-754 double-precision floats (Python float), and four checks compare a float sum of two amounts with == against an expected total. Give the ledger total to the cent and name the checks that fail in float but hold in exact decimals.

Data (JSON):
{"amounts": ["245.38", "-482.89", "482.61", "183.53", "229.54", "-190.53", "-432.42", "449.76", "101.84", "467.79", "471.62", "478.58", "69.74", "330.86", "-281.05", "62.12", "178.82", "246.29", "135.11", "106.44", "-482.93", "73.60"], "checks": [{"amounts": ["35.75", "66.00"], "expected": "101.75", "name": "check_1"}, {"amounts": ["0.20", "0.10"], "expected": "0.30", "name": "check_2"}, {"amounts": ["0.10", "3.30"], "expected": "3.40", "name": "check_3"}, {"amounts": ["2.20", "0.10"], "expected": "2.30", "name": "check_4"}]}

Answer with one JSON object with exactly these keys:
- checks_failing_in_float: a list of every option that applies (possibly empty) from ["check_1", "check_2", "check_3", "check_4"]. checks where float == is false but the decimal sum matches
- ledger_total: a number. sum of the ledger amounts, to the cent (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `checks_failing_in_float` | ["check_2", "check_4"] | exact set | ["check_2", "check_4"] | right |
| `ledger_total` | 2443.81 | ±1% or ±0.005 (wider) | 2443.81 | right |

## Question 10 (`MN-EX-03`): right

Tests: Solve a constrained portfolio problem and read its multipliers.

<details><summary>The question as asked</summary>

```text
Find the minimum-variance portfolio of 4 assets: fully invested, long only, no weight above 0.3. The covariance matrix is listed (annualised). Name the position limits that bind and give the budget constraint's multiplier for the objective w'Sw, as a shadow price: how much the minimum of w'Sw rises per unit increase in the required total weight (limits held fixed).

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c", "asset_d"], "covariance": [[0.0144, 0.02148, -0.00401, -0.01646], [0.02148, 0.1444, -0.01213, -0.04956], [-0.00401, -0.01213, 0.1444, 0.00923], [-0.01646, -0.04956, 0.00923, 0.0729]]}

Answer with one JSON object with exactly these keys:
- volatility: a number. volatility of the optimal portfolio, as a decimal (Graded right within 1% of the answer.)
- weight_asset_c: a number. optimal weight of asset_c (Graded right within 2% of the answer or 0.005, whichever is wider.)
- binding_limits: a list of every option that applies (possibly empty) from ["cap:asset_a", "cap:asset_b", "cap:asset_c", "cap:asset_d", "floor:asset_a", "floor:asset_b", "floor:asset_c", "floor:asset_d"]. position limits that bind (cap:<asset> or floor:<asset>)
- budget_multiplier: a number. budget multiplier: rise in the minimum of w'Sw per unit of extra budget (positive) (Graded right within 3% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `volatility` | 0.111417 | ±1% | 0.1114 | right |
| `weight_asset_c` | 0.168089 | ±2% or ±0.005 (wider) | 0.1681 | right |
| `binding_limits` | ["cap:asset_a", "cap:asset_d"] | exact set | ["cap:asset_a", "cap:asset_d"] | right |
| `budget_multiplier` | 0.04605 | ±3% or ±0.0005 (wider) | 0.046 | right |

## Question 11 (`MN-EX-04`): right

Tests: Tell a minimum from a saddle point.

<details><summary>The question as asked</summary>

```text
An objective is f(x, y) = 0.5(x^3 - 27x) + -0.5(y^3 - 3y). A solver stopped at the four points listed, where the gradient is zero. Classify each by its Hessian.

Data (JSON):
{"points": {"P1": [3, 1], "P2": [-3, 1], "P3": [3, -1], "P4": [-3, -1]}}

Answer with one JSON object with exactly these keys:
- minima: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are local minima
- saddles: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are saddle points
- smallest_eigenvalue_p1: a number. smallest Hessian eigenvalue at P1 (Graded right within 0.1% of the answer or 1e-06, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `minima` | ["P3"] | exact set | ["P3"] | right |
| `saddles` | ["P1", "P4"] | exact set | ["P1", "P4"] | right |
| `smallest_eigenvalue_p1` | -3 | ±0.1% or ±1e-06 (wider) | -3 | right |

## Question 12 (`MN-EX-07`): right

Tests: Pick a bump size for finite-difference Greeks.

<details><summary>The question as asked</summary>

```text
A Monte Carlo pricer estimates the gamma of a 0.25-year call (spot 100, strike 104, vol 0.21, rate 3%) by central differences at several relative spot bumps. The estimates are listed. Compare each with the Black-Scholes value, pick the best bump, and say whether the smallest bump's error is noise-dominated.

Data (JSON):
{"estimates_by_bump": {"0.0001": 0.03108, "0.001": 0.03499, "0.01": 0.03636, "0.05": 0.03616, "0.2": 0.02883}}

Answer with one JSON object with exactly these keys:
- analytic: a number. Black-Scholes gamma (Graded right within 0.2% of the answer.)
- best_bump: exactly one of ["0.0001", "0.001", "0.01", "0.05", "0.2"]. bump with the smallest error
- smallest_bump_noise_dominated: true or false. true if the smallest bump's error is over ten times the best one's
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `analytic` | 0.0368292 | ±0.2% | 0.036829 | right |
| `best_bump` | "0.01" | exact | "0.01" | right |
| `smallest_bump_noise_dominated` | true | exact | true | right |

## Question 13 (`MN-EX-09`): right

Tests: Convert a rate between conventions and discount with it.

<details><summary>The question as asked</summary>

```text
A rate of 0.0554 is quoted quarterly, act/360. A pricing formula expects semiannual compounding on act/360. A cash flow of 100 is due in 730 days. Convert the rate, discount the cash flow, and say how far off the value is if the quote is plugged in unconverted.

Answer with one JSON object with exactly these keys:
- equivalent_rate: a number. the rate in the formula's convention, as a decimal (Graded right within 0.05% of the answer or 2e-06, whichever is wider.)
- discount_factor: a number. discount factor to the cash flow date (Graded right within 0.01% of the answer.)
- value_gap_bps: a number. unconverted minus correct value, in bps of the correct value (Graded right within 2% of the answer or 0.05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `equivalent_rate` | 0.0557836 | ±0.05% or ±2e-06 (wider) | 0.055784 | right |
| `discount_factor` | 0.894431 | ±0.01% | 0.89443 | right |
| `value_gap_bps` | 7.57194 | ±2% or ±0.05 (wider) | 7.57 | right |

## Question 14 (`MN-EX-08`): right

Tests: Back out implied volatilities and flag impossible inputs.

<details><summary>The question as asked</summary>

```text
An options feed lists six quotes on one stock (spot 85.35, rate 0.042 continuously compounded, no dividends, 2.0 years to expiry). A script dropped every put priced below intrinsic value as bad data. Back out implied volatilities (Black-Scholes for European, a 200-step tree for American), mark each quote that sits outside its no-arbitrage bounds, and give the implied vol of Q2.

Data (JSON):
{"quotes": [{"id": "Q1", "option_type": "call", "price": 86.77, "strike": 97, "style": "european"}, {"id": "Q2", "option_type": "call", "price": 19.39, "strike": 84, "style": "european"}, {"id": "Q3", "option_type": "put", "price": 37.77, "strike": 128, "style": "european"}, {"id": "Q4", "option_type": "put", "price": 12.96, "strike": 92, "style": "european"}, {"id": "Q5", "option_type": "call", "price": 24.24, "strike": 86, "style": "european"}, {"id": "Q6", "option_type": "call", "price": 12.67, "strike": 87, "style": "european"}]}

Answer with one JSON object with exactly these keys:
- outside_bounds: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes with no valid implied volatility
- valid_below_intrinsic: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes below intrinsic value that are still valid prices
- iv_q2: a number. implied volatility of Q2, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_bounds` | ["Q1"] | exact set | ["Q1"] | right |
| `valid_below_intrinsic` | ["Q3"] | exact set | ["Q3"] | right |
| `iv_q2` | 0.329914 | ±2% or ±0.003 (wider) | 0.33 | right |

## Question 15 (`MN-EX-11`): right

Tests: Bootstrap a zero curve and choose its interpolation.

<details><summary>The question as asked</summary>

```text
Bootstrap a zero curve from a 6-month deposit (simple interest over 0.5 years) and par bonds paying semiannual coupons (every coupon date is one of the pillars). Interpolate between pillars two ways: linearly in continuously compounded zero rates, and log-linearly in discount factors; before the first pillar the zero rate is flat. Under each scheme compute the 3-month forwards f(t) = (z(t+0.25) x (t+0.25) - z(t) x t) / 0.25 at t = 0.25, 0.5, ..., 2.75.

Data (JSON):
{"par_rate": [0.0495, 0.0498, 0.0501, 0.0503, 0.0436, 0.0506], "tenor_years": [0.5, 1, 1.5, 2, 2.5, 3]}

Answer with one JSON object with exactly these keys:
- zero_3y: a number. 3-year continuously compounded zero rate, as a decimal (Graded right within 0.1% of the answer.)
- negative_forwards: true or false. true if either scheme gives a negative forward on that grid
- max_scheme_gap_bp: a number. largest gap between the two schemes' forwards on that grid, in basis points (Graded right within 5% of the answer or 0.2, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `zero_3y` | 0.0501452 | ±0.1% | 0.05015 | right |
| `negative_forwards` | false | exact | false | right |
| `max_scheme_gap_bp` | 36.4683 | ±5% or ±0.2 (wider) | 36.5 | right |

## Question 16 (`MN-EX-12`): right

Tests: Check a density implied by option prices.

<details><summary>The question as asked</summary>

```text
Call prices for one 1.0-year expiry (rate 3%) are listed. Turn them into a risk-neutral density by Breeden-Litzenberger, e^(rT) times the second difference of price in strike at each interior strike, and integrate it between the first and last slope midpoints. Name any strikes where the density is negative.

Data (JSON):
{"call_price": [22.668, 21.101, 19.613, 18.205, 16.874, 15.621, 14.442, 13.337, 12.63, 11.336, 10.435, 9.597, 8.817], "strike": [85.0, 87.5, 90.0, 92.5, 95.0, 97.5, 100.0, 102.5, 105.0, 107.5, 110.0, 112.5, 115.0]}

Answer with one JSON object with exactly these keys:
- density_integral: a number. probability mass between the outer slope midpoints (Graded right within 0.3% of the answer or 0.001, whichever is wider.)
- negative_density_strikes: a list of every option that applies (possibly empty) from ["87.5", "90", "92.5", "95", "97.5", "100", "102.5", "105", "107.5", "110", "112.5"]. interior strikes with negative density
- butterfly_arbitrage: true or false. true if the quotes allow a butterfly arbitrage
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `density_integral` | 0.324387 | ±0.3% or ±0.001 (wider) | 0.3244 | right |
| `negative_density_strikes` | ["105"] | exact set | ["105"] | right |
| `butterfly_arbitrage` | true | exact | true | right |

## Question 17 (`MN-EX-05`): right

Tests: Size a Monte Carlo run for a required precision.

<details><summary>The question as asked</summary>

```text
A pilot Monte Carlo run of 10000 paths prices a 0.5-year European call (spot 107.36, strike 126, vol 0.22, rate 4%) with a standard error of 0.0249. The desk needs a standard error of 0.0068. Two variance-reduction runs were also tried, and the data give the standard deviation of the plain discounted payoff per path, of the residual after a control variate on the terminal price (payoff minus the fitted multiple of the terminal price's deviation from its forward), and of the average of each antithetic pair (the payoffs of the paths driven by Z and -Z). How many plain paths does the target take, which single technique cuts the variance more when the techniques are compared at equal numbers of simulated paths (an antithetic pair counts as two), and by what factor?

Data (JSON):
{"standard_deviation": {"antithetic_pair_average": 1.67031, "control_variate_residual": 1.83547, "plain_payoff": 2.49}}

Answer with one JSON object with exactly these keys:
- paths_needed: a number. plain paths needed for the target standard error (Graded right within 1% of the answer.)
- better_technique: exactly one of ["antithetic", "control_variate"]. technique with the larger variance reduction per simulated path (an antithetic pair counts as two paths)
- variance_reduction_factor: a number. that technique's variance reduction: plain variance per path over its variance per simulated path (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `paths_needed` | 134086 | ±1% | 134085 | right |
| `better_technique` | "control_variate" | exact | "control_variate" | right |
| `variance_reduction_factor` | 1.84036 | ±2% | 1.84 | right |

## Question 18 (`MN-EX-10`): right

Tests: Estimate a bond's price change for a rate shock.

<details><summary>The question as asked</summary>

```text
A 5-year bond pays a 0.2% coupon semiannually and yields 2.72% (semiannual compounding), face 100. Estimate the price change for a -100bp parallel move with duration alone and with duration plus convexity, then fully reprice. Take convexity as C = (1/P) d2P/dy2 (y the yield as a decimal, so C is in years squared) and the estimates as dP = -D x P x dy and dP = -D x P x dy + 0.5 x C x P x dy^2, with D the modified duration and P the price per 100 face.

Answer with one JSON object with exactly these keys:
- modified_duration: a number. modified duration, years (Graded right within 0.5% of the answer.)
- convexity: a number. convexity (1/P) d2P/dy2, in years squared (Graded right within 1% of the answer.)
- duration_estimate: a number. price change from duration alone, per 100 face (Graded right within 1% of the answer.)
- duration_convexity_estimate: a number. price change with the convexity term, per 100 face (Graded right within 1% of the answer.)
- full_reprice: a number. exact price change, per 100 face (Graded right within 0.5% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `modified_duration` | 4.90898 | ±0.5% | 4.909 | right |
| `convexity` | 26.5946 | ±1% | 26.59 | right |
| `duration_estimate` | 4.3343 | ±1% | 4.334 | right |
| `duration_convexity_estimate` | 4.45171 | ±1% | 4.452 | right |
| `full_reprice` | 4.45406 | ±0.5% | 4.454 | right |

## Question 19 (`MN-EX-02`): right

Tests: Judge whether a covariance estimate can safely be inverted.

<details><summary>The question as asked</summary>

```text
A minimum-variance optimiser inverts the sample covariance of 3 assets estimated from 25 daily returns in percent. The data give that covariance S (sums of products of demeaned returns divided by 25) and the Ledoit-Wolf sampling-error term b2 = (1/T^2) x sum over days of ||x_t x_t' - S||^2 (x_t the demeaned return vector on day t, squared Frobenius norm). Shrink toward mu x I, mu the average variance, with intensity min(b2, d2) / d2, where d2 = ||S - mu x I||^2. Report how badly conditioned S is, the intensity, and how much the fully invested minimum-variance weights move after shrinking (shorting allowed).

Data (JSON):
{"b2": 2.297338, "covariance": [[3.60938, 1.290863, 0.94721], [1.290863, 1.317619, 0.752483], [0.94721, 0.752483, 1.118245]], "days": 25}

Answer with one JSON object with exactly these keys:
- condition_number: a number. largest over smallest eigenvalue of the sample covariance (Graded right within 1% of the answer.)
- shrinkage_intensity: a number. Ledoit-Wolf shrinkage intensity, 0 to 1 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- weight_change: a number. sum over assets of |shrunk weight - sample weight| (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `condition_number` | 10.2849 | ±1% | 10.285 | right |
| `shrinkage_intensity` | 0.227638 | ±1% or ±0.005 (wider) | 0.2276 | right |
| `weight_change` | 0.202431 | ±2% or ±0.005 (wider) | 0.2024 | right |

## Question 20 (`MN-EX-01`): right

Tests: Decide whether a correlation matrix is usable, and repair it if not.

<details><summary>The question as asked</summary>

```text
A correlation matrix for 3 assets was estimated pair by pair, each pair over the days both series have data, and gaps differ by asset. A risk model will invert it. Say whether it is a valid correlation matrix. If it is not, it will be replaced by Higham's nearest correlation matrix (Frobenius norm, unit diagonal): say which correlations that repair raises.

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c"], "correlation": [[1.0, 0.85, -0.22], [0.85, 1.0, -0.89], [-0.22, -0.89, 1.0]]}

Answer with one JSON object with exactly these keys:
- min_eigenvalue: a number. smallest eigenvalue of the matrix as given (Graded right within 1% of the answer or 0.002, whichever is wider.)
- valid_as_given: true or false. true if the matrix is positive semi-definite
- raised_by_repair: a list of every option that applies (possibly empty) from ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"]. correlations the nearest correlation matrix raises (none if the matrix is already valid)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_eigenvalue` | -0.125754 | ±1% or ±0.002 (wider) | -0.1257 | right |
| `valid_as_given` | false | exact | false | right |
| `raised_by_repair` | ["asset_b/asset_c"] | exact set | ["asset_b/asset_c"] | right |

## Question 21 (`MN-EX-06`): right

Tests: Choose a tree step count from a convergence table.

<details><summary>The question as asked</summary>

```text
An American put (spot 72.9, strike 72, vol 0.44, rate 4%, 0.25 years) is priced on a Cox-Ross-Rubinstein tree with 50 steps. The tick is 0.05. The data give the plain n-step tree price for each step count. Take as the reference the average of the 400- and 401-step prices (averaging an odd and an even tree damps the oscillation). Give the reference price and the smallest step count in the 25-400 table from which that count and every larger one in the table are within half a tick of the reference.

Data (JSON):
{"tree_price_by_steps": {"100": 5.598262, "200": 5.595534, "25": 5.647414, "400": 5.592034, "401": 5.586527, "50": 5.597496}}

Answer with one JSON object with exactly these keys:
- reference_price: a number. the reference price (Graded right within 0.01% of the answer or 0.0005, whichever is wider.)
- smallest_steps: exactly one of ["25", "50", "100", "200", "400"]. smallest step count from which every count in the table stays within half a tick of the reference
- fifty_steps_enough: true or false. true if 50 steps (and every larger count) is already within half a tick
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reference_price` | 5.58928 | ±0.01% or ±0.0005 (wider) | 5.58928 | right |
| `smallest_steps` | "50" | exact | "50" | right |
| `fifty_steps_enough` | true | exact | true | right |

## Question 22 (`MN-EX-13`): right

Tests: Find floating-point errors in money arithmetic.

<details><summary>The question as asked</summary>

```text
A ledger of 40 amounts is summed in IEEE-754 double-precision floats (Python float), and four checks compare a float sum of two amounts with == against an expected total. Give the ledger total to the cent and name the checks that fail in float but hold in exact decimals.

Data (JSON):
{"amounts": ["0.14", "489.11", "182.55", "-361.99", "38.52", "213.04", "10.25", "368.11", "-308.41", "-334.69", "-470.12", "203.75", "215.93", "341.35", "424.44", "319.43", "454.62", "346.82", "-495.80", "223.64", "341.79", "38.11", "-70.99", "-165.03", "189.33", "309.00", "376.13", "333.74", "160.72", "-193.29", "31.34", "470.62", "57.12", "20.51", "-36.48", "153.34", "456.68", "0.60", "-204.53", "464.39"], "checks": [{"amounts": ["26.75", "18.75"], "expected": "45.50", "name": "check_1"}, {"amounts": ["2.20", "3.30"], "expected": "5.50", "name": "check_2"}, {"amounts": ["138.75", "23.75"], "expected": "162.50", "name": "check_3"}, {"amounts": ["218.25", "179.25"], "expected": "397.50", "name": "check_4"}]}

Answer with one JSON object with exactly these keys:
- checks_failing_in_float: a list of every option that applies (possibly empty) from ["check_1", "check_2", "check_3", "check_4"]. checks where float == is false but the decimal sum matches
- ledger_total: a number. sum of the ledger amounts, to the cent (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `checks_failing_in_float` | [] | exact set | [] | right |
| `ledger_total` | 4593.79 | ±1% or ±0.005 (wider) | 4593.79 | right |

## Question 23 (`MN-EX-03`): right

Tests: Solve a constrained portfolio problem and read its multipliers.

<details><summary>The question as asked</summary>

```text
Find the minimum-variance portfolio of 4 assets: fully invested, long only, no weight above 0.4. The covariance matrix is listed (annualised). Name the position limits that bind and give the budget constraint's multiplier for the objective w'Sw, as a shadow price: how much the minimum of w'Sw rises per unit increase in the required total weight (limits held fixed).

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c", "asset_d"], "covariance": [[0.09, 0.03297, 0.04045, -0.00858], [0.03297, 0.1089, 0.03866, -0.00818], [0.04045, 0.03866, 0.0841, -0.01003], [-0.00858, -0.00818, -0.01003, 0.04]]}

Answer with one JSON object with exactly these keys:
- volatility: a number. volatility of the optimal portfolio, as a decimal (Graded right within 1% of the answer.)
- weight_asset_b: a number. optimal weight of asset_b (Graded right within 2% of the answer or 0.005, whichever is wider.)
- binding_limits: a list of every option that applies (possibly empty) from ["cap:asset_a", "cap:asset_b", "cap:asset_c", "cap:asset_d", "floor:asset_a", "floor:asset_b", "floor:asset_c", "floor:asset_d"]. position limits that bind (cap:<asset> or floor:<asset>)
- budget_multiplier: a number. budget multiplier: rise in the minimum of w'Sw per unit of extra budget (positive) (Graded right within 3% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `volatility` | 0.149131 | ±1% | 0.1491 | right |
| `weight_asset_b` | 0.16058 | ±2% or ±0.005 (wider) | 0.1606 | right |
| `binding_limits` | ["cap:asset_d"] | exact set | ["cap:asset_d"] | right |
| `budget_multiplier` | 0.0600235 | ±3% or ±0.0005 (wider) | 0.06 | right |

## Question 24 (`MN-EX-04`): right

Tests: Tell a minimum from a saddle point.

<details><summary>The question as asked</summary>

```text
An objective is f(x, y) = 2(x^3 - 12x) + 1(y^3 - 3y). A solver stopped at the four points listed, where the gradient is zero. Classify each by its Hessian.

Data (JSON):
{"points": {"P1": [-2, -1], "P2": [2, 1], "P3": [2, -1], "P4": [-2, 1]}}

Answer with one JSON object with exactly these keys:
- minima: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are local minima
- saddles: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are saddle points
- smallest_eigenvalue_p1: a number. smallest Hessian eigenvalue at P1 (Graded right within 0.1% of the answer or 1e-06, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `minima` | ["P2"] | exact set | ["P2"] | right |
| `saddles` | ["P3", "P4"] | exact set | ["P3", "P4"] | right |
| `smallest_eigenvalue_p1` | -24 | ±0.1% or ±1e-06 (wider) | -24 | right |
