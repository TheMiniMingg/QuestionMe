"""Trend rule on front-month crude: long when the 50-day average is above the 200-day."""
import pandas as pd


def daily_returns(front: pd.DataFrame) -> pd.Series:
    return front["settle"].pct_change().fillna(0.0)


def signal(front: pd.DataFrame) -> pd.Series:
    px = front["settle"]
    return (px.rolling(50).mean() > px.rolling(200).mean()).astype(float).shift(1).fillna(0.0)


def backtest(front: pd.DataFrame) -> pd.Series:
    return signal(front) * daily_returns(front)


if __name__ == "__main__":
    front = pd.read_csv("data/cl_front.csv", index_col=0, parse_dates=True)
    pnl = backtest(front)
    print("annual return", round(pnl.mean() * 252, 3))
