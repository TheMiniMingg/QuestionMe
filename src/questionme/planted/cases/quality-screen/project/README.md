# Quality screen

Monthly screen for "quality compounders" among ten mid-cap companies I
follow. It ranks them on three measures from the last two annual reports
(`data/fundamentals.csv`, amounts in $ millions) and I buy the top three in
equal weights.

1. **Adjusted operating margin**: operating income before stock-based
   compensation, divided by revenue. Stock-based pay is a non-cash expense,
   so leaving it out shows the real earning power of the business.
2. **Earnings growth**: net income, fiscal 2025 over 2024.
3. **Return on equity**: 2025 net income over average equity of the two
   years.

Each measure is turned into a z-score and the three are averaged.

Buy list as of 2026-11-30 (`python screen.py`): ZZQB, ZZQC, ZZQA.
