"""trades.compare_to_plan: every number a trade question shows."""

from __future__ import annotations

from typing import Any

import pytest

from questionme.calc import registry
from questionme.calc._framework import CalcError
from questionme.calc.trades import ComparePlanInput, compare_to_plan

PUT35 = {"symbol": "FAKE", "side": "buy", "right": "put", "strike": 35, "expiry": "2027-01-15"}
PUT40 = {**PUT35, "strike": 40}


def run(**kw: Any):
    base: dict[str, Any] = {
        "filled": PUT35,
        "planned": PUT35,
        "quantity": 2,
        "average_price": 1.6,
        "multiplier": 100,
        "executed_at": "2026-12-01T09:45:00-05:00",
    }
    return compare_to_plan(ComparePlanInput.model_validate(base | kw))


def test_it_is_registered() -> None:
    assert "trades.compare_to_plan" in registry()


def test_contract_differences_are_named() -> None:
    out = run(planned=PUT40)
    assert out.contract_differences == ["strike"]
    assert out.strike_difference == -5
    out = run(planned={**PUT35, "expiry": "2027-02-19", "right": "call", "side": "sell"})
    assert out.contract_differences == ["side", "right", "expiry"]
    assert out.expiry_difference_days == -35


def test_buying_above_the_range_is_outside_beyond_the_tolerance() -> None:
    out = run(average_price=1.62, plan_price_low=1.4, plan_price_high=1.55)
    assert out.price_beyond_range == pytest.approx(0.07)
    assert out.price_beyond_range_pct == pytest.approx(4.5)
    assert out.price_outside_range
    assert out.extra_cost == pytest.approx(14.0)  # 0.07 x 2 contracts x 100
    assert out.planned is not None
    assert out.planned.price == 1.55


def test_a_price_within_the_tolerance_is_not_outside() -> None:
    out = run(average_price=1.57, plan_price_high=1.55)  # 1.3% above
    assert out.price_beyond_range is not None
    assert not out.price_outside_range


def test_selling_below_the_range_is_outside() -> None:
    sell = {**PUT35, "side": "sell"}
    out = run(filled=sell, planned=sell, average_price=2.41, plan_price_low=2.6, plan_price_high=3)
    assert out.price_beyond_range == pytest.approx(0.19)
    assert out.price_outside_range
    assert out.extra_cost == pytest.approx(38.0)


def test_a_better_price_than_the_range_is_never_questioned() -> None:
    out = run(average_price=1.2, plan_price_low=1.4, plan_price_high=1.55)
    assert out.price_beyond_range is None
    assert not out.price_outside_range


def test_size_and_cost() -> None:
    out = run(plan_quantity=1, plan_max_cost=160)
    assert (out.quantity_difference, out.quantity_difference_pct, out.size_off_plan) == (
        1,
        100.0,
        True,
    )
    assert out.position_cost == 320
    assert out.max_cost_excess == 160
    assert out.over_max_cost
    assert not run(plan_quantity=2.1).size_off_plan  # within 10%


def test_late_and_early_with_a_time() -> None:
    out = run(plan_valid_until="2026-12-01T09:30:00-05:00")
    assert out.minutes_after_deadline == 15.0
    assert not out.entered_late  # 15 minutes of grace
    out = run(executed_at="2026-12-01T09:46:00-05:00", plan_valid_until="2026-12-01T09:30:00-05:00")
    assert out.entered_late
    out = run(plan_valid_from="2026-12-01T12:00:00-05:00")
    assert out.hours_before_start == pytest.approx(2.2)
    assert out.entered_early


def test_without_a_time_of_day_only_a_later_day_is_late() -> None:
    same_day = run(
        executed_at="2026-12-01T00:00:00-05:00",
        time_known=False,
        plan_valid_until="2026-12-01T09:30:00-05:00",
    )
    assert not same_day.entered_late
    assert same_day.days_after_deadline == 0
    assert any("time of day" in w for w in same_day.warnings)
    next_day = run(
        executed_at="2026-12-02T00:00:00-05:00",
        time_known=False,
        plan_valid_until="2026-12-01T09:30:00-05:00",
    )
    assert next_day.entered_late
    assert next_day.days_after_deadline == 1


def test_signal_and_note_times() -> None:
    out = run(signal_at="2026-11-30T15:45:00-05:00", note_at="2026-12-01T08:45:00-05:00")
    assert out.hours_after_signal == 18.0
    assert out.hours_from_note == 1.0


def test_no_price_means_no_range_check_and_says_so() -> None:
    out = run(average_price=None, plan_price_high=1.55)
    assert out.price_beyond_range is None
    assert not out.price_outside_range
    assert any("no fill price" in w for w in out.warnings)


@pytest.mark.parametrize(
    "bad",
    [
        {"plan_price_low": 2, "plan_price_high": 1},
        {"executed_at": "2026-12-01T09:45:00"},  # no time zone
        {"executed_at": "yesterday"},
    ],
)
def test_bad_inputs_are_refused(bad: dict[str, Any]) -> None:
    with pytest.raises(CalcError):
        run(**bad)
