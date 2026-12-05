"""Entry rule: short at the open of the first down day after the run-up."""

FIRST_DOWN_DAY_DROP = 0.10  # yesterday's close at least 10% under the day before


def should_enter(prev_close: float, prev_prev_close: float) -> bool:
    return prev_close <= prev_prev_close * (1 - FIRST_DOWN_DAY_DROP)


def place_entry(broker, symbol: str, shares: int) -> None:
    """Sell short at the open, at the market."""
    broker.sell_short_market(symbol, shares, time_in_force="opg")
