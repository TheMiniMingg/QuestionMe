"""``questionme doctor``: one screen that says what works and how to fix what does not."""

from __future__ import annotations

from typing import Annotated

import typer

from questionme.interfaces.cli.commands import json_in_english


def register(app: typer.Typer) -> None:
    app.command("doctor")(doctor)


def doctor(
    online: Annotated[
        bool,
        typer.Option(
            "--online",
            help="Also check GitHub for a newer release and read each connected source once.",
        ),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Check the model, key, connected sources, Claude, the scheduler and notifications."""
    json_in_english(as_json)
    import json

    from questionme.onboarding.doctor import Context, run_checks, worst
    from questionme.schedule.install import loaded

    checks = run_checks(Context(online=online, scheduler_loaded=loaded))
    if as_json:
        typer.echo(
            json.dumps(
                [
                    {"name": c.name, "state": c.state, "detail": c.detail, "fix": c.fix}
                    for c in checks
                ],
                indent=2,
            )
        )
    else:
        for check in checks:
            typer.echo(check.line())
    if worst(checks) == "fail":
        raise typer.Exit(1)
