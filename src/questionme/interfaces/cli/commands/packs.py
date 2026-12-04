"""``questionme packs``: see the packs reviews use, turn packs or single checks on or off,
and add folders with packs of your own.

Roadmap v3 operator controls: "Packs: turn on or off; edit knowledge and checks (versioned,
re-examined)". Settings live in ``packs`` in settings.json (``off`` and ``dirs``); see
:mod:`questionme.packs.configured` for how a pack of your own adds to or replaces a
built-in one.
"""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

import typer

from questionme.i18n import list_sep, pad, term, tr, width

if TYPE_CHECKING:
    from questionme.config.settings import Settings

app = typer.Typer(
    help="See the packs reviews use, turn packs or checks on or off, add your own packs.",
    no_args_is_help=True,
)


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="packs")


def _settings() -> Settings:
    from questionme.config.settings import SettingsError, load_settings

    try:
        return load_settings()
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc


def _save(settings: Settings, **changes: Any) -> None:
    from questionme.config.settings import save_settings

    packs = settings.packs.model_copy(update=changes)
    save_settings(settings.model_copy(update={"packs": packs}))


def _where(pack: Any, own: dict[str, Path], replaced: set[str]) -> tuple[str, str]:
    """``(English, shown)`` for where a pack comes from."""
    if pack.id not in own:
        return "built-in", tr("built-in")
    folder = str(own[pack.id])
    if pack.id in replaced:
        return (
            f"your folder {folder} (replaces the built-in pack)",
            tr("your folder {folder} (replaces the built-in pack)", folder=folder),
        )
    return f"your folder {folder}", tr("your folder {folder}", folder=folder)


@app.command("list")
def list_(
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """List every installed pack: version, topic, checks on, where it comes from, on or off."""
    import json

    from questionme.interfaces.cli.commands import json_in_english
    from questionme.packs.configured import inspect_installed, turned_off

    json_in_english(as_json)
    settings = _settings()
    found = inspect_installed(settings.packs.dirs)
    on, unknown = turned_off(found.packs, settings.packs.off)
    on_by_id = {p.id: p for p in on}
    rows = []
    for pack in sorted(found.packs, key=lambda p: (p.domain_number, p.id)):
        kept = on_by_id.get(pack.id)
        total = len(pack.checks())
        checks_on = len(kept.checks()) if kept is not None else 0
        where_en, where = _where(pack, found.own, found.replaced)
        rows.append((pack, kept is not None, checks_on, total, where_en, where))
    if as_json:
        typer.echo(
            json.dumps(
                {
                    "packs": [
                        {
                            "id": p.id,
                            "version": p.version,
                            "topic": p.domain.value,
                            "on": is_on,
                            "checks_on": checks_on,
                            "checks": total,
                            "from": where_en,
                        }
                        for p, is_on, checks_on, total, where_en, _ in rows
                    ],
                    "turned_off": list(settings.packs.off),
                    "not_found": unknown,
                    "folders": list(settings.packs.dirs),
                    "left_out": [{"folder": f, "why": why} for f, why in found.problems],
                },
                indent=2,
            )
        )
        return
    ids = max(width(p.id) for p, *_ in rows)
    versions = max(width(p.version) for p, *_ in rows)
    topics = max(width(term(p.domain)) for p, *_ in rows)
    for pack, is_on, checks_on, total, _, where in rows:
        if not is_on:
            state = tr("off")
        elif checks_on == total:
            state = tr("{count} checks", count=total)
        else:
            state = tr("{on} of {count} checks", on=checks_on, count=total)
        typer.echo(
            f"{pad(pack.id, ids)}  {pad(pack.version, versions)}  "
            f"{pad(term(pack.domain), topics)}  {pad(state, 16)}  {where}"
        )
    typer.echo("")
    on_count = sum(1 for _, is_on, *_ in rows if is_on)
    typer.echo(
        tr(
            "{on} of {count} pack(s) on. `questionme packs off <pack or check>` turns one off; "
            "a topic whose pack is off can still be questioned by open reasoning.",
            on=on_count,
            count=len(rows),
        )
    )
    for folder, why in found.problems:
        typer.echo(tr("Left out: {folder}: {why}", folder=folder, why=why))
    if unknown:
        typer.echo(
            tr(
                "Turned off but not installed (reviews skip these): {names}. "
                "`questionme packs on <name>` removes one.",
                names=list_sep().join(unknown),
            )
        )


def _names(settings: Settings) -> tuple[set[str], dict[str, str]]:
    """Installed pack ids, and check id -> its pack's id."""
    from questionme.packs.configured import load_installed

    packs = load_installed(settings)
    return {p.id for p in packs}, {c.id: p.id for p in packs for c in p.checks()}


def _canonical(name: str, pack_ids: set[str], check_ids: dict[str, str]) -> str | None:
    text = name.strip()
    if text in pack_ids:
        return text
    if text.lower() in pack_ids:
        return text.lower()
    if text.upper() in check_ids:
        return text.upper()
    return None


@app.command("off")
def off(
    names: Annotated[
        list[str], typer.Argument(help="Pack ids (backtesting) or check ids (FIN-BT-003).")
    ],
) -> None:
    """Turn packs or single checks off for every review, from the next one."""
    settings = _settings()
    pack_ids, check_ids = _names(settings)
    current = list(settings.packs.off)
    bad = [n for n in names if _canonical(n, pack_ids, check_ids) is None]
    if bad:
        typer.echo(
            tr(
                "No pack or check named {names} (`questionme packs list` shows the packs, "
                "`questionme thresholds list` the checks).",
                names=list_sep().join(bad),
            ),
            err=True,
        )
        raise typer.Exit(code=2)
    added: list[str] = []
    for name in names:
        canonical = _canonical(name, pack_ids, check_ids)
        assert canonical is not None
        if canonical not in current and canonical not in added:
            added.append(canonical)
    if not added:
        typer.echo(tr("Already off: {names}.", names=list_sep().join(names)))
        return
    _save(settings, off=[*current, *added])
    typer.echo(
        tr(
            "Turned off: {names}. Reviews leave them out from the next one.",
            names=list_sep().join(added),
        )
    )
    packs_off = [n for n in added if n in pack_ids]
    if packs_off:
        typer.echo(
            tr(
                "Their topics can still be questioned by open reasoning; to stop that too: "
                "`questionme settings set skip-domains <topics>`."
            )
        )


@app.command("on")
def on(
    names: Annotated[list[str], typer.Argument(help="Pack ids or check ids you turned off.")],
) -> None:
    """Turn packs or checks you turned off back on."""
    settings = _settings()
    current = list(settings.packs.off)
    lowered = {n.lower(): n for n in current}
    removed: list[str] = []
    missing: list[str] = []
    for name in names:
        stored = lowered.get(name.strip().lower())
        if stored is None:
            missing.append(name)
        elif stored not in removed:
            removed.append(stored)
    if removed:
        _save(settings, off=[n for n in current if n not in removed])
        typer.echo(tr("Turned back on: {names}.", names=list_sep().join(removed)))
        _, check_ids = _names(settings)
        left = set(current) - set(removed)
        still = [n for n in removed if check_ids.get(n.upper()) in left]
        if still:
            typer.echo(
                tr(
                    "{checks} stay off while their pack is off (`questionme packs on {pack}`).",
                    checks=list_sep().join(still),
                    pack=check_ids[still[0].upper()],
                )
            )
    if missing:
        typer.echo(tr("Not turned off, nothing to do: {names}.", names=list_sep().join(missing)))


@app.command("add-folder")
def add_folder(
    folder: Annotated[
        Path,
        typer.Argument(help="A pack folder (it has a pack.toml), or a folder of pack folders."),
    ],
) -> None:
    """Use the packs in a folder of yours in every review.

    A pack with a new id adds checks and knowledge to its topic. A pack with a built-in
    pack's id replaces it (copy the built-in pack, edit it, raise its version): its topic
    then waits for a new exam run, and so does every later edit."""
    from questionme.packs.configured import inspect_installed, pack_folders, pack_id

    settings = _settings()
    path = folder.expanduser().resolve()
    found_here = pack_folders(path)
    if not found_here:
        typer.echo(
            tr(
                "{folder} has no pack.toml, and no folder directly in it has one.",
                folder=path,
            ),
            err=True,
        )
        raise typer.Exit(code=2)
    dirs = list(settings.packs.dirs)
    if str(path) in dirs:
        typer.echo(tr("{folder} is already one of your pack folders.", folder=path))
        return
    trial = inspect_installed([*dirs, str(path)])
    new_ids = {pack_id(p) for p in found_here}
    problems = [
        (f, why)
        for f, why in trial.problems
        if f == str(path) or any(Path(f) == p for p in found_here)
    ]
    if problems:
        for f, why in problems:
            typer.echo(tr("Not added: {folder}: {why}", folder=f, why=why), err=True)
        raise typer.Exit(code=2)
    _save(settings, dirs=[*dirs, str(path)])
    replaced = sorted(new_ids & trial.replaced)
    added = sorted(new_ids - trial.replaced)
    if added:
        typer.echo(tr("Added your pack(s): {ids}.", ids=list_sep().join(added)))
    if replaced:
        typer.echo(
            tr(
                "Replacing the built-in pack(s): {ids}. Their topics wait for a new exam run: "
                "`questionme exams run {ids_args}`.",
                ids=list_sep().join(replaced),
                ids_args=" ".join(replaced),
            )
        )


@app.command("remove-folder")
def remove_folder(
    folder: Annotated[Path, typer.Argument(help="One of your pack folders.")],
) -> None:
    """Stop using the packs in a folder of yours (the folder itself is not touched)."""
    settings = _settings()
    dirs = list(settings.packs.dirs)
    path = folder.expanduser()
    wanted = {str(folder), str(path)}
    with contextlib.suppress(OSError):
        wanted.add(str(path.resolve()))
    kept = [d for d in dirs if d not in wanted and str(Path(d).expanduser()) not in wanted]
    if len(kept) == len(dirs):
        typer.echo(
            tr(
                "{folder} is not one of your pack folders ({folders}).",
                folder=folder,
                folders=list_sep().join(dirs) or tr("none"),
            ),
            err=True,
        )
        raise typer.Exit(code=2)
    _save(settings, dirs=kept)
    typer.echo(
        tr(
            "Removed {folder} from your pack folders (the folder itself is untouched). Reviews "
            "use the built-in pack again for any pack of yours that replaced one.",
            folder=folder,
        )
    )
