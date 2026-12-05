"""The trade check: what it finds on fake trades and plans, and the records it writes."""

from __future__ import annotations

import logging
from decimal import Decimal

import pytest

from broker_fakes import FIXTURES, Fills, call, et, put, shares
from questionme.brokers.check import find_issues, latest_signal, match_plan, record
from questionme.brokers.importers import import_file
from questionme.brokers.plans import (
    JournalNote,
    Plan,
    PlanBundle,
    Signal,
    plan_from_dict,
    read_plans_file,
)
from questionme.brokers.positions import build_positions
from questionme.brokers.schema import Side
from questionme.brokers.settings import CheckSettings
from questionme.review.quality import specificity_problems
from questionme.schemas import Actor, HypothesisStatus, QuestionStatus, Severity
from questionme.store import Store

NOW = et(4, 10, 0)
ALL = [
    "against_signal",
    "contract_differs",
    "entered_late",
    "exit_price_off",
    "no_journal_note",
    "no_plan",
    "off_size",
    "price_outside",
]


def _bundle() -> PlanBundle:
    return read_plans_file(FIXTURES / "plans.toml", source="myplans")


def _fills():
    return import_file(FIXTURES / "webull_orders.csv").fills


def test_the_fake_trades_raise_each_expected_difference() -> None:
    issues, calcs, checked = find_issues(_fills(), _bundle(), CheckSettings(), now=NOW)
    assert checked == 2
    assert sorted(i.check for i in issues) == ALL
    assert all(i.check_id == f"trades.{i.check}" for i in issues)
    assert calcs  # every issue rests on a trades.compare_to_plan run


def test_records_are_complete_and_questions_specific(caplog: pytest.LogCaptureFixture) -> None:
    issues, calcs, _ = find_issues(_fills(), _bundle(), CheckSettings(), now=NOW)
    caplog.set_level(logging.WARNING, logger="questionme.brokers.check")
    with Store.open() as store:
        report = record(
            store, issues, calcs, requested_by=Actor.user("t"), max_questions=10, now=NOW
        )
        assert len(report.asked) == len(ALL)
        assert not [r for r in caplog.records if "trade question" in r.getMessage()]
        for q in report.asked:
            assert q.status is QuestionStatus.OPEN
            assert q.checked, "every question says what was checked"
            assert q.evidence_ids
            assert not specificity_problems(q)
            assert q.hypothesis_id is not None
            assert q.fingerprint is not None
            hyp = store.hypotheses.get(q.hypothesis_id)
            assert hyp is not None
            assert hyp.status is HypothesisStatus.SUPPORTED
            assert hyp.provenance is not None
            assert hyp.provenance.check_id == q.fingerprint[4:]
            for eid in q.evidence_ids:
                assert store.evidence.get(eid) is not None
        review = store.reviews.get(report.review_ids[0])
        assert review is not None
        assert review.status.value == "done"


def test_a_difference_is_asked_once_and_the_limit_holds_the_rest() -> None:
    issues, calcs, _ = find_issues(_fills(), _bundle(), CheckSettings(), now=NOW)
    with Store.open() as store:
        first = record(store, issues, calcs, requested_by=Actor.user("t"), max_questions=5, now=NOW)
        assert (len(first.asked), first.held) == (5, 3)
        assert all(q.severity in (Severity.HIGH, Severity.MEDIUM) for q in first.asked)
        second = record(
            store, issues, calcs, requested_by=Actor.user("t"), max_questions=5, now=NOW
        )
        assert (len(second.asked), second.already_asked, second.held) == (3, 5, 0)
        third = record(store, issues, calcs, requested_by=Actor.user("t"), max_questions=5, now=NOW)
        assert (len(third.asked), third.already_asked) == (0, 8)


def test_the_contract_question_names_the_trade_and_the_plan() -> None:
    issues, calcs, _ = find_issues(_fills(), _bundle(), CheckSettings(), now=NOW)
    with Store.open() as store:
        report = record(
            store, issues, calcs, requested_by=Actor.user("t"), max_questions=10, now=NOW
        )
        (q,) = [q for q in report.asked if q.fingerprint == "chk:trades.contract_differs"]
        assert "2026-12-01 09:45 ET" in q.text
        assert "FAKE 2027-01-15 $35.00 put" in q.text
        assert "$40.00 strike" in q.text
        assert q.presentation is not None  # the fill and the plan side by side


def test_without_plan_sources_nothing_is_said_about_missing_plans() -> None:
    issues, _, _ = find_issues(_fills(), PlanBundle(), CheckSettings(), now=NOW)
    assert issues == []


def test_a_signal_only_source_does_not_ask_for_plans_or_notes() -> None:
    bundle = PlanBundle(
        signals=[Signal(symbol="ZZTP", direction="bearish", at=et(1, 15, 30), source="s")],
        provides={"signals"},
        sources=["s"],
    )
    issues, _, _ = find_issues(_fills(), bundle, CheckSettings(), now=NOW)
    assert [i.check for i in issues] == ["against_signal"]


def test_a_trade_that_follows_its_plan_raises_nothing() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 2, 1.60, et(1, 9, 45))
    plan = plan_from_dict(
        {
            "id": "p1",
            "symbol": "FAKE",
            "right": "put",
            "strike": 35,
            "expiry": "2027-01-15",
            "side": "buy",
            "quantity": 2,
            "price_low": 1.5,
            "price_high": 1.7,
            "max_cost": 400,
            "created_at": "2026-12-01T09:00:00-05:00",
            "valid_until": "2026-12-01T16:00:00-05:00",
        },
        source="myplans",
        tz=None,
        locator=None,
    )
    note = JournalNote(at=et(1, 9, 0), symbols=["FAKE"], text="Fade into the event.", source="j")
    bundle = PlanBundle(plans=[plan], notes=[note], provides={"plans", "signals", "journal"})
    issues, _, _ = find_issues(b.fills, bundle, CheckSettings(), now=NOW)
    assert issues == []


def test_old_positions_are_left_alone() -> None:
    b = Fills()
    b.add(shares(), Side.BUY, 10, 12.0, et(1, month=9))
    b.add(shares(), Side.SELL, 10, 12.5, et(2, month=9))
    bundle = PlanBundle(provides={"plans"})
    assert find_issues(b.fills, bundle, CheckSettings(), now=NOW) == ([], {}, 0)


def test_the_same_contract_beats_a_nearer_plan_on_another_strike() -> None:
    b = Fills()
    b.add(put(35), Side.BUY, 1, 1.6, et(1, 9, 45))
    (pos,) = build_positions(b.fills)

    def plan(pid: str, strike: int, hour: int) -> Plan:
        return plan_from_dict(
            {
                "id": pid,
                "symbol": "FAKE",
                "right": "put",
                "strike": strike,
                "expiry": "2027-01-15",
                "side": "buy",
                "created_at": f"2026-12-01T{hour:02d}:00:00-05:00",
            },
            source="s",
            tz=None,
            locator=None,
        )

    chosen = match_plan(pos, [plan("near", 40, 9), plan("same", 35, 7)], CheckSettings())
    assert chosen is not None
    assert chosen.id == "same"


def test_signals_after_the_trade_or_too_old_do_not_count() -> None:
    b = Fills()
    b.add(shares(), Side.BUY, 10, 12.0, et(3, 10, 0))
    (pos,) = build_positions(b.fills)
    late = Signal(symbol="ZZTP", direction="bearish", at=et(3, 11, 0), source="s")
    old = Signal(symbol="ZZTP", direction="bearish", at=et(29, 10, 0, month=11), source="s")
    assert latest_signal(pos, [late, old], CheckSettings()) is None


def _fake_put_plan(**extra: object) -> Plan:
    return plan_from_dict(
        {
            "id": "p1",
            "symbol": "FAKE",
            "right": "put",
            "strike": 35,
            "expiry": "2027-01-15",
            "side": "buy",
            "created_at": "2026-12-01T09:00:00-05:00",
            "valid_until": "2026-12-01T16:00:00-05:00",
        }
        | extra,
        source="myplans",
        tz=None,
        locator=None,
    )


def test_a_trade_that_followed_a_plan_is_not_asked_for_a_journal_note() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.60, et(1, 9, 45))
    bundle = PlanBundle(plans=[_fake_put_plan()], provides={"plans", "signals", "journal"})
    issues, _, _ = find_issues(b.fills, bundle, CheckSettings(), now=NOW)
    assert issues == []


def test_a_blocked_plan_says_what_blocked_it() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.60, et(1, 9, 45))
    plan = _fake_put_plan(status="blocked", blocked_by=["an Owner set this name to avoid"])
    issues, calcs, _ = find_issues(b.fills, PlanBundle(plans=[plan]), CheckSettings(), now=NOW)
    assert [i.check for i in issues] == ["plan_blocked"]
    with Store.open() as store:
        report = record(store, issues, calcs, requested_by=Actor.user("t"), now=NOW)
        (q,) = report.asked
        assert "marked blocked (an Owner set this name to avoid)" in q.text
        assert not specificity_problems(q)


def test_a_source_that_could_not_read_its_journal_narrows_what_it_provides() -> None:
    import asyncio
    from datetime import datetime

    from questionme.brokers.plans import load_all

    class Partial:
        name = "partial"
        provides = frozenset({"plans", "signals", "journal"})

        async def load(self, since: datetime, until: datetime) -> PlanBundle:
            return PlanBundle(plans=[_fake_put_plan()], read={"plans"}, sources=["partial"])

    class Whole:
        name = "whole"
        provides = frozenset({"signals"})

        async def load(self, since: datetime, until: datetime) -> PlanBundle:
            return PlanBundle(sources=["whole"])

    bundle = asyncio.run(load_all([Partial(), Whole()], NOW, NOW))
    assert bundle.provides == {"plans", "signals"}
    assert bundle.complete is False
    b = Fills()
    b.add(shares(), Side.BUY, 10, 12.0, et(1, 10, 0))
    issues, _, _ = find_issues(b.fills, bundle, CheckSettings(), now=NOW)
    # The plan or note may be in what could not be read: nothing is said to be missing.
    assert issues == []


def test_a_source_that_fails_makes_nothing_look_missing() -> None:
    import asyncio
    from datetime import datetime

    from questionme.brokers.plans import load_all

    class Down:
        name = "down"
        provides = frozenset({"plans"})

        async def load(self, since: datetime, until: datetime) -> PlanBundle:
            raise RuntimeError("fake outage")

    class Up:
        name = "up"
        provides = frozenset({"plans", "journal"})

        async def load(self, since: datetime, until: datetime) -> PlanBundle:
            return PlanBundle(sources=["up"])

    bundle = asyncio.run(load_all([Down(), Up()], NOW, NOW))
    assert bundle.complete is False
    assert any("fake outage" in w for w in bundle.warnings)
    b = Fills()
    b.add(shares(), Side.BUY, 10, 12.0, et(1, 10, 0))
    assert find_issues(b.fills, bundle, CheckSettings(), now=NOW)[0] == []


def test_an_old_holding_sold_now_is_not_questioned_as_a_short() -> None:
    b = Fills()
    b.add(shares(), Side.SELL, 30, 12.5, et(3, 10, 0))  # bought before the first import
    bull = Signal(symbol="ZZTP", direction="bullish", at=et(2, 10, 0), source="s")
    bundle = PlanBundle(signals=[bull], provides={"plans", "signals", "journal"})
    assert find_issues(b.fills, bundle, CheckSettings(), now=NOW)[0] == []


def test_the_short_leg_of_a_planned_bull_spread_is_not_against_a_bullish_signal() -> None:
    b = Fills()
    b.add(call(40), Side.BUY, 1, 2.50, et(1, 9, 45))
    b.add(call(45), Side.SELL, 1, 0.90, et(1, 9, 45))
    spread = plan_from_dict(
        {
            "id": "spread",
            "legs": [
                {"symbol": "FAKE", "right": "call", "strike": 40, "expiry": "2027-01-15",
                 "side": "buy"},
                {"symbol": "FAKE", "right": "call", "strike": 45, "expiry": "2027-01-15",
                 "side": "sell"},
            ],
            "created_at": "2026-12-01T09:00:00-05:00",
        },
        source="myplans",
        tz=None,
        locator=None,
    )  # fmt: skip
    assert spread.bets() == "bullish"
    bull = Signal(symbol="FAKE", direction="bullish", at=et(1, 9, 0), source="s")
    bundle = PlanBundle(plans=[spread], signals=[bull], provides={"plans", "signals"})
    issues, _, _ = find_issues(b.fills, bundle, CheckSettings(), now=NOW)
    assert "against_signal" not in [i.check for i in issues]


def test_legs_of_one_order_are_judged_together_without_a_plan() -> None:
    from questionme.brokers.schema import Effect

    b = Fills()
    b._out.add(
        row=None,
        instrument=call(40),
        side=Side.BUY,
        quantity=Decimal(1),
        price=None,
        executed_at=et(1, 9, 45),
        effect=Effect.UNKNOWN,
        order_id="ORD1",
    )
    b._out.add(
        row=None,
        instrument=call(45),
        side=Side.SELL,
        quantity=Decimal(1),
        price=None,
        executed_at=et(1, 9, 45),
        effect=Effect.UNKNOWN,
        order_id="ORD1",
    )
    bull = Signal(symbol="FAKE", direction="bullish", at=et(1, 9, 0), source="s")
    issues, _, _ = find_issues(b.fills, PlanBundle(signals=[bull]), CheckSettings(), now=NOW)
    assert issues == []


def test_a_covered_call_is_not_a_bearish_bet() -> None:
    b = Fills()
    b.add(shares("FAKE"), Side.BUY, 100, 40.0, et(1, 9, 30))
    b.add(call(45), Side.SELL, 1, 0.90, et(1, 9, 45))
    bull = Signal(symbol="FAKE", direction="bullish", at=et(1, 9, 0), source="s")
    issues, _, _ = find_issues(b.fills, PlanBundle(signals=[bull]), CheckSettings(), now=NOW)
    assert issues == []


def test_a_cancelled_exit_plan_is_not_an_exit_to_miss() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.60, et(1, 9, 45))
    exit_plan = _fake_put_plan(
        id="x", action="close", side="sell", status="cancelled",
        created_at="2026-12-02T09:00:00-05:00", valid_until="2026-12-02T16:00:00-05:00",
    )  # fmt: skip
    bundle = PlanBundle(plans=[_fake_put_plan(), exit_plan], provides={"plans"})
    issues, _, _ = find_issues(b.fills, bundle, CheckSettings(), now=NOW)
    assert "exit_not_done" not in [i.check for i in issues]


def test_a_plan_with_its_range_upside_down_is_skipped_not_fatal(tmp_path) -> None:  # type: ignore[no-untyped-def]
    path = tmp_path / "plans.toml"
    path.write_text(
        '[[plan]]\nsymbol = "FAKE"\nright = "put"\nstrike = 35\nexpiry = "2027-01-15"\n'
        'side = "buy"\nprice_low = 2.0\nprice_high = 1.0\n'
        'created_at = "2026-12-01T09:00:00-05:00"\n'
    )
    bundle = read_plans_file(path, source="p")
    assert bundle.plans == []
    assert any("price_low is above price_high" in w for w in bundle.warnings)


def test_shares_opened_by_an_assignment_are_not_questioned_as_a_trade() -> None:
    from questionme.brokers.schema import FillEvent

    b = Fills()
    b.add(shares(), Side.BUY, 100, 11.0, et(3, 16, 0), event=FillEvent.ASSIGNMENT)
    bundle = PlanBundle(provides={"plans", "signals", "journal"})
    issues, _, checked = find_issues(b.fills, bundle, CheckSettings(), now=NOW)
    assert (issues, checked) == ([], 0)


def test_the_most_severe_after_priorities_is_asked_first() -> None:
    from questionme.config.priorities import Priority

    issues, calcs, _ = find_issues(_fills(), _bundle(), CheckSettings(), now=NOW)
    # Three issues are high; of the mediums, the trade with no plan was opened last, so
    # without the priority a fourth question would be about an earlier trade.
    plans_first = Priority(name="Plans", keywords=["no plan"], min_severity=Severity.CRITICAL)
    with Store.open() as store:
        report = record(
            store,
            issues,
            calcs,
            requested_by=Actor.user("t"),
            priorities=[plans_first],
            max_questions=4,
            now=NOW,
        )
        asked = {q.fingerprint: q for q in report.asked}
        assert "chk:trades.no_plan" in asked
        # One step only (the user's rule): medium to high, never to critical.
        assert asked["chk:trades.no_plan"].severity is Severity.HIGH


def test_a_priority_raises_a_broker_issue_one_step_only() -> None:
    from questionme.config.priorities import Priority

    issues, calcs, _ = find_issues(_fills(), _bundle(), CheckSettings(), now=NOW)
    notes = Priority(name="Notes", keywords=["journal note"], min_severity=Severity.CRITICAL)
    with Store.open() as store:
        report = record(
            store,
            issues,
            calcs,
            requested_by=Actor.user("t"),
            priorities=[notes],
            max_questions=len(issues),
            now=NOW,
        )
        [q] = [q for q in report.asked if q.fingerprint == "chk:trades.no_journal_note"]
        assert q.severity is Severity.MEDIUM  # low, raised one step
