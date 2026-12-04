# Focused audit: the finance math (2026-12-04)

One of five focused audits MiniMe asked for before the first real run ("lets open 5 threads
each running audits on different parts ... they can each run the audit twice"). Scope, after
the coordinator narrowed it the same morning: the calculation registry and its sandbox,
model-written calculations, and the math behind the exams. Pack content (checks, facts,
knowledge text) went to the three pack audit threads, with the pack-related findings below
handed over as notes.

Method: every module under `src/questionme/calc/` was read against its textbook formula or
cross-checked numerically against scipy, statsmodels and arch (OLS, logistic regression, ADF
and KPSS, Ljung-Box, GARCH, half-life, the Hamilton filter and Kim smoother, the Chow F test,
copula likelihoods, Merton, Ho-Lee calibration, Beneish coefficients, Cohen's power tables).
Sweeps [1](sweep-1.md) to [4](sweep-4.md) were read first and their fixes are not
re-reported. Only the mock model was used; no keys.

Baseline: main at `d357010`.

## Pass 1

### Fixed

Severity is the impact on a user before the fix.

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Medium | `options.black_scholes` | Rho used the futures formula (rho = -t x price) whenever the cost of carry was zero, which for a stock means the rate equals the dividend yield, including the common r = q = 0. A call's rho then had the wrong sign and a put's the wrong size: at S = K = 100, T = 0.5, vol 25%, r = q = 0, the call's rho was -3.52 instead of +23.24 and the put's -3.52 instead of -26.76 (per 1.00 of rate). `rho_per_point` was wrong with it. | `bsm` takes an explicit `futures` flag, set only by `options.black76`; a zero carry alone no longer means a future. Regression tests compare rho with a finite difference at r = q = 0, r = q = 4% and r < q, and check Black-76 rho stays -t x price. |
| 2 | Medium | `options.implied_density`, check FIN-MN-013, exam MN-EX-12 | `density_integral` was the probability mass between the outer slope midpoints only. FIN-MN-013 triggers when it is more than 0.01 away from 1, so every clean option chain that does not span the whole distribution (nearly every real one: strikes 80 to 120 on a 3-month, 30%-vol stock leave 21% of the mass outside) was reported as "a probability density that does not add up to one". The tails are not missing: Breeden-Litzenberger prices them from the outer slopes. | `density_integral` is now the mass of the whole implied distribution (interior plus each tail, a tail counted only when it is not negative): 1 for quotes that respect the vertical-spread bounds, off 1 when a tail comes out negative. The interior figure is `interior_mass`, with a warning when over 5% lies outside the strikes. MN-EX-12, which asks for the mass between the outer slope midpoints, now keys on `interior_mass` (same answer as before). Tests run the calculation and evaluate FIN-MN-013 on its output: clear on a clean truncated chain, triggered when the lowest strike breaks the spread bound. |
| 3 | Medium | `rates.bond_analytics` | A given `price` was described as the clean price but was solved as the full price. Between coupon dates the yield came out wrong by the accrued interest over the duration: a 2.25-year 6% semi-annual bond quoted at 102.09 clean (5.00% yield) solved to 5.71%. | Accrued interest (straight line over the coupon period, no day count) is added to a given price before solving. The output adds `clean_price` and `accrued_interest`; `price` stays the full price, which the durations use. On a coupon date nothing changes. The fixed income module's note now says its prices are full prices. |
| 4 | Low | `valuation.dcf` | With `mid_year` and an exit multiple, the terminal value was discounted n - 0.5 years, as for a growth terminal value. An exit multiple prices a sale at the end of year n, so its present value was overstated by (1 + r)^0.5, about 4.9% of the terminal value at a 10% rate (Rosenbaum and Pearl, *Investment Banking*, ch. 3). | An exit-multiple terminal value is discounted a full n years; a growth terminal value keeps the mid-year timing (sweep 1's fix). Test added. |
| 5 | Low | Model-written calculations | A pack check settled by numbers from a model-written calculation produced a finding with no "model-written" label, while those numbers are labelled everywhere else (sweep 2 listed this as open). | `PackEvaluator` records which facts came from model-written results and the finding says "(from a model-written calculation: ...)". Tested-calculation findings are unchanged. |

### Handed to the pack audit threads

Written up in the project files (`questionme/audits/math-audit-pack-notes.md`):

* 23 checks ask for a fact under a different name from the one their own tested calculation
  outputs (for example FIN-TX-008 `good_faith_violations_12m` against
  `account.settlement_check`'s `max_violations_in_12_months`), so the review loop cannot
  take it from the calculation and falls back to the model reading it out of a 600-character
  evidence summary; another dozen are close but not the same quantity. Only the FI, MA, PP and
  MR packs have a test that enforces exact names.
* The backtesting knowledge misreads McLean and Pontiff (2016): returns are 26% lower out of
  sample and 58% lower after publication; "about a third" is the part attributed to
  publication.
* The infra knowledge says Let's Encrypt certificates last 90 days; the default falls to 64
  days on 10 February 2027.
* Regulatory facts checked and still current: FINRA Regulatory Notice 26-10, the 27 November
  2026 early close, Rule 605 (compliance 1 August 2026), circuit breakers and LULD, exercise
  by exception, COT and short-interest lags, Rule 10b-18, HSR and the 2023 Merger Guidelines,
  IRA drug pricing, EDGAR fair access, section 1256.

### Checked and sound

Options (generalized BSM, Black-76, CRR with escrowed dividends, implied vol, finite
differences, Taylor against full revaluation, no-arbitrage bounds), risk (VaR and ES,
Kupiec and Christoffersen, EVT, drawdown), backtest statistics (deflated Sharpe, PBO and CSCV,
Mertens Sharpe standard error, purging), statistics and probability (Wilson, multiple
testing, Newey-West, power, prior sensitivity, scoring rules and the Murphy decomposition,
Markov chains, tail dependence and copulas, gambler's ruin and martingale ruin), sizing
(Kelly, log growth, mean-variance with the Merton closed form, QP shadow prices, resampling),
Monte Carlo (antithetic and control variates, hedged P/L), rates and fixed income (TVM, rate
conventions, bootstrap, key rates, Ho-Lee, carry, constant-duration funds, credit triangle,
Merton, covenants), equities and valuation (Beneish, DCF, reverse DCF, EV bridge, WACC,
justified P/E, flows, sector and currency math), macro and policy (Fisher, fed funds futures,
base effects, Taylor rule, merger arbitrage, event study, tariffs), execution, regimes,
regression and time series. The model-written code path still runs only under OS isolation
with the static checks, the audit hook and labelled results.

### Notes, not changed

* `risk.var_es` scales the whole one-period figure by the square root of the horizon,
  including the mean (the documented square-root-of-time rule). Under independent normal
  returns the mean scales with the horizon itself; the difference is small at short horizons.
* `options.iv_by_strike` inverts with a European model, so implied vols of American options
  with early-exercise value (deep in-the-money puts) read slightly high; its output does not
  say so.
* At zero volatility the Black-Scholes warning says "Greeks are 0"; delta is the 0 or 1 of
  the payoff.

## Pass 2

An independent second pass, after pass 1 merged (#50). Method: re-checked every pass 1 fix
on merged main; fuzzed all 258 calculation examples (each number scaled by 0, -1, 1e-9,
1e-6, 0.5, 2, 10, 1e6 and 1e12, each list zeroed, made constant, negated, scaled by 1e12,
cut to two values and set to 1e300, with a 15-second cap per call); ran every constant-series
example looking for absurd outputs; built every exam family (192) with 30 seeds; re-read the
derivatives, probability, math and numerical methods, fixed income, macro, backtesting,
portfolio risk and valuation exam generators against the calculations that key them; and
probed the model-written code checks with every public, private and test module the allowed
libraries ship.

### Pass 1 fixes, verified

All held on merged main: rho against a finite difference in 300 random Black-Scholes cases
(r = q included) and Black-76 rho = -t x price; 100 random bonds (monthly to annual, 0.1 to
30 years) round-trip from clean price to yield within 1e-8, with DV01 matching modified
duration x price; the exit-multiple and growth DCF timings; FIN-MN-013 clear on a clean
truncated chain and triggered by a broken spread bound, run end to end from the calculation;
findings from model-written numbers labelled, tested ones not.

### Fixed

| # | Sev | Area | Finding | Fix |
| --- | --- | --- | --- | --- |
| 1 | Medium | Exam MA-EX-07, `macro.seasonal_check` | "Mostly seasonal" was keyed on the absolute seasonal share, so when the usual seasonal move ran against the latest change (share below -0.5, 35 of 400 seeds) the key said the season explained the change, when the change was news and larger after adjustment. The calculation's warning said the same ("explains much of this change"). | The key is share > 0.5; the warning separates a seasonal move with the change from one against it ("the seasonally adjusted change is larger than the raw one"). FIN-MA-008 keeps its absolute value on purpose: either sign means an unadjusted change misleads. |
| 2 | Low | Exam PS-EX-03, `stats.newey_west_tstat` | For a 20-day forward return sampled every other day, the key used 19 Newey-West lags (the horizon in days) where each observation overlaps only the next 9 (ceil(horizon / step) - 1), in about a third of the items. The calculation's `overlap_horizon` did not say which unit it counts. | The item keys the overlap in observations and states the rule; `overlap_horizon` says it counts sampling steps, with that example. |
| 3 | Low | `rates.bond_analytics` | Solving for the yield from a price crashed with `ZeroDivisionError` for long monthly bonds (a 30-year monthly bond at 95): the search started at -99% a period, where discount factors underflow to zero. An unreachable price gave a bare scipy error. | The search covers the yields the input accepts (-50% to 500%) and says so when no yield in that range fits the price. |
| 4 | Low | `stats.conditional_vs_base_rate` | Fisher's exact test ran for minutes on cell counts near 1e13 (the fuzz run stalled there), and loses precision beyond about 1e9. | Each count is capped at 100 million. |
| 5 | Low | Nine calculations | Degenerate inputs raised bare Python errors (division by zero, "math domain error", numpy shape errors) instead of a message a person can act on, against the registry's own rule: a zero strike (`options.expected_move`), step counts below 2 (`options.tree_convergence`), rows of unequal length (`risk.stress_correlation`), a constant series (`stats.tail_dependence`, `timeseries.cointegration`), a metric undefined in every window (`stats.window_sensitivity`), a negative ARIMA order, an effect too small for any sample size (`stats.power_analysis`, now no sample size and a warning), and a volatility below about 1e-4 in the touch probability (`options.risk_neutral_probability`, which overflowed). | Each raises a CalcError naming the problem, or returns no value with a warning. The touch probability adds its reflection term in logs; it matches the old formula to 4e-16 on 2,000 ordinary cases and gives 0 or 1 as the volatility goes to zero. |
| 6 | Low | `regression.ols`, `regression.factor_regression`, `stats.newey_west_tstat`, `regimes.regime_split`, `stats.window_sensitivity` | A constant series (a fixed daily accrual, a stale feed) has a rounding-error spread, which gave t-statistics and Sharpe ratios near 1e16; a check would read them as overwhelming significance. | A spread below 1e-9 of the values' size counts as none: the statistic is undefined (no value), and OLS says the fit is exact. |
| 7 | Low | Model-written code checks | The static check let model code import private modules and test suites, which hand out file access and reflection under names it did not know (`numpy.lib._datasource.open` reads any file; `pandas._testing`, `scipy.conftest`), and public modules re-export `operator`, `inspect`, `pathlib.Path`, `tempfile` and `webbrowser` (`numpy.ma.core.operator.attrgetter` steps around every attribute check). The OS layer still held in strict mode (private folders hidden, no writes outside scratch, no network or processes), so nothing private was reachable: this was the second layer only. | Imports written in model code may not name a private module or a test suite, and those names are refused as attributes. The runtime import hook keeps its old rule, because numpy's C code imports its private modules on the model code's behalf (`numpy._core._methods`); applying the new rule there broke the strict-sandbox test. |

Also added for the wave 2 pack audit: `process.decision_quality` outputs
`reviews_disagreeing`, the count its outcome-bias share is taken over, so FIN-OP-004 can ask
for enough disagreeing reviews before reading the share.

### Checked and sound

The 192 exam families built with 30 seeds each: no crash, no family ran out of retries, no
non-finite key. The keys of the derivatives, probability, math and numerical methods, fixed
income, macro, backtesting, portfolio risk and valuation exams match their prompts (for
example the QP budget multiplier is 2 x variance, as "for the objective w'Sw" implies; the fed
funds futures day count matches the effective-date convention; the expected-shortfall
constants are the normal ones; the fund recovery time is D x dy / (y0 + dy)).

### Notes, not changed

* `linalg.covariance_shrinkage`, `regression.factor_regression`, `timeseries.garch` and
  `timeseries.vol_clustering_test` still fail with library errors when values are near 1e300,
  where the libraries overflow internally. No market series is that large.
* Several statsmodels test modules write files into the working directory when they are
  imported (seen during the module scan): one more reason model code may not import them.
