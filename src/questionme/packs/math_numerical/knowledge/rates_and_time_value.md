# Interest-rate and time-value math

Paraphrased notes. Each bullet cites its source. Bond markets, credit and the rates market itself belong to the fixed income domain (15).

- The value of a rate depends on its compounding frequency: a rate R_m compounded m times a year and a continuously compounded rate R_c are linked by R_c = m ln(1 + R_m/m). [@hull-2021] [@luenberger-2014]
- Discount factors turn future cash flows into present values; with continuous compounding the factor for time T is exp(−R_c T). [@hull-2021] [@luenberger-2014]
- Day count conventions (actual/360, actual/365, 30/360 and others) define the year fraction a rate applies to, so the same quoted rate earns different interest under different conventions. [@isda-2006-definitions] [@hull-2021]
- An annuity paying C per period for n periods at rate r per period is worth C(1 − (1 + r)^−n)/r, and a perpetuity paying C forever is worth C/r. [@brealey-myers-allen-2020] [@luenberger-2014]
- Yield to maturity is the single discount rate that equates a bond's price with its cash flows; it is found by root finding and implicitly assumes coupons are reinvested at that same rate. [@hull-2021] [@brealey-myers-allen-2020]
- Zero rates are bootstrapped from instruments of increasing maturity, each solving for one new discount factor, and the interpolation between nodes determines the forward rates. [@hull-2021] [@hagan-west-2006]
- For a small parallel yield change the percentage price change is about minus modified duration times the change, and convexity adds the second-order term. [@hull-2021] [@luenberger-2014] [@tuckman-serrat-2011]
