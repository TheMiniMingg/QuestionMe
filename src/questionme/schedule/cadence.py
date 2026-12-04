"""When a job runs: a list of slots, worked out in the market's time zone.

A slot is the time a run is *for*. The scheduler wakes every few minutes (and when the
computer wakes), asks each job's cadence for the slots between its last look and now, and
runs or records each one. Slots are timezone-aware; daylight saving changes are handled by
building each slot from a local date and time in the cadence's zone.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from questionme.i18n import N_, list_sep, tr
from questionme.schedule.calendar import MARKET_TZ, MarketCalendar

_MAX_DAYS = 400
_WEEKDAYS = (N_("Mon"), N_("Tue"), N_("Wed"), N_("Thu"), N_("Fri"), N_("Sat"), N_("Sun"))


def _parse_time(value: str | time) -> time:
    if isinstance(value, time):
        return value
    hours, _, minutes = value.partition(":")
    return time(int(hours), int(minutes or 0))


@dataclass(frozen=True)
class Cadence:
    """Base class. ``slots(start, end)`` yields every slot with ``start < slot <= end``."""

    def slots(self, start: datetime, end: datetime, calendar: MarketCalendar) -> Iterator[datetime]:
        raise NotImplementedError

    def describe(self) -> str:
        raise NotImplementedError

    def latest(
        self, end: datetime, calendar: MarketCalendar, *, lookback: timedelta
    ) -> datetime | None:
        """The most recent slot at or before ``end`` within ``lookback``."""
        found = None
        for slot in self.slots(end - lookback, end, calendar):
            found = slot
        return found


def _zone_name(tz: ZoneInfo) -> str:
    """``ET`` (美东时间) for New York, the market's own clock; any other zone by its name."""
    return tr("ET") if tz.key == "America/New_York" else tz.key


def _days(start: datetime, end: datetime, tz: ZoneInfo) -> Iterator[date]:
    day = start.astimezone(tz).date() - timedelta(days=1)
    last = end.astimezone(tz).date()
    count = 0
    while day <= last and count < _MAX_DAYS:
        yield day
        day += timedelta(days=1)
        count += 1


@dataclass(frozen=True)
class Daily(Cadence):
    """At fixed local times each day, optionally only on trading days."""

    times: Sequence[time]
    tz: ZoneInfo = MARKET_TZ
    trading_days_only: bool = True
    weekdays: frozenset[int] | None = None
    """Mon=0..Sun=6; ``None`` means every day (before the trading-day filter)."""

    def slots(self, start: datetime, end: datetime, calendar: MarketCalendar) -> Iterator[datetime]:
        for day in _days(start, end, self.tz):
            if self.weekdays is not None and day.weekday() not in self.weekdays:
                continue
            if self.trading_days_only and not calendar.is_trading_day(day):
                continue
            for t in sorted(self.times):
                slot = datetime.combine(day, t, self.tz)
                if start < slot <= end:
                    yield slot

    def describe(self) -> str:
        when = list_sep().join(t.strftime("%H:%M") for t in sorted(self.times))
        days = tr("trading days") if self.trading_days_only else tr("every day")
        if self.weekdays is not None:
            days = "/".join(tr(_WEEKDAYS[d]) for d in sorted(self.weekdays))
            if self.trading_days_only:
                days += tr(" (trading days only)")
        return tr("{when} {zone}, {days}", when=when, zone=_zone_name(self.tz), days=days)


@dataclass(frozen=True)
class Monthly(Cadence):
    """Once a month on ``day`` (clamped to the month's length) at a local time."""

    day: int
    at: time
    tz: ZoneInfo = MARKET_TZ

    def slots(self, start: datetime, end: datetime, calendar: MarketCalendar) -> Iterator[datetime]:
        local = start.astimezone(self.tz)
        year, month = local.year, local.month
        if month == 1:
            year, month = year - 1, 12
        else:
            month -= 1
        for _ in range(_MAX_DAYS // 28):
            nxt = date(year + (month == 12), month % 12 + 1, 1)
            last_day = (nxt - timedelta(days=1)).day
            slot = datetime.combine(date(year, month, min(self.day, last_day)), self.at, self.tz)
            if slot > end:
                return
            if slot > start:
                yield slot
            year, month = nxt.year, nxt.month

    def describe(self) -> str:
        return tr(
            "day {day} of each month at {time} {zone}",
            day=self.day,
            time=self.at.strftime("%H:%M"),
            zone=_zone_name(self.tz),
        )


@dataclass(frozen=True)
class Every(Cadence):
    """Every ``minutes`` minutes, aligned to the hour in UTC (so slots are stable)."""

    minutes: int
    trading_hours_only: bool = False
    """Only slots inside a regular trading session (ET)."""

    def __post_init__(self) -> None:
        if not 1 <= self.minutes <= 24 * 60:
            raise ValueError("minutes must be between 1 and 1440")

    def slots(self, start: datetime, end: datetime, calendar: MarketCalendar) -> Iterator[datetime]:
        step = timedelta(minutes=self.minutes)
        origin = datetime(2000, 1, 1, tzinfo=UTC)
        first = origin + ((start.astimezone(UTC) - origin) // step + 1) * step
        slot = first
        count = 0
        while slot <= end and count < 200_000:
            count += 1
            if self.trading_hours_only:
                local = slot.astimezone(MARKET_TZ)
                session = calendar.session(local.date())
                if session is None or not session[0] <= local <= session[1]:
                    slot += step
                    continue
            yield slot
            slot += step

    def describe(self) -> str:
        if self.trading_hours_only:
            return tr("every {minutes} minutes during trading hours", minutes=self.minutes)
        return tr("every {minutes} minutes", minutes=self.minutes)


@dataclass(frozen=True)
class Weekly(Daily):
    """Daily with a weekday filter; kept as its own name for readability."""

    trading_days_only: bool = False


def daily(
    *times: str | time,
    tz: str | ZoneInfo = MARKET_TZ,
    trading_days_only: bool = True,
) -> Daily:
    zone = ZoneInfo(tz) if isinstance(tz, str) else tz
    return Daily(
        times=tuple(_parse_time(t) for t in times), tz=zone, trading_days_only=trading_days_only
    )


def weekly(
    weekday: int | str,
    at: str | time,
    *,
    tz: str | ZoneInfo = MARKET_TZ,
    trading_days_only: bool = False,
) -> Weekly:
    names = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    wd = names.index(weekday.lower()[:3]) if isinstance(weekday, str) else weekday
    zone = ZoneInfo(tz) if isinstance(tz, str) else tz
    return Weekly(
        times=(_parse_time(at),),
        tz=zone,
        trading_days_only=trading_days_only,
        weekdays=frozenset({wd}),
    )


def monthly(day: int, at: str | time, *, tz: str | ZoneInfo = MARKET_TZ) -> Monthly:
    if not 1 <= day <= 31:
        raise ValueError("day must be between 1 and 31")
    zone = ZoneInfo(tz) if isinstance(tz, str) else tz
    return Monthly(day=day, at=_parse_time(at), tz=zone)


def every(minutes: int, *, trading_hours_only: bool = False) -> Every:
    return Every(minutes=minutes, trading_hours_only=trading_hours_only)


__all__ = [
    "Cadence",
    "Daily",
    "Every",
    "Monthly",
    "Weekly",
    "daily",
    "every",
    "monthly",
    "weekly",
]
