"""12-1 month momentum and the monthly holdings it picks."""
import pandas as pd

LOOKBACK = 252  # trading days in 12 months
SKIP = 21       # leave out the most recent month
TREND = 200     # only hold names above their 200-day average


def momentum(closes: pd.DataFrame) -> pd.DataFrame:
    """Return from 12 months ago to 1 month ago, for every day and symbol."""
    return closes.shift(SKIP) / closes.shift(LOOKBACK) - 1


def holdings(closes: pd.DataFrame, top_fraction: float = 0.10) -> pd.DataFrame:
    """1/N weights on the top decile of names in an uptrend, set on each month's
    last trading day and carried until the next one."""
    mom = momentum(closes)
    trend = closes.rolling(TREND).mean()
    month_ends = closes.groupby(closes.index.to_period("M")).tail(1).index
    weights = pd.DataFrame(0.0, index=closes.index, columns=closes.columns)
    for day in month_ends:
        uptrend = closes.loc[day] > trend.loc[day]
        ranks = mom.loc[day][uptrend].rank(ascending=False, pct=True)
        picks = ranks[ranks <= top_fraction].index
        if len(picks):
            weights.loc[day, picks] = 1.0 / len(picks)
    weights = weights.where(weights.index.isin(month_ends)).ffill().fillna(0.0)
    return weights
