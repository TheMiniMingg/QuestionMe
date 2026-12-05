"""``questionme uninstall``: undo what setup changed outside the data folder.

Setup installs the background scheduler and adds QuestionMe to Claude Code and the Claude
desktop app; ``backup schedule`` adds a backup job. Removing the command alone would leave
those pointing at a program that is gone, so this removes them first. Your data folder and
keychain items stay until you delete them (docs/costs.md, "Removing it completely").
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer

from questionme.i18n import N_, labelled, tr


def register(app: typer.Typer) -> None:
    app.command("uninstall")(uninstall)


def _remove_command() -> str:
    """The command that removes QuestionMe itself, for how this copy was installed."""
    if (Path(sys.prefix) / "uv-receipt.toml").exists():
        return "uv tool uninstall questionme"
    if "pipx" in Path(sys.prefix).parts:
        return "pipx uninstall questionme"
    return "pip uninstall questionme"


def uninstall(
    yes: Annotated[
        bool, typer.Option("--yes", "-y", help="Do not ask before removing them.")
    ] = False,
) -> None:
    """Remove what setup added; your data and keys are kept.

    That is the scheduler, scheduled backups and the Claude entries."""
    from questionme.config.paths import data_dir
    from questionme.data import schedule as backup_schedule
    from questionme.onboarding import claude
    from questionme.schedule import install as scheduler

    if not yes and not typer.confirm(
        tr(
            "Remove QuestionMe's background jobs and its entries in Claude? Your data folder "
            "and keychain items are kept."
        ),
        default=True,
    ):
        typer.echo(tr("Nothing was removed."))
        raise typer.Exit(1)

    lines: list[tuple[str, str]] = []
    removed = scheduler.uninstall()
    lines.append((N_("Scheduler"), N_("removed") if removed else N_("was not installed")))
    backups = backup_schedule.uninstall()
    lines.append(
        (N_("Scheduled backups"), N_("removed") if backups.files else N_("were not set up"))
    )
    apps = [claude.unregister_claude_code(), claude.unregister_claude_desktop()]
    for result in apps:
        detail = {
            "not_installed": N_("not installed here"),
            "already": N_("QuestionMe was not added"),
        }.get(result.state, result.detail)
        lines.append((result.app, detail))
    for name, detail in lines:
        typer.echo("  " + labelled(tr(name), tr(detail)))
    failed = any(r.state == "failed" for r in apps)

    typer.echo("")
    typer.echo(
        tr(
            "Kept: your data folder ({folder}) and the keychain items under the service name "
            "questionme. docs/costs.md (Removing it completely) says how to delete them.",
            folder=data_dir(),
        )
    )
    typer.echo(
        tr(
            "Last step, which removes the command itself: {command}",
            command=_remove_command(),
        )
    )
    if failed:
        raise typer.Exit(1)
