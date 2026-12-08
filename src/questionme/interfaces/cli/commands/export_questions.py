"""``questionme export-questions``: questions as a Markdown, PDF, JSON or HTML file.

Read-only, no model calls, no cost. With no question named it exports your open questions,
most serious first; name questions to export only those. The file goes where ``--out`` says
(``-`` prints Markdown, JSON or HTML instead), or else to your Downloads folder. A path inside
a git repository is refused unless that repository ignores it, or you pass ``--allow-git``.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated

import typer


def register(app: typer.Typer) -> None:
    app.command("export-questions")(export_questions)


def export_questions(
    questions: Annotated[
        list[str] | None,
        typer.Argument(
            help="Questions to export: numbers from the last `questionme questions` list, "
            "ids, or unique parts of ids. None: every question --status picks."
        ),
    ] = None,
    fmt: Annotated[
        str | None,
        typer.Option(
            "--format",
            "-f",
            help="md, pdf, json or html (default: from --out's extension, else md).",
        ),
    ] = None,
    out: Annotated[
        str | None,
        typer.Option(
            "--out",
            "-o",
            help="The file to write; `-` prints it (not PDF). Default: your Downloads folder.",
        ),
    ] = None,
    status: Annotated[
        str, typer.Option(help="open (default), all, deferred, addressed_no_action, ...")
    ] = "open",
    sort: Annotated[
        str, typer.Option(help="serious (default), newest, target or topic.")
    ] = "serious",
    review_id: Annotated[
        str | None, typer.Option("--review", help="Only this review's questions.")
    ] = None,
    target_id: Annotated[
        str | None, typer.Option("--target", help="Only questions about this target id.")
    ] = None,
    min_severity: Annotated[
        str | None,
        typer.Option("--min-severity", help="Only this severity or worse: critical, high, ..."),
    ] = None,
    no_lines: Annotated[
        bool,
        typer.Option(
            "--no-lines",
            help="Leave out the lines of local files a question points at (paths stay).",
        ),
    ] = False,
    allow_git: Annotated[
        bool,
        typer.Option(
            "--allow-git",
            help="Write the file even inside a git repository that does not ignore it.",
        ),
    ] = False,
) -> None:
    """Export questions as a Markdown, PDF, JSON or HTML file (no model, no cost)."""
    from questionme.i18n import tr
    from questionme.interfaces.cli.commands.review import resolve_question_ref
    from questionme.present import export as ex
    from questionme.store import Store

    to_stdout = out == "-"
    chosen = fmt.lower().lstrip(".") if fmt else None
    if chosen == "markdown":
        chosen = "md"
    if chosen is None:
        chosen = (ex.format_from_path(out) if out and not to_stdout else None) or "md"
    if chosen not in ex.FORMATS:
        raise typer.BadParameter(
            tr("unknown format {value}: use md, pdf, json or html", value=repr(chosen))
        )
    if to_stdout and chosen == "pdf":
        raise typer.BadParameter(tr("a PDF cannot be printed: give --out a file name"))
    if chosen == "json":
        from questionme.interfaces.cli.commands import json_in_english

        json_in_english(True)

    with Store.open() as store:
        ids = tuple(resolve_question_ref(store, ref) for ref in questions or [])
        try:
            selection = ex.Selection(
                status=status,
                sort=sort,
                question_ids=ex.ensure_ids(ids),
                review_id=review_id,
                target_id=target_id,
                min_severity=min_severity.lower() if min_severity else None,
            )
            data = ex.render_export(
                store, selection, chosen, base=store.path.parent, lines=not no_lines
            )
        except ex.ExportError as exc:
            raise typer.BadParameter(str(exc)) from None
        count = sum(len(g) for _, g in ex.select(store, selection))

    if to_stdout:
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        return
    if out:
        path = Path(out).expanduser()
        if path.is_dir():
            path = path / ex.file_name(selection, chosen)
    else:
        path = ex.unused_path(ex.default_folder() / ex.file_name(selection, chosen))
    try:
        written = ex.write_file(path, data, allow_git=allow_git)
    except ex.ExportLocationError as exc:
        typer.echo(str(exc), err=True)
        typer.echo(tr("(Or pass --allow-git if you mean it.)"), err=True)
        raise typer.Exit(1) from None
    except (ex.ExportError, OSError) as exc:
        typer.echo(tr("could not write the file: {error}", error=exc), err=True)
        raise typer.Exit(1) from None
    typer.echo(tr("Exported {count} question(s) to {path}", count=count, path=written))
