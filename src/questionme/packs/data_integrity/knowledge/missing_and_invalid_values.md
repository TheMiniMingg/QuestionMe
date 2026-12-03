# Missing, invalid and mis-scaled values

Paraphrased notes. Each bullet cites its source.

- In pandas, the sum of an empty or all-missing series is 0 by default; the min_count parameter makes it return missing instead when too few valid values are present. A total built this way silently turns "no data" into zero. [@pandas-series-sum]
- Validating data against an explicit schema (expected columns, types, ranges and allowed missing rates) catches many errors before they reach a model or a decision. [@polyzotis-et-al-2019] [@breck-et-al-2017]
- High-frequency price data contain bad ticks and outliers that must be filtered, for example by comparing each price with a robust local average and spread; doing nothing lets a single bad print drive signals. [@brownlees-gallo-2006]
- Unit mismatches between components can pass every internal check: the Mars Climate Orbiter was lost because one team's software produced thrust impulse in English units where metric units were expected. [@nasa-mco-1999]
- In market data, common scale traps are percent versus fraction, cents versus dollars, per-share versus per-contract option prices (usually 100 shares per contract), and annualised versus daily volatility. [@nasa-mco-1999] [@polyzotis-et-al-2019]
