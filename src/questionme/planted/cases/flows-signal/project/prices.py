"""Daily closes from the warehouse (not in this folder)."""

from datetime import timedelta
from pathlib import Path

WAREHOUSE = Path.home() / "warehouse" / "daily_closes.csv"


class WarehousePrices:
    def __init__(self, path=WAREHOUSE):
        import csv

        self.close = {}
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                self.close[(r["symbol"], r["date"])] = float(r["close"])

    def on_or_before(self, symbol, day):
        for back in range(7):
            key = (symbol, (day - timedelta(days=back)).isoformat())
            if key in self.close:
                return self.close[key]
        raise KeyError((symbol, day))

    def forward_return(self, symbol, start, days):
        return self.on_or_before(symbol, start + timedelta(days=days)) / self.on_or_before(symbol, start) - 1
