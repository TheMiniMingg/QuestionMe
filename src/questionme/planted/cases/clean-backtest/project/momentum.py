"""12-1 momentum: return from month-end t-12 to month-end t-2."""


def momentum(month_end_closes, i):
    """month_end_closes: list of total-return index levels at month-ends, oldest first.

    The signal at month-end i uses closes i-12 and i-1, so it measures months t-12 to t-2
    and skips the most recent month (i-1 to i), which tends to reverse.
    """
    if i < 12:
        return None
    start, end = month_end_closes[i - 12], month_end_closes[i - 1]
    if start is None or end is None or start <= 0:
        return None
    return end / start - 1
