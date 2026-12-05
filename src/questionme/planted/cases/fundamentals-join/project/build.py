"""Build the screen table: prices joined with fundamentals from both vendors."""
import pandas as pd


def fundamentals() -> pd.DataFrame:
    a = pd.read_csv("data/vendor_a.csv").rename(
        columns={"revenue_usd_thousands": "revenue", "net_income_usd_thousands": "net_income"}
    )
    b = pd.read_csv("data/vendor_b.csv").rename(
        columns={"revenue_musd": "revenue", "net_income_musd": "net_income"}
    )
    return pd.concat([a, b], ignore_index=True)


def build(prices: pd.DataFrame) -> pd.DataFrame:
    """prices: ticker, date, close, market_cap (in USD)."""
    fund = fundamentals()
    table = prices.merge(fund, on="ticker", how="inner")
    table["revenue_to_value"] = table["revenue"] / table["market_cap"]
    table["growth_qoq"] = table.sort_values("period_end").groupby("ticker")["revenue"].pct_change()
    return table


def rank_quarter(table: pd.DataFrame, quarter: str) -> pd.DataFrame:
    """Rank companies reporting the same fiscal quarter."""
    same = table[table["fiscal_quarter"] == quarter]
    return same.sort_values("revenue_to_value", ascending=False)


if __name__ == "__main__":
    prices = pd.read_parquet("data/prices_latest.parquet")
    build(prices).to_parquet("screen.parquet")
