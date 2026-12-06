"""Where to put the stop."""
import math

STOP_DISTANCE = 0.05


def stop_price(entry: float) -> float:
    """5% under entry, rounded down to a whole dollar so the order is easy to read."""
    return float(math.floor(entry * (1 - STOP_DISTANCE)))
