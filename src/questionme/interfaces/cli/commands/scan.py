"""``questionme scan``: list what QuestionMe can see, then pick what to watch.

See :mod:`questionme.schedule.scan`. The scan makes no model call and changes nothing;
nothing is watched until you pick it.
"""

from __future__ import annotations

import json
import sys
from typing import Annotated

import typer

from questionme.interfaces.cli.commands import json_in_english


def register(app: typer.Typer) -> None:
    app.command("scan")(scan_cmd)


def scan_cmd(
    watch: Annotated[
        list[str] | None,
        typer.Option(
            "--watch",
            help="Watch this item from a scan (its locator, as the scan shows it); "
            "repeat for more. Lets QuestionMe read it first if it could not.",
        ),
    ] = None,
    offline: Annotated[
        bool,
        typer.Option(
            "--offline",
            help="Ask no website or service: list only what is on this computer and in your "
            "settings.",
        ),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON (in English).")] = False,
) -> None:
    """List everything QuestionMe can see, then pick what to watch.

    Groups your folders (and the projects in them), git and GitHub repositories, websites
    and connected tools, each with whether it is watched already and about what a review of
    it costs. Scanning makes no model call and changes nothing. On a terminal it then asks
    which to watch; `--watch` watches items without asking.
    """
    import asyncio

    from questionme.config.paths import data_dir
    from questionme.config.settings import load_settings
    from questionme.i18n import tr
    from questionme.schedule import scan as sc

    json_in_english(as_json)
    base = data_dir()
    settings = load_settings(base)
    if watch:
        _watch(base, settings, watch, as_json=as_json)
        return
    result = asyncio.run(sc.scan(base, settings, offline=offline))
    if as_json:
        typer.echo(json.dumps(result.as_dict(), indent=2, sort_keys=True))
        return
    numbered = _print(result)
    if not numbered:
        typer.echo(tr("Nothing to pick: everything QuestionMe can see is watched already."))
        return
    if not _asks():
        typer.echo(tr("Watch one with: questionme scan --watch <locator>"))
        return
    answer = typer.prompt(
        tr("Watch which? Numbers (such as 1 3 5-7), or Enter for none"),
        default="",
        show_default=False,
    ).strip()
    if not answer:
        typer.echo(tr("Nothing watched."))
        return
    chosen: list[sc.ScanItem] = []
    for number in _numbers(answer, len(numbered)):
        item = numbered[number - 1]
        if item not in chosen:
            chosen.append(item)
    typer.echo(sc.picked_month_note(chosen, result.costs))
    if sc.picked_warnings(chosen, result.costs) and not typer.confirm(
        tr("Watch them anyway?"), default=True
    ):
        typer.echo(tr("Nothing watched."))
        return
    _watch(base, settings, [i.locator for i in chosen], as_json=False)


def _numbers(answer: str, count: int) -> list[int]:
    """The numbers typed: ``1 3``, ``1, 3`` or a range ``5-7``, each from 1 to ``count``."""
    from questionme.i18n import tr

    out: list[int] = []
    for word in answer.replace(",", " ").split():
        first, dash, last = word.partition("-")
        if not first.isdigit() or (dash and not last.isdigit()):
            typer.echo(tr("Not a number from the list: {word}", word=word), err=True)
            raise typer.Exit(2)
        low, high = int(first), int(last) if dash else int(first)
        if not 1 <= low <= high <= count:
            typer.echo(tr("Not a number from the list: {word}", word=word), err=True)
            raise typer.Exit(2)
        out.extend(range(low, high + 1))
    return out


def _asks() -> bool:
    """Whether a person is at the terminal to answer which to watch."""
    return sys.stdin.isatty()


def _print(result: object) -> list:
    """Prints the scan; returns the rows that can be picked, in their numbered order."""
    from questionme.i18n import tr
    from questionme.schedule import scan as sc

    assert isinstance(result, sc.ScanResult)
    typer.echo(tr("What QuestionMe can see (this scan made no model call and changed nothing)"))
    numbered: list[sc.ScanItem] = []
    if not result.groups:
        typer.echo(
            tr(
                "QuestionMe may read nothing yet. Let it read a folder, a GitHub repository or "
                "a website with: questionme allow <folder, owner/repo or address>"
            )
        )
    for group in result.groups:
        typer.echo("")
        typer.echo(tr(sc.GROUP_TITLES[group.id]))
        if group.error:
            typer.echo("  " + tr("Could not read the list: {error}", error=group.error))
        for item in group.items:
            if item.watchable and item.state != "watched":
                numbered.append(item)
                mark = f"{len(numbered):>3}."
            else:
                mark = "   -"
            typer.echo(f"{mark} {item.name}")
            typer.echo("       " + sc.item_detail(item, result.scanned_at))
            cost = sc.item_cost(item)
            if cost:
                typer.echo("       " + cost)
            if item.watchable and item.state != "watched":
                typer.echo("       " + item.locator)
        if group.more:
            typer.echo("  " + tr("…and {count} more not shown", count=group.more))
        if group.id in sc.GROUP_NOTES:
            typer.echo("  " + tr(sc.GROUP_NOTES[group.id]))
    typer.echo("")
    typer.echo(sc.costs_note(result.costs))
    return numbered


def _watch(base: object, settings: object, locators: list[str], *, as_json: bool) -> None:
    from questionme.i18n import tr
    from questionme.schedule import scan as sc

    done = sc.watch_picks(base, settings, locators)  # type: ignore[arg-type]
    if as_json:
        typer.echo(json.dumps({"picked": [p.as_dict() for p in done]}, indent=2))
        if any(p.error for p in done):
            raise typer.Exit(2)
        return
    for p in done:
        if p.error:
            typer.echo(tr("Could not watch {locator}: {error}", locator=p.locator, error=p.error))
        elif p.already:
            typer.echo(tr("{name} was watched already.", name=p.name))
        else:
            if p.allowed_now:
                typer.echo(tr("QuestionMe may now read {locator}.", locator=p.locator))
            typer.echo(tr("Watching {name} ({id}).", name=p.name, id=p.target_id))
    if any(not p.error and not p.already for p in done):
        typer.echo(
            tr(
                "Changes are noticed from a first review: the Saturday one, or now with "
                "`questionme review <locator>`."
            )
        )
        from questionme.schedule.install import installed

        if installed() is None:
            typer.echo(tr("The scheduler runs the checks: questionme schedule install"))
    if any(p.error for p in done):
        raise typer.Exit(2)
