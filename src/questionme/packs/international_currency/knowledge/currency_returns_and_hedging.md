# Currency in returns and hedges

Paraphrased notes. Each bullet cites at least two independent sources that agree; each was read for the wave 3 audit (docs/audits/packs-wave3.md).

- A foreign asset's return in the investor's currency compounds the local return with the currency's return: (1 + local return) x (1 + currency return) - 1, so currency moves add to or offset the local result. [@rba-baker-wong-2009] [@spdji-index-math]
- Covered interest parity says the forward rate equals spot adjusted by the two currencies' interest-rate differential, so hedging a currency with forwards earns or pays roughly that differential. [@borio-et-al-2016] [@du-tepper-verdelhan-2018]
- Since the 2007-08 crisis covered interest parity has failed persistently for major currencies, in deviations not explained by credit risk or transaction costs, so hedging costs can differ from the pure interest-rate differential. [@borio-et-al-2016] [@du-tepper-verdelhan-2018]
- Whether hedging lowers risk depends on how the currency moves with the assets: for foreign bonds full hedging has been close to optimal, while for equities the answer depends on each currency's correlation with stock markets; over one long sample the US dollar, euro and Swiss franc moved against world equities, so leaving them unhedged lowered equity risk. [@campbell-et-al-2010] [@schmittmann-2010]
- Firms' measured exchange-rate exposure is smaller than their foreign sales suggest, because they pass part of currency moves into prices and offset much of the rest with costs in the same currencies and with financial hedges. [@bartram-brown-minton-2010] [@bodnar-dumas-marston-2002]
