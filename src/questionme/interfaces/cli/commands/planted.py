"""``questionme planted``: the planted-problems suite (see docs/planted.md).

Small projects with known problems hidden in them, reviewed blind, to measure what
QuestionMe notices without being told. ``list`` shows the cases, ``estimate`` what a run
costs, ``run`` runs them (it shows the cost and asks first), ``report`` scores a run,
``answers`` shows what was planted in a case, ``publish`` signs a run for shipping and
``scorecard`` shows the runs that ship with QuestionMe. The suite measures; it never
switches anything on or off.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Annotated, Any

import typer

from questionme.interfaces.cli.commands import json_in_english

app = typer.Typer(
    help="The planted-problems suite: projects with known problems, reviewed blind.",
    invoke_without_command=True,
)


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="planted")


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------


def _model(spec: str | None, settings: Any) -> Any:
    """``provider:model`` (or a bare model name: Claude models are Anthropic's, GPT models
    OpenAI's) as a model choice; the review model when ``spec`` is empty."""
    from questionme.config.settings import ModelChoice, ProviderKind
    from questionme.i18n import tr

    if not spec:
        return settings.model_for("review")
    provider, _, name = spec.partition(":")
    if not name:
        name = provider
        provider = (
            "anthropic"
            if name.startswith("claude")
            else "openai"
            if name.startswith(("gpt", "o1", "o3", "o4"))
            else ""
        )
    try:
        return ModelChoice(provider=ProviderKind(provider), model=name)
    except ValueError as exc:
        raise typer.BadParameter(
            tr("say the model as provider:model, for example anthropic:claude-haiku-5-5")
        ) from exc


def _money(value: str | None, what: str) -> Decimal | None:
    from questionme.i18n import tr

    if value is None:
        return None
    try:
        out = Decimal(value.strip().lstrip("$"))
    except InvalidOperation as exc:
        raise typer.BadParameter(tr("{what} must be an amount in dollars", what=what)) from exc
    if out <= 0:
        raise typer.BadParameter(tr("{what} must be more than $0", what=what))
    return out


def _select(sample: int | None, only: list[str] | None) -> list[Any]:
    from questionme.i18n import tr
    from questionme.planted.cases import CaseError, list_cases, sample_cases

    if sample is not None and only:
        raise typer.BadParameter(tr("give --sample or --case, not both"))
    try:
        if only:
            return list_cases(only)
        if sample is not None:
            return sample_cases(sample)
        return list_cases()
    except CaseError as exc:
        raise typer.BadParameter(str(exc)) from exc


def _settings() -> Any:
    from questionme.config.settings import SettingsError, load_settings

    try:
        return load_settings()
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc


def _problems(cases: list[Any]) -> int:
    return sum(len(c.problems) for c in cases)


def _estimate_lines(est: Any, max_total: Decimal | None) -> list[str]:
    from questionme.i18n import tr

    t = est.tokens
    basis = (
        tr(
            "measured on your run of {count} case(s) on {model}",
            count=t.measured_cases,
            model=t.measured_model,
        )
        if t.measured_cases
        else tr("typical use for a review")
    )
    if est.price_is_guess:
        basis += tr("; QuestionMe has no price for this model, so a high one is assumed")
    lines = [
        tr(
            "{model}: {cases} case(s), about ${low} to ${high} in all (${case_low} to "
            "${case_high} a case, {basis}).",
            model=est.model,
            cases=est.cases,
            low=est.low,
            high=est.high,
            case_low=est.per_case_low,
            case_high=est.per_case_high,
            basis=basis,
        )
    ]
    if est.capped:
        lines.append(
            "  "
            + tr(
                "Cases will likely stop at their ${cap} cap with some concerns unchecked.",
                cap=est.per_case_cap,
            )
        )
    else:
        lines.append("  " + tr("Each case stops at ${cap}.", cap=est.per_case_cap))
    if max_total is not None:
        lines.append(
            "  "
            + tr(
                "The run stops before it could pass ${total}: a case starts only while its "
                "cap still fits.",
                total=max_total,
            )
        )
    return lines


# --------------------------------------------------------------------------------------
# list, answers
# --------------------------------------------------------------------------------------


@app.callback()
def overview(ctx: typer.Context) -> None:
    """List the cases."""
    if ctx.invoked_subcommand is not None:
        return
    list_cmd(sample=None, as_json=False)


@app.command("list")
def list_cmd(
    sample: Annotated[
        int | None, typer.Option(min=1, help="Only the cases a sample of this size takes.")
    ] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """List the cases: topic group, planted problems by rarity, and title."""
    json_in_english(as_json)
    from questionme.i18n import labelled, tr
    from questionme.planted.cases import GROUPS, RARITIES, RARITY_NAMES

    cases = _select(sample, None)
    if as_json:
        import json

        typer.echo(
            json.dumps(
                [
                    {
                        "id": c.id,
                        "group": c.group,
                        "title": c.title,
                        "control": c.control,
                        "problems": [
                            {"id": p.id, "rarity": p.rarity, "domain": p.domain.value}
                            for p in c.problems
                        ],
                        "decoys": [d.id for d in c.decoys],
                    }
                    for c in cases
                ],
                indent=2,
            )
        )
        return
    for c in cases:
        counts = " ".join(
            f"{tr(RARITY_NAMES[r])[0]}{sum(1 for p in c.problems if p.rarity == r)}"
            for r in RARITIES
            if any(p.rarity == r for p in c.problems)
        )
        mark = tr("control") if c.control else counts
        typer.echo(f"{c.id:<28} {mark:<12} {labelled(c.shown('title'), c.shown('summary'))}")
    by_rarity = {r: sum(1 for c in cases for p in c.problems if p.rarity == r) for r in RARITIES}
    typer.echo("")
    typer.echo(
        tr(
            "{cases} case(s), {problems} planted problem(s): {common} common, {uncommon} "
            "uncommon, {rare} rare; {controls} control case(s) with nothing planted.",
            cases=len(cases),
            problems=_problems(cases),
            common=by_rarity["common"],
            uncommon=by_rarity["uncommon"],
            rare=by_rarity["rare"],
            controls=sum(1 for c in cases if c.control),
        )
    )
    groups = {g: sum(1 for c in cases if c.group == g) for g in GROUPS}
    typer.echo(
        tr("Topic groups:")
        + " "
        + "; ".join(f"{tr(GROUPS[g])} {n}" for g, n in groups.items() if n)
    )
    typer.echo(tr("What was planted in one: questionme planted answers CASE"))


@app.command("answers")
def answers(
    case_id: Annotated[str, typer.Argument(help="Case id (see `questionme planted list`).")],
) -> None:
    """Show what was planted in a case, why it matters and what a miss could mean live."""
    from questionme.i18n import labelled, tr
    from questionme.planted.cases import RARITY_NAMES, CaseError, list_cases, load_sources

    try:
        (case,) = list_cases([case_id])
    except CaseError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc
    sources = load_sources()
    typer.echo(labelled(case.shown("title"), case.shown("summary")))
    if case.control:
        typer.echo(tr("A control: nothing is planted in it."))
    for p in case.problems:
        typer.echo("")
        typer.echo(f"[{tr(RARITY_NAMES[p.rarity])}] {p.shown('title')}  ({p.id})")
        typer.echo("  " + labelled(tr("What"), p.shown("what")))
        typer.echo("  " + labelled(tr("Where"), p.where))
        typer.echo("  " + labelled(tr("Why it matters"), p.shown("why")))
        typer.echo("  " + labelled(tr("If missed live"), p.shown("if_missed")))
        typer.echo("  " + labelled(tr("Covered by check"), p.check or tr("none (open reasoning)")))
        for key in p.sources:
            typer.echo(f"    - {sources[key].cite()}")
    for d in case.decoys:
        typer.echo("")
        typer.echo(labelled(tr("Fine as it is"), d.shown("what")))


# --------------------------------------------------------------------------------------
# estimate, run
# --------------------------------------------------------------------------------------


@app.command("estimate")
def estimate(
    model: Annotated[
        list[str] | None,
        typer.Option(
            "--model",
            help="provider:model to price (repeat for several; default: your review model).",
        ),
    ] = None,
    sample: Annotated[
        int | None, typer.Option(min=1, help="A sample of this many cases (default: all).")
    ] = None,
    cap: Annotated[str | None, typer.Option(help="Cap per case in dollars.")] = None,
) -> None:
    """What a run would cost on each model, before anything is spent."""
    from questionme.config.paths import data_dir
    from questionme.i18n import tr
    from questionme.planted.estimate import estimate_run, measured_tokens
    from questionme.planted.run import load_runs, settings_for_model

    settings = _settings()
    cases = _select(sample, None)
    per_case = _money(cap, "--cap") or settings.spend.per_review_usd
    tokens = measured_tokens(load_runs(data_dir()))
    total_low = total_high = Decimal(0)
    for spec in model or [None]:
        choice = _model(spec, settings)
        est = estimate_run(
            settings_for_model(settings, choice), choice, len(cases), per_case, tokens=tokens
        )
        total_low += est.low
        total_high += est.high
        for line in _estimate_lines(est, None):
            typer.echo(line)
    if model and len(model) > 1:
        typer.echo(tr("All together: about ${low} to ${high}.", low=total_low, high=total_high))
    typer.echo(
        tr(
            "{cases} case(s) with {problems} planted problem(s). These are estimates; the run "
            "shows it again and asks before it starts.",
            cases=len(cases),
            problems=_problems(cases),
        )
    )


@app.command("run")
def run(
    model: Annotated[
        str | None,
        typer.Option(help="provider:model to measure (default: your review model)."),
    ] = None,
    sample: Annotated[
        int | None,
        typer.Option(
            min=1,
            help="Run a sample of this many cases, spread over every topic "
            "group and rarity (the same cases every time).",
        ),
    ] = None,
    case: Annotated[
        list[str] | None, typer.Option("--case", help="Run only these cases (repeat).")
    ] = None,
    cap: Annotated[
        str | None, typer.Option(help="Cap per case in dollars (default: your review cap).")
    ] = None,
    max_total: Annotated[
        str | None,
        typer.Option("--max-total", help="Stop before the whole run could pass this amount."),
    ] = None,
    parallel: Annotated[int, typer.Option(min=1, max=6, help="Cases reviewed at once.")] = 2,
    resume: Annotated[
        str | None, typer.Option(help="Carry on a stopped run (its id) with its settings.")
    ] = None,
    again: Annotated[
        list[str] | None,
        typer.Option(
            "--again",
            help="With --resume: review this finished case again, for example one whose "
            "model calls kept failing (repeat).",
        ),
    ] = None,
    keep: Annotated[
        bool, typer.Option("--keep", help="Keep each case's folder and store to look at.")
    ] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Do not ask before starting.")] = False,
) -> None:
    """Review the cases blind on one model and score what it caught.

    Shows what the run will cost and asks before anything is spent. Every model call counts
    toward your spend limits. The run is saved after each case, so `--resume` carries on a
    stopped one."""
    import asyncio

    from questionme.config.paths import data_dir
    from questionme.i18n import tr
    from questionme.planted.cases import list_cases
    from questionme.planted.estimate import estimate_run, measured_tokens
    from questionme.planted.run import (
        describe_setup,
        load_run,
        load_runs,
        run_cases,
        settings_for_model,
        start_run,
    )
    from questionme.review.engine import settings_engine_config
    from questionme.store import Store

    base = data_dir()
    settings = _settings()
    if resume:
        try:
            planted_run = load_run(base, resume)
        except (OSError, ValueError) as exc:
            typer.echo(tr("No saved run {id}.", id=resume), err=True)
            raise typer.Exit(code=2) from exc
        from questionme.config.settings import ModelChoice, ProviderKind
        from questionme.planted.cases import CASES_DIR

        if any(not (CASES_DIR / i / "case.toml").is_file() for i in planted_run.case_ids):
            typer.echo(
                tr(
                    "Run {id} was made on an earlier version of the cases; start a new one.",
                    id=resume,
                ),
                err=True,
            )
            raise typer.Exit(code=2)
        changed = planted_run.changed_cases()
        if changed:
            # Its questions answered other files: those cases are reviewed again (shown in
            # the estimate below), and every other finished case is kept.
            planted_run.forget(changed)
            typer.echo(
                tr(
                    "{count} case(s) changed since this run reviewed them, so they are "
                    "reviewed again: {cases}.",
                    count=len(changed),
                    cases=", ".join(changed),
                )
            )
        failed = [i for i in planted_run.failed_ids if i not in changed]
        if failed:
            # An error is not the model's answer: those cases are reviewed again too.
            planted_run.forget(failed)
            typer.echo(
                tr(
                    "{count} case(s) failed with an error last time, so they are reviewed "
                    "again: {cases}.",
                    count=len(failed),
                    cases=", ".join(failed),
                )
            )
        unknown = [i for i in again or [] if i not in planted_run.case_ids]
        if unknown:
            typer.echo(
                tr("Run {id} has no case {cases}.", id=resume, cases=", ".join(unknown)),
                err=True,
            )
            raise typer.Exit(code=2)
        redo = sorted({i for i in again or [] if i in planted_run.done_ids})
        if redo:
            planted_run.forget(redo)
            typer.echo(
                tr(
                    "{count} case(s) you named are reviewed again: {cases}.",
                    count=len(redo),
                    cases=", ".join(redo),
                )
            )
        choice = ModelChoice(
            provider=ProviderKind(planted_run.setup.provider), model=planted_run.setup.model
        )
        cases = list_cases(planted_run.case_ids)
        per_case = planted_run.setup.per_case_cap_usd
        total = _money(max_total, "--max-total") or planted_run.setup.max_total_usd
        planted_run.setup = planted_run.setup.model_copy(update={"max_total_usd": total})
        planted_run.catch_up()  # cases still to run see today's files; all score with today's keys
    else:
        choice = _model(model, settings)
        cases = _select(sample, case)
        per_case = _money(cap, "--cap") or settings.spend.per_review_usd
        total = _money(max_total, "--max-total")
    measured = settings_for_model(settings, choice)
    todo = [c for c in cases if not resume or c.id not in planted_run.done_ids]
    est = estimate_run(
        measured, choice, len(todo), per_case, tokens=measured_tokens(load_runs(base))
    )
    typer.echo(
        tr(
            "Blind review of {cases} case(s) ({problems} planted problem(s)) on {model}, one "
            "full review each, written in English for scoring.",
            cases=len(todo),
            problems=_problems(todo),
            model=choice.label,
        )
    )
    for line in _estimate_lines(est, total):
        typer.echo(line)
    from questionme.interfaces.cli.commands.exams import _month_line

    typer.echo(_month_line(settings))
    if not todo:
        typer.echo(tr("Nothing left to run."))
        return
    if not yes and not typer.confirm(tr("Start?"), default=False):
        raise typer.Exit(code=1)

    def progress(what: str, c: Any, result: Any) -> None:
        if what == "start":
            typer.echo(tr("Reviewing {case}...", case=c.id), err=True)
            return
        from questionme.planted.score import score_case

        s = score_case(c, result.questions, result.status)
        typer.echo(
            tr(
                "{case}: {status}, {caught} of {planted} caught ({partly} partly), "
                "{questions} question(s), ${cost}",
                case=c.id,
                status=result.status,
                caught=s.caught,
                planted=len(c.problems),
                partly=s.partly,
                questions=s.questions,
                cost=f"{result.cost_usd:.2f}",
            ),
            err=True,
        )

    with Store.open() as store:
        try:
            config = settings_engine_config(store, measured, connectors=())
        except Exception as exc:  # no key for that provider, a broken setting
            typer.echo(
                tr(
                    "QuestionMe cannot use {model}: {error}. Run `questionme setup` to add its "
                    "key.",
                    model=choice.label,
                    error=exc,
                ),
                err=True,
            )
            raise typer.Exit(code=2) from exc
        if not resume:
            planted_run = start_run(
                cases,
                describe_setup(measured, choice, per_case_cap=per_case, max_total=total),
                sample=sample,
            )
        try:
            asyncio.run(
                run_cases(
                    planted_run,
                    cases,
                    user_store=store,
                    config=config,
                    parallel=parallel,
                    keep=keep,
                    progress=progress,
                    save_to=base,
                )
            )
        except KeyboardInterrupt:
            typer.echo(
                tr(
                    "Stopped. Carry on with: questionme planted run --resume {id}",
                    id=planted_run.id,
                ),
                err=True,
            )
            raise typer.Exit(code=130) from None
    typer.echo("")
    _print_report(planted_run)
    if planted_run.stopped:
        typer.echo(
            tr(
                "Stopped early: {why}. Carry on with: questionme planted run --resume {id}",
                why=planted_run.stopped,
                id=planted_run.id,
            )
        )


# --------------------------------------------------------------------------------------
# runs, report
# --------------------------------------------------------------------------------------


@app.command("runs")
def runs() -> None:
    """Your saved runs, newest first."""
    from questionme.config.paths import data_dir
    from questionme.i18n import tr
    from questionme.planted.run import load_runs

    found = load_runs(data_dir())
    if not found:
        typer.echo(tr("No runs yet. Start one with: questionme planted run"))
        return
    for r in found:
        s = r.summary or r.rescore()
        typer.echo(
            tr(
                "{id}  {model}  {done}/{cases} case(s)  {caught}/{planted} caught  ${cost}",
                id=r.id,
                model=r.setup.model,
                done=len(r.cases),
                cases=len(r.case_ids),
                caught=s.overall.caught,
                planted=s.overall.planted,
                cost=f"{r.cost_usd:.2f}",
            )
        )


@app.command("report")
def report(
    run_id: Annotated[str | None, typer.Argument(help="The run (default: your newest).")] = None,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
    every: Annotated[
        bool, typer.Option("--questions", help="List every question each case was asked.")
    ] = False,
) -> None:
    """Score a run: what was caught, partly named or missed, by rarity and topic group."""
    json_in_english(as_json)
    from questionme.config.paths import data_dir
    from questionme.i18n import tr
    from questionme.planted.run import load_run, load_runs

    base = data_dir()
    try:
        planted_run = load_run(base, run_id) if run_id else load_runs(base)[0]
    except (OSError, ValueError, IndexError) as exc:
        typer.echo(tr("No saved run {id}.", id=run_id) if run_id else tr("No runs yet."), err=True)
        raise typer.Exit(code=2) from exc
    if as_json:
        import json

        from questionme.planted.cases import list_cases
        from questionme.planted.score import score_case

        pool = {c.id: c for c in list_cases()}
        out = planted_run.model_dump(mode="json")
        out["summary"] = planted_run.rescore().model_dump(mode="json")
        out["scores"] = [
            score_case(pool[c.case_id], c.questions, c.status).model_dump(mode="json")
            for c in planted_run.cases
            if c.case_id in pool
        ]
        typer.echo(json.dumps(out, indent=2, ensure_ascii=False))
        return
    _print_report(planted_run, every=every)


def _print_report(planted_run: Any, *, every: bool = False) -> None:
    from questionme.i18n import labelled, tr
    from questionme.planted.cases import GROUPS, RARITIES, RARITY_NAMES, list_cases
    from questionme.planted.score import score_case

    pool = {c.id: c for c in list_cases()}
    s = planted_run.rescore()
    t = s.overall

    def pct(caught: int, planted: int) -> str:
        return f"{caught}/{planted} ({caught / planted:.0%})" if planted else "-"

    typer.echo(
        tr(
            "Run {id} on {model}: {done} of {cases} case(s), ${cost}.",
            id=planted_run.id,
            model=planted_run.setup.model,
            done=len(planted_run.cases),
            cases=len(planted_run.case_ids),
            cost=f"{planted_run.cost_usd:.2f}",
        )
    )
    typer.echo(
        tr(
            "Caught {caught}; partly named {partly} more (look at those); questions about "
            "things that are fine: {decoys} of {total}.",
            caught=pct(t.caught, t.planted),
            partly=t.partly,
            decoys=t.decoys_questioned,
            total=t.decoys,
        )
    )
    for r in RARITIES:
        if r in s.by_rarity:
            typer.echo(
                "  "
                + labelled(tr(RARITY_NAMES[r]), pct(s.by_rarity[r].caught, s.by_rarity[r].planted))
            )
    if "open" in s.by_basis:
        typer.echo(
            "  "
            + labelled(
                tr("No check written for it"),
                pct(s.by_basis["open"].caught, s.by_basis["open"].planted),
            )
        )
    for g, title in GROUPS.items():
        if g in s.by_group and s.by_group[g].planted:
            typer.echo("  " + labelled(tr(title), pct(s.by_group[g].caught, s.by_group[g].planted)))
    if s.failed_cases:
        typer.echo(tr("Reviews that did not finish: {cases}", cases=", ".join(s.failed_cases)))
    typer.echo("")
    for c in planted_run.cases:
        case = pool.get(c.case_id)
        if case is None:
            continue
        cs = score_case(case, c.questions, c.status)
        typer.echo(
            f"{case.id}: "
            + tr(
                "{caught} of {planted} caught, {questions} question(s), ${cost}",
                caught=cs.caught,
                planted=len(case.problems),
                questions=cs.questions,
                cost=f"{c.cost_usd:.2f}",
            )
        )
        if c.not_examined:
            typer.echo(
                "  "
                + tr(
                    "Topics skipped because the model has not passed their exam: {topics}",
                    topics=", ".join(c.not_examined),
                )
            )
        problems = {p.id: p for p in case.problems}
        for ps in cs.problems:
            mark = {"caught": "+", "partly": "~", "missed": "-"}[ps.outcome]
            typer.echo(f"  {mark} {problems[ps.problem_id].shown('title')}")
            for i in ps.by[:2]:
                typer.echo(f"      {c.questions[i].text}")
        for ds in cs.decoys:
            if ds.questioned_by:
                typer.echo(
                    "  ! " + tr("Questioned something that is fine: {what}", what=ds.decoy_id)
                )
        if every or any(ps.outcome != "caught" for ps in cs.problems):
            shown = c.questions if every else [c.questions[i] for i in cs.unmatched]
            if shown:
                typer.echo("  " + tr("Other questions asked:"))
                for q in shown:
                    typer.echo(f"    - {q.text}")


# --------------------------------------------------------------------------------------
# publish, scorecard
# --------------------------------------------------------------------------------------


@app.command("publish")
def publish(
    run_id: Annotated[str, typer.Argument(help="The run to sign (see `questionme planted runs`).")],
    out: Annotated[str, typer.Option(help="Folder to write the signed file to.")] = ".",
) -> None:
    """Sign a finished run with your publishing key, for shipping with QuestionMe.

    Uses the same keychain key as `questionme exams publish`; files count only when that
    key is listed in TRUSTED_SIGNERS."""
    from pathlib import Path

    from questionme.config.paths import data_dir
    from questionme.config.secrets import SecretStore
    from questionme.exams.published import signing_key
    from questionme.i18n import tr
    from questionme.planted.publish import PublishError, file_name, make_file
    from questionme.planted.run import WORK_DIRNAME, load_run

    try:
        planted_run = load_run(data_dir(), run_id)
    except (OSError, ValueError) as exc:
        typer.echo(tr("No saved run {id}.", id=run_id), err=True)
        raise typer.Exit(code=2) from exc
    private, _ = signing_key(SecretStore(), create=False)
    if private is None:
        typer.echo(
            tr("No signing key in your keychain: make one with `questionme exams publish`."),
            err=True,
        )
        raise typer.Exit(code=2)
    try:
        text = make_file(planted_run, private, copies=data_dir() / WORK_DIRNAME)
    except PublishError as exc:
        typer.echo(tr("Run {id} cannot be published: {why}.", id=run_id, why=exc), err=True)
        raise typer.Exit(code=1) from exc
    folder = Path(out).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / file_name(planted_run)
    path.write_text(text, encoding="utf-8")
    typer.echo(
        tr(
            "Wrote {path}. To ship it, add it to src/questionme/planted/published/ and "
            "update the pages with `questionme planted doc --write docs`.",
            path=path,
        )
    )


@app.command("scorecard")
def scorecard(
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False,
) -> None:
    """The runs that ship with QuestionMe, side by side."""
    json_in_english(as_json)
    from questionme.planted.publish import load_shipped, scorecard_markdown, scorecard_rows

    shipped = load_shipped()
    if as_json:
        import json

        typer.echo(
            json.dumps(
                {
                    "runs": scorecard_rows(shipped.runs),
                    "refused": [{"file": n, "why": w} for n, w in shipped.refused],
                },
                indent=2,
            )
        )
        return
    typer.echo(scorecard_markdown(shipped.runs))
    for name, why in shipped.refused:
        typer.echo(f"{name}: {why}", err=True)


@app.command("doc")
def doc(
    write: Annotated[
        str | None,
        typer.Option("--write", help="Write every page (English and Chinese) to this folder."),
    ] = None,
) -> None:
    """The catalogue of cases as Markdown, or write it and the scorecard to docs/."""
    from pathlib import Path

    from questionme.i18n import tr
    from questionme.planted.docs import catalogue_markdown, write_all

    if write is None:
        typer.echo(catalogue_markdown(), nl=False)
        return
    for path in write_all(Path(write).expanduser()):
        typer.echo(tr("Wrote {path}.", path=path))
