"""Schedule commands: ``schedule`` (install, status, run, tick), ``digest`` and ``learning``.

``questionme schedule install`` sets up the launchd agent (macOS) or systemd user timer
(Linux) that runs the scheduler every 5 minutes and catches up after sleep.
``questionme schedule status`` shows the health line, each job's next and last runs and
anything missed. ``questionme digest`` shows the latest morning digest. ``questionme
learning`` lists the monthly report's proposals; ``approve`` and ``reject`` are your
decisions (typed here, they count), and ``apply`` applies approved ones once their exams
have passed.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Annotated, Any

import typer

from questionme.interfaces.cli.commands import json_in_english

schedule_app = typer.Typer(
    help="Run QuestionMe on a schedule: a morning digest, sweeps and reports.",
    no_args_is_help=True,
)
learning_app = typer.Typer(
    help="The monthly learning report: proposed changes you approve or reject.",
    no_args_is_help=True,
)


def register(app: typer.Typer) -> None:
    app.add_typer(schedule_app, name="schedule")
    app.add_typer(learning_app, name="learning")
    app.command("digest")(digest)


def _user() -> Any:
    from questionme.review.service import os_user
    from questionme.schemas import Actor

    return Actor.user(os_user())


# --------------------------------------------------------------------------------------
# schedule
# --------------------------------------------------------------------------------------


@schedule_app.command("install")
def install_cmd() -> None:
    """Install the background scheduler (launchd on macOS, systemd user timer on Linux)."""
    from questionme.i18n import tr
    from questionme.schedule.install import install

    try:
        result = install()
    except RuntimeError as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(tr("Wrote {path}: {message}.", path=result.path, message=tr(result.message)))
    if not result.loaded:
        raise typer.Exit(1)
    typer.echo(
        tr(
            "The scheduler runs every 5 minutes and when the computer wakes. Check it with "
            "`questionme schedule status`."
        )
    )


@schedule_app.command("uninstall")
def uninstall_cmd() -> None:
    """Remove the background scheduler. Stored runs and digests are kept."""
    from questionme.i18n import list_sep, tr
    from questionme.schedule.install import uninstall

    removed = uninstall()
    typer.echo(
        tr("Removed {paths}", paths=list_sep().join(str(p) for p in removed))
        if removed
        else tr("Not installed.")
    )


@schedule_app.command("status")
def status(
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Health line, each job's last and next run, and recent misses or failures."""
    json_in_english(as_json)
    from questionme.i18n import fmt_market_time, item_sep, term, tr
    from questionme.schedule.calendar import MarketCalendar
    from questionme.schedule.health import compute
    from questionme.schedule.install import installed
    from questionme.schedule.jobs import all_jobs, for_this_install, unknown_job_names
    from questionme.schedule.settings import load_schedule_settings
    from questionme.schemas import utcnow
    from questionme.store import Store

    settings = load_schedule_settings()
    calendar = MarketCalendar(settings.extra_closures)
    now = utcnow()
    with Store.open() as store:
        health = compute(store, since=now - timedelta(days=1), now=now)
        jobs = []
        for job in for_this_install(all_jobs()):
            cadence = job.cadence_for(settings)
            nxt = next(iter(cadence.slots(now, now + timedelta(days=40), calendar)), None)
            last = store.job_runs.find(job=job.name, order_by="slot", descending=True, limit=1)
            jobs.append(
                {
                    "job": job.name,
                    "enabled": job.enabled(settings),
                    "when": cadence.describe(),
                    "next": fmt_market_time(nxt) if nxt else None,
                    "last": (
                        {
                            "slot": fmt_market_time(last[0].slot),
                            "status": last[0].status.value,
                            "summary": last[0].summary,
                            "error": last[0].error,
                        }
                        if last
                        else None
                    ),
                }
            )
    unknown = unknown_job_names(settings)
    payload = {
        "installed": str(installed()) if installed() else None,
        "health": health.line(),
        "paused": health.paused.line() if health.paused is not None else None,
        "notices": [*health.notices(), *([unknown] if unknown else [])],
        "jobs": jobs,
    }
    if as_json:
        typer.echo(json.dumps(payload, indent=2, default=str))
        return
    typer.echo(
        tr("Installed: {path}", path=payload["installed"])
        if payload["installed"]
        else tr("Not installed: run `questionme schedule install`.")
    )
    typer.echo(tr("Health (last 24 h): {line}", line=payload["health"]))
    for n in payload["notices"]:
        typer.echo(f"  {n}")
    for j in jobs:
        last = j["last"]
        last_txt = (
            tr("last {time} {status}", time=last["slot"], status=term(last["status"]))
            if last
            else tr("never ran")
        )
        parts = [j["when"], tr("next {time}", time=j["next"] or "-"), last_txt]
        name = j["job"].ljust(max(16, *(len(x["job"]) for x in jobs)))
        typer.echo(f"[{_state(j['enabled'])}] {name} " + item_sep().join(parts))


def _state(enabled: bool) -> str:
    """``on``/``off`` for a job, padded to one width."""
    from questionme.i18n import pad, trc, width

    on, off = trc("job switch", "on"), trc("job switch", "off")
    return pad(on if enabled else off, max(width(on), width(off)))


@schedule_app.command("tick")
def tick_cmd() -> None:
    """Run whatever is due now (what the background scheduler does every 5 minutes)."""
    from questionme.schedule.runner import tick
    from questionme.store import Store

    with Store.open() as store:
        report = tick(store)
    typer.echo(report.summary())


@schedule_app.command("run")
def run_cmd(
    job: Annotated[
        str, typer.Argument(help="Job name, such as morning_digest or weekly_deep_review.")
    ],
) -> None:
    """Run one job now, outside its schedule (reviews it queues start on the next tick)."""
    from questionme.i18n import term, tr
    from questionme.schedule.jobs import JobError
    from questionme.schedule.runner import run_now, tick
    from questionme.schemas import JobRunStatus
    from questionme.store import Store

    with Store.open() as store:
        try:
            run = run_now(store, job)
        except JobError as exc:
            raise typer.BadParameter(str(exc)) from exc
        said = tr("{job}: {status}.", job=run.job, status=term(run.status))
        typer.echo(f"{said} {run.summary or run.error or ''}".strip())
        tick(store, only="__none__")  # deliver and start queued reviews now
    if run.status is JobRunStatus.FAILED:
        raise typer.Exit(code=1)


@schedule_app.command("jobs")
def jobs_cmd() -> None:
    """List every scheduled job, built in or added by a plugin."""
    from questionme.i18n import tr
    from questionme.schedule.jobs import all_jobs, for_this_install, unknown_job_names
    from questionme.schedule.settings import load_schedule_settings

    settings = load_schedule_settings()
    jobs = all_jobs()
    unknown = unknown_job_names(settings, jobs)  # every job counts as a real name
    jobs = for_this_install(jobs)
    columns = max(16, *(len(job.name) for job in jobs))
    for job in jobs:
        state = _state(job.enabled(settings))
        name = job.name.ljust(columns)
        typer.echo(f"[{state}] {name} {job.cadence_for(settings).describe()}")
        typer.echo(f"      {tr(job.description)}")
    if unknown:
        typer.echo(f"\n{unknown}")


# --------------------------------------------------------------------------------------
# digest
# --------------------------------------------------------------------------------------


def digest(
    now: Annotated[bool, typer.Option("--now", help="Build and send a digest now.")] = False,
) -> None:
    """Show the latest morning digest (or build one now with --now)."""
    from questionme.i18n import tr
    from questionme.schedule.digest import last_digest
    from questionme.store import Store

    with Store.open() as store:
        if now:
            from questionme.schedule.jobs import JobError
            from questionme.schedule.runner import run_now

            try:
                run_now(store, "morning_digest")
            except JobError as exc:
                raise typer.BadParameter(str(exc)) from exc
        latest = last_digest(store)
    if latest is None:
        typer.echo(
            tr(
                "No digest yet. The first one comes before the next open, or run "
                "`questionme digest --now`."
            )
        )
        return
    if latest.path and Path(latest.path).exists():
        typer.echo(Path(latest.path).read_text(encoding="utf-8"))
    else:
        typer.echo(latest.body or latest.title)


# --------------------------------------------------------------------------------------
# learning
# --------------------------------------------------------------------------------------


@learning_app.command("list")
def learning_list(
    status: Annotated[
        str | None,
        typer.Option(help="proposed, approved, blocked, applied, rejected or superseded."),
    ] = None,
) -> None:
    """Proposals from the monthly learning reports."""
    from questionme.i18n import term, tr
    from questionme.store import Store

    with Store.open() as store:
        filters: dict[str, Any] = {"status": status} if status else {}
        for p in store.proposals.find(order_by="created_at", descending=True, limit=100, **filters):
            typer.echo(
                f"{p.id} [{term(p.status)}] {p.report_month} {term(p.kind)} "
                f"{p.subject} {json.dumps(p.change)}"
            )
            typer.echo(f"    {p.rationale}")
            if p.note:
                typer.echo("    " + tr("note: {text}", text=p.note))


@learning_app.command("report")
def learning_report(
    month: Annotated[str | None, typer.Option(help="YYYY-MM; default last month.")] = None,
) -> None:
    """Make the learning report now and print it."""
    from questionme.schedule.learning import previous_month, propose, render_report
    from questionme.schedule.settings import load_schedule_settings
    from questionme.schemas import utcnow
    from questionme.store import Store

    month = month or previous_month(utcnow())
    settings = load_schedule_settings()
    with Store.open() as store:
        proposals = propose(store, month, min_questions=settings.learning.min_questions)
        typer.echo(render_report(store, month, proposals))


def _decide(proposal_id: str, approve: bool, note: str | None) -> None:
    from questionme.i18n import term, tr
    from questionme.schedule.learning import LearningError, decide
    from questionme.store import Store

    with Store.open() as store:
        try:
            p = decide(store, proposal_id, user=_user(), approve=approve, note=note)
        except LearningError as exc:
            raise typer.BadParameter(str(exc)) from exc
    typer.echo(tr("{job}: {status}.", job=p.id, status=term(p.status)))
    if approve:
        typer.echo(tr("It applies once its exams pass: `questionme learning apply`."))


@learning_app.command("approve")
def learning_approve(
    proposal_id: Annotated[str, typer.Argument()],
    note: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Approve a proposal (it is applied once its domains' exams pass)."""
    _decide(proposal_id, True, note)


@learning_app.command("reject")
def learning_reject(
    proposal_id: Annotated[str, typer.Argument()],
    note: Annotated[str | None, typer.Option()] = None,
) -> None:
    """Reject a proposal."""
    _decide(proposal_id, False, note)


@learning_app.command("apply")
def learning_apply() -> None:
    """Apply approved proposals whose exams have passed on your model."""
    from questionme.i18n import term, tr
    from questionme.schedule.learning import LearningError, apply_approved
    from questionme.store import Store

    with Store.open() as store:
        try:
            done = apply_approved(store)
        except LearningError as exc:
            raise typer.BadParameter(str(exc)) from exc
    if not done:
        typer.echo(tr("Nothing approved to apply."))
    for p in done:
        note = tr(" ({detail})", detail=p.note) if p.note else ""
        typer.echo(tr("{job}: {status}.", job=p.id, status=term(p.status) + note))


@learning_app.command("revert")
def learning_revert(proposal_id: Annotated[str, typer.Argument()]) -> None:
    """Undo an applied change."""
    from questionme.i18n import tr
    from questionme.schedule.learning import LearningError, revert
    from questionme.store import Store

    with Store.open() as store:
        try:
            p = revert(store, proposal_id, user=_user())
        except LearningError as exc:
            raise typer.BadParameter(str(exc)) from exc
    typer.echo(tr("{id}: reverted.", id=p.id))
