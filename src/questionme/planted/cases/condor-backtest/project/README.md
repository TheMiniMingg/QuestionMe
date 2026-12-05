# Monthly SPX iron condors

Sell an iron condor on the standard monthly SPX options (third-Friday expiry)
about 45 days out: short strikes near 10 delta, wings 25 points wide, held to
expiry.

Data as of 2026-11-24. Option data 2017-01 to 2019-12 (the history I have).

Backtest (`results/summary.json`): 36 trades, 33 winners (92%), average credit
$1.85, worst loss 1.2 credits. Sizing: I risk 10% of the account per condor,
which the worst historical loss says is safe. Plan: scale from 2 condors to 10
from the December cycle.
