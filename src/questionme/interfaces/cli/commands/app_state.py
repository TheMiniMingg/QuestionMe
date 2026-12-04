"""``questionme app-state``: what the QuestionMe Mac app shows, as JSON.

The Mac app (``macos/``) is a window over this command line: it reads this report, and
changes things with the ordinary commands (``setup --yes``, ``caps set``, ``settings set``,
``pause``, ``resume``, ``exams run``). So every rule stays in one place, here in Python.

The report holds data only (numbers, names, true or false), always in English, like every
``--json`` output; the app words it in its own language. It never holds a key, only whether
one is stored and where. It is hidden from ``--help`` because it is for the app, not for
people, but it is safe to run.

``--full`` adds what the app's Settings window needs (slower: it asks the keychain, Claude
Code and launchd), and ``--online`` asks GitHub for the newest release.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any

import typer

from questionme.interfaces.cli.commands import json_in_english

#: Raised when a field changes meaning or goes away (the app checks it; adding fields is fine).
SCHEMA = 1

#: Tokens one exam question reads and writes, on average: the 435 questions took about
#: 267,000 tokens in and 130,000 out per model when measured (docs/costs.md, "Exams").
EXAM_TOKENS_IN = Decimal(267_000) / 435
EXAM_TOKENS_OUT = Decimal(130_000) / 435


def register(app: typer.Typer) -> None:
    app.command("app-state", hidden=True)(app_state)
    app.command("app-sign-in", hidden=True)(app_sign_in)


def app_state(
    full: Annotated[
        bool,
        typer.Option(
            "--full", help="Also the model key, scheduler, Claude, exams and connections."
        ),
    ] = False,
    online: Annotated[
        bool, typer.Option("--online", help="Also ask GitHub for the newest release.")
    ] = False,
) -> None:
    """Print what the Mac app shows, as JSON (for the app)."""
    json_in_english(True)
    from questionme import __version__
    from questionme.config.paths import DataFolderError, UnsafeLocationError, data_dir
    from questionme.config.settings import SettingsError, load_settings

    try:
        base = data_dir()
        settings = load_settings(base)
    except (SettingsError, UnsafeLocationError, DataFolderError) as exc:
        # The app shows the message and offers setup; it must still get JSON.
        _print_error(__version__, str(exc))
        raise typer.Exit(2) from exc
    try:
        state = collect(base, settings, full=full, online=online)
    except Exception as exc:
        # Still JSON with the version: without it the app would take QuestionMe for one
        # from before the app and install over it, maybe an older version.
        _print_error(__version__, f"{type(exc).__name__}: {exc}")
        raise typer.Exit(2) from exc
    typer.echo(json.dumps(state, indent=2, sort_keys=True))


def _print_error(version: str, message: str) -> None:
    typer.echo(json.dumps({"schema": SCHEMA, "version": version, "error": message}, indent=2))


def app_sign_in() -> None:
    """Sign in, in the browser, to the service an add-on connected (for the Mac app)."""
    import asyncio
    import webbrowser

    from questionme.config.paths import data_dir
    from questionme.config.settings import load_settings
    from questionme.connectors.base import ConnectorError
    from questionme.connectors.oauth import sign_in
    from questionme.i18n import tr
    from questionme.onboarding import mingstreet as ms

    cfg = ms.current(load_settings(data_dir()))
    if cfg is None:
        typer.echo(
            tr(
                "Mingstreet: not connected, so scheduled sweeps and Top Picks follow-ups stay "
                "off. Connect it with `questionme setup --mingstreet-url <its MCP address>`."
            ),
            err=True,
        )
        raise typer.Exit(2)
    typer.echo(tr("Mingstreet: opening your browser to sign in (once; it stays signed in)."))
    try:
        asyncio.run(sign_in(cfg, open_browser=webbrowser.open))
    except (ConnectorError, OSError) as exc:
        typer.echo(tr("Mingstreet: sign-in did not finish: {error}", error=exc), err=True)
        raise typer.Exit(1) from exc
    try:
        status = asyncio.run(ms.check(cfg))
    except Exception as exc:
        typer.echo(
            tr("Mingstreet: connected, but a test read failed: {error}", error=exc), err=True
        )
        raise typer.Exit(1) from exc
    typer.echo(tr("Mingstreet: connected ({status}).", status=status))


def _money(value: Decimal | None) -> str | None:
    return None if value is None else f"{Decimal(value):.2f}"


def collect(base: Path, settings: Any, *, full: bool = False, online: bool = False) -> dict:
    """The report as a dict (see the module docstring)."""
    from questionme import __version__
    from questionme.i18n import system_language
    from questionme.onboarding.install import installed_from

    model = settings.default_model
    state: dict[str, Any] = {
        "schema": SCHEMA,
        "version": __version__,
        "installed_from": installed_from(),
        "data_dir": str(base),
        "language": settings.display.language,
        "system_language": system_language(),
        "configured": model is not None,
        "model": None
        if model is None
        else {"provider": model.provider.value, "model": model.model},
    }
    from questionme.exams.running import exams_running

    state.update(_store_facts(base, settings))
    state["exams_running"] = exams_running(base)
    if full:
        state.update(_full(base, settings))
    if online:
        from questionme.onboarding.install import latest_release

        state["latest_release"] = latest_release()
    return state


def _store_facts(base: Path, settings: Any) -> dict[str, Any]:
    """What waits for you, the pause, and this month's spend against the limits."""
    from questionme.models.client import month_start
    from questionme.models.costs import spend_by_model, total
    from questionme.review.service import pending_proposals
    from questionme.schedule.pause import paused_now
    from questionme.schedule.settings import ScheduleSettingsError, load_schedule_settings
    from questionme.schemas import QuestionStatus, utcnow
    from questionme.store import Store

    now = utcnow()
    with Store.open(base) as store:
        open_questions = store.questions.count(status=QuestionStatus.OPEN.value)
        proposals = len(pending_proposals(store))
        pause = paused_now(store, now)
        spent = total(spend_by_model(store, since=month_start(now)))
    spend = settings.spend
    limits: dict[str, Any] = {
        "monthly": _money(spend.monthly_usd),
        "review": _money(spend.per_review_usd),
        "call": _money(spend.per_call_usd),
    }
    try:
        schedule = load_schedule_settings(base)
    except ScheduleSettingsError:
        schedule = None
    if schedule is not None:
        limits["scheduled-review"] = _money(schedule.review_cost_usd)
        limits["reviews-per-day"] = schedule.max_reviews_per_day
    return {
        "waiting": {"open_questions": open_questions, "proposals": proposals},
        "pause": {
            "paused": pause is not None,
            "until": None if pause is None or pause.until is None else pause.until.isoformat(),
        },
        "spend": {
            "month_usd": f"{spent:.4f}" if 0 < spent < Decimal("0.01") else f"{spent:.2f}",
            "limits": limits,
        },
    }


def _exam_estimate(settings: Any, questions: int) -> str | None:
    """About what ``questions`` exam questions cost on the review model (None: no price)."""
    from questionme.models.client import price_table_from

    model = settings.default_model
    if model is None or not questions:
        return None
    base_url = settings.provider_config(model.provider).base_url
    price = price_table_from(settings).lookup(
        model.provider.value, model.model, base_url=None if base_url is None else str(base_url)
    )
    if price is None:
        return None
    rate = price.base  # an exam question is far below every long-context tier
    per_question = (
        EXAM_TOKENS_IN * rate.input_per_mtok + EXAM_TOKENS_OUT * rate.output_per_mtok
    ) / Decimal(1_000_000)
    return f"{per_question * questions:.2f}"


def _full(base: Path, settings: Any) -> dict[str, Any]:
    from questionme.config.secrets import SecretStore
    from questionme.config.settings import DEFAULT_MODELS, PROVIDER_SECRET, ProviderKind

    out: dict[str, Any] = {}
    secrets = SecretStore()

    # -- the model, its server, its price and its key -------------------------------------
    model = settings.default_model
    if model is not None:
        from questionme.interfaces.cli.commands.setup import _price_known

        base_url = settings.provider_config(model.provider).base_url
        secret = PROVIDER_SECRET[model.provider]
        found = secrets.get(secret) if secret is not None else None
        out["model"] = {
            "provider": model.provider.value,
            "model": model.model,
            "base_url": None if base_url is None else str(base_url),
            "price_known": _price_known(settings, model.provider, model.model, base_url),
            "key": {
                "needed": secret is not None,
                "stored": found is not None,
                "source": None if found is None else found.source.value,
                "env_var": None if found is None else found.env_var,
                "in_keychain": secret is not None and secrets.in_keychain(secret),
            },
        }
    out["step_models"] = [
        {"purpose": purpose, "provider": choice.provider.value, "model": choice.model}
        for purpose, choice in sorted(settings.step_models.items())
    ]
    out["providers"] = [
        {
            "id": kind.value,
            "default_model": DEFAULT_MODELS.get(kind),
            "needs_key": PROVIDER_SECRET[kind] is not None,
            # Anthropic works with `ant auth login`, a local server with no key at all.
            "key_optional": kind in (ProviderKind.ANTHROPIC, ProviderKind.OPENAI_COMPATIBLE),
            "needs_base_url": kind is ProviderKind.OPENAI_COMPATIBLE,
        }
        for kind in ProviderKind
        if kind is not ProviderKind.MOCK
    ]

    # -- background work -----------------------------------------------------------------
    from questionme.schedule.install import installed, loaded

    out["scheduler"] = {"installed": installed() is not None, "loaded": loaded()}

    from questionme.onboarding import claude

    desktop_installed, in_desktop = claude.desktop_registration()
    cli = claude.find_claude_cli()
    in_code = claude.claude_code_registration(claude=cli)[0] if cli else False
    out["claude"] = {
        "code_installed": cli is not None,
        "code_registered": in_code,
        "desktop_installed": desktop_installed,
        "desktop_registered": in_desktop,
    }

    from questionme.onboarding import steps

    todo = steps.exams_to_take(settings, base)
    questions = sum(todo.values())
    out["exams"] = {
        "questions_to_take": questions,
        "packs_to_take": len(todo),
        "estimated_usd": _exam_estimate(settings, questions),
    }

    from questionme.onboarding import mingstreet as ms

    # Mingstreet is for the private add-on: the app shows it only when "offered" (connected
    # already, or the add-on is installed), so the public app never mentions it otherwise.
    cfg = ms.current(settings)
    out["mingstreet"] = {
        "offered": ms.offered(settings),
        "connected": cfg is not None,
        "signed_in": None if cfg is None else ms.signed_in(cfg),
    }
    return out
