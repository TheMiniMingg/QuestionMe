# QQQ drawdown warning model

Gradient-boosted classifier that flags days when QQQ is likely to fall more than
5% within the next 10 trading days. When it fires, the plan is to move the
growth sleeve to cash.

Data as of 2026-11-15. Daily features 2010-2026 (`features.py`).

Label: 1 if the lowest close over the next 10 trading days is more than 5%
below today's close. About 3% of days are labelled 1.

Five-fold cross-validated accuracy: 97.4% (`results/cv.json`).

Live since May 2026: every alert and what I did is in `logs/alerts.csv`.
