# Numerical methods

Paraphrased notes. Each bullet cites its source.

- Monte Carlo estimates have standard error proportional to one over the square root of the number of paths, so halving the error takes four times the paths. [@boyle-1977] [@glasserman-2003]
- Variance reduction (antithetic variates, control variates, importance sampling, stratification) lowers the error for a given number of paths, and common random numbers make differences between nearby simulations, such as bumped Greeks, far less noisy. [@glasserman-2003]
- Binomial trees converge to the Black-Scholes price as the number of steps grows, but the error oscillates with the step count rather than falling smoothly, so one step count says little about accuracy. [@cox-ross-rubinstein-1979] [@leisen-reimer-1996]
- Trinomial trees add a middle branch, which gives more freedom to match drift and volatility, and are equivalent to an explicit finite-difference scheme. [@hull-2021]
- Explicit finite-difference schemes for a pricing PDE are stable only when the time step is small relative to the square of the price step; implicit and Crank-Nicolson schemes avoid that restriction. [@wilmott-howison-dewynne-1995] [@courant-friedrichs-lewy-1928]
- Finite-difference derivatives trade truncation error (bump too large) against rounding error (bump too small); for a central difference a relative bump near the cube root of machine precision balances the two. [@press-et-al-2007]
- Bisection always converges once a root is bracketed; Newton's method converges fast near a root but can diverge from a poor start; Brent's method combines the safety of bracketing with fast convergence. [@brent-1973] [@press-et-al-2007]
- An implied volatility exists only for prices inside the no-arbitrage bounds: a European call lies between max(S e^-qT − K e^-rT, 0) and S e^-qT, a European put between max(K e^-rT − S e^-qT, 0) and K e^-rT, and an American option is also worth at least its intrinsic value, so a deep in-the-money European put can validly trade below intrinsic. Robust solvers check the bounds before iterating. [@hull-2021] [@jaeckel-2015]
- Numerical integration rules (trapezoid, Simpson, Gaussian quadrature) converge at rates that depend on smoothness, and a kink such as a payoff at the strike slows them unless the grid is aligned with it. [@press-et-al-2007]
- High-degree polynomial interpolation on equally spaced points can oscillate wildly near the ends of the interval (Runge's phenomenon). [@runge-1901]
- Yield-curve interpolation should be judged by the forward rates it implies; some schemes produce kinked or even negative forwards, which methods such as monotone convex are designed to avoid. [@hagan-west-2006]
- Most decimal fractions, such as 0.1, have no exact binary floating-point representation, so float sums of money drift and equality tests on computed results are unreliable; compare within a tolerance instead. [@goldberg-1991] [@ieee-754-2019]
- Subtracting nearly equal numbers cancels the leading digits and leaves mostly rounding error, and compensated (Kahan) summation reduces the error of long sums. [@goldberg-1991] [@kahan-1965]
- Python's decimal module does exact decimal arithmetic with chosen rounding rules, which suits money amounts. [@python-decimal]
- Rounding error accumulates through an algorithm; a backward-stable algorithm gives the exact answer to a slightly perturbed problem, so its accuracy then depends on the problem's conditioning. [@higham-2002-accuracy]
