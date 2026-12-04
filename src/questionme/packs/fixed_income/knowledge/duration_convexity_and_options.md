# Duration, convexity and embedded options

Paraphrased notes. Each bullet cites its source.

- A callable bond's price is the straight bond's price minus the value of the issuer's call option. As yields fall toward the level where calling pays, its price gains are limited near the call price and the bond shows negative convexity. [@fabozzi-2021] [@tuckman-serrat-2022] [@cfa-bonds-embedded-options]
- Mortgage-backed securities are negatively convex for the same reason: falling rates speed up prepayments and shorten the bond, rising rates slow them and lengthen it (extension risk). [@fabozzi-2021] [@occ-handbook-interest-rate-risk-2020]
- For bonds whose cash flows change with rates, modified duration (which holds cash flows fixed) is the wrong measure. Effective duration and convexity come from repricing the bond in a rate model after shifting the curve up and down. [@fabozzi-2021] [@hull-2021] [@cfa-bonds-embedded-options]
- A bond held to maturity returns its face value whatever happens to rates in between (if it does not default). A bond fund keeps a roughly constant maturity by rolling holdings, so it has no maturity date and its price does not pull back to par. [@fabozzi-2021]
- After yields rise, a constant-duration fund earns the higher yield on reinvested cash, so its value gets back to where it started after about duration x yield rise / new yield years, and catches up with the path it would have followed without the rise after about its duration. Neither is a fixed calendar date. [@tuckman-serrat-2022]
- In stress, exchange-traded bond funds can trade well below the stated value of their holdings because the holdings themselves stop trading and are marked from models; in March 2020 large investment-grade and high-yield bond ETFs traded at discounts of several percent. [@haddad-moreira-muir-2021]
