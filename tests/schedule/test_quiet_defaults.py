"""Quiet defaults: QuestionMe runs in the background without interrupting other work.

A fresh install does not backfill, a broken setting is told once rather than at every slot,
a job whose source is not connected is skipped quietly, and a morning with nothing new is a
file rather than a pop-up.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from questionme.schedule.builtin import LEARNING_REPORT
from questionme.schedule.cadence import daily
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import NullNotifier
from questionme.schedule.digest import build_and_send
from questionme.schedule.health import SCHEDULER_STATE
from questionme.schedule.jobs import Job, JobContext, JobError, JobResult, state_set
from questionme.schedule.runner import tick
from questionme.schedule.settings import ScheduleSettings
from questionme.schemas import (
    DeliveryKind,
    JobRunStatus,
    Severity,
    Target,
    TargetKind,
    utcnow,
)
from questionme.store import Store
from schedule_fakes import FakeSource, finished_review

THU = datetime(2026, 12, 3, tzinfo=MARKET_TZ)


def at(hour: int, minute: int = 0, day: datetime = THU) -> datetime:
    return day.replace(hour=hour, minute=minute)


class Calls:
    def __init__(self, error: str | None = None) -> None:
        self.slots: list[datetime] = []
        self.error = error

    async def __call__(self, ctx: JobContext) -> JobResult:
        self.slots.append(ctx.slot)
        if self.error:
            raise JobError(self.error)
        return JobResult(summary="ok")


def job(run: Calls, **kw) -> Job:
    kw.setdefault("catch_up", timedelta(hours=6))
    return Job(
        name="demo",
        description="test job",
        cadence=daily("09:00", "12:00", "15:00"),
        run=run,
        **kw,
    )


def run_tick(store: Store, now: datetime, jobs: list[Job], *, fetcher=None, notifier=None):
    return tick(
        store,
        now=now,
        settings=ScheduleSettings(),
        jobs=jobs,
        fetcher=fetcher,
        notifier=notifier or NullNotifier(),
        launcher=lambda rid: None,
    )


def test_a_fresh_install_does_not_backfill_the_day() -> None:
    calls = Calls()
    with Store.open() as store:
        run_tick(store, at(15, 10), [job(calls)])
        # 09:00 and 12:00 passed before the scheduler existed: not run, not "missed".
        assert calls.slots == [at(15)]
        assert store.job_runs.find(job="demo", status="missed") == []
        assert store.deliveries.find(kind="notice") == []


def test_a_fresh_install_skips_last_months_learning_report() -> None:
    with Store.open() as store:
        report = run_tick(store, datetime(2026, 12, 3, 9, 0, tzinfo=MARKET_TZ), [LEARNING_REPORT])
        assert report.ran == []
        assert store.deliveries.find(kind="report") == []


def test_the_same_failure_is_told_once_a_day_not_at_every_slot() -> None:
    calls = Calls(error="No model provider is set up yet")
    j = job(calls, notify_on_failure=True)
    with Store.open() as store:
        run_tick(store, at(9, 1), [j])
        run_tick(store, at(12, 1), [j])
        run_tick(store, at(15, 1), [j])
        assert len(calls.slots) == 3
        assert len(store.job_runs.find(job="demo", status="failed")) == 3
        notices = store.deliveries.find(kind=DeliveryKind.NOTICE.value)
        assert len(notices) == 1
        # A different cause is new information, so it is told.
        calls.error = "FAKE source down"
        run_tick(store, at(9, 1, THU + timedelta(days=1)), [j])
        assert len(store.deliveries.find(kind=DeliveryKind.NOTICE.value)) == 2
        # A day later the first cause is told again if it is still there.
        calls.error = "No model provider is set up yet"
        run_tick(store, at(12, 1, THU + timedelta(days=1)), [j])
        assert len(store.deliveries.find(kind=DeliveryKind.NOTICE.value)) == 3


def test_a_job_whose_source_is_not_connected_is_skipped_without_a_notice() -> None:
    calls = Calls()
    j = job(calls, needs_source="mcp:fake-site", notify_on_failure=True, needs_reviews=True)
    with Store.open() as store:
        run_tick(store, at(9, 1), [j])  # no fetcher passed: settings have no connectors
        assert calls.slots == []
        (run,) = store.job_runs.find(job="demo")
        assert run.status is JobRunStatus.SKIPPED
        assert "questionme setup" in (run.summary or "")
        assert store.deliveries.find(kind="notice") == []


def test_a_mingstreet_job_leaves_no_trace_where_mingstreet_is_not_offered(monkeypatch) -> None:
    """Mingstreet is one person's site. Where it is not connected and its add-on is not
    installed, its jobs record nothing at all, so `schedule status` and the health line
    never name it. With the add-on, a skipped run is recorded as for any other source."""
    from questionme.onboarding import mingstreet

    calls = Calls()
    j = job(calls, needs_source=mingstreet.SOURCE, notify_on_failure=True, needs_reviews=True)
    with Store.open() as store:
        run_tick(store, at(9, 1), [j])
        assert calls.slots == []
        assert store.job_runs.find(job="demo") == []
        assert store.deliveries.find(kind="notice") == []
        monkeypatch.setattr(mingstreet, "addon_installed", lambda: True)
        run_tick(store, at(12, 1), [j])
        (run,) = store.job_runs.find(job="demo")
        assert run.status is JobRunStatus.SKIPPED


def test_the_built_in_mingstreet_jobs_are_the_ones_left_out() -> None:
    from questionme.onboarding import mingstreet
    from questionme.schedule.jobs import builtin_jobs, for_this_install

    needing = {j.name for j in builtin_jobs() if j.needs_source == mingstreet.SOURCE}
    assert needing == {"decision_sweep", "top_picks"}
    shown = {j.name for j in for_this_install(builtin_jobs())}
    assert not needing & shown
    assert "morning_digest" in shown


def test_a_broken_connector_setting_is_a_failure_not_a_quiet_skip(monkeypatch) -> None:
    import questionme.config.settings as settings_mod

    def broken(*_a, **_k):
        raise ValueError("FAKE invalid mcp_servers entry")

    monkeypatch.setattr(settings_mod, "load_settings", broken)
    calls = Calls()
    j = job(calls, needs_source="mcp:mingstreet", notify_on_failure=True)
    with Store.open() as store:
        run_tick(store, at(9, 1), [j])
        (run,) = store.job_runs.find(job="demo")
        assert run.status is not JobRunStatus.SKIPPED
        assert calls.slots == [at(9)]  # it runs, and its own error is what gets reported


def test_a_fetcher_passed_in_counts_as_connected() -> None:
    calls = Calls()
    j = job(calls, needs_source="mcp:mingstreet")
    with Store.open() as store:
        run_tick(store, at(9, 1), [j], fetcher=FakeSource())
        assert calls.slots == [at(9)]


def test_a_morning_with_nothing_new_is_a_file_not_a_pop_up() -> None:
    notifier = NullNotifier()
    with Store.open() as store:
        state_set(store, SCHEDULER_STATE, "last_tick", utcnow().isoformat())
        quiet = build_and_send(store, ScheduleSettings(), notifier, now=utcnow())
        assert quiet.path
        assert quiet.channels == ["file"]
        assert notifier.sent == []
        fake = Target.create(TargetKind.DOCUMENT, "file:/tmp/fake-thesis", "FAKE thesis")
        finished_review(store, fake, severities=[Severity.HIGH])
        loud = build_and_send(store, ScheduleSettings(), notifier, now=utcnow())
        assert loud.question_ids
        assert len(notifier.sent) == 1


def test_a_failed_run_is_listed_once_in_the_digest() -> None:
    calls = Calls(error="FAKE source down")
    with Store.open() as store:
        run_tick(store, at(9, 1), [job(calls, notify_on_failure=True)])
        state_set(store, SCHEDULER_STATE, "last_tick", utcnow().isoformat())
        d = build_and_send(store, ScheduleSettings(), NullNotifier(), now=at(9, 30))
        body = d.body or ""
        assert body.count("FAKE source down") == 1
