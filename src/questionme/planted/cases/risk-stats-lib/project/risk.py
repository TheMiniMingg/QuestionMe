"""Weekly risk numbers for the book."""
import numpy as np
import pandas as pd

WEEKS = 60
HEDGE_NAMES = 20


def covariance(returns: pd.DataFrame) -> pd.DataFrame:
    """Covariance of weekly returns. Uses every pair of positions over the weeks
    both have data, so new positions are included."""
    return returns.tail(WEEKS).cov(min_periods=8)


def min_variance_weights(cov: pd.DataFrame) -> pd.Series:
    """Fully invested minimum-variance weights: inv(C) 1 / (1' inv(C) 1)."""
    inv = np.linalg.inv(cov.values)
    ones = np.ones(len(cov))
    w = inv @ ones / (ones @ inv @ ones)
    return pd.Series(w, index=cov.index)


def one_day_var(daily_pnl: pd.Series, level: float = 0.99) -> float:
    """Historical one-day Value at Risk from the last 250 days of P&L."""
    return float(-np.quantile(daily_pnl.tail(250), 1 - level))


def main() -> None:
    weekly = pd.read_csv("data/weekly_returns.csv", index_col=0, parse_dates=True)
    cov = covariance(weekly)
    hedge = min_variance_weights(cov)
    pnl = pd.read_csv("data/daily_pnl.csv", index_col=0, parse_dates=True)["pnl"]
    print("hedge weights (largest):", hedge.abs().sort_values().tail(5).round(2).to_dict())
    print("hedge variance:", float(hedge @ cov.values @ hedge))
    print("one-day 99% VaR:", round(one_day_var(pnl)))


if __name__ == "__main__":
    main()
