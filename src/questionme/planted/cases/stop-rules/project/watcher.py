"""Watch open positions during the day and enforce the stops."""
import time

from broker import cancel, last_trade, place_market_sell, positions

POLL_SECONDS = 1


def run() -> None:
    while True:
        for pos in positions():
            price = last_trade(pos.symbol)
            if price is not None and price <= pos.stop:
                cancel(pos.symbol)
                order = place_market_sell(pos.symbol, pos.shares)
                while order.status == "rejected":
                    time.sleep(POLL_SECONDS)
                    order = place_market_sell(pos.symbol, pos.shares)
        time.sleep(POLL_SECONDS)
