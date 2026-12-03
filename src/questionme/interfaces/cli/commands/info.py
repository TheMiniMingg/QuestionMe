"""``questionme info``: where data lives and whether that location is safe."""

from __future__ import annotations

import typer


def register(app: typer.Typer) -> None:
    app.command("info")(info)


def info() -> None:
    """Show the version, the data folder and the database state."""
    from questionme import __version__
    from questionme.config.paths import (
        DATA_DIR_ENV,
        UnsafeLocationError,
        data_dir,
        db_path,
    )
    from questionme.store import LATEST_VERSION, Store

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
    with Store.open(folder) as store:
        typer.echo(f"database: {database} (schema v{store.schema_version}/{LATEST_VERSION})")
        for repo in store.repositories():
            typer.echo(f"  {repo.spec.table}: {repo.count()}")
