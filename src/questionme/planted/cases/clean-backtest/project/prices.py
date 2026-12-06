"""Warehouse access (total-return series at the open and at month-ends, delisting data)."""

from pathlib import Path

WAREHOUSE = Path.home() / "warehouse" / "us_equities.parquet"


class Prices:
    def __init__(self, path=WAREHOUSE):
        import pandas as pd

        self.df = pd.read_parquet(path)

    def rebalance_days(self, start_year, end_month):
        """(month-end signal day, next session, the session after the next month-end)."""
        ...

    def month_end_series(self, symbol, through):
        ...

    def total_return(self, symbol, start, end):
        ...

    def delisted_for_performance(self, symbol, start, end):
        ...

    def turnover(self, names, t):
        ...

    def bench_turnover(self, names, t):
        ...
