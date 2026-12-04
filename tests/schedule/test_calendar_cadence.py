"""Market calendar and cadences: holidays, early closes, daylight saving, catch-up maths."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest

from questionme.schedule.cadence import daily, every, monthly, weekly
from questionme.schedule.calendar import (
    MARKET_TZ,
    MarketCalendar,
    early_closes,
    holidays,
)

CAL = MarketCalendar()


@pytest.mark.parametrize(
    ("day", "name"),
    [
        (date(2026, 1, 1), "New Year's Day"),
        (date(2026, 1, 19), "Martin Luther King Jr. Day"),
        (date(2026, 2, 16), "Washington's Birthday"),
        (date(2026, 4, 3), "Good Friday"),
        (date(2026, 5, 25), "Memorial Day"),
        (date(2026, 6, 19), "Juneteenth"),
        (date(2026, 7, 3), "Independence Day"),  # July 4 is a Saturday
        (date(2026, 9, 7), "Labor Day"),
        (date(2026, 11, 26), "Thanksgiving Day"),
        (date(2026, 12, 25), "Christmas Day"),
        (date(2027, 3, 26), "Good Friday"),
        (date(2027, 12, 24), "Christmas Day"),  # Christmas is a Saturday
    ],
)
def test_holidays_follow_the_exchange_rules(day: date, name: str) -> None:
    assert holidays(day.year)[day] == name
    assert not CAL.is_trading_day(day)


def test_a_saturday_new_year_is_not_moved_to_the_friday_before() -> None:
    assert date(2027, 12, 31) not in holidays(2027)
    assert date(2028, 1, 1) not in holidays(2028)
    assert CAL.is_trading_day(date(2027, 12, 31))


def test_early_closes() -> None:
    assert set(early_closes(2026)) == {date(2026, 11, 27), date(2026, 12, 24)}
    assert date(2025, 7, 3) in early_closes(2025)
    assert CAL.close_time(date(2026, 11, 27)) == time(13, 0)
    assert CAL.close_time(date(2026, 12, 3)) == time(16, 0)
    assert CAL.session(date(2026, 12, 5)) is None  # Saturday


def test_extra_closures_from_settings() -> None:
    cal = MarketCalendar([date(2026, 12, 3)])
    assert not cal.is_trading_day(date(2026, 12, 3))
    assert cal.next_trading_day(date(2026, 12, 2)) == date(2026, 12, 4)
    assert CAL.previous_trading_day(date(2026, 12, 28)) == date(2026, 12, 24)


def test_daily_slots_skip_weekends_and_holidays() -> None:
    cadence = daily("11:00", "15:30")
    start = datetime(2026, 11, 25, 12, tzinfo=MARKET_TZ)  # Wed, after the 11:00 run
    end = datetime(2026, 11, 30, 12, tzinfo=MARKET_TZ)  # Mon
    slots = [s.astimezone(MARKET_TZ) for s in cadence.slots(start, end, CAL)]
    assert [(s.date().isoformat(), s.strftime("%H:%M")) for s in slots] == [
        ("2026-11-25", "15:30"),
        ("2026-11-27", "11:00"),  # Thanksgiving skipped, early-close day kept
        ("2026-11-27", "15:30"),
        ("2026-11-30", "11:00"),
    ]


def test_daily_slots_keep_local_time_across_daylight_saving() -> None:
    cadence = daily("08:45")
    start = datetime(2026, 10, 30, 12, tzinfo=UTC)
    end = datetime(2026, 11, 3, 18, tzinfo=UTC)
    utc_hours = [s.astimezone(UTC).hour for s in cadence.slots(start, end, CAL)]
    assert utc_hours == [12, 13, 13]  # Mon 2 Nov is after the change; 08:45 ET throughout
    assert all(s.tzinfo is not None for s in cadence.slots(start, end, CAL))


def test_slots_are_strictly_after_start_and_up_to_end() -> None:
    cadence = daily("08:45")
    slot = datetime(2026, 12, 3, 8, 45, tzinfo=MARKET_TZ)
    assert list(cadence.slots(slot, slot, CAL)) == []
    assert list(cadence.slots(slot - timedelta(seconds=1), slot, CAL)) == [slot]


def test_weekly_and_every_day_cadences() -> None:
    sundays = weekly("sun", "18:00")
    start = datetime(2026, 11, 1, tzinfo=UTC)
    got = list(sundays.slots(start, start + timedelta(days=21), CAL))
    assert [s.weekday() for s in got] == [6, 6, 6]
    assert "Sun" in sundays.describe()


def test_monthly_clamps_to_short_months() -> None:
    cadence = monthly(31, "18:00")
    start = datetime(2027, 1, 15, tzinfo=UTC)
    got = [s.date() for s in cadence.slots(start, start + timedelta(days=60), CAL)]
    assert got == [date(2027, 1, 31), date(2027, 2, 28)]
    with pytest.raises(ValueError, match="day"):
        monthly(0, "18:00")


def test_every_is_aligned_and_can_keep_to_trading_hours() -> None:
    cadence = every(15)
    start = datetime(2026, 12, 3, 14, 7, tzinfo=UTC)
    got = list(cadence.slots(start, start + timedelta(minutes=40), CAL))
    assert [s.minute for s in got] == [15, 30, 45]
    trading = every(60, trading_hours_only=True)
    day = datetime(2026, 12, 3, tzinfo=MARKET_TZ)
    hours = [s.astimezone(MARKET_TZ).hour for s in trading.slots(day, day + timedelta(days=1), CAL)]
    assert hours == [10, 11, 12, 13, 14, 15, 16]
    with pytest.raises(ValueError, match="minutes"):
        every(0)


def test_latest_slot_within_a_lookback() -> None:
    cadence = daily("08:45")
    now = datetime(2026, 12, 7, 10, tzinfo=MARKET_TZ)  # Monday
    assert cadence.latest(now, CAL, lookback=timedelta(hours=3)) == datetime(
        2026, 12, 7, 8, 45, tzinfo=MARKET_TZ
    )
    assert cadence.latest(now.replace(hour=8), CAL, lookback=timedelta(hours=3)) is None


@pytest.mark.parametrize("bad", ["3:30pm", "25:00", "08:60", "noon"])
def test_a_bad_job_time_is_refused_when_the_settings_are_read(tmp_path, bad: str) -> None:
    # Sweep 2: a bad sweep or Top Picks time used to load fine, then failed that job at
    # every tick (no notice) and made `schedule status` crash.
    from questionme.schedule.settings import (
        ScheduleSettingsError,
        load_schedule_settings,
        schedule_settings_path,
    )

    path = schedule_settings_path(tmp_path)
    path.write_text(f'{{"sweep": {{"times": ["08:15", "{bad}"]}}}}', encoding="utf-8")
    with pytest.raises(ScheduleSettingsError, match="time of day"):
        load_schedule_settings(tmp_path)
    path.write_text('{"top_picks": {"times": ["11:00", "9", "3:05"]}}', encoding="utf-8")
    assert load_schedule_settings(tmp_path).top_picks.times == ["11:00", "09:00", "03:05"]
