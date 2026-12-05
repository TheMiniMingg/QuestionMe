"""History of the volatility hedge sleeve, 2012-2025."""
import pandas as pd

ETN_WEIGHT = 0.05


def hedge_returns(vix: pd.Series) -> pd.Series:
    """Monthly return of the ETN sleeve, from the VIX index."""
    monthly = vix.resample("ME").last()
    return monthly.pct_change().dropna()


def portfolio(stocks: pd.Series, vix: pd.Series) -> pd.Series:
    h = hedge_returns(vix)
    s = stocks.resample("ME").last().pct_change().dropna()
    return (1 - ETN_WEIGHT) * s + ETN_WEIGHT * h.reindex(s.index).fillna(0.0)


if __name__ == "__main__":
    data = pd.read_csv("data/daily.csv", index_col=0, parse_dates=True)
    sleeve = hedge_returns(data["vix"])
    print("sleeve annual return", round(float((1 + sleeve).prod() ** (12 / len(sleeve)) - 1), 3))
