"""``questionme info``: where data lives and whether that location is safe. Read-only."""

from __future__ import annotations

import sqlite3

import typer


def register(app: typer.Typer) -> None:
    app.command("info")(info)


def info() -> None:
    """Show the version, the data folder and the database state, without changing anything."""
    from questionme import __version__
    from questionme.config.paths import (
        DATA_DIR_ENV,
        UnsafeLocationError,
        data_dir,
        db_path,
    )
    from questionme.i18n import labelled, tr
    from questionme.store import LATEST_VERSION
    from questionme.store.sqlite import SPECS

    typer.echo(f"questionme {__version__}")
    try:
        folder = data_dir(create=False)
    except UnsafeLocationError as exc:
        typer.echo(tr("data folder: REFUSED") + f"\n{exc}", err=True)
        raise typer.Exit(code=2) from exc
    typer.echo(tr("data folder: {path} (outside every git repository)", path=folder))
    typer.echo("  " + tr("set {env} to move it", env=DATA_DIR_ENV))
    database = db_path(folder)
    if not database.exists():
        typer.echo(tr("database: not created yet"))
        return

    try:
        conn = sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True, timeout=5)
    except sqlite3.Error as exc:
        typer.echo(
            tr("database: {path} could not be opened read-only: {error}", path=database, error=exc),
            err=True,
        )
        raise typer.Exit(code=1) from exc
    try:
        version = int(conn.execute("PRAGMA user_version").fetchone()[0])
        typer.echo(
            tr(
                "database: {path} (schema v{version}, this QuestionMe uses v{latest})",
                path=database,
                version=version,
                latest=LATEST_VERSION,
            )
        )
        if version > LATEST_VERSION:
            typer.echo(
                "  " + tr("written by a newer QuestionMe; upgrade before using it"), err=True
            )
            raise typer.Exit(code=1)
        if version < LATEST_VERSION:
            typer.echo(
                "  " + tr("older schema; it is upgraded the next time QuestionMe writes to it")
            )
            return
        for spec in SPECS:
            count = conn.execute(f"SELECT COUNT(*) FROM {spec.table}").fetchone()[0]  # noqa: S608
            typer.echo("  " + labelled(spec.table, str(count)))
    except sqlite3.Error as exc:
        typer.echo(
            tr("database: {path} could not be read: {error}", path=database, error=exc), err=True
        )
        raise typer.Exit(code=1) from exc
    finally:
        conn.close()
