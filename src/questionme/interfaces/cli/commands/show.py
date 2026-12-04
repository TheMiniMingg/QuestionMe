"""``questionme show``: a question's chart, table or other format, as files you can open.

Writes a PNG and a standalone HTML page to the data folder (``visuals/``, never inside a
git repo) and prints their paths with the text version. ``--open`` opens the page.
``questionme show --review <id>`` writes one page with every question of a review.
"""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Annotated

import typer

from questionme.i18n import tr
from questionme.interfaces.cli.commands import json_in_english


def register(app: typer.Typer) -> None:
    app.command("show")(show)


def _open(path: str) -> None:
    opener = "open" if sys.platform == "darwin" else "xdg-open"
    try:
        subprocess.run([opener, path], check=False, timeout=10)  # noqa: S603
    except (OSError, subprocess.SubprocessError) as exc:
        typer.echo(
            tr("could not open it ({error}); the path is above", error=type(exc).__name__),
            err=True,
        )


def show(
    question_id: Annotated[
        str | None,
        typer.Argument(
            help="The question to show: its number in the last `questionme questions` list, "
            "its id, or a unique part of its id."
        ),
    ] = None,
    review_id: Annotated[
        str | None, typer.Option("--review", help="Write one page for a whole review.")
    ] = None,
    open_it: Annotated[bool, typer.Option("--open", help="Open the page.")] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Show a question's picture (chart, table, timeline...) or a review's page."""
    json_in_english(as_json)
    from questionme.config.paths import UnsafeLocationError
    from questionme.interfaces.cli.commands.review import print_where
    from questionme.present import files
    from questionme.present.render import describe
    from questionme.present.where import default_editor, question_places
    from questionme.review.untrusted import clean
    from questionme.store import Store

    if (question_id is None) == (review_id is None):
        raise typer.BadParameter(tr("give a question id, or --review <review id>"))
    with Store.open() as store:
        base = store.path.parent
        if review_id is not None:
            review = store.reviews.get(review_id)
            if review is None:
                raise typer.BadParameter(tr("no review {id}", id=review_id))
            try:
                page = files.write_review_page(store, review, base)
            except (OSError, UnsafeLocationError) as exc:
                typer.echo(tr("could not write the page: {error}", error=exc), err=True)
                raise typer.Exit(1) from None
            if as_json:
                typer.echo(json.dumps({"review_id": review_id, "html": str(page)}))
            else:
                typer.echo(tr("Review page: {path}", path=page))
            if open_it:
                _open(str(page))
            return
        assert question_id is not None
        from questionme.interfaces.cli.commands.review import resolve_question_ref

        question_id = resolve_question_ref(store, question_id)
        q = store.questions.get(question_id)
        if q is None:
            raise typer.BadParameter(tr("no question {id}", id=question_id))
        places = question_places(store, q)
    editor = default_editor()
    where = [p.view(editor) for p in places]
    if q.presentation is None:
        if as_json:
            typer.echo(json.dumps({"question_id": q.id, "presentation": None, "where": where}))
        else:
            typer.echo(clean(q.text))
            typer.echo("")
            typer.echo(tr("This question is plain text; it has no picture."))
            print_where(where, indent="")
        return
    try:
        written = files.write_visuals(q, base, places)
    except (OSError, UnsafeLocationError) as exc:
        typer.echo(clean(describe(q.presentation)))
        typer.echo(tr("could not write the picture: {error}", error=exc), err=True)
        raise typer.Exit(1) from None
    assert written is not None
    if as_json:
        typer.echo(
            json.dumps(
                {
                    "question_id": q.id,
                    "format": q.presentation.format,
                    "text": describe(q.presentation),
                    "html": str(written.html),
                    "png": str(written.png) if written.png else None,
                    "where": where,
                }
            )
        )
    else:
        typer.echo(clean(q.text))
        typer.echo("")
        typer.echo(clean(describe(q.presentation)))
        typer.echo("")
        print_where(where, indent="")
        typer.echo(tr("Page:    {path}", path=written.html))
        if written.png:
            typer.echo(tr("Picture: {path}", path=written.png))
    if open_it:
        _open(str(written.html))
