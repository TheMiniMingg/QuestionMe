# Flow signals sleeve

Notes as of 2026-12-01.

A small US equity sleeve ($12 million) that combines three signals about who is buying.
We plan to raise it to $30 million at the 2026-12-31 rebalance.

## Signal 1: follow the funds

Each quarter we buy the ten stocks that the 25 managers we track added to most, and hold
them for the quarter. `follow.py` builds the list from `data/fund_adds.csv` (the managers'
quarterly holdings reports; the last four quarters are in this folder, the full history is
in the warehouse).

Backtest 2016-2025 (`results/follow_funds.csv`): +15.1% a year against +10.0% for the
equal-weight universe, beating it in every year.

## Signal 2: retail survey

`sentiment.py` reads the weekly retail investor survey (`data/survey.csv`). When the
bull-bear spread falls below -20 we add benchmark exposure worth 20% of the sleeve for
13 weeks. Extreme pessimism marks lows; `notes.md` has the three times since 2016 it
called the bottom.

## Signal 3: buyback support

`buyback.py` overweights stocks whose board has just authorised repurchases worth more
than 10% of the company's market value. The company will be taking that much stock off
the market, so there is a steady buyer under the price for the next quarter.
Current names: ZZRB (12.1%) and ZZTL (11.7%), from `data/buybacks.csv`.

## Running it

    python sleeve.py            # target weights for the next rebalance
    python follow.py --backtest # needs the warehouse prices (prices.py)
