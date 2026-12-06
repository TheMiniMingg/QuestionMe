"""Review commands: ``review``, ``reviews``, ``questions``, ``respond`` and ``mcp``.

Everything typed here is the user acting directly, so ``respond`` here is the user's own tap
(unlike the MCP server, where an assistant can only propose). Heavy imports stay inside the
functions so ``questionme --help`` stays fast.
"""

from __future__ import annotations

import json
from typing import Annotated, Any

import typer

from questionme.interfaces.cli.commands import json_in_english

DEPTHS = ("quick", "standard", "deep")
RESPONSE_WORDS = {
    "up": "thumbs_up",
    "thumbs_up": "thumbs_up",
    "down": "thumbs_down",
    "thumbs_down": "thumbs_down",
    "good": "good_question",
    "!": "good_question",
    "good_question": "good_question",
    "dismiss": "dismiss",
    "defer": "defer",
    "answer": "answer",
    "reopen": "reopen",
}


def register(app: typer.Typer) -> None:
    app.command("review")(review)
    app.command("reviews")(reviews)
    app.command("questions")(questions)
    app.command("respond")(respond)
    app.command("mcp")(mcp)


def _user() -> Any:
    from questionme.review.service import os_user
    from questionme.schemas import Actor

    return Actor.user(os_user())


def _editor() -> str | None:
    from questionme.present.where import default_editor

    return default_editor()


def print_where(where: list[dict[str, Any]], indent: str = "    ") -> None:
    """ "where to look": one line per place, with the path (``file.py:12``, which terminals
    open at the line) or the link."""
    from questionme.i18n import tr

    if not where:
        return
    typer.echo(indent + tr("where to look:"))
    for w in where:
        why = tr(" ({detail})", detail=tr(w["why"])) if w.get("why") else ""
        if w.get("path"):
            # The path names the file and line already (check finding L4: the label said
            # the same thing a second time).
            typer.echo(f"{indent}  {w['path']}{why}")
            continue
        go = w.get("url") or w["locator"]
        typer.echo(f"{indent}  {w['label']}{why}  {go}")


def _print_json(payload: object) -> None:
    typer.echo(json.dumps(payload, indent=2, default=str))


def _print_review(view: dict[str, Any]) -> None:
    from questionme.i18n import labelled, term, tr

    target = view.get("target") or {}
    typer.echo(
        tr(
            "Review {id}: {status} ({name})",
            id=view["review_id"],
            status=term(view["status"]),
            name=target.get("name"),
        )
    )
    if view.get("error"):
        typer.echo("  " + tr("error: {error}", error=view["error"]))
    problems = view.get("source_problems") or []
    if problems:
        from questionme.review.source_marks import issue_label
        from questionme.review.sources import source_label

        typer.echo(
            "  " + tr("Sources it could not use as it should ({count}):", count=len(problems))
        )
        for p in problems:
            reason = tr(p["reason"]) if p.get("reason") else issue_label(p["issue"])
            what = source_label(p["source"]) + tr(" ({detail})", detail=reason)
            line = tr("{what}. Unchecked: {unchecked}.", what=what, unchecked=p["unchecked"])
            if not p.get("question_id"):
                line += " " + tr("(Its question was answered before; not asked again yet.)")
            typer.echo(f"    [{issue_label(p['issue'])}] {line}")
    if view.get("progress"):
        typer.echo(f"  {view['progress']}")
    if view.get("stop_reason"):
        used = view.get("budget_used", {})
        typer.echo(
            "  "
            + tr(
                "stopped: {reason} after {iterations} iteration(s); {calls} tool calls, ${cost}",
                reason=term(view["stop_reason"]),
                iterations=view["iterations"],
                calls=used.get("tool_calls"),
                cost=used.get("cost_usd"),
            )
        )
    findings = view.get("findings") or []
    if findings:
        typer.echo(
            "\n"
            + tr(
                "Findings ({count}), settled by its own tools, nothing to answer:",
                count=len(findings),
            )
        )
        from questionme.i18n.findings import shown_finding

        for f in findings:
            meaning = tr(f["meaning"])
            summary = shown_finding(f["summary"])
            typer.echo(f"  [{term(f['severity'])}] " + labelled(meaning, summary))
    qs = view.get("questions") or []
    if qs:
        typer.echo("\n" + tr("Questions ({count}):", count=len(qs)))
        for q in qs:
            _print_question(q)
    if view.get("coverage"):
        typer.echo(f"\n{view['coverage']}")
    if view.get("exams"):
        typer.echo(tr(view["exams"]))
    typer.echo(
        "\n"
        + tr(
            "Every tool call, model call and why each question was kept: "
            "`questionme reviews {id} --log`",
            id=view["review_id"],
        )
    )


#: Locator prefix -> the ``settings.connectors`` list that allows reading it.
ALLOWLISTS = (
    ("file:", "files_roots"),
    ("git:", "git_repos"),
    ("github:", "github_repos"),
    ("https://", "web_domains"),
)


def allowlist_entry(locator: str) -> tuple[str, str] | None:
    """The ``settings.connectors`` list and the entry in it that lets QuestionMe read
    ``locator`` (a normalized locator), or None for a kind no list covers."""
    from urllib.parse import urlsplit

    field = next((f for prefix, f in ALLOWLISTS if locator.startswith(prefix)), None)
    if field is None:
        return None
    if field == "web_domains":
        value = urlsplit(locator).hostname or locator
    elif field == "github_repos":
        value = "/".join(locator.removeprefix("github:").split("@")[0].split("/")[:2])
    else:
        value = locator.split(":", 1)[1].split("@")[0]
    return field, value


def unreadable_note(locator: str) -> str | None:
    """A note when no connector the settings allow can read ``locator``.

    Such a review has nothing to check: its source check stops it before any model is asked
    (``questionme.review.sources``). The user is told before it runs, with the command that
    allows it (`questionme allow`).
    """
    if allowlist_entry(locator) is None:
        return None
    try:
        from questionme.config.settings import load_settings
        from questionme.connectors.registry import build_registry

        settings = load_settings()
        if build_registry(settings.connector_settings()).can_read(locator):
            return None
    except Exception:  # a broken setting is reported by the review itself
        return None
    entry = allowlist_entry(locator)
    if entry is None:
        return None
    _, value = entry
    from questionme.i18n import tr

    return tr(
        "Note: QuestionMe is not allowed to read {locator}, so this review has nothing to "
        "check and stops before asking any model. To let it, run `questionme allow {value}`, "
        "then review again.",
        locator=locator,
        value=value,
    )


#: The last ``questionme questions`` list, so ``respond 2 up`` means the second one shown
#: there even if new questions arrived since.
LAST_LIST = "last-questions.json"


def _remember_list(ids: list[str]) -> None:
    import json
    import os

    from questionme.config.paths import data_dir

    path = data_dir() / LAST_LIST
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(ids, fh)
    except OSError:
        return


#: A number this short is a place in the last list; a longer run of digits is part of an id.
LIST_NUMBER_DIGITS = 4


def resolve_question_ref(store: Any, ref: str) -> str:
    """A question id from what you typed: the full id, a number from the last
    ``questionme questions`` list, or a part of an id (its last characters, say) that
    matches only one question."""
    import json

    from questionme.config.paths import data_dir
    from questionme.i18n import tr

    ref = ref.strip()
    if store.questions.get(ref) is not None:
        return ref
    if ref.isdigit() and len(ref) <= LIST_NUMBER_DIGITS:
        try:
            ids = json.loads((data_dir() / LAST_LIST).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            ids = None
        n = int(ref)
        if not isinstance(ids, list):
            raise typer.BadParameter(
                tr("no question {n} in your last list; run `questionme questions` first", n=n)
            )
        if not ids:
            raise typer.BadParameter(
                tr("no question {n}: your last `questionme questions` list was empty", n=n)
            )
        if not 1 <= n <= len(ids):
            raise typer.BadParameter(
                tr("no question {n}: your last list has {count}", n=n, count=len(ids))
            )
        return str(ids[n - 1])
    if len(ref) >= 6:
        matches = [
            row[0]
            for row in store.fetchall(
                "SELECT id FROM questions WHERE id LIKE ? ESCAPE '\\' LIMIT 2",
                ("%" + ref.replace("\\", "").replace("%", "").replace("_", "\\_") + "%",),
            )
        ]
        if len(matches) == 1:
            return str(matches[0])
        if len(matches) > 1:
            raise typer.BadParameter(
                tr("{ref} matches more than one question; type more of it", ref=repr(ref))
            )
    return ref  # let the caller report "no question"


def _print_question(q: dict[str, Any], number: int | None = None) -> None:
    from questionme.i18n import join_sentences, labelled, list_sep, term, tr

    label = tr("hypothetical: ") if q.get("hypothetical_premise") else ""
    lead = f"{number}. " if number is not None else ""
    typer.echo(f"\n  {lead}{q['id']}  [{term(q['severity'])}] {label}{q['text']}")
    if q.get("hypothetical_premise"):
        typer.echo("    " + tr("premise: {text}", text=q["hypothetical_premise"]))
    labels = [
        *(term(c) for c in q.get("categories") or []),
        *(term(d) for d in q.get("domains") or []),
    ]
    parts = [tr("labels: {labels}", labels=list_sep().join(labels))] if labels else []
    if q.get("target_name"):
        parts.append(tr("about {name}", name=q["target_name"]))
    if parts:
        typer.echo("    " + " · ".join(parts))
    check = q.get("check")
    if q.get("source_issue"):
        from questionme.review.source_marks import issue_label

        typer.echo(
            "    "
            + tr(
                "source check (no model): {what} ({id})",
                what=issue_label(q["source_issue"]),
                id=(check or {}).get("id") or "",
            )
        )
    elif check:
        from questionme.i18n import shows_pack_text

        title = check.get("title") if shows_pack_text() else None
        typer.echo(
            "    "
            + (
                tr("from check {id}: {title}", id=check["id"], title=title)
                if title
                else tr("from check {id}", id=check["id"])
            )
        )
    if q.get("your_priorities"):
        typer.echo(
            "    "
            + tr(
                "touches your priorities: {priorities}",
                priorities=list_sep().join(q["your_priorities"]),
            )
        )
    typer.echo("    " + tr("why it matters: {text}", text=q["why_it_matters"]))
    typer.echo("    " + tr("what would resolve it: {text}", text=q["what_would_resolve"]))
    for fig in q.get("figures") or []:
        value = fig["value"] + tr(" ({detail})", detail=fig["calc_ref"])
        typer.echo("    " + labelled(fig["label"], value))
    checked = q.get("checked") or []
    if checked:
        typer.echo(
            "    "
            + tr("already checked: {items}", items=join_sentences(c["what"] for c in checked[:3]))
        )
    if q.get("why_tools_cannot_answer"):
        typer.echo("    " + tr("why it asks you: {text}", text=q["why_tools_cannot_answer"]))
    print_where(q.get("where") or [])
    shown = q.get("presentation")
    if shown:
        from questionme.present.render import format_name

        typer.echo("    " + tr("shown as a {format}:", format=format_name(shown["format"])))
        for line in shown["text"].splitlines()[1:]:
            typer.echo(f"      {line}")
        typer.echo("    " + tr("picture: questionme show {id} --open", id=q["id"]))


def review(
    target: Annotated[str, typer.Argument(help="Path, owner/repo, URL or MCP locator to review.")],
    kind: Annotated[
        str | None, typer.Option(help="Target kind (repo, engine, document, ...).")
    ] = None,
    intent: Annotated[
        str | None, typer.Option(help="What the target is for, in your words.")
    ] = None,
    angle: Annotated[str | None, typer.Option(help="Why you want it reviewed now.")] = None,
    depth: Annotated[str, typer.Option(help="quick, standard or deep.")] = "standard",
    max_questions: Annotated[int | None, typer.Option(min=1, max=30)] = None,
    tag: Annotated[
        list[str] | None, typer.Option(help="Tag to match pack checks (repeatable).")
    ] = None,
    domain: Annotated[
        list[str] | None,
        typer.Option(
            "--domain", help="Question only this topic (repeatable): a slug, number or pack id."
        ),
    ] = None,
    skip_domain: Annotated[
        list[str] | None,
        typer.Option("--skip-domain", help="Never question this topic (repeatable)."),
    ] = None,
    only: Annotated[
        list[str] | None,
        typer.Option("--only", help="Read only files matching this pattern (repeatable)."),
    ] = None,
    skip: Annotated[
        list[str] | None,
        typer.Option("--skip", help="Never read files matching this pattern (repeatable)."),
    ] = None,
    yes: Annotated[
        bool, typer.Option("--yes", "-y", help="Start without showing the preview first.")
    ] = False,
    background: Annotated[
        bool, typer.Option("--background", help="Queue it and return at once.")
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Review a target: investigate first, then ask only what its tools could not answer."""
    json_in_english(as_json)
    from questionme.i18n import tr
    from questionme.review import service
    from questionme.review.render import review_view
    from questionme.review.scope import ScopeError, resolve_domains
    from questionme.schemas import ReviewDepth, ReviewScope, TargetKind
    from questionme.store import Store

    if depth not in DEPTHS:
        raise typer.BadParameter(tr("depth must be one of {choices}", choices=", ".join(DEPTHS)))
    try:
        target_kind = TargetKind(kind) if kind else None
    except ValueError as exc:
        raise typer.BadParameter(tr("unknown kind {kind}", kind=repr(kind))) from exc
    try:
        scope = ReviewScope(
            domains=resolve_domains(domain),
            skip_domains=resolve_domains(skip_domain),
            paths=list(only or []),
            skip_paths=list(skip or []),
        )
    except (ScopeError, ValueError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    try:
        factory = service.get_engine_factory()
    except service.EngineUnavailableError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc

    with Store.open() as store:
        t = service.resolve_target(
            store, target, kind=target_kind, declared_intent=intent, tags=list(tag or []) or None
        )
        note = unreadable_note(t.locator)
        if note:
            typer.echo(note, err=True)
        shown = False
        if not (yes or as_json):
            go, shown = _confirm_preview(store, t, ReviewDepth(depth), max_questions, scope)
            if not go:
                typer.echo(tr("Not started."), err=True)
                return
        if not shown:
            # The preview says it too; without it, say before anything is spent that a
            # review can ask nothing about its subject until an exam is passed.
            topics_note = _no_topics_note(store, scope)
            if topics_note:
                typer.echo(topics_note, err=True)
        rev = service.create_review(
            store,
            t,
            requested_by=_user(),
            depth=ReviewDepth(depth),
            angle=angle,
            max_questions=max_questions,
            budget=service.user_review_budget(store),
            scope=scope,
        )
        if background:
            _spawn_worker(rev.id)
            typer.echo(tr("Queued review {id}. Check it with: questionme reviews {id}", id=rev.id))
            return
        from questionme.jobs.runner import JobRunner

        runner = JobRunner(store, factory, max_concurrent=1)
        interrupted = False
        try:
            runner.submit(rev.id)
            typer.echo(tr("Reviewing {name} (review {id})...", name=t.name, id=rev.id), err=True)
            runner.wait(rev.id)
        except KeyboardInterrupt:
            interrupted = True
            service.cancel_review(store, rev.id)
            runner.cancel(rev.id)
            runner.wait(rev.id, timeout=30)
            typer.echo(tr("Cancelled."), err=True)
        finally:
            runner.shutdown(cancel=False)
        view = review_view(store, store.reviews.require(rev.id), editor=_editor())
    if as_json:
        _print_json(view)
    else:
        _print_review(view)
    if view["status"] == "failed":
        raise typer.Exit(code=1)
    if interrupted:
        raise typer.Exit(code=130)  # as the shell reports Ctrl+C, so `&&` chains stop


def _at_terminal() -> bool:
    import sys

    return sys.stdin.isatty()


def _confirm_preview(
    store: Any, target: Any, depth: Any, max_questions: int | None, scope: Any
) -> tuple[bool, bool]:
    """Show what the review will do and what it may cost, and ask before it runs (Roadmap
    v3: preview before an on-demand run, on by default). Skipped when ``review.preview`` is
    off in settings, or when nobody is at the terminal to answer. Returns (start it, the
    preview was shown)."""
    from questionme.config.settings import load_settings
    from questionme.i18n import tr
    from questionme.review.preview import build_preview

    try:
        settings = load_settings()
    except Exception:  # a broken settings file is reported when the review runs
        return True, False
    if not settings.review.preview or not _at_terminal():
        return True, False
    try:
        preview = build_preview(
            store, settings, target, depth=depth, max_questions=max_questions, scope=scope
        )
    except Exception:  # a preview that cannot be built never blocks a review
        return True, False
    for line in preview.lines():
        typer.echo(line, err=True)
    go = typer.confirm(
        tr("Start it? (`--yes` skips this; `questionme settings set preview off` stops asking)"),
        default=True,
        err=True,
    )
    return go, True


def _no_topics_note(store: Any, scope: Any) -> str | None:
    """The note that a review can ask nothing about its subject yet (no exam passed), or
    ``None``; never fails a review."""
    from questionme.config.settings import load_settings
    from questionme.review.preview import no_topics_note

    try:
        return no_topics_note(store, load_settings(), scope)
    except Exception:
        return None


def _spawn_worker(review_id: str) -> None:
    import subprocess
    import sys

    subprocess.Popen(  # noqa: S603 - fixed argv, no shell
        [sys.executable, "-m", "questionme.jobs.worker", review_id],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def reviews(
    review_id: Annotated[str | None, typer.Argument(help="Show one review in full.")] = None,
    limit: Annotated[int, typer.Option(min=1, max=200)] = 20,
    cancel: Annotated[bool, typer.Option("--cancel", help="Cancel the given review.")] = False,
    show_log: Annotated[
        bool,
        typer.Option(
            "--log",
            help="What the review did: every tool call, model call and why each question "
            "was kept or dropped.",
        ),
    ] = False,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """List recent reviews, or show (or cancel) one."""
    json_in_english(as_json)
    from questionme.i18n import pad, term, tr
    from questionme.review import service
    from questionme.review.render import review_view
    from questionme.store import Store

    with Store.open() as store:
        if review_id:
            if cancel:
                try:
                    service.cancel_review(store, review_id)
                except service.NotFoundError as exc:
                    raise typer.BadParameter(str(exc)) from exc
            rev = store.reviews.get(review_id)
            if rev is None:
                raise typer.BadParameter(tr("no review {id}", id=review_id))
            view = review_view(store, rev, editor=_editor())
            if show_log:
                from questionme.review.transparency import log_lines, review_log

                log = review_log(store, rev.id)
                if as_json:
                    _print_json(log)
                    return
                typer.echo(tr("What review {id} did:", id=rev.id))
                for line in log_lines(log):
                    typer.echo(line)
                return
            _print_json(view) if as_json else _print_review(view)
            return
        rows = [
            review_view(store, r, include_questions=False)
            for r in store.reviews.find(order_by="created_at", descending=True, limit=limit)
        ]
    if as_json:
        _print_json(rows)
        return
    if not rows:
        typer.echo(tr("No reviews yet. Start one with: questionme review <target>"))
    for v in rows:
        typer.echo(
            f"{v['review_id']}  {pad(term(v['status']), 9)} {v['target'].get('name')}  "
            + tr("{count} findings", count=len(v.get("findings") or []))
        )


def questions(
    review_id: Annotated[str | None, typer.Option("--review", help="Only this review.")] = None,
    status: Annotated[str, typer.Option(help="open, all, addressed_no_action, ...")] = "open",
    limit: Annotated[int, typer.Option(min=1, max=200)] = 20,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Show questions waiting for you, most severe first."""
    json_in_english(as_json)
    from questionme.i18n import labelled, term, tr
    from questionme.review import service
    from questionme.review.render import question_view
    from questionme.review.untrusted import clean
    from questionme.schemas import QuestionStatus
    from questionme.store import Store

    try:
        wanted = None if status == "all" else QuestionStatus(status)
    except ValueError as exc:
        raise typer.BadParameter(tr("unknown status {status}", status=repr(status))) from exc
    with Store.open() as store:
        qs = service.list_questions(store, review_id=review_id, status=wanted, limit=limit)
        editor = _editor()
        views = [question_view(q, store=store, editor=editor) for q in qs]
        names: dict[str, str] = {}
        for v in views:
            if v["target_id"] not in names:
                t = store.targets.get(v["target_id"])
                names[v["target_id"]] = clean(t.short_name) if t else v["target_id"]
            v["target_name"] = names[v["target_id"]]
        proposals = service.pending_proposals(store)
    if as_json:
        _print_json(
            {
                "questions": views,
                "pending_proposals": [p.model_dump(mode="json") for p in proposals],
            }
        )
        return
    if not views:
        typer.echo(tr("No questions."))
    for n, v in enumerate(views, 1):
        _print_question(v, n)
    _remember_list([v["id"] for v in views])
    if views:
        typer.echo(
            "\n"
            + tr(
                "Respond by number: `questionme respond 1 up` (down, good, dismiss --reason "
                "...), or tap on the page: `questionme open`."
            )
        )
    if proposals:
        typer.echo(
            "\n"
            + tr(
                "{count} proposed response(s) from an assistant await you:",
                count=len(proposals),
            )
        )
        for p in proposals:
            typer.echo(
                "  "
                + labelled(
                    p.id,
                    tr("{response} on {question}", response=term(p.kind), question=p.question_id),
                )
                + (tr(" ({detail})", detail=clean(p.note, 500)) if p.note else "")
            )
        typer.echo(
            "  "
            + tr(
                "Accept one with `questionme respond --accept <response id>`, "
                "or all of them with `--accept all`."
            )
        )


def respond(
    question_id: Annotated[
        str | None,
        typer.Argument(
            help="The question: its number in `questionme questions`, its id, or a part of it."
        ),
    ] = None,
    response: Annotated[
        str | None, typer.Argument(help="up, down, good (or !), dismiss, defer, answer, reopen.")
    ] = None,
    note: Annotated[str | None, typer.Option(help="A written answer or note.")] = None,
    reason: Annotated[
        str | None, typer.Option(help="Why it is a bad question (with dismiss).")
    ] = None,
    accept: Annotated[
        str | None,
        typer.Option(
            "--accept", help="Accept an assistant's proposed response (its id, or `all`)."
        ),
    ] = None,
    tag: Annotated[
        list[str] | None,
        typer.Option(help="Tag the response, such as changed_my_decision (repeatable)."),
    ] = None,
) -> None:
    """Respond to a question yourself (your taps are the only ones that count)."""
    from questionme.i18n import term, tr
    from questionme.review import service
    from questionme.schemas import ResponseKind
    from questionme.store import Store

    with Store.open() as store:
        if accept == "all":
            pending = service.pending_proposals(store)
            if not pending:
                typer.echo(tr("No proposed responses are waiting."))
                return
            for proposal in pending:
                try:
                    done = service.accept_proposal(store, proposal.id, user=_user())
                except (service.NotFoundError, ValueError) as exc:
                    typer.echo(tr("Skipped {id}: {error}", id=proposal.id, error=exc), err=True)
                    continue
                typer.echo(
                    tr(
                        "Accepted {response} on {question}; it is now {status}.",
                        response=term(done.response.kind),
                        question=done.question.id,
                        status=term(done.question.status),
                    )
                )
            return
        if accept:
            try:
                result = service.accept_proposal(store, accept, user=_user())
            except (service.NotFoundError, ValueError) as exc:
                raise typer.BadParameter(str(exc)) from exc
        else:
            if not question_id or not response:
                raise typer.BadParameter(tr("give a question id and a response, or --accept <id>"))
            word = RESPONSE_WORDS.get(response.lower())
            if word is None:
                raise typer.BadParameter(tr("unknown response {response}", response=repr(response)))
            kind = ResponseKind(word)
            if kind is ResponseKind.ANSWER and not note:
                raise typer.BadParameter(tr("an answer needs --note"))
            if reason and kind is not ResponseKind.DISMISS:
                raise typer.BadParameter(tr("--reason goes with dismiss"))
            question_id = resolve_question_ref(store, question_id)
            try:
                result = service.respond(
                    store,
                    question_id,
                    kind,
                    responder=_user(),
                    note=note,
                    reason=reason,
                    tags=list(tag or []),
                )
            except service.NotFoundError as exc:
                raise typer.BadParameter(str(exc)) from exc
    typer.echo(
        tr(
            "Recorded {response} on: {text}",
            response=term(result.response.kind),
            text=result.question.text[:120],
        )
        + "\n  "
        + tr(
            "({id} is now {status})",
            id=result.question.id,
            status=term(result.question.status),
        )
    )
    if result.follow_up is not None:
        typer.echo(tr("Follow-up {id}: {text}", id=result.follow_up.id, text=result.follow_up.text))
    if result.claim_id:
        typer.echo(tr("Your note is kept as context for the next review of this target."))
    for notice in result.notices:
        typer.echo(notice)


def mcp() -> None:
    """Run the MCP server on stdio.

    Add it to Claude Code with: claude mcp add questionme -- questionme mcp
    """
    from questionme.interfaces.mcp_server import main

    main()
