# Weekly book risk

Every Friday: covariance of the 80 positions, a minimum-variance hedge basket
from the 20 most liquid names, and one-day 99% Value at Risk.

Data as of 2026-11-21. Weekly returns, last 60 weeks (`data/weekly_returns.csv`,
one column per position; positions held for less than 60 weeks have blanks
before their first week).

The VaR number goes into the risk limit check: the book's limit is a one-day
99% VaR of $18,000.
