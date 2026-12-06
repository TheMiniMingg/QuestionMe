# Note pricer

My bank offered a one-year note on ZZQT paying an 11% coupon. If ZZQT ever
trades at or below 70% of its starting price during the year, I take the loss at
maturity (a knock-in put). This prices the put to see whether 11% is fair.

Data as of 2026-11-10. Spot 84.20, one-year at-the-money implied volatility
31%, rate 4.1%, no dividend.

```
python pricer.py
```

Output (`run-2026-11-10.txt`): fair coupon 9.8% +/- 0.1% (16,000 paths). The bank
pays 11%, so the note looks worth buying.
