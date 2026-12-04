# Multivariable calculus and approximation

Paraphrased notes. Each bullet cites its source.

- The gradient collects the first partial derivatives and points in the direction of steepest increase; the Hessian collects the second partials, and at a stationary point a positive-definite Hessian means a local minimum while an indefinite one means a saddle. [@apostol-1969] [@nocedal-wright-2006]
- A twice-differentiable function on a convex set is convex exactly when its Hessian is positive semi-definite there, and for a convex function every local minimum is global. [@boyd-vandenberghe-2004] [@nocedal-wright-2006, ch. 2]
- Lagrange multipliers turn an equality-constrained optimum into a stationary point of the Lagrangian; each multiplier is the rate at which the optimal value changes as its constraint is relaxed, a shadow price. [@apostol-1969] [@boyd-vandenberghe-2004]
- Taylor's theorem approximates a function near a point by its derivatives, with a remainder that grows with distance from that point, so first-order approximations hold only for small moves. [@apostol-1969] [@nocedal-wright-2006, ch. 2]
- Delta and gamma are the first two terms of a Taylor expansion of an option's value in the underlying price; delta-only or delta-gamma estimates can be poor for large moves or near expiry. [@hull-2021] [@jorion-2007] [@glasserman-2003, ch. 9]
- Duration is the first-order sensitivity of a bond's price to its yield and convexity the second-order term; for large yield changes a duration-only estimate misstates the price change, and adding convexity removes much of the error. [@hull-2021] [@tuckman-serrat-2011]
- Expected values over several variables are multiple integrals of the payoff against the joint density; without a closed form they are evaluated by quadrature in low dimension or Monte Carlo in high dimension. [@glasserman-2003] [@press-et-al-2007]
- The risk-neutral density of the underlying at expiry is the second derivative of the call price with respect to strike divided by the discount factor (multiplied by e^{rT}), so it can be estimated from option prices across strikes; quotes that allow butterfly arbitrage give negative densities. [@breeden-litzenberger-1978] [@hull-2021, Volatility smiles chapter, appendix]
