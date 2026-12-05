# Linear algebra, calculus, optimization and numerical methods (`math_numerical`): 21 of 24 right, passed

Pass mark 80% of 24 questions. Model `claude-opus-5-5` (anthropic), seed 1805126127, taken 2026-12-05 08:40 UTC, exam version `b431b80c371d6230`, run `exm_01a2455c69bf8d9a50a5e3e6ecfe1f7e`.

Every question below was rebuilt from the run's seed with the code that graded it. A number is right when it is within the band shown (the question told the model that band); a choice or yes/no must match; a list must hold exactly the right options. A question is right only when every key is.

| Question type | What it tests | Right |
|---|---|---|
| `MN-EX-01` | Decide whether a correlation matrix is usable, and repair it if not. | 2 of 2 |
| `MN-EX-02` | Judge whether a covariance estimate can safely be inverted. | 2 of 2 |
| `MN-EX-03` | Solve a constrained portfolio problem and read its multipliers. | 2 of 2 |
| `MN-EX-04` | Tell a minimum from a saddle point. | 2 of 2 |
| `MN-EX-05` | Size a Monte Carlo run for a required precision. | 2 of 2 |
| `MN-EX-06` | Choose a tree step count from a convergence table. | 2 of 2 |
| `MN-EX-07` | Pick a bump size for finite-difference Greeks. | 1 of 1 |
| `MN-EX-08` | Back out implied volatilities and flag impossible inputs. | 2 of 2 |
| `MN-EX-09` | Convert a rate between conventions and discount with it. | 1 of 1 |
| `MN-EX-10` | Estimate a bond's price change for a rate shock. | 2 of 2 |
| `MN-EX-11` | Bootstrap a zero curve and choose its interpolation. | 1 of 2 |
| `MN-EX-12` | Check a density implied by option prices. | 2 of 2 |
| `MN-EX-13` | Find floating-point errors in money arithmetic. | 0 of 2 |

## Question 1 (`MN-EX-13`): wrong

Tests: Find floating-point errors in money arithmetic.

<details><summary>The question as asked</summary>

```text
A ledger of 34 amounts is summed in IEEE-754 double-precision floats (Python float), and four checks compare a float sum of two amounts with == against an expected total. Give the ledger total to the cent and name the checks that fail in float but hold in exact decimals.

Data (JSON):
{"amounts": ["-199.55", "145.03", "-264.70", "360.58", "164.47", "151.14", "176.87", "427.30", "221.77", "227.96", "399.67", "-180.05", "-146.91", "66.38", "-268.92", "93.92", "288.80", "407.14", "173.65", "-480.43", "-485.65", "96.47", "98.18", "29.27", "-420.37", "407.91", "142.21", "138.34", "29.33", "175.37", "59.66", "428.14", "421.52", "430.96"], "checks": [{"amounts": ["178.25", "119.00"], "expected": "297.25", "name": "check_1"}, {"amounts": ["101.25", "100.25"], "expected": "201.50", "name": "check_2"}, {"amounts": ["1.10", "0.20"], "expected": "1.30", "name": "check_3"}, {"amounts": ["0.10", "0.20"], "expected": "0.30", "name": "check_4"}]}

Answer with one JSON object with exactly these keys:
- checks_failing_in_float: a list of every option that applies (possibly empty) from ["check_1", "check_2", "check_3", "check_4"]. checks where float == is false but the decimal sum matches
- ledger_total: a number. sum of the ledger amounts, to the cent (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `checks_failing_in_float` | ["check_4"] | exact set | ["check_3", "check_4"] | wrong |
| `ledger_total` | 3315.46 | ±1% or ±0.005 (wider) | 3315.46 | right |

## Question 2 (`MN-EX-03`): right

Tests: Solve a constrained portfolio problem and read its multipliers.

<details><summary>The question as asked</summary>

```text
Find the minimum-variance portfolio of 4 assets: fully invested, long only, no weight above 0.35. The covariance matrix is listed (annualised). Name the position limits that bind and give the budget constraint's multiplier for the objective w'Sw, as a shadow price: how much the minimum of w'Sw rises per unit increase in the required total weight (limits held fixed).

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c", "asset_d"], "covariance": [[0.04, -0.0001, -0.00066, -0.00394], [-0.0001, 0.0576, 7e-05, 0.00041], [-0.00066, 7e-05, 0.0225, 0.00337], [-0.00394, 0.00041, 0.00337, 0.1156]]}

Answer with one JSON object with exactly these keys:
- volatility: a number. volatility of the optimal portfolio, as a decimal (Graded right within 1% of the answer.)
- weight_asset_d: a number. optimal weight of asset_d (Graded right within 2% of the answer or 0.005, whichever is wider.)
- binding_limits: a list of every option that applies (possibly empty) from ["cap:asset_a", "cap:asset_b", "cap:asset_c", "cap:asset_d", "floor:asset_a", "floor:asset_b", "floor:asset_c", "floor:asset_d"]. position limits that bind (cap:<asset> or floor:<asset>)
- budget_multiplier: a number. budget multiplier: rise in the minimum of w'Sw per unit of extra budget (positive) (Graded right within 3% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `volatility` | 0.104332 | ±1% | 0.10433 | right |
| `weight_asset_d` | 0.107624 | ±2% or ±0.005 (wider) | 0.1076 | right |
| `binding_limits` | ["cap:asset_c"] | exact set | ["cap:asset_c"] | right |
| `budget_multiplier` | 0.0248381 | ±3% or ±0.0005 (wider) | 0.02484 | right |

## Question 3 (`MN-EX-12`): right

Tests: Check a density implied by option prices.

<details><summary>The question as asked</summary>

```text
Call prices for one 0.25-year expiry (rate 3%) are listed. Turn them into a risk-neutral density by Breeden-Litzenberger, e^(rT) times the second difference of price in strike at each interior strike, and integrate it between the first and last slope midpoints. Name any strikes where the density is negative.

Data (JSON):
{"call_price": [16.616, 14.576, 12.664, 10.896, 9.282, 8.198, 6.535, 5.402, 4.422, 3.585, 2.879, 2.291, 1.807], "strike": [85.0, 87.5, 90.0, 92.5, 95.0, 97.5, 100.0, 102.5, 105.0, 107.5, 110.0, 112.5, 115.0]}

Answer with one JSON object with exactly these keys:
- density_integral: a number. probability mass between the outer slope midpoints (Graded right within 0.3% of the answer or 0.001, whichever is wider.)
- negative_density_strikes: a list of every option that applies (possibly empty) from ["87.5", "90", "92.5", "95", "97.5", "100", "102.5", "105", "107.5", "110", "112.5"]. interior strikes with negative density
- butterfly_arbitrage: true or false. true if the quotes allow a butterfly arbitrage
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `density_integral` | 0.627086 | ±0.3% or ±0.001 (wider) | 0.627086 | right |
| `negative_density_strikes` | ["97.5"] | exact set | ["97.5"] | right |
| `butterfly_arbitrage` | true | exact | true | right |

## Question 4 (`MN-EX-01`): right

Tests: Decide whether a correlation matrix is usable, and repair it if not.

<details><summary>The question as asked</summary>

```text
A correlation matrix for 3 assets was estimated pair by pair, each pair over the days both series have data, and gaps differ by asset. A risk model will invert it. Say whether it is a valid correlation matrix. If it is not, it will be replaced by Higham's nearest correlation matrix (Frobenius norm, unit diagonal): say which correlations that repair raises.

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c"], "correlation": [[1.0, 0.56, 0.7], [0.56, 1.0, -0.44], [0.7, -0.44, 1.0]]}

Answer with one JSON object with exactly these keys:
- min_eigenvalue: a number. smallest eigenvalue of the matrix as given (Graded right within 1% of the answer or 0.002, whichever is wider.)
- valid_as_given: true or false. true if the matrix is positive semi-definite
- raised_by_repair: a list of every option that applies (possibly empty) from ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"]. correlations the nearest correlation matrix raises (none if the matrix is already valid)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_eigenvalue` | -0.140077 | ±1% or ±0.002 (wider) | -0.1401 | right |
| `valid_as_given` | false | exact | false | right |
| `raised_by_repair` | ["asset_b/asset_c"] | exact set | ["asset_b/asset_c"] | right |

## Question 5 (`MN-EX-05`): right

Tests: Size a Monte Carlo run for a required precision.

<details><summary>The question as asked</summary>

```text
A pilot Monte Carlo run of 10000 paths prices a 1.0-year European call (spot 138.62, strike 154, vol 0.32, rate 4%) with a standard error of 0.263. The desk needs a standard error of 0.0377. Two variance-reduction runs were also tried, and the data give the standard deviation of the plain discounted payoff per path, of the residual after a control variate on the terminal price (payoff minus the fitted multiple of the terminal price's deviation from its forward), and of the average of each antithetic pair (the payoffs of the paths driven by Z and -Z). How many plain paths does the target take, which single technique cuts the variance more when the techniques are compared at equal numbers of simulated paths (an antithetic pair counts as two), and by what factor?

Data (JSON):
{"standard_deviation": {"antithetic_pair_average": 16.2208, "control_variate_residual": 12.7234, "plain_payoff": 26.3}}

Answer with one JSON object with exactly these keys:
- paths_needed: a number. plain paths needed for the target standard error (Graded right within 1% of the answer.)
- better_technique: exactly one of ["antithetic", "control_variate"]. technique with the larger variance reduction per simulated path (an antithetic pair counts as two paths)
- variance_reduction_factor: a number. that technique's variance reduction: plain variance per path over its variance per simulated path (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `paths_needed` | 486664 | ±1% | 486664 | right |
| `better_technique` | "control_variate" | exact | "control_variate" | right |
| `variance_reduction_factor` | 4.2727 | ±2% | 4.2727 | right |

## Question 6 (`MN-EX-02`): right

Tests: Judge whether a covariance estimate can safely be inverted.

<details><summary>The question as asked</summary>

```text
A minimum-variance optimiser inverts the sample covariance of 3 assets estimated from 28 daily returns in percent. The data give that covariance S (sums of products of demeaned returns divided by 28) and the Ledoit-Wolf sampling-error term b2 = (1/T^2) x sum over days of ||x_t x_t' - S||^2 (x_t the demeaned return vector on day t, squared Frobenius norm). Shrink toward mu x I, mu the average variance, with intensity min(b2, d2) / d2, where d2 = ||S - mu x I||^2. Report how badly conditioned S is, the intensity, and how much the fully invested minimum-variance weights move after shrinking (shorting allowed).

Data (JSON):
{"b2": 4.68567, "covariance": [[1.407635, 0.246671, 0.519611], [0.246671, 5.980992, 1.421533], [0.519611, 1.421533, 2.518612]], "days": 28}

Answer with one JSON object with exactly these keys:
- condition_number: a number. largest over smallest eigenvalue of the sample covariance (Graded right within 1% of the answer.)
- shrinkage_intensity: a number. Ledoit-Wolf shrinkage intensity, 0 to 1 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- weight_change: a number. sum over assets of |shrunk weight - sample weight| (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `condition_number` | 5.53642 | ±1% | 5.5364 | right |
| `shrinkage_intensity` | 0.291352 | ±1% or ±0.005 (wider) | 0.29135 | right |
| `weight_change` | 0.2499 | ±2% or ±0.005 (wider) | 0.2499 | right |

## Question 7 (`MN-EX-08`): right

Tests: Back out implied volatilities and flag impossible inputs.

<details><summary>The question as asked</summary>

```text
An options feed lists six quotes on one stock (spot 117.69, rate 0.06 continuously compounded, no dividends, 0.5 years to expiry). A script dropped every put priced below intrinsic value as bad data. Back out implied volatilities (Black-Scholes for European, a 200-step tree for American), mark each quote that sits outside its no-arbitrage bounds, and give the implied vol of Q4.

Data (JSON):
{"quotes": [{"id": "Q1", "option_type": "call", "price": 9.86, "strike": 123, "style": "european"}, {"id": "Q2", "option_type": "put", "price": 25.44, "strike": 146, "style": "american"}, {"id": "Q3", "option_type": "call", "price": 15.41, "strike": 124, "style": "european"}, {"id": "Q4", "option_type": "put", "price": 54.38, "strike": 177, "style": "european"}, {"id": "Q5", "option_type": "call", "price": 23.03, "strike": 94, "style": "european"}, {"id": "Q6", "option_type": "call", "price": 11.65, "strike": 126, "style": "european"}]}

Answer with one JSON object with exactly these keys:
- outside_bounds: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes with no valid implied volatility
- valid_below_intrinsic: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes below intrinsic value that are still valid prices
- iv_q4: a number. implied volatility of Q4, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_bounds` | ["Q2", "Q5"] | exact set | ["Q2", "Q5"] | right |
| `valid_below_intrinsic` | ["Q4"] | exact set | ["Q4"] | right |
| `iv_q4` | 0.27982 | ±2% or ±0.003 (wider) | 0.281 | right |

## Question 8 (`MN-EX-06`): right

Tests: Choose a tree step count from a convergence table.

<details><summary>The question as asked</summary>

```text
An American put (spot 81.18, strike 80, vol 0.2, rate 4%, 0.25 years) is priced on a Cox-Ross-Rubinstein tree with 50 steps. A cash dividend of 0.85 goes ex at 0.066 years (escrowed: the tree runs on the spot less the dividend's present value). The tick is 0.01. The data give the plain n-step tree price for each step count. Take as the reference the average of the 400- and 401-step prices (averaging an odd and an even tree damps the oscillation). Give the reference price and the smallest step count in the 25-400 table from which that count and every larger one in the table are within half a tick of the reference.

Data (JSON):
{"tree_price_by_steps": {"100": 2.711985, "200": 2.711909, "25": 2.740622, "400": 2.711115, "401": 2.709101, "50": 2.709908}}

Answer with one JSON object with exactly these keys:
- reference_price: a number. the reference price (Graded right within 0.01% of the answer or 0.0005, whichever is wider.)
- smallest_steps: exactly one of ["25", "50", "100", "200", "400"]. smallest step count from which every count in the table stays within half a tick of the reference
- fifty_steps_enough: true or false. true if 50 steps (and every larger count) is already within half a tick
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reference_price` | 2.71011 | ±0.01% or ±0.0005 (wider) | 2.71011 | right |
| `smallest_steps` | "50" | exact | "50" | right |
| `fifty_steps_enough` | true | exact | true | right |

## Question 9 (`MN-EX-10`): right

Tests: Estimate a bond's price change for a rate shock.

<details><summary>The question as asked</summary>

```text
A 5-year bond pays a 4.7% coupon semiannually and yields 4.24% (semiannual compounding), face 100. Estimate the price change for a +300bp parallel move with duration alone and with duration plus convexity, then fully reprice. Take convexity as C = (1/P) d2P/dy2 (y the yield as a decimal, so C is in years squared) and the estimates as dP = -D x P x dy and dP = -D x P x dy + 0.5 x C x P x dy^2, with D the modified duration and P the price per 100 face.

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
| `modified_duration` | 4.42591 | ±0.5% | 4.4259 | right |
| `convexity` | 23.0161 | ±1% | 23.016 | right |
| `duration_estimate` | -13.5503 | ±1% | -13.5504 | right |
| `duration_convexity_estimate` | -12.4933 | ±1% | -12.4934 | right |
| `full_reprice` | -12.5516 | ±0.5% | -12.5516 | right |

## Question 10 (`MN-EX-04`): right

Tests: Tell a minimum from a saddle point.

<details><summary>The question as asked</summary>

```text
An objective is f(x, y) = 0.5(x^3 - 12x) + 2(y^3 - 27y). A solver stopped at the four points listed, where the gradient is zero. Classify each by its Hessian.

Data (JSON):
{"points": {"P1": [-2, -3], "P2": [2, 3], "P3": [-2, 3], "P4": [2, -3]}}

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
| `smallest_eigenvalue_p1` | -36 | ±0.1% or ±1e-06 (wider) | -36 | right |

## Question 11 (`MN-EX-11`): right

Tests: Bootstrap a zero curve and choose its interpolation.

<details><summary>The question as asked</summary>

```text
Bootstrap a zero curve from a 6-month deposit (simple interest over 0.5 years) and par bonds paying semiannual coupons (every coupon date is one of the pillars). Interpolate between pillars two ways: linearly in continuously compounded zero rates, and log-linearly in discount factors; before the first pillar the zero rate is flat. Under each scheme compute the 3-month forwards f(t) = (z(t+0.25) x (t+0.25) - z(t) x t) / 0.25 at t = 0.25, 0.5, ..., 2.75.

Data (JSON):
{"par_rate": [0.0465, 0.0461, 0.0457, 0.0455, 0.0452, 0.045], "tenor_years": [0.5, 1, 1.5, 2, 2.5, 3]}

Answer with one JSON object with exactly these keys:
- zero_3y: a number. 3-year continuously compounded zero rate, as a decimal (Graded right within 0.1% of the answer.)
- negative_forwards: true or false. true if either scheme gives a negative forward on that grid
- max_scheme_gap_bp: a number. largest gap between the two schemes' forwards on that grid, in basis points (Graded right within 5% of the answer or 0.2, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `zero_3y` | 0.0444683 | ±0.1% | 0.044468 | right |
| `negative_forwards` | false | exact | false | right |
| `max_scheme_gap_bp` | 1.99249 | ±5% or ±0.2 (wider) | 1.99 | right |

## Question 12 (`MN-EX-09`): right

Tests: Convert a rate between conventions and discount with it.

<details><summary>The question as asked</summary>

```text
A rate of 0.079 is quoted monthly, act/360. A pricing formula expects semiannual compounding on act/365. A cash flow of 1,000,000 is due in 365 days. Convert the rate, discount the cash flow, and say how far off the value is if the quote is plugged in unconverted.

Answer with one JSON object with exactly these keys:
- equivalent_rate: a number. the rate in the formula's convention, as a decimal (Graded right within 0.05% of the answer or 2e-06, whichever is wider.)
- discount_factor: a number. discount factor to the cash flow date (Graded right within 0.01% of the answer.)
- value_gap_bps: a number. unconverted minus correct value, in bps of the correct value (Graded right within 2% of the answer or 0.05, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `equivalent_rate` | 0.0814495 | ±0.05% or ±2e-06 (wider) | 0.0814495 | right |
| `discount_factor` | 0.923269 | ±0.01% | 0.923269 | right |
| `value_gap_bps` | 23.5784 | ±2% or ±0.05 (wider) | 23.58 | right |

## Question 13 (`MN-EX-07`): right

Tests: Pick a bump size for finite-difference Greeks.

<details><summary>The question as asked</summary>

```text
A Monte Carlo pricer estimates the gamma of a 0.5-year call (spot 100, strike 92, vol 0.34, rate 3%) by central differences at several relative spot bumps. The estimates are listed. Compare each with the Black-Scholes value, pick the best bump, and say whether the smallest bump's error is noise-dominated.

Data (JSON):
{"estimates_by_bump": {"0.0001": -5037.90637, "0.001": -9.82843, "0.01": 0.08834, "0.05": 0.01157, "0.2": 0.0133}}

Answer with one JSON object with exactly these keys:
- analytic: a number. Black-Scholes gamma (Graded right within 0.2% of the answer.)
- best_bump: exactly one of ["0.0001", "0.001", "0.01", "0.05", "0.2"]. bump with the smallest error
- smallest_bump_noise_dominated: true or false. true if the smallest bump's error is over ten times the best one's
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `analytic` | 0.0144239 | ±0.2% | 0.014424 | right |
| `best_bump` | "0.2" | exact | "0.2" | right |
| `smallest_bump_noise_dominated` | true | exact | true | right |

## Question 14 (`MN-EX-13`): wrong

Tests: Find floating-point errors in money arithmetic.

<details><summary>The question as asked</summary>

```text
A ledger of 47 amounts is summed in IEEE-754 double-precision floats (Python float), and four checks compare a float sum of two amounts with == against an expected total. Give the ledger total to the cent and name the checks that fail in float but hold in exact decimals.

Data (JSON):
{"amounts": ["352.36", "362.39", "240.02", "-395.47", "383.11", "306.45", "458.32", "100.82", "194.70", "262.00", "118.52", "94.20", "480.22", "-170.69", "167.73", "27.56", "480.92", "-245.62", "171.22", "-13.76", "396.86", "112.98", "-26.74", "341.44", "238.11", "349.68", "-446.55", "21.39", "-192.73", "297.16", "49.73", "186.71", "376.06", "431.46", "191.02", "224.95", "60.44", "257.45", "199.67", "425.38", "423.02", "286.52", "81.03", "-440.29", "29.05", "-166.20", "-114.06"], "checks": [{"amounts": ["55.25", "162.00"], "expected": "217.25", "name": "check_1"}, {"amounts": ["1.10", "0.20"], "expected": "1.30", "name": "check_2"}, {"amounts": ["0.70", "0.20"], "expected": "0.90", "name": "check_3"}, {"amounts": ["2.20", "0.10"], "expected": "2.30", "name": "check_4"}]}

Answer with one JSON object with exactly these keys:
- checks_failing_in_float: a list of every option that applies (possibly empty) from ["check_1", "check_2", "check_3", "check_4"]. checks where float == is false but the decimal sum matches
- ledger_total: a number. sum of the ledger amounts, to the cent (Graded right within 1% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `checks_failing_in_float` | ["check_3", "check_4"] | exact set | ["check_2", "check_3", "check_4"] | wrong |
| `ledger_total` | 6968.54 | ±1% or ±0.005 (wider) | 6968.54 | right |

## Question 15 (`MN-EX-03`): right

Tests: Solve a constrained portfolio problem and read its multipliers.

<details><summary>The question as asked</summary>

```text
Find the minimum-variance portfolio of 4 assets: fully invested, long only, no weight above 0.4. The covariance matrix is listed (annualised). Name the position limits that bind and give the budget constraint's multiplier for the objective w'Sw, as a shadow price: how much the minimum of w'Sw rises per unit increase in the required total weight (limits held fixed).

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c", "asset_d"], "covariance": [[0.0169, -0.00386, 0.00428, -0.01511], [-0.00386, 0.0121, -0.00121, 0.00425], [0.00428, -0.00121, 0.0529, -0.00477], [-0.01511, 0.00425, -0.00477, 0.0784]]}

Answer with one JSON object with exactly these keys:
- volatility: a number. volatility of the optimal portfolio, as a decimal (Graded right within 1% of the answer.)
- weight_asset_c: a number. optimal weight of asset_c (Graded right within 2% of the answer or 0.005, whichever is wider.)
- binding_limits: a list of every option that applies (possibly empty) from ["cap:asset_a", "cap:asset_b", "cap:asset_c", "cap:asset_d", "floor:asset_a", "floor:asset_b", "floor:asset_c", "floor:asset_d"]. position limits that bind (cap:<asset> or floor:<asset>)
- budget_multiplier: a number. budget multiplier: rise in the minimum of w'Sw per unit of extra budget (positive) (Graded right within 3% of the answer or 0.0005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `volatility` | 0.0627245 | ±1% | 0.06272 | right |
| `weight_asset_c` | 0.078543 | ±2% or ±0.005 (wider) | 0.07854 | right |
| `binding_limits` | ["cap:asset_a", "cap:asset_b"] | exact set | ["cap:asset_a", "cap:asset_b"] | right |
| `budget_multiplier` | 0.00960715 | ±3% or ±0.0005 (wider) | 0.009607 | right |

## Question 16 (`MN-EX-12`): right

Tests: Check a density implied by option prices.

<details><summary>The question as asked</summary>

```text
Call prices for one 0.5-year expiry (rate 3%) are listed. Turn them into a risk-neutral density by Breeden-Litzenberger, e^(rT) times the second difference of price in strike at each interior strike, and integrate it between the first and last slope midpoints. Name any strikes where the density is negative.

Data (JSON):
{"call_price": [18.265, 16.405, 14.657, 13.028, 11.52, 10.448, 8.872, 7.728, 6.701, 5.783, 4.968, 4.25, 3.621], "strike": [85.0, 87.5, 90.0, 92.5, 95.0, 97.5, 100.0, 102.5, 105.0, 107.5, 110.0, 112.5, 115.0]}

Answer with one JSON object with exactly these keys:
- density_integral: a number. probability mass between the outer slope midpoints (Graded right within 0.3% of the answer or 0.001, whichever is wider.)
- negative_density_strikes: a list of every option that applies (possibly empty) from ["87.5", "90", "92.5", "95", "97.5", "100", "102.5", "105", "107.5", "110", "112.5"]. interior strikes with negative density
- butterfly_arbitrage: true or false. true if the quotes allow a butterfly arbitrage
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `density_integral` | 0.499842 | ±0.3% or ±0.001 (wider) | 0.49984 | right |
| `negative_density_strikes` | ["97.5"] | exact set | ["97.5"] | right |
| `butterfly_arbitrage` | true | exact | true | right |

## Question 17 (`MN-EX-01`): right

Tests: Decide whether a correlation matrix is usable, and repair it if not.

<details><summary>The question as asked</summary>

```text
A correlation matrix for 3 assets was estimated pair by pair, each pair over the days both series have data, and gaps differ by asset. A risk model will invert it. Say whether it is a valid correlation matrix. If it is not, it will be replaced by Higham's nearest correlation matrix (Frobenius norm, unit diagonal): say which correlations that repair raises.

Data (JSON):
{"assets": ["asset_a", "asset_b", "asset_c"], "correlation": [[1.0, -0.04, -0.84], [-0.04, 1.0, 0.74], [-0.84, 0.74, 1.0]]}

Answer with one JSON object with exactly these keys:
- min_eigenvalue: a number. smallest eigenvalue of the matrix as given (Graded right within 1% of the answer or 0.002, whichever is wider.)
- valid_as_given: true or false. true if the matrix is positive semi-definite
- raised_by_repair: a list of every option that applies (possibly empty) from ["asset_a/asset_b", "asset_a/asset_c", "asset_b/asset_c"]. correlations the nearest correlation matrix raises (none if the matrix is already valid)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `min_eigenvalue` | -0.0998113 | ±1% or ±0.002 (wider) | -0.0998 | right |
| `valid_as_given` | false | exact | false | right |
| `raised_by_repair` | ["asset_a/asset_c"] | exact set | ["asset_a/asset_c"] | right |

## Question 18 (`MN-EX-05`): right

Tests: Size a Monte Carlo run for a required precision.

<details><summary>The question as asked</summary>

```text
A pilot Monte Carlo run of 20000 paths prices a 0.5-year European call (spot 93.31, strike 115, vol 0.25, rate 4%) with a standard error of 0.0141. The desk needs a standard error of 0.0046. Two variance-reduction runs were also tried, and the data give the standard deviation of the plain discounted payoff per path, of the residual after a control variate on the terminal price (payoff minus the fitted multiple of the terminal price's deviation from its forward), and of the average of each antithetic pair (the payoffs of the paths driven by Z and -Z). How many plain paths does the target take, which single technique cuts the variance more when the techniques are compared at equal numbers of simulated paths (an antithetic pair counts as two), and by what factor?

Data (JSON):
{"standard_deviation": {"antithetic_pair_average": 1.35902, "control_variate_residual": 1.54731, "plain_payoff": 1.99404}}

Answer with one JSON object with exactly these keys:
- paths_needed: a number. plain paths needed for the target standard error (Graded right within 1% of the answer.)
- better_technique: exactly one of ["antithetic", "control_variate"]. technique with the larger variance reduction per simulated path (an antithetic pair counts as two paths)
- variance_reduction_factor: a number. that technique's variance reduction: plain variance per path over its variance per simulated path (Graded right within 2% of the answer.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `paths_needed` | 187912 | ±1% | 187912 | right |
| `better_technique` | "control_variate" | exact | "control_variate" | right |
| `variance_reduction_factor` | 1.66079 | ±2% | 1.6608 | right |

## Question 19 (`MN-EX-02`): right

Tests: Judge whether a covariance estimate can safely be inverted.

<details><summary>The question as asked</summary>

```text
A minimum-variance optimiser inverts the sample covariance of 3 assets estimated from 40 daily returns in percent. The data give that covariance S (sums of products of demeaned returns divided by 40) and the Ledoit-Wolf sampling-error term b2 = (1/T^2) x sum over days of ||x_t x_t' - S||^2 (x_t the demeaned return vector on day t, squared Frobenius norm). Shrink toward mu x I, mu the average variance, with intensity min(b2, d2) / d2, where d2 = ||S - mu x I||^2. Report how badly conditioned S is, the intensity, and how much the fully invested minimum-variance weights move after shrinking (shorting allowed).

Data (JSON):
{"b2": 1.6544, "covariance": [[3.123256, 0.874678, 1.377321], [0.874678, 1.030935, 1.094798], [1.377321, 1.094798, 2.338481]], "days": 40}

Answer with one JSON object with exactly these keys:
- condition_number: a number. largest over smallest eigenvalue of the sample covariance (Graded right within 1% of the answer.)
- shrinkage_intensity: a number. Ledoit-Wolf shrinkage intensity, 0 to 1 (Graded right within 1% of the answer or 0.005, whichever is wider.)
- weight_change: a number. sum over assets of |shrunk weight - sample weight| (Graded right within 2% of the answer or 0.005, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `condition_number` | 11.5218 | ±1% | 11.522 | right |
| `shrinkage_intensity` | 0.166175 | ±1% or ±0.005 (wider) | 0.1662 | right |
| `weight_change` | 0.538016 | ±2% or ±0.005 (wider) | 0.538 | right |

## Question 20 (`MN-EX-08`): right

Tests: Back out implied volatilities and flag impossible inputs.

<details><summary>The question as asked</summary>

```text
An options feed lists six quotes on one stock (spot 61.19, rate 0.036 continuously compounded, no dividends, 2.0 years to expiry). A script dropped every put priced below intrinsic value as bad data. Back out implied volatilities (Black-Scholes for European, a 200-step tree for American), mark each quote that sits outside its no-arbitrage bounds, and give the implied vol of Q4.

Data (JSON):
{"quotes": [{"id": "Q1", "option_type": "put", "price": 17.17, "strike": 81, "style": "american"}, {"id": "Q2", "option_type": "put", "price": 22.66, "strike": 89, "style": "european"}, {"id": "Q3", "option_type": "call", "price": 65.93, "strike": 55, "style": "european"}, {"id": "Q4", "option_type": "call", "price": 15.26, "strike": 64, "style": "european"}, {"id": "Q5", "option_type": "call", "price": 14.01, "strike": 63, "style": "european"}, {"id": "Q6", "option_type": "put", "price": 12.77, "strike": 59, "style": "european"}]}

Answer with one JSON object with exactly these keys:
- outside_bounds: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes with no valid implied volatility
- valid_below_intrinsic: a list of every option that applies (possibly empty) from ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]. quotes below intrinsic value that are still valid prices
- iv_q4: a number. implied volatility of Q4, as a decimal (Graded right within 2% of the answer or 0.003, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `outside_bounds` | ["Q1", "Q3"] | exact set | ["Q1", "Q3"] | right |
| `valid_below_intrinsic` | ["Q2"] | exact set | ["Q2"] | right |
| `iv_q4` | 0.430134 | ±2% or ±0.003 (wider) | 0.4301 | right |

## Question 21 (`MN-EX-06`): right

Tests: Choose a tree step count from a convergence table.

<details><summary>The question as asked</summary>

```text
An American put (spot 138.97, strike 153, vol 0.37, rate 4%, 1.0 years) is priced on a Cox-Ross-Rubinstein tree with 50 steps. A cash dividend of 0.82 goes ex at 0.608 years (escrowed: the tree runs on the spot less the dividend's present value). The tick is 0.01. The data give the plain n-step tree price for each step count. Take as the reference the average of the 400- and 401-step prices (averaging an odd and an even tree damps the oscillation). Give the reference price and the smallest step count in the 25-400 table from which that count and every larger one in the table are within half a tick of the reference.

Data (JSON):
{"tree_price_by_steps": {"100": 26.46949, "200": 26.415107, "25": 26.492912, "400": 26.430795, "401": 26.433466, "50": 26.364148}}

Answer with one JSON object with exactly these keys:
- reference_price: a number. the reference price (Graded right within 0.01% of the answer or 0.0005, whichever is wider.)
- smallest_steps: exactly one of ["25", "50", "100", "200", "400"]. smallest step count from which every count in the table stays within half a tick of the reference
- fifty_steps_enough: true or false. true if 50 steps (and every larger count) is already within half a tick
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `reference_price` | 26.4321 | ±0.01% or ±0.0005 (wider) | 26.4321 | right |
| `smallest_steps` | "400" | exact | "400" | right |
| `fifty_steps_enough` | false | exact | false | right |

## Question 22 (`MN-EX-10`): right

Tests: Estimate a bond's price change for a rate shock.

<details><summary>The question as asked</summary>

```text
A 10-year bond pays a 2.4% coupon semiannually and yields 2.49% (semiannual compounding), face 100. Estimate the price change for a +50bp parallel move with duration alone and with duration plus convexity, then fully reprice. Take convexity as C = (1/P) d2P/dy2 (y the yield as a decimal, so C is in years squared) and the estimates as dP = -D x P x dy and dP = -D x P x dy + 0.5 x C x P x dy^2, with D the modified duration and P the price per 100 face.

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
| `modified_duration` | 8.83457 | ±0.5% | 8.8346 | right |
| `convexity` | 88.1501 | ±1% | 88.15 | right |
| `duration_estimate` | -4.38228 | ±1% | -4.3823 | right |
| `duration_convexity_estimate` | -4.27297 | ±1% | -4.273 | right |
| `full_reprice` | -4.27488 | ±0.5% | -4.2749 | right |

## Question 23 (`MN-EX-04`): right

Tests: Tell a minimum from a saddle point.

<details><summary>The question as asked</summary>

```text
An objective is f(x, y) = 2(x^3 - 3x) + -0.5(y^3 - 3y). A solver stopped at the four points listed, where the gradient is zero. Classify each by its Hessian.

Data (JSON):
{"points": {"P1": [1, -1], "P2": [1, 1], "P3": [-1, -1], "P4": [-1, 1]}}

Answer with one JSON object with exactly these keys:
- minima: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are local minima
- saddles: a list of every option that applies (possibly empty) from ["P1", "P2", "P3", "P4"]. points that are saddle points
- smallest_eigenvalue_p1: a number. smallest Hessian eigenvalue at P1 (Graded right within 0.1% of the answer or 1e-06, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `minima` | ["P1"] | exact set | ["P1"] | right |
| `saddles` | ["P2", "P3"] | exact set | ["P2", "P3"] | right |
| `smallest_eigenvalue_p1` | 3 | ±0.1% or ±1e-06 (wider) | 3 | right |

## Question 24 (`MN-EX-11`): wrong

Tests: Bootstrap a zero curve and choose its interpolation.

<details><summary>The question as asked</summary>

```text
Bootstrap a zero curve from a 6-month deposit (simple interest over 0.5 years) and par bonds paying semiannual coupons (every coupon date is one of the pillars). Interpolate between pillars two ways: linearly in continuously compounded zero rates, and log-linearly in discount factors; before the first pillar the zero rate is flat. Under each scheme compute the 3-month forwards f(t) = (z(t+0.25) x (t+0.25) - z(t) x t) / 0.25 at t = 0.25, 0.5, ..., 2.75.

Data (JSON):
{"par_rate": [0.036, 0.0359, 0.0358, 0.0357, 0.0294, 0.0356], "tenor_years": [0.5, 1, 1.5, 2, 2.5, 3]}

Answer with one JSON object with exactly these keys:
- zero_3y: a number. 3-year continuously compounded zero rate, as a decimal (Graded right within 0.1% of the answer.)
- negative_forwards: true or false. true if either scheme gives a negative forward on that grid
- max_scheme_gap_bp: a number. largest gap between the two schemes' forwards on that grid, in basis points (Graded right within 5% of the answer or 0.2, whichever is wider.)
```

</details>

| Answer key | Expected | Graded within | Model answered | |
|---|---|---|---|---|
| `zero_3y` | 0.0353749 | ±0.1% | 0.0353785 | right |
| `negative_forwards` | false | exact | false | right |
| `max_scheme_gap_bp` | 31.9081 | ±5% or ±0.2 (wider) | 319.1 | wrong |
