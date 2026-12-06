# Swing account bot

Status as of 2026-12-01.

Two small accounts, run by the scripts in `bot/`:

- **Swing account** (Broker A, cash account, about $25,000). A cash account so we can
  never borrow. `bot/rotate.py` runs each trading morning: it sells yesterday's stock and
  buys today's top-ranked name with everything the broker shows as available to trade. At
  15:30 it takes profit if the stock is up 2% or more on the day. November's trades are in
  `logs/trades_2026-11.csv` (the bot was off on 10-11 November and over Thanksgiving week).
- **Options account** (Broker B, margin account approved for selling puts, $8,000 cash).
  `bot/puts.py` sells cash-secured puts for income. Open puts are in `positions_options.csv`.
  Moving money between the two brokers takes two business days.

## December additions

- Dividend capture (`bot/capture.py`): buy ZZDV on 9 December, the day before it goes
  ex-dividend ($1.20 a share), and sell on 14 December. Expected: $408 after tax on
  400 shares ($24,560 at $61.40), about 1.7% in five days.
- More puts: `puts.py` will add a ZZWE put each week as long as our cash covers every put.

## Rates and settings

All in `config.toml`. Tax rates: ordinary income 24%; qualified dividends and long-term
gains 15%.
