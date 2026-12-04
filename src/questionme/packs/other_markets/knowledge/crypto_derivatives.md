# Perpetual futures and venues

Paraphrased notes. Each bullet cites at least two independent sources that agree; each was read for the wave 3 audit (docs/audits/packs-wave3.md).

- Perpetual futures have no expiry; instead longs and shorts exchange periodic funding payments, set from the gap between the contract and the spot price (longs pay shorts when the contract trades above spot), which keeps the contract near spot. [@he-manela-ross-vonwachter-2022] [@ackerer-hugonnier-jermann-2026]
- The premium of crypto futures and perpetuals over spot has at times been very large (futures carry up to about 60% a year), driven by trend-chasing small investors and scarce arbitrage capital, though the gaps have shrunk over time; carrying a position can cost or earn a material return, and high carry has preceded crashes. [@schmeling-schrimpf-todorov-2023] [@he-manela-ross-vonwachter-2022]
- Crypto prices have differed across exchanges, much more across countries than within them because capital does not move freely between them, though these gaps shrank greatly from 2018. [@makarov-schoar-2020] [@crepelliere-pelster-zeisberger-2023]
