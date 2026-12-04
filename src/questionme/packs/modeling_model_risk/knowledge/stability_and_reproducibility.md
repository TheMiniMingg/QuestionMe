# Parameter stability and reproducibility

Paraphrased notes. Each bullet cites its source.

- Model parameters can shift at unknown dates (structural breaks); tests for instability with an unknown break date exist and should be run before treating parameters as constant. [@andrews-1993] [@hansen-2001-structural-break]
- A change in an estimate between two fits means little unless it is large against the standard error of the difference, which a test for the equality of the two coefficients uses; taking the latest fit each time chases sampling noise. [@paternoster-et-al-1998] [@clogg-petkova-haritou-1995] [@casella-berger-2002]
- Computational results should be reproducible: record the exact code, inputs, parameters and random seeds, and avoid manual steps, so the same inputs give the same outputs. [@sandve-et-al-2013] [@stodden-et-al-2016]
- Floating-point sums depend on the order of operations, so parallel or reordered computations can differ in the last digits; comparisons need tolerances, not equality. [@goldberg-1991] [@python-floating-point-tutorial]
