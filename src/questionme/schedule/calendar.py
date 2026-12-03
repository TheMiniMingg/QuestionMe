"""US equity market calendar: trading days, holidays and early closes (NYSE rules).

Computed from the exchange's published rules rather than a downloaded list, so it works
offline and for any year. Times are in ``America/New_York``; daylight saving is handled by
``zoneinfo``. Covers the regular holidays since 2022 (Juneteenth included). One-off closures
(a national day of mourning, a storm) cannot be predicted: add them to the schedule
settings' ``extra_closures``.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from functools import cache
from zoneinfo import ZoneInfo

MARKET_TZ = ZoneInfo("America/New_York")
REGULAR_OPEN = time(9, 30)
REGULAR_CLOSE = time(16, 0)
EARLY_CLOSE = time(13, 0)


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """The n-th ``weekday`` (Mon=0) of a month; ``n=-1`` is the last one."""
    if n > 0:
        first = date(year, month, 1)
        offset = (weekday - first.weekday()) % 7
        return first + timedelta(days=offset + 7 * (n - 1))
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    last = nxt - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _easter(year: int) -> date:
    """Western Easter Sunday (anonymous Gregorian algorithm)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month, day = divmod(h + ell - 7 * m + 114, 31)
    return date(year, month, day + 1)


def _observed(day: date) -> date | None:
    """NYSE rule: Saturday holidays move to Friday, Sunday holidays to Monday.

    A Saturday New Year's Day is not observed on the Friday before (that Friday ends the
    previous year's books), so it returns ``None`` there.
    """
    if day.weekday() == 5:
        if day.month == 1 and day.day == 1:
            return None
        return day - timedelta(days=1)
    if day.weekday() == 6:
        return day + timedelta(days=1)
    return day


@cache
def holidays(year: int) -> dict[date, str]:
    """Full-day market holidays in ``year``, as observed."""
    out: dict[date, str] = {}

    def add(day: date | None, name: str) -> None:
        if day is not None and day.year == year:
            out[day] = name

    add(_observed(date(year, 1, 1)), "New Year's Day")
    add(_nth_weekday(year, 1, 0, 3), "Martin Luther King Jr. Day")
    add(_nth_weekday(year, 2, 0, 3), "Washington's Birthday")
    add(_easter(year) - timedelta(days=2), "Good Friday")
    add(_nth_weekday(year, 5, 0, -1), "Memorial Day")
    if year >= 2022:
        add(_observed(date(year, 6, 19)), "Juneteenth")
    add(_observed(date(year, 7, 4)), "Independence Day")
    add(_nth_weekday(year, 9, 0, 1), "Labor Day")
    add(_nth_weekday(year, 11, 3, 4), "Thanksgiving Day")
    add(_observed(date(year, 12, 25)), "Christmas Day")
    return out


@cache
def early_closes(year: int) -> dict[date, str]:
    """Days the market closes at 13:00 ET: the day after Thanksgiving, Christmas Eve and
    July 3, when those are weekdays and not holidays themselves."""
    out: dict[date, str] = {}
    full = holidays(year)
    candidates = [
        (_nth_weekday(year, 11, 3, 4) + timedelta(days=1), "Day after Thanksgiving"),
        (date(year, 12, 24), "Christmas Eve"),
        (date(year, 7, 3), "Independence Day eve"),
    ]
    for day, name in candidates:
        if day.weekday() < 5 and day not in full:
            out[day] = name
    return out


class MarketCalendar:
    """Trading days, with optional extra closures from the user's settings."""

    def __init__(self, extra_closures: Iterable[date] = ()) -> None:
        self.extra_closures = frozenset(extra_closures)

    def holiday_name(self, day: date) -> str | None:
        if day in self.extra_closures:
            return "Market closed (from your settings)"
        return holidays(day.year).get(day)

    def is_trading_day(self, day: date) -> bool:
        return day.weekday() < 5 and self.holiday_name(day) is None

    def close_time(self, day: date) -> time | None:
        if not self.is_trading_day(day):
            return None
        return EARLY_CLOSE if day in early_closes(day.year) else REGULAR_CLOSE

    def session(self, day: date) -> tuple[datetime, datetime] | None:
        """Open and close of the regular session, timezone-aware, or ``None`` if closed."""
        close = self.close_time(day)
        if close is None:
            return None
        return (
            datetime.combine(day, REGULAR_OPEN, MARKET_TZ),
            datetime.combine(day, close, MARKET_TZ),
        )

    def next_trading_day(self, day: date) -> date:
        nxt = day + timedelta(days=1)
        while not self.is_trading_day(nxt):
            nxt += timedelta(days=1)
        return nxt

    def previous_trading_day(self, day: date) -> date:
        prev = day - timedelta(days=1)
        while not self.is_trading_day(prev):
            prev -= timedelta(days=1)
        return prev
