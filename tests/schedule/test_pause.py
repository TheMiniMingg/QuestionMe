"""`questionme pause` and `resume`: a paused scheduler runs nothing and starts no review, and
resuming neither runs nor reports what it skipped."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

from typer.testing import CliRunner

from questionme.interfaces.cli.app import build_app
from questionme.review.service import create_review, resolve_target
from questionme.schedule.cadence import daily
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import NullNotifier
from questionme.schedule.health import compute
from questionme.schedule.jobs import Job, JobContext, JobResult
from questionme.schedule.pause import current_pause, pause, paused_now, resume
from questionme.schedule.runner import TickReport, tick
from questionme.schedule.settings import ScheduleSettings
from questionme.schemas import (
    Actor,
    ActorKind,
    DeliveryKind,
    ReviewStatus,
    TargetKind,
)
from questionme.store import Store

THU = datetime(2026, 12, 3, tzinfo=MARKET_TZ)


def at(hour: int, minute: int = 0, day: datetime = THU) -> datetime:
    return day.replace(hour=hour, minute=minute)


class Recorder:
    def __init__(self) -> None:
        self.slots: list[datetime] = []

    async def __call__(self, ctx: JobContext) -> JobResult:
        self.slots.append(ctx.slot)
        return JobResult(summary="ok")


def job(run: Recorder, catch_up: timedelta = timedelta(hours=1)) -> Job:
    return Job(
        name="demo",
        description="test job",
        cadence=daily("09:00", "15:00"),
        run=run,
        catch_up=catch_up,
    )


def run_tick(
    store: Store, now: datetime, jobs: list[Job], started: list[str] | None = None
) -> TickReport:
    return tick(
        store,
        now=now,
        settings=ScheduleSettings(),
        jobs=jobs,
        fetcher=None,
        notifier=NullNotifier(),
        launcher=started.append if started is not None else (lambda rid: None),
    )


SCHEDULER = Actor(kind=ActorKind.SCHEDULER, name="questionme-scheduler")


def _review(store: Store, actor: Actor = SCHEDULER, status: ReviewStatus | None = None):
    target = resolve_target(store, "docs/plan.md", kind=TargetKind.DOCUMENT)
    review = create_review(store, target, requested_by=actor)
    if status is not None:
        review = store.reviews.update(review.model_copy(update={"status": status}))
    return review


def test_a_paused_tick_runs_no_job_and_starts_no_review() -> None:
    rec = Recorder()
    started: list[str] = []
    with Store.open() as store:
        pause(store, now=at(8, 0))
        queued = _review(store)  # queued after the pause, as by a job already running
        report = run_tick(store, at(9, 1), [job(rec)], started)
        assert report.paused
        assert "paused" in report.summary()
        assert rec.slots == []
        assert started == []
        assert store.reviews.require(queued.id).status is ReviewStatus.QUEUED
        assert store.job_runs.count(job="demo") == 0
        # The scheduler still says it is alive.
        assert compute(store, since=at(0, 0), now=at(9, 2)).last_tick == at(9, 1)


def test_pausing_cancels_waiting_scheduled_reviews_and_leaves_running_and_own_ones() -> None:
    with Store.open() as store:
        waiting = _review(store)
        running = _review(store, status=ReviewStatus.RUNNING)
        mine = _review(store, actor=Actor.user())
        done = pause(store, now=at(8, 0))
        assert done.cancelled == [waiting.id]
        assert done.stopped == []
        assert done.still_running == 1
        assert store.reviews.require(waiting.id).status is ReviewStatus.CANCELLED
        assert store.reviews.require(running.id).status is ReviewStatus.RUNNING
        assert store.reviews.require(mine.id).status is ReviewStatus.QUEUED


def test_stop_running_tells_running_scheduled_reviews_to_stop() -> None:
    with Store.open() as store:
        running = _review(store, status=ReviewStatus.RUNNING)
        done = pause(store, now=at(8, 0), stop_running=True)
        assert done.stopped == [running.id]
        assert done.still_running == 0
        assert store.reviews.require(running.id).status is ReviewStatus.CANCELLED


def test_resuming_neither_runs_nor_reports_the_slots_it_skipped() -> None:
    rec = Recorder()
    j = job(rec)
    with Store.open() as store:
        run_tick(store, at(8, 0), [j])
        pause(store, now=at(8, 30))
        for day in range(0, 5):  # the scheduler kept ticking while paused
            run_tick(store, at(10, 0, THU + timedelta(days=day)), [j])
        assert rec.slots == []
        assert resume(store, now=at(8, 0, THU + timedelta(days=5))) is not None
        assert current_pause(store) is None
        report = run_tick(store, at(9, 10, THU + timedelta(days=5)), [j])
        assert not report.missed
        assert store.job_runs.count(job="demo", status="missed") == 0
        assert store.deliveries.count(kind=DeliveryKind.NOTICE.value) == 0
        assert rec.slots == [at(9, 0, THU + timedelta(days=5))]


def test_a_pause_with_an_end_lifts_itself_and_jobs_start_from_its_end() -> None:
    rec = Recorder()
    j = job(rec)
    with Store.open() as store:
        run_tick(store, at(8, 0), [j])
        pause(store, now=at(8, 30), until=at(14, 30))
        assert run_tick(store, at(9, 5), [j]).paused
        assert paused_now(store, at(14, 0)) is not None
        assert paused_now(store, at(14, 30)) is None
        # The computer slept through the end of the pause: the 15:00 slot after it runs,
        # the 09:00 one inside it does not, and nothing is reported missed.
        report = run_tick(store, at(15, 20), [j])
        assert not report.paused
        assert rec.slots == [at(15, 0)]
        assert not report.missed
        assert current_pause(store) is None


def test_resuming_after_a_pause_ran_out_keeps_what_came_due_after_it() -> None:
    rec = Recorder()
    j = job(rec)
    with Store.open() as store:
        run_tick(store, at(8, 0), [j])
        pause(store, now=at(8, 30), until=at(8, 50))
        # No tick saw the end (the computer slept); the user resumes by hand at 09:20.
        resume(store, now=at(9, 20), jobs=[j])
        run_tick(store, at(9, 25), [j])
        assert rec.slots == [at(9, 0)]


def test_an_unreadable_pause_is_no_pause() -> None:
    from questionme.schedule.health import SCHEDULER_STATE
    from questionme.schedule.jobs import state_set

    with Store.open() as store:
        state_set(store, SCHEDULER_STATE, "paused", {"since": "not a time"})
        assert current_pause(store) is None


# --------------------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------------------

runner = CliRunner()


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


def test_pause_and_resume_commands() -> None:
    with Store.open() as store:
        waiting = _review(store)
    paused = cli("pause", "--days", "3")
    assert paused.exit_code == 0, paused.output
    assert "QuestionMe is now paused until" in paused.output
    assert "Cancelled 1 scheduled review(s)" in paused.output
    assert "questionme resume" in paused.output
    with Store.open() as store:
        held = current_pause(store)
        assert held is not None
        assert held.until is not None
        assert held.until - held.since == timedelta(days=3)
        assert store.reviews.require(waiting.id).status is ReviewStatus.CANCELLED

    status = json.loads(cli("schedule", "status", "--json").output)
    assert status["paused"].startswith("paused until")
    assert "paused until" in status["health"]

    assert "--days or --hours" in cli("pause", "--days", "1", "--hours", "2").output

    resumed = cli("resume")
    assert resumed.exit_code == 0, resumed.output
    assert "Resumed" in resumed.output
    assert "not paused" in cli("resume").output
    assert json.loads(cli("schedule", "status", "--json").output)["paused"] is None


def test_pause_without_an_end_lasts_until_resume() -> None:
    out = cli("pause")
    assert out.exit_code == 0, out.output
    assert "until you run `questionme resume`" in out.output
    with Store.open() as store:
        held = current_pause(store)
        assert held is not None
        assert held.until is None
        assert paused_now(store, held.since + timedelta(days=400)) is not None


def test_doctor_says_the_scheduler_is_paused(monkeypatch) -> None:
    from questionme.onboarding.doctor import Context, _scheduler
    from questionme.schedule.health import SCHEDULER_STATE
    from questionme.schedule.jobs import state_set
    from questionme.schemas import utcnow

    now = utcnow()
    with Store.open() as store:
        state_set(store, SCHEDULER_STATE, "last_tick", now.isoformat())
        pause(store, now=now)
    import questionme.schedule.install as install

    monkeypatch.setattr(install, "installed", lambda **_: install.launchd_path())
    check = _scheduler(Context(platform="linux", now=now, scheduler_loaded=lambda: True))
    assert check.state == "off"
    assert "paused until" in check.detail
    assert check.fix == "questionme resume"


def test_the_health_line_says_when_it_is_paused() -> None:
    with Store.open() as store:
        pause(store, now=at(8, 0), until=at(8, 0) + timedelta(hours=5))
        line = compute(store, since=at(0, 0), now=at(9, 0)).line()
    assert "paused until" in line
