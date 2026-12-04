"""Fills grouped into positions from the running quantity, whatever the export says."""

from __future__ import annotations

from decimal import Decimal

from broker_fakes import Fills, et, put, shares
from questionme.brokers.positions import build_positions
from questionme.brokers.schema import Effect, FillEvent, Side


def test_open_add_and_close_make_one_position() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.50, et(1, 9, 45))
    b.add(put(), Side.BUY, 1, 1.70, et(1, 10, 0))
    b.add(put(), Side.SELL, 2, 2.40, et(3, 14, 10))
    (pos,) = build_positions(b.fills)
    assert pos.side is Side.BUY
    assert pos.quantity == 2
    assert pos.average_entry == Decimal("1.60")
    assert pos.average_exit == Decimal("2.40")
    assert pos.closed_at == et(3, 14, 10)
    assert pos.open_quantity == 0
    assert pos.describe() == "long FAKE 2027-01-15 $35.00 put"


def test_partial_close_leaves_the_position_open() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 3, 1.50, et(1))
    b.add(put(), Side.SELL, 1, 2.00, et(2))
    (pos,) = build_positions(b.fills)
    assert pos.open_quantity == 2
    assert pos.closed_at is None


def test_a_fill_that_crosses_zero_closes_and_opens_the_other_way() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.50, et(1))
    b.add(put(), Side.SELL, 3, 2.00, et(2))
    long, short = build_positions(b.fills)
    assert (long.side, long.quantity, long.closed_at) == (Side.BUY, 1, et(2))
    assert long.exits[0].quantity == 1
    assert (short.side, short.quantity, short.open_quantity) == (Side.SELL, 2, 2)


def test_a_marked_short_sale_past_zero_opens_a_short() -> None:
    b = Fills()
    b.add(shares(), Side.BUY, 10, 12.0, et(1))
    b.add(shares(), Side.SELL, 25, 12.5, et(2), effect=Effect.OPEN)
    long, short = build_positions(b.fills)
    assert long.closed_at == et(2)
    assert (short.side, short.quantity, short.opened_before_data) == (Side.SELL, 15, False)


def test_an_unmarked_share_sale_past_zero_sells_shares_held_before_the_history() -> None:
    b = Fills()
    b.add(shares(), Side.BUY, 50, 12.0, et(1))
    b.add(shares(), Side.SELL, 150, 12.5, et(2))
    bought, older = build_positions(b.fills)
    assert (bought.quantity, bought.closed_at) == (50, et(2))
    assert (older.side, older.opened_before_data, older.entries) == (Side.BUY, True, [])
    assert older.exits[0].quantity == 100


def test_an_expiration_closes_what_is_left() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 2, 1.62, et(1))
    b.add(put(), Side.SELL, 2, None, et(4, 0, 0), event=FillEvent.EXPIRATION, time_known=False)
    (pos,) = build_positions(b.fills)
    assert pos.closed_by is FillEvent.EXPIRATION
    assert pos.average_exit is None  # an expiration has no price


def test_a_close_with_nothing_open_was_opened_before_the_data() -> None:
    b = Fills()
    b.add(put(), Side.SELL, 2, 2.41, et(3), effect=Effect.CLOSE)
    (pos,) = build_positions(b.fills)
    assert pos.opened_before_data
    assert pos.side is Side.BUY  # a sale that closes was a long position
    assert not pos.entries


def test_accounts_and_contracts_are_kept_apart() -> None:
    a, b = Fills(account="one"), Fills(account="two")
    a.add(put(), Side.BUY, 1, 1.5, et(1))
    b.add(put(), Side.BUY, 1, 1.5, et(1))
    a.add(put(40), Side.BUY, 1, 2.5, et(1))
    assert len(build_positions([*a.fills, *b.fills])) == 3


def test_date_only_fills_on_one_day_put_the_buy_first() -> None:
    b = Fills()
    # Same day, no time: a sell listed before the buy must not open a short position.
    b.add(shares(), Side.SELL, 10, 12.5, et(2, 0, 0), time_known=False)
    b.add(shares(), Side.BUY, 10, 12.0, et(2, 0, 0), time_known=False)
    (pos,) = build_positions(b.fills)
    assert pos.side is Side.BUY
    assert pos.closed_at is not None
    assert not pos.time_known


def test_position_ids_are_stable() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.5, et(1))
    fills = b.fills
    assert build_positions(fills)[0].id == build_positions(list(reversed(fills)))[0].id


def test_a_sale_of_shares_held_from_before_the_data_is_not_a_short() -> None:
    b = Fills()
    b.add(shares(), Side.SELL, 30, 12.5, et(3, 10, 0))  # bought before the first import
    (pos,) = build_positions(b.fills)
    assert pos.opened_before_data
    assert pos.side is Side.BUY
    assert pos.entries == []


def test_a_short_sale_the_export_marks_still_opens_a_short() -> None:
    b = Fills()
    b.add(shares(), Side.SELL, 30, 12.5, et(3, 10, 0), effect=Effect.OPEN)
    b.add(shares(), Side.BUY, 30, 12.0, et(4, 10, 0))
    (pos,) = build_positions(b.fills)
    assert (pos.side, pos.opened_before_data, pos.closed_at) == (Side.SELL, False, et(4, 10, 0))


def test_shares_from_an_assignment_count_like_a_buy() -> None:
    b = Fills()
    b.add(shares(), Side.BUY, 100, 12.0, et(1, 10, 0))
    b.add(shares(), Side.BUY, 100, 11.0, et(3, 16, 0), event=FillEvent.ASSIGNMENT)
    (pos,) = build_positions(b.fills)
    assert pos.open_quantity == 200  # the assigned shares add to the holding
    assert pos.closed_at is None


def test_timed_and_date_only_fills_at_the_same_moment_sort_without_error() -> None:
    from datetime import datetime

    from questionme.schedule.calendar import MARKET_TZ

    midnight = datetime(2026, 12, 2, tzinfo=MARKET_TZ)
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.5, midnight)
    b.add(put(), Side.SELL, 1, 1.7, midnight, time_known=False)
    (pos,) = build_positions(b.fills)
    assert pos.open_quantity == 0
