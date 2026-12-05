"""``questionme hook``: the optional Claude Code hook, off by default.

Roadmap v3, "Where it runs": while building in Claude Code, "an optional hook (off by
default) when Claude finishes a task that touches engine or data code", with the questions
in the same Claude session. ``on`` adds the hook to Claude Code's user settings and turns it
on in QuestionMe's; ``off`` does the reverse; ``stop`` is what Claude Code runs. See
:mod:`questionme.onboarding.claude_hook`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

import typer

from questionme.i18n import list_sep, tr

if TYPE_CHECKING:
    from questionme.config.settings import Settings

app = typer.Typer(
    help="The optional Claude Code hook: questions when Claude changes engine or data code.\n\n"
    "Off by default.",
    no_args_is_help=True,
)


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="hook")


def _settings() -> Settings:
    from questionme.config.settings import SettingsError, load_settings

    try:
        return load_settings()
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc


def _save(settings: Settings, **changes: Any) -> None:
    from questionme.config.settings import save_settings

    hook = settings.claude_hook.model_copy(update=changes)
    save_settings(settings.model_copy(update={"claude_hook": hook}))


@app.command("on")
def on(
    repo: Annotated[
        list[Path] | None,
        typer.Option(
            "--repo",
            help="Only for this repository (repeat for more). Default: any repository.",
        ),
    ] = None,
) -> None:
    """Turn the hook on: when Claude finishes a task that changed engine or data code, it
    asks QuestionMe to question the change (a review, with its preview and cost)."""
    from questionme.onboarding.claude import find_claude_cli
    from questionme.onboarding.claude_hook import claude_settings_path, install

    if find_claude_cli() is None and not claude_settings_path().parent.is_dir():
        typer.echo(
            tr("Claude Code was not found here, so there is nothing to add the hook to."),
            err=True,
        )
        raise typer.Exit(code=2)
    settings = _settings()
    repos = list(settings.claude_hook.repos)
    for folder in repo or []:
        path = folder.expanduser().resolve()
        if not path.is_dir():
            typer.echo(tr("{path} is not a folder.", path=path), err=True)
            raise typer.Exit(code=2)
        if str(path) not in repos:
            repos.append(str(path))
    change = install()
    if not change.ok:
        typer.echo(tr("Claude Code's settings were not changed: {detail}", detail=change.detail))
        raise typer.Exit(code=1)
    _save(settings, enabled=True, repos=repos)
    typer.echo(
        tr("Claude Code hook on ({path}).", path=change.path)
        if change.state != "already"
        else tr("Claude Code hook already on ({path}).", path=change.path)
    )
    typer.echo(
        tr("Repositories: {repos}", repos=list_sep().join(repos))
        if repos
        else tr("Repositories: any repository Claude works in.")
    )
    typer.echo(
        tr(
            "Each new change to engine or data code asks for one review, which shows its "
            "estimated cost first and stays within your spend limits. Start a new Claude Code "
            "session to load the hook. `questionme hook off` turns it off."
        )
    )


@app.command("off")
def off() -> None:
    """Turn the hook off and remove it from Claude Code's settings."""
    from questionme.onboarding.claude_hook import uninstall

    settings = _settings()
    _save(settings, enabled=False)
    change = uninstall()
    if not change.ok:
        typer.echo(
            tr(
                "Turned off in QuestionMe, so it stays quiet, but Claude Code's settings were "
                "not changed: {detail}",
                detail=change.detail,
            )
        )
        raise typer.Exit(code=1)
    typer.echo(tr("Claude Code hook off."))


@app.command("status")
def status(as_json: Annotated[bool, typer.Option("--json")] = False) -> None:
    """Whether the hook is on, where, and what counts as engine or data code."""
    from questionme.onboarding.claude_hook import claude_settings_path, installed

    hook = _settings().claude_hook
    path = claude_settings_path()
    present = installed(path)
    if as_json:
        typer.echo(
            json.dumps(
                {
                    "enabled": hook.enabled,
                    "installed": present,
                    "claude_settings": str(path),
                    "repos": hook.repos,
                    "paths": hook.paths,
                    "skip": hook.skip,
                },
                indent=2,
            )
        )
        return
    if hook.enabled and present:
        typer.echo(tr("Claude Code hook: on ({path}).", path=path))
    elif hook.enabled:
        typer.echo(
            tr(
                "Claude Code hook: on in QuestionMe, but missing from {path}; run "
                "`questionme hook on` again.",
                path=path,
            )
        )
    elif present:
        typer.echo(
            tr(
                "Claude Code hook: off (it is still in {path}, and stays quiet; "
                "`questionme hook off` removes it).",
                path=path,
            )
        )
    else:
        typer.echo(tr("Claude Code hook: off (`questionme hook on` turns it on)."))
    typer.echo(
        tr("Repositories: {repos}", repos=list_sep().join(hook.repos))
        if hook.repos
        else tr("Repositories: any repository Claude works in.")
    )
    typer.echo(tr("Engine or data code: {patterns}", patterns=" ".join(hook.paths)))


@app.command("stop", hidden=True)
def stop() -> None:
    """What Claude Code runs when Claude finishes a turn (reads the event on stdin)."""
    import logging

    try:
        event = json.loads(sys.stdin.read() or "{}")
        if not isinstance(event, dict):
            return
        from questionme.config.settings import load_settings
        from questionme.onboarding.claude_hook import on_stop

        answer = on_stop(event, load_settings().claude_hook)
    except Exception:  # never fail Claude's turn: stay quiet
        logging.getLogger(__name__).debug("claude hook failed", exc_info=True)
        return
    if answer is not None:
        typer.echo(json.dumps(answer))
