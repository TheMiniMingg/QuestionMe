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

import contextlib
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any

import typer

from questionme.interfaces.cli.commands import json_in_english

#: Raised when a field changes meaning or goes away (the app checks it; adding fields is fine).
SCHEMA = 1

#: A review still marked running after this long is taken for one that died, not one at work.
RUNNING_AT_MOST = timedelta(hours=3)
#: Targets the app lists: every watched one, then the most recently reviewed others.
MAX_TARGETS = 40
#: The scheduler ticks every 5 minutes; past this it counts as stopped (as in the health line).
TICK_LATE = timedelta(minutes=20)


def register(app: typer.Typer) -> None:
    app.command("app-state", hidden=True)(app_state)
    app.command("app-sign-in", hidden=True)(app_sign_in)
    app.command("app-allow", hidden=True)(app_allow)
    app.command("app-help", hidden=True)(app_help)
    app.command("allow")(allow_cmd)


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


def app_help() -> None:
    """The help sections installed add-ons add, in each language, as JSON: the Mac app's
    Help shows them after its own manual (which it carries itself)."""
    from questionme import help as manual

    json_in_english(True)
    addons = {lang: manual.addon_markdown(lang) for lang in manual.FILES}
    print(json.dumps({"schema": 1, "addons": addons}, ensure_ascii=False))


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


class AllowError(ValueError):
    """Why QuestionMe can't be allowed to read something (in English: the app shows it)."""


def allow_target(target: str) -> dict[str, Any]:
    """Lets QuestionMe read ``target`` (a folder, owner/repo, or web address) by adding it to
    the right ``settings.connectors`` list. Returns the locator reviews use, the setting, the
    value added and whether it was new. A folder must exist; a web address must name a site
    (a dotted host or localhost), so ``owner/repo`` typed as a web address is refused."""
    from pathlib import Path as _Path
    from urllib.parse import urlsplit

    from questionme.config.settings import Settings, SettingsError, load_settings, save_settings
    from questionme.interfaces.cli.commands.review import allowlist_entry
    from questionme.review.service import normalize_locator

    locator = normalize_locator(target)
    entry = allowlist_entry(locator)
    if entry is None:
        raise AllowError("QuestionMe cannot read this kind", locator)
    field, value = entry
    if field == "files_roots" and not _Path(value).exists():
        raise AllowError(f"No such folder or file: {value}", locator)
    if field == "web_domains":
        host = urlsplit(locator).hostname or ""
        if "." not in host and host != "localhost":
            raise AllowError(f"Not a web address: {target}", locator)
    try:
        data = load_settings().model_dump(mode="json")
        connectors = dict(data.get("connectors") or {})
        values = [str(v) for v in connectors.get(field) or []]
        added = value not in values
        if added:
            values.append(value)
        connectors[field] = values
        data["connectors"] = connectors
        save_settings(Settings.model_validate(data))
    except (SettingsError, ValueError) as exc:
        raise AllowError(str(exc), locator) from exc
    return {"locator": locator, "setting": field, "value": value, "added": added}


def app_allow(
    target: Annotated[str, typer.Argument(help="A folder, owner/repo or web address.")],
) -> None:
    """Let QuestionMe read a folder, GitHub repository or website you picked in the app.

    Prints JSON: the locator reviews use and the setting it was added to. The app runs it
    after you choose a folder or type an address, which is your permission, as a typed
    `questionme review` is.
    """
    json_in_english(True)
    try:
        typer.echo(json.dumps(allow_target(target)))
    except AllowError as exc:
        message, locator = exc.args
        typer.echo(json.dumps({"locator": locator, "error": message}))
        raise typer.Exit(2) from exc


def allow_cmd(
    target: Annotated[
        str, typer.Argument(help="A folder or file, owner/repo, or a website address.")
    ],
) -> None:
    """Let QuestionMe read a folder, a GitHub repository or a website.

    Adds it to the right list under "connectors" in settings.json. QuestionMe only reads
    what is listed there, and never changes it. A website is allowed as a whole site.
    """
    import shlex

    from questionme.i18n import tr

    try:
        found = allow_target(target)
    except AllowError as exc:
        message, _ = exc.args
        typer.echo(tr("Not allowed: {why}", why=message), err=True)
        raise typer.Exit(2) from exc
    if found["added"]:
        typer.echo(
            tr(
                "QuestionMe may now read {value} (connectors > {setting}). "
                "Review it with: questionme review {locator}",
                value=found["value"],
                setting=found["setting"],
                # As typed (`file:` and `github:` locators work too, but read oddly).
                locator=shlex.quote(target),
            )
        )
    else:
        typer.echo(tr("QuestionMe may already read {value}.", value=found["value"]))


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
        from questionme.packs.configured import loaded_once

        with loaded_once():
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
        by_kind = _spend_by_kind(store, month_start(now))
        targets, running = _targets(store, now)
        background = _background(store, base, settings, now)
        problems = _problems(store, now)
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
            "by_kind": by_kind,
        },
        "background": background,
        "activity": {"reviews_running": running, **problems},
        "targets": targets,
        "display": _display(settings),
    }


def _exam_estimate(settings: Any, base: Path) -> str | None:
    """About what the exams still to take cost at each review model's prices, in dollars
    (None: nothing to take, or a price is not known). See :mod:`questionme.exams.cost`."""
    from questionme.onboarding import steps

    estimate = steps.exams_estimate(settings, base)
    return None if not estimate else f"{estimate:.2f}"


def _usd(micros: int) -> str:
    value = Decimal(micros) / Decimal(1_000_000)
    return f"{value:.4f}" if 0 < value < Decimal("0.01") else f"{value:.2f}"


def _spend_by_kind(store: Any, since: datetime) -> dict[str, Any]:
    """This month's spend split three ways: the exams, reviews (every step of every review,
    yours and scheduled ones) and the rest (setup's test call, a digest's summary...)."""
    rows = store.fetchall(
        "SELECT CASE WHEN purpose = 'exam' OR purpose LIKE 'exam:%' THEN 'exams' "
        "WHEN review_id IS NOT NULL THEN 'reviews' ELSE 'other' END AS kind, "
        "COUNT(*), COALESCE(SUM(cost_micros), 0) FROM cost_records WHERE created_at >= ? "
        "GROUP BY kind",
        (since.isoformat(timespec="microseconds"),),
    )
    out = {kind: {"usd": "0.00", "calls": 0} for kind in ("exams", "reviews", "other")}
    for kind, calls, micros in rows:
        out[str(kind)] = {"usd": _usd(int(micros)), "calls": int(calls)}
    return out


def _targets(store: Any, now: datetime) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """What QuestionMe looks at: every watched target, then the most recently reviewed
    others (``MAX_TARGETS`` in all), each with its last review; and the reviews at work now."""
    from questionme.schedule.watch import watch_settings
    from questionme.schemas import QuestionStatus, ReviewStatus

    running: list[dict[str, Any]] = []
    busy: set[str] = set()
    for review in store.reviews.find(status=ReviewStatus.RUNNING.value):
        started = review.started_at or review.created_at
        if now - started > RUNNING_AT_MOST:
            continue
        busy.add(review.target_id)
        target = store.targets.get(review.target_id)
        running.append(
            {
                "review_id": review.id,
                "target_id": review.target_id,
                "target": _short_name(target.name, target.locator) if target else review.target_id,
                "started": started.isoformat(),
            }
        )
    rows: list[tuple[Any, Any, Any]] = []
    for target in store.targets.find(order_by="created_at", descending=True, limit=500):
        last = store.reviews.find(
            target_id=target.id, order_by="created_at", descending=True, limit=1
        )
        watch = watch_settings(target)
        if watch is None and not last:
            continue  # created but never reviewed nor watched: nothing to show
        rows.append((target, watch, last[0] if last else None))
    rows.sort(
        key=lambda r: (
            r[1] is None,
            -(r[2].created_at.timestamp() if r[2] is not None else 0),
        )
    )
    out = []
    for target, watch, last in rows[:MAX_TARGETS]:
        out.append(
            {
                "id": target.id,
                "name": _short_name(target.name, target.locator),
                "kind": target.kind.value,
                "locator": target.locator,
                "watch": None
                if watch is None
                else {
                    "changes": watch.changes,
                    "weekly": watch.weekly,
                    "min_hours": watch.min_hours,
                },
                "open_questions": store.questions.count(
                    target_id=target.id, status=QuestionStatus.OPEN.value
                ),
                "running": target.id in busy,
                "last_review": None
                if last is None
                else {
                    "id": last.id,
                    "at": (last.finished_at or last.started_at or last.created_at).isoformat(),
                    "status": last.status.value,
                    "questions": len(last.question_ids),
                    # Problems its own tools confirmed (shown as findings, not questions):
                    # a row that said only "0 questions" hid them.
                    "problems": _problems_found(store, last.finding_ids),
                    # Why it failed, or what a finished one left undone ("Incomplete:
                    # ..."), so the app can say so on the row (the review's page has the
                    # whole text).
                    "error": _first_line(last.error, 300)
                    if last.status in (ReviewStatus.FAILED, ReviewStatus.DONE)
                    else None,
                },
            }
        )
    return out, running


def _problems_found(store: Any, finding_ids: list[str]) -> int:
    """How many of a review's findings are problems it confirmed (not "checked, fine",
    nor information only)."""
    from questionme.schemas import HypothesisStatus, Severity

    found = (store.findings.get(i) for i in finding_ids)
    return sum(
        1
        for f in found
        if f is not None
        and f.outcome is HypothesisStatus.SUPPORTED
        and f.severity is not Severity.INFO
    )


def _first_line(text: str | None, limit: int) -> str | None:
    """The first non-empty line of ``text``, cut to ``limit`` characters."""
    line = next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "")
    if not line:
        return None
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


def _short_name(name: str, locator: str) -> str:
    """A target's name as a list shows it: a folder by its last part and a GitHub repository
    as owner/repo, when the target is named by its locator (as `questionme review <path>`
    names it)."""
    if name != locator and not name.startswith(("file:", "git:", "github:")):
        return name
    loc = locator.split("@")[0]
    if loc.startswith("github:"):
        return "/".join(loc.removeprefix("github:").split("/")[:2])
    if loc.startswith(("file:", "git:")):
        tail = loc.split(":", 1)[1].rstrip("/")
        return Path(tail).name or tail
    return name


def _problems(store: Any, now: datetime) -> dict[str, Any]:
    """What went wrong in the last 24 hours and is still wrong, counted (the doctor and the
    digest say what). A failed or missed run of a job that has run well since, and a failed
    review of something reviewed well since, no longer count: one passing network error
    would otherwise keep the app's light red for a day."""
    from questionme.schemas import JobRunStatus, ReviewStatus

    since = (now - timedelta(days=1)).isoformat(timespec="microseconds")
    counts = {"failed_runs": 0, "missed_runs": 0}
    good = (JobRunStatus.DONE.value, JobRunStatus.SKIPPED.value)
    for status, key in ((JobRunStatus.FAILED, "failed_runs"), (JobRunStatus.MISSED, "missed_runs")):
        row = store.fetchone(
            "SELECT COUNT(*) FROM job_runs AS bad WHERE bad.status = ? AND bad.slot >= ? "
            "AND NOT EXISTS (SELECT 1 FROM job_runs AS later WHERE later.job = bad.job "
            "AND later.slot > bad.slot AND later.status IN (?, ?))",
            (status.value, since, *good),
        )
        counts[key] = int(row[0]) if row else 0
    failed_reviews = 0
    recent = list(store.reviews.find(order_by="created_at", descending=True, limit=200))
    for review in recent:
        if review.status != ReviewStatus.FAILED.value:
            continue
        if (review.finished_at or review.created_at) < now - timedelta(days=1):
            continue
        when = review.finished_at or review.created_at
        fixed = any(
            later.status == ReviewStatus.DONE.value
            and later.target_id == review.target_id
            and (later.finished_at or later.created_at) > when
            for later in recent
        )
        if not fixed:
            failed_reviews += 1
    queued = store.reviews.count(status=ReviewStatus.QUEUED.value)
    return {**counts, "failed_reviews": failed_reviews, "reviews_queued": queued}


def background_facts(base: Path | None, settings: Any) -> dict[str, Any]:
    """:func:`_background` with its own store (for the web page's empty state)."""
    from questionme.config.paths import data_dir
    from questionme.schemas import utcnow
    from questionme.store import Store

    folder = base if base is not None else data_dir()
    with Store.open(folder) as store:
        return _background(store, folder, settings, utcnow())


def _background(store: Any, base: Path, settings: Any, now: datetime) -> dict[str, Any]:
    """Whether the scheduler is installed and ticking, and what it runs next."""
    from questionme.schedule.calendar import MarketCalendar
    from questionme.schedule.health import SCHEDULER_STATE
    from questionme.schedule.install import installed
    from questionme.schedule.jobs import all_jobs, for_this_install, state_get
    from questionme.schedule.settings import ScheduleSettingsError, load_schedule_settings

    last = state_get(store, SCHEDULER_STATE, "last_tick")
    last_tick = datetime.fromisoformat(last) if last else None
    jobs: list[dict[str, Any]] = []
    try:
        schedule = load_schedule_settings(base)
    except ScheduleSettingsError:
        schedule = None
    if schedule is not None:
        calendar = MarketCalendar(schedule.extra_closures)
        for job in for_this_install(all_jobs(), base):
            if not job.enabled(schedule):
                continue
            nxt = next(
                iter(job.cadence_for(schedule).slots(now, now + timedelta(days=40), calendar)),
                None,
            )
            jobs.append(
                {
                    "name": job.name,
                    "next": None if nxt is None else nxt.isoformat(),
                    "active": _job_active(job, settings),
                }
            )
    upcoming = sorted(j["next"] for j in jobs if j["active"] and j["next"])
    plist = installed()
    installed_at = None
    if plist is not None:
        with contextlib.suppress(OSError):
            mtime = datetime.fromtimestamp(plist.stat().st_mtime, tz=UTC)
            installed_at = mtime.replace(microsecond=0).isoformat()
    return {
        "installed": plist is not None,
        # When background work was turned on: with no check since, the light says it is
        # starting for a while, then that it has stopped.
        "installed_at": installed_at,
        "last_tick": None if last_tick is None else last_tick.isoformat(),
        "late": last_tick is None or now - last_tick > TICK_LATE,
        "next": upcoming[0] if upcoming else None,
        "jobs": jobs,
    }


def _job_active(job: Any, settings: Any) -> bool:
    """Whether a run of ``job`` would do anything: the source it reads is connected, and
    the trade check has trade reading on."""
    if job.needs_source == "mcp:mingstreet":
        from questionme.onboarding import mingstreet as ms

        return ms.current(settings) is not None
    if job.name == "trade_check":
        try:
            return bool(settings.trade_settings().active_sources())
        except Exception:
            return False
    return True


def _display(settings: Any) -> dict[str, Any]:
    """The display settings by their ``questionme settings set`` names."""
    from questionme.config.display import SETTING_KEYS

    d = settings.display.model_dump(mode="json")
    return {name: d.get(field) for name, field in SETTING_KEYS.items()}


def _model_exam_usd(settings: Any, provider: str, model: str, questions: int) -> str | None:
    """About what ``questions`` exam questions cost on ``model`` (None: none to take, or its
    price is not known), the same way as every exam estimate (:mod:`questionme.exams.cost`)."""
    from questionme.config.settings import ModelChoice, ProviderKind
    from questionme.exams.cost import exam_estimate

    if not questions:
        return None
    try:
        choice = ModelChoice(provider=ProviderKind(provider), model=model)
    except ValueError:
        return None
    estimate = exam_estimate(settings, [(choice, questions)])
    return None if estimate is None else f"{estimate:.2f}"


def _topics_on(base: Path, settings: Any) -> tuple[int | None, int]:
    """(topics a review may question now, topics with an exam) for the review models, the
    settings' own scope applied; ``None`` for the first when no real model is set (the mock
    takes no exams)."""
    from questionme.review.preview import topics_standing
    from questionme.store import Store

    try:
        if not any(c.provider.value != "mock" for c in settings.review_models()):
            return None, 0
        with Store.open(base) as store:
            on, waiting = topics_standing(store, settings)
    except Exception:
        return None, 0
    return len(on), len(on) + len(waiting)


def _exam_todo(base: Path, settings: Any, provider: str, models: list[str]) -> dict[str, int]:
    """For each of ``models`` (of ``provider``): exam questions it still has to answer before
    every topic is on (published runs count, as everywhere)."""
    from questionme.exams.framework import PackExam
    from questionme.exams.published import exam_rows
    from questionme.exams.standing import current_exams, standings
    from questionme.packs.configured import exam_packs, load_installed
    from questionme.store import Store

    packs = [p for p in exam_packs(load_installed(settings)) if isinstance(p.exam(), PackExam)]
    exams = current_exams(packs)
    with Store.open(base) as store:
        rows = exam_rows(store, provider, settings)
    out: dict[str, int] = {}
    for model in models:
        on = {d for d, st in standings(rows, model, exams).items() if st.passed}
        out[model] = sum(exams[p.domain].items_per_run for p in packs if p.domain not in on)
    return out


def _known_models(base: Path, settings: Any) -> dict:
    """provider -> the models QuestionMe has prices for, newest first, each with its price
    (dollars per million tokens), the exam questions it still has to take and about what
    they cost: what the app's model list shows."""
    from questionme.models.pricing import KNOWN_PRICES

    out: dict[str, list[dict[str, Any]]] = {}
    for provider, models in KNOWN_PRICES.items():
        names = list(models)
        try:
            todo = _exam_todo(base, settings, provider, names)
        except Exception:
            todo = {}
        rows = []
        for name in names:
            rate = models[name].base
            questions = todo.get(name)
            rows.append(
                {
                    "id": name,
                    "price_in": f"{rate.input_per_mtok:g}",
                    "price_out": f"{rate.output_per_mtok:g}",
                    "exam_questions": questions,
                    "exam_usd": _model_exam_usd(settings, provider, name, questions or 0),
                }
            )
        out[provider] = rows
    return out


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
    on, total = _topics_on(base, settings)
    out["exams"] = {
        "questions_to_take": questions,
        "packs_to_take": len(todo),
        "estimated_usd": _exam_estimate(settings, base) if questions else None,
        # How many topics a review may question now (every review model passed the exam):
        # with none on, a review can only ask about missing context, so the app warns
        # before one is started.
        "topics_on": on,
        "topics_total": total,
    }
    out["known_models"] = _known_models(base, settings)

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
