"""Costs and toggles audit, round 2: schedule switches do what they say, and only that.

* The postmortem review switches (``top_picks``, ``engine_loss_pct``, ``journal_outcomes``)
  turn reviews down; they no longer also stop the free problem log that
  ``log_problem_loss_pct`` and wrong calls feed.
* A misspelt sweep source or journal outcome is refused when the file is read, and a
  misspelt job name under ``enabled`` is named by ``schedule jobs``, ``schedule status`` and
  ``doctor``.
* A scheduled job run by hand while paused is refused, so it cannot queue reviews that run
  (and spend) as soon as the pause ends.

All data is generated (FAKE tickers, made-up ids).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any

import pytest
from typer.testing import CliRunner

from questionme.interfaces.cli.app import build_app
from questionme.schedule.builtin import DECISION_SWEEP
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import NullNotifier
from questionme.schedule.jobs import JobError, all_jobs, unknown_job_names
from questionme.schedule.pause import pause
from questionme.schedule.runner import run_now, tick
from questionme.schedule.settings import (
    PostmortemSettings,
    ScheduleSettings,
    ScheduleSettingsError,
    SweepSettings,
    load_schedule_settings,
    schedule_settings_path,
)
from questionme.schemas import JobRunStatus, utcnow
from questionme.store import Store
from schedule_fakes import FakeSource

THU = datetime(2026, 12, 3, tzinfo=MARKET_TZ)
runner = CliRunner()


def at(hour: int, minute: int = 0) -> datetime:
    return THU.replace(hour=hour, minute=minute)


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


@pytest.fixture(autouse=True)
def engine_factory() -> Iterator[None]:
    from questionme.review import service

    service.set_engine_factory(lambda store, review, cancel: None)  # type: ignore[arg-type,return-value]
    yield
    service.set_engine_factory(None)


def source(**overrides: Any) -> FakeSource:
    handlers = {
        "get_track_record": lambda a: {"open_trades": [], "recent_closed": []},
        "whats_changed_for_me": lambda a: {
            "engines": {"opened": [], "closed": []},
            "control_changes": [],
        },
        "get_journal": lambda a: {"entries": []},
        "get_data_health": lambda a: {"feeds": {"rows": []}, "audit": {"not_passing": []}},
    }
    handlers.update(overrides)
    return FakeSource(handlers)


def sweep(store: Store, now: datetime, src: FakeSource, settings: ScheduleSettings) -> None:
    tick(
        store,
        now=now,
        settings=settings,
        jobs=[DECISION_SWEEP],
        fetcher=src,
        notifier=NullNotifier(),
        launcher=lambda rid: None,
    )
    run = store.job_runs.find(job="decision_sweep", order_by="slot", descending=True)[0]
    assert run.status in (JobRunStatus.DONE, JobRunStatus.SKIPPED), run.error


def closed_pick(tid: str, sym: str, pnl: float) -> dict[str, Any]:
    return {
        "id": tid,
        "symbol": sym,
        "side": "call",
        "option_pnl_pct": pnl,
        "exit_date": at(10).isoformat(),
        "entry_date": (at(10) - timedelta(days=2)).isoformat(),
    }


def engine_close(sym: str, pct: float) -> dict[str, Any]:
    return {
        "made_by": "fakeengine",
        "symbol": sym,
        "side": "call",
        "opened": "2026-11-20",
        "closed": "2026-12-02",
        "result_pct": pct,
    }


# --------------------------------------------------------------------------------------
# Postmortem switches turn reviews down, not the problem log
# --------------------------------------------------------------------------------------


def test_top_picks_postmortems_off_still_logs_a_big_loss_as_a_problem() -> None:
    settings = ScheduleSettings(postmortem=PostmortemSettings(top_picks=False))
    closed = [closed_pick("fk-1", "FAKA", -60.0), closed_pick("fk-2", "FAKB", -10.0)]
    src = source(get_track_record=lambda a: {"open_trades": [], "recent_closed": closed})
    with Store.open() as store:
        sweep(store, at(12, 31), src, settings)
        (problem,) = store.problems.find()
        assert "FAKA" in problem.title
        assert store.reviews.find() == []  # the switch turned the review off
        # The small loss is not recorded at all; the big one is recorded once.
        assert [d.instrument for d in store.decisions.find()] == ["FAKA"]


def test_a_stricter_engine_review_threshold_keeps_the_problem_threshold() -> None:
    settings = ScheduleSettings(postmortem=PostmortemSettings(engine_loss_pct=-40))
    engines = {
        "opened": [],
        "closed": [engine_close("FAKC", -31.0), engine_close("FAKD", -45.0)],
    }
    src = source(whats_changed_for_me=lambda a: {"engines": engines, "control_changes": []})
    with Store.open() as store:
        sweep(store, at(12, 31), src, settings)
        assert sorted(p.title.split()[2] for p in store.problems.find()) == ["FAKC", "FAKD"]
        (review,) = store.reviews.find()  # only the loss past -40% is reviewed
        assert "FAKD" in (review.angle or "")


def test_a_wrong_call_is_logged_even_when_wrong_calls_get_no_review() -> None:
    settings = ScheduleSettings(postmortem=PostmortemSettings(journal_outcomes=["mixed"]))
    entry: dict[str, Any] = {
        "id": "j-1",
        "author": "Fake Owner",
        "written_at": at(9).isoformat(),
        "text": "FAKE should hold 100.",
    }
    entries: list[dict[str, Any]] = [entry]
    src = source(get_journal=lambda a: {"entries": entries})
    with Store.open() as store:
        sweep(store, at(12, 31), src, settings)
        before = len(store.reviews.find())
        entries[0] = {**entry, "result": {"outcome": "wrong"}}
        sweep(store, at(16, 31), src, settings)
        (problem,) = store.problems.find()
        assert problem.severity.value == "high"
        assert len(store.reviews.find()) == before  # no postmortem review
        entries[0] = {**entry, "id": "j-2", "result": {"outcome": "right"}}
        sweep(store, at(16, 45), src, settings)
        assert len(store.problems.find()) == 1  # a right call is neither logged nor reviewed


def test_the_defaults_still_review_and_log() -> None:
    closed = [closed_pick("fk-3", "FAKF", -60.0)]
    src = source(get_track_record=lambda a: {"open_trades": [], "recent_closed": closed})
    with Store.open() as store:
        sweep(store, at(12, 31), src, ScheduleSettings())
        assert len(store.problems.find()) == 1
        assert len(store.reviews.find()) == 1


# --------------------------------------------------------------------------------------
# Misspelt names
# --------------------------------------------------------------------------------------


def test_a_misspelt_sweep_source_or_journal_outcome_is_refused() -> None:
    with pytest.raises(ValueError, match="owner-controls"):
        SweepSettings(sources=["journal", "owner-controls"])
    with pytest.raises(ValueError, match="wrongg"):
        PostmortemSettings(journal_outcomes=["wrongg"])
    assert PostmortemSettings(journal_outcomes=["Wrong", "wrong"]).journal_outcomes == ["wrong"]
    assert SweepSettings(sources=["Journal"]).sources == ["journal"]


def test_a_misspelt_sweep_source_in_the_file_is_reported_when_it_is_read() -> None:
    path = schedule_settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"sweep": {"sources": ["journals"]}}), encoding="utf-8")
    with pytest.raises(ScheduleSettingsError, match="journals"):
        load_schedule_settings()


def test_a_misspelt_job_name_is_named_with_the_closest_match() -> None:
    settings = ScheduleSettings(enabled={"top_pick": False, "morning_digest": True})
    line = unknown_job_names(settings, all_jobs(plugins=False))
    assert line is not None
    assert "top_pick (did you mean top_picks?)" in line
    assert "morning_digest" not in line
    assert unknown_job_names(ScheduleSettings(enabled={"top_picks": False})) is None


def _write_schedule(data: dict[str, Any]) -> None:
    path = schedule_settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_schedule_jobs_status_and_doctor_name_a_misspelt_job(monkeypatch) -> None:
    _write_schedule({"enabled": {"weekly_deep_reviews": False}})
    jobs = cli("schedule", "jobs")
    assert jobs.exit_code == 0, jobs.output
    assert "weekly_deep_reviews (did you mean weekly_deep_review?)" in jobs.output
    status = json.loads(cli("schedule", "status", "--json").output)
    assert any("weekly_deep_reviews" in n for n in status["notices"])

    import questionme.schedule.install as install
    from questionme.onboarding.doctor import Context, _scheduler
    from questionme.schedule.health import SCHEDULER_STATE
    from questionme.schedule.jobs import state_set

    now = utcnow()
    with Store.open() as store:
        state_set(store, SCHEDULER_STATE, "last_tick", now.isoformat())
    monkeypatch.setattr(install, "installed", lambda **_: install.launchd_path())
    check = _scheduler(Context(platform="linux", now=now, scheduler_loaded=lambda: True))
    assert check.state == "warn"
    assert "running" in check.detail
    assert "weekly_deep_reviews" in check.detail
    assert check.fix == "questionme schedule jobs"


def test_doctor_is_unchanged_when_every_job_name_is_known(monkeypatch) -> None:
    _write_schedule({"enabled": {"weekly_deep_review": False}})
    import questionme.schedule.install as install
    from questionme.onboarding.doctor import Context, _scheduler
    from questionme.schedule.health import SCHEDULER_STATE
    from questionme.schedule.jobs import state_set

    now = utcnow()
    with Store.open() as store:
        state_set(store, SCHEDULER_STATE, "last_tick", now.isoformat())
    monkeypatch.setattr(install, "installed", lambda **_: install.launchd_path())
    check = _scheduler(Context(platform="linux", now=now, scheduler_loaded=lambda: True))
    assert check.state == "ok"


# --------------------------------------------------------------------------------------
# Running a job by hand while paused
# --------------------------------------------------------------------------------------


def test_a_job_run_by_hand_while_paused_is_refused_and_queues_nothing() -> None:
    src = source(
        get_track_record=lambda a: {
            "open_trades": [
                {"id": "fk-9", "symbol": "FAKG", "side": "call", "entry_date": at(11).isoformat()}
            ],
            "recent_closed": [],
        }
    )
    now = utcnow()
    with Store.open() as store:
        pause(store, now=now - timedelta(minutes=1))
        with pytest.raises(JobError, match="paused"):
            run_now(store, "decision_sweep", now=now, jobs=[DECISION_SWEEP], fetcher=src)
        assert store.reviews.find() == []
        assert store.job_runs.find(job="decision_sweep") == []


def test_the_run_and_digest_commands_say_it_is_paused() -> None:
    assert cli("pause").exit_code == 0
    ran = cli("schedule", "run", "morning_digest")
    assert ran.exit_code != 0
    assert "questionme resume" in ran.output
    digest = cli("digest", "--now")
    assert digest.exit_code != 0
    assert "questionme resume" in digest.output
    assert cli("resume").exit_code == 0
    assert cli("schedule", "run", "morning_digest").exit_code == 0


# --------------------------------------------------------------------------------------
# Switches that had no test of their own
# --------------------------------------------------------------------------------------


def test_critical_push_can_be_switched_off() -> None:
    from questionme.schedule.delivery import push_critical
    from questionme.schedule.settings import NotificationSettings
    from questionme.schemas import Severity, Target, TargetKind
    from schedule_fakes import finished_review

    off = ScheduleSettings(
        notifications=NotificationSettings(quiet_start=None, quiet_end=None, critical_at_once=False)
    )
    on = ScheduleSettings(notifications=NotificationSettings(quiet_start=None, quiet_end=None))
    notifier = NullNotifier()
    start = utcnow() - timedelta(minutes=1)
    with Store.open() as store:
        locator = "mingstreet:top_pick/FAKEA"
        target = Target.create(TargetKind.MCP_RESOURCE, locator, locator)
        finished_review(store, target, severities=[Severity.CRITICAL])
        assert push_critical(store, notifier, off, since=start) is None
        assert notifier.sent == []
        assert push_critical(store, notifier, on, since=start) is not None


def test_desktop_off_sends_nothing_to_the_desktop() -> None:
    from questionme.schedule.delivery import default_notifier
    from questionme.schedule.settings import NotificationSettings

    assert isinstance(default_notifier(NotificationSettings(desktop=False)), NullNotifier)


def picks_tick(store: Store, settings: ScheduleSettings) -> list[str]:
    from questionme.schedule.builtin import TOP_PICKS

    picks = [
        {"symbol": "FAKA", "side": "call", "group": "actionable"},
        {"symbol": "FAKW", "side": "put", "group": "watch"},
    ]
    src = FakeSource(
        {
            "get_top_picks": lambda a: {"built_at": at(11, 2).isoformat(), "picks": picks},
            "get_track_record": lambda a: {"open_trades": [], "recent_closed": []},
        }
    )
    tick(
        store,
        now=at(11, 5),
        settings=settings,
        jobs=[TOP_PICKS],
        fetcher=src,
        notifier=NullNotifier(),
        launcher=lambda rid: None,
    )
    return sorted(store.targets.require(r.target_id).locator for r in store.reviews.find())


def test_watch_picks_are_reviewed_only_with_include_watch(tmp_path) -> None:
    from questionme.schedule.settings import TopPicksSettings

    with Store.open(tmp_path / "off") as store:
        assert picks_tick(store, ScheduleSettings()) == ["mingstreet:top_pick/FAKA"]
    with Store.open(tmp_path / "on") as store:
        on = TopPicksSettings(include_watch=True, max_questions=1)
        assert picks_tick(store, ScheduleSettings(top_picks=on)) == [
            "mingstreet:top_pick/FAKA",
            "mingstreet:top_pick/FAKW",
        ]
        assert {r.max_questions for r in store.reviews.find()} == {1}


def test_top_picks_gives_up_after_wait_minutes() -> None:
    from questionme.schedule.builtin import TOP_PICKS
    from questionme.schedule.settings import TopPicksSettings

    src = FakeSource(
        {
            "get_top_picks": lambda a: {"built_at": at(9).isoformat(), "picks": []},
            "get_track_record": lambda a: {"open_trades": [], "recent_closed": []},
        }
    )
    settings = ScheduleSettings(top_picks=TopPicksSettings(wait_minutes=10))
    with Store.open() as store:
        for now in (at(11, 5), at(11, 15)):
            tick(
                store,
                now=now,
                settings=settings,
                jobs=[TOP_PICKS],
                fetcher=src,
                notifier=NullNotifier(),
                launcher=lambda rid: None,
            )
        (run,) = store.job_runs.find(job="top_picks")
        assert run.status is JobRunStatus.FAILED
        assert "10 minutes" in (run.error or "")


def test_new_trade_and_journal_call_reviews_can_be_switched_off() -> None:
    settings = ScheduleSettings(
        sweep=SweepSettings(review_new_trades=False, review_new_journal_calls=False)
    )
    src = source(
        get_track_record=lambda a: {
            "open_trades": [
                {"id": "fk-1", "symbol": "FAKA", "side": "call", "entry_date": at(11).isoformat()}
            ],
            "recent_closed": [],
        },
        get_journal=lambda a: {
            "entries": [
                {
                    "id": "j-1",
                    "author": "Fake Owner",
                    "written_at": at(9).isoformat(),
                    "text": "FAKB to 50.",
                    "call": {"subject": "FAKB", "direction": "down", "target": 50},
                }
            ]
        },
    )
    with Store.open() as store:
        sweep(store, at(12, 31), src, settings)
        assert len(store.decisions.find()) == 2  # both still recorded
        assert store.reviews.find() == []  # neither reviewed


def test_the_first_sweep_looks_back_first_lookback_days(tmp_path) -> None:
    old = (at(11) - timedelta(days=5)).isoformat()
    src = source(
        get_track_record=lambda a: {
            "open_trades": [{"id": "fk-5", "symbol": "FAKC", "side": "call", "entry_date": old}],
            "recent_closed": [],
        }
    )
    with Store.open(tmp_path / "default") as store:
        sweep(store, at(12, 31), src, ScheduleSettings())  # 3 days
        assert store.decisions.find() == []
    with Store.open(tmp_path / "week") as store:
        sweep(store, at(12, 31), src, ScheduleSettings(sweep=SweepSettings(first_lookback_days=7)))
        assert [d.instrument for d in store.decisions.find()] == ["FAKC"]


def test_max_running_reviews_counts_reviews_a_worker_is_still_claiming() -> None:
    from questionme.review.service import create_review, resolve_target
    from questionme.schedule.runner import pump_reviews
    from questionme.schemas import Actor, ActorKind, TargetKind

    scheduler = Actor(kind=ActorKind.SCHEDULER, name="questionme-scheduler")
    with Store.open() as store:
        target = resolve_target(store, "docs/plan.md", kind=TargetKind.DOCUMENT)
        for _ in range(3):
            create_review(store, target, requested_by=scheduler)
        started: list[str] = []
        assert len(pump_reviews(store, started.append, max_running=1)) == 1
        # Five minutes later the worker has not claimed it yet: no second review starts.
        assert pump_reviews(store, started.append, max_running=1) == []
        assert len(pump_reviews(store, started.append, max_running=2)) == 1
        assert len(started) == 2
