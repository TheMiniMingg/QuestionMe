"""``questionme thresholds``: see and change the numbers checks compare facts with.

Every threshold of every pack is listed in docs/thresholds.md, with its key, its default,
whether it is a judgement call, and an example that fires. ``set`` stores your own value in
settings (``thresholds``, by check id and then key); reviews use it from the next run, and a
question from that check says which line it used. ``reset`` goes back to the pack's value.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer

from questionme.i18n import N_, labelled, list_sep, pad, tr, width

if TYPE_CHECKING:
    from questionme.config.settings import Settings
    from questionme.packs.thresholds import Threshold

app = typer.Typer(
    help="See and change the thresholds that make checks fire.",
    no_args_is_help=True,
)


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="thresholds")


def _settings() -> Settings:
    from questionme.config.settings import SettingsError, load_settings

    try:
        return load_settings()
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc


def _save(settings: Settings, thresholds: dict[str, dict[str, float]]) -> None:
    from questionme.config.settings import save_settings

    save_settings(settings.model_copy(update={"thresholds": thresholds}))


def _all() -> list[Threshold]:
    from questionme.packs.configured import load_installed
    from questionme.packs.thresholds import all_thresholds

    return all_thresholds(load_installed())


def _fmt(value: float) -> str:
    return f"{value:g}"


#: How each kind of threshold is shown (``Threshold.kind`` stays English for JSON).
KINDS = {
    "judgement call": N_("judgement call"),
    "from a source": N_("from a source"),
    "explained": N_("explained"),
}


def _kind(kind: str) -> str:
    return tr(KINDS[kind]) if kind in KINDS else kind


def _yours(mine: dict[str, dict[str, float]], t: Threshold) -> float | None:
    return mine.get(t.check_id, {}).get(t.key)


def _find(items: list[Threshold], check_id: str) -> list[Threshold]:
    from questionme.packs.configured import load_installed

    found = [t for t in items if t.check_id == check_id.upper()]
    if not found:
        exists = any(c.id == check_id.upper() for p in load_installed() for c in p.checks())
        message = (
            tr(
                "{check} has no thresholds to change (its trigger compares with 0 or 1 only).",
                check=check_id,
            )
            if exists
            else tr(
                "{check} is not a check id (`questionme thresholds list` shows them).",
                check=check_id,
            )
        )
        typer.echo(message, err=True)
        raise typer.Exit(code=2)
    return found


@app.command("list")
def list_(
    only: Annotated[
        list[str] | None,
        typer.Argument(help="Check ids (FIN-FA-002) or pack ids (fundamentals) to show."),
    ] = None,
    changed: Annotated[
        bool, typer.Option("--changed", help="Only the thresholds you changed.")
    ] = False,
    judgement: Annotated[
        bool, typer.Option("--judgement", help="Only the judgement calls (no cited source).")
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """List thresholds: check, key, the pack's value, yours, and what kind of number it is."""
    import json

    from questionme.interfaces.cli.commands import json_in_english
    from questionme.packs.thresholds import JUDGEMENT

    json_in_english(as_json)
    mine = _settings().thresholds
    items = _all()
    if only:
        wanted = {o.upper() for o in only} | {o.lower() for o in only}
        known = {t.check_id for t in items} | {t.pack_id for t in items}
        unknown = sorted(o for o in only if o.upper() not in known and o.lower() not in known)
        if unknown:
            typer.echo(
                tr(
                    "No thresholds for {names} (a check id like FIN-FA-002 or a pack id like "
                    "fundamentals).",
                    names=list_sep().join(unknown),
                ),
                err=True,
            )
            raise typer.Exit(code=2)
        items = [t for t in items if t.check_id in wanted or t.pack_id in wanted]
    if changed:
        items = [t for t in items if _yours(mine, t) is not None]
    if judgement:
        items = [t for t in items if t.kind == JUDGEMENT]
    if as_json:
        typer.echo(
            json.dumps(
                [
                    {
                        "check": t.check_id,
                        "key": t.key,
                        "pack": t.pack_id,
                        "default": t.value,
                        "yours": _yours(mine, t),
                        "kind": t.kind,
                        "condition": t.condition,
                    }
                    for t in items
                ],
                indent=2,
            )
        )
        return
    if not items:
        typer.echo(
            tr("You have not changed any threshold; every check uses its pack's values.")
            if changed
            else tr("No thresholds match.")
        )
        return
    names = max(len(f"{t.check_id} {t.key}") for t in items)
    rows = []
    for t in items:
        yours = _yours(mine, t)
        value = (
            tr("{yours} (yours; pack {pack})", yours=_fmt(yours), pack=t.literal)
            if yours is not None
            else t.literal
        )
        rows.append((f"{t.check_id} {t.key}", value, labelled(_kind(t.kind), t.condition)))
    values = max(10, *(width(v) for _, v, _ in rows))
    for name, value, rest in rows:
        typer.echo(f"{name:<{names}}  {pad(value, values)}  {rest}")
    typer.echo("")
    typer.echo(
        tr(
            "{count} threshold(s). `questionme thresholds show <check>` explains one; "
            "docs/thresholds.md lists them all with their basis.",
            count=len(items),
        )
    )


@app.command("show")
def show(check_id: Annotated[str, typer.Argument(help="A check id, like FIN-FA-002.")]) -> None:
    """Explain one check's thresholds: what fires, the basis, an example, and your values."""
    mine = _settings().thresholds
    found = _find(_all(), check_id)
    first = found[0]
    typer.echo(
        tr(
            "{check} {title} ({pack}, wave {wave})",
            check=first.check_id,
            title=first.check_title,
            pack=first.pack_name,
            wave=first.wave,
        )
    )
    typer.echo(labelled(tr("Fires when"), first.trigger_text))
    typer.echo(labelled(tr("Basis"), first.basis))
    for t in found:
        yours = _yours(mine, t)
        typer.echo("")
        typer.echo(f"  {labelled(t.key, t.literal + tr(' ({detail})', detail=_kind(t.kind)))}")
        typer.echo(f"    {labelled(tr('in'), t.condition)}")
        if yours is not None:
            typer.echo(f"    {labelled(tr('yours'), _fmt(yours))}")
        if t.example:
            typer.echo(f"    {labelled(tr('fires for'), t.example)}")
    typer.echo("")
    typer.echo(
        tr(
            "Change one with `questionme thresholds set {check} <key> <value>`.",
            check=first.check_id,
        )
    )


@app.command("set", context_settings={"ignore_unknown_options": True})
def set_(
    check_id: Annotated[str, typer.Argument(help="A check id, like FIN-FA-002.")],
    key: Annotated[str, typer.Argument(help="The threshold's key (`thresholds show` lists them).")],
    value: Annotated[str, typer.Argument(help="Your value, as a plain number (0.3, not 30%).")],
) -> None:
    """Use your own value for one threshold in every review from now on."""
    settings = _settings()
    found = _find(_all(), check_id)
    target = next((t for t in found if t.key == key), None)
    if target is None:
        typer.echo(
            tr(
                "{check} has no threshold {key!r} (it has: {keys}).",
                check=found[0].check_id,
                key=key,
                keys=list_sep().join(t.key for t in found),
            ),
            err=True,
        )
        raise typer.Exit(code=2)
    number = _plain_number(value)
    if number is None:
        typer.echo(
            tr(
                "{value!r} is not a plain number. Write fractions as decimals (0.3 for 30%, "
                "not 30% or 0,3), the same way the pack does.",
                value=value,
            ),
            err=True,
        )
        raise typer.Exit(code=2)
    mine = {k: dict(v) for k, v in settings.thresholds.items()}
    values = mine.setdefault(target.check_id, {})
    if number == target.value:
        values.pop(target.key, None)
        message = tr(
            "{check} {key}: {value} is the pack's own value.",
            check=target.check_id,
            key=target.key,
            value=target.literal,
        )
    else:
        values[target.key] = number
        message = tr(
            "{check} {key}: now {value} (pack: {pack}). Reviews use it from the next run.",
            check=target.check_id,
            key=target.key,
            value=_fmt(number),
            pack=target.literal,
        )
    _save(settings, {k: v for k, v in mine.items() if v})
    typer.echo(message)
    if number != target.value and _crosses_sign(target.value, number):
        typer.echo(
            tr(
                "Note: {value} has the opposite sign to the pack's {pack}; check that is what "
                "you meant for: {condition}",
                value=_fmt(number),
                pack=target.literal,
                condition=target.condition,
            )
        )


#: A number as the packs write it; thousands may be grouped with commas (25,000).
_PLAIN = re.compile(r"^[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)?(?:\.\d+)?(?:[eE][+-]?\d+)?$")


def _plain_number(text: str) -> float | None:
    """``text`` as a finite number, or None. A comma only groups thousands, so the decimal
    comma of "0,3" is refused rather than read as 3."""
    text = text.strip()
    if not text or not _PLAIN.match(text) or not any(ch.isdigit() for ch in text):
        return None
    number = float(text.replace(",", ""))
    return number if math.isfinite(number) else None


def _crosses_sign(default: float, new: float) -> bool:
    return default * new < 0


@app.command("reset")
def reset(
    check_id: Annotated[
        str | None, typer.Argument(help="A check id; leave out with --all.")
    ] = None,
    key: Annotated[
        str | None, typer.Argument(help="One key; leave out for the whole check.")
    ] = None,
    all_: Annotated[bool, typer.Option("--all", help="Reset every threshold you changed.")] = False,
) -> None:
    """Go back to the pack's value for one threshold, one check, or everything."""
    settings = _settings()
    mine = {k: dict(v) for k, v in settings.thresholds.items()}
    if all_:
        if check_id is not None:
            typer.echo(tr("Give a check id or --all, not both."), err=True)
            raise typer.Exit(code=2)
        count = sum(len(v) for v in mine.values())
        _save(settings, {})
        typer.echo(
            tr("Reset {count} threshold(s); every check uses its pack's values.", count=count)
        )
        return
    if check_id is None:
        typer.echo(tr("Give a check id (and optionally a key), or --all."), err=True)
        raise typer.Exit(code=2)
    # A setting for a check that was renamed can still be removed: match it as stored.
    stored = next((c for c in mine if c == check_id.upper()), None)
    if stored is None or (key is not None and key not in mine[stored]):
        what = f"{check_id.upper()} {key}" if key else check_id.upper()
        typer.echo(labelled(what, tr("nothing to reset (you have not changed it).")))
        return
    if key is None:
        count = len(mine.pop(stored))
    else:
        mine[stored].pop(key)
        count = 1
    _save(settings, {k: v for k, v in mine.items() if v})
    typer.echo(labelled(stored, tr("reset {count} threshold(s) to the pack's value.", count=count)))


@app.command("doc")
def doc(
    write: Annotated[
        Path | None,
        typer.Option("--write", help="Write the list to this file instead of printing it."),
    ] = None,
) -> None:
    """Print the full list of thresholds as Markdown (docs/thresholds.md is made this way)."""
    from questionme.packs.loader import load_packs
    from questionme.packs.thresholds import render_markdown

    text = render_markdown(load_packs())
    if write is None:
        typer.echo(text, nl=False)
        return
    write.write_text(text, encoding="utf-8")
    typer.echo(tr("Wrote {path} ({count} lines).", path=write, count=text.count("\n")))
