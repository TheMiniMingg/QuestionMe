"""``questionme replay``: run a past review again on exactly what it read.

Every review keeps a copy of each item it read; a replay serves those copies, and nothing
else, to today's model and packs (see ``questionme.replay.saved`` and docs/replay.md).
"""

from __future__ import annotations

import asyncio
from typing import Annotated, Any

import typer

from questionme.interfaces.cli.commands import json_in_english


def register(app: typer.Typer) -> None:
    app.command("replay")(replay)


def _engine_config(store: Any) -> Any:
    """Today's engine setup from settings, with its model layer on the user's store (so
    the replay counts toward their spend limits). Tests replace this."""
    from questionme.config.settings import load_settings
    from questionme.review.engine import settings_engine_config

    return settings_engine_config(store, load_settings(), connectors=())


def _confirm(review_id: str, reads: int, missing: int, cost: str) -> bool:
    import sys

    from questionme.config.settings import load_settings
    from questionme.i18n import tr

    try:
        preview = load_settings().review.preview
    except Exception:  # a broken settings file is reported when the replay starts
        preview = True
    if not preview or not sys.stdin.isatty():
        return True
    typer.echo(
        tr(
            "This runs review {id} again with your model on copies of the {count} item(s) it "
            "read. It cost ${cost}; a replay costs about the same and counts toward your "
            "spend limits.",
            id=review_id,
            count=reads,
            cost=cost,
        ),
        err=True,
    )
    if missing:
        typer.echo(
            tr("{count} of those copies are gone; the replay goes without them.", count=missing),
            err=True,
        )
    return typer.confirm(tr("Start it?"), default=True, err=True)


def replay(
    review_id: Annotated[str, typer.Argument(help="The review to run again.")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Start without asking first.")] = False,
    keep: Annotated[
        bool,
        typer.Option("--keep", help="Keep the replay's own store (under replays/) to look at."),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Run a past review again on what it read, with today's model and packs.

    It uses the saved copies of what the review read. Its questions are shown next to the
    original's and never join yours."""
    json_in_english(as_json)
    from questionme.config.settings import SettingsError
    from questionme.i18n import term, tr
    from questionme.replay.saved import (
        ReplayUnavailableError,
        check_replayable,
        original_cost,
        replay_review,
    )
    from questionme.store import Store

    with Store.open() as store:
        try:
            reads, missing = check_replayable(store, review_id)
        except ReplayUnavailableError as exc:
            typer.echo(str(exc), err=True)
            raise typer.Exit(code=1) from exc
        try:
            config = _engine_config(store)
        except SettingsError as exc:
            typer.echo(
                tr(
                    "No model provider is set up yet, so QuestionMe cannot replay a review. "
                    "Run `questionme setup`. ({error})",
                    error=exc,
                ),
                err=True,
            )
            raise typer.Exit(code=2) from exc
        cost = f"{original_cost(store, review_id):.2f}"
        if not (yes or as_json) and not _confirm(review_id, reads.count, len(missing), cost):
            typer.echo(tr("Not started."), err=True)
            return
        if not as_json:
            typer.echo(tr("Replaying review {id}...", id=review_id), err=True)
        result = asyncio.run(replay_review(store, review_id, config, keep_store=keep))
    if as_json:
        import json

        typer.echo(json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False))
        if result.status == "failed":
            raise typer.Exit(code=1)
        return
    typer.echo(
        tr(
            "Replay of review {id}: {status}, {served} read(s) served from copies, cost ${cost}.",
            id=review_id,
            status=term(result.status),
            served=result.served,
            cost=f"{float(result.cost_usd):.2f}",
        )
    )
    if result.error:
        typer.echo(tr("Error: {error}", error=result.error))
    typer.echo("")
    typer.echo(tr("Questions now ({count}):", count=len(result.questions)))
    for q in result.questions:
        typer.echo(f"  [{term(q.severity)}] {q.text}")
    typer.echo(tr("Questions then ({count}):", count=len(result.original_questions)))
    for o in result.original_questions:
        typer.echo(f"  [{term(o.severity)}] {o.text}")
    if result.refused:
        typer.echo("")
        typer.echo(
            tr(
                "Asked for {count} item(s) the original review did not read (refused):",
                count=len(result.refused),
            )
        )
        for loc in result.refused[:20]:
            typer.echo(f"  {loc}")
    if result.missing_copies:
        typer.echo(
            tr(
                "{count} copies were gone, so those reads were refused.",
                count=len(result.missing_copies),
            )
        )
    if result.store_dir:
        typer.echo(tr("The replay's store is in {path}.", path=result.store_dir))
    if result.status == "failed":
        raise typer.Exit(code=1)
