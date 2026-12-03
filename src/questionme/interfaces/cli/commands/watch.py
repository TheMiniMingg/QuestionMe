"""``questionme watch`` and ``unwatch``: review a target when it changes, and every week.

The scheduler (``questionme schedule install``) runs the two jobs; see
``schedule/watch.py``. A target is reviewed on change only after it has been reviewed once,
because the change is measured against that review's snapshot.
"""

from __future__ import annotations

from typing import Annotated, Any

import typer


def register(app: typer.Typer) -> None:
    app.command("watch")(watch_cmd)
    app.command("unwatch")(unwatch_cmd)


def _find_target(store: Any, ref: str, kind: str | None, *, create: bool = True) -> Any:
    from questionme.review import service
    from questionme.schemas import Target, TargetKind

    found = None
    if ref.startswith("tgt_"):
        found = store.targets.get(ref)
    else:
        try:
            target_kind = TargetKind(kind) if kind else None
        except ValueError as exc:
            raise typer.BadParameter(f"unknown kind {kind!r}") from exc
        if create:
            return service.resolve_target(store, ref, kind=target_kind)
        locator = service.normalize_locator(ref)
        tid = Target.stable_id_for(target_kind or service.infer_kind(locator), locator)
        found = store.targets.get(tid)
    if found is None:
        typer.echo(f"no target {ref}", err=True)
        raise typer.Exit(code=2)
    return found


def watch_cmd(
    target: Annotated[
        str | None,
        typer.Argument(help="Target id, path, owner/repo, URL or MCP locator. None: list."),
    ] = None,
    kind: Annotated[str | None, typer.Option(help="Target kind, as for `review`.")] = None,
    changes: Annotated[
        bool, typer.Option("--changes/--no-changes", help="Review it when it changes.")
    ] = True,
    weekly: Annotated[
        bool, typer.Option("--weekly/--no-weekly", help="Include it in the weekly deep review.")
    ] = True,
    min_hours: Annotated[
        float,
        typer.Option(min=0.25, max=168, help="Least hours between change-triggered reviews."),
    ] = 4,
) -> None:
    """Watch a target: a quick review when it changes and a deep one every Saturday."""
    from questionme.schedule.watch import WatchSettings, watch, watched
    from questionme.store import Store

    with Store.open() as store:
        if target is None:
            rows = watched(store)
            if not rows:
                typer.echo("Nothing is watched. Watch a target with: questionme watch <target>")
                return
            for t, s in rows:
                what = [w for w, on in (("on change", s.changes), ("weekly", s.weekly)) if on]
                typer.echo(f"{t.id}  {t.name}  ({', '.join(what) or 'paused'})")
            return
        if not changes and not weekly:
            raise typer.BadParameter("--no-changes and --no-weekly leave nothing to watch")
        t = _find_target(store, target, kind)
        watch(store, t, WatchSettings(changes=changes, weekly=weekly, min_hours=min_hours))
        typer.echo(f"Watching {t.name} ({t.id}).")
        if store.snapshots.find(target_id=t.id, limit=1) == [] and changes:
            typer.echo("Changes are measured from its last review; review it once to start.")
        typer.echo("The scheduler runs the checks: questionme schedule install")


def unwatch_cmd(
    target: Annotated[str, typer.Argument(help="Target id or locator.")],
    kind: Annotated[str | None, typer.Option(help="Target kind, as for `review`.")] = None,
) -> None:
    """Stop watching a target."""
    from questionme.schedule.watch import unwatch, watch_settings
    from questionme.store import Store

    with Store.open() as store:
        t = _find_target(store, target, kind, create=False)
        if watch_settings(t) is None:
            typer.echo(f"{t.name} is not watched.")
            return
        unwatch(store, t)
        typer.echo(f"Stopped watching {t.name}.")
