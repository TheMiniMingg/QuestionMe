"""Every setting, for the Mac app's one Settings page.

``questionme app-settings`` lists the settings the app has no section of its own for
(notifications, the morning digest, scheduled work, reviews, topics and checks,
thresholds, what QuestionMe may read, backups, the Claude Code hook, trade reading...),
grouped, with each value, what it takes, and a label and help line in the user's language.
``questionme app-set KEY VALUE`` changes one, through the same models and checks as the
settings files, and prints JSON. The app's own sections cover the rest: model and key
(``setup``), spend limits (``caps``), background work (``schedule install``), pause, the
look of the page (``settings``) and Mingstreet.

``tests/interfaces/cli/test_app_settings.py`` walks every field of ``settings.json`` and
``schedule.json`` and fails when one is in neither the catalog nor an app section, so a
new setting cannot be left out of the app.

Both commands are hidden from ``--help`` (they are for the app) but safe to run. Values in
the JSON are stored values (English); labels and help follow the language setting, as the
page does. Groups and items that only matter with Mingstreet are left out unless it is
offered here.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

import typer

from questionme.i18n import N_, tr

#: Raised when the meaning of a field changes (the app checks it).
SCHEMA = 1

#: Kinds the app knows how to show. ``lines``: a list of text, one row each; ``paths``: the
#: same, with a folder picker; ``pairs``: ``NAME=value`` lines (a record field kept as a
#: dict); ``multi``: some of ``choices``; ``records``: a list of objects whose fields are
#: items; ``map``: names to values; ``thresholds``: the app's threshold table; ``secret``: a
#: key kept in the keychain (its value is whether one is stored, never the key itself).
KINDS = (
    "bool",
    "choice",
    "text",
    "int",
    "number",
    "time",
    "path",
    "lines",
    "paths",
    "pairs",
    "multi",
    "records",
    "map",
    "thresholds",
    "secret",
)

_HHMM = re.compile(r"^(\d{1,2})(?::(\d{2}))?$")

Choices = Callable[[], list[tuple[str, str]]]


@dataclass(frozen=True)
class Item:
    key: str
    where: str
    """``settings`` (settings.json), ``schedule`` (schedule.json) or ``special``."""
    path: tuple[str, ...]
    kind: str
    label: str
    help: str = ""
    choices: Choices | None = None
    lo: float | None = None
    hi: float | None = None
    unit: str = ""
    placeholder: str = ""
    optional: bool = False
    """An empty value means "none" (no quiet hours, no copy folder...)."""
    fields: tuple[Item, ...] = ()
    """``records``: the fields of one record (their ``path`` is the field name)."""
    map_keys: Choices | None = None
    map_values: Choices | None = None
    private: bool = False
    """Only shown where Mingstreet is offered."""
    start: Any = None
    """A record field: its value in a record the app adds (on/off fields start on unless
    this says otherwise)."""


@dataclass(frozen=True)
class Action:
    id: str
    label: str
    args: tuple[str, ...]
    help: str = ""
    confirm: str = ""
    source_kind: str = ""
    """Shown only once a trade source of this kind is added (``webull_mcp``)."""


@dataclass(frozen=True)
class Group:
    id: str
    title: str
    help: str
    items: tuple[Item, ...]
    actions: tuple[Action, ...] = ()
    private: bool = False


def register(app: typer.Typer) -> None:
    app.command("app-settings", hidden=True)(app_settings)
    app.command("app-set", hidden=True)(app_set)
    app.command("app-notify-test", hidden=True)(app_notify_test)
    app.command("app-secret", hidden=True)(app_secret)


# --------------------------------------------------------------------------------------
# Choices
# --------------------------------------------------------------------------------------


def _domains() -> list[tuple[str, str]]:
    from questionme.i18n import ZH_CN, current, term
    from questionme.schemas.common import DOMAIN_INFO, DOMAIN_NUMBER, Domain

    ordered = sorted(Domain, key=lambda d: DOMAIN_NUMBER[d])
    if current() == ZH_CN:
        return [(d.value, term(d)) for d in ordered]
    return [(d.value, DOMAIN_INFO[d].title) for d in ordered]


def _packs() -> list[tuple[str, str]]:
    from questionme.config.settings import load_settings
    from questionme.i18n import term
    from questionme.packs.configured import inspect_installed

    try:
        dirs = load_settings().packs.dirs
    except Exception:
        dirs = []
    found = inspect_installed(dirs)
    packs = sorted(found.packs, key=lambda p: (p.domain_number, p.id))
    return [(p.id, f"{p.id} ({term(p.domain)})") for p in packs]


def _free_data() -> list[tuple[str, str]]:
    from questionme.config.settings import FREE_DATA_NAMES

    names = {
        "fred": "FRED",
        "edgar": "SEC EDGAR",
        "treasury": "US Treasury",
        "bls": "BLS",
        "bea": "BEA",
        "cftc": "CFTC",
        "finra": "FINRA",
        "fedreg": "Federal Register",
    }
    return [(n, names.get(n, n)) for n in FREE_DATA_NAMES]


def _severities() -> list[tuple[str, str]]:
    from questionme.i18n import term
    from questionme.schemas.common import Severity

    return [(s.value, term(s)) for s in Severity]


def _categories() -> list[tuple[str, str]]:
    from questionme.i18n import term
    from questionme.schemas.question import QuestionCategory

    return [(c.value, term(c)) for c in QuestionCategory]


def _policies() -> list[tuple[str, str]]:
    return [
        ("any_model", tr("Any model")),
        ("local_only", tr("Only a model on this computer")),
        ("never", tr("Never sent to a model")),
    ]


def _steps() -> list[tuple[str, str]]:
    from questionme.config.settings import REVIEW_STEP_PREFIX, REVIEW_STEPS

    out = [("review", tr("Every review step"))]
    out += [(REVIEW_STEP_PREFIX + s, f"{s}: {tr(what)}") for s, what in REVIEW_STEPS.items()]
    return out


def _source_kinds() -> list[tuple[str, str]]:
    from questionme.brokers.settings import SOURCE_KINDS

    names = {
        "file": tr("Export files"),
        "webull_mcp": "Webull",
        "alpaca_api": "Alpaca",
        "ibkr_flex": "Interactive Brokers (Flex)",
    }
    return [(k, names.get(k, k)) for k in SOURCE_KINDS]


def _transports() -> list[tuple[str, str]]:
    return [("stdio", tr("A program on this computer")), ("http", tr("A web address"))]


def _auth() -> list[tuple[str, str]]:
    return [("none", tr("None")), ("oauth", tr("Sign in (OAuth)"))]


def _sweep_sources() -> list[tuple[str, str]]:
    from questionme.schedule.settings import SWEEP_SOURCES

    return [(s, s.replace("_", " ")) for s in SWEEP_SOURCES]


def _outcomes() -> list[tuple[str, str]]:
    from questionme.schedule.settings import JOURNAL_OUTCOMES

    return [(o, o) for o in JOURNAL_OUTCOMES]


def _job_label(name: str) -> str:
    labels = {
        "morning_digest": N_("Morning digest"),
        "learning_report": N_("Monthly learning report"),
        "trade_check": N_("Trade check"),
        "change_triggers": N_("Check watched things for changes"),
        "weekly_deep_review": N_("Deep review of watched things, Saturdays"),
        "decision_sweep": N_("Decision sweep"),
        "top_picks": N_("Top Picks follow-up"),
    }
    return tr(labels[name]) if name in labels else name.replace("_", " ")


# --------------------------------------------------------------------------------------
# The catalog
# --------------------------------------------------------------------------------------


def _s(key: str, kind: str, label: str, help: str = "", **kw: Any) -> Item:
    """An item in settings.json at the dotted ``key``."""
    return Item(key, "settings", tuple(key.split(".")), kind, label, help, **kw)


def _sch(key: str, kind: str, label: str, help: str = "", **kw: Any) -> Item:
    """An item in schedule.json at the dotted ``key``."""
    return Item(key, "schedule", tuple(key.split(".")), kind, label, help, **kw)


def _f(name: str, kind: str, label: str, help: str = "", **kw: Any) -> Item:
    """A field of a record."""
    return Item(name, "field", (name,), kind, label, help, **kw)


def _jobs(base: Path | None) -> tuple[Item, ...]:
    from questionme.schedule.jobs import all_jobs, for_this_install

    out = []
    for job in for_this_install(all_jobs(), base):
        out.append(
            Item(
                f"jobs.{job.name}",
                "special",
                ("enabled", job.name),
                "bool",
                _job_label(job.name),
                private=job.name in ("decision_sweep", "top_picks"),
            )
        )
    return tuple(out)


#: Optional keys besides the model's: data sources (as ``setup --more-keys`` asks for them)
#: and a read-only token for private GitHub repositories.
DATA_KEYS: tuple[tuple[str, str, str], ...] = (
    (
        "fred_api_key",
        N_("FRED key"),
        N_("Adds metadata, search and past vintages. Free from fred.stlouisfed.org."),
    ),
    ("bls_api_key", N_("BLS key"), N_("A higher daily limit. Free from data.bls.gov.")),
    (
        "bea_api_key",
        N_("BEA UserID"),
        N_("BEA's own tables (FRED mirrors the main ones without it). Free from apps.bea.gov."),
    ),
    (
        "finra_client_id",
        N_("FINRA client id"),
        N_("FINRA's query API. The public short-volume and short-interest files need none."),
    ),
    ("finra_client_secret", N_("FINRA client secret"), ""),
    (
        "github_token",
        N_("GitHub token"),
        N_("Only for private repositories: a fine-grained token that can only read contents."),
    ),
)


def _secret_refs(base: Path | None) -> list[tuple[str, str]]:
    """Other keys your settings name, with where each is used: the GitHub token's own name,
    MCP servers' keys and file sources' keys (in settings order, each name once); a broker
    connection's are under Trade reading."""
    from questionme.brokers.settings import SECRET_LABELS
    from questionme.config.secrets import ENV_VARS
    from questionme.config.settings import load_settings

    known = {n for n, _, _ in DATA_KEYS}
    for name, variables in ENV_VARS.items():
        known.add(name.value)
        known.update(variables)
    try:
        settings = load_settings(base)
        connectors = settings.connector_settings()
        trades = settings.trade_settings()
    except Exception:
        return []
    found: list[tuple[str, str]] = []

    def add(name: str | None, used_by: str) -> None:
        if name and name not in known and name.lower() not in known:
            known.add(name)
            found.append((name, used_by))

    add(connectors.github_token_secret, tr("Used for GitHub repositories."))
    for server in connectors.mcp_servers:
        for secret in [*server.env_secrets.values(), *server.header_secrets.values()]:
            add(secret, tr("Used by the MCP server {name}.", name=server.name))
    for source in trades.sources:
        if source.kind in SECRET_LABELS:
            continue  # asked for under Trade reading, beside its source (_trade_keys)
        for secret in (source.key_secret, source.secret_secret):
            add(secret, tr("Used by the trade source {name}.", name=source.name))
    return found


def _trade_keys(base: Path | None) -> tuple[Item, ...]:
    """Each broker connection's key and secret, under Trade reading next to its source:
    pasted there, they go to the keychain and are never shown again."""
    from questionme.brokers.settings import SECRET_LABELS
    from questionme.config.settings import load_settings

    try:
        sources = load_settings(base).trade_settings().sources
    except Exception:  # a broken [trades] section: its own items say so
        return ()
    out: list[Item] = []
    seen: set[str] = set()
    for source in sources:
        labels = SECRET_LABELS.get(source.kind)
        if not labels:
            continue
        for secret, label in zip((source.key_secret, source.secret_secret), labels, strict=True):
            if not secret or not label or secret in seen:
                continue
            seen.add(secret)
            note = tr(
                "For {name}: kept in your keychain as {secret}, never shown again.",
                name=source.name,
                secret=secret,
            )
            out.append(
                Item(f"secret.{secret}", "special", ("secret", secret), "secret", label, note)
            )
    return tuple(out)


def _keys(base: Path | None) -> tuple[Item, ...]:
    out = [
        Item(f"secret.{name}", "special", ("secret", name), "secret", label, help)
        for name, label, help in DATA_KEYS
    ]
    # A name from your settings is shown as it is (it is not a sentence to translate).
    out += [
        Item(f"secret.{name}", "special", ("secret", name), "secret", name, used_by)
        for name, used_by in _secret_refs(base)
    ]
    return tuple(out)


def catalog(base: Path | None = None) -> list[Group]:
    """Every group, in the order the app shows them."""
    return [
        Group(
            "notifications",
            N_("Notifications"),
            N_(
                "How new questions reach you. A notification is only a nudge: every question "
                "also waits in the app."
            ),
            (
                _sch(
                    "notifications.desktop",
                    "bool",
                    N_("Desktop notifications"),
                    N_("Off: nothing pops up; questions and digests still wait in the app."),
                ),
                _sch(
                    "notifications.quiet_start",
                    "time",
                    N_("Quiet hours start"),
                    N_("No notifications between these times. Leave both empty for none."),
                    placeholder="22:00",
                    optional=True,
                ),
                _sch(
                    "notifications.quiet_end",
                    "time",
                    N_("Quiet hours end"),
                    placeholder="07:00",
                    optional=True,
                ),
                _sch(
                    "notifications.critical_at_once",
                    "bool",
                    N_("Critical questions at once"),
                    N_("A critical question with evidence comes at once, even in quiet hours."),
                ),
                _sch(
                    "notifications.data_problems_at_once",
                    "bool",
                    N_("Data problems at once"),
                    N_("A question about bad data comes at once (after quiet hours)."),
                ),
            ),
            (
                Action(
                    "notify-test",
                    N_("Send a test notification"),
                    ("app-notify-test",),
                    N_("Shows one now, the way background work sends them."),
                ),
            ),
        ),
        Group(
            "digest",
            N_("Morning digest"),
            N_("A short list of what is new, on weekday mornings."),
            (
                Item(
                    "jobs.morning_digest",
                    "special",
                    ("enabled", "morning_digest"),
                    "bool",
                    N_("Send the morning digest"),
                ),
                _sch(
                    "digest.at",
                    "time",
                    N_("Time"),
                    N_("Eastern Time, weekdays."),
                    placeholder="08:45",
                ),
                _sch("digest.max_questions", "int", N_("Questions in it, at most"), lo=1, hi=10),
                _sch(
                    "digest.copy_to",
                    "path",
                    N_("Also save a copy in"),
                    N_("A folder outside every git repository. Empty: no copy."),
                    optional=True,
                ),
            ),
        ),
        Group(
            "jobs",
            N_("Scheduled work"),
            N_("What background work runs on its own. Each switch keeps one job off or on."),
            (
                *(i for i in _jobs(base) if i.key != "jobs.morning_digest"),
                _sch(
                    "max_running_reviews",
                    "int",
                    N_("Scheduled reviews at the same time, at most"),
                    lo=1,
                    hi=8,
                ),
                _sch(
                    "learning.day",
                    "int",
                    N_("Learning report: day of the month"),
                    N_("What your answers taught QuestionMe, with changes to approve."),
                    lo=1,
                    hi=28,
                ),
                _sch("learning.at", "time", N_("Learning report: time"), placeholder="18:00"),
                _sch(
                    "learning.min_questions",
                    "int",
                    N_("Learning report: answered questions needed"),
                    lo=1,
                ),
                _sch(
                    "extra_closures",
                    "lines",
                    N_("Extra market holidays"),
                    N_("Days the market is closed that the calendar does not know, as 2026-12-24."),
                    placeholder="2026-12-24",
                ),
            ),
        ),
        Group(
            "reviews",
            N_("How reviews run"),
            N_("For every review, scheduled or started by you."),
            (
                _s(
                    "review.preview",
                    "bool",
                    N_("Preview before a review starts (command line)"),
                    N_(
                        "Shows the scope and cost and asks first. Reviews started in this app "
                        "show their cost limit on the button instead."
                    ),
                ),
                _s(
                    "review.published_exams",
                    "bool",
                    N_("Count published exam results"),
                    N_("A popular model can skip its own exams. Off: only exams you took count."),
                ),
                _s(
                    "sandbox.model_code",
                    "bool",
                    N_("Let reviews write small calculations"),
                    N_(
                        "Only when no tested function fits; they run isolated and their numbers "
                        "are labelled 'computed ad hoc'."
                    ),
                ),
                _s(
                    "review.skip_domains",
                    "multi",
                    N_("Topics no review asks about"),
                    choices=_domains,
                ),
                _s(
                    "review.skip_paths",
                    "lines",
                    N_("Files no review reads"),
                    N_("Patterns such as node_modules/* or *.ipynb."),
                    placeholder="node_modules/*",
                ),
                _s(
                    "question_style",
                    "lines",
                    N_("How questions should be written"),
                    N_("In your own words, such as: Name the models and trades involved."),
                ),
                _s(
                    "priorities",
                    "records",
                    N_("What matters most to you"),
                    N_(
                        "A question touching one of these is shown at its severity or higher, "
                        "and says so."
                    ),
                    fields=(
                        _f("name", "text", N_("Name"), placeholder="Data"),
                        _f("about", "text", N_("What it covers, for the model")),
                        _f(
                            "keywords",
                            "lines",
                            N_("Words that point to it"),
                            placeholder="trade",
                        ),
                        _f("domains", "multi", N_("Topics"), choices=_domains),
                        _f("categories", "multi", N_("Kinds of question"), choices=_categories),
                        _f(
                            "min_severity",
                            "choice",
                            N_("Raised one step, up to"),
                            choices=_severities,
                        ),
                    ),
                ),
                Item(
                    "step_models",
                    "special",
                    ("step_models",),
                    "map",
                    N_("A different model for some steps"),
                    N_(
                        "As provider/model, such as anthropic/claude-sonnet-5-5. Each model "
                        "takes its own exams."
                    ),
                    map_keys=_steps,
                    placeholder="anthropic/claude-sonnet-5-5",
                ),
            ),
        ),
        Group(
            "packs",
            N_("Topics and checks"),
            N_("The knowledge packs reviews use. Turn a pack off to leave its checks out."),
            (
                _s("packs.off", "multi", N_("Packs turned off"), choices=_packs),
                _s(
                    "packs.dirs",
                    "paths",
                    N_("Folders with packs of your own"),
                    N_("A pack with the same id as a built-in one replaces it."),
                ),
            ),
        ),
        Group(
            "thresholds",
            N_("Thresholds"),
            N_(
                "The numbers that make a check speak up. Change one to make it stricter or "
                "looser; the pack's own value stays one click away."
            ),
            (Item("thresholds", "special", ("thresholds",), "thresholds", N_("Thresholds")),),
            (
                Action(
                    "thresholds-reset",
                    N_("Reset every threshold"),
                    ("thresholds", "reset", "--all"),
                    confirm=N_("Go back to the packs' own value for every threshold?"),
                ),
            ),
        ),
        Group(
            "sources",
            N_("What QuestionMe may read"),
            N_(
                "Reviews read only what is listed here (adding something under Watching adds "
                "it). Nothing is ever changed."
            ),
            (
                _s("connectors.files_roots", "paths", N_("Folders and files")),
                _s("connectors.git_repos", "paths", N_("Git repositories on this computer")),
                _s(
                    "connectors.github_repos",
                    "lines",
                    N_("GitHub repositories"),
                    placeholder="owner/repo",
                ),
                _s(
                    "connectors.web_domains",
                    "lines",
                    N_("Websites"),
                    placeholder="example.com",
                ),
                _s(
                    "connectors.github_token_secret",
                    "text",
                    N_("GitHub token: name of the secret"),
                    N_(
                        "For private repositories: an environment variable or keychain item "
                        "holding a read-only token. Empty: public repositories only."
                    ),
                    placeholder="GITHUB_TOKEN",
                    optional=True,
                ),
                _s(
                    "connectors.github_allow_write_scoped_token",
                    "bool",
                    N_("Accept a token that could also write"),
                    N_("QuestionMe still only reads. Off: such a token is refused."),
                ),
                _s(
                    "connectors.mcp_servers",
                    "records",
                    N_("MCP servers"),
                    N_("Tools QuestionMe may call to read data, only their read tools."),
                    fields=(
                        _f("name", "text", N_("Name"), placeholder="mydata"),
                        _f("transport", "choice", N_("Runs as"), choices=_transports),
                        _f("command", "text", N_("Program"), optional=True),
                        _f("args", "lines", N_("Program arguments")),
                        _f("url", "text", N_("Address"), placeholder="https://", optional=True),
                        _f("auth", "choice", N_("Sign-in"), choices=_auth),
                        _f("allowed_tools", "lines", N_("Tools it may call")),
                        _f("timeout_seconds", "number", N_("Time limit (seconds)"), lo=1, hi=600),
                        _f("cwd", "path", N_("Run in folder"), optional=True),
                        _f(
                            "env_passthrough",
                            "lines",
                            N_("Environment variables it gets from yours"),
                        ),
                        _f(
                            "env_secrets",
                            "pairs",
                            N_("Environment variables from secrets (NAME=secret name)"),
                        ),
                        _f("env", "pairs", N_("Other environment variables (NAME=value)")),
                        _f(
                            "header_secrets",
                            "pairs",
                            N_("Request headers from secrets (Header=secret name)"),
                        ),
                        _f("max_result_bytes", "int", N_("Largest answer read (bytes)"), lo=1),
                        _f(
                            "truncation_markers",
                            "lines",
                            N_("Text that marks a shortened answer"),
                        ),
                        _f(
                            "volatile_keys",
                            "lines",
                            N_("Keys that change on every call (not a real change)"),
                        ),
                    ),
                ),
                _s(
                    "source_policies",
                    "map",
                    N_("Which models may see a source"),
                    N_("A source such as file, github or mcp:name, and where its content may go."),
                    map_values=_policies,
                    placeholder="file",
                ),
                _s(
                    "free_data.disabled",
                    "multi",
                    N_("Free public data sources turned off"),
                    N_("Reviews look numbers up in these; a lookup names the series it asks for."),
                    choices=_free_data,
                ),
                Item(
                    "sec_edgar",
                    "special",
                    ("sec_edgar",),
                    "text",
                    N_("SEC EDGAR: your name and email"),
                    N_("SEC asks every automated reader to give these. Empty: EDGAR is not used."),
                    placeholder="Jane Doe jane@example.com",
                    optional=True,
                ),
            ),
        ),
        Group(
            "keys",
            N_("Keys and tokens"),
            N_(
                "Optional keys for data sources, private GitHub repositories, MCP servers and "
                "trade sources. Each is kept in your keychain, never in a file, and never shown "
                "again. A key set in an environment variable is used first."
            ),
            _keys(base),
        ),
        Group(
            "backups",
            N_("Backups"),
            N_("Copies of your data folder (questions, answers, settings; never keys)."),
            (
                _s(
                    "backup.folder",
                    "path",
                    N_("Backup folder"),
                    N_("Outside every git repository, such as a folder in iCloud Drive."),
                    optional=True,
                ),
                _s("backup.every_hours", "int", N_("Every (hours)"), lo=1, hi=24 * 31),
                _s("backup.keep", "int", N_("Backups kept"), lo=1, hi=1000),
            ),
            (
                Action("backup-run", N_("Back up now"), ("backup", "run")),
                Action(
                    "backup-schedule",
                    N_("Back up on this schedule"),
                    ("backup", "schedule"),
                    N_("Installs an hourly check that backs up when one is due."),
                ),
                Action("backup-unschedule", N_("Stop scheduled backups"), ("backup", "unschedule")),
                Action("backup-status", N_("Show backups"), ("backup", "status")),
            ),
        ),
        Group(
            "claude_hook",
            N_("Claude Code hook"),
            N_(
                "When Claude Code finishes a task that changed engine or data code, it asks "
                "QuestionMe for a review (within your spend limits)."
            ),
            (
                Item(
                    "claude_hook.enabled",
                    "special",
                    ("claude_hook", "enabled"),
                    "bool",
                    N_("Use the hook"),
                    N_("Start a new Claude Code session afterwards to load it."),
                ),
                _s("claude_hook.repos", "paths", N_("Only these repositories (empty: any)")),
                _s("claude_hook.paths", "lines", N_("What counts as engine or data code")),
                _s("claude_hook.skip", "lines", N_("Never these files")),
            ),
        ),
        Group(
            "trades",
            N_("Trade reading"),
            N_(
                "Reads your own trades, read only, to compare them with your plans. "
                "QuestionMe never places, changes or cancels an order."
            ),
            (
                Item(
                    "trades.enabled",
                    "special",
                    ("trades", "enabled"),
                    "bool",
                    N_("Read my trades"),
                    N_("Needs at least one source below."),
                ),
                Item(
                    "trades.sources",
                    "special",
                    ("trades", "sources"),
                    "records",
                    N_("Where trades come from"),
                    N_(
                        "Adding one is your agreement that QuestionMe reads it: trades, prices, "
                        "sizes, times and a masked account number, kept in its own data folder."
                    ),
                    fields=(
                        _f("name", "text", N_("Name"), placeholder="webull"),
                        _f("kind", "choice", N_("Kind"), choices=_source_kinds),
                        _f("enabled", "bool", N_("On")),
                        _f("path", "path", N_("Export file or folder"), optional=True),
                        _f("account", "text", N_("Account label"), optional=True),
                        _f(
                            "tz",
                            "text",
                            N_("Time zone"),
                            placeholder="America/New_York",
                            optional=True,
                        ),
                        _f(
                            "key_secret",
                            "text",
                            N_("Key: name of the secret"),
                            placeholder="APCA_API_KEY_ID",
                            optional=True,
                        ),
                        _f(
                            "secret_secret",
                            "text",
                            N_("Key's secret: name of the secret"),
                            optional=True,
                        ),
                        _f(
                            "importer",
                            "text",
                            N_("File format (auto: recognised)"),
                            placeholder="auto",
                        ),
                        _f(
                            "mapping",
                            "path",
                            N_("Column mapping file (any broker's CSV)"),
                            optional=True,
                        ),
                        _f(
                            "first_sync_days",
                            "int",
                            N_("First read looks back (days)"),
                            lo=1,
                            hi=3650,
                            optional=True,
                        ),
                        _f("paper", "bool", N_("Paper account (Alpaca)")),
                        _f(
                            "webull_paper",
                            "bool",
                            N_("Paper trading keys (Webull)"),
                            N_(
                                "On: the key is a paper trading key, read in Webull's test "
                                "environment. Off: a live key. Each works only in its own."
                            ),
                            # Live, as `trades enable` and a source saved before it.
                            start=False,
                        ),
                        _f(
                            "query_id",
                            "text",
                            N_("Flex Query id (Interactive Brokers)"),
                            optional=True,
                        ),
                        _f("region", "text", N_("Region (Webull)"), placeholder="us"),
                        _f("account_ids", "lines", N_("Accounts to read (Webull; empty: all)")),
                        _f("command", "text", N_("Program (Webull)"), optional=True),
                        _f("args", "lines", N_("Program arguments")),
                    ),
                ),
                *_trade_keys(base),
                _s(
                    "trades.plans",
                    "records",
                    N_("Where plans come from"),
                    fields=(
                        _f("name", "text", N_("Name"), placeholder="myplans"),
                        _f("kind", "text", N_("Kind"), placeholder="file"),
                        _f("enabled", "bool", N_("On")),
                        _f("path", "path", N_("Plans file"), optional=True),
                        _f("options", "pairs", N_("Options (name=value)")),
                    ),
                ),
                _s(
                    "trades.checks.price_tolerance_pct",
                    "number",
                    N_("Price may differ by (%)"),
                    lo=0,
                    hi=100,
                ),
                _s(
                    "trades.checks.size_tolerance_pct",
                    "number",
                    N_("Size may differ by (%)"),
                    lo=0,
                    hi=1000,
                ),
                _s(
                    "trades.checks.match_before_hours",
                    "int",
                    N_("A trade may come before its plan by (hours)"),
                    lo=0,
                    hi=720,
                ),
                _s(
                    "trades.checks.match_after_days",
                    "int",
                    N_("A trade may come after its plan by (days)"),
                    lo=1,
                    hi=365,
                ),
                _s(
                    "trades.checks.late_grace_minutes",
                    "int",
                    N_("Late after (minutes)"),
                    lo=0,
                    hi=1440,
                ),
                _s(
                    "trades.checks.journal_hours",
                    "int",
                    N_("Journal notes count for (hours)"),
                    lo=1,
                    hi=720,
                ),
                _s(
                    "trades.checks.signal_hours",
                    "int",
                    N_("Signals count for (hours)"),
                    lo=1,
                    hi=720,
                ),
                _s("trades.checks.lookback_days", "int", N_("Look back (days)"), lo=1, hi=3650),
                _s(
                    "trades.checks.max_questions",
                    "int",
                    N_("Questions per check, at most"),
                    lo=1,
                    hi=50,
                ),
            ),
            (
                Action("trades-sync", N_("Read trades now"), ("trades", "sync")),
                Action("trades-status", N_("Show trade reading"), ("trades", "status")),
                Action(
                    "trades-webull-signin",
                    N_("Sign in to Webull"),
                    ("trades", "webull-signin"),
                    help=N_(
                        "Once, after adding a Webull source and its key and secret: approve "
                        "the request in the Webull app (it waits up to 5 minutes)."
                    ),
                    source_kind="webull_mcp",
                ),
                Action(
                    "trades-forget",
                    N_("Delete stored trades"),
                    ("trades", "forget", "--yes"),
                    confirm=N_(
                        "Delete every trade QuestionMe has read? Questions already asked stay."
                    ),
                ),
            ),
        ),
        Group(
            "followups",
            N_("Follow-ups after losses"),
            N_("When a loss is big enough to look back on."),
            (
                _sch(
                    "postmortem.log_problem_loss_pct",
                    "number",
                    N_("Log a problem at a loss of (%)"),
                    N_("Negative, such as -25."),
                    hi=0,
                ),
                _sch(
                    "postmortem.top_picks",
                    "bool",
                    N_("Look back on Top Picks that lost"),
                    private=True,
                ),
                _sch(
                    "postmortem.engine_loss_pct",
                    "number",
                    N_("Review an engine at a loss of (%)"),
                    hi=0,
                    private=True,
                ),
                _sch(
                    "postmortem.journal_outcomes",
                    "multi",
                    N_("Journal calls to look back on"),
                    choices=_outcomes,
                    private=True,
                ),
            ),
        ),
        Group(
            "top_picks",
            N_("Top Picks follow-up"),
            "",
            (
                _sch("top_picks.times", "lines", N_("Times (Eastern)"), placeholder="11:00"),
                _sch(
                    "top_picks.wait_minutes",
                    "int",
                    N_("Wait for new picks (minutes)"),
                    lo=5,
                    hi=240,
                ),
                _sch("top_picks.include_watch", "bool", N_("Also the watch list")),
                _sch(
                    "top_picks.max_questions", "int", N_("Questions per pick, at most"), lo=1, hi=3
                ),
            ),
            private=True,
        ),
        Group(
            "sweep",
            N_("Decision sweep"),
            "",
            (
                _sch("sweep.times", "lines", N_("Times (Eastern)"), placeholder="08:15"),
                _sch("sweep.sources", "multi", N_("What it reads"), choices=_sweep_sources),
                _sch("sweep.journal_authors", "lines", N_("Journal authors (empty: all)")),
                _sch("sweep.review_new_journal_calls", "bool", N_("Review new journal calls")),
                _sch("sweep.review_new_trades", "bool", N_("Review new trades")),
                _sch(
                    "sweep.first_lookback_days",
                    "int",
                    N_("First sweep looks back (days)"),
                    lo=1,
                    hi=14,
                ),
                _sch("sweep.position_events", "bool", N_("Events for open positions")),
                _sch("sweep.events_ahead_days", "int", N_("Events ahead (days)"), lo=1, hi=30),
                _sch("sweep.tests_due", "bool", N_("Tests coming due")),
                _sch("sweep.tests_due_days", "int", N_("Tests due within (days)"), lo=0, hi=30),
            ),
            private=True,
        ),
        Group(
            "connection",
            N_("Model connection"),
            N_("For the model in use."),
            (
                Item(
                    "provider.max_retries",
                    "special",
                    ("providers", "{provider}", "max_retries"),
                    "int",
                    N_("Retries after a failed call"),
                    lo=0,
                    hi=10,
                ),
                Item(
                    "provider.timeout_s",
                    "special",
                    ("providers", "{provider}", "timeout_s"),
                    "number",
                    N_("Time limit per call (seconds)"),
                    lo=1,
                    hi=3600,
                ),
            ),
        ),
    ]


#: Settings fields the app covers in its own sections (not in the catalog), and why.
COVERED_BY_APP = {
    "settings.format_version": "file format, not a setting",
    "settings.default_model": "Settings > Model and key (setup)",
    "settings.providers.base_url": "Settings > Model and key (setup)",
    "settings.prices": "Settings > Model and key (setup --price-in/--price-out)",
    "settings.spend": "Settings > Spending (caps)",
    "settings.display": "Settings > Display (settings set)",
    "settings.thresholds": "the Thresholds table (thresholds set/reset)",
    "settings.trades.last_changed": "kept by QuestionMe",
    "settings.trades.sources.consented_at": "set when a source is added",
    "schedule.review_cost_usd": "Settings > Spending (caps set scheduled-review)",
    "schedule.max_reviews_per_day": "Settings > Spending (caps set reviews-per-day)",
    "schedule.enabled": "one switch per job (jobs.<name>)",
}


# --------------------------------------------------------------------------------------
# Reading values
# --------------------------------------------------------------------------------------


def _get(data: Any, path: tuple[str, ...]) -> Any:
    for part in path:
        if not isinstance(data, dict):
            return None
        data = data.get(part)
    return data


def _offered(base: Path | None) -> bool:
    from questionme.onboarding import mingstreet

    try:
        return mingstreet.offered_here(base)
    except Exception:
        return False


def _secret_store() -> Any:
    from questionme.config.secrets import SecretStore

    return SecretStore()


def _secret_state(name: str) -> dict[str, Any]:
    """Whether a key is stored, and where; never the key."""
    import os

    from questionme.config.secrets import SecretName

    secrets = _secret_store()
    try:
        known = SecretName(name)
    except ValueError:
        known = None
    if known is not None:
        found = secrets.get(known)
        if found is None:
            return {"stored": False, "source": None, "env_var": None}
        return {"stored": True, "source": found.source.value, "env_var": found.env_var}
    if os.environ.get(name, "").strip():
        return {"stored": True, "source": "env", "env_var": name}
    stored = secrets.get_raw(name) is not None
    return {"stored": stored, "source": "keychain" if stored else None, "env_var": None}


def _value(item: Item, settings: Any, schedule: Any) -> Any:
    if item.kind == "secret":
        return _secret_state(item.path[1])
    if item.key.startswith("jobs."):
        from questionme.schedule.jobs import all_jobs

        name = item.key.removeprefix("jobs.")
        job = next((j for j in all_jobs() if j.name == name), None)
        return job.enabled(schedule) if job else schedule.enabled.get(name, False)
    if item.key == "sec_edgar":
        c = settings.sec_edgar
        return f"{c.name} {c.email}" if c else ""
    if item.key == "step_models":
        return {k: f"{v.provider.value}/{v.model}" for k, v in settings.step_models.items()}
    if item.key.startswith("provider."):
        from questionme.config.settings import ProviderConfig

        model = settings.default_model
        cfg = settings.providers.get(model.provider) if model else None
        return getattr(cfg or ProviderConfig(), item.path[-1])
    if item.key == "thresholds":
        return sum(len(v) for v in settings.thresholds.values())
    if item.where == "schedule":
        return _get(schedule.model_dump(mode="json"), item.path)
    if item.path[0] == "connectors":
        return _get(settings.connector_settings().model_dump(mode="json"), item.path[1:])
    if item.path[0] == "trades":
        return _get(settings.trade_settings().model_dump(mode="json"), item.path[1:])
    return _get(settings.model_dump(mode="json"), item.path)


def _pairs_fields(item: Item) -> list[str]:
    return [f.key for f in item.fields if f.kind == "pairs"]


def _records_out(item: Item, value: Any) -> Any:
    """Records as the app edits them: ``pairs`` fields as ``NAME=value`` lines."""
    names = _pairs_fields(item)
    if not names or not isinstance(value, list):
        return value
    out = []
    for record in value:
        record = dict(record)
        for name in names:
            pairs = record.get(name) or {}
            record[name] = [f"{k}={v}" for k, v in pairs.items()]
        out.append(record)
    return out


def _records_in(item: Item, value: list[Any]) -> list[Any]:
    """The other way: ``NAME=value`` lines back to a dict."""
    names = _pairs_fields(item)
    out = []
    for record in value:
        if not isinstance(record, dict):
            raise Refused(tr("Expected a list."))
        record = dict(record)
        for name in names:
            lines = record.get(name) or []
            if isinstance(lines, dict):
                continue
            pairs: dict[str, str] = {}
            for line in lines:
                key, sep, val = str(line).partition("=")
                if not sep or not key.strip():
                    raise Refused(tr("Write each line as NAME=value: {line}", line=repr(line)))
                pairs[key.strip()] = val.strip()
            record[name] = pairs
        out.append(record)
    return out


def _item_json(item: Item, value: Any = None, *, with_value: bool = True) -> dict[str, Any]:
    out: dict[str, Any] = {"key": item.key, "kind": item.kind, "label": tr(item.label)}
    if item.help:
        out["help"] = tr(item.help)
    if with_value:
        out["value"] = value
    elif item.start is not None:
        out["value"] = item.start
    if item.choices:
        out["choices"] = [{"value": v, "label": label} for v, label in item.choices()]
    if item.map_keys:
        out["keys"] = [{"value": v, "label": label} for v, label in item.map_keys()]
    if item.map_values:
        out["values"] = [{"value": v, "label": label} for v, label in item.map_values()]
    for name in ("lo", "hi"):
        if getattr(item, name) is not None:
            out["min" if name == "lo" else "max"] = getattr(item, name)
    if item.placeholder:
        out["placeholder"] = item.placeholder
    if item.optional:
        out["optional"] = True
    if item.fields:
        out["fields"] = [_item_json(f, with_value=False) for f in item.fields]
    return out


def report(base: Path | None = None) -> dict[str, Any]:
    from questionme.config.settings import load_settings
    from questionme.schedule.settings import load_schedule_settings

    settings = load_settings(base)
    schedule = load_schedule_settings(base)
    offered = _offered(base)
    try:
        source_kinds = {s.kind for s in settings.trade_settings().sources}
    except Exception:  # a broken [trades] section: its own items say so
        source_kinds = set()
    groups = []
    for group in catalog(base):
        if group.private and not offered:
            continue
        items = []
        for item in group.items:
            if item.private and not offered:
                continue
            if item.key.startswith("provider.") and settings.default_model is None:
                continue
            value = _value(item, settings, schedule)
            if item.kind == "records":
                value = _records_out(item, value)
            items.append(_item_json(item, value))
        if not items:
            continue
        groups.append(
            {
                "id": group.id,
                "title": tr(group.title),
                "help": tr(group.help) if group.help else "",
                "items": items,
                "actions": [
                    {
                        "id": a.id,
                        "label": tr(a.label),
                        "args": list(a.args),
                        **({"help": tr(a.help)} if a.help else {}),
                        **({"confirm": tr(a.confirm)} if a.confirm else {}),
                    }
                    for a in group.actions
                    if not a.source_kind or a.source_kind in source_kinds
                ],
            }
        )
    return {"schema": SCHEMA, "groups": groups}


def app_settings() -> None:
    """Every setting the app's Settings page shows beyond its own sections, as JSON."""
    from questionme.config.settings import SettingsError
    from questionme.schedule.settings import ScheduleSettingsError

    try:
        out = report()
    except (SettingsError, ScheduleSettingsError) as exc:
        typer.echo(json.dumps({"schema": SCHEMA, "error": str(exc), "groups": []}))
        raise typer.Exit(2) from exc
    typer.echo(json.dumps(out, ensure_ascii=False))


# --------------------------------------------------------------------------------------
# Changing values
# --------------------------------------------------------------------------------------


class Refused(ValueError):
    pass


def find(key: str, base: Path | None = None) -> Item:
    for group in catalog(base):
        for item in group.items:
            if item.key == key and (not (group.private or item.private) or _offered(base)):
                return item
    raise Refused(tr("There is no setting named {name}.", name=key))


def _switch(text: str) -> bool:
    word = text.strip().lower()
    if word in ("on", "true", "yes", "1"):
        return True
    if word in ("off", "false", "no", "0"):
        return False
    raise Refused(tr("{value} is not on or off.", value=repr(text)))


def _clock(text: str) -> str:
    m = _HHMM.match(text.strip())
    if not m or int(m.group(1)) > 23 or int(m.group(2) or 0) > 59:
        raise Refused(tr("{value} is not a time of day such as 08:15.", value=repr(text)))
    return f"{int(m.group(1)):02d}:{int(m.group(2) or 0):02d}"


def _list(text: str) -> list[Any]:
    text = text.strip()
    if text.startswith("["):
        value = json.loads(text)
        if not isinstance(value, list):
            raise Refused(tr("Expected a list."))
        return value
    return [line.strip() for line in re.split(r"[\n,]", text) if line.strip()]


def parse(item: Item, text: str) -> Any:
    """``text`` as the value ``item`` stores (the models check the rest)."""
    kind = item.kind
    if kind == "secret":
        raise Refused(tr("A key goes in on standard input (app-secret), never as an argument."))
    try:
        if kind == "bool":
            return _switch(text)
        if item.optional and not text.strip() and kind not in ("lines", "paths", "multi"):
            return None
        if kind == "time":
            return _clock(text)
        if kind == "int":
            return int(text.strip())
        if kind == "number":
            return float(text.strip())
        if kind in ("text", "path"):
            return text.strip()
        if kind == "choice":
            allowed = [v for v, _ in item.choices()] if item.choices else []
            if allowed and text.strip() not in allowed:
                raise Refused(
                    tr(
                        "{value} is not one of {choices}.",
                        value=repr(text),
                        choices=", ".join(allowed),
                    )
                )
            return text.strip()
        if kind in ("lines", "paths", "multi"):
            values = _list(text)
            if kind == "paths":
                values = [str(Path(str(v)).expanduser()) for v in values]
            if item.key == "extra_closures" or item.key.endswith(".times"):
                values = [_clock(str(v)) if item.key.endswith(".times") else str(v) for v in values]
            return values
        if kind in ("records", "map"):
            value = json.loads(text)
            if kind == "records":
                if not isinstance(value, list):
                    raise Refused(tr("Expected a list."))
                return _records_in(item, value)
            if kind == "map" and not isinstance(value, dict):
                raise Refused(tr("Expected names and values."))
            return value
    except (ValueError, json.JSONDecodeError) as exc:
        if isinstance(exc, Refused):
            raise
        raise Refused(
            tr("{value} is not a valid value: {error}", value=repr(text), error=exc)
        ) from exc
    raise Refused(tr("This setting is changed in its own place."))


def _put(data: dict[str, Any], path: tuple[str, ...], value: Any) -> None:
    for part in path[:-1]:
        nxt = data.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            data[part] = nxt
        data = nxt
    data[path[-1]] = value


def _save_settings(update: Callable[[dict[str, Any]], None], base: Path | None) -> None:
    from questionme.config.settings import Settings, load_settings, save_settings

    data = load_settings(base).model_dump(mode="json")
    update(data)
    new = Settings.model_validate(data)
    new.connector_settings()  # checked here, not only when a review reads it
    new.trade_settings()
    save_settings(new, base)


def _save_schedule(update: Callable[[dict[str, Any]], None], base: Path | None) -> None:
    from questionme.schedule.settings import (
        ScheduleSettings,
        load_schedule_settings,
        save_schedule_settings,
    )

    data = load_schedule_settings(base).model_dump(mode="json")
    update(data)
    save_schedule_settings(ScheduleSettings.model_validate(data), base)


def _set_trade_sources(value: list[Any], base: Path | None) -> None:
    from questionme.brokers.settings import DEFAULT_SECRET_NAMES, TradeSourceConfig
    from questionme.schemas import utcnow

    def update(data: dict[str, Any]) -> None:
        trades = data.setdefault("trades", {})
        old = {s.get("name"): s for s in trades.get("sources") or []}
        now = utcnow().isoformat()
        sources = []
        for record in value:
            if not isinstance(record, dict):
                raise Refused(tr("Expected a list."))
            before = old.get(record.get("name"), {})
            merged = {**before, **{k: (None if v == "" else v) for k, v in record.items()}}
            # The broker's own key names unless you named others, as `trades enable` does.
            key_name, secret_name = DEFAULT_SECRET_NAMES.get(str(merged.get("kind")), (None, None))
            if not merged.get("key_secret") and key_name:
                merged["key_secret"] = key_name
            if not merged.get("secret_secret") and secret_name:
                merged["secret_secret"] = secret_name
            # Adding a source in the app is the user's agreement, as `trades enable` asks.
            if not merged.get("consented_at"):
                merged["consented_at"] = now
            TradeSourceConfig.model_validate(merged)
            sources.append(merged)
        trades["sources"] = sources
        trades["last_changed"] = now
        if not sources:
            trades["enabled"] = False

    _save_settings(update, base)


def apply(item: Item, value: Any, base: Path | None = None) -> None:
    """Saves ``value`` (as :func:`parse` gives it) for ``item``."""
    if item.key.startswith("jobs."):
        name = item.key.removeprefix("jobs.")
        _save_schedule(lambda d: d.setdefault("enabled", {}).__setitem__(name, value), base)
        return
    if item.key == "sec_edgar":
        if not value:
            _save_settings(lambda d: d.__setitem__("sec_edgar", None), base)
            return
        name, _, email = str(value).rpartition(" ")
        if not name.strip():
            raise Refused(tr("Give a name and an email, such as Jane Doe jane@example.com."))
        contact = {"name": name.strip(), "email": email.strip()}
        _save_settings(lambda d: d.__setitem__("sec_edgar", contact), base)
        return
    if item.key == "step_models":
        choices: dict[str, Any] = {}
        for step, text in dict(value).items():
            provider, _, model = str(text).strip().partition("/")
            if not text or not model:
                if text:
                    raise Refused(tr("Write the model as provider/model."))
                continue
            choices[str(step)] = {"provider": provider.strip(), "model": model.strip()}
        _save_settings(lambda d: d.__setitem__("step_models", choices), base)
        return
    if item.key.startswith("provider."):
        from questionme.config.settings import load_settings

        model = load_settings(base).default_model
        if model is None:
            raise Refused(tr("Choose a model first."))
        path = ("providers", model.provider.value, item.path[-1])
        _save_settings(lambda d: _put(d, path, value), base)
        return
    if item.key == "claude_hook.enabled":
        _hook(bool(value), base)
        return
    if item.key == "trades.enabled":
        from questionme.brokers.service import disable, load_trade_settings

        if not value:
            disable(base=base)
            return
        trade = load_trade_settings(base)
        if not trade.sources:
            raise Refused(tr("Add where trades come from first."))

        def on(d: dict[str, Any]) -> None:
            from questionme.schemas import utcnow

            d.setdefault("trades", {}).update(enabled=True, last_changed=utcnow().isoformat())

        _save_settings(on, base)
        return
    if item.key == "trades.sources":
        _set_trade_sources(list(value), base)
        return
    if item.where == "schedule":
        _save_schedule(lambda d: _put(d, item.path, value), base)
        return
    if item.where == "settings":
        _save_settings(lambda d: _put(d, item.path, value), base)
        return
    raise Refused(tr("This setting is changed in its own place."))


def _hook(on: bool, base: Path | None) -> None:
    """The same as ``questionme hook on`` / ``off``."""
    from questionme.onboarding.claude import find_claude_cli
    from questionme.onboarding.claude_hook import claude_settings_path, install, uninstall

    def save(d: dict[str, Any]) -> None:
        d.setdefault("claude_hook", {})["enabled"] = on

    if on:
        if find_claude_cli() is None and not claude_settings_path().parent.is_dir():
            raise Refused(
                tr("Claude Code was not found here, so there is nothing to add the hook to.")
            )
        change = install()
        if not change.ok:
            raise Refused(
                tr("Claude Code's settings were not changed: {detail}", detail=change.detail)
            )
        _save_settings(save, base)
        return
    _save_settings(save, base)
    change = uninstall()
    if not change.ok:
        raise Refused(
            tr(
                "Turned off in QuestionMe, so it stays quiet, but Claude Code's settings were "
                "not changed: {detail}",
                detail=change.detail,
            )
        )


def _problem(error: Any) -> str:
    """One validation error, short: a long list of allowed values is not repeated."""
    if error.get("type") in ("enum", "literal_error"):
        return tr("{value} is not one of the choices.", value=repr(error.get("input")))
    return str(error.get("msg", "")).removeprefix("Value error, ")


def app_set(
    key: Annotated[str, typer.Argument(help="A setting's key, as app-settings lists it.")],
    value: Annotated[str, typer.Argument(help="Its new value (JSON for lists and records).")],
) -> None:
    """Change one setting from the app's Settings page; prints JSON."""
    from pydantic import ValidationError

    from questionme.config.settings import SettingsError
    from questionme.schedule.settings import ScheduleSettingsError

    try:
        item = find(key)
        new = parse(item, value)
        apply(item, new)
    except ValidationError as exc:
        problems = "; ".join(_problem(e) for e in exc.errors()[:3])
        typer.echo(json.dumps({"key": key, "error": problems}, ensure_ascii=False))
        raise typer.Exit(2) from exc
    except (Refused, SettingsError, ScheduleSettingsError, ValueError, OSError) as exc:
        typer.echo(json.dumps({"key": key, "error": str(exc)}, ensure_ascii=False))
        raise typer.Exit(2) from exc
    typer.echo(json.dumps({"key": key, "saved": True}))


def app_secret(
    name: Annotated[str, typer.Argument(help="The key's name, as app-settings lists it.")],
) -> None:
    """Store one optional key read from standard input in the keychain (empty input removes
    the stored one); prints JSON. Only keys Settings lists, never the model's or a sign-in."""
    import sys

    from questionme.config.secrets import SecretError, SecretName

    key = f"secret.{name}"
    try:
        item = find(key)
    except Refused as exc:
        typer.echo(json.dumps({"key": key, "error": str(exc)}, ensure_ascii=False))
        raise typer.Exit(2) from exc
    if item.kind != "secret":  # pragma: no cover - only secret items are named secret.*
        raise typer.Exit(2)
    value = sys.stdin.read().strip()
    secrets = _secret_store()
    try:
        known = SecretName(name)
    except ValueError:
        known = None
    try:
        if not value:
            if known is not None:
                secrets.delete(known)
            else:
                secrets.delete_raw(name)
            typer.echo(json.dumps({"key": key, "deleted": True}))
            return
        if known is not None:
            secrets.set(known, value)
        else:
            secrets.set_raw(name, value)
    except (SecretError, ValueError) as exc:
        typer.echo(json.dumps({"key": key, "error": str(exc)}, ensure_ascii=False))
        raise typer.Exit(2) from exc
    typer.echo(json.dumps({"key": key, "saved": True}))


def app_notify_test() -> None:
    """Show one desktop notification now, the way background work sends them; prints JSON."""
    from questionme.schedule.delivery import NotifyError, NullNotifier, default_notifier
    from questionme.schedule.settings import ScheduleSettingsError, load_schedule_settings

    try:
        settings = load_schedule_settings().notifications
    except ScheduleSettingsError as exc:
        typer.echo(json.dumps({"sent": False, "error": str(exc)}, ensure_ascii=False))
        raise typer.Exit(2) from exc
    notifier = default_notifier(settings)
    if isinstance(notifier, NullNotifier):
        why = "off" if not settings.desktop else "unsupported"
        typer.echo(json.dumps({"sent": False, "why": why}))
        return
    try:
        notifier.send(
            "QuestionMe",
            tr("Notifications work. New questions will appear like this."),
            subtitle=tr("Test notification, {time}", time=datetime.now().strftime("%H:%M")),
        )
    except NotifyError as exc:
        typer.echo(json.dumps({"sent": False, "error": str(exc)}, ensure_ascii=False))
        raise typer.Exit(1) from exc
    via = getattr(notifier, "last_via", None) or "osascript"
    typer.echo(json.dumps({"sent": True, "via": via}))


__all__ = ["KINDS", "Action", "Group", "Item", "apply", "catalog", "find", "parse", "report"]
