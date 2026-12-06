"""Turn a parent order into child orders."""
from router.legacy import repeat_until_filled
from router.sweep import sweep

FLAG_BIT_7 = 1 << 7
USE_SWEEP = True  # new in this release


def route(order, venues, send):
    if order.flags & FLAG_BIT_7:
        if USE_SWEEP:
            return sweep(order, venues, send)
        return repeat_until_filled(order, venues, send)
    return venues.best(order).send_child(order)
