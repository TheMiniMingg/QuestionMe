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
    from questionme.store import LATEST_VERSION
    from questionme.store.sqlite import SPECS

    typer.echo(f"questionme {__version__}")
    try:
        folder = data_dir(create=False)
    except UnsafeLocationError as exc:
        typer.echo(f"data folder: REFUSED\n{exc}", err=True)
        raise typer.Exit(code=2) from exc
    typer.echo(f"data folder: {folder} (outside every git repository)")
    typer.echo(f"  set {DATA_DIR_ENV} to move it")
    database = db_path(folder)
    if not database.exists():
        typer.echo("database: not created yet")
        return

    try:
        conn = sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True, timeout=5)
    except sqlite3.Error as exc:
        typer.echo(f"database: {database} could not be opened read-only: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    try:
        version = int(conn.execute("PRAGMA user_version").fetchone()[0])
        typer.echo(
            f"database: {database} (schema v{version}, this QuestionMe uses v{LATEST_VERSION})"
        )
        if version > LATEST_VERSION:
            typer.echo("  written by a newer QuestionMe; upgrade before using it", err=True)
            raise typer.Exit(code=1)
        if version < LATEST_VERSION:
            typer.echo("  older schema; it is upgraded the next time QuestionMe writes to it")
            return
        for spec in SPECS:
            count = conn.execute(f"SELECT COUNT(*) FROM {spec.table}").fetchone()[0]  # noqa: S608
            typer.echo(f"  {spec.table}: {count}")
    except sqlite3.Error as exc:
        typer.echo(f"database: {database} could not be read: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    finally:
        conn.close()
