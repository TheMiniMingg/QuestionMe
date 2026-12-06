# kelly-sizer

Position sizing for my breakout system. Every trade has a fixed stop and a
target the same distance away, so a win pays 1R and a loss costs 1R.

Backtest (2019-2025, 120 trades): 58% winners. With a 1:1 payoff the Kelly
fraction is p - q/b = 0.58 - 0.42 = 0.16, so each trade risks 16% of the
account at the stop.

Expected profit per trade at full Kelly: 0.16 x (0.58 - 0.42) = +2.56%.
Over the ~100 trades I take in a year that compounds to 1.0256^100, about
12.5 times the starting account.

## Modes

- **normal**: full Kelly, 16% risked per trade.
- **turbo**: for weeks when the setup is especially strong, 2x Kelly. This
  doubles the expected profit per trade to +5.12%.
- **recovery**: after a losing trade the next one is 1.5x larger (up to 4x),
  so a single win makes back the loss.

Status as of 2026-11-30: running on paper since October; going live with
$40,000 in December.
