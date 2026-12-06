# Volatility surface and rich/cheap screen

Builds an implied volatility surface for each stock from end-of-day option
data, then flags options whose implied volatility is far above (rich) or below
(cheap) the fitted surface. I sell the rich ones and buy the cheap ones.

Data as of 2026-11-13. The checked-in file is the ZZAP slice of the evening
export (`data/quotes_2026-11-13.csv`). ZZAP closed at 148.20 and pays a
quarterly dividend of $1.30 (about 3.5% a year); the next ex-dividend
date is 2026-12-04.
