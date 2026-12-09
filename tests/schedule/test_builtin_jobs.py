"""The built-in jobs against a fake Mingstreet: Top Picks follow-ups and decision sweeps.

All data here is generated (FAKE tickers, made-up ids); nothing comes from a real source.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from questionme.connectors.base import ConnectorError
from questionme.schedule.builtin import DECISION_SWEEP, TOP_PICKS
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import NullNotifier
from questionme.schedule.health import SCHEDULER_STATE
from questionme.schedule.jobs import state_get
from questionme.schedule.runner import tick
from questionme.schedule.settings import ScheduleSettings
from questionme.schedule.sweeps import parse_time
from questionme.schemas import (
    DecisionKind,
    DeliveryKind,
    DeliveryStatus,
    JobRunStatus,
    ReviewStatus,
)
from questionme.store import Store
from schedule_fakes import FakeSource

THU = datetime(2026, 12, 3, tzinfo=MARKET_TZ)


def at(hour: int, minute: int = 0, day: datetime = THU) -> datetime:
    return day.replace(hour=hour, minute=minute)


@pytest.fixture(autouse=True)
def engine_factory() -> Iterator[None]:
    """Scheduled jobs check that reviews can run; these tests only queue them."""
    from questionme.review import service

    service.set_engine_factory(lambda store, review, cancel: None)  # type: ignore[arg-type,return-value]
    yield
    service.set_engine_factory(None)


def run(
    store: Store,
    now: datetime,
    jobs: list,
    source: FakeSource,
    settings: ScheduleSettings | None = None,
    notifier: NullNotifier | None = None,
):
    return tick(
        store,
        now=now,
        settings=settings or ScheduleSettings(),
        jobs=jobs,
        fetcher=source,
        notifier=notifier or NullNotifier(),
        launcher=lambda rid: None,
    )


# --------------------------------------------------------------------------------------
# Top Picks
# --------------------------------------------------------------------------------------


def picks_source(
    built_at: datetime, picks: list[dict[str, Any]], open_trades: list[dict[str, Any]] | None = None
) -> FakeSource:
    return FakeSource(
        {
            "get_top_picks": lambda a: {"built_at": built_at.isoformat(), "picks": picks},
            "get_track_record": lambda a: {"open_trades": open_trades or [], "recent_closed": []},
        }
    )


def pick(sym: str, group: str = "actionable", side: str = "call") -> dict[str, Any]:
    return {"symbol": sym, "side": side, "group": group, "first_seen": "2026-12-03"}


def test_top_picks_waits_for_the_run_to_be_published() -> None:
    source = picks_source(at(15, 31, THU - timedelta(days=1)), [pick("FAKA")])
    with Store.open() as store:
        run(store, at(10, 55), [TOP_PICKS], source)
        run(store, at(11, 5), [TOP_PICKS], source)
        (r,) = store.job_runs.find(job="top_picks")
        assert r.status is JobRunStatus.WAITING
        assert store.reviews.find() == []
        # Published at 11:12: the next tick reviews the new pick.
        source.handlers["get_top_picks"] = lambda a: {
            "built_at": at(11, 12).isoformat(),
            "picks": [pick("FAKA"), pick("FAKW", "watch")],
        }
        run(store, at(11, 15), [TOP_PICKS], source)
        r = store.job_runs.require(r.id)
        assert r.status is JobRunStatus.DONE
        (review,) = store.reviews.find()
        assert review.status is ReviewStatus.QUEUED
        assert review.max_questions == 3
        target = store.targets.require(review.target_id)
        assert target.locator == "mingstreet:top_pick/FAKA"
        assert target.attributes["schedule_group"] == "trade"
        (dlv,) = store.deliveries.find(kind=DeliveryKind.NOTIFICATION.value)
        assert dlv.review_ids == [review.id]
        assert dlv.status is DeliveryStatus.PENDING
        assert "FAKA" in dlv.title


def test_a_pick_already_reviewed_is_not_reviewed_again_and_a_quiet_run_sends_nothing() -> None:
    source = picks_source(at(11, 2), [pick("FAKA")])
    with Store.open() as store:
        run(store, at(10, 55), [TOP_PICKS], source)
        run(store, at(11, 5), [TOP_PICKS], source)
        assert len(store.reviews.find()) == 1
        source.handlers["get_top_picks"] = lambda a: {
            "built_at": at(15, 32).isoformat(),
            "picks": [pick("FAKA")],
        }
        run(store, at(15, 35), [TOP_PICKS], source)
        runs = store.job_runs.find(job="top_picks", order_by="slot")
        assert [r.status for r in runs] == [JobRunStatus.DONE, JobRunStatus.SKIPPED]
        assert len(store.reviews.find()) == 1
        assert len(store.deliveries.find(kind=DeliveryKind.NOTIFICATION.value)) == 1


def test_a_trade_opened_by_the_run_counts_as_new() -> None:
    source = picks_source(
        at(11, 2),
        [],
        open_trades=[
            {"id": "fk-1", "symbol": "FAKT", "side": "put", "entry_date": at(11, 0).isoformat()},
            {
                "id": "fk-0",
                "symbol": "FAKO",
                "side": "call",
                "entry_date": at(15, 30, THU - timedelta(days=1)).isoformat(),
            },
        ],
    )
    with Store.open() as store:
        run(store, at(10, 55), [TOP_PICKS], source)
        run(store, at(11, 5), [TOP_PICKS], source)
        (review,) = store.reviews.find()
        assert store.targets.require(review.target_id).locator == "mingstreet:top_pick/FAKT"


def test_top_picks_gives_up_and_tells_the_user_at_once_when_the_run_never_appears() -> None:
    source = picks_source(at(15, 31, THU - timedelta(days=1)), [pick("FAKA")])
    notifier = NullNotifier()
    with Store.open() as store:
        run(store, at(10, 55), [TOP_PICKS], source, notifier=notifier)
        run(store, at(11, 5), [TOP_PICKS], source, notifier=notifier)
        run(store, at(12, 5), [TOP_PICKS], source, notifier=notifier)
        (r,) = store.job_runs.find(job="top_picks")
        assert r.status is JobRunStatus.FAILED
        assert "not published within 60 minutes" in (r.error or "")
        assert any(
            "top_picks" in title or "Top Picks" in body for title, body, *_ in notifier.sent
        ), notifier.sent


def test_top_picks_at_the_daily_review_cap_tries_the_pick_again_next_run() -> None:
    source = picks_source(at(11, 2), [pick("FAKA")])
    settings = ScheduleSettings(max_reviews_per_day=0)
    with Store.open() as store:
        run(store, at(10, 55), [TOP_PICKS], source, settings)
        run(store, at(11, 5), [TOP_PICKS], source, settings)
        assert store.reviews.find() == []
        source.handlers["get_top_picks"] = lambda a: {
            "built_at": at(15, 32).isoformat(),
            "picks": [pick("FAKA")],
        }
        run(store, at(15, 35), [TOP_PICKS], source)
        assert len(store.reviews.find()) == 1


# --------------------------------------------------------------------------------------
# Decision sweeps
# --------------------------------------------------------------------------------------


def sweep_source(**overrides: Any) -> FakeSource:
    handlers = {
        "get_track_record": lambda a: {"open_trades": [], "recent_closed": []},
        "whats_changed_for_me": lambda a: {
            "engines": {"opened": [], "closed": []},
            "control_changes": [],
        },
        "get_journal": lambda a: {"entries": []},
        "get_data_health": lambda a: {"feeds": {"rows": []}, "audit": {"not_passing": []}},
        "get_event_risk": lambda a: {"by_symbol": []},
        "get_feature": lambda a: [],
    }
    handlers.update(overrides)
    return FakeSource(handlers)


def sweep(
    store: Store, now: datetime, source: FakeSource, settings: ScheduleSettings | None = None
):
    run(store, now, [DECISION_SWEEP], source, settings)
    return store.job_runs.find(job="decision_sweep", order_by="slot", descending=True)[0]


def test_a_new_trade_is_recorded_as_a_decision_and_reviewed() -> None:
    source = sweep_source(
        get_track_record=lambda a: {
            "open_trades": [
                {"id": "fk-7", "symbol": "FAKB", "side": "call", "entry_date": at(11).isoformat()}
            ],
            "recent_closed": [],
        }
    )
    with Store.open() as store:
        r = sweep(store, at(12, 31), source)
        assert r.status is JobRunStatus.DONE
        (decision,) = store.decisions.find()
        assert decision.kind is DecisionKind.TRADE_OPEN
        assert decision.instrument == "FAKB"
        (review,) = store.reviews.find()
        assert store.targets.require(review.target_id).locator == "mingstreet:top_pick/FAKB"
        # The next sweep sees the same trade and does nothing.
        r2 = sweep(store, at(16, 31), source)
        assert r2.status is JobRunStatus.SKIPPED
        assert len(store.reviews.find()) == 1


def test_the_changes_sweep_sends_a_since_mingstreet_accepts_and_moves_its_cursor() -> None:
    """A real clock has microseconds: ``isoformat()`` then gives 32 characters, which the
    server refuses (``since`` is at most 30). The fake checks the server's limits, so the
    step must succeed and the cursor must move on."""
    source = sweep_source()
    first = at(12, 31).replace(microsecond=940123)
    with Store.open() as store:
        r = sweep(store, first, source)
        assert r.details["errors"] == []
        (sent,) = [a["since"] for t, a in source.calls if t == "whats_changed_for_me"]
        assert len(sent) <= 30
        assert sent.endswith("Z")
        assert "." not in sent
        cursor = state_get(store, "decision_sweep", "cursor")
        assert cursor == first.isoformat()
        sweep(store, at(16, 31).replace(microsecond=5), source)
        sent2 = [a["since"] for t, a in source.calls if t == "whats_changed_for_me"][-1]
        # From the last sweep, to the whole second (earlier, so nothing is missed).
        assert sent2 == first.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_the_changes_sweep_reads_at_most_the_fourteen_days_mingstreet_answers() -> None:
    from questionme.schedule.sweeps import changes_since

    now = datetime(2026, 12, 3, 17, 0, 0, 123456, tzinfo=UTC)
    assert changes_since(now - timedelta(days=40), now) == "2026-11-19T17:00:00Z"
    assert changes_since(now - timedelta(hours=1), now) == "2026-12-03T16:00:00Z"


def test_the_fake_refuses_what_the_real_server_refuses() -> None:
    import asyncio

    from questionme.connectors.mcp_client import mcp_locator

    source = sweep_source()
    too_long = mcp_locator(
        "mingstreet", "whats_changed_for_me", {"since": "2026-12-04T05:23:11.940123+00:00"}
    )
    with pytest.raises(ConnectorError, match="INVALID_INPUT"):
        asyncio.run(source(too_long))
    bad_day = mcp_locator("mingstreet", "get_journal", {"since": "2026-12-04T00:00:00"})
    with pytest.raises(ConnectorError, match="INVALID_INPUT"):
        asyncio.run(source(bad_day))


def test_a_second_trade_on_the_same_stock_gets_its_own_review() -> None:
    """Each trade is its own instance: a second trade on the same stock within the 6-hour
    guard is still reviewed, and memory asks a check again for it only if the check's
    answer changed (Review.instance)."""
    trades: list[dict[str, Any]] = [
        {"id": "fk-7", "symbol": "FAKB", "side": "call", "entry_date": at(11).isoformat()}
    ]
    source = sweep_source(
        get_track_record=lambda a: {"open_trades": list(trades), "recent_closed": []}
    )
    with Store.open() as store:
        sweep(store, at(12, 31), source)
        trades.append(
            {"id": "fk-8", "symbol": "FAKB", "side": "put", "entry_date": at(13).isoformat()}
        )
        sweep(store, at(16, 31), source)  # within the 6-hour guard of the first review
        reviews = store.reviews.find(order_by="created_at")
        assert [r.instance for r in reviews] == ["trade:fk-7", "trade:fk-8"]
        assert len({r.target_id for r in reviews}) == 1


def test_a_losing_closed_trade_gets_a_postmortem_and_a_problem() -> None:
    closed = {
        "id": "fk-9",
        "symbol": "FAKC",
        "side": "put",
        "option_pnl_pct": -62.5,
        "close_reason": "stop",
        "exit_date": at(10).isoformat(),
        "entry_date": at(10, 0, THU - timedelta(days=2)).isoformat(),
    }
    source = sweep_source(get_track_record=lambda a: {"open_trades": [], "recent_closed": [closed]})
    with Store.open() as store:
        r = sweep(store, at(12, 31), source)
        assert r.status is JobRunStatus.DONE
        (problem,) = store.problems.find()
        assert problem.severity.value == "high"
        assert "postmortem" in problem.tags
        assert r.problem_ids == [problem.id]
        (review,) = store.reviews.find()
        assert "Postmortem of" in (review.angle or "")
        assert "-62.5%" in (review.angle or "")
        # The decision it reviews is QuestionMe's own record, which nothing reads: the review
        # reads the stock and the track record instead (the live MU postmortem of 2026-12-08
        # asked for the record itself about 50 times).
        from questionme.schedule.sweeps import TRACK_RECORD_READ

        target = store.targets.require(review.target_id)
        assert target.attributes["reads"] == ["mingstreet:stock/FAKC", TRACK_RECORD_READ]
        sections = state_get(store, SCHEDULER_STATE, "digest_sections", {})
        assert any("FAKC" in line for line in sections["Postmortems"])
        # Seen once; the next sweep does not repeat it.
        sweep(store, at(16, 31), source)
        assert len(store.problems.find()) == 1
        assert len(store.reviews.find()) == 1


def test_a_trade_closed_before_the_first_sweep_is_left_alone() -> None:
    closed = {
        "id": "fk-old",
        "symbol": "FAKD",
        "side": "call",
        "option_pnl_pct": -80.0,
        "exit_date": at(10, 0, THU - timedelta(days=20)).isoformat(),
    }
    source = sweep_source(get_track_record=lambda a: {"open_trades": [], "recent_closed": [closed]})
    with Store.open() as store:
        sweep(store, at(12, 31), source)
        assert store.problems.find() == []
        assert store.reviews.find() == []


def test_an_engine_loss_past_the_threshold_gets_a_postmortem_and_small_losses_do_not() -> None:
    source = sweep_source(
        whats_changed_for_me=lambda a: {
            "engines": {
                "opened": [
                    {
                        "made_by": "fakeengine",
                        "symbol": "FAKE",
                        "side": "call",
                        "opened": "2026-12-02",
                    }
                ],
                "closed": [
                    {
                        "made_by": "fakeengine",
                        "symbol": "FAKF",
                        "side": "call",
                        "opened": "2026-11-20",
                        "closed": "2026-12-02",
                        "result_pct": -31.0,
                    },
                    {
                        "made_by": "fakeengine",
                        "symbol": "FAKG",
                        "side": "put",
                        "opened": "2026-11-21",
                        "closed": "2026-12-02",
                        "result_pct": -5.0,
                    },
                ],
            },
            "control_changes": [],
        }
    )
    with Store.open() as store:
        r = sweep(store, at(12, 31), source)
        assert "1 new engine trade(s) opened" in (r.summary or "")
        (problem,) = store.problems.find()
        assert "FAKF" in problem.title
        assert problem.severity.value == "medium"
        assert len(store.reviews.find()) == 1


def test_an_owner_control_change_is_a_rule_change_decision_with_a_review() -> None:
    change = {"control": "stop_new_trades", "from": False, "to": True}
    source = sweep_source(
        whats_changed_for_me=lambda a: {
            "engines": {"opened": [], "closed": []},
            "control_changes": [change],
        }
    )
    with Store.open() as store:
        sweep(store, at(12, 31), source)
        (decision,) = store.decisions.find()
        assert decision.kind is DecisionKind.RULE_CHANGE
        (review,) = store.reviews.find()
        assert store.targets.require(review.target_id).attributes["schedule_group"] == (
            "rule_change"
        )
        sweep(store, at(16, 31), source)
        assert len(store.decisions.find()) == 1


def test_journal_entries_are_recorded_and_a_wrong_call_gets_a_postmortem() -> None:
    entry = {
        "id": "j-1",
        "author": "Fake Owner",
        "written_at": at(9).isoformat(),
        "text": "FAKH should hold 100 into the print.",
        "call": {"subject": "FAKH", "direction": "up", "target": 100, "by": "2026-12-20"},
    }
    entries = [entry]
    source = sweep_source(get_journal=lambda a: {"entries": entries})
    with Store.open() as store:
        sweep(store, at(12, 31), source)
        (decision,) = store.decisions.find()
        assert decision.kind is DecisionKind.RESEARCH_CALL
        (review,) = store.reviews.find()
        target = store.targets.require(review.target_id)
        assert target.attributes["journal_id"] == "j-1"
        assert target.attributes["schedule_group"] == "journal"
        entries[0] = {**entry, "result": {"outcome": "wrong"}}
        sweep(store, at(16, 31), source)
        (problem,) = store.problems.find()
        assert problem.severity.value == "high"
        assert len(store.reviews.find()) == 2
        assert any("Postmortem" in (r.angle or "") for r in store.reviews.find())


def test_journal_author_filter() -> None:
    entries = [
        {
            "id": "j-2",
            "author": "Someone Else",
            "written_at": at(9).isoformat(),
            "text": "a note",
            "call": {"subject": "FAKI"},
        }
    ]
    settings = ScheduleSettings.model_validate({"sweep": {"journal_authors": ["fake owner"]}})
    with Store.open() as store:
        sweep(store, at(12, 31), sweep_source(get_journal=lambda a: {"entries": entries}), settings)
        assert store.decisions.find() == []


def test_newly_failing_audit_checks_are_reviewed_once_and_reported() -> None:
    failing = [{"id": "AUD-FAKE-1", "state": "fail", "finding": "fake finding"}]
    source = sweep_source(
        get_data_health=lambda a: {
            "feeds": {"rows": [{"id": "fake_feed", "state": "stale", "note": "2 days"}]},
            "audit": {"not_passing": failing},
        }
    )
    with Store.open() as store:
        sweep(store, at(12, 31), source)
        (review,) = store.reviews.find()
        assert store.targets.require(review.target_id).attributes["schedule_group"] == "audit"
        sources = state_get(store, SCHEDULER_STATE, "sources", {})
        assert sources["mingstreet_problems"] == 2
        sweep(store, at(16, 31), source)
        assert len(store.reviews.find()) == 1


def test_a_source_that_fails_becomes_a_notice_and_is_read_again_next_time() -> None:
    def broken(args: dict[str, Any]) -> Any:
        raise ConnectorError("fake outage")

    source = sweep_source(get_journal=broken)
    with Store.open() as store:
        sweep(store, at(12, 31), source)
        notices = store.deliveries.find(kind=DeliveryKind.NOTICE.value)
        assert any("journal: fake outage" in (n.body or n.title) for n in notices)
        assert state_get(store, "decision_sweep", "cursor") is None
        source.handlers["get_journal"] = lambda a: {"entries": []}
        sweep(store, at(16, 31), source)
        assert state_get(store, "decision_sweep", "cursor") is not None


def test_when_every_source_fails_the_sweep_fails() -> None:
    def broken(args: dict[str, Any]) -> Any:
        raise ConnectorError("fake outage")

    source = FakeSource({})
    with Store.open() as store:
        r = sweep(store, at(12, 31), source)
        assert r.status is JobRunStatus.FAILED
        assert "every source failed" in (r.error or "")
    _ = broken


def test_without_mingstreet_the_sweep_is_skipped_quietly(monkeypatch) -> None:
    """Not set up is not a failure: no failed run, no notice, a pointer to setup. (This is
    an install with the private add-on; without it nothing is recorded at all, see
    test_quiet_defaults.)"""
    from questionme.onboarding import mingstreet

    monkeypatch.setattr(mingstreet, "addon_installed", lambda: True)
    with Store.open() as store:
        tick(
            store,
            now=at(12, 31),
            settings=ScheduleSettings(),
            jobs=[DECISION_SWEEP],
            fetcher=None,
            notifier=NullNotifier(),
            launcher=lambda rid: None,
        )
        r = store.job_runs.find(job="decision_sweep", order_by="slot", descending=True)[0]
        assert r.status is JobRunStatus.SKIPPED
        assert "mcp:mingstreet is not connected" in (r.summary or "")
        assert "questionme setup" in (r.summary or "")
        assert store.deliveries.find(kind="notice") == []


def test_parse_time_reads_market_dates_without_a_zone() -> None:
    assert parse_time("2026-12-03") == datetime(2026, 12, 3, tzinfo=MARKET_TZ)
    assert parse_time("2026-12-03T16:10:00Z") is not None
    assert parse_time("not a date") is None
    assert parse_time(None) is None


# --------------------------------------------------------------------------------------
# Regressions from the PR audit
# --------------------------------------------------------------------------------------


def test_without_a_model_the_sweep_records_nothing_so_nothing_repeats() -> None:
    from questionme.review import service

    source = sweep_source(
        get_track_record=lambda a: {
            "open_trades": [
                {"id": "fk-7", "symbol": "FAKB", "side": "call", "entry_date": at(11).isoformat()}
            ],
            "recent_closed": [],
        }
    )
    service.set_engine_factory(None)
    with Store.open() as store:
        r = sweep(store, at(12, 31), source)
        assert r.status is JobRunStatus.FAILED
        r = sweep(store, at(16, 31), source)
        assert r.status is JobRunStatus.FAILED
        assert store.decisions.find() == []


def test_items_recorded_before_a_failure_are_not_recorded_again(monkeypatch) -> None:
    from questionme.schedule import jobs as jobs_module

    trades = [
        {"id": f"fk-{i}", "symbol": f"FAK{i}", "side": "call", "entry_date": at(11).isoformat()}
        for i in range(3)
    ]
    source = sweep_source(get_track_record=lambda a: {"open_trades": trades, "recent_closed": []})
    real = jobs_module.JobContext.queue_review
    calls = {"n": 0}

    def flaky(self, target, **kw):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("fake crash mid-sweep")
        return real(self, target, **kw)

    monkeypatch.setattr(jobs_module.JobContext, "queue_review", flaky)
    with Store.open() as store:
        r = sweep(store, at(12, 31), source)
        assert r.status is JobRunStatus.FAILED
        assert len(store.decisions.find()) == 2  # the first two were recorded
        sweep(store, at(16, 31), source)
        # Only the third trade is new now; the first two are not recorded twice.
        assert len(store.decisions.find()) == 3


def test_trades_already_open_before_the_first_sweep_are_not_reviewed() -> None:
    source = sweep_source(
        get_track_record=lambda a: {
            "open_trades": [
                {
                    "id": "fk-old",
                    "symbol": "FAKO",
                    "side": "call",
                    "entry_date": (THU - timedelta(days=30)).isoformat(),
                }
            ],
            "recent_closed": [],
        }
    )
    with Store.open() as store:
        sweep(store, at(12, 31), source)
        assert store.decisions.find() == []
        assert store.reviews.find() == []


def test_data_health_lines_appear_once_in_the_digest_sections() -> None:
    source = sweep_source(
        get_data_health=lambda a: {
            "feeds": {"rows": []},
            "audit": {"not_passing": [{"id": "AUD-FAKE-2", "state": "fail", "finding": "x"}]},
        }
    )
    with Store.open() as store:
        sweep(store, at(12, 31), source)
        sections = state_get(store, SCHEDULER_STATE, "digest_sections", {})
        assert sections.get("Data health")
        assert not any("audit" in line for line in sections.get("Decision sources", []))


def test_a_pick_that_was_also_opened_as_a_trade_is_reviewed_once() -> None:
    source = picks_source(
        at(11, 2),
        [pick("FAKN", side="put")],
        open_trades=[
            {"id": "fk-n", "symbol": "FAKN", "side": "put", "entry_date": at(11).isoformat()}
        ],
    )
    with Store.open() as store:
        run(store, at(10, 55), [TOP_PICKS], source)
        run(store, at(11, 5), [TOP_PICKS], source)
        assert len(store.reviews.find()) == 1
        source.handlers["get_top_picks"] = lambda a: {
            "built_at": at(15, 32).isoformat(),
            "picks": [pick("FAKN", side="put")],
        }
        run(store, at(15, 35), [TOP_PICKS], source)
        assert len(store.reviews.find()) == 1


def test_a_manual_top_picks_run_follows_up_on_the_latest_run_instead_of_waiting() -> None:
    from questionme.schedule.runner import run_now

    source = picks_source(at(11, 2), [pick("FAKM")])
    with Store.open() as store:
        r = run_now(
            store,
            "top_picks",
            now=at(13),
            settings=ScheduleSettings(),
            jobs=[TOP_PICKS],
            fetcher=source,
            notifier=NullNotifier(),
        )
        assert r.status is JobRunStatus.DONE, r.error
        assert "11:00 ET" in (r.summary or "")
        assert len(store.reviews.find()) == 1


def test_a_digest_that_fails_keeps_the_sweep_sections_for_the_next_one(monkeypatch) -> None:
    # Sweep 2: the digest cleared the sweeps' sections before it was built, so a digest that
    # failed (a full disk, a broken file) lost them for good.
    from questionme.schedule import digest
    from questionme.schedule.builtin import MORNING_DIGEST
    from questionme.schedule.jobs import state_set

    def broken(*args: Any, **kwargs: Any) -> Any:
        raise OSError("No space left on device")

    with Store.open() as store:
        run(store, at(8, 40), [MORNING_DIGEST], FakeSource({}))
        sections = {"Postmortems": ["FAKE postmortem line"]}
        state_set(store, SCHEDULER_STATE, "digest_sections", sections)
        real = digest.build_and_send
        monkeypatch.setattr(digest, "build_and_send", broken)
        run(store, at(8, 46), [MORNING_DIGEST], FakeSource({}))
        (failed,) = store.job_runs.find(job="morning_digest")
        assert failed.status is JobRunStatus.FAILED
        assert state_get(store, SCHEDULER_STATE, "digest_sections", {}) == sections
        monkeypatch.setattr(digest, "build_and_send", real)
        run(store, at(8, 46, THU + timedelta(days=1)), [MORNING_DIGEST], FakeSource({}))
        (sent,) = store.deliveries.find(kind=DeliveryKind.DIGEST.value)
        assert "FAKE postmortem line" in (sent.body or "")
        assert state_get(store, SCHEDULER_STATE, "digest_sections", {}) == {}
