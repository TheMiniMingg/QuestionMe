"""SWEEP: take displayed liquidity up to the limit price across venues."""


def sweep(order, venues, send):
    remaining = order.qty
    for quote in venues.displayed(order.side, up_to=order.limit):
        take = min(remaining, quote.size)
        send(quote.venue.child(order, qty=take, price=quote.price))
        remaining -= take
        if remaining <= 0:
            break
