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

from questionme.i18n import term, tr
from questionme.interfaces.cli.commands import json_in_english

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
        raise typer.BadParameter(tr("give the time as an ISO date, such as 2026-12-01")) from exc
    return parsed if parsed.tzinfo is not None else parsed.astimezone()


def _target_id(store: Any, target: str | None) -> str | None:
    if not target:
        return None
    if target.startswith("tgt_"):
        return target
    from questionme.review import service

    found = store.targets.find(locator=service.normalize_locator(target))
    if len(found) != 1:
        raise typer.BadParameter(
            tr("no single target matches {target}; use its tgt_ id", target=repr(target))
        )
    return found[0].id


def _print_problem(view: dict[str, Any]) -> None:
    sev, when = term(view["severity"]), view["occurred_at"]
    typer.echo(f"{view['id']}  [{sev}] {view['title']}  ({when})")
    if view.get("description"):
        typer.echo(f"  {view['description']}")
    typer.echo("  " + tr("link: {state}", state=tr(view["link"])))
    named = view.get("named_by")
    if named:
        typer.echo(
            "  "
            + tr(
                "named first by {id}, {days} days before",
                id=named["question_id"],
                days=named["lead_time_days"],
            )
        )
    if view.get("proposed_question_id"):
        typer.echo(
            "  "
            + tr(
                "proposed: {id}; accept with: {command}",
                id=view["proposed_question_id"],
                command=view["to_confirm"],
            )
        )
    for s in view.get("maybe_named_by") or []:
        typer.echo(
            "  "
            + tr(
                "maybe named by {id} ({day}): {text}",
                id=s["id"],
                day=s["asked_at"][:10],
                text=s["text"],
            )
        )
    if view.get("to_decide"):
        typer.echo("  " + tr("decide with: {command}", command=view["to_decide"]))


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
    json_in_english(as_json)
    from questionme.memory.problems import ProblemError, log_problem
    from questionme.memory.views import problem_view
    from questionme.schemas import Severity
    from questionme.store import Store

    if severity not in SEVERITIES:
        raise typer.BadParameter(
            tr("severity must be one of {choices}", choices=", ".join(SEVERITIES))
        )
    if question and none:
        raise typer.BadParameter(tr("give --question or --none, not both"))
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
    json_in_english(as_json)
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
        typer.echo(tr('No problems logged. Log one with: questionme problem log "what went wrong"'))
    for v in views:
        _print_problem(v)


@problem_app.command("show")
def show(
    problem_id: Annotated[str, typer.Argument()],
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Show one problem."""
    json_in_english(as_json)
    from questionme.memory.views import problem_view
    from questionme.store import Store

    with Store.open() as store:
        problem = store.problems.get(problem_id)
        if problem is None:
            raise typer.BadParameter(tr("no problem {id}", id=problem_id))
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
        raise typer.BadParameter(tr("give a question id, or --none"))
    with Store.open() as store:
        try:
            problem = link_problem(
                store, problem_id, by=_user(), question_id=question_id, none_named_it=none
            )
        except ProblemError as exc:
            raise typer.BadParameter(str(exc)) from exc
    if problem.no_earlier_question:
        typer.echo(tr("{id}: recorded that no earlier question named it.", id=problem.id))
    else:
        typer.echo(
            tr("{id}: linked to {question}.", id=problem.id, question=problem.earlier_question_id)
        )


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
    typer.echo(
        tr("{id}: linked to {question}.", id=problem.id, question=problem.earlier_question_id)
    )


def stats(
    days: Annotated[
        int | None, typer.Option(min=1, help="Only the last N days (default: all).")
    ] = None,
    as_json: Annotated[bool, typer.Option("--json")] = False,
) -> None:
    """Success measures: caught before, lead time, time to act, hit rate and burden."""
    json_in_english(as_json)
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
        tr(
            "Problems: {logged} logged; {caught} named first by a question, {missed} missed, "
            "{waiting} waiting for you to link",
            logged=p["logged"],
            caught=p["caught_before"],
            missed=p["missed"],
            waiting=p["awaiting_your_link"],
        )
    )
    if lead["count"]:
        typer.echo(
            tr(
                "Lead time: median {days} days over {count} problem(s)",
                days=lead["median"],
                count=lead["count"],
            )
        )
    typer.echo(
        tr(
            "Questions: {asked} asked, {answered} answered by you, {good} marked ! or changed a "
            "decision, {reopened} reopened, {follow_ups} follow-ups",
            asked=q["asked"],
            answered=q["responded"],
            good=q["good_or_changed_decision"],
            reopened=q["reopened"],
            follow_ups=q["follow_ups"],
        )
    )
    if act["count"]:
        typer.echo(tr("Time to act: median {minutes} minutes", minutes=act["median"]))
    if burden["questions_per_problem_caught"] is not None:
        typer.echo(
            tr(
                "Burden: {count} questions per problem caught",
                count=burden["questions_per_problem_caught"],
            )
        )
