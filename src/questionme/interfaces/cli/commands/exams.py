"""``questionme exams``: which domains the review's models have passed, and ``exams run``.

A review only inspects the domains whose exam every model it uses has passed (the
competence gate in ``review.loop.ExamPolicy``; a step with its own model in ``step_models``
adds that model), so a new setup runs the exams once before its first review. A topic is
on while every full run on the current version of its exam, pooled, reaches the pass mark
(``questionme.exams.standing``). Exams go through the model layer like every other call, so
the spend caps in your settings apply and each call writes one cost record.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Any

import typer

from questionme.i18n import item_sep, tr

if TYPE_CHECKING:
    from questionme.models.base import ModelProvider

app = typer.Typer(
    help="Exams that switch domains on for the models your reviews use.",
    invoke_without_command=True,
    no_args_is_help=False,
)


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="exams")


def _review_models() -> tuple[Any, list[Any]]:
    """Settings, and every model a review uses (each one takes the exams)."""
    from questionme.config.settings import SettingsError, load_settings

    try:
        settings = load_settings()
        return settings, settings.review_models()
    except SettingsError as exc:
        typer.echo(str(exc), err=True)  # it says how to fix it (`questionme setup`)
        raise typer.Exit(code=2) from exc


def _steps_of(settings: Any, choice: Any) -> str:
    """Which review steps use ``choice`` (said only when the review uses several models)."""
    from questionme.config.settings import REVIEW_STEPS
    from questionme.i18n import list_sep

    steps = [s for s in REVIEW_STEPS if settings.review_model_for(s) == choice]
    return tr("every step") if len(steps) == len(REVIEW_STEPS) else list_sep().join(steps)


def _exam_packs(only: list[str] | None) -> list[Any]:
    from questionme.exams.framework import PackExam
    from questionme.packs.configured import exam_packs, load_installed

    packs = [p for p in exam_packs(load_installed()) if isinstance(p.exam(), PackExam)]
    if only:
        unknown = sorted(set(only) - {p.id for p in packs})
        if unknown:
            known = ", ".join(sorted(p.id for p in packs))
            raise typer.BadParameter(
                tr("no exam for {packs} (exams: {known})", packs=", ".join(unknown), known=known)
            )
        packs = [p for p in packs if p.id in only]
    return packs


def _passed_domains(choice: Any, exams: Any) -> set[Any]:
    """Domains this review model's exams have switched on (the review's own rule)."""
    from questionme.exams.standing import on_for
    from questionme.store import Store

    with Store.open() as store:
        return on_for(store, choice.provider.value, choice.model, exams)


@app.callback()
def status(ctx: typer.Context) -> None:
    """Show, for each model your reviews use, which domains its exams have switched on."""
    if ctx.invoked_subcommand is not None:
        return
    from questionme.exams.standing import current_exams, standing
    from questionme.review.loop import is_version_of
    from questionme.store import Store

    settings, choices = _review_models()
    packs = _exam_packs(None)
    exams = current_exams(packs)
    for n, choice in enumerate(choices):
        if len(choices) == 1:
            typer.echo(tr("Review model: {model}", model=choice.label))
        else:
            typer.echo(
                ("\n" if n else "")
                + tr(
                    "Review model {n} of {count}: {model} ({steps})",
                    n=n + 1,
                    count=len(choices),
                    model=choice.label,
                    steps=_steps_of(settings, choice),
                )
            )
        with Store.open() as store:
            rows = list(
                store.exam_results.find(provider=choice.provider.value, order_by="created_at")
            )
        for pack in packs:
            # The same rule the review's competence gate uses (review.loop.ExamPolicy).
            s = standing(rows, pack.domain, choice.model, exam=exams.get(pack.domain))
            line = s.line()
            if not s.runs and s.tryouts:
                info = exams.get(pack.domain)
                tries = [
                    r
                    for r in rows
                    if r.domain == pack.domain
                    and is_version_of(r.model, choice.model)
                    and not r.full_length
                    and (info is None or info.version is None or r.exam_version == info.version)
                ]
                if tries:
                    line += tr(": latest {result}", result=_result_line(tries[-1]))
            typer.echo(f"  {pack.id:<24} {line}")
    typer.echo(
        "\n"
        + tr(
            "A topic is on while all its full runs on the current exam together score the pass "
            "mark; a run on an earlier version of the exam no longer counts."
        )
    )
    if len(choices) > 1:
        typer.echo(tr("Reviews inspect a topic only when every model above has it on."))
    typer.echo(tr("Run them with: questionme exams run"))


def _month_line(settings: Any) -> str:
    """This month's recorded model spend against the monthly cap, which exams count toward."""
    from questionme.models.client import SpendLedger, month_start
    from questionme.schemas import utcnow
    from questionme.store import Store

    with Store.open() as store:
        spent = SpendLedger(store).recorded_since(month_start(utcnow()))
    cap = settings.spend.monthly_usd
    if cap is None:
        return tr("Model spend this month: {spent} (no monthly cap).", spent=f"${spent:.2f}")
    return tr(
        "Model spend this month: {spent} of your {cap} cap, which exams count toward; if they "
        "reach it, the rest stop and reviews wait for next month or a higher cap "
        "(`spend.monthly_usd` in settings).",
        spent=f"${spent:.2f}",
        cap=f"${cap:.2f}",
    )


def _result_line(result: Any) -> str:
    """This run's own score (the topic's standing pools every full run)."""
    line = tr(
        "{correct}/{total} right (needs {threshold})",
        correct=result.items_correct,
        total=result.items_total,
        threshold=f"{result.pass_threshold:.0%}",
    )
    if not result.full_length:
        line += tr(
            "; a try-out: only a full run of {count} items can count", count=result.items_required
        )
    return line


def _topic_line(s: Any) -> str:
    """Whether the topic is on after this run, and on what pooled score."""
    state = tr("Topic on") if s.passed else tr("Topic off")
    if s.runs > 1:
        return tr(
            "{state} ({correct}/{total} over {count} full runs)",
            state=state,
            correct=s.correct,
            total=s.total,
            count=s.runs,
        )
    return state


class _GatedProvider:
    """A provider that sends every call through the model layer (spend caps, cost records)
    and remembers the cost record ids, so the exam result points at stored records."""

    def __init__(self, client: Any, kind: Any, inner: ModelProvider) -> None:
        self._client = client
        self._kind = kind
        self._inner = inner
        self.cost_record_ids: list[str] = []

    @property
    def name(self) -> str:
        return self._inner.name

    def pricing(self, model: str) -> Any:
        return self._inner.pricing(model)

    async def complete(self, request: Any) -> Any:
        call = await self._client.complete(request, provider=self._kind)
        self.cost_record_ids.append(call.cost.id)
        return call.response


@app.command("run")
def run(
    pack: Annotated[
        list[str] | None,
        typer.Argument(help="Pack ids to examine (default: the exams not passed yet)."),
    ] = None,
    items: Annotated[
        int | None,
        typer.Option(
            min=1,
            max=200,
            help="Items per exam (default: the pack's). Fewer is a try-out and cannot pass.",
        ),
    ] = None,
    seed: Annotated[int | None, typer.Option(help="Seed for the generated items.")] = None,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Do not ask before starting.")] = False,
    every: Annotated[
        bool,
        typer.Option("--all", help="Take every exam again, including the ones already passed."),
    ] = False,
) -> None:
    """Run exams against the models your reviews use and save the results.

    Without pack ids each model takes the exams it has not passed yet."""
    import secrets as _random

    from questionme.config.secrets import SecretStore
    from questionme.exams.standing import current_exams

    settings, choices = _review_models()
    packs = _exam_packs(pack)
    exams = current_exams(packs)
    plan: list[tuple[Any, list[Any]]] = []
    for choice in choices:
        todo = packs
        if not pack and not every:
            passed = _passed_domains(choice, exams)
            todo = [p for p in packs if p.domain not in passed]
            if not todo:
                typer.echo(
                    tr(
                        "{model} has passed every exam. `questionme exams run --all` takes them "
                        "again.",
                        model=choice.label,
                    )
                )
                continue
            if len(todo) < len(packs):
                typer.echo(
                    tr(
                        "Skipping the {count} exam(s) this model has passed "
                        "(`--all` takes them again).",
                        count=len(packs) - len(todo),
                    )
                    if len(choices) == 1
                    else tr(
                        "Skipping the {count} exam(s) {model} has passed "
                        "(`--all` takes them again).",
                        count=len(packs) - len(todo),
                        model=choice.label,
                    )
                )
        plan.append((choice, todo))
    if not plan:
        return
    total = sum(items or p.exam().items_per_run for _, todo in plan for p in todo)
    to = (
        plan[0][0].label
        if len(plan) == 1
        else item_sep().join(
            tr("{model} ({count} exam(s))", model=choice.label, count=len(todo))
            for choice, todo in plan
        )
    )
    typer.echo(
        tr(
            "{exams} exam(s), {total} questions, one model call each, to {model}.",
            exams=sum(len(todo) for _, todo in plan),
            total=total,
            model=to,
        )
    )
    typer.echo(_month_line(settings) + tr(" Each exam's cost is shown as it finishes."))
    secret_store = SecretStore()
    # Every model's provider is built before anything is spent, so a missing key for the
    # second model never stops the run halfway.
    inners = {
        choice.provider: _provider_or_exit(choice, settings, secret_store) for choice, _ in plan
    }
    if not yes and not typer.confirm(tr("Start?"), default=True):
        raise typer.Exit(code=1)
    run_seed = seed if seed is not None else _random.randbelow(2**31)
    outcome = _Outcome()
    for choice, todo in plan:
        if len(plan) > 1:
            typer.echo("\n" + tr("Exams for {model}:", model=choice.label))
        _take(
            settings,
            secret_store,
            choice,
            inners[choice.provider],
            todo,
            exams,
            items,
            run_seed,
            outcome,
        )
    typer.echo(
        "\n"
        + (
            tr(
                "Spent {cost}. Seed {seed}. Reviews inspect the topics marked on.",
                cost=f"${outcome.spent:.2f}",
                seed=run_seed,
            )
            if len(choices) == 1
            else tr(
                "Spent {cost}. Seed {seed}. Reviews inspect the topics marked on for every model.",
                cost=f"${outcome.spent:.2f}",
                seed=run_seed,
            )
        )
    )
    if outcome.asked and outcome.unreadable * 2 >= outcome.asked:
        typer.echo(
            tr(
                "{unreadable} of {asked} answers could not be read: the model did not reply in "
                "the JSON format asked for. A model or server without JSON output cannot pass; "
                "a model that supports structured output can (docs/models-and-data.md).",
                unreadable=outcome.unreadable,
                asked=outcome.asked,
            ),
            err=True,
        )
    from questionme.interfaces.cli.commands.setup import answered_as_note

    for configured, name in sorted(outcome.answered):
        note = answered_as_note(configured, name)
        if note:
            typer.echo(note.strip(), err=True)
    if outcome.failed:
        raise typer.Exit(code=1)


class _Outcome:
    """What every model's exams in one ``exams run`` added up to."""

    def __init__(self) -> None:
        self.failed = 0
        self.unreadable = 0
        self.asked = 0
        self.spent: Any = 0
        self.answered: set[tuple[str, str]] = set()


def _provider_or_exit(choice: Any, settings: Any, secret_store: Any) -> Any:
    """The provider adapter ``choice`` is examined through (exit 2 when it has no key)."""
    from questionme.models.base import ModelError
    from questionme.models.registry import build_provider

    try:
        return build_provider(choice.provider, settings, secret_store)
    except ModelError as exc:
        typer.echo(f"{exc}\n" + tr("Run `questionme setup` to add the key."), err=True)
        raise typer.Exit(code=2) from exc


def _take(
    settings: Any,
    secret_store: Any,
    choice: Any,
    inner: Any,
    packs: list[Any],
    exams: Any,
    items: int | None,
    run_seed: int,
    outcome: _Outcome,
) -> None:
    """``choice`` takes ``packs``; each result is saved as it finishes."""
    import asyncio

    from questionme.exams.framework import NO_ANSWER
    from questionme.exams.runner import ExamRunAborted, run_exam
    from questionme.exams.standing import standing
    from questionme.models.registry import build_client
    from questionme.schemas import utcnow
    from questionme.store import Store

    with Store.open() as store:
        client = build_client(store, settings, secret_store, providers={choice.provider: inner})
        started = utcnow()
        for p in packs:
            gated = _GatedProvider(client, choice.provider, inner)
            pack_started = utcnow()
            try:
                done = asyncio.run(run_exam(p.exam(), gated, choice.model, seed=run_seed, n=items))
            except ExamRunAborted as exc:
                outcome.failed += 1
                spent = client.ledger.recorded_since(pack_started)
                typer.echo(
                    f"  {p.id:<24} "
                    + tr("stopped: {error}. Cost {cost}", error=exc, cost=f"${spent:.2f}"),
                    err=True,
                )
                continue
            result = done.result.model_copy(update={"cost_record_ids": gated.cost_record_ids})
            store.exam_results.add(result)
            outcome.answered.add((choice.model, result.model))
            spent = client.ledger.recorded_since(pack_started)
            now = standing(
                store.exam_results.find(provider=choice.provider.value, domain=p.domain),
                p.domain,
                choice.model,
                exam=exams.get(p.domain),
            )
            typer.echo(
                f"  {p.id:<24} "
                + tr(
                    "{result}. Cost {cost}. {topic}",
                    result=_result_line(result),
                    cost=f"${spent:.2f}",
                    topic=_topic_line(now),
                )
            )
            lost = sum(g.detail == NO_ANSWER for g in done.grades)
            outcome.unreadable += lost
            outcome.asked += len(done.grades)
            if lost:
                typer.echo(f"  {'':<24} " + tr("{count} answer(s) could not be read", count=lost))
        outcome.spent += client.ledger.recorded_since(started)
