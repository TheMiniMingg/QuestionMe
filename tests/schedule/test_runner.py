"""The scheduler tick: due slots, catch-up after sleep, missed runs, retries, locks."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from questionme.schedule.cadence import daily
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import NullNotifier
from questionme.schedule.jobs import (
    Job,
    JobContext,
    JobError,
    JobResult,
    all_jobs,
    register_job,
    unregister_job,
)
from questionme.schedule.runner import run_now, tick, tick_lock
from questionme.schedule.settings import ScheduleSettings
from questionme.schemas import DeliveryKind, DeliveryStatus, JobRun, JobRunStatus
from questionme.store import Store

THU = datetime(2026, 12, 3, tzinfo=MARKET_TZ)


def at(hour: int, minute: int = 0, day: datetime = THU) -> datetime:
    return day.replace(hour=hour, minute=minute)


class Recorder:
    def __init__(self, result: JobResult | None = None, error: Exception | None = None) -> None:
        self.slots: list[datetime] = []
        self.result = result or JobResult(summary="ok")
        self.error = error

    async def __call__(self, ctx: JobContext) -> JobResult:
        self.slots.append(ctx.slot)
        if self.error:
            raise self.error
        return self.result


def job(name: str = "demo", run: Recorder | None = None, **kw) -> Job:
    return Job(
        name=name,
        description="test job",
        cadence=daily("09:00", "15:00"),
        run=run or Recorder(),
        **kw,
    )


def run_tick(store: Store, now: datetime, jobs: list[Job], notifier: NullNotifier | None = None):
    return tick(
        store,
        now=now,
        settings=ScheduleSettings(),
        jobs=jobs,
        fetcher=None,
        notifier=notifier or NullNotifier(),
        launcher=lambda rid: None,
    )


def test_a_due_slot_runs_once_even_when_two_ticks_see_it() -> None:
    rec = Recorder()
    j = job(run=rec)
    with Store.open() as store:
        run_tick(store, at(9, 2), [j])
        run_tick(store, at(9, 7), [j])
        assert rec.slots == [at(9)]
        (run,) = store.job_runs.find(job="demo")
        assert run.status is JobRunStatus.DONE
        assert run.id == JobRun.stable_id_for("demo", at(9))
        assert not run.catch_up


def test_a_slot_missed_while_asleep_runs_late_within_the_catch_up_window() -> None:
    rec = Recorder()
    j = job(run=rec, catch_up=timedelta(hours=2))
    with Store.open() as store:
        run_tick(store, at(8, 55), [j])  # scheduler was running before the slot
        report = run_tick(store, at(10, 30), [j])  # computer woke 90 minutes late
        assert rec.slots == [at(9)]
        (run,) = store.job_runs.find(job="demo")
        assert run.catch_up
        assert report.ran


def test_slots_past_the_window_are_recorded_missed_with_a_notice() -> None:
    rec = Recorder()
    j = job(run=rec, catch_up=timedelta(hours=1), notify_on_failure=True)
    notifier = NullNotifier()
    with Store.open() as store:
        run_tick(store, at(8, 55), [j], notifier)
        report = run_tick(store, at(15, 20), [j], notifier)  # asleep 09:00 to 15:20
        assert rec.slots == [at(15)]
        missed = store.job_runs.require(JobRun.stable_id_for("demo", at(9)))
        assert missed.status is JobRunStatus.MISSED
        assert report.missed
        notices = store.deliveries.find(kind=DeliveryKind.NOTICE.value)
        assert len(notices) == 1
        assert "missed" in (notices[0].body or "")
        assert notifier.sent  # urgent: told at once, not only in the digest


def test_several_due_slots_coalesce_into_the_newest() -> None:
    rec = Recorder()
    j = job(run=rec, catch_up=timedelta(hours=8))
    with Store.open() as store:
        run_tick(store, at(8, 55), [j])
        run_tick(store, at(15, 5), [j])
        assert rec.slots == [at(15)]
        older = store.job_runs.require(JobRun.stable_id_for("demo", at(9)))
        assert older.status is JobRunStatus.SKIPPED
        assert "covered by" in (older.summary or "")


def test_without_coalescing_each_slot_runs_in_order() -> None:
    rec = Recorder()
    j = job(run=rec, catch_up=timedelta(hours=8), coalesce=False)
    with Store.open() as store:
        run_tick(store, at(8, 55), [j])
        run_tick(store, at(15, 5), [j])
        assert rec.slots == [at(9), at(15)]


def test_a_failing_job_is_recorded_and_does_not_stop_the_others() -> None:
    bad = job("bad", Recorder(error=JobError("source exploded")))
    good_rec = Recorder()
    good = job("good", good_rec)
    with Store.open() as store:
        run_tick(store, at(8, 55), [bad, good])
        report = run_tick(store, at(9, 1), [bad, good])
        (failed,) = store.job_runs.find(job="bad")
        assert failed.status is JobRunStatus.FAILED
        assert failed.error == "source exploded"
        assert good_rec.slots == [at(9)]
        assert report.failed
        assert store.deliveries.find(kind=DeliveryKind.NOTICE.value, status="pending")


def test_waiting_runs_retry_until_their_deadline_then_fail() -> None:
    rec = Recorder(JobResult(status=JobRunStatus.WAITING, summary="picks not published yet"))
    j = job(run=rec, retry_until=timedelta(minutes=30))
    with Store.open() as store:
        run_tick(store, at(8, 55), [j])
        run_tick(store, at(9, 1), [j])
        run_tick(store, at(9, 6), [j])
        run = store.job_runs.require(JobRun.stable_id_for("demo", at(9)))
        assert run.status is JobRunStatus.WAITING
        assert run.attempts == 2
        rec.result = JobResult(summary="done now")
        run_tick(store, at(9, 11), [j])
        assert store.job_runs.require(run.id).status is JobRunStatus.DONE
        # A second waiting run that never becomes ready.
        rec.result = JobResult(status=JobRunStatus.WAITING, summary="still not published")
        run_tick(store, at(15, 1), [j])
        run_tick(store, at(15, 45), [j])
        late = store.job_runs.require(JobRun.stable_id_for("demo", at(15)))
        assert late.status is JobRunStatus.FAILED
        assert "gave up waiting" in (late.error or "")


def test_a_run_left_running_by_a_dead_tick_is_failed() -> None:
    j = job()
    with Store.open() as store:
        store.job_runs.add(JobRun.for_slot("demo", at(9), started_at=at(9)))
        run_tick(store, at(9, 45), [j])
        run = store.job_runs.require(JobRun.stable_id_for("demo", at(9)))
        assert run.status is JobRunStatus.FAILED
        assert "interrupted" in (run.error or "")


def test_a_held_lock_makes_the_tick_do_nothing() -> None:
    rec = Recorder()
    with Store.open() as store, tick_lock() as got:
        assert got
        report = run_tick(store, at(9, 1), [job(run=rec)])
        assert report.locked
        assert rec.slots == []


def test_disabled_jobs_do_not_run() -> None:
    rec = Recorder()
    with Store.open() as store:
        tick(
            store,
            now=at(9, 1),
            settings=ScheduleSettings(enabled={"demo": False}),
            jobs=[job(run=rec)],
            notifier=NullNotifier(),
            fetcher=None,
            launcher=lambda rid: None,
        )
        assert rec.slots == []


def test_switching_a_job_back_on_does_not_report_the_days_it_was_off_as_missed() -> None:
    # Sweep 2: a disabled job kept its old `_last_seen`, so switching it back on recorded
    # every slot of up to 14 days as missed ("the computer was asleep or off") with a notice.
    rec = Recorder()
    j = job(run=rec, catch_up=timedelta(hours=1))
    off = ScheduleSettings(enabled={"demo": False})
    with Store.open() as store:
        run_tick(store, at(8, 0), [j])
        for day in range(1, 7):  # the scheduler kept ticking while the job was off
            tick(
                store,
                now=at(8, 0, THU + timedelta(days=day)),
                settings=off,
                jobs=[j],
                notifier=NullNotifier(),
                fetcher=None,
                launcher=lambda rid: None,
            )
        report = run_tick(store, at(9, 10, THU + timedelta(days=6)), [j])
        assert not report.missed
        assert store.job_runs.count(job="demo", status="missed") == 0
        assert store.deliveries.count(kind=DeliveryKind.NOTICE.value) == 0
        assert rec.slots == [at(9, 0, THU + timedelta(days=6))]


def test_first_look_runs_a_slot_that_just_passed() -> None:
    rec = Recorder()
    with Store.open() as store:
        run_tick(store, at(9, 20), [job(run=rec, catch_up=timedelta(hours=1))])
        assert rec.slots == [at(9)]


def test_a_long_absence_records_at_most_the_lookback() -> None:
    rec = Recorder()
    j = job(run=rec, catch_up=timedelta(hours=1))
    with Store.open() as store:
        run_tick(store, at(8, 0), [j])
        run_tick(store, at(9, 30, THU + timedelta(days=60)), [j])
        missed = store.job_runs.find(job="demo", status="missed")
        assert 0 < len(missed) <= 2 * 11  # two slots a trading day, 14 days back at most


def test_registered_and_builtin_jobs() -> None:
    names = {j.name for j in all_jobs(plugins=False)}
    assert {"morning_digest", "top_picks", "decision_sweep", "learning_report"} <= names
    extra = job("weekly_deep_review")
    register_job(extra)
    try:
        assert extra in all_jobs(plugins=False)
    finally:
        unregister_job("weekly_deep_review")


def test_job_state_is_kept_per_job() -> None:
    async def remember(ctx: JobContext) -> JobResult:
        ctx.state_set("count", ctx.state_get("count", 0) + 1)
        return JobResult(summary=str(ctx.state_get("count")))

    j = Job(name="counter", description="", cadence=daily("09:00", "15:00"), run=remember)
    with Store.open() as store:
        run_tick(store, at(9, 1), [j])
        run_tick(store, at(15, 1), [j])
        runs = store.job_runs.find(job="counter", order_by="slot")
        assert [r.summary for r in runs] == ["1", "2"]


def test_run_now_records_a_manual_run() -> None:
    rec = Recorder()
    with Store.open() as store:
        run = run_now(
            store,
            "demo",
            now=at(12),
            settings=ScheduleSettings(),
            jobs=[job(run=rec)],
            notifier=NullNotifier(),
            fetcher=None,
        )
        assert run.status is JobRunStatus.DONE
        assert run.details.get("manual") is True
        with pytest.raises(JobError):
            run_now(store, "nope", jobs=[job()], fetcher=None, notifier=NullNotifier())


def test_a_job_that_queues_reviews_fails_clearly_without_a_model() -> None:
    from questionme.review.service import resolve_target

    async def queues(ctx: JobContext) -> JobResult:
        ctx.queue_review(resolve_target(ctx.store, "mingstreet:stock/FAKEA"))
        return JobResult()

    j = Job(name="needs", description="", cadence=daily("09:00"), run=queues, needs_reviews=True)
    with Store.open() as store:
        run_tick(store, at(9, 1), [j])
        (run,) = store.job_runs.find(job="needs")
        assert run.status is JobRunStatus.FAILED
        assert "questionme setup" in (run.error or "")
        assert store.deliveries.find(
            kind=DeliveryKind.NOTICE.value, status=DeliveryStatus.PENDING.value
        )


def test_watch_jobs_with_nothing_watched_do_not_fail_without_a_model() -> None:
    from questionme.schedule.watch import CHANGE_TRIGGERS, WEEKLY_DEEP_REVIEW

    with Store.open() as store:
        for j in (CHANGE_TRIGGERS, WEEKLY_DEEP_REVIEW):
            run_now(store, j.name, jobs=[j], fetcher=None, notifier=NullNotifier())
            (run,) = store.job_runs.find(job=j.name)
            assert run.status is JobRunStatus.SKIPPED, run.error


def test_many_missed_slots_make_one_notice_and_urgent_notices_wait_out_quiet_hours() -> None:
    from questionme.schedule.settings import NotificationSettings

    notifier = NullNotifier()
    j = job(run=Recorder(), catch_up=timedelta(hours=1), notify_on_failure=True)
    # Quiet all day, so the urgent notice waits.
    quiet = ScheduleSettings(
        notifications=NotificationSettings(quiet_start="00:00", quiet_end="23:59")
    )
    with Store.open() as store:
        tick(
            store,
            now=at(8),
            settings=quiet,
            jobs=[j],
            fetcher=None,
            notifier=notifier,
            launcher=lambda rid: None,
        )
        later = THU + timedelta(days=6)
        tick(
            store,
            now=at(16, 0, later),
            settings=quiet,
            jobs=[j],
            fetcher=None,
            notifier=notifier,
            launcher=lambda rid: None,
        )
        notices = store.deliveries.find(kind=DeliveryKind.NOTICE.value)
        assert len(notices) == 1
        assert "times, from" in (notices[0].body or "")
        assert notifier.sent == []
        tick(
            store,
            now=at(16, 5, later),
            settings=ScheduleSettings(),
            jobs=[j],
            fetcher=None,
            notifier=notifier,
            launcher=lambda rid: None,
        )
        assert len(notifier.sent) == 1


def test_a_tick_pushes_a_new_data_problem() -> None:
    from questionme.schedule.settings import NotificationSettings
    from questionme.schemas import Domain, Severity, Target, TargetKind
    from schedule_fakes import finished_review

    notifier = NullNotifier()
    settings = ScheduleSettings(
        notifications=NotificationSettings(quiet_start=None, quiet_end=None)
    )
    with Store.open() as store:
        t = Target.create(TargetKind.MCP_RESOURCE, "fake:data_health", "fake:data_health")
        _, (q,) = finished_review(store, t, severities=[Severity.HIGH])
        store.questions.update(
            store.questions.require(q.id).model_copy(
                update={"domains": [Domain.DATA_SYSTEMS_INTEGRITY]}
            )
        )
        report = tick(
            store,
            now=q.created_at + timedelta(minutes=1),
            settings=settings,
            jobs=[],
            fetcher=None,
            notifier=notifier,
            launcher=lambda rid: None,
        )
        pushed = [store.deliveries.require(i) for i in report.sent]
        assert [d.question_ids for d in pushed] == [[q.id]]
        assert pushed[0].details == {"data_problem": True}
        assert len(notifier.sent) == 1
