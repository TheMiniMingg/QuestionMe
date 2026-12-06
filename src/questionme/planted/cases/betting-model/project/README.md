# edge-finder

My model for basketball sides, same-game parlays and long-dated prediction
markets. It compares my probabilities with the market's and flags any bet
where I am at least 2 points more confident than the market.

- `edge.py`: removes the bookmaker's margin from both sides' odds to get the
  market's fair probability, and flags a side when my probability beats it
  by 2 points or more.
- `parlay.py`: prices same-game parlays from my single-leg probabilities and
  flags parlays the book offers at longer odds than my fair price.
- `markets.py`: flags prediction-market contracts where my probability is
  above the price. Near-certain contracts with a small edge are my favourite:
  a 2-point edge on a 94-cent contract is close to free money.
- I judge the model by closing line value: whether the odds I took were
  better than the final odds before the game.

Bankroll $20,000; spare cash sits in a money-market fund paying 3.6%.
Status as of 2026-11-30: the last run is in `out/flags_2026-11-29.csv`.
