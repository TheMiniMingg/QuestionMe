# Events, volatility crush and what option prices imply

Paraphrased notes. Each bullet cites its source.

- Implied volatility of options spanning a scheduled earnings release rises ahead of the announcement and falls sharply after it, as the event's uncertainty resolves. [@patell-wolfson-1979] [@dubinsky-et-al-2019]
- Option prices embed a separate jump risk for earnings dates; that event volatility can be estimated from the term structure of implied volatility and is large compared with ordinary daily volatility. [@dubinsky-et-al-2019] [@patell-wolfson-1979]
- A long option bought before an event can lose money even when the stock moves in the expected direction, if the move is smaller than the one priced in and implied volatility falls back after the event. [@patell-wolfson-1979] [@hull-2021]
- The risk-neutral probability distribution of the underlying can be read from the second derivative of call prices with respect to strike. [@breeden-litzenberger-1978] [@hull-2021, Volatility smiles chapter, appendix]
- Risk-neutral probabilities differ from real-world probabilities because they include the market's price of risk; estimated real-world densities differ from option-implied ones in a way consistent with risk aversion. [@bliss-panigirtzoglou-2004] [@jackwerth-2000]
- N(d2) in the Black-Scholes formula is the risk-neutral probability that a call finishes in the money; it is not a forecast of the real-world probability. [@hull-2021] [@bliss-panigirtzoglou-2004]
- Gamma of an at-the-money option grows as expiry approaches, so delta and profit and loss change faster for the same move in the underlying in the final days. [@hull-2021] [@natenberg-2015]
- Index implied volatility has on average exceeded the volatility later realised (the variance risk premium), so option buyers pay a premium on average and delta-hedged long option positions have lost money on average; an implied move is a priced forecast, not an unbiased one. [@carr-wu-2009] [@bakshi-kapadia-2003]
