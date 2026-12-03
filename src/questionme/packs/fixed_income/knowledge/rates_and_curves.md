# Rates, curves and how they move

Paraphrased notes. Each bullet cites its source. Rate conventions, discounting and bootstrapping are in the math core pack (domain 30); this file covers how curves move and what that means for a position.

- Most of the variation in Treasury returns is explained by three factors: a level shift, a change in slope (steepening or flattening) and a change in curvature. Level explains the most, but slope and curvature still move positions that are hedged only for level. [@litterman-scheinkman-1991]
- Modified duration and DV01 measure exposure to a parallel shift only. Key rate durations bump one point of the curve at a time, so a portfolio can be duration-neutral overall and still lose money when the curve twists. [@ho-1992] [@tuckman-serrat-2022]
- Barbells and bullets with the same duration react differently to a steepening or flattening, and the barbell carries more convexity. [@fabozzi-2021] [@tuckman-serrat-2022]
- Forward rates are not unbiased forecasts of future rates: long-maturity forward rates carry information about expected returns, and the slope of the curve has historically predicted excess bond returns rather than the rate changes the pure expectations hypothesis implies. [@fama-bliss-1987] [@campbell-shiller-1991]
- Long yields include a term premium that changes over time and can be estimated from the cross-section of yields, so a move in the 10-year yield is not all a change in expected policy rates. [@adrian-crump-moench-2013]
- Carry and roll-down are the return a bond earns if the curve does not move. Comparing that return with the rise in yield that would wipe it out over the holding period shows how much protection it really gives. [@tuckman-serrat-2022]
- A real yield discounts real cash flows and a nominal yield discounts nominal cash flows; the two are linked by expected inflation (the Fisher relation), and mixing them misvalues a stream, by more the longer it runs and the higher inflation is. [@brealey-myers-allen-2020] [@fabozzi-2021]
- The gap between nominal and inflation-linked Treasury yields (breakeven inflation) also contains liquidity and risk premia, and inflation-linked bonds have at times traded cheap to nominal bonds after inflation swaps are used to match their cash flows. [@fleckenstein-longstaff-lustig-2014]
