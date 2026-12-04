"""``questionme pause`` and ``questionme resume``: stop QuestionMe's scheduled work, and start
it again.

While paused, no sweep, digest, follow-up or watch runs and no scheduled review starts, so
nothing is spent on models in the background (``schedule/pause.py``). The scheduler stays
installed; ``questionme schedule uninstall`` removes it altogether.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Annotated

import typer


def register(app: typer.Typer) -> None:
    app.command("pause")(pause_cmd)
    app.command("resume")(resume_cmd)


def pause_cmd(
    days: Annotated[
        int | None,
        typer.Option("--days", min=1, max=365, help="Resume by itself after this many days."),
    ] = None,
    hours: Annotated[
        int | None,
        typer.Option("--hours", min=1, max=720, help="Resume by itself after this many hours."),
    ] = None,
    stop_running: Annotated[
        bool,
        typer.Option(
            "--stop-running",
            help="Also stop the scheduled reviews running now (each stops at its next step).",
        ),
    ] = False,
) -> None:
    """Pause scheduled work (sweeps, digests, scheduled reviews) until you resume."""
    from questionme.i18n import tr
    from questionme.schedule.install import installed
    from questionme.schedule.pause import pause
    from questionme.schemas import utcnow
    from questionme.store import Store

    if days is not None and hours is not None:
        raise typer.BadParameter(tr("give --days or --hours, not both"))
    now = utcnow()
    length = timedelta(days=days) if days else timedelta(hours=hours) if hours else None
    with Store.open() as store:
        done = pause(
            store,
            now=now,
            until=now + length if length is not None else None,
            stop_running=stop_running,
        )
    typer.echo(tr("QuestionMe is now {pause}.", pause=done.pause.line()))
    typer.echo(
        tr(
            "Until then no sweep, digest, follow-up or scheduled review runs, so nothing calls "
            "a model in the background. Scheduled backups still run."
        )
    )
    if done.cancelled:
        typer.echo(
            tr(
                "Cancelled {count} scheduled review(s) that had not started.",
                count=len(done.cancelled),
            )
        )
    if done.stopped:
        typer.echo(
            tr(
                "Told {count} running scheduled review(s) to stop at their next step.",
                count=len(done.stopped),
            )
        )
    if done.still_running:
        typer.echo(
            tr(
                "{count} review(s) still running; each finishes within its own budget. "
                "Stop one with `questionme reviews <id> --cancel`.",
                count=done.still_running,
            )
        )
    typer.echo(
        tr(
            "Reviews you start yourself still run, and the PR check on GitHub runs on its "
            "own (docs/costs.md says how to turn each off)."
        )
    )
    if installed() is None:
        typer.echo(tr("The scheduler is not installed, so nothing was running on a schedule."))
    typer.echo(tr("Start again with: questionme resume"))


def resume_cmd() -> None:
    """Start scheduled work again after `questionme pause`."""
    from questionme.i18n import tr
    from questionme.schedule.pause import resume
    from questionme.schemas import utcnow
    from questionme.store import Store

    with Store.open() as store:
        ended = resume(store, now=utcnow())
    if ended is None:
        typer.echo(tr("QuestionMe is not paused."))
        return
    typer.echo(
        tr(
            "Resumed. Each job starts again from now; what it would have run while paused is "
            "skipped, not reported as missed."
        )
    )
