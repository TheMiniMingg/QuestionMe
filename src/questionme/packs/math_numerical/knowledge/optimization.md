# Optimization and portfolio construction

Paraphrased notes. Each bullet cites its source.

- Linear programs, convex quadratic programs and convex problems in general can be solved reliably to global optimality, and duality supplies a certificate of how close a solution is. [@boyd-vandenberghe-2004] [@nocedal-wright-2006]
- Every optimisation problem has a dual whose value bounds the primal; under conditions such as Slater's the bound is tight (strong duality), and the Karush-Kuhn-Tucker conditions then characterise the optimum. [@boyd-vandenberghe-2004] [@nocedal-wright-2006, ch. 12]
- Gradient methods step along the negative gradient, and their speed depends on the step size and the problem's conditioning; Newton and quasi-Newton methods use curvature for faster local convergence. [@nocedal-wright-2006] [@boyd-vandenberghe-2004, ch. 9]
- On non-convex problems local methods find local minima that depend on the starting point, and a solver's success flag means its stopping test was met, not that the global optimum was found. [@nocedal-wright-2006] [@boyd-vandenberghe-2004, ch. 1]
- Markowitz framed portfolio choice as a trade-off between expected return and variance; with only a budget constraint the efficient frontier has a closed form. [@markowitz-1952] [@merton-1972]
- Mean-variance optimisers act as estimation-error maximisers: they overweight assets whose expected returns are overestimated and whose risks are underestimated. [@michaud-1989] [@chopra-ziemba-1993]
- Optimal mean-variance weights are highly sensitive to small changes in the expected returns fed in. [@best-grauer-1991] [@chopra-ziemba-1993]
- No-short-sale constraints on minimum-variance portfolios act like shrinking the covariance matrix and can lower out-of-sample risk even when the constraint is wrong in the population. [@jagannathan-ma-2003] [@demiguel-et-al-2009-norms]
