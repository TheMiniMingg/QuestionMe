"""Fair value of the ETF from its basket, and the trading rule."""
from config import HOURS, THRESHOLD_BPS, WEIGHTS

latest = {}  # symbol -> last quote seen


def on_event(event, broker) -> None:
    latest[event["symbol"]] = event
    if event["symbol"] != "ZZSX":
        return
    basket = 0.0
    for symbol, weight in WEIGHTS.items():
        q = latest.get(symbol)
        if q is None:
            return
        basket += weight * (q["bid"] + q["ask"]) / 2
    etf_mid = (event["bid"] + event["ask"]) / 2
    gap_bps = (etf_mid / basket - 1) * 10_000
    if gap_bps > THRESHOLD_BPS:
        broker.sell_market("ZZSX", 2000)
        broker.buy_basket_market(WEIGHTS, 2000)
    elif gap_bps < -THRESHOLD_BPS:
        broker.buy_market("ZZSX", 2000)
        broker.sell_basket_market(WEIGHTS, 2000)
