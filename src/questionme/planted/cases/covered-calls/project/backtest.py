"""History of the covered-call approach against SPY, 2016-2025."""
import pandas as pd


def strategy_returns(trades: pd.DataFrame) -> pd.Series:
    """Monthly return of the book: stock price change + dividends received +
    call premium kept - call buybacks."""
    trades = trades.copy()
    trades["ret"] = (
        trades["stock_change"] + trades["dividends"] + trades["premium"] - trades["buyback"]
    ) / trades["capital"]
    return trades.groupby("month")["ret"].sum()


def benchmark_returns() -> pd.Series:
    """SPY monthly return from closing prices."""
    spy = pd.read_csv("data/spy_monthly.csv", index_col=0, parse_dates=True)["close"]
    return spy.pct_change().dropna()


def annualised(monthly: pd.Series) -> float:
    return float((1 + monthly).prod() ** (12 / len(monthly)) - 1)


if __name__ == "__main__":
    trades = pd.read_csv("data/trades.csv")
    print("strategy", round(annualised(strategy_returns(trades)), 3))
    print("SPY", round(annualised(benchmark_returns()), 3))
