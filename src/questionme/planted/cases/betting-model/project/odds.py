def american_to_decimal(american: int) -> float:
    return 1 + (american / 100 if american > 0 else 100 / -american)


def implied(decimal_odds: float) -> float:
    return 1.0 / decimal_odds
