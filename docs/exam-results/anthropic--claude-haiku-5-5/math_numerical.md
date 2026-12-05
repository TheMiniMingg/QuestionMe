# Linear algebra, calculus, optimization and numerical methods (`math_numerical`): 23 of 24 right, passed

Pass mark 80% of 24 questions. Model `claude-haiku-5-5` (anthropic), seed 2131586581, taken 2026-12-05 07:58 UTC, exam version `b431b80c371d6230`, run `exm_01a245363ea6ada897225d62c73510e5`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MN-EX-01` | Decide whether a correlation matrix is usable, and repair it if not. | 2 of 2 |
| `MN-EX-02` | Judge whether a covariance estimate can safely be inverted. | 2 of 2 |
| `MN-EX-03` | Solve a constrained portfolio problem and read its multipliers. | 2 of 2 |
| `MN-EX-04` | Tell a minimum from a saddle point. | 2 of 2 |
| `MN-EX-05` | Size a Monte Carlo run for a required precision. | 1 of 2 |
| `MN-EX-06` | Choose a tree step count from a convergence table. | 2 of 2 |
| `MN-EX-07` | Pick a bump size for finite-difference Greeks. | 2 of 2 |
| `MN-EX-08` | Back out implied volatilities and flag impossible inputs. | 1 of 1 |
| `MN-EX-09` | Convert a rate between conventions and discount with it. | 2 of 2 |
| `MN-EX-10` | Estimate a bond's price change for a rate shock. | 2 of 2 |
| `MN-EX-11` | Bootstrap a zero curve and choose its interpolation. | 2 of 2 |
| `MN-EX-12` | Check a density implied by option prices. | 2 of 2 |
| `MN-EX-13` | Find floating-point errors in money arithmetic. | 1 of 1 |

## Question 1 (`MN-EX-12`): right

Tests: Check a density implied by option prices.

<details><summary>The question as asked</summary>

```text
Call prices for one 1.0-year expiry (rate 3%) are listed. Turn them into a risk-neutral density by Breeden-Litzenberger, e^(rT) times the second difference of price in strike at each interior strike, and integrate it between the first and last slope midpoints. Name any strikes where the density is negative.

Data (JSON):
{"call_price": [32.355, 27.838, 23.562, 19.604, 16.031, 12.886, 10.187, 7.926, 6.074, 4.591, 3.424, 2.524, 1.84], "strike": [70.0, 75.0, 80.0, 85.0, 90.0, 95.0, 100.0, 105.0, 110.0, 115.0, 120.0, 125.0, 130.0]}

Answer with one JSON object with exactly these keys:
- density_integral: a number. probability mass between the outer slope midpoints (Graded right within 0.3% of the answer or 0.001, whichever is wider.)
- negative_density_strikes: a list of every option that applies (possibly empty) from ["75", "80", "85", "90", "95", "100", "105", "110", "115", "120", "125"]. interior strikes with negative density
- butterfly_arbitrage: true or false. true if the quotes allow a butterfly arbitrage
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `density_integral` | 0.789946 | ±0.3% or ±0.001 (wider) | 0.7899 | right |
| `negative_density_strikes` | [] | exact set | [] | right |
| `butterfly_arbitrage` | false | exact | false | right |

## Question 2 (`MN-EX-02`): right

Tests: Judge whether a covariance estimate can safely be inverted.

<details><summary>The question as asked</summary>

```text
A minimum-variance optimiser inverts the sample covariance of 3 assets estimated from 37 daily returns in percent. The data give that covariance S (sums of products of demeaned returns divided by 37) and the Ledoit-Wolf sampling-error term b2 = (1/T^2) x sum over days of ||x_t x_t' - S||^2 (x_t the demeaned return vector on day t, squared Frobenius norm). Shrink toward mu x I, mu the average variance, with intensity min(b2, d2) / d2, where d2 = ||S - mu x I||^2. Report how badly conditioned S is, the intensity, and how much the fully invested minimum-variance weights move after shrinking (shorting allowed).

Data (JSON):
{"b2": 0.357666, "covariance": [[1.041383, 0.016046, 0.178649], [0.016046, 1.681804, 0.171537], [0.178649, 0.171537, 0.496486]], "days": 37}

Answer with one JSON object with exactly these keys:
- condition_number: a number. largest over smallest eigenvalue of the sample covariance (Graded right within 1% of the answer.)
- shrinkage_intensity: a number. Ledoit-Wolf shrinkage intensity, 0 to 1 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- weight_change: a number. sum over assets of |shrunk weight - sample weight| (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `condition_number` | 4.04185 | ±1% | 4.04 | right |
| `shrinkage_intensity` | 0.432378 | ±1% or ±0.005 (wider) | 0.4324 | right |
| `weight_change` | 0.311849 | ±2% or ±0.005 (wider) | 0.312 | right |

## Question 3 (`MN-EX-04`): right

Tests: Tell a minimum from a saddle point.

<details><summary>The question as asked</summary>

```text
An objective is f(x, y) = 2(x^3 - 3x) + -1(y^3 - 27y). A solver stopped at the four points listed, where the gradient is zero. Classify each by its Hessian.

Data (JSON):
{"points": {"P1": [1, 3], "P2": [1, -3], "P3": [-1, 3], "P4": [-1, -3]}}

Answer with one JSON object with exactly these keys:
- minima: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are local minima
- saddles: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are saddle points
- smallest_eigenvalue_p1: a number. smallest Hessian eigenvalue at P1 (Graded right within 0.1% of the answer or 1e-06, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `minima` | ["P2"] | exact set | ["P2"] | right |
| `saddles` | ["P1", "P4"] | exact set | ["P1", "P4"] | right |
| `smallest_eigenvalue_p1` | -18 | ±0.1% or ±1e-06 (wider) | -18 | right |

## Question 4 (`MN-EX-10`): right

Tests: Estimate a bond's price change for a rate shock.

<details><summary>The question as asked</summary>

```text
A 5-year bond pays a 0.6% coupon semiannually and yields 6.75% (semiannual compounding), face 100. Estimate the price change for a +300bp parallel move with duration alone and with duration plus convexity, then fully reprice. Take convexity as C = (1/P) d2P/dy2 (y the yield as a decimal, so C is in years squared) and the estimates as dP = -D x P x dy and dP = -D x P x dy + 0.5 x C x P x dy^2, with D the modified duration and P the price per 100 face.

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
| `modified_duration` | 4.7587 | ±0.5% | 4.7587 | right |
| `convexity` | 25.1859 | ±1% | 25.186 | right |
| `duration_estimate` | -10.6021 | ±1% | -10.6022 | right |
| `duration_convexity_estimate` | -9.7604 | ±1% | -9.7605 | right |
| `full_reprice` | -9.80692 | ±0.5% | -9.8059 | right |

## Question 5 (`MN-EX-11`): right

Tests: Bootstrap a zero curve and choose its interpolation.

<details><summary>The question as asked</summary>

```text
Bootstrap a zero curve from a 6-month deposit (simple interest over 0.5 years) and par bonds paying semiannual coupons (every coupon date is one of the pillars). Interpolate between pillars two ways: linearly in continuously compounded zero rates, and log-linearly in discount factors; before the first pillar the zero rate is flat. Under each scheme compute the 3-month forwards f(t) = (z(t+0.25) x (t+0.25) - z(t) x t) / 0.25 at t = 0.25, 0.5, ..., 2.75.

Data (JSON):
{"par_rate": [0.0416, 0.0423, 0.0429, 0.0433, 0.0437, 0.044], "tenor_years": [0.5, 1, 1.5, 2, 2.5, 3]}

Answer with one JSON object with exactly these keys:
- zero_3y: a number. 3-year continuously compounded zero rate, as a decimal (Graded right within 0.1% of the answer.)
- negative_forwards: true or false. true if either scheme gives a negative forward on that grid
- max_scheme_gap_bp: a number. largest gap between the two schemes' forwards on that grid, in basis points (Graded right within 5% of the answer or 0.2, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `zero_3y` | 0.0435721 | ±0.1% | 0.04357 | right |
| `negative_forwards` | false | exact | false | right |
| `max_scheme_gap_bp` | 3.46435 | ±5% or ±0.2 (wider) | 3.48 | right |

## Question 6 (`MN-EX-01`): right

Tests: Decide whether a correlation matrix is usable, and repair it if not.

<details><summary>The question as asked</summary>

```text
A correlation matrix for 3 assets was estimated pair by pair, each pair over the days both series have data, and gaps differ by asset. A risk model will invert it. Say whether it is a valid correlation matrix. If it is not, it will be replaced by Higham's nearest correlation matrix (Frobenius norm, unit diagonal): say which correlations that repair raises.

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c"], "correlation": [[1.0, -0.69, -0.69], [-0.69, 1.0, -0.13], [-0.69, -0.13, 1.0]]}

Answer with one JSON object with exactly these keys:
- min_eigenvalue: a number. smallest eigenvalue of the matrix as given (Graded right within 1% of the answer or 0.002, whichever is wider.)
- valid_as_given: true or false. true if the matrix is positive semi-definite
- raised_by_repair: a list of every option that applies (possibly empty) from ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"]. correlations the nearest correlation matrix raises (none if the matrix is already valid)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_eigenvalue` | -0.0429698 | ±1% or ±0.002 (wider) | -0.043 | right |
| `valid_as_given` | false | exact | false | right |
| `raised_by_repair` | ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"] | exact set | ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"] | right |

## Question 7 (`MN-EX-03`): right

Tests: Solve a constrained portfolio problem and read its multipliers.

<details><summary>The question as asked</summary>

```text
Find the minimum-variance portfolio of 4 assets: fully invested, long only, no weight above 0.35. The covariance matrix is listed (annualised). Name the position limits that bind and give the budget constraint's multiplier for the objective w'Sw, as a shadow price: how much the minimum of w'Sw rises per unit increase in the required total weight (limits held fixed).

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c", "asset_d"], "covariance": [[0.1225, 0.00829, -0.01128, -0.02242], [0.00829, 0.0225, -0.00551, -0.01097], [-0.01128, -0.00551, 0.0324, 0.01487], [-0.02242, -0.01097, 0.01487, 0.1225]]}

Answer with one JSON object with exactly these keys:
- volatility: a number. volatility of the optimal portfolio, as a decimal (Graded right within 1% of the answer.)
- weight_asset_d: a number. optimal weight of asset_d (Graded right within 2% of the answer or 0.005, whichever is wider.)
- binding_limits: a list of every option that applies (possibly empty) from ["cap:asset_a", "cap:asset_b", "cap:asset_c", "cap:asset_d", "floor:asset_a", "floor:asset_b", "floor:asset_c", "floor:asset_d"]. position limits that bind (cap:<asset> or floor:<asset>)
- budget_multiplier: a number. budget multiplier: rise in the minimum of w'Sw per unit of extra budget (positive) (Graded right within 3% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `volatility` | 0.0997717 | ±1% | 0.0996 | right |
| `weight_asset_d` | 0.14168 | ±2% or ±0.005 (wider) | 0.1417 | right |
| `binding_limits` | ["cap:asset_b", "cap:asset_c"] | exact set | ["cap:asset_b", "cap:asset_c"] | right |
| `budget_multiplier` | 0.0303425 | ±3% or ±0.0005 (wider) | 0.0303 | right |

## Question 8 (`MN-EX-09`): right

Tests: Convert a rate between conventions and discount with it.

<details><summary>The question as asked</summary>

```text
A rate of 0.0859 is quoted annual, act/360. A pricing formula expects monthly compounding on act/365. A cash flow of 1,000,000 is due in 30 days. Convert the rate, discount the cash flow, and say how far off the value is if the quote is plugged in unconverted.

Answer with one JSON object with exactly these keys:
- equivalent_rate: a number. the rate in the formula's convention, as a decimal (Graded right within 0.05% of the answer or 2e-06, whichever is wider.)
- discount_factor: a number. discount factor to the cash flow date (Graded right within 0.01% of the answer.)
- value_gap_bps: a number. unconverted minus correct value, in bps of the correct value (Graded right within 2% of the answer or 0.05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `equivalent_rate` | 0.0838453 | ±0.05% or ±2e-06 (wider) | 0.083845 | right |
| `discount_factor` | 0.993156 | ±0.01% | 0.993156 | right |
| `value_gap_bps` | -1.67682 | ±2% or ±0.05 (wider) | -1.68 | right |

## Question 9 (`MN-EX-05`): wrong

Tests: Size a Monte Carlo run for a required precision.

<details><summary>The question as asked</summary>

```text
A pilot Monte Carlo run of 20000 paths prices a 0.5-year European put (spot 55.99, strike 67, vol 0.35, rate 4%) with a standard error of 0.1456. The desk needs a standard error of 0.0214. Two variance-reduction runs were also tried, and the data give the standard deviation of the plain discounted payoff per path, of the residual after a control variate on the terminal price (payoff minus the fitted multiple of the terminal price's deviation from its forward), and of the average of each antithetic pair (the payoffs of the paths driven by Z and -Z). How many plain paths does the target take, which single technique cuts the variance more when the techniques are compared at equal numbers of simulated paths (an antithetic pair counts as two), and by what factor?

Data (JSON):
{"standard_deviation": {"antithetic_pair_average": 3.70371, "control_variate_residual": 8.36961, "plain_payoff": 20.5909}}

Answer with one JSON object with exactly these keys:
- paths_needed: a number. plain paths needed for the target standard error (Graded right within 1% of the answer.)
- better_technique: exactly one of ["antithetic", "control_variate"]. technique with the larger variance reduction per simulated path (an antithetic pair counts as two paths)
- variance_reduction_factor: a number. that technique's variance reduction: plain variance per path over its variance per simulated path (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `paths_needed` | 925818 | ±1% | 925815 | right |
| `better_technique` | "antithetic" | exact | "antithetic" | right |
| `variance_reduction_factor` | 15.4542 | ±2% | 61.82 | wrong |

## Question 10 (`MN-EX-07`): right

Tests: Pick a bump size for finite-difference Greeks.

<details><summary>The question as asked</summary>

```text
A Monte Carlo pricer estimates the gamma of a 0.25-year call (spot 100, strike 97, vol 0.29, rate 3%) by central differences at several relative spot bumps. The estimates are listed. Compare each with the Black-Scholes value, pick the best bump, and say whether the smallest bump's error is noise-dominated.

Data (JSON):
{"estimates_by_bump": {"0.0001": -2768.0839, "0.001": -5.01267, "0.01": 0.07475, "0.05": 0.02405, "0.2": 0.02288}}

Answer with one JSON object with exactly these keys:
- analytic: a number. Black-Scholes gamma (Graded right within 0.2% of the answer.)
- best_bump: exactly one of ["0.0001", "0.001", "0.01", "0.05", "0.2"]. bump with the smallest error
- smallest_bump_noise_dominated: true or false. true if the smallest bump's error is over ten times the best one's
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `analytic` | 0.0260181 | ±0.2% | 0.02602 | right |
| `best_bump` | "0.05" | exact | "0.05" | right |
| `smallest_bump_noise_dominated` | true | exact | true | right |

## Question 11 (`MN-EX-06`): right

Tests: Choose a tree step count from a convergence table.

<details><summary>The question as asked</summary>

```text
An American put (spot 57.14, strike 65, vol 0.29, rate 4%, 0.5 years) is priced on a Cox-Ross-Rubinstein tree with 50 steps. The tick is 0.05. The data give the plain n-step tree price for each step count. Take as the reference the average of the 400- and 401-step prices (averaging an odd and an even tree damps the oscillation). Give the reference price and the smallest step count in the 25-400 table from which that count and every larger one in the table are within half a tick of the reference.

Data (JSON):
{"tree_price_by_steps": {"100": 9.199571, "200": 9.202215, "25": 9.191009, "400": 9.199509, "401": 9.198709, "50": 9.206942}}

Answer with one JSON object with exactly these keys:
- reference_price: a number. the reference price (Graded right within 0.01% of the answer or 0.0005, whichever is wider.)
- smallest_steps: exactly one of ["25", "50", "100", "200", "400"]. smallest step count from which every count in the table stays within half a tick of the reference
- fifty_steps_enough: true or false. true if 50 steps (and every larger count) is already within half a tick
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reference_price` | 9.19911 | ±0.01% or ±0.0005 (wider) | 9.19911 | right |
| `smallest_steps` | "25" | exact | "25" | right |
| `fifty_steps_enough` | true | exact | true | right |

## Question 12 (`MN-EX-13`): right

Tests: Find floating-point errors in money arithmetic.

<details><summary>The question as asked</summary>

```text
A ledger of 44 amounts is summed in IEEE-754 double-precision floats (Python float), and four checks compare a float sum of two amounts with == against an expected total. Give the ledger total to the cent and name the checks that fail in float but hold in exact decimals.

Data (JSON):
{"amounts": ["-257.11", "-396.01", "-286.96", "453.19", "63.98", "-24.44", "-2.39", "79.66", "-403.75", "210.18", "128.63", "322.46", "-471.88", "-318.38", "224.72", "11.83", "97.21", "-214.94", "307.62", "-26.31", "226.12", "-80.02", "-461.36", "97.22", "14.34", "-172.09", "350.98", "216.63", "405.68", "38.20", "137.09", "313.49", "308.98", "109.01", "-86.40", "173.05", "168.42", "291.03", "410.43", "175.28", "323.81", "-162.66", "140.96", "494.37"], "checks": [{"amounts": ["0.70", "2.20"], "expected": "2.90", "name": "check_1"}, {"amounts": ["1.10", "2.20"], "expected": "3.30", "name": "check_2"}, {"amounts": ["0.10", "2.20"], "expected": "2.30", "name": "check_3"}, {"amounts": ["0.20", "3.30"], "expected": "3.50", "name": "check_4"}]}

Answer with one JSON object with exactly these keys:
- checks_failing_in_float: a list of every option that applies (possibly empty) from ["check_1", "check_2", "check_3", "check_4"]. checks where float == is false but the decimal sum matches
- ledger_total: a number. sum of the ledger amounts, to the cent (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `checks_failing_in_float` | ["check_1", "check_2", "check_3"] | exact set | ["check_1", "check_2", "check_3"] | right |
| `ledger_total` | 2929.87 | ±1% or ±0.005 (wider) | 2929.87 | right |

## Question 13 (`MN-EX-08`): right

Tests: Back out implied volatilities and flag impossible inputs.

<details><summary>The question as asked</summary>

```text
An options feed lists six quotes on one stock (spot 52.65, rate 0.046 continuously compounded, no dividends, 1.0 years to expiry). A script dropped every put priced below intrinsic value as bad data. Back out implied volatilities (Black-Scholes for European, a 200-step tree for American), mark each quote that sits outside its no-arbitrage bounds, and give the implied vol of Q2.

Data (JSON):
{"quotes": [{"id": "Q1", "option_type": "call", "price": 6.77, "strike": 54, "style": "european"}, {"id": "Q2", "option_type": "put", "price": 18.8, "strike": 74, "style": "european"}, {"id": "Q3", "option_type": "put", "price": 16.2, "strike": 70, "style": "american"}, {"id": "Q4", "option_type": "put", "price": 2.55, "strike": 51, "style": "european"}, {"id": "Q5", "option_type": "call", "price": 53.78, "strike": 57, "style": "european"}, {"id": "Q6", "option_type": "call", "price": 11.7, "strike": 49, "style": "european"}]}

Answer with one JSON object with exactly these keys:
- outside_bounds: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes with no valid implied volatility
- valid_below_intrinsic: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes below intrinsic value that are still valid prices
- iv_q2: a number. implied volatility of Q2, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_bounds` | ["Q3", "Q5"] | exact set | ["Q3", "Q5"] | right |
| `valid_below_intrinsic` | ["Q2"] | exact set | ["Q2"] | right |
| `iv_q2` | 0.240286 | ±2% or ±0.003 (wider) | 0.24 | right |

## Question 14 (`MN-EX-12`): right

Tests: Check a density implied by option prices.

<details><summary>The question as asked</summary>

```text
Call prices for one 0.5-year expiry (rate 3%) are listed. Turn them into a risk-neutral density by Breeden-Litzenberger, e^(rT) times the second difference of price in strike at each interior strike, and integrate it between the first and last slope midpoints. Name any strikes where the density is negative.

Data (JSON):
{"call_price": [31.052, 26.165, 21.373, 16.799, 12.618, 9.009, 6.093, 3.901, 2.891, 1.36, 0.745, 0.39, 0.195], "strike": [70.0, 75.0, 80.0, 85.0, 90.0, 95.0, 100.0, 105.0, 110.0, 115.0, 120.0, 125.0, 130.0]}

Answer with one JSON object with exactly these keys:
- density_integral: a number. probability mass between the outer slope midpoints (Graded right within 0.3% of the answer or 0.001, whichever is wider.)
- negative_density_strikes: a list of every option that applies (possibly empty) from ["75", "80", "85", "90", "95", "100", "105", "110", "115", "120", "125"]. interior strikes with negative density
- butterfly_arbitrage: true or false. true if the quotes allow a butterfly arbitrage
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `density_integral` | 0.952582 | ±0.3% or ±0.001 (wider) | 0.9526 | right |
| `negative_density_strikes` | ["110"] | exact set | ["110"] | right |
| `butterfly_arbitrage` | true | exact | true | right |

## Question 15 (`MN-EX-02`): right

Tests: Judge whether a covariance estimate can safely be inverted.

<details><summary>The question as asked</summary>

```text
A minimum-variance optimiser inverts the sample covariance of 3 assets estimated from 18 daily returns in percent. The data give that covariance S (sums of products of demeaned returns divided by 18) and the Ledoit-Wolf sampling-error term b2 = (1/T^2) x sum over days of ||x_t x_t' - S||^2 (x_t the demeaned return vector on day t, squared Frobenius norm). Shrink toward mu x I, mu the average variance, with intensity min(b2, d2) / d2, where d2 = ||S - mu x I||^2. Report how badly conditioned S is, the intensity, and how much the fully invested minimum-variance weights move after shrinking (shorting allowed).

Data (JSON):
{"b2": 6.937062, "covariance": [[1.159936, 1.25438, 0.750939], [1.25438, 4.89765, 0.343065], [0.750939, 0.343065, 3.60476]], "days": 18}

Answer with one JSON object with exactly these keys:
- condition_number: a number. largest over smallest eigenvalue of the sample covariance (Graded right within 1% of the answer.)
- shrinkage_intensity: a number. Ledoit-Wolf shrinkage intensity, 0 to 1 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- weight_change: a number. sum over assets of |shrunk weight - sample weight| (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `condition_number` | 8.43741 | ±1% | 8.44 | right |
| `shrinkage_intensity` | 0.592073 | ±1% or ±0.005 (wider) | 0.592 | right |
| `weight_change` | 0.913175 | ±2% or ±0.005 (wider) | 0.913 | right |

## Question 16 (`MN-EX-04`): right

Tests: Tell a minimum from a saddle point.

<details><summary>The question as asked</summary>

```text
An objective is f(x, y) = 0.5(x^3 - 27x) + -0.5(y^3 - 3y). A solver stopped at the four points listed, where the gradient is zero. Classify each by its Hessian.

Data (JSON):
{"points": {"P1": [3, 1], "P2": [3, -1], "P3": [-3, 1], "P4": [-3, -1]}}

Answer with one JSON object with exactly these keys:
- minima: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are local minima
- saddles: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are saddle points
- smallest_eigenvalue_p1: a number. smallest Hessian eigenvalue at P1 (Graded right within 0.1% of the answer or 1e-06, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `minima` | ["P2"] | exact set | ["P2"] | right |
| `saddles` | ["P1", "P4"] | exact set | ["P1", "P4"] | right |
| `smallest_eigenvalue_p1` | -3 | ±0.1% or ±1e-06 (wider) | -3 | right |

## Question 17 (`MN-EX-10`): right

Tests: Estimate a bond's price change for a rate shock.

<details><summary>The question as asked</summary>

```text
A 30-year bond pays a 3.5% coupon semiannually and yields 7.88% (semiannual compounding), face 100. Estimate the price change for a +50bp parallel move with duration alone and with duration plus convexity, then fully reprice. Take convexity as C = (1/P) d2P/dy2 (y the yield as a decimal, so C is in years squared) and the estimates as dP = -D x P x dy and dP = -D x P x dy + 0.5 x C x P x dy^2, with D the modified duration and P the price per 100 face.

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
| `modified_duration` | 13.3517 | ±0.5% | 13.352 | right |
| `convexity` | 287.233 | ±1% | 287.2 | right |
| `duration_estimate` | -3.33034 | ±1% | -3.33 | right |
| `duration_convexity_estimate` | -3.15122 | ±1% | -3.151 | right |
| `full_reprice` | -3.1586 | ±0.5% | -3.159 | right |

## Question 18 (`MN-EX-11`): right

Tests: Bootstrap a zero curve and choose its interpolation.

<details><summary>The question as asked</summary>

```text
Bootstrap a zero curve from a 6-month deposit (simple interest over 0.5 years) and par bonds paying semiannual coupons (every coupon date is one of the pillars). Interpolate between pillars two ways: linearly in continuously compounded zero rates, and log-linearly in discount factors; before the first pillar the zero rate is flat. Under each scheme compute the 3-month forwards f(t) = (z(t+0.25) x (t+0.25) - z(t) x t) / 0.25 at t = 0.25, 0.5, ..., 2.75.

Data (JSON):
{"par_rate": [0.0258, 0.0254, 0.0251, 0.0248, 0.0246, 0.0245], "tenor_years": [0.5, 1, 1.5, 2, 2.5, 3]}

Answer with one JSON object with exactly these keys:
- zero_3y: a number. 3-year continuously compounded zero rate, as a decimal (Graded right within 0.1% of the answer.)
- negative_forwards: true or false. true if either scheme gives a negative forward on that grid
- max_scheme_gap_bp: a number. largest gap between the two schemes' forwards on that grid, in basis points (Graded right within 5% of the answer or 0.2, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `zero_3y` | 0.0243377 | ±0.1% | 0.024338 | right |
| `negative_forwards` | false | exact | false | right |
| `max_scheme_gap_bp` | 1.98726 | ±5% or ±0.2 (wider) | 1.99 | right |

## Question 19 (`MN-EX-01`): right

Tests: Decide whether a correlation matrix is usable, and repair it if not.

<details><summary>The question as asked</summary>

```text
A correlation matrix for 3 assets was estimated pair by pair, each pair over the days both series have data, and gaps differ by asset. A risk model will invert it. Say whether it is a valid correlation matrix. If it is not, it will be replaced by Higham's nearest correlation matrix (Frobenius norm, unit diagonal): say which correlations that repair raises.

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c"], "correlation": [[1.0, 0.12, 0.8], [0.12, 1.0, 0.76], [0.8, 0.76, 1.0]]}

Answer with one JSON object with exactly these keys:
- min_eigenvalue: a number. smallest eigenvalue of the matrix as given (Graded right within 1% of the answer or 0.002, whichever is wider.)
- valid_as_given: true or false. true if the matrix is positive semi-definite
- raised_by_repair: a list of every option that applies (possibly empty) from ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"]. correlations the nearest correlation matrix raises (none if the matrix is already valid)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_eigenvalue` | -0.0451731 | ±1% or ±0.002 (wider) | -0.0452 | right |
| `valid_as_given` | false | exact | false | right |
| `raised_by_repair` | ["asset_a/asset_b"] | exact set | ["asset_a/asset_b"] | right |

## Question 20 (`MN-EX-03`): right

Tests: Solve a constrained portfolio problem and read its multipliers.

<details><summary>The question as asked</summary>

```text
Find the minimum-variance portfolio of 4 assets: fully invested, long only, no weight above 0.35. The covariance matrix is listed (annualised). Name the position limits that bind and give the budget constraint's multiplier for the objective w'Sw, as a shadow price: how much the minimum of w'Sw rises per unit increase in the required total weight (limits held fixed).

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c", "asset_d"], "covariance": [[0.1024, 0.00123, -0.02811, 0.01464], [0.00123, 0.0576, -0.00252, 0.00132], [-0.02811, -0.00252, 0.1225, -0.0298], [0.01464, 0.00132, -0.0298, 0.0484]]}

Answer with one JSON object with exactly these keys:
- volatility: a number. volatility of the optimal portfolio, as a decimal (Graded right within 1% of the answer.)
- weight_asset_a: a number. optimal weight of asset_a (Graded right within 2% of the answer or 0.005, whichever is wider.)
- binding_limits: a list of every option that applies (possibly empty) from ["cap:asset_a", "cap:asset_b", "cap:asset_c", "cap:asset_d", "floor:asset_a", "floor:asset_b", "floor:asset_c", "floor:asset_d"]. position limits that bind (cap:<asset> or floor:<asset>)
- budget_multiplier: a number. budget multiplier: rise in the minimum of w'Sw per unit of extra budget (positive) (Graded right within 3% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `volatility` | 0.117058 | ±1% | 0.1171 | right |
| `weight_asset_a` | 0.155297 | ±2% or ±0.005 (wider) | 0.1553 | right |
| `binding_limits` | ["cap:asset_d"] | exact set | ["cap:asset_d"] | right |
| `budget_multiplier` | 0.028947 | ±3% or ±0.0005 (wider) | 0.029 | right |

## Question 21 (`MN-EX-09`): right

Tests: Convert a rate between conventions and discount with it.

<details><summary>The question as asked</summary>

```text
A rate of 0.0108 is quoted semiannual, act/365. A pricing formula expects simple compounding on act/365. A cash flow of 100 is due in 730 days. Convert the rate, discount the cash flow, and say how far off the value is if the quote is plugged in unconverted.

Answer with one JSON object with exactly these keys:
- equivalent_rate: a number. the rate in the formula's convention, as a decimal (Graded right within 0.05% of the answer or 2e-06, whichever is wider.)
- discount_factor: a number. discount factor to the cash flow date (Graded right within 0.01% of the answer.)
- value_gap_bps: a number. unconverted minus correct value, in bps of the correct value (Graded right within 2% of the answer or 0.05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `equivalent_rate` | 0.0108878 | ±0.05% or ±2e-06 (wider) | 0.0108878 | right |
| `discount_factor` | 0.978688 | ±0.01% | 0.978688 | right |
| `value_gap_bps` | 1.71878 | ±2% or ±0.05 (wider) | 1.719 | right |

## Question 22 (`MN-EX-05`): right

Tests: Size a Monte Carlo run for a required precision.

<details><summary>The question as asked</summary>

```text
A pilot Monte Carlo run of 5000 paths prices a 1.0-year European call (spot 122.64, strike 96, vol 0.32, rate 4%) with a standard error of 0.63. The desk needs a standard error of 0.102. Two variance-reduction runs were also tried, and the data give the standard deviation of the plain discounted payoff per path, of the residual after a control variate on the terminal price (payoff minus the fitted multiple of the terminal price's deviation from its forward), and of the average of each antithetic pair (the payoffs of the paths driven by Z and -Z). How many plain paths does the target take, which single technique cuts the variance more when the techniques are compared at equal numbers of simulated paths (an antithetic pair counts as two), and by what factor?

Data (JSON):
{"standard_deviation": {"antithetic_pair_average": 17.1857, "control_variate_residual": 8.3341, "plain_payoff": 44.5477}}

Answer with one JSON object with exactly these keys:
- paths_needed: a number. plain paths needed for the target standard error (Graded right within 1% of the answer.)
- better_technique: exactly one of ["antithetic", "control_variate"]. technique with the larger variance reduction per simulated path (an antithetic pair counts as two paths)
- variance_reduction_factor: a number. that technique's variance reduction: plain variance per path over its variance per simulated path (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `paths_needed` | 190744 | ±1% | 190744 | right |
| `better_technique` | "control_variate" | exact | "control_variate" | right |
| `variance_reduction_factor` | 28.5715 | ±2% | 28.57 | right |

## Question 23 (`MN-EX-07`): right

Tests: Pick a bump size for finite-difference Greeks.

<details><summary>The question as asked</summary>

```text
A Monte Carlo pricer estimates the gamma of a 0.25-year call (spot 100, strike 86, vol 0.39, rate 3%) by central differences at several relative spot bumps. The estimates are listed. Compare each with the Black-Scholes value, pick the best bump, and say whether the smallest bump's error is noise-dominated.

Data (JSON):
{"estimates_by_bump": {"0.0001": -3817.20566, "0.001": -11.67484, "0.01": 0.05975, "0.05": 0.00929, "0.2": 0.01318}}

Answer with one JSON object with exactly these keys:
- analytic: a number. Black-Scholes gamma (Graded right within 0.2% of the answer.)
- best_bump: exactly one of ["0.0001", "0.001", "0.01", "0.05", "0.2"]. bump with the smallest error
- smallest_bump_noise_dominated: true or false. true if the smallest bump's error is over ten times the best one's
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `analytic` | 0.0135297 | ±0.2% | 0.01353 | right |
| `best_bump` | "0.2" | exact | "0.2" | right |
| `smallest_bump_noise_dominated` | true | exact | true | right |

## Question 24 (`MN-EX-06`): right

Tests: Choose a tree step count from a convergence table.

<details><summary>The question as asked</summary>

```text
An American put (spot 117.82, strike 112, vol 0.4, rate 4%, 0.25 years) is priced on a Cox-Ross-Rubinstein tree with 50 steps. A cash dividend of 0.71 goes ex at 0.108 years (escrowed: the tree runs on the spot less the dividend's present value). The tick is 0.01. The data give the plain n-step tree price for each step count. Take as the reference the average of the 400- and 401-step prices (averaging an odd and an even tree damps the oscillation). Give the reference price and the smallest step count in the 25-400 table from which that count and every larger one in the table are within half a tick of the reference.

Data (JSON):
{"tree_price_by_steps": {"100": 6.356718, "200": 6.370708, "25": 6.314044, "400": 6.362116, "401": 6.363214, "50": 6.381067}}

Answer with one JSON object with exactly these keys:
- reference_price: a number. the reference price (Graded right within 0.01% of the answer or 0.0005, whichever is wider.)
- smallest_steps: exactly one of ["25", "50", "100", "200", "400"]. smallest step count from which every count in the table stays within half a tick of the reference
- fifty_steps_enough: true or false. true if 50 steps (and every larger count) is already within half a tick
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reference_price` | 6.36266 | ±0.01% or ±0.0005 (wider) | 6.36266 | right |
| `smallest_steps` | "400" | exact | "400" | right |
| `fifty_steps_enough` | false | exact | false | right |
