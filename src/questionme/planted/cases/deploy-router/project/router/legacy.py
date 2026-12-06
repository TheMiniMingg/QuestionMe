"""Retired 2021. Kept for reference."""


def repeat_until_filled(order, venues, send):
    """Send child orders until the parent's quantity is reached."""
    while True:
        send(venues.best(order).child(order, qty=order.qty))
