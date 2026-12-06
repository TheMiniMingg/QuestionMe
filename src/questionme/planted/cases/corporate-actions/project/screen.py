"""Monthly yield-and-reversal screen and its backtest."""

import pandas as pd

MIN_PRICE = 5.0
TOP_N = 3

prices = pd.read_csv("data/prices.csv", parse_dates=["date"])
divs = pd.read_csv("data/dividends.csv", parse_dates=["ex_date"])

close = prices.pivot(index="date", columns="symbol", values="close")
adj = prices.pivot(index="date", columns="symbol", values="adj_close")


def trailing_dividends(asof: pd.Timestamp) -> pd.Series:
    window = divs[(divs["ex_date"] > asof - pd.DateOffset(years=1)) & (divs["ex_date"] <= asof)]
    return window.groupby("symbol")["amount"].sum()


def picks(asof: pd.Timestamp) -> pd.DataFrame:
    i = close.index.get_loc(asof)
    last_month = close.iloc[i] / close.iloc[i - 1] - 1
    yld = (trailing_dividends(asof) / close.loc[asof]).reindex(close.columns).fillna(0.0)
    eligible = adj.loc[asof] >= MIN_PRICE
    table = pd.DataFrame({"yield": yld, "last_month": last_month})[eligible]
    table["score"] = table["yield"].rank() + (-table["last_month"]).rank()
    return table.sort_values("score", ascending=False)




def backtest(start: str = "2024-02-29") -> pd.Series:
    """Equal-weight the top picks each month-end and hold them for the next month."""
    returns = close.pct_change()
    dates = close.index[close.index >= pd.Timestamp(start)]
    monthly = []
    for d, nxt in zip(dates[:-1], dates[1:]):
        chosen = picks(d).index[:TOP_N]
        monthly.append(returns.loc[nxt, chosen].mean())
    return pd.Series(monthly, index=dates[1:])


if __name__ == "__main__":
    asof = close.index[-1]
    t = picks(asof)
    print(t.round(3).to_string())
    print("buy:", ", ".join(t.index[:TOP_N]))
    bt = backtest()
    years = len(bt) / 12
    print(f"backtest: {(1 + bt).prod() ** (1 / years) - 1:+.1%} a year over {len(bt)} months")
