"""``questionme pr-check``: the stateless pull-request check and its local import.

* ``run`` reviews a diff file locally and prints the comment it would post (never posts).
* ``action`` is what the GitHub Action runs (see ``actions/pr-check/action.yml``).
* ``import`` brings the check's questions from PR comments into local memory.
* ``export-exams`` writes the passed exam results the private repo ships, so the check's
  competence gate matches the local one.
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer

from questionme.i18n import list_sep, tr

if TYPE_CHECKING:
    from questionme.prcheck.config import PRCheckConfig

TOKEN_ENV = "QUESTIONME_PR_CHECK_TOKEN"  # noqa: S105 - an environment variable's name


def register(app: typer.Typer) -> None:
    pr_app = typer.Typer(
        help="Stateless pull-request check (GitHub Action) and importing its questions.",
        no_args_is_help=True,
    )
    pr_app.command("run")(run)
    pr_app.command("action")(action)
    pr_app.command("import")(import_)
    pr_app.command("export-exams")(export_exams)
    app.add_typer(pr_app, name="pr-check")


def _config(path: Path | None) -> PRCheckConfig:
    from questionme.prcheck.config import PRCheckConfigError, load_config

    try:
        return load_config(path)
    except PRCheckConfigError as exc:
        typer.echo(tr("error: {error}", error=exc), err=True)
        raise typer.Exit(2) from exc


def run(
    diff: Annotated[
        Path,
        typer.Option(help="A unified diff (git diff base...head).", exists=True, dir_okay=False),
    ],
    repo: Annotated[str, typer.Option(help="owner/name, for labels only.")] = "local/repo",
    pr: Annotated[int, typer.Option(help="Pull request number, for labels only.")] = 1,
    title: Annotated[str, typer.Option(help="Pull request title.")] = "",
    body_file: Annotated[
        Path | None,
        typer.Option(
            help="File holding the pull request description.", exists=True, dir_okay=False
        ),
    ] = None,
    config: Annotated[Path | None, typer.Option(help="questionme-pr-check.toml")] = None,
    out: Annotated[Path | None, typer.Option(help="Write the comment here.")] = None,
) -> None:
    """Review a diff the way the Action would, and print the comment. Nothing is posted."""
    from questionme.prcheck.comment import compose
    from questionme.prcheck.config import PRCheckConfigError
    from questionme.prcheck.diff import DiffError, PullRequestInfo
    from questionme.prcheck.run import run_pr_check

    cfg = _config(config)
    info = PullRequestInfo(
        repo=repo,
        number=pr,
        title=title,
        body=body_file.read_text(encoding="utf-8") if body_file else "",
    )
    try:
        result = run_pr_check(info, diff.read_text(encoding="utf-8"), cfg)
    except (DiffError, PRCheckConfigError) as exc:
        typer.echo(tr("error: {error}", error=exc), err=True)
        raise typer.Exit(2) from exc
    payload = result.payload()
    body = compose(payload, show_settled=cfg.comment.show_findings, notes=result.notes)
    if out:
        out.write_text(body, encoding="utf-8")
        typer.echo(
            tr("Wrote {path} ({count} question(s)).", path=out, count=len(payload.questions))
        )
    else:
        typer.echo(body)


def action(
    config: Annotated[Path | None, typer.Option(help="questionme-pr-check.toml")] = None,
    event: Annotated[
        Path | None, typer.Option(envvar="GITHUB_EVENT_PATH", help="The event JSON.")
    ] = None,
    repo: Annotated[str | None, typer.Option(envvar="GITHUB_REPOSITORY", help="owner/name")] = None,
    diff_file: Annotated[
        Path | None, typer.Option(help="Read the diff from a file instead of the API.")
    ] = None,
    dry_run: Annotated[bool, typer.Option(help="Write the comment, do not post it.")] = False,
    out_dir: Annotated[Path | None, typer.Option(help="Where to write the comment.")] = None,
    comment_author: Annotated[
        str, typer.Option(help="Login the comment is posted as (to find it again).")
    ] = "github-actions[bot]",
    api_url: Annotated[
        str, typer.Option(envvar="GITHUB_API_URL", help="GitHub API URL.")
    ] = "https://api.github.com",
) -> None:
    """Run the check inside GitHub Actions. The token comes from $QUESTIONME_PR_CHECK_TOKEN."""
    from questionme.prcheck.action import ActionOptions, load_event, run_action, write_outputs

    if event is None or not repo:
        typer.echo(tr("error: needs --event and --repo (set by GitHub Actions)"), err=True)
        raise typer.Exit(2)
    if not comment_author.strip():
        typer.echo(tr("error: --comment-author must name the account that posts"), err=True)
        raise typer.Exit(2)
    try:
        event_data = load_event(event)
    except (OSError, ValueError) as exc:
        typer.echo(tr("error: cannot read the event: {error}", error=exc), err=True)
        raise typer.Exit(2) from exc
    opts = ActionOptions(
        config=_config(config),
        event=event_data,
        repo=repo,
        token=os.environ.get(TOKEN_ENV) or None,
        diff_text=diff_file.read_text(encoding="utf-8") if diff_file else None,
        dry_run=dry_run,
        out_dir=out_dir,
        comment_author=comment_author.strip(),
        api_url=api_url,
    )
    outcome = run_action(opts)
    write_outputs(outcome)
    typer.echo(f"QuestionMe PR check: {outcome.status}. {outcome.reason}")
    raise typer.Exit(outcome.exit_code)


def import_(
    repo: Annotated[str, typer.Option(help="owner/name of the repository with the PRs.")],
    pr: Annotated[int | None, typer.Option(help="Only this pull request.")] = None,
    since: Annotated[
        datetime | None, typer.Option(help="Only comments updated since (ISO date).")
    ] = None,
    author: Annotated[
        list[str] | None,
        typer.Option(help="Login the check posts as (repeatable). Default github-actions[bot]."),
    ] = None,
    file: Annotated[
        Path | None,
        typer.Option(
            help="Import from a saved comment body instead of GitHub (needs --pr).",
            exists=True,
            dir_okay=False,
        ),
    ] = None,
) -> None:
    """Bring the PR check's questions into your local memory (idempotent)."""
    from questionme.config.secrets import SecretName, SecretStore
    from questionme.prcheck.github_api import GitHubAPIError
    from questionme.prcheck.importer import (
        DEFAULT_AUTHORS,
        import_comments,
        import_from_github,
    )
    from questionme.store import Store

    owner, _, name = repo.partition("/")
    if not owner or not name or "/" in name:
        raise typer.BadParameter(
            tr("--repo must look like owner/name, not {repo}", repo=repr(repo))
        )
    authors = tuple(author) if author else DEFAULT_AUTHORS
    with Store.open() as store:
        if file is not None:
            if pr is None:
                typer.echo(tr("error: --file needs --pr"), err=True)
                raise typer.Exit(2)
            comment = {
                "id": "file",
                "body": file.read_text(encoding="utf-8"),
                "user": {"login": authors[0]},
            }
            report = import_comments(store, repo, [comment], authors=authors, pr=pr)
        else:
            found = SecretStore().get(SecretName.GITHUB_TOKEN)
            try:
                report = import_from_github(
                    store,
                    repo,
                    token=found.value.get_secret_value() if found else None,
                    pr=pr,
                    since=since,
                    authors=authors,
                )
            except GitHubAPIError as exc:
                typer.echo(tr("error: {error}", error=exc), err=True)
                raise typer.Exit(1) from exc
    typer.echo(
        tr(
            "Imported {added} new question(s) from {comments} check comment(s); {existing} were "
            "already in memory.",
            added=report.questions_added,
            comments=report.payloads,
            existing=report.questions_existing,
        )
    )
    for reason in report.rejected:
        typer.echo("  " + tr("skipped: {reason}", reason=reason), err=True)
    for warning in report.warnings:
        typer.echo("  " + tr("warning: {text}", text=warning), err=True)


def export_exams(
    provider: Annotated[str, typer.Option(help="Provider the PR check uses, e.g. anthropic.")],
    model: Annotated[str, typer.Option(help="Model the PR check uses.")],
    out: Annotated[Path, typer.Option(help="File to write, e.g. exam-results.json.")],
) -> None:
    """Write this model's exam runs on the current exams, for the private repo's PR check.

    Every full run counts toward a topic, the failed ones too, so all of them are written;
    the PR check pools them the same way. Export from the QuestionMe version the PR check
    installs: a run counts only for the exam version it was taken on."""
    import json

    from questionme.exams.standing import builtin_exams, standings
    from questionme.review.loop import is_version_of
    from questionme.store import Store

    exams = builtin_exams()
    with Store.open() as store:
        rows = [
            r
            for r in store.exam_results.find(provider=provider, order_by="created_at")
            if is_version_of(r.model, model)
        ]
    # A topic whose exam is not in the installed packs (a private pack's) cannot be checked
    # here; the PR check checks it against the packs it loads.
    keep = [
        r
        for r in rows
        if r.full_length and (r.domain not in exams or r.exam_version == exams[r.domain].version)
    ]
    # The gate needs neither the answers nor the server, and a PR check on an older
    # QuestionMe refuses fields it does not know.
    results = [r.model_dump(mode="json", exclude={"answers", "endpoint"}) for r in keep]
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    on = sorted(d.value for d, s in standings(keep, model, exams).items() if s.passed)
    typer.echo(
        tr(
            "Wrote {count} exam run(s) to {path}; they switch on {topics} topic(s): {names}.",
            count=len(results),
            path=out,
            topics=len(on),
            names=list_sep().join(on),
        )
        if on
        else tr(
            "Wrote {count} exam run(s) to {path}; they switch on {topics} topic(s).",
            count=len(results),
            path=out,
            topics=0,
        )
    )
    if len(keep) < len(rows):
        typer.echo(
            tr(
                "Left out {count} try-out(s) or run(s) on an earlier exam version.",
                count=len(rows) - len(keep),
            ),
            err=True,
        )
