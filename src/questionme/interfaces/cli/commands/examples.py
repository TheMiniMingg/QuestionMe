"""``questionme examples``: example projects with fake data, to try a review end to end.

``examples copy NAME [FOLDER]`` copies an example's files (not its answer key) and, unless
``--no-allow``, adds the folder to the folders QuestionMe may read. ``examples answers
NAME`` shows the issues planted in it, to compare with what a review asked.
"""

from __future__ import annotations

import shlex
from pathlib import Path
from typing import Annotated

import typer

app = typer.Typer(
    help="Example projects with fake data for trying QuestionMe.",
    invoke_without_command=True,
)


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="examples")


@app.callback()
def list_cmd(ctx: typer.Context) -> None:
    """List the examples."""
    if ctx.invoked_subcommand is not None:
        return
    from questionme.examples import list_examples
    from questionme.i18n import labelled, tr

    for ex in list_examples():
        typer.echo(f"{ex.name:<15} " + labelled(ex.shown("title"), ex.shown("summary")))
    typer.echo("\n" + tr("Copy one with: questionme examples copy NAME [FOLDER]"))


def allow_folder(path: Path) -> bool:
    """Add ``path`` to the folders the files connector may read. False when this version
    of the settings has no connector settings yet."""
    from questionme.config.settings import Settings, load_settings, save_settings

    if "connectors" not in Settings.model_fields:
        return False
    data = load_settings().model_dump(mode="json")
    connectors = dict(data.get("connectors") or {})
    roots = [str(r) for r in connectors.get("files_roots") or []]
    if str(path) not in roots:
        roots.append(str(path))
    connectors["files_roots"] = roots
    data["connectors"] = connectors
    save_settings(Settings.model_validate(data))
    return True


@app.command("copy")
def copy(
    name: Annotated[str, typer.Argument(help="Example name (see `questionme examples`).")],
    folder: Annotated[
        Path | None, typer.Argument(help="Where to put it (default: ./NAME).")
    ] = None,
    allow: Annotated[
        bool,
        typer.Option("--allow/--no-allow", help="Let QuestionMe read the copied folder."),
    ] = True,
) -> None:
    """Copy an example's files and print the command that reviews them."""
    from questionme.examples import ExampleError, copy_example, get_example
    from questionme.i18n import tr

    try:
        ex = get_example(name)
        dest = copy_example(name, folder if folder is not None else Path(name))
    except ExampleError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc
    title = ex.shown("title")
    typer.echo(tr("Copied the {title} example to {path}", title=title.lower(), path=dest))
    if allow:
        from questionme.config.settings import SettingsError

        try:
            allowed = allow_folder(dest)
        except SettingsError as exc:
            typer.echo(
                tr("Could not add the folder to your settings: {error}", error=exc), err=True
            )
            allowed = None
        if allowed:
            typer.echo(
                tr("QuestionMe may now read that folder (settings: connectors.files_roots).")
            )
        elif allowed is False:
            typer.echo(tr("This version cannot add folders to the settings yet; add it by hand."))
    typer.echo("\n" + tr("Review it with:") + "\n  questionme " + shlex.join(ex.review_args(dest)))
    typer.echo(
        "\n"
        + tr(
            "Afterwards, compare with what was planted: questionme examples answers {name}",
            name=name,
        )
    )


@app.command("answers")
def answers(
    name: Annotated[str, typer.Argument(help="Example name.")],
) -> None:
    """Show the issues planted in an example on purpose, and the check that covers each."""
    from questionme.examples import ExampleError, get_example
    from questionme.i18n import labelled, tr

    try:
        ex = get_example(name)
    except ExampleError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc
    typer.echo(tr("Planted in {name} ({count}):", name=ex.name, count=len(ex.planted)))
    for p in ex.planted:
        typer.echo(
            "\n  "
            + labelled(p.check, p.shown("what"))
            + "\n    "
            + tr("where: {place}", place=p.shown("where"))
        )
