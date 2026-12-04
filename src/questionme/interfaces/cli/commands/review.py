"""Review commands: ``review``, ``reviews``, ``questions``, ``respond`` and ``mcp``.

Everything typed here is the user acting directly, so ``respond`` here is the user's own tap
(unlike the MCP server, where an assistant can only propose). Heavy imports stay inside the
functions so ``questionme --help`` stays fast.
"""

from __future__ import annotations

import json
from typing import Annotated, Any

import typer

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


def _print_json(payload: object) -> None:
    typer.echo(json.dumps(payload, indent=2, default=str))


def _print_review(view: dict[str, Any]) -> None:
    target = view.get("target") or {}
    typer.echo(f"Review {view['review_id']}: {view['status']} ({target.get('name')})")
    if view.get("error"):
        typer.echo(f"  error: {view['error']}")
    if view.get("progress"):
        typer.echo(f"  {view['progress']}")
    if view.get("stop_reason"):
        used = view.get("budget_used", {})
        typer.echo(
            f"  stopped: {view['stop_reason']} after {view['iterations']} iteration(s); "
            f"{used.get('tool_calls')} tool calls, ${used.get('cost_usd')}"
        )
    findings = view.get("findings") or []
    if findings:
        typer.echo(f"\nFindings ({len(findings)}), settled by its own tools, nothing to answer:")
        for f in findings:
            typer.echo(f"  [{f['severity']}] {f['meaning']}: {f['summary']}")
    qs = view.get("questions") or []
    if qs:
        typer.echo(f"\nQuestions ({len(qs)}):")
        for q in qs:
            _print_question(q)
    if view.get("coverage"):
        typer.echo(f"\n{view['coverage']}")
    if view.get("exams"):
        typer.echo(view["exams"])


#: Locator prefix -> the ``settings.connectors`` list that allows reading it.
ALLOWLISTS = (
    ("file:", "files_roots"),
    ("git:", "git_repos"),
    ("github:", "github_repos"),
    ("https://", "web_domains"),
)


def unreadable_note(locator: str) -> str | None:
    """A note when no connector the settings allow can read ``locator``.

    Such a review sees only what was typed (its intent and angle), so it asks for context
    instead of reviewing. The user is told before it runs, with the setting that allows it.
    """
    from urllib.parse import urlsplit

    field = next((f for prefix, f in ALLOWLISTS if locator.startswith(prefix)), None)
    if field is None:
        return None
    try:
        from questionme.config.settings import load_settings, settings_path
        from questionme.connectors.registry import build_registry

        settings = load_settings()
        if build_registry(settings.connector_settings()).can_read(locator):
            return None
        where = settings_path()
    except Exception:  # a broken setting is reported by the review itself
        return None
    if field == "web_domains":
        value = urlsplit(locator).hostname or locator
    elif field == "github_repos":
        value = "/".join(locator.removeprefix("github:").split("@")[0].split("/")[:2])
    else:
        value = locator.split(":", 1)[1].split("@")[0]
    return (
        f"Note: QuestionMe is not allowed to read {locator}, so this review sees only what "
        f'you typed. To let it, add "{value}" to "connectors" > "{field}" in {where}, '
        "then review again."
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

    ref = ref.strip()
    if store.questions.get(ref) is not None:
        return ref
    if ref.isdigit() and len(ref) <= LIST_NUMBER_DIGITS:
        try:
            ids = json.loads((data_dir() / LAST_LIST).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            ids = []
        n = int(ref)
        if not isinstance(ids, list) or not 1 <= n <= len(ids):
            raise typer.BadParameter(
                f"no question {n} in your last list; run `questionme questions` first"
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
            raise typer.BadParameter(f"{ref!r} matches more than one question; type more of it")
    return ref  # let the caller report "no question"


def _print_question(q: dict[str, Any], number: int | None = None) -> None:
    label = "hypothetical: " if q.get("hypothetical_premise") else ""
    lead = f"{number}. " if number is not None else ""
    typer.echo(f"\n  {lead}{q['id']}  [{q['severity']}] {label}{q['text']}")
    if q.get("hypothetical_premise"):
        typer.echo(f"    premise: {q['hypothetical_premise']}")
    labels = [
        *(c.replace("_", " ") for c in q.get("categories") or []),
        *(d.replace("_", " ") for d in q.get("domains") or []),
    ]
    parts = [f"labels: {', '.join(labels)}"] if labels else []
    if q.get("target_name"):
        parts.append(f"about {q['target_name']}")
    if parts:
        typer.echo("    " + " · ".join(parts))
    if q.get("your_priorities"):
        typer.echo(f"    touches your priorities: {', '.join(q['your_priorities'])}")
    typer.echo(f"    why it matters: {q['why_it_matters']}")
    typer.echo(f"    what would resolve it: {q['what_would_resolve']}")
    for fig in q.get("figures") or []:
        typer.echo(f"    {fig['label']}: {fig['value']} ({fig['calc_ref']})")
    checked = q.get("checked") or []
    if checked:
        typer.echo("    already checked: " + "; ".join(c["what"] for c in checked[:3]))
    if q.get("why_tools_cannot_answer"):
        typer.echo(f"    why it asks you: {q['why_tools_cannot_answer']}")
    shown = q.get("presentation")
    if shown:
        typer.echo(f"    shown as a {shown['format'].replace('_', ' ')}:")
        for line in shown["text"].splitlines()[1:]:
            typer.echo(f"      {line}")
        typer.echo(f"    picture: questionme show {q['id']} --open")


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
    background: Annotated[
        bool, typer.Option("--background", help="Queue it and return at once.")
    ] = False,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """Review a target: investigate first, then ask only what its tools could not answer."""
    from questionme.review import service
    from questionme.review.render import review_view
    from questionme.schemas import ReviewDepth, TargetKind
    from questionme.store import Store

    if depth not in DEPTHS:
        raise typer.BadParameter(f"depth must be one of {', '.join(DEPTHS)}")
    try:
        target_kind = TargetKind(kind) if kind else None
    except ValueError as exc:
        raise typer.BadParameter(f"unknown kind {kind!r}") from exc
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
        rev = service.create_review(
            store,
            t,
            requested_by=_user(),
            depth=ReviewDepth(depth),
            angle=angle,
            max_questions=max_questions,
        )
        if background:
            _spawn_worker(rev.id)
            typer.echo(f"Queued review {rev.id}. Check it with: questionme reviews {rev.id}")
            return
        from questionme.jobs.runner import JobRunner

        runner = JobRunner(store, factory, max_concurrent=1)
        interrupted = False
        try:
            runner.submit(rev.id)
            typer.echo(f"Reviewing {t.name} (review {rev.id})...", err=True)
            runner.wait(rev.id)
        except KeyboardInterrupt:
            interrupted = True
            service.cancel_review(store, rev.id)
            runner.cancel(rev.id)
            runner.wait(rev.id, timeout=30)
            typer.echo("Cancelled.", err=True)
        finally:
            runner.shutdown(cancel=False)
        view = review_view(store, store.reviews.require(rev.id))
    if as_json:
        _print_json(view)
    else:
        _print_review(view)
    if view["status"] == "failed":
        raise typer.Exit(code=1)
    if interrupted:
        raise typer.Exit(code=130)  # as the shell reports Ctrl+C, so `&&` chains stop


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
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """List recent reviews, or show (or cancel) one."""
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
                raise typer.BadParameter(f"no review {review_id}")
            view = review_view(store, rev)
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
        typer.echo("No reviews yet. Start one with: questionme review <target>")
    for v in rows:
        typer.echo(
            f"{v['review_id']}  {v['status']:<9} {v['target'].get('name')}  "
            f"{len(v.get('findings') or [])} findings"
        )


def questions(
    review_id: Annotated[str | None, typer.Option("--review", help="Only this review.")] = None,
    status: Annotated[str, typer.Option(help="open, all, addressed_no_action, ...")] = "open",
    limit: Annotated[int, typer.Option(min=1, max=200)] = 20,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Show questions waiting for you, most severe first."""
    from questionme.review import service
    from questionme.review.render import question_view
    from questionme.review.untrusted import clean
    from questionme.schemas import QuestionStatus
    from questionme.store import Store

    try:
        wanted = None if status == "all" else QuestionStatus(status)
    except ValueError as exc:
        raise typer.BadParameter(f"unknown status {status!r}") from exc
    with Store.open() as store:
        qs = service.list_questions(store, review_id=review_id, status=wanted, limit=limit)
        views = [question_view(q) for q in qs]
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
        typer.echo("No questions.")
    for n, v in enumerate(views, 1):
        _print_question(v, n)
    _remember_list([v["id"] for v in views])
    if views:
        typer.echo(
            "\nRespond by number: `questionme respond 1 up` (down, good, dismiss --reason ...), "
            "or tap on the page: `questionme open`."
        )
    if proposals:
        typer.echo(f"\n{len(proposals)} proposed response(s) from an assistant await you:")
        for p in proposals:
            typer.echo(
                f"  {p.id}: {p.kind.value} on {p.question_id}"
                + (f" ({clean(p.note, 500)})" if p.note else "")
            )
        typer.echo(
            "  Accept one with `questionme respond --accept <response id>`, "
            "or all of them with `--accept all`."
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
    from questionme.review import service
    from questionme.schemas import ResponseKind
    from questionme.store import Store

    with Store.open() as store:
        if accept == "all":
            pending = service.pending_proposals(store)
            if not pending:
                typer.echo("No proposed responses are waiting.")
                return
            for proposal in pending:
                try:
                    done = service.accept_proposal(store, proposal.id, user=_user())
                except (service.NotFoundError, ValueError) as exc:
                    typer.echo(f"Skipped {proposal.id}: {exc}", err=True)
                    continue
                typer.echo(
                    f"Accepted {done.response.kind.value} on {done.question.id}; "
                    f"it is now {done.question.status.value}."
                )
            return
        if accept:
            try:
                result = service.accept_proposal(store, accept, user=_user())
            except (service.NotFoundError, ValueError) as exc:
                raise typer.BadParameter(str(exc)) from exc
        else:
            if not question_id or not response:
                raise typer.BadParameter("give a question id and a response, or --accept <id>")
            word = RESPONSE_WORDS.get(response.lower())
            if word is None:
                raise typer.BadParameter(f"unknown response {response!r}")
            kind = ResponseKind(word)
            if kind is ResponseKind.ANSWER and not note:
                raise typer.BadParameter("an answer needs --note")
            if reason and kind is not ResponseKind.DISMISS:
                raise typer.BadParameter("--reason goes with dismiss")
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
        f"Recorded {result.response.kind.value} on: {result.question.text[:120]}\n"
        f"  ({result.question.id} is now {result.question.status.value})"
    )
    if result.follow_up is not None:
        typer.echo(f"Follow-up {result.follow_up.id}: {result.follow_up.text}")
    if result.claim_id:
        typer.echo("Your note is kept as context for the next review of this target.")
    for notice in result.notices:
        typer.echo(notice)


def mcp() -> None:
    """Run the MCP server on stdio.

    Add it to Claude Code with: claude mcp add questionme -- questionme mcp
    """
    from questionme.interfaces.mcp_server import main

    main()
