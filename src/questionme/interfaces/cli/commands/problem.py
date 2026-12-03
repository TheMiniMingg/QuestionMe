"""Problem commands: ``problem`` (log, list, show, link, accept) and ``stats``.

``questionme problem log "what went wrong"`` records a problem you hit and shows earlier
questions that may have named it; ``questionme problem link <problem> <question>`` (or
``--none``) says which one did. Everything typed here is you acting directly, so a link
made here counts. ``questionme stats`` shows the success measures: caught before, lead
time, time to act, hit rate and burden, as counts.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Annotated, Any

import typer

problem_app = typer.Typer(
    help="Log problems you hit and link each to the earlier question that named it.",
    no_args_is_help=True,
)

SEVERITIES = ("critical", "high", "medium", "low", "info")


def register(app: typer.Typer) -> None:
    app.add_typer(problem_app, name="problem")
    app.command("stats")(stats)


def _user() -> Any:
    from questionme.review.service import os_user
    from questionme.schemas import Actor

    return Actor.user(os_user())


def _print_json(payload: object) -> None:
    typer.echo(json.dumps(payload, indent=2, default=str))


def _when(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise typer.BadParameter("give the time as an ISO date, such as 2026-12-01") from exc
    return parsed if parsed.tzinfo is not None else parsed.astimezone()


def _target_id(store: Any, target: str | None) -> str | None:
    if not target:
        return None
    if target.startswith("tgt_"):
        return target
    from questionme.review import service

    found = store.targets.find(locator=service.normalize_locator(target))
    if len(found) != 1:
        raise typer.BadParameter(f"no single target matches {target!r}; use its tgt_ id")
    return found[0].id


def _print_problem(view: dict[str, Any]) -> None:
    typer.echo(f"{view['id']}  [{view['severity']}] {view['title']}  ({view['occurred_at']})")
    if view.get("description"):
        typer.echo(f"  {view['description']}")
    typer.echo(f"  link: {view['link']}")
    named = view.get("named_by")
    if named:
        typer.echo(
            f"  named first by {named['question_id']}, {named['lead_time_days']} days before"
        )
    if view.get("proposed_question_id"):
        typer.echo(f"  proposed: {view['proposed_question_id']}; accept with: {view['to_confirm']}")
    for s in view.get("maybe_named_by") or []:
        typer.echo(f"  maybe named by {s['id']} ({s['asked_at'][:10]}): {s['text']}")
    if view.get("to_decide"):
        typer.echo(f"  decide with: {view['to_decide']}")


@problem_app.command("log")
def log(
    title: Annotated[str, typer.Argument(help="What went wrong, briefly.")],
    description: Annotated[str | None, typer.Option(help="More detail.")] = None,
    target: Annotated[
        str | None, typer.Option(help="Target id (tgt_...) or locator it happened in.")
    ] = None,
    when: Annotated[
        str | None, typer.Option(help="When it surfaced (ISO date or time; default now).")
    ] = None,
    severity: Annotated[str, typer.Option(help="critical, high, medium, low or info.")] = "medium",
    question: Annotated[
        str | None, typer.Option(help="The earlier question that named it, if you know.")
    ] = None,
    none: Annotated[bool, typer.Option("--none", help="No earlier question named it.")] = False,
    tag: Annotated[list[str] | None, typer.Option(help="Tag (repeatable).")] = None,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Record a problem you hit, and which earlier question named it (if any)."""
    from questionme.memory.problems import ProblemError, log_problem
    from questionme.memory.views import problem_view
    from questionme.schemas import Severity
    from questionme.store import Store

    if severity not in SEVERITIES:
        raise typer.BadParameter(f"severity must be one of {', '.join(SEVERITIES)}")
    if question and none:
        raise typer.BadParameter("give --question or --none, not both")
    with Store.open() as store:
        try:
            problem = log_problem(
                store,
                title,
                reported_by=_user(),
                description=description,
                target_id=_target_id(store, target),
                occurred_at=_when(when),
                severity=Severity(severity),
                tags=list(tag or []),
                earlier_question_id=question,
                no_earlier_question=none,
            )
        except ProblemError as exc:
            raise typer.BadParameter(str(exc)) from exc
        view = problem_view(store, problem)
    _print_json(view) if as_json else _print_problem(view)


@problem_app.command("list")
def list_(
    target: Annotated[str | None, typer.Option(help="Only this target.")] = None,
    limit: Annotated[int, typer.Option(min=1, max=500)] = 20,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Logged problems, newest first."""
    from questionme.memory.views import problem_view
    from questionme.store import Store

    with Store.open() as store:
        filters: dict[str, Any] = {}
        tid = _target_id(store, target)
        if tid:
            filters["target_id"] = tid
        problems = store.problems.find(
            order_by="occurred_at", descending=True, limit=limit, **filters
        )
        views = [problem_view(store, p) for p in problems]
    if as_json:
        _print_json(views)
        return
    if not views:
        typer.echo('No problems logged. Log one with: questionme problem log "what went wrong"')
    for v in views:
        _print_problem(v)


@problem_app.command("show")
def show(
    problem_id: Annotated[str, typer.Argument()],
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Show one problem."""
    from questionme.memory.views import problem_view
    from questionme.store import Store

    with Store.open() as store:
        problem = store.problems.get(problem_id)
        if problem is None:
            raise typer.BadParameter(f"no problem {problem_id}")
        view = problem_view(store, problem)
    _print_json(view) if as_json else _print_problem(view)


@problem_app.command("link")
def link(
    problem_id: Annotated[str, typer.Argument()],
    question_id: Annotated[
        str | None, typer.Argument(help="The earlier question that named it.")
    ] = None,
    none: Annotated[bool, typer.Option("--none", help="No earlier question named it.")] = False,
) -> None:
    """Say which earlier question named a problem, or that none did."""
    from questionme.memory.problems import ProblemError, link_problem
    from questionme.store import Store

    if bool(question_id) == none:
        raise typer.BadParameter("give a question id, or --none")
    with Store.open() as store:
        try:
            problem = link_problem(
                store, problem_id, by=_user(), question_id=question_id, none_named_it=none
            )
        except ProblemError as exc:
            raise typer.BadParameter(str(exc)) from exc
    if problem.no_earlier_question:
        typer.echo(f"{problem.id}: recorded that no earlier question named it.")
    else:
        typer.echo(f"{problem.id}: linked to {problem.earlier_question_id}.")


@problem_app.command("accept")
def accept(problem_id: Annotated[str, typer.Argument()]) -> None:
    """Accept the link an assistant proposed for a problem."""
    from questionme.memory.problems import ProblemError, accept_link
    from questionme.store import Store

    with Store.open() as store:
        try:
            problem = accept_link(store, problem_id, user=_user())
        except ProblemError as exc:
            raise typer.BadParameter(str(exc)) from exc
    typer.echo(f"{problem.id}: linked to {problem.earlier_question_id}.")


def stats(
    days: Annotated[
        int | None, typer.Option(min=1, help="Only the last N days (default: all).")
    ] = None,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Success measures: caught before, lead time, time to act, hit rate and burden."""
    from datetime import timedelta

    from questionme.memory.measures import measures
    from questionme.schemas import utcnow
    from questionme.store import Store

    since = utcnow() - timedelta(days=days) if days else None
    with Store.open() as store:
        m = measures(store, since=since)
    if as_json:
        _print_json(m)
        return
    p, q = m["problems"], m["questions"]
    lead, act, burden = m["lead_time_days"], m["time_to_act_minutes"], m["burden"]
    typer.echo(
        f"Problems: {p['logged']} logged; {p['caught_before']} named first by a question, "
        f"{p['missed']} missed, {p['awaiting_your_link']} waiting for you to link"
    )
    if lead["count"]:
        typer.echo(f"Lead time: median {lead['median']} days over {lead['count']} problem(s)")
    typer.echo(
        f"Questions: {q['asked']} asked, {q['responded']} answered by you, "
        f"{q['good_or_changed_decision']} marked ! or changed a decision, "
        f"{q['reopened']} reopened, {q['follow_ups']} follow-ups"
    )
    if act["count"]:
        typer.echo(f"Time to act: median {act['median']} minutes")
    if burden["questions_per_problem_caught"] is not None:
        typer.echo(f"Burden: {burden['questions_per_problem_caught']} questions per problem caught")
