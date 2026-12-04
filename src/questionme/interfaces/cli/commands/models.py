"""``questionme models``: which model each review step uses, and changing one.

A review runs the same steps every time (:data:`questionme.config.settings.REVIEW_STEPS`).
By default they all use the review model (``step_models["review"]``, else the model setup
chose); ``questionme models set <step> <provider> <model>`` gives one step its own, saved as
``step_models["review:<step>"]``. A review inspects a topic only when every model it uses
has passed that topic's exam, so a new model takes the exams (``questionme exams run``)
before reviews inspect those topics again.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Annotated, Any

import typer

from questionme.i18n import list_sep, pad, tr

if TYPE_CHECKING:
    from questionme.config.settings import ProviderKind

app = typer.Typer(
    help="Which model each review step uses; give a step a cheaper or stronger one.",
    invoke_without_command=True,
    no_args_is_help=False,
)

REVIEW = "review"


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="models")


def _load() -> tuple[Any, Any]:
    from questionme.config.paths import UnsafeLocationError, data_dir
    from questionme.config.settings import SettingsError, load_settings

    try:
        base = data_dir()
        return base, load_settings(base)
    except (SettingsError, UnsafeLocationError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc


def _step_key(step: str) -> str:
    """``review`` or ``review:<step>``, from ``review``, ``ask`` or ``review:ask``."""
    from questionme.config.settings import REVIEW_STEP_PREFIX, REVIEW_STEPS

    if step == REVIEW:
        return REVIEW
    name = step.removeprefix(REVIEW_STEP_PREFIX)
    if name not in REVIEW_STEPS:
        raise typer.BadParameter(
            tr(
                "{step} is not a review step. Steps: {steps}",
                step=repr(step),
                steps=list_sep().join([REVIEW, *REVIEW_STEPS]),
            )
        )
    return REVIEW_STEP_PREFIX + name


@app.callback()
def show(ctx: typer.Context) -> None:
    """Show which model each review step uses, and what each step cost this month."""
    if ctx.invoked_subcommand is not None:
        return
    from questionme.config.settings import REVIEW_STEPS, SettingsError
    from questionme.models.client import month_start
    from questionme.models.costs import spend_by_purpose
    from questionme.schemas import utcnow
    from questionme.store import Store

    base, settings = _load()
    try:
        review = settings.model_for(REVIEW)
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    with Store.open(base) as store:
        spent = spend_by_purpose(store, since=month_start(utcnow()))
    typer.echo(tr("Review model: {model}", model=review.label))
    typer.echo(tr("Steps (this month's spend in brackets):"))
    width = max(len(s) for s in REVIEW_STEPS)
    for step, what in REVIEW_STEPS.items():
        choice = settings.review_model_for(step)
        line = f"  {step:<{width}}  {pad(tr(what), 56)}"
        cost = spent.get(step)
        if cost:
            line += " " + tr(
                "[{cost}, {calls} calls]", cost=f"${cost.cost_usd:.2f}", calls=cost.calls
            )
        if choice != review:
            line += "  " + tr("<- uses {model}", model=choice.label)
        typer.echo(line.rstrip())
    exams = spent.get("exam")
    if exams:
        typer.echo(
            tr(
                "Exams this month: {cost}, {calls} calls.",
                cost=f"${exams.cost_usd:.2f}",
                calls=exams.calls,
            )
        )
    models = settings.review_models()
    if len(models) > 1:
        typer.echo(
            tr(
                "Your reviews use {count} models. A review inspects a topic only when each of "
                "them has passed its exam (`questionme exams`).",
                count=len(models),
            )
        )
    typer.echo("")
    typer.echo(tr("Give a step its own model: `questionme models set <step> <provider> <model>`"))
    typer.echo(tr("Back to the review model: `questionme models reset <step>`"))
    typer.echo(
        tr("The PR check picks its own model in questionme-pr-check.toml (docs/pr-check.md).")
    )


@app.command("set")
def set_model(
    step: Annotated[
        str,
        typer.Argument(help="A review step (see `questionme models`), or `review` for all."),
    ],
    provider: Annotated[
        str, typer.Argument(help="anthropic, openai or openai_compatible (or mock).")
    ],
    model: Annotated[str, typer.Argument(help="The model id, such as claude-sonnet-5-5.")],
    base_url: Annotated[
        str | None,
        typer.Option(help="Server URL, for openai_compatible (one server for every step)."),
    ] = None,
    price_in: Annotated[
        str | None,
        typer.Option(help="Dollars per million input tokens, for a model with no known price."),
    ] = None,
    price_out: Annotated[
        str | None, typer.Option(help="Dollars per million output tokens.")
    ] = None,
    key_stdin: Annotated[
        bool, typer.Option("--key-stdin", help="Read this provider's key from standard input.")
    ] = False,
    replace_key: Annotated[
        bool, typer.Option("--replace-key", help="Ask for a new key even if one is stored.")
    ] = False,
) -> None:
    """Give one review step (or every step: `review`) its own model."""
    from questionme.config.settings import (
        REVIEW_STEP_PREFIX,
        ModelChoice,
        PriceOverride,
        ProviderConfig,
        ProviderKind,
        Settings,
        SettingsError,
        save_settings,
    )
    from questionme.interfaces.cli.commands import setup as setup_cmd

    key = _step_key(step)
    try:
        kind = ProviderKind(provider)
    except ValueError:
        raise typer.BadParameter(
            tr(
                "unknown provider {provider}; use one of {providers}",
                provider=repr(provider),
                providers=list_sep().join(k.value for k in ProviderKind),
            )
        ) from None
    p_in = setup_cmd._money(price_in, "--price-in")
    p_out = setup_cmd._money(price_out, "--price-out")
    if (p_in is None) != (p_out is None):
        typer.echo(tr("Give both --price-in and --price-out."), err=True)
        raise typer.Exit(2)
    base, settings = _load()
    if settings.default_model is None:
        typer.echo(tr("Choose a model with `questionme setup` first."), err=True)
        raise typer.Exit(2)

    providers = dict(settings.providers)
    if base_url is not None:
        try:
            url = ProviderConfig(base_url=base_url).base_url
        except ValueError as exc:
            typer.echo(tr("Invalid --base-url: {error}", error=exc), err=True)
            raise typer.Exit(2) from exc
        current = settings.provider_config(kind).base_url
        if current and current != url:
            typer.echo(
                tr(
                    "Note: every step on {provider} now goes to {url} (it was {current}).",
                    provider=kind.value,
                    url=url,
                    current=current,
                )
            )
        providers[kind] = settings.provider_config(kind).model_copy(update={"base_url": url})
    prices = list(settings.prices)
    if p_in is not None and p_out is not None:
        prices = [p for p in prices if not (p.provider is kind and p.model == model)] + [
            PriceOverride(provider=kind, model=model, input_per_mtok=p_in, output_per_mtok=p_out)
        ]
    step_models = {**settings.step_models, key: ModelChoice(provider=kind, model=model)}
    try:
        new = Settings.model_validate(
            {
                **settings.model_dump(),
                "providers": providers,
                "prices": prices,
                "step_models": step_models,
            }
        )
    except (ValueError, SettingsError) as exc:
        typer.echo(tr("Not saved: {error}", error=exc), err=True)
        raise typer.Exit(2) from exc

    _ensure_key(kind, key_stdin=key_stdin, replace=replace_key)
    if not setup_cmd._price_known(new, kind, model, new.provider_config(kind).base_url):
        typer.echo(
            tr(
                "QuestionMe has no price for {model}, so its calls are costed at the provider's "
                "highest rate and most would go over the per-call spend cap. Add --price-in and "
                "--price-out.",
                model=f"{kind.value} / {model}",
            ),
            err=True,
        )
    save_settings(new, base)
    choice = ModelChoice(provider=kind, model=model)
    own = [
        k.removeprefix(REVIEW_STEP_PREFIX)
        for k in new.step_models
        if k.startswith(REVIEW_STEP_PREFIX)
    ]
    if key == REVIEW and own:
        typer.echo(
            tr(
                "Saved: every review step uses {model}, except {steps}, which keep their own "
                "model.",
                model=choice.label,
                steps=list_sep().join(own),
            )
        )
    elif key == REVIEW:
        typer.echo(tr("Saved: every review step uses {model}.", model=choice.label))
    else:
        typer.echo(
            tr(
                "Saved: the {step} step uses {model}.",
                step=key.split(":", 1)[1],
                model=choice.label,
            )
        )
    _exam_note(choice, base, new)


@app.command("reset")
def reset(
    steps: Annotated[
        list[str] | None,
        typer.Argument(help="Steps to give back to the review model (`review`: the default)."),
    ] = None,
    every: Annotated[
        bool, typer.Option("--all", help="Every step back to the model setup chose.")
    ] = False,
) -> None:
    """Give steps back to the review model (and `review` back to the default model)."""
    from questionme.config.settings import REVIEW_STEP_PREFIX, save_settings

    if not steps and not every:
        raise typer.BadParameter(tr("name a step, or use --all"))
    base, settings = _load()
    keys = (
        [k for k in settings.step_models if k == REVIEW or k.startswith(REVIEW_STEP_PREFIX)]
        if every
        else [_step_key(s) for s in steps or []]
    )
    removed = [k for k in keys if k in settings.step_models]
    if not removed:
        typer.echo(tr("Nothing to reset: those steps already use the review model."))
        return
    remaining = {k: v for k, v in settings.step_models.items() if k not in removed}
    save_settings(settings.model_copy(update={"step_models": remaining}), base)
    typer.echo(tr("Reset: {steps}.", steps=list_sep().join(removed)))


def _ensure_key(kind: ProviderKind, *, key_stdin: bool, replace: bool) -> None:
    """Make sure ``kind`` has a key (asking for one, or reading it from standard input)."""
    from questionme.config.secrets import KeychainUnavailableError, SecretError
    from questionme.config.settings import PROVIDER_SECRET, ProviderKind
    from questionme.interfaces.cli.commands import setup as setup_cmd

    name = PROVIDER_SECRET[kind]
    if name is None:
        return
    secrets = setup_cmd._secret_store()
    found = secrets.get(name)
    if found is not None and not (replace or key_stdin):
        typer.echo(
            tr(
                "{provider} key: using the one in your {where}.",
                provider=kind.value,
                where=found.where,
            )
        )
        return
    value: str | None = None
    if key_stdin:
        value = sys.stdin.readline().strip() or None
    elif setup_cmd._stdin_is_tty():
        value = (
            typer.prompt(
                tr("{provider} API key (Enter to skip)", provider=kind.value),
                hide_input=True,
                default="",
                show_default=False,
            )
            or None
        )
    if value is None:
        if kind in (ProviderKind.OPENAI_COMPATIBLE, ProviderKind.ANTHROPIC):
            return  # a local server needs none; Anthropic may use `ant auth login`
        typer.echo(
            tr(
                "No {provider} key, so this step would fail. Run this again with --key-stdin, "
                "or set {variable}.",
                provider=kind.value,
                variable=name.value.upper(),
            ),
            err=True,
        )
        raise typer.Exit(2)
    try:
        secrets.set(name, value)
    except KeychainUnavailableError as exc:
        typer.echo(
            tr("{provider} key NOT stored: {error}", provider=kind.value, error=exc), err=True
        )
        return
    except SecretError as exc:
        typer.echo(
            tr("{provider} key NOT stored: {error}", provider=kind.value, error=exc), err=True
        )
        raise typer.Exit(2) from exc
    typer.echo(
        tr(
            "{provider} key: stored in the system keychain ({keychain}).",
            provider=kind.value,
            keychain=secrets.keychain_name(),
        )
    )


def _exam_note(choice: Any, base: Any, settings: Any) -> None:
    """Say how many topics reviews skip until the new model takes the exams."""
    if choice.provider.value == "mock":
        return
    from questionme.exams.standing import builtin_exams, on_for
    from questionme.store import Store

    exams = builtin_exams()
    with Store.open(base) as store:
        on = on_for(store, choice.provider.value, choice.model, exams, settings)
    missing = len(set(exams) - on)
    if missing:
        typer.echo(
            tr(
                "Reviews inspect a topic only when every model they use has passed its exam: "
                "{model} still needs {missing} of {total}. Run: `questionme exams run`",
                model=choice.label,
                missing=missing,
                total=len(exams),
            )
        )
