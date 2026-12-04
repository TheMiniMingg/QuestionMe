"""``questionme doctor``: is everything that runs in the background actually working?

Each check reads stored state and files; nothing is changed. ``online=True`` also makes one
read from Mingstreet. A check that is not OK names the one command that fixes it.
"""

from __future__ import annotations

import plistlib
import re
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from questionme.i18n import N_, item_sep, labelled, list_sep, tr, trc

State = Literal["ok", "warn", "fail", "off"]

MARK: dict[State, str] = {"ok": "✓", "warn": "!", "fail": "✗", "off": "-"}


@dataclass(frozen=True)
class Check:
    name: str
    state: State
    detail: str
    fix: str | None = None

    def line(self) -> str:
        text = f"{MARK[self.state]} {labelled(trc('doctor', self.name), self.detail)}"
        return f"{text}\n    → {self.fix}" if self.fix else text


#: Check names, translated when shown (``Check.name`` stays English for scripts and tests).
NAMES = (
    N_("Version"),
    N_("Data folder"),
    N_("Model"),
    N_("Model key"),
    N_("Reviews"),
    N_("Exams"),
    N_("Thresholds"),
    N_("Packs"),
    N_("Mingstreet"),
    N_("Claude"),
    N_("Scheduler"),
    N_("Notifications"),
    N_("Waiting for you"),
    N_("Watching"),
    N_("Trade reading"),
    N_("Source policies"),
)


@dataclass
class Context:
    """What the checks share; tests replace the pieces."""

    base: Path | None = None
    settings: Any = None
    secrets: Any = None
    home: Path | None = None
    platform: str = field(default_factory=lambda: sys.platform)
    now: datetime | None = None
    online: bool = False
    claude_code: Callable[[], tuple[bool, list[str] | None]] | None = None
    claude_cli: Callable[[], str | None] | None = None
    """Finds the ``claude`` command (None when Claude Code is not installed)."""
    installed_from: Callable[[], str | None] | None = None
    """Where this copy was installed from (``v0.1.2``, ``main``...); see ``installed_from``."""
    latest_release: Callable[[], str | None] | None = None
    """The newest release's tag, read only with ``online``."""
    scheduler_loaded: Callable[[], bool | None] | None = None
    """Asks launchd or systemd whether the scheduler is loaded; None skips that question."""


def run_checks(ctx: Context | None = None) -> list[Check]:
    ctx = ctx or Context()
    out: list[Check] = []
    for check in (
        _version,
        _data_folder,
        _model,
        _model_key,
        _reviews,
        _exams,
        _thresholds,
        _source_policies,
        _packs,
        _mingstreet,
        _watching,
        _claude,
        _claude_hook,
        _scheduler,
        _notifications,
        _trades,
        _waiting,
    ):
        try:
            found = check(ctx)
        except Exception as exc:  # a broken check must not hide the others
            found = Check(
                check.__name__.strip("_"), "warn", tr("could not check: {error}", error=exc)
            )
        if found is not None:
            out.append(found)
    return out


def _version(ctx: Context) -> Check:
    from questionme import __version__
    from questionme.onboarding import install

    source = (ctx.installed_from or install.installed_from)()
    where = tr(" (installed from {source})", source=tr(source)) if source else ""
    detail = f"{__version__}{where}"
    if not ctx.online:
        return Check("Version", "ok", detail)
    newest = (ctx.latest_release or install.latest_release)()
    mine, theirs = install.release_number(source), install.release_number(newest)
    if mine is not None and theirs is not None and theirs > mine:
        return Check(
            "Version",
            "warn",
            tr("{version}; a newer release, {newest}, is out", version=detail, newest=newest),
            tr("run the one-line install again: {command}", command=install.INSTALL_COMMAND),
        )
    return Check("Version", "ok", detail)


def worst(checks: list[Check]) -> State:
    states = {c.state for c in checks}
    for state in ("fail", "warn"):
        if state in states:
            return state  # type: ignore[return-value]
    return "ok"


# --------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------


def _data_folder(ctx: Context) -> Check:
    from questionme.config.paths import UnsafeLocationError, data_dir

    try:
        folder = ctx.base or data_dir()
    except UnsafeLocationError as exc:
        return Check(
            "Data folder", "fail", str(exc), tr("set QUESTIONME_DATA_DIR outside any repo")
        )
    ctx.base = folder
    return Check("Data folder", "ok", tr("{folder} (outside every git repository)", folder=folder))


def _settings(ctx: Context) -> Any:
    if ctx.settings is None:
        from questionme.config.settings import load_settings

        ctx.settings = load_settings(ctx.base)
    return ctx.settings


def _secrets(ctx: Context) -> Any:
    if ctx.secrets is None:
        from questionme.config.secrets import SecretStore

        ctx.secrets = SecretStore()
    return ctx.secrets


def _model(ctx: Context) -> Check:
    from questionme.config.settings import ProviderKind, SettingsError

    try:
        settings = _settings(ctx)
    except SettingsError as exc:
        return Check("Model", "fail", str(exc), "questionme setup")
    choice = settings.default_model
    if choice is None:
        return Check("Model", "fail", tr("no model chosen yet"), "questionme setup")
    if choice.provider is ProviderKind.MOCK:
        return Check(
            "Model",
            "warn",
            tr("mock (for tests and demos: it asks nothing useful)"),
            "questionme setup --provider anthropic",
        )
    detail = f"{choice.provider.value} / {choice.model}"
    others = _step_models(settings)
    if others:
        detail += tr(
            "; review steps with their own model: {steps}",
            steps=item_sep().join(
                tr(
                    "{steps} on {model}",
                    steps=list_sep().join(steps),
                    model=f"{c.provider.value} / {c.model}",
                )
                for c, steps in others
            ),
        )
    return Check("Model", "ok", detail)


def _step_models(settings: Any) -> list[tuple[Any, list[str]]]:
    """Each model review steps use other than the default, with those steps."""
    from questionme.config.settings import REVIEW_STEPS

    out: dict[tuple[str, str], tuple[Any, list[str]]] = {}
    for step in REVIEW_STEPS:
        c = settings.review_model_for(step)
        if c != settings.default_model:
            out.setdefault((c.provider.value, c.model), (c, []))[1].append(step)
    return list(out.values())


def _model_key(ctx: Context) -> Check | None:
    """The key of the default model's provider, and of each other provider a review step
    uses (one line, naming each provider when there are several)."""
    settings = _settings(ctx)
    choice = settings.default_model
    if choice is None:
        return None
    found: list[tuple[str, Check]] = []
    seen = set()
    for provider, step in [
        (choice.provider, None),
        *((c.provider, (steps[0], c.model)) for c, steps in _step_models(settings)),
    ]:
        if provider in seen:
            continue
        seen.add(provider)
        check = _key_check(ctx, provider, step)
        if check is not None:
            found.append((provider.value, check))
    if len(found) <= 1:
        return found[0][1] if found else None
    rank = {"fail": 0, "warn": 1, "ok": 2}
    worst = min((c for _, c in found), key=lambda c: rank[c.state])
    detail = item_sep().join(labelled(provider, c.detail) for provider, c in found)
    return Check("Model key", worst.state, detail, worst.fix)


def _key_check(ctx: Context, provider: Any, step: tuple[str, str] | None) -> Check | None:
    """One provider's key. ``step`` (a review step and its model) is set when the provider
    is not the default model's, so the fix stores the key for that step's model."""
    from questionme.config.secrets import SecretSource
    from questionme.config.settings import PROVIDER_SECRET

    name = PROVIDER_SECRET.get(provider)
    if name is None:
        return None
    command = (
        "questionme setup"
        if step is None
        else f"questionme models set {step[0]} {provider.value} {step[1]}"
    )
    found = _secrets(ctx).get(name)
    if found is None:
        if provider.value == "openai_compatible":
            host = _hosted(_settings(ctx).provider_config(provider).base_url)
            if host:
                return Check(
                    "Model key",
                    "fail",
                    tr(
                        "none stored, and {host} is not on this computer, so it most likely "
                        "needs one",
                        host=host,
                    ),
                    f"{command} --replace-key",
                )
            return Check(
                "Model key",
                "ok",
                tr("none stored (a server on this computer usually needs none)"),
            )
        optional = provider.value == "anthropic"
        return Check(
            "Model key",
            "warn" if optional else "fail",
            tr("none stored")
            + (tr(" (fine if you signed in with `ant auth login`)") if optional else ""),
            None if optional else f"{command} --replace-key",
        )
    if found.source is SecretSource.ENV and _secrets(ctx).in_keychain(name):
        return Check(
            "Model key",
            "ok",
            tr(
                "in the system keychain (your {where} is used first where it is set)",
                where=found.where,
            ),
        )
    if found.source is SecretSource.ENV:
        return Check(
            "Model key",
            "warn",
            tr(
                "only in {where}: background reviews and Claude's apps start without "
                "your shell's environment, so they cannot see it",
                where=found.where,
            ),
            f'echo "${found.env_var}" | {command} --key-stdin',
        )
    return Check("Model key", "ok", tr("in the system keychain"))


def _first_sentence(text: str) -> str:
    """The first sentence of a message, in English (". ") or Chinese ("。")."""
    match = re.match(r"(.+?(?:\.(?= )|。))", text, re.DOTALL)
    if match:
        return match.group(1)
    return text if text.endswith((".", "。")) else text + "."


def _hosted(base_url: object) -> str | None:
    """The host of an OpenAI-compatible server that is not on this computer or its local
    network, or None for a local one (Ollama, LM Studio, a server on the LAN)."""
    import ipaddress
    from urllib.parse import urlsplit

    host = urlsplit(str(base_url or "")).hostname
    if not host or host == "localhost" or host.endswith((".local", ".lan", ".internal")):
        return None
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host
    return None if ip.is_loopback or ip.is_private or ip.is_link_local else host


def _reviews(ctx: Context) -> Check:
    from questionme.review.service import EngineUnavailableError, get_engine_factory

    try:
        get_engine_factory()
    except EngineUnavailableError as exc:
        return Check("Reviews", "fail", _first_sentence(str(exc)), "questionme setup")
    return Check("Reviews", "ok", tr("can run"))


def _exams(ctx: Context) -> Check | None:
    from questionme.exams.published import exam_rows
    from questionme.exams.standing import builtin_exams, on_for_all
    from questionme.review.loop import is_version_of
    from questionme.store import Store

    settings = _settings(ctx)
    if settings.default_model is None:
        return None
    try:
        choices = settings.review_models()
    except Exception:
        return None
    models = [(c.provider.value, c.model) for c in choices]
    one = len(models) == 1
    with Store.open(ctx.base) as store:
        mine = [
            r
            for provider, model in models
            for r in exam_rows(store, provider, None)  # your own runs: what "took" means
            if is_version_of(r.model, model)
        ]
        exams = builtin_exams()
        passed = on_for_all(store, models, exams, settings)
    if not passed and mine:
        count = len({r.domain for r in mine})
        return Check(
            "Exams",
            "warn",
            tr(
                "your model took {count} exam(s) so far and passed none (or took them on an "
                "earlier version of the exam), so reviews skip every domain; `questionme exams` "
                "shows the scores, and the end of `questionme exams run` says when the answers "
                "could not be read",
                count=count,
            )
            if one
            else tr(
                "the {models} models your reviews use took {count} exam(s) so far, and no "
                "domain is on for all of them (or they took them on an earlier version of the "
                "exam), so reviews skip every domain; `questionme exams` shows each model's "
                "scores",
                models=len(models),
                count=count,
            ),
            tr("questionme exams run (fresh questions), or a stronger model: questionme setup"),
        )
    if not passed:
        return Check(
            "Exams",
            "warn",
            tr(
                "your model has passed no domain's exam yet, and reviews skip every domain "
                "until it does (the coverage line lists what was skipped)"
            )
            if one
            else tr(
                "no domain's exam is passed by all {models} models your reviews use yet, and "
                "reviews skip every domain until one is (the coverage line lists what was "
                "skipped)",
                models=len(models),
            ),
            "questionme exams run",
        )
    examined = _exam_domains()
    if examined and not examined <= passed:
        return Check(
            "Exams",
            "ok",
            tr(
                "{passed} of {total} domains switched on; reviews skip the rest "
                "(`questionme exams` shows each; `questionme exams run` takes the ones "
                "not passed)",
                passed=len(passed & examined),
                total=len(examined),
            )
            if one
            else tr(
                "{passed} of {total} domains switched on for all {models} models your reviews "
                "use; reviews skip the rest (`questionme exams` shows each; `questionme exams "
                "run` takes the ones not passed)",
                passed=len(passed & examined),
                total=len(examined),
                models=len(models),
            ),
        )
    return Check(
        "Exams",
        "ok",
        tr("{count} domain(s) switched on (`questionme exams`)", count=len(passed)),
    )


def _thresholds(ctx: Context) -> Check:
    from questionme.packs.configured import load_installed
    from questionme.packs.thresholds import override_problems

    mine = _settings(ctx).thresholds
    if not mine:
        return Check(
            "Thresholds", "ok", tr("all at the pack defaults (`questionme thresholds list`)")
        )
    count = sum(len(v) for v in mine.values())
    problems = override_problems(load_installed(_settings(ctx)), mine)
    if problems:
        first = problems[0].split(":")[0].split()
        return Check(
            "Thresholds",
            "warn",
            tr(
                "{bad} of your {count} threshold setting(s) match no check, so reviews skip "
                "them: {problems}",
                bad=len(problems),
                count=count,
                problems=item_sep().join(problems),
            ),
            f"questionme thresholds reset {' '.join(first)}"
            if len(problems) == 1
            else "questionme thresholds list --changed",
        )
    return Check(
        "Thresholds",
        "ok",
        tr(
            "{count} changed from the pack defaults (`questionme thresholds list --changed`)",
            count=count,
        ),
    )


def _source_policies(ctx: Context) -> Check | None:
    """Shown only when there are policies: a key that names no source protects nothing."""
    settings = _settings(ctx)
    if not settings.source_policies:
        return None
    unmatched = settings.unmatched_source_policies()
    if unmatched:
        return Check(
            "Source policies",
            "warn",
            tr(
                "source_policies has keys that name no source QuestionMe reads here, so they "
                "keep nothing from the model: {names}",
                names=list_sep().join(unmatched),
            ),
            tr(
                "Fix the names in settings.json: a source is file:, git:, github:, https:, "
                "mcp:<server> (one you set up) or a free-data source such as fred"
            ),
        )
    return Check(
        "Source policies",
        "ok",
        list_sep().join(
            f"{key} {policy.value}" for key, policy in sorted(settings.source_policies.items())
        ),
    )


def _packs(ctx: Context) -> Check | None:
    """Your own pack folders and the packs and checks you turned off (nothing to say when
    every review uses the built-in packs as they ship)."""
    from questionme.packs.configured import inspect_installed, turned_off

    mine = _settings(ctx).packs
    if not mine.dirs and not mine.off:
        return None
    found = inspect_installed(mine.dirs)
    on, unknown = turned_off(found.packs, mine.off)
    if found.problems:
        return Check(
            "Packs",
            "warn",
            tr(
                "{count} of your packs or pack folders could not be used, so reviews leave "
                "them out: {problems}",
                count=len(found.problems),
                problems=item_sep().join(f"{f}: {why}" for f, why in found.problems),
            ),
            "questionme packs list",
        )
    if unknown:
        return Check(
            "Packs",
            "warn",
            tr(
                "you turned off {names}, but no installed pack or check has that name",
                names=list_sep().join(unknown),
            ),
            f"questionme packs on {' '.join(unknown)}",
        )
    total = {p.id: len(p.checks()) for p in found.packs}
    checks_off = sum(total[p.id] - len(p.checks()) for p in on)
    return Check(
        "Packs",
        "ok",
        tr(
            "{on} of {count} packs on, {own} of your own, {checks} check(s) off "
            "(`questionme packs list`)",
            on=len(on),
            count=len(found.packs),
            own=len(found.own),
            checks=checks_off,
        ),
    )


def _exam_domains() -> set[Any]:
    """The domains that have an exam (an empty set if the packs cannot be read)."""
    from questionme.exams.framework import PackExam
    from questionme.packs.loader import load_packs

    try:
        return {p.domain for p in load_packs() if isinstance(p.exam(), PackExam)}
    except Exception:
        return set()


def _mingstreet(ctx: Context) -> Check | None:
    """Shown only when Mingstreet is connected or its add-on is installed: it is one
    person's site, so nobody else is told it is off."""
    import asyncio

    from questionme.onboarding import mingstreet

    settings = _settings(ctx)
    if not mingstreet.offered(settings):
        return None
    if not mingstreet.supported(settings):
        return Check(
            "Mingstreet",
            "off",
            tr(
                "this version cannot keep connectors in settings yet; scheduled sweeps and "
                "Top Picks follow-ups are off"
            ),
        )
    cfg = mingstreet.current(settings)
    if cfg is None:
        return Check(
            "Mingstreet",
            "off",
            tr("not connected: scheduled sweeps and Top Picks follow-ups are off"),
            tr("questionme setup --mingstreet-url <its MCP address>"),
        )
    host = cfg.url or cfg.command or "?"
    if not mingstreet.signed_in(cfg):
        return Check(
            "Mingstreet", "fail", tr("{host}: not signed in", host=host), "questionme setup"
        )
    if not ctx.online:
        return Check(
            "Mingstreet",
            "ok",
            tr("{host}, signed in (`questionme doctor --online` reads)", host=host),
        )
    try:
        status = asyncio.run(mingstreet.check(cfg))
    except Exception as exc:
        return Check("Mingstreet", "fail", f"{host}: {exc}", "questionme setup")
    return Check("Mingstreet", "ok", f"{host}: {status}")


def _watching(ctx: Context) -> Check:
    """What QuestionMe reviews without being asked. Pointed at nothing, it reviews nothing
    on its own, and until now nothing said so."""
    from questionme.onboarding import mingstreet
    from questionme.schedule.watch import watched
    from questionme.store import Store

    settings = _settings(ctx)
    parts: list[str] = []
    if mingstreet.supported(settings) and mingstreet.current(settings) is not None:
        parts.append(tr("Mingstreet (sweeps and Top Picks follow-ups)"))
    with Store.open(ctx.base) as store:
        names = [t.short_name for t, _ in watched(store)]
    if names:
        shown = list_sep().join(names[:3])
        if len(names) > 3:
            shown = tr("{items} and {count} more", items=shown, count=len(names) - 3)
        parts.append(tr("{count} watched: {names}", count=len(names), names=shown))
    if not parts:
        return Check(
            "Watching",
            "off",
            tr("nothing, so it reviews only what you ask it to"),
            tr("questionme watch <folder, repo or URL> (or connect Mingstreet: questionme setup)")
            if mingstreet.offered(settings)
            else tr("questionme watch <folder, repo or URL>"),
        )
    return Check("Watching", "ok", item_sep().join(parts))


def _claude_hook(ctx: Context) -> Check | None:
    """The optional Claude Code hook: shown only when it is on, or left behind."""
    from questionme.onboarding import claude_hook

    path = claude_hook.claude_settings_path(ctx.home)
    command = claude_hook.installed_command(path)
    if not _settings(ctx).claude_hook.enabled:
        if command is None:
            return None
        return Check(
            "Claude Code hook",
            "ok",
            tr("off (still in {path}, and quiet)", path=path),
            "questionme hook off",
        )
    if command is None:
        return Check(
            "Claude Code hook",
            "warn",
            tr("on, but missing from {path}, so Claude never runs it", path=path),
            "questionme hook on",
        )
    if command != claude_hook.hook_command():
        return Check(
            "Claude Code hook",
            "warn",
            tr("on, but it starts a different QuestionMe install"),
            "questionme hook on",
        )
    return Check("Claude Code hook", "ok", tr("on (`questionme hook status`)"))


def _claude(ctx: Context) -> Check:
    from questionme.onboarding import claude

    code = ctx.claude_code or (lambda: claude.claude_code_registration())
    in_code, argv = code()
    desktop_installed, in_desktop = claude.desktop_registration(
        claude.desktop_config_path(ctx.home, ctx.platform)
    )
    want = claude.server_argv()
    where: list[str] = []
    stale: list[str] = []
    if in_code:
        (where if argv in (None, want) else stale).append(N_("Claude Code"))
    if in_desktop:
        where.append(N_("the Claude desktop app"))
    elif desktop_installed and claude.desktop_mentions(
        claude.desktop_config_path(ctx.home, ctx.platform)
    ):
        stale.append(N_("the Claude desktop app"))
    if stale:
        return Check(
            "Claude",
            "warn",
            tr(
                "{apps} start(s) a different QuestionMe install",
                apps=tr(" and ").join(tr(x) for x in stale),
            ),
            "questionme setup",
        )
    if where:
        return Check(
            "Claude", "ok", tr("added to {apps}", apps=tr(" and ").join(tr(x) for x in where))
        )
    find_cli = ctx.claude_cli or (lambda: claude.find_claude_cli(ctx.home))
    if not desktop_installed and find_cli() is None:
        # Setup cannot add it to an app that is not there, so "run setup" would go round.
        return Check(
            "Claude",
            "off",
            tr(
                "neither Claude Code nor the Claude desktop app is installed here, so use "
                "QuestionMe from the command line or its web page (`questionme open`)"
            ),
            tr(
                "to use it from Claude: install Claude Code or the Claude desktop app, then run "
                "`questionme setup`"
            ),
        )
    return Check(
        "Claude",
        "warn",
        tr("QuestionMe is not added to Claude, so you cannot ask for reviews or answer there"),
        "questionme setup",
    )


def _scheduler(ctx: Context) -> Check:
    from questionme.schedule.jobs import unknown_job_names
    from questionme.schedule.settings import load_schedule_settings

    found = _scheduler_state(ctx)
    unknown = unknown_job_names(load_schedule_settings(ctx.base))
    if unknown is None:
        return found
    return Check(
        found.name,
        "fail" if found.state == "fail" else "warn",
        f"{found.detail}{item_sep()}{unknown}",
        found.fix or "questionme schedule jobs",
    )


def _scheduler_state(ctx: Context) -> Check:
    from questionme.schedule.health import SCHEDULER_STATE, TICK_LATE, _ago
    from questionme.schedule.install import installed, launchd_path
    from questionme.schedule.jobs import state_get
    from questionme.schedule.pause import paused_now
    from questionme.schemas import utcnow
    from questionme.store import Store

    path = installed(home=ctx.home, platform=ctx.platform)
    if path is None:
        return Check(
            "Scheduler",
            "warn",
            tr("not installed: no morning digest, no follow-ups"),
            tr("questionme setup (or `questionme schedule install`)"),
        )
    if ctx.platform == "darwin":
        try:
            plist = plistlib.loads(launchd_path(ctx.home).read_bytes())
            python = Path(plist["ProgramArguments"][0])
        except (OSError, ValueError, KeyError, IndexError):
            python = None
        if python is not None and not python.exists():
            return Check(
                "Scheduler",
                "fail",
                tr("installed, but it runs {python}, which no longer exists", python=python),
                "questionme schedule install",
            )
    now = ctx.now or utcnow()
    with Store.open(ctx.base) as store:
        last = state_get(store, SCHEDULER_STATE, "last_tick")
    recent = last and now - datetime.fromisoformat(last) <= TICK_LATE
    if not recent and ctx.scheduler_loaded is not None and ctx.scheduler_loaded() is False:
        agent = "launchd" if ctx.platform == "darwin" else "systemd"
        return Check(
            "Scheduler",
            "warn",
            tr("installed, but {agent} has not loaded it, so it does not run", agent=agent),
            tr("questionme schedule install (it shows why it could not load)"),
        )
    if not last:
        try:
            age = now - datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        except OSError:
            age = None
        if age is not None and age > TICK_LATE:
            # Installed a while ago and never ran: the agent did not load (a failed
            # `launchctl bootstrap`, or no systemd user session).
            return Check(
                "Scheduler",
                "warn",
                tr(
                    "installed {ago} but has never run, so it is probably not loaded",
                    ago=_ago(age),
                ),
                "questionme schedule install",
            )
        return Check(
            "Scheduler", "warn", tr("installed, has not run yet (it runs every 5 minutes)")
        )
    when = datetime.fromisoformat(last)
    if now - when > TICK_LATE:
        return Check(
            "Scheduler",
            "warn",
            tr("installed, last ran {ago} (asleep, or not loaded)", ago=_ago(now - when)),
            "questionme schedule install",
        )
    with Store.open(ctx.base) as store:
        held = paused_now(store, now)
    if held is not None:
        # Asked for, so not a problem: said so that a quiet week is not a mystery.
        return Check(
            "Scheduler",
            "off",
            tr("{pause}: no job runs and no scheduled review starts", pause=held.line()),
            "questionme resume",
        )
    return Check("Scheduler", "ok", tr("running, last ran {ago}", ago=_ago(now - when)))


def _notifications(ctx: Context) -> Check:
    from questionme.schedule.settings import load_schedule_settings

    settings = load_schedule_settings(ctx.base)
    n = settings.notifications
    if not n.desktop:
        return Check("Notifications", "off", tr("desktop notifications are off (files only)"))
    quiet = (
        tr(", quiet {start} to {end}", start=n.quiet_start, end=n.quiet_end)
        if n.quiet_start and n.quiet_end
        else ""
    )
    if ctx.platform == "darwin" and shutil.which("terminal-notifier") is None:
        return Check(
            "Notifications",
            "warn",
            tr("on{quiet}; clicking one opens nothing", quiet=quiet),
            tr("brew install terminal-notifier (a click then opens your questions)"),
        )
    return Check(
        "Notifications",
        "ok",
        tr("on{quiet}; only critical items and follow-ups pop up", quiet=quiet),
    )


def _trades(ctx: Context) -> Check:
    """Whether QuestionMe reads the user's trades (off unless they turned it on)."""
    trade = _settings(ctx).trade_settings()
    if not trade.enabled:
        from questionme.brokers.store import TradeStore

        count = TradeStore.open(ctx.base).counts().fills
        return Check(
            "Trade reading",
            "off",
            tr(
                "off: no trades are read; {count} trade(s) read earlier are still stored",
                count=count,
            )
            if count
            else tr("off: no trades are read"),
            "questionme trades forget" if count else None,
        )
    active = trade.active_sources()
    if not active:
        return Check("Trade reading", "warn", tr("on, but every source is turned off"),
                     "questionme trades status")  # fmt: skip
    names = list_sep().join(f"{s.name} ({s.kind})" for s in active)
    plans = list_sep().join(p.name for p in trade.active_plans()) or tr("none")
    if any(p.kind != "file" for p in trade.active_plans()):
        from questionme.brokers.plans import plugin_factories

        installed = plugin_factories()
        missing = [
            f"{p.name} ({p.kind})"
            for p in trade.active_plans()
            if p.kind != "file" and p.kind not in installed
        ]
        if missing:
            return Check(
                "Trade reading",
                "warn",
                tr(
                    "on for {names}; plan source {missing} is not installed in QuestionMe's "
                    "environment, so its plans are not compared (an update made without the "
                    "one-line install removes added packages)",
                    names=names,
                    missing=list_sep().join(missing),
                ),
                tr("install the package that provides it (docs/brokers.md, Plan sources)"),
            )
    return Check(
        "Trade reading",
        "ok",
        tr(
            "on for {names}; plan sources: {plans}. Read-only; turn off with "
            "`questionme trades disable`",
            names=names,
            plans=plans,
        ),
    )


def _waiting(ctx: Context) -> Check:
    from questionme.review.service import pending_proposals
    from questionme.schemas import QuestionStatus
    from questionme.store import Store

    with Store.open(ctx.base) as store:
        open_q = store.questions.count(status=QuestionStatus.OPEN.value)
        proposals = len(pending_proposals(store))
    if not open_q and not proposals:
        return Check("Waiting for you", "ok", tr("nothing"))
    parts = [tr("{count} open question(s)", count=open_q)]
    if proposals:
        parts.append(tr("{count} answer(s) Claude proposed for you to confirm", count=proposals))
    return Check("Waiting for you", "ok", list_sep().join(parts), "questionme open")
