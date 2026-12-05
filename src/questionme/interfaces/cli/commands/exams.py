"""``questionme exams``: which domains the review's models have passed, and ``exams run``.

A review only inspects the domains whose exam every model it uses has passed (the
competence gate in ``review.loop.ExamPolicy``; a step with its own model in ``step_models``
adds that model), so a new setup runs the exams once before its first review. A topic is
on while every full run on the current version of its exam, pooled, reaches the pass mark
(``questionme.exams.standing``). Exams go through the model layer like every other call, so
the spend caps in your settings apply and each call writes one cost record.

Runs published with QuestionMe for the same model, server and exam count too
(``questionme.exams.published``), so a popular model needs no exams of your own.
``exams publish`` makes such a file from your own runs (maintainers), and ``exams verify``
checks a file's signature and re-grades every answer in it.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from pathlib import Path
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


def _passed_domains(choice: Any, exams: Any, settings: Any) -> set[Any]:
    """Domains this review model's exams have switched on (the review's own rule)."""
    from questionme.exams.standing import on_for
    from questionme.store import Store

    with Store.open() as store:
        return on_for(store, choice.provider.value, choice.model, exams, settings)


@app.callback()
def status(ctx: typer.Context) -> None:
    """Show, for each model your reviews use, which domains its exams have switched on."""
    if ctx.invoked_subcommand is not None:
        return
    from questionme.exams.published import exam_rows, load_published
    from questionme.exams.standing import current_exams, standing
    from questionme.review.loop import is_version_of
    from questionme.store import Store

    settings, choices = _review_models()
    packs = _exam_packs(None)
    exams = current_exams(packs)
    published_used = 0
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
            rows = exam_rows(store, choice.provider.value, settings)
        for pack in packs:
            # The same rule the review's competence gate uses (review.loop.ExamPolicy).
            s = standing(rows, pack.domain, choice.model, exam=exams.get(pack.domain))
            published_used += s.published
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
    if published_used:
        typer.echo(
            tr(
                "Runs marked published were taken by QuestionMe's maintainers on the same model, "
                "server and exam, signed, and count as if you took them; your own runs count "
                "too. To count only your own: `questionme settings set published-exams off`."
            )
        )
    elif not settings.review.published_exams and load_published().bundles:
        typer.echo(
            tr(
                "Runs published with QuestionMe are not counted "
                "(`questionme settings set published-exams on` counts them)."
            )
        )
    for name, why in load_published().refused:
        typer.echo(
            tr("Published exam file {name} counts for nothing: {why}", name=name, why=why),
            err=True,
        )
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
        self.cost_record_ids.extend(r.id for r in (*call.earlier_tries, call.cost))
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

    from questionme.config.paths import data_dir
    from questionme.config.secrets import SecretStore
    from questionme.exams.cost import dollars, exam_estimate
    from questionme.exams.running import exams_lock, exams_running
    from questionme.exams.standing import current_exams

    if exams_running(data_dir()):
        typer.echo(_already_running())
        return
    settings, choices = _review_models()
    packs = _exam_packs(pack)
    exams = current_exams(packs)
    plan: list[tuple[Any, list[Any]]] = []
    for choice in choices:
        todo = packs
        if not pack and not every:
            passed = _passed_domains(choice, exams, settings)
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
    from questionme.exams.partial import partial_path

    # Answers a stopped run already paid for are kept and not asked (or paid for) again.
    kept = {
        (choice.label, p.id): len(k.answers)
        for choice, todo in plan
        for p in todo
        if (
            k := resumable(
                partial_path(data_dir(), p.id, choice.provider.value, choice.model),
                p.exam(),
                choice,
                items,
                seed,
            )
        )
    }
    total = sum(
        (items or p.exam().items_per_run) - kept.get((choice.label, p.id), 0)
        for choice, todo in plan
        for p in todo
    )
    to = (
        plan[0][0].label
        if len(plan) == 1
        else item_sep().join(
            tr("{model} ({count} exam(s))", model=choice.label, count=len(todo))
            for choice, todo in plan
        )
    )
    if not yes:
        from questionme.onboarding.steps import exams_why

        typer.echo(exams_why())
    typer.echo(
        tr(
            "{exams} exam(s), {total} questions, one model call each, to {model}.",
            exams=sum(len(todo) for _, todo in plan),
            total=total,
            model=to,
        )
    )
    if kept:
        typer.echo(
            tr(
                "{count} answer(s) from stopped runs are kept and not asked again.",
                count=sum(kept.values()),
            )
        )
    estimate = exam_estimate(
        settings,
        [
            (
                choice,
                sum(
                    (items or p.exam().items_per_run) - kept.get((choice.label, p.id), 0)
                    for p in todo
                ),
            )
            for choice, todo in plan
        ],
    )
    if estimate is not None:
        typer.echo(
            tr(
                "About ${cost} at the model's prices: about 2,700 tokens written per question, "
                "most of it the model's thinking (measured on Claude Opus 5.5).",
                cost=dollars(estimate),
            )
        )
    else:
        typer.echo(
            tr(
                "The cost is not known: QuestionMe has no prices for this model. Check the "
                "provider's prices before you start."
            )
        )
    typer.echo(_month_line(settings) + tr(" Each exam's cost is shown as it finishes."))
    secret_store = SecretStore()
    # Every model's provider is built before anything is spent, so a missing key for the
    # second model never stops the run halfway.
    inners = {
        choice.provider: _provider_or_exit(choice, settings, secret_store) for choice, _ in plan
    }
    # Exams are paid for: starting takes a plain yes, never just Enter.
    if not yes and not typer.confirm(tr("Start?"), default=False):
        raise typer.Exit(code=1)
    run_seed = seed if seed is not None else _random.randbelow(2**31)
    outcome = _Outcome()
    stopped = False
    with exams_lock(data_dir()) as free:
        if not free:
            # Another run (from setup, the Mac app or another terminal) started meanwhile.
            typer.echo(_already_running())
            return
        try:
            with _stoppable(data_dir()):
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
                        seed,
                    )
        except KeyboardInterrupt:
            stopped = True
    if stopped:
        typer.echo(
            "\n"
            + tr(
                "Stopped. Exams that finished keep their results and the one at work keeps "
                "the answers it paid for; `questionme exams run` takes the rest later. Spent "
                "{cost}.",
                cost=f"${outcome.spent:.2f}",
            )
        )
        raise typer.Exit(code=130)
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


#: The process id of the exam run holding the lock, beside it in the data folder, for
#: ``questionme exams stop`` (and the Mac app's Stop button).
PID_FILENAME = "exams.pid"


@contextlib.contextmanager
def _stoppable(base: Path) -> Iterator[None]:
    """While the block runs: its process id is in ``exams.pid``, and ``SIGTERM`` (``exams
    stop``) stops it as Ctrl+C does, so the exam at work stops and the finished ones keep
    their results."""
    import os
    import signal

    def stop(signum: int, frame: Any) -> None:
        raise KeyboardInterrupt

    pid_file = base / PID_FILENAME
    pid_file.write_text(str(os.getpid()), encoding="utf-8")
    try:
        previous = signal.signal(signal.SIGTERM, stop)
    except ValueError:  # not the main thread (tests): Ctrl+C still works
        previous = None
    try:
        yield
    finally:
        if previous is not None:
            signal.signal(signal.SIGTERM, previous)
        pid_file.unlink(missing_ok=True)


def _running_pid(base: Path) -> int | None:
    """The exam run's process id from ``exams.pid``, only while that process is alive and
    is QuestionMe (a stale file never stops another program)."""
    import os
    import subprocess

    try:
        pid = int((base / PID_FILENAME).read_text(encoding="utf-8").strip())
        os.kill(pid, 0)
    except (OSError, ValueError):
        return None
    try:
        command = subprocess.run(  # noqa: S603 - a fixed program and a number
            ["/bin/ps", "-ww", "-p", str(pid), "-o", "command="],
            capture_output=True, text=True, timeout=5, check=False,
        ).stdout  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return None
    command = command.lower()
    return pid if "questionme" in command and "exams" in command else None


@app.command("stop")
def stop_cmd() -> None:
    """Stop the exams running now (started by setup, the Mac app or another terminal).

    The exam at work stops; exams that finished keep their results, and `questionme exams
    run` takes the rest later."""
    import os
    import signal
    import time

    from questionme.config.paths import data_dir
    from questionme.exams.running import exams_running

    base = data_dir()
    if not exams_running(base):
        typer.echo(tr("No exams are running."))
        return
    pid = _running_pid(base)
    if pid is None:
        typer.echo(
            tr(
                "The exams are running, but from a QuestionMe too old to be stopped this way. "
                "Press Ctrl+C where they run, or wait for them to finish."
            ),
            err=True,
        )
        raise typer.Exit(code=1)
    os.kill(pid, signal.SIGTERM)
    deadline = time.monotonic() + 15
    while exams_running(base) and time.monotonic() < deadline:
        time.sleep(0.2)
    if exams_running(base):
        typer.echo(tr("Asked the exams to stop; they stop once the question at work returns."))
        return
    typer.echo(
        tr(
            "Stopped the exams. Exams that finished keep their results; `questionme exams "
            "run` takes the rest later."
        )
    )


def _already_running() -> str:
    return tr(
        "The exams are already running. `questionme exams` shows each result as it finishes; "
        "`questionme exams stop` stops them."
    )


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


def resumable(
    path: Path, exam: Any, choice: Any, items: int | None, seed: int | None = None
) -> Any:
    """The kept answers of ``choice``'s stopped run of ``exam``, when they can be resumed:
    same exam (fingerprint), same length, one model version, the items they answered still
    the first of the run, and the seed asked for (if one was). Kept answers that cannot be
    resumed are removed, so they are never mixed into another run."""
    from questionme.exams.partial import clear_partial, load_partial
    from questionme.exams.standing import exam_version

    kept = load_partial(path)
    if kept is None:
        clear_partial(path)
        return None
    if seed is not None and seed != kept.seed:
        # An explicit --seed asks for other questions: these are replaced by that run.
        return None
    ok = (
        kept.pack_ref == exam.pack_ref
        and kept.exam_version == exam_version(exam)
        and kept.provider == choice.provider.value
        and kept.model == choice.model
        and (kept.items or exam.items_per_run) == (items or exam.items_per_run)
        and len(kept.versions) <= 1
        and len(kept.answers) > 0
    )
    if ok:
        batch = exam.generate(kept.seed, items)
        # All of them too: the run may have stopped after its last answer, before the
        # result was stored.
        ok = len(kept.answers) <= len(batch) and all(
            a.item_id == it.id for a, it in zip(kept.answers, batch, strict=False)
        )
    if not ok:
        clear_partial(path)
        return None
    return kept


def _keep_answers(
    path: Path,
    exam: Any,
    choice: Any,
    items: int | None,
    seed: int,
    versions: list[str],
    answers: list[Any],
    prior: list[str],
    gated: Any,
) -> None:
    """Write the answers paid for so far (:mod:`questionme.exams.partial`). A failed write
    is reported, never allowed to stop a run that is being paid for."""
    from questionme.exams.partial import PartialRun, save_partial
    from questionme.exams.standing import exam_version

    try:
        save_partial(
            path,
            PartialRun(
                pack_ref=exam.pack_ref,
                exam_version=exam_version(exam) or "",
                provider=choice.provider.value,
                model=choice.model,
                seed=seed,
                items=items,
                versions=versions,
                answers=answers,
                cost_record_ids=prior + gated.cost_record_ids,
            ),
        )
    except OSError as exc:
        typer.echo(
            tr("Could not keep the answers so far ({error}); the run goes on.", error=exc),
            err=True,
        )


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
    seed_given: int | None = None,
) -> None:
    """``choice`` takes ``packs``; each result is saved as it finishes."""
    from questionme.models.registry import build_client
    from questionme.schemas import utcnow
    from questionme.store import Store

    with Store.open() as store:
        client = build_client(store, settings, secret_store, providers={choice.provider: inner})
        started = utcnow()
        try:
            _take_each(
                store,
                client,
                settings,
                choice,
                inner,
                packs,
                exams,
                items,
                run_seed,
                outcome,
                seed_given,
            )
        finally:
            # Also when stopped part way (`exams stop`, Ctrl+C): the calls made are paid for.
            outcome.spent += client.ledger.recorded_since(started)


def _take_each(
    store: Any,
    client: Any,
    settings: Any,
    choice: Any,
    inner: Any,
    packs: list[Any],
    exams: Any,
    items: int | None,
    run_seed: int,
    outcome: _Outcome,
    seed_given: int | None = None,
) -> None:
    """The exams of :func:`_take`, one by one. An exam this model stopped part-way before
    resumes with its kept answers (:mod:`questionme.exams.partial`)."""
    import asyncio

    from questionme.config.paths import data_dir
    from questionme.exams.framework import NO_ANSWER
    from questionme.exams.partial import clear_partial, partial_path
    from questionme.exams.published import exam_rows, settings_endpoint
    from questionme.exams.runner import ExamRunAborted, run_exam
    from questionme.exams.standing import standing
    from questionme.schemas import utcnow

    for p in packs:
        pack_started = utcnow()
        exam = p.exam()
        path = partial_path(data_dir(), p.id, choice.provider.value, choice.model)
        kept = resumable(path, exam, choice, items, seed_given)
        if kept:
            typer.echo(
                f"  {p.id:<24} "
                + tr(
                    "resuming a stopped run (seed {seed}): {count} answer(s) already paid "
                    "for are kept",
                    seed=kept.seed,
                    count=len(kept.answers),
                )
            )
        done = None
        while True:
            gated = _GatedProvider(client, choice.provider, inner)
            seed = kept.seed if kept else run_seed
            prior = list(kept.cost_record_ids) if kept else []

            def keep(
                answers: list[Any],
                versions: list[str],
                *,
                _path: Path = path,
                _exam: Any = exam,
                _seed: int = seed,
                _prior: list[str] = prior,
                _gated: Any = gated,
            ) -> None:
                # After every answer: a run stopped by a cap, the network or a quit
                # keeps what it paid for, and the next run resumes from here.
                _keep_answers(_path, _exam, choice, items, _seed, versions, answers, _prior, _gated)

            try:
                done = asyncio.run(
                    run_exam(
                        exam,
                        gated,
                        choice.model,
                        seed=seed,
                        n=items,
                        resume=kept.answers if kept else (),
                        resume_versions=kept.versions if kept else (),
                        on_answer=keep,
                    )
                )
            except ExamRunAborted as exc:
                if exc.version_changed and kept is not None:
                    # The kept answers came from another version of the model: they
                    # can never count with new ones, so the exam starts again now.
                    clear_partial(path)
                    typer.echo(
                        f"  {p.id:<24} "
                        + tr(
                            "the model now answers as another version than the kept "
                            "answers did, so they no longer count and this exam starts "
                            "again"
                        ),
                        err=True,
                    )
                    kept = None
                    continue
                outcome.failed += 1
                spent = client.ledger.recorded_since(pack_started)
                typer.echo(
                    f"  {p.id:<24} "
                    + tr("stopped: {error}. Cost {cost}", error=exc, cost=f"${spent:.2f}"),
                    err=True,
                )
                if len(exc.versions) > 1 or not exc.answers:
                    # Answers from two model versions can never make one run.
                    clear_partial(path)
                else:
                    # Saved again: a call paid for after the last answer (a cut-off
                    # reply whose retry was refused) is cited when the run resumes.
                    _keep_answers(
                        path,
                        exam,
                        choice,
                        items,
                        seed,
                        exc.versions,
                        exc.answers,
                        prior,
                        gated,
                    )
                    typer.echo(
                        f"  {'':<24} "
                        + tr(
                            "{count} answer(s) kept: the next `questionme exams run` "
                            "resumes this exam instead of asking them again.",
                            count=len(exc.answers),
                        ),
                        err=True,
                    )
            break
        if done is None:
            continue
        result = done.result.model_copy(
            update={
                "cost_record_ids": prior + gated.cost_record_ids,
                "endpoint": settings_endpoint(settings, choice.provider.value),
            }
        )
        store.exam_results.add(result)
        # Only once the result is stored: until then the kept answers are the record.
        clear_partial(path)
        outcome.answered.add((choice.model, result.model))
        spent = client.ledger.recorded_since(pack_started)
        now = standing(
            exam_rows(store, choice.provider.value, settings, domain=p.domain),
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


def _builtin_exams() -> dict[Any, Any]:
    """Each topic's current built-in exam (:class:`PackExam`), by domain: what published
    runs are taken and re-graded on (a pack of your own is never published)."""
    from questionme.exams.framework import PackExam
    from questionme.packs.configured import exam_packs
    from questionme.packs.loader import load_packs

    out: dict[Any, Any] = {}
    for p in exam_packs(load_packs()):
        exam = p.exam()
        if isinstance(exam, PackExam):
            out[p.domain] = exam
    return out


def _infos(built_in: dict[Any, Any]) -> dict[Any, Any]:
    """:class:`ExamInfo` of each exam in ``built_in``."""
    from questionme.exams.standing import ExamInfo, exam_version

    return {
        d: ExamInfo(
            pack_id=e.pack.id,
            version=exam_version(e),
            threshold=float(e.pass_threshold),
            items_per_run=int(e.items_per_run),
        )
        for d, e in built_in.items()
    }


@app.command("report")
def report(
    pack: Annotated[
        list[str] | None,
        typer.Argument(help="Pack ids to report on (default: every exam)."),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option(
            "--out",
            help="Folder to write into (default: exam-reports/ in QuestionMe's data folder).",
        ),
    ] = None,
) -> None:
    """Write a readable report of each review model's exam runs: every question as asked,
    the answer key and how close a number had to be, what the model answered, and why each
    answer was graded right or wrong."""
    from questionme.config.paths import data_dir
    from questionme.exams.published import exam_rows
    from questionme.exams.report import write_report
    from questionme.exams.standing import current_exams
    from questionme.review.loop import is_version_of
    from questionme.store import Store

    settings, choices = _review_models()
    packs = _exam_packs(pack)
    exams = current_exams(packs)
    built = {p.domain: p.exam() for p in packs}
    for choice in choices:
        with Store.open() as store:
            rows = exam_rows(store, choice.provider.value, settings)
        runs = [
            r
            for p in packs
            for r in rows
            if r.domain == p.domain
            and not r.held_out
            and is_version_of(r.model, choice.model)
            and (info := exams.get(p.domain)) is not None
            and r.exam_version == info.version
        ]
        if not runs:
            typer.echo(
                tr(
                    "{model}: no run on the current exams to report on yet "
                    "(`questionme exams run`).",
                    model=choice.label,
                )
            )
            continue
        folder = (out or data_dir() / "exam-reports") / _report_folder(choice)
        index = write_report(
            folder,
            runs,
            built,
            packs,
            title=f"Exam results: {choice.provider.value} {choice.model}",
        )
        typer.echo(
            tr(
                "{model}: wrote a report of {runs} run(s) to {path}",
                model=choice.label,
                runs=len(runs),
                path=index,
            )
        )


def _report_folder(choice: Any) -> str:
    """A folder name for ``choice``'s report: its provider and model, safe in a path."""
    import re

    return re.sub(r"[^A-Za-z0-9._-]+", "-", f"{choice.provider.value}--{choice.model}")


@app.command("publish")
def publish(
    out: Annotated[
        Path,
        typer.Option(help="Folder to write the file(s) to (default: the current folder)."),
    ] = Path("."),
    provider: Annotated[
        str | None,
        typer.Option(help="Provider to publish, with --model (default: every review model)."),
    ] = None,
    model: Annotated[str | None, typer.Option(help="Model to publish, with --provider.")] = None,
) -> None:
    """Sign a model's exam runs into a file that can ship with QuestionMe (maintainers).

    Every full run of the model on the current built-in exams goes in, the failed ones too,
    each with the model's answer to every item; nothing is left out because of its score.
    The file is signed with a key kept in your keychain (made the first time)."""
    from questionme import __version__
    from questionme.config.secrets import KeychainUnavailableError, SecretStore
    from questionme.config.settings import ModelChoice, ProviderKind
    from questionme.exams.published import (
        BundleError,
        SigningKeyError,
        TrustedSigner,
        file_name,
        is_local_endpoint,
        load_published,
        make_file,
        public_raw,
        read_bundle,
        regrade,
        select_runs,
        settings_endpoint,
        signer_id,
        signing_key,
    )
    from questionme.exams.standing import standings
    from questionme.schemas import ExamResult, utcnow
    from questionme.store import Store

    if (provider is None) != (model is None):
        raise typer.BadParameter(tr("give --provider and --model together"))
    settings, choices = _review_models()
    if provider is not None and model is not None:
        try:
            kind = ProviderKind(provider)
        except ValueError:
            raise typer.BadParameter(tr("unknown provider {name}", name=repr(provider))) from None
        choices = [ModelChoice(provider=kind, model=model)]
    unique: dict[tuple[str, str], Any] = {}
    for c in choices:
        unique.setdefault((c.provider.value, c.model), c)
    choices = list(unique.values())
    built_in = _builtin_exams()
    infos = _infos(built_in)
    if not out.is_dir():
        typer.echo(tr("{path} is not a folder.", path=out), err=True)
        raise typer.Exit(2)
    secrets = SecretStore()
    failed = 0
    for choice in choices:
        kind_name = choice.provider.value
        endpoint = settings_endpoint(settings, kind_name)
        if choice.provider is ProviderKind.MOCK:
            typer.echo(
                tr("{model}: the offline mock is never published.", model=choice.label), err=True
            )
            failed += 1
            continue
        if endpoint is None:
            typer.echo(
                tr(
                    "{model}: no server address QuestionMe can match (set `base_url` without a "
                    "query, then take the exams through it).",
                    model=choice.label,
                ),
                err=True,
            )
            failed += 1
            continue
        if is_local_endpoint(endpoint):
            typer.echo(
                tr(
                    "{model}: runs on a local server ({endpoint}) are never published, because "
                    "what answers there depends on that computer.",
                    model=choice.label,
                    endpoint=endpoint,
                ),
                err=True,
            )
            failed += 1
            continue
        with Store.open() as store:
            rows = store.exam_results.find(provider=kind_name, order_by="created_at")
        # The runs that already ship for this model are kept too (they were checked when they
        # shipped), so after an exam changes only that exam is taken again, even on another
        # computer.
        own = {r.id for r in rows}
        kept = [
            ExamResult.model_validate(r.model_dump())
            for r in load_published().runs_for(kind_name, endpoint)
            if r.id not in own
        ]
        picked = select_runs([*rows, *kept], choice.model, infos, endpoint)
        carried = len({r.id for r in kept} & {r.id for r in picked.runs})
        if carried:
            typer.echo(
                tr(
                    "{model}: keeping {count} run(s) from the results that ship with this "
                    "QuestionMe.",
                    model=choice.label,
                    count=carried,
                )
            )
        left_text = item_sep().join(
            text
            for n, text in (
                (
                    picked.no_answers,
                    tr("{count} taken before QuestionMe kept each answer", count=picked.no_answers),
                ),
                (
                    picked.other_server,
                    tr(
                        "{count} through another server, or not saying which",
                        count=picked.other_server,
                    ),
                ),
                (picked.older, tr("{count} on an earlier version of the exam", count=picked.older)),
                (picked.tryouts, tr("{count} try-out(s)", count=picked.tryouts)),
                (picked.held_out, tr("{count} on private held-out items", count=picked.held_out)),
                (picked.not_builtin, tr("{count} on a pack of your own", count=picked.not_builtin)),
            )
            if n
        )
        if not picked.runs:
            typer.echo(
                tr("{model}: no run to publish.", model=choice.label)
                + (" " + tr("Left out: {runs}.", runs=left_text) if left_text else "")
                + " "
                + tr("Take the exams with `questionme exams run --all`, then publish again."),
                err=True,
            )
            failed += 1
            continue
        try:
            private, made = signing_key(secrets, create=True)
        except (KeychainUnavailableError, SigningKeyError) as exc:
            typer.echo(str(exc), err=True)
            raise typer.Exit(2) from exc
        assert private is not None
        public = public_raw(private)
        sid = signer_id(public)
        try:
            text = make_file(
                private,
                provider=kind_name,
                endpoint=endpoint,
                model=choice.model,
                runs=picked.runs,
                made_at=utcnow(),
                questionme_version=__version__,
            )
            # The file is read back the way QuestionMe reads it, and every answer re-graded.
            loaded = read_bundle(text, trusted={sid: TrustedSigner(_b64(public), "you")})
        except BundleError as exc:
            typer.echo(tr("{model}: not written: {error}", model=choice.label, error=exc), err=True)
            failed += 1
            continue
        bad = [
            g
            for r in loaded.bundle.runs
            if not (g := regrade(r, built_in[r.domain])).ok or not g.current
        ]
        if bad:
            typer.echo(
                tr(
                    "{model}: not written: {count} run(s) do not re-grade to what they recorded "
                    "(`questionme exams verify <file>` lists them).",
                    model=choice.label,
                    count=len(bad),
                ),
                err=True,
            )
            failed += 1
            continue
        path = out / file_name(kind_name, choice.model)
        path.write_text(text, encoding="utf-8")
        # The same runs as pages anyone can read: docs/exam-results/ in the repository.
        from questionme.exams.report import write_report
        from questionme.packs.configured import exam_packs
        from questionme.packs.loader import load_packs

        index = write_report(
            out / path.stem,
            loaded.bundle.runs,
            built_in,
            exam_packs(load_packs()),
            title=f"Exam results: {kind_name} {choice.model}",
        )
        on = [d for d, s in standings(picked.runs, choice.model, infos).items() if s.passed]
        answers = sum(len(r.answers) for r in picked.runs)
        typer.echo(
            tr(
                "{model}: wrote {path}: {runs} run(s), {answers} answers (all re-graded and "
                "matching), switching on {on} of {total} topics.",
                model=choice.label,
                path=path,
                runs=len(picked.runs),
                answers=answers,
                on=len(on),
                total=len(infos),
            )
        )
        typer.echo("  " + tr("A readable report of these runs: {path}", path=index))
        if left_text:
            typer.echo("  " + tr("Left out: {runs}.", runs=left_text))
        if made:
            typer.echo("  " + tr("Made a signing key and kept it in your keychain: {id}.", id=sid))
        typer.echo(
            "  "
            + tr(
                "Signed by {id}. Its public half, for TRUSTED_SIGNERS in "
                "src/questionme/exams/published.py: {public}",
                id=sid,
                public=_b64(public),
            )
        )
    if failed:
        raise typer.Exit(1)
    typer.echo(
        tr(
            "To ship a file, add it to src/questionme/exams/published_runs/ (and the signer to "
            "TRUSTED_SIGNERS, once) and its report folder to docs/exam-results/, then run "
            "`questionme exams verify` (docs/exams.md)."
        )
    )


def _b64(raw: bytes) -> str:
    import base64

    return base64.b64encode(raw).decode("ascii")


@app.command("verify")
def verify(
    files: Annotated[
        list[Path] | None,
        typer.Argument(help="Published files to check (default: those shipped with QuestionMe)."),
    ] = None,
    any_signer: Annotated[
        bool,
        typer.Option(
            "--any-signer",
            help="Also check a file signed by a key QuestionMe does not trust yet (against the "
            "key it carries); such a file still counts for nothing.",
        ),
    ] = False,
) -> None:
    """Check published exam files: the signature, the rules, and every answer re-graded
    against items rebuilt from each run's seed."""
    from questionme.exams.published import RUNS_DIR, BundleError, read_bundle, regrade
    from questionme.exams.standing import standings

    paths = list(files) if files else sorted(RUNS_DIR.glob("*.json"))
    if not paths:
        typer.echo(tr("No published exam files ship with this QuestionMe yet."))
        return
    built_in = _builtin_exams()
    infos = _infos(built_in)
    bad = 0
    for path in paths:
        try:
            loaded = read_bundle(
                path.read_text(encoding="utf-8"), name=path.name, allow_untrusted=any_signer
            )
        except (OSError, UnicodeDecodeError, BundleError) as exc:
            typer.echo(tr("{name}: counts for nothing: {why}", name=path.name, why=exc))
            bad += 1
            continue
        b = loaded.bundle
        typer.echo(
            tr(
                "{name}: {provider} {model} at {endpoint}, signed by {signer} ({holder}), "
                "made with QuestionMe {version}",
                name=path.name,
                provider=b.provider,
                model=b.model,
                endpoint=b.endpoint,
                signer=loaded.signer,
                holder=loaded.holder
                or tr("a key QuestionMe does not trust: it counts for nothing"),
                version=b.questionme_version,
            )
        )
        checked = right = stale = 0
        problems: list[str] = []
        for run in b.runs:
            exam = built_in.get(run.domain)
            if exam is None:
                problems.append(
                    tr(
                        "{topic} ({run}): this QuestionMe has no built-in exam for the topic, so "
                        "the run cannot be re-graded",
                        topic=run.domain.value,
                        run=run.id,
                    )
                )
                continue
            g = regrade(run, exam)
            if not g.current:
                stale += 1
                continue
            checked += g.checked
            right += g.correct
            problems += [f"{run.domain.value} ({run.id}): {p}" for p in g.problems]
        current = [
            r for r in b.runs if r.domain in infos and r.exam_version == infos[r.domain].version
        ]
        on = [d for d, s in standings(current, b.model, infos).items() if s.passed]
        typer.echo(
            "  "
            + tr(
                "{runs} run(s); {checked} answers re-graded against keys rebuilt from each "
                "run's seed, {right} right; switches on {on} of {total} topics.",
                runs=len(b.runs),
                checked=checked,
                right=right,
                on=len(on),
                total=len(infos),
            )
        )
        if stale:
            typer.echo(
                "  "
                + tr(
                    "{count} run(s) are on an earlier version of their exam: they no longer "
                    "count and were not re-graded.",
                    count=stale,
                )
            )
        have = {(r.domain, r.exam_version) for r in b.runs}
        uncovered = sorted(i.pack_id for d, i in infos.items() if (d, i.version) not in have)
        if uncovered:
            # Only these need taking again: every other topic's runs still count.
            typer.echo(
                "  "
                + tr(
                    "No run on the current version of {count} exam(s), so for those topics "
                    "this file counts for nothing. Take just those again and publish: "
                    "`questionme exams run {packs}`, then `questionme exams publish "
                    "--provider {provider} --model {model}`.",
                    count=len(uncovered),
                    packs=" ".join(uncovered),
                    provider=b.provider,
                    model=b.model,
                )
            )
        for problem in problems:
            typer.echo("  " + tr("does not match: {problem}", problem=problem), err=True)
        if problems:
            bad += 1
    if bad:
        raise typer.Exit(1)
