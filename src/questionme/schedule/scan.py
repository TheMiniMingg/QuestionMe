"""Scan: list what QuestionMe can see, so you can pick what to watch.

``questionme scan`` (and Scan in the Mac app's Watching, and the web page's Scan page) lists
everything QuestionMe may read, grouped by where it comes from:

* **folders**: each allowed folder, and the project folders inside it (a folder holding
  ``.git``, a README or a project file such as ``pyproject.toml``), two levels down at most;
* **git**: the local git repositories you allowed;
* **github**: the GitHub repositories you allowed and, when a GitHub token is stored, the
  other repositories that token can read (not allowed yet: picking one allows it);
* **web**: the home page of each allowed website, and pages reviewed before;
* **tools**: each connected tool server (MCP), as a whole;
* the private add-on's groups, only where it is offered (``mingstreet.offered()``): its Top
  Picks, the open positions in its book and its strategy engines;
* **trades**: when trade reading is on, the broker sources it reads. They are shown for
  information only: every new trade is already checked by itself, with no model.

Every row says whether it is watched already, was reviewed before, or is new, and about
what one of its reviews costs: its own past reviews when it has some, else the spread of
your recent reviews (or a review's typical use at your model's price), never above the limit
for scheduled reviews (a watched target's reviews are scheduled ones).

Scanning makes no model call and changes nothing. It reads lists only: folder names on this
computer and, unless ``offline``, GitHub's list of repositories and the add-on's lists of
picks, positions and engines. Nothing is watched until you pick it (:func:`watch_picks`),
which lets QuestionMe read the item when it could not yet (as ``questionme allow`` does)
and watches it (as ``questionme watch`` does).
"""

from __future__ import annotations

import asyncio
import contextlib
import os
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import ROUND_UP, Decimal
from pathlib import Path
from typing import Any

from questionme.i18n import N_, list_sep, tr
from questionme.schemas import ReviewDepth, ReviewStatus, Target, utcnow
from questionme.schemas.target import normalize_locator

#: Folders listed per allowed folder (the folder itself, then project folders inside it).
MAX_PER_ROOT = 40
#: How deep inside an allowed folder project folders are looked for.
PROJECT_DEPTH = 2
#: Folders looked into per allowed folder, so a huge home folder never stalls a scan.
MAX_DIRS_LOOKED = 2000
#: Repositories listed from a GitHub token, most recently pushed first (archived ones and
#: ones listed already left out), out of at most :data:`GITHUB_READ` read.
MAX_GITHUB = 60
GITHUB_READ = 200
#: Rows per group for targets reviewed or watched before that no list names.
MAX_KNOWN = 40
MAX_TOP_PICKS = 20
MAX_POSITIONS = 40
MAX_ENGINES = 25
#: Items one pick may watch at once.
MAX_PICKS = 400
#: Saturday reviews in a month, on average (52 weeks / 12 months, to two places: the Mac
#: app multiplies by the same number from the JSON, so both show the same dollars).
WEEKLY_PER_MONTH = Decimal("4.33")
#: A file or folder whose name says the folder holds a project.
PROJECT_MARKERS = (
    ".git",
    "pyproject.toml",
    "setup.py",
    "requirements.txt",
    "package.json",
    "Cargo.toml",
    "go.mod",
    "Gemfile",
    "pom.xml",
    "build.gradle",
    "Package.swift",
    "README.md",
    "README.rst",
    "README.txt",
    "README",
)
#: Locator kinds a scan lists and a pick may watch.
WATCHABLE = ("file:", "git:", "github:", "https://", "mcp:", "mingstreet:")
CENT = Decimal("0.01")

#: Group ids, in the order they are shown.
GROUPS = (
    "folders",
    "git",
    "github",
    "web",
    "tools",
    "picks",
    "positions",
    "engines",
    "trades",
)


@dataclass
class ScanItem:
    """One thing QuestionMe can see. Plain data (names and facts, no sentences), so the
    command line, the web page and the Mac app word it each in their own language."""

    locator: str
    name: str
    kind: str
    """``folder``, ``file``, ``git``, ``github``, ``web``, ``tools``, ``pick``,
    ``position``, ``engine`` or ``trades``."""
    where: str | None = None
    """The folder's path or the page's address, as a person reads it."""
    allowed: bool = True
    """QuestionMe may read it now; picking one that is not lets it (as ``allow`` does)."""
    watchable: bool = True
    """False for rows shown for information only (trade sources)."""
    state: str = "new"
    """``watched``, ``reviewed`` (before, not watched) or ``new``."""
    target_id: str | None = None
    facts: dict[str, Any] = field(default_factory=dict)
    """A few data-only facts for the row: ``git`` (a folder is a git repository),
    ``private``, ``side``, ``trades``, ``open``, ``broker``, ``paper``..."""
    last_review_at: datetime | None = None
    last_review_usd: Decimal | None = None
    cost_low: Decimal | None = None
    cost_high: Decimal | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "locator": self.locator,
            "name": self.name,
            "kind": self.kind,
            "where": self.where,
            "allowed": self.allowed,
            "watchable": self.watchable,
            "state": self.state,
            "target_id": self.target_id,
            "facts": self.facts,
            "last_review_at": None
            if self.last_review_at is None
            else self.last_review_at.isoformat(),
            "last_review_usd": _money_text(self.last_review_usd),
            "cost_low": _money_text(self.cost_low),
            "cost_high": _money_text(self.cost_high),
        }


@dataclass
class ScanGroup:
    id: str
    items: list[ScanItem] = field(default_factory=list)
    error: str | None = None
    """Why the group could not be read (English, as the source said it)."""
    more: int = 0
    """Items left out over the group's cap."""
    read: bool = False
    """Its list was read from its source in this scan (the add-on's groups)."""

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "items": [i.as_dict() for i in self.items],
            "error": self.error,
            "more": self.more,
        }


@dataclass
class Costs:
    """What one watched review costs, and the limits that hold it."""

    review_low: Decimal | None
    review_high: Decimal | None
    basis: str
    """``history`` (your recent reviews), ``typical`` (a review's typical use at your
    model's price), ``guess`` (the same at a guessed price for an unknown model) or ``none``
    (no model is set up yet, so no cost is known)."""
    history_count: int
    scheduled_cap: Decimal | None
    review_cap: Decimal | None
    monthly_cap: Decimal | None
    month_spent: Decimal
    reviews_per_day: int | None = None
    """The limit on scheduled reviews queued in a day: the Saturday review of more watched
    targets than this leaves the rest unreviewed that week."""
    watched_weekly: int = 0
    """Targets in the Saturday review now."""

    def as_dict(self) -> dict[str, Any]:
        return {
            "review_low": _money_text(self.review_low),
            "review_high": _money_text(self.review_high),
            "basis": self.basis,
            "history_count": self.history_count,
            "scheduled_cap": _money_text(self.scheduled_cap),
            "review_cap": _money_text(self.review_cap),
            "monthly_cap": _money_text(self.monthly_cap),
            "month_spent": _money_text(self.month_spent),
            "weekly_per_month": f"{WEEKLY_PER_MONTH:.2f}",
            "reviews_per_day": self.reviews_per_day,
            "watched_weekly": self.watched_weekly,
        }


@dataclass
class ScanResult:
    groups: list[ScanGroup]
    costs: Costs
    scanned_at: datetime
    offline: bool

    @property
    def items(self) -> list[ScanItem]:
        return [i for g in self.groups for i in g.items]

    def pickable(self) -> list[ScanItem]:
        """Rows that can be picked: watchable and not watched yet, in the order shown."""
        return [i for i in self.items if i.watchable and i.state != "watched"]

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": 1,
            "scanned_at": self.scanned_at.isoformat(),
            "offline": self.offline,
            "groups": [g.as_dict() for g in self.groups],
            "costs": self.costs.as_dict(),
        }


def _money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_UP)


def _money_text(value: Decimal | None) -> str | None:
    return None if value is None else f"{_money(value):.2f}"


def month_range(items: Iterable[ScanItem]) -> tuple[Decimal, Decimal]:
    """About what the Saturday reviews of ``items`` cost in a month, low and high."""
    low = high = Decimal(0)
    for item in items:
        if item.cost_low is not None and item.cost_high is not None:
            low += item.cost_low * WEEKLY_PER_MONTH
            high += item.cost_high * WEEKLY_PER_MONTH
    return _money(low), _money(high)


# --------------------------------------------------------------------------------------
# The scan
# --------------------------------------------------------------------------------------

GitHubLister = Callable[[], Awaitable[list[dict[str, Any]]]]
"""Lists the repositories the stored GitHub token can read (``full_name``, ``private``,
``pushed_at``, ``archived``)."""
McpFetchAll = Callable[[Sequence[str]], Awaitable[list[Any]]]
"""Reads MCP locators, like :meth:`ConnectorRegistry.fetch_all`."""


async def scan(
    base: Path,
    settings: Any,
    *,
    offline: bool = False,
    github_lister: GitHubLister | None = None,
    mcp_fetch_all: McpFetchAll | None = None,
) -> ScanResult:
    """Everything QuestionMe can see now (see the module docstring). Makes no model call
    and changes nothing."""
    from questionme.connectors.registry import build_registry, connector_settings
    from questionme.onboarding import mingstreet as ms
    from questionme.store import Store

    conn = connector_settings(settings)
    try:
        registry = build_registry(conn, secrets=_secret_lookup()) if conn is not None else None
    except Exception:
        registry = None

    def readable(locator: str) -> bool:
        return registry is not None and registry.can_read(locator)

    groups = {g: ScanGroup(g) for g in GROUPS}
    if conn is not None:
        _folders(groups["folders"], conn.files_roots, readable)
        _git(groups["git"], conn.git_repos, readable, groups["folders"].items)
        _github_allowed(groups["github"], conn.github_repos, readable)
        _web(groups["web"], conn.web_domains, readable)
        _tools(groups["tools"], conn.mcp_servers)
    _trades(groups["trades"], settings)

    online: list[Awaitable[None]] = []
    if not offline and conn is not None:
        token_name = conn.github_token_secret
        lister = github_lister
        if lister is None and token_name:
            lister = _token_lister(token_name, conn.github_allow_write_scoped_token)
        if lister is not None:
            online.append(_github_token_repos(groups["github"], lister, readable))
        if ms.offered(settings) and ms.current(settings) is not None:
            fetch_all = mcp_fetch_all
            if fetch_all is None and registry is not None:
                fetch_all = registry.fetch_all
            if fetch_all is not None:
                online.append(_mingstreet(groups, fetch_all))
    if online:
        await asyncio.gather(*online)

    addon_read = [
        g for g in ("picks", "positions", "engines") if groups[g].error is None and groups[g].read
    ]
    for group in groups.values():
        for item in group.items:
            # One spelling per target, as targets keep it (no trailing slash).
            item.locator = normalize_locator(item.locator)
    with Store.open(base) as store:
        _known_targets(store, groups, settings, readable, addon_read)
        costs = _costs(store, base, settings)
        _states_and_costs(store, groups, costs)
    shown = [groups[g] for g in GROUPS if groups[g].items or groups[g].error]
    return ScanResult(groups=shown, costs=costs, scanned_at=utcnow(), offline=offline)


def _secret_lookup() -> Callable[[str], str | None]:
    """Secrets from the keychain as well as the environment, as reviews read them."""

    def lookup(name: str) -> str | None:
        try:
            from questionme.config.secrets import SecretStore

            return SecretStore().lookup(name) or None
        except Exception:
            return None

    return lookup


# -- folders and repositories on this computer ------------------------------------------


def _folder_item(path: Path, readable: Callable[[str], bool]) -> ScanItem:
    """A folder or file as a row: its locator is the one ``questionme review <path>`` would
    use (``git:`` for a folder holding ``.git``), unless only the plain ``file:`` one is
    allowed, so a folder you allowed never shows as not allowed."""
    from questionme.connectors.files import file_locator
    from questionme.connectors.locators import to_locator

    locator = to_locator(str(path))
    plain = file_locator(path)
    is_git = locator.startswith("git:")
    if not readable(locator) and readable(plain):
        locator = plain
    kind = "file" if path.is_file() else "folder"
    return ScanItem(
        locator=locator,
        name=path.name or str(path),
        kind="git" if locator.startswith("git:") else kind,
        where=_home_short(path),
        allowed=readable(locator),
        facts={"git": True} if is_git else {},
    )


def _home_short(path: Path) -> str:
    home = str(Path.home())
    text = str(path)
    if text == home:
        return "~"
    if text.startswith(home + os.sep):
        return "~" + text[len(home) :]
    return text


def _is_project(path: Path) -> bool:
    return any((path / marker).exists() for marker in PROJECT_MARKERS)


def _skip_dir(name: str) -> bool:
    from questionme.connectors.files import SKIP_DIRS, is_secret_name

    return name.startswith(".") or name.lower() in _lower(SKIP_DIRS) or is_secret_name(name)


_LOWERED: dict[int, frozenset[str]] = {}


def _lower(names: Iterable[str]) -> frozenset[str]:
    key = id(names)
    if key not in _LOWERED:
        _LOWERED[key] = frozenset(n.lower() for n in names)
    return _LOWERED[key]


def project_folders(root: Path, *, depth: int = PROJECT_DEPTH) -> tuple[list[Path], int]:
    """Project folders inside ``root``, ``depth`` levels down at most, without looking into
    a project once found, nor into hidden, skipped or secret-looking folders, nor through
    links. Returns (folders, how many more were left out over :data:`MAX_PER_ROOT`)."""
    found: list[Path] = []
    more = 0
    looked = 0
    level = [root]
    for _ in range(depth):
        nxt: list[Path] = []
        for folder in level:
            try:
                entries = sorted(os.scandir(folder), key=lambda e: e.name.lower())
            except OSError:
                continue
            for entry in entries:
                looked += 1
                if looked > MAX_DIRS_LOOKED:
                    return found, more
                try:
                    if not entry.is_dir(follow_symlinks=False) or _skip_dir(entry.name):
                        continue
                except OSError:
                    continue
                path = Path(entry.path)
                if _is_project(path):
                    if len(found) < MAX_PER_ROOT - 1:  # one place is the root's own
                        found.append(path)
                    else:
                        more += 1
                else:
                    nxt.append(path)
        level = nxt
    return found, more


def _folders(group: ScanGroup, roots: Sequence[str], readable: Callable[[str], bool]) -> None:
    seen: set[str] = set()
    for raw in roots:
        root = Path(raw).expanduser()
        try:
            root = root.resolve()
            exists = root.exists()
        except OSError:
            exists = False
        if not exists:
            continue
        item = _folder_item(root, readable)
        if item.locator not in seen:
            seen.add(item.locator)
            group.items.append(item)
        if root.is_dir():
            inside, more = project_folders(root)
            group.more += more
            for path in inside:
                sub = _folder_item(path, readable)
                if sub.locator not in seen:
                    seen.add(sub.locator)
                    group.items.append(sub)


def _git(
    group: ScanGroup,
    repos: Sequence[str],
    readable: Callable[[str], bool],
    listed: Iterable[ScanItem] = (),
) -> None:
    """The local git repositories you allowed, but not one the folders already list (as
    ``git:``, or as ``file:`` inside an allowed folder)."""
    from questionme.connectors.git import git_locator

    paths = {i.locator.split(":", 1)[1] for i in listed}
    for raw in repos:
        path = Path(raw).expanduser()
        with contextlib.suppress(OSError):
            path = path.resolve()
        locator = git_locator(path)
        if str(path) in paths:
            continue
        paths.add(str(path))
        group.items.append(
            ScanItem(
                locator=locator,
                name=path.name or str(path),
                kind="git",
                where=_home_short(path),
                allowed=readable(locator),
                facts={"git": True},
            )
        )


# -- GitHub ---------------------------------------------------------------------------


def _github_item(full_name: str, readable: Callable[[str], bool], **facts: Any) -> ScanItem:
    locator = f"github:{full_name}"
    return ScanItem(
        locator=locator,
        name=full_name,
        kind="github",
        where=f"github.com/{full_name}",
        allowed=readable(locator),
        facts={k: v for k, v in facts.items() if v is not None},
    )


def _github_allowed(
    group: ScanGroup, repos: Sequence[str], readable: Callable[[str], bool]
) -> None:
    for name in repos:
        name = name.strip()
        if name.count("/") == 1:
            group.items.append(_github_item(name, readable))


def _token_lister(secret_name: str, allow_write_scoped: bool) -> GitHubLister | None:
    from questionme.connectors.github import GitHubConnector

    token = _secret_lookup()(secret_name)
    if not token:
        return None
    reader = GitHubConnector([], token=lambda: token, allow_write_scoped_token=allow_write_scoped)

    async def lister() -> list[dict[str, Any]]:
        return await reader.account_repos(limit=GITHUB_READ)

    return lister


async def _github_token_repos(
    group: ScanGroup, lister: GitHubLister, readable: Callable[[str], bool]
) -> None:
    try:
        repos = await lister()
    except Exception as exc:
        group.error = _short_error(exc)
        return
    have = {i.locator.lower() for i in group.items}
    added = 0
    for repo in repos:
        name = str(repo.get("full_name") or "")
        if name.count("/") != 1 or f"github:{name}".lower() in have or repo.get("archived"):
            continue
        have.add(f"github:{name}".lower())
        if added >= MAX_GITHUB:
            group.more += 1
            continue
        added += 1
        group.items.append(_github_item(name, readable, private=bool(repo.get("private"))))


# -- websites and tool servers -----------------------------------------------------------


def _web(group: ScanGroup, domains: Sequence[str], readable: Callable[[str], bool]) -> None:
    for raw in domains:
        domain = raw.strip().lower().rstrip(".")
        if not domain or domain.startswith("*."):
            continue  # a wildcard names many sites, not one page
        locator = f"https://{domain}"
        if not readable(locator):
            continue  # one the web reader refuses (an IP address): watching it reads nothing
        group.items.append(ScanItem(locator=locator, name=domain, kind="web", where=domain))


def _tools(group: ScanGroup, servers: Sequence[Any]) -> None:
    from questionme.connectors.mcp_client import mcp_locator
    from questionme.connectors.mingstreet import SERVER_NAME as ADDON_SERVER

    for server in servers:
        if server.name == ADDON_SERVER:
            continue  # the add-on's server has groups of its own (where it is offered)
        group.items.append(
            ScanItem(
                locator=mcp_locator(server.name),
                name=server.name,
                kind="tools",
                watchable=bool(server.allowed_tools),  # with none allowed, it reads nothing
                facts={"tools": len(server.allowed_tools)},
            )
        )


# -- the add-on's lists (only where it is offered) ------------------------------------


async def _mingstreet(groups: dict[str, ScanGroup], fetch_all: McpFetchAll) -> None:
    from questionme.connectors.mcp_client import mcp_locator
    from questionme.connectors.mingstreet import SERVER_NAME, TARGET_SCHEME

    reads = [
        mcp_locator(SERVER_NAME, "get_top_picks", {"max_items": MAX_TOP_PICKS}),
        mcp_locator(SERVER_NAME, "get_book_exposure"),
        mcp_locator(
            SERVER_NAME,
            "get_feature",
            {"feature_id": "engines", "path": "compare", "max_items": MAX_ENGINES},
        ),
    ]
    try:
        outcomes = await fetch_all(reads)
    except Exception as exc:
        for g in ("picks", "positions", "engines"):
            groups[g].error = _short_error(exc)
        return
    for gid, outcome in zip(("picks", "positions", "engines"), outcomes, strict=True):
        group = groups[gid]
        item = getattr(outcome, "item", None)
        if item is None:
            group.error = str(getattr(outcome, "error", None) or "could not read")[:300]
            continue
        data = item.data.get("results") if isinstance(item.data, dict) else None
        group.read = True
        try:
            if gid == "picks":
                _picks(group, data, TARGET_SCHEME)
            elif gid == "positions":
                _positions(group, data, TARGET_SCHEME)
            else:
                _engines(group, data, TARGET_SCHEME)
        except (TypeError, ValueError, AttributeError):
            group.items.clear()
            group.error = "the answer had an unexpected shape"


def _symbol(value: object) -> str | None:
    from questionme.connectors.mingstreet import parse_target

    text = str(value or "").strip().upper().lstrip("$")
    try:
        parse_target(f"mingstreet:stock/{text}")
    except ValueError:
        return None
    return text


def _picks(group: ScanGroup, data: Any, scheme: str) -> None:
    if not isinstance(data, dict):
        raise ValueError("no picks")
    rows = data.get("picks")
    if not isinstance(rows, list):
        raise ValueError("no picks")
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        sym = _symbol(row.get("symbol"))
        if sym is None or sym in seen:
            continue
        seen.add(sym)
        side = str(row.get("side") or "").lower()
        facts: dict[str, Any] = {}
        if side in ("call", "put", "shares"):
            facts["side"] = side
        if isinstance(row.get("group"), str):
            facts["group"] = str(row["group"])[:20]
        group.items.append(
            ScanItem(
                locator=f"{scheme}top_pick/{sym}",
                name=f"Top Pick {sym} {facts.get('side', '')}".strip(),
                kind="pick",
                facts=facts,
            )
        )
    extra = data.get("total_picks")
    if isinstance(extra, int) and extra > len(seen):
        group.more = extra - len(seen)


def _positions(group: ScanGroup, data: Any, scheme: str) -> None:
    if not isinstance(data, dict):
        raise ValueError("no book")
    rows = data.get("by_stock")
    if not isinstance(rows, list):
        raise ValueError("no book")
    for row in rows:
        if not isinstance(row, dict):
            continue
        sym = _symbol(row.get("symbol"))
        if sym is None:
            continue
        if len(group.items) >= MAX_POSITIONS:
            group.more += 1
            continue
        raw = row.get("trades")
        trades: list[Any] = raw if isinstance(raw, list) else []
        engines = sorted(
            {str(t.get("made_by"))[:40] for t in trades if isinstance(t, dict) and t.get("made_by")}
        )
        group.items.append(
            ScanItem(
                locator=f"{scheme}position/{sym}",
                name=f"Position {sym}",
                kind="position",
                facts={"trades": len(trades), "engines": engines[:5]},
            )
        )


def _engines(group: ScanGroup, data: Any, scheme: str) -> None:
    from questionme.connectors.mingstreet import parse_target

    if isinstance(data, dict):
        data = data.get("compare")
    if not isinstance(data, list):
        raise ValueError("no engines")
    for row in data:
        if not isinstance(row, dict):
            continue  # "...N more items" notes from a cut list
        key = str(row.get("id") or "")
        try:
            parse_target(f"{scheme}engine/{key}")
        except ValueError:
            continue
        name = str(row.get("name") or key)[:60]
        facts: dict[str, Any] = {}
        if isinstance(row.get("open"), int):
            facts["open"] = row["open"]
        if row.get("paused") is True or row.get("switchedOff") is True:
            facts["off"] = True
        group.items.append(
            ScanItem(
                locator=f"{scheme}engine/{key}", name=f"Engine {name}", kind="engine", facts=facts
            )
        )


# -- trade sources (information only) ------------------------------------------------


def _trades(group: ScanGroup, settings: Any) -> None:
    try:
        sources = settings.trade_settings().active_sources()
    except Exception:
        return
    for source in sources:
        kind = str(source.kind)
        facts: dict[str, Any] = {"broker": kind}
        if kind == "webull_mcp":
            facts["paper"] = bool(getattr(source, "webull_paper", False))
        elif kind == "alpaca_api":
            facts["paper"] = bool(getattr(source, "paper", False))
        group.items.append(
            ScanItem(
                locator=f"trades:{source.name}",
                name=source.name,
                kind="trades",
                watchable=False,
                facts=facts,
            )
        )


# -- what you already have: targets, their reviews, and costs ------------------------


def _group_for(locator: str) -> str | None:
    if locator.startswith("file:"):
        return "folders"
    if locator.startswith("git:"):
        return "git"
    if locator.startswith("github:"):
        return "github"
    if locator.startswith("https://"):
        return "web"
    if locator.startswith("mcp:"):
        return "tools"
    if locator.startswith("mingstreet:top_pick/"):
        return "picks"
    if locator.startswith("mingstreet:position/"):
        return "positions"
    if locator.startswith("mingstreet:engine/"):
        return "engines"
    return None


def _known_targets(
    store: Any,
    groups: dict[str, ScanGroup],
    settings: Any,
    readable: Callable[[str], bool],
    addon_read: Iterable[str] = (),
) -> None:
    """Targets reviewed or watched before that the lists above did not show (a page, a
    file, a pull request...), each in its group. The add-on's are shown only where it is
    offered; one gone from a list that was read now (a pick that closed) only if it is
    watched."""
    from questionme.onboarding import mingstreet as ms
    from questionme.schedule.watch import watch_settings

    addon = ms.offered(settings)
    addon_read = set(addon_read)
    shown = {i.locator for g in groups.values() for i in g.items}
    known: dict[str, int] = {}
    for target in store.targets.find(order_by="updated_at", descending=True, limit=500):
        gid = _group_for(target.locator)
        if gid is None or target.locator in shown:
            continue
        if target.locator.startswith("mingstreet:") and not addon:
            continue
        if gid in addon_read and watch_settings(target) is None:
            continue  # gone from the add-on's list (a pick that closed): not worth a row
        if not store.reviews.find(target_id=target.id, limit=1) and watch_settings(target) is None:
            continue  # created, never reviewed nor watched
        if known.get(gid, 0) >= MAX_KNOWN:
            groups[gid].more += 1
            continue
        known[gid] = known.get(gid, 0) + 1
        allowed = readable(target.locator) or target.locator.startswith("mingstreet:")
        where: str | None = None
        kind = "file"
        if gid == "folders":
            path = Path(target.locator.removeprefix("file:"))
            where = _home_short(path)
            with contextlib.suppress(OSError):
                kind = "folder" if path.is_dir() else "file"
        elif gid == "web":
            where = target.locator.removeprefix("https://")
        item = ScanItem(
            locator=target.locator,
            name=display_name(target),
            kind={
                "folders": kind,
                "web": "web",
                "github": "github",
                "git": "git",
                "tools": "tools",
                "picks": "pick",
                "positions": "position",
                "engines": "engine",
            }[gid],
            where=where,
            allowed=allowed,
        )
        shown.add(target.locator)
        groups[gid].items.append(item)


def display_name(target: Target) -> str:
    """A target's name as lists show it (a repository as owner/repo, a folder by its own
    name), as the Mac app shows it."""
    from questionme.interfaces.cli.commands.app_state import _short_name

    return _short_name(target.short_name, target.locator)


def _targets_by_locator(store: Any) -> dict[str, list[Target]]:
    out: dict[str, list[Target]] = {}
    for target in store.targets.find(order_by="updated_at", descending=True, limit=2000):
        out.setdefault(target.locator, []).append(target)
    return out


def _done_costs(store: Any, target_id: str | None = None, limit: int = 20) -> list[Any]:
    rows = store.reviews.find(
        **({"target_id": target_id} if target_id else {}),
        status=ReviewStatus.DONE.value,
        order_by="created_at",
        descending=True,
        limit=200,
    )
    return [r for r in rows if r.budget_used.cost_usd > 0][:limit]


def _costs(store: Any, base: Path, settings: Any) -> Costs:
    from questionme.models.client import month_start
    from questionme.models.costs import spend_by_model, total
    from questionme.schedule.settings import ScheduleSettingsError, load_schedule_settings
    from questionme.schedule.watch import watch_settings

    try:
        schedule = load_schedule_settings(base)
        scheduled_cap: Decimal | None = schedule.review_cost_usd
        per_day: int | None = schedule.max_reviews_per_day
    except ScheduleSettingsError:
        scheduled_cap = per_day = None
    weekly = 0
    for target in store.targets.find(limit=5000):
        ws = watch_settings(target)
        if ws is not None and ws.weekly:
            weekly += 1
    spend = settings.spend
    review_cap = spend.per_review_usd
    low, high, basis, count = review_range(store, settings)
    cap = scheduled_cap if scheduled_cap is not None else review_cap
    if cap is not None and cap > 0 and low is not None and high is not None:
        low, high = min(low, cap), min(high, cap)
    spent = total(spend_by_model(store, since=month_start(utcnow())))
    return Costs(
        review_low=None if low is None else _money(low),
        review_high=None if high is None else _money(high),
        basis=basis,
        history_count=count,
        scheduled_cap=scheduled_cap,
        review_cap=review_cap,
        monthly_cap=spend.monthly_usd,
        month_spent=spent,
        reviews_per_day=per_day,
        watched_weekly=weekly,
    )


def review_range(store: Any, settings: Any) -> tuple[Decimal | None, Decimal | None, str, int]:
    """About what one review costs, low and high, from your last finished reviews when there
    are three or more (any depth: depth changes only how many questions are shown), else a
    review's typical use at your model's price (as the preview does)."""
    from questionme.models.base import Usage
    from questionme.models.client import price_table_from
    from questionme.review.preview import MIN_HISTORY, TYPICAL_TOKENS

    past = [r.budget_used.cost_usd for r in _done_costs(store)]
    if len(past) >= MIN_HISTORY:
        return min(past), max(past), "history", len(past)
    try:
        models = settings.review_models()
    except Exception:  # no model set up yet (`questionme setup` has not run)
        return None, None, "none", len(past)
    table = price_table_from(settings)
    in_lo, in_hi, out_lo, out_hi = TYPICAL_TOKENS[ReviewDepth.QUICK]
    lows: list[Decimal] = []
    highs: list[Decimal] = []
    guessed = False
    for choice in models:
        cfg = settings.providers.get(choice.provider)
        entry, guess = table.lookup_or_fallback(
            choice.provider.value, choice.model, base_url=cfg.base_url if cfg else None
        )
        guessed = guessed or guess
        lows.append(entry.base.cost(Usage(input_tokens=in_lo, output_tokens=out_lo)))
        highs.append(entry.base.cost(Usage(input_tokens=in_hi, output_tokens=out_hi)))
    if not lows:
        return None, None, "none", len(past)
    return min(lows), max(highs), "guess" if guessed else "typical", len(past)


def _states_and_costs(store: Any, groups: dict[str, ScanGroup], costs: Costs) -> None:
    from questionme.schedule.watch import watch_settings

    by_locator = _targets_by_locator(store)
    cap = costs.scheduled_cap if costs.scheduled_cap is not None else costs.review_cap
    for group in groups.values():
        for item in group.items:
            if item.kind == "trades":
                continue  # not a target: its trades are checked by themselves
            targets = _matching(by_locator, item.locator)
            watched = next((t for t in targets if watch_settings(t) is not None), None)
            own: list[Any] = []
            for t in targets:
                own += _done_costs(store, t.id, limit=10)
            reviewed = any(store.reviews.find(target_id=t.id, limit=1) for t in targets)
            chosen = watched or (targets[0] if targets else None)
            item.target_id = chosen.id if chosen else None
            item.state = "watched" if watched else "reviewed" if reviewed else "new"
            if own:
                own.sort(key=lambda r: r.finished_at or r.created_at, reverse=True)
                last = own[0]
                item.last_review_at = last.finished_at or last.created_at
                item.last_review_usd = last.budget_used.cost_usd
                spent = [r.budget_used.cost_usd for r in own]
                low, high = min(spent), max(spent)
                if cap is not None and cap > 0:
                    low, high = min(low, cap), min(high, cap)
                item.cost_low, item.cost_high = _money(low), _money(high)
            else:
                item.cost_low, item.cost_high = costs.review_low, costs.review_high
            if chosen is not None and item.state != "new":
                with contextlib.suppress(Exception):
                    last_any = store.reviews.find(
                        target_id=chosen.id, order_by="created_at", descending=True, limit=1
                    )
                    if last_any and item.last_review_at is None:
                        r = last_any[0]
                        item.last_review_at = r.finished_at or r.started_at or r.created_at


def _matching(by_locator: dict[str, list[Target]], locator: str) -> list[Target]:
    """Targets for ``locator``, and for the other spelling of the same folder (``git:``
    and ``file:``), so a folder reviewed as one is known as the other."""
    out = list(by_locator.get(locator, []))
    if locator.startswith("git:"):
        out += by_locator.get("file:" + locator[4:], [])
    elif locator.startswith("file:"):
        out += by_locator.get("git:" + locator[5:], [])
    return out


def _short_error(exc: BaseException) -> str:
    from questionme.connectors.base import ConnectorError

    if isinstance(exc, ConnectorError):
        return str(exc)[:300]
    return f"unexpected {type(exc).__name__}"


# --------------------------------------------------------------------------------------
# Picking: watch what you chose
# --------------------------------------------------------------------------------------


@dataclass
class Picked:
    locator: str
    target_id: str | None = None
    name: str | None = None
    allowed_now: bool = False
    """QuestionMe was allowed to read it just now (it could not before)."""
    already: bool = False
    """It was watched already; its watch options are kept."""
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "locator": self.locator,
            "target_id": self.target_id,
            "name": self.name,
            "allowed_now": self.allowed_now,
            "already": self.already,
            "error": self.error,
        }


def _name_for(locator: str) -> str | None:
    """A readable name for an add-on target, as its own jobs name them."""
    rest = locator.removeprefix("mingstreet:")
    kind, _, key = rest.partition("/")
    return {
        "top_pick": f"Top Pick {key}",
        "position": f"Position {key}",
        "engine": f"Engine {key}",
    }.get(kind)


def watch_options(locator: str) -> Any:
    """How a pick is watched: a quick review when it changes and a deeper one on Saturdays,
    except the add-on's items. Their numbers move with every build of the site several
    times a trading day, so a change review would run every few hours, and the add-on's own
    sweeps already queue a review for each new trade, call or rule change: they get the
    Saturday review only (Options… on the row changes that)."""
    from questionme.schedule.watch import WatchSettings

    return WatchSettings(changes=not locator.startswith("mingstreet:"))


def watch_picks(base: Path, settings: Any, locators: Sequence[str]) -> list[Picked]:
    """Watch each of ``locators`` (picked from a scan): let QuestionMe read it first when it
    could not (``questionme allow``), then watch it with the usual options (a quick review
    when it changes, a deeper one on Saturdays). One already watched keeps its options.
    Makes no model call."""
    from questionme.connectors.registry import build_registry, connector_settings
    from questionme.interfaces.cli.commands.app_state import AllowError, allow_target
    from questionme.interfaces.cli.commands.review import allowlist_entry
    from questionme.onboarding import mingstreet as ms
    from questionme.review.service import normalize_locator as to_locator
    from questionme.review.service import resolve_target
    from questionme.schedule.watch import watch, watch_settings
    from questionme.schemas.target import normalize_locator as target_locator
    from questionme.store import Store

    out: list[Picked] = []
    addon = ms.offered(settings)
    conn = connector_settings(settings)
    with Store.open(base) as store:
        for raw in locators:
            locator = target_locator(to_locator(raw))
            picked = Picked(locator)
            out.append(picked)
            if not locator.startswith(WATCHABLE) or (
                locator.startswith("mingstreet:") and not addon
            ):
                picked.error = "QuestionMe cannot watch this kind"
                continue
            if locator.startswith("mingstreet:"):
                try:
                    from questionme.connectors.mingstreet import parse_target

                    parse_target(locator)
                except ValueError as exc:
                    picked.error = str(exc)
                    continue
            elif allowlist_entry(locator) is not None:
                try:
                    registry = build_registry(conn) if conn is not None else None
                    readable = registry is not None and registry.can_read(locator)
                except Exception:
                    readable = False
                if not readable:
                    try:
                        found = allow_target(locator)
                    except AllowError as exc:
                        picked.error = str(exc.args[0])
                        continue
                    picked.allowed_now = bool(found.get("added"))
                    locator = picked.locator = target_locator(str(found["locator"]))
                    from questionme.config.settings import load_settings

                    conn = connector_settings(load_settings(base))
            elif locator.startswith("mcp:"):
                servers = {s.name: s for s in conn.mcp_servers} if conn is not None else {}
                server = locator.removeprefix("mcp:").split("/", 1)[0].split("?", 1)[0]
                if server not in servers:
                    picked.error = f"no connected tool server named {server!r}"
                    continue
                if not servers[server].allowed_tools:
                    picked.error = f"{server!r} allows no tools, so a review of it reads nothing"
                    continue
            targets = _matching(_targets_by_locator(store), locator)
            current = next((t for t in targets if watch_settings(t) is not None), None)
            if current is not None:
                picked.already = True
                picked.target_id, picked.name = current.id, display_name(current)
                continue
            target = (
                targets[0] if targets else resolve_target(store, locator, name=_name_for(locator))
            )
            target = watch(store, target, watch_options(locator))
            picked.target_id, picked.name = target.id, display_name(target)
    return out


# --------------------------------------------------------------------------------------
# Words for the rows (the command line and the web page; the Mac app has its own)
# --------------------------------------------------------------------------------------

#: Each group's heading. The add-on's are named only where it is offered (they appear only
#: there).
GROUP_TITLES: dict[str, str] = {
    "folders": N_("Folders"),
    "git": N_("Git repositories on this computer"),
    "github": N_("GitHub repositories"),
    "web": N_("Websites"),
    "tools": N_("Connected tool servers"),
    "picks": N_("Mingstreet Top Picks"),
    "positions": N_("Mingstreet open positions"),
    "engines": N_("Mingstreet strategy engines"),
    "trades": N_("Trades"),
}

#: A note under a group, where it has one (in the interface language via ``tr``).
GROUP_NOTES: dict[str, str] = {
    "trades": N_(
        "Every new trade is already checked against your plans after 12:45 and 16:45 ET, "
        "with no model, so there is nothing to pick here."
    ),
}

#: Between the parts of a row's line, in either language.
SEP = " · "

BROKERS = {
    "webull_mcp": "Webull",
    "alpaca_api": "Alpaca",
    "ibkr_flex": "Interactive Brokers",
}


def money_range(low: Decimal | None, high: Decimal | None) -> str:
    """``$0.80 to $1.00``, or ``$1.00`` when both ends are the same."""
    if low is None or high is None:
        return ""
    if _money(low) == _money(high):
        return f"${_money(low):.2f}"
    return tr("${low} to ${high}", low=f"{_money(low):.2f}", high=f"{_money(high):.2f}")


def item_detail(item: ScanItem, now: datetime | None = None) -> str:
    """What the row is, where it is, and its state, in the interface language."""
    from questionme.schedule.health import _ago

    parts: list[str] = []
    f = item.facts
    if item.kind in ("folder", "file", "git", "web", "github") and item.where:
        parts.append(item.where)
    if f.get("git"):
        parts.append(tr("git repository"))
    if item.kind == "github" and f.get("private"):
        parts.append(tr("private"))
    if item.kind == "tools":
        parts.append(tr("connected tool server, {count} tool(s) allowed", count=f.get("tools", 0)))
    if item.kind == "pick":
        parts.append(tr("in Top Picks now"))
    if item.kind in ("pick", "position", "engine") and item.state != "watched":
        parts.append(tr("watched for the Saturday review only: its numbers change every build"))
    if item.kind == "position" and f.get("trades"):
        engines = f.get("engines") or []
        line = tr("{count} open trade(s)", count=f["trades"])
        if engines:
            line += tr(" ({detail})", detail=list_sep().join(str(e) for e in engines))
        parts.append(line)
    if item.kind == "engine":
        if f.get("off"):
            parts.append(tr("paused or switched off"))
        elif isinstance(f.get("open"), int):
            parts.append(tr("{count} open trade(s)", count=f["open"]))
    if item.kind == "trades":
        broker = BROKERS.get(str(f.get("broker")), tr("export files"))
        if "paper" in f:
            broker += tr(" ({detail})", detail=tr("paper") if f["paper"] else tr("live"))
        parts.append(broker)
        return SEP.join(parts)
    if not item.watchable and item.state == "new":
        pass  # shown for information only (a tool server allowing no tools)
    elif item.state == "watched":
        parts.append(tr("watched"))
    elif item.state == "reviewed":
        when = item.last_review_at
        parts.append(
            tr("reviewed {ago}", ago=_ago((now or utcnow()) - when))
            if when is not None
            else tr("reviewed before")
        )
    else:
        parts.append(tr("new"))
    if not item.allowed:
        parts.append(tr("not allowed yet: watching it lets QuestionMe read it"))
    return SEP.join(parts)


def item_cost(item: ScanItem) -> str:
    """About what one of its reviews costs, with its last review's cost when it has one."""
    if not item.watchable or item.cost_low is None:
        return ""
    line = tr("about {cost} a review", cost=money_range(item.cost_low, item.cost_high))
    if item.last_review_usd is not None:
        line += tr(
            " ({detail})",
            detail=tr("its last review cost ${usd}", usd=f"{_money(item.last_review_usd):.2f}"),
        )
    return line


def costs_note(costs: Costs) -> str:
    """Where the costs come from and what holds them, in one paragraph."""
    if costs.basis == "none":
        return tr(
            "A watched item gets a quick review when it changes and a deeper one on "
            "Saturdays. No model is set up yet, so what a review costs is not known: "
            "questionme setup"
        )
    basis = {
        "history": tr("your last {count} reviews", count=costs.history_count),
        "typical": tr("a review's typical use at your model's price"),
        "guess": tr("a review's typical use at a guessed price for an unknown model"),
    }[costs.basis]
    out = tr(
        "A watched item gets a quick review when it changes and a deeper one on Saturdays. "
        "Costs are estimates from {basis}.",
        basis=basis,
    )
    if costs.scheduled_cap is not None:
        out += " " + tr(
            "Each of those reviews stops at ${cap} (your limit for scheduled reviews).",
            cap=f"{costs.scheduled_cap:.2f}",
        )
    if costs.monthly_cap is not None:
        out += " " + tr(
            "This month: ${spent} of your ${cap} limit.",
            spent=f"{_money(costs.month_spent):.2f}",
            cap=f"{costs.monthly_cap:.2f}",
        )
    return out


def picked_month_note(items: Sequence[ScanItem], costs: Costs | None = None) -> str:
    """About what the Saturday reviews of the picked items cost in a month, and what a limit
    would stop (:func:`picked_warnings`)."""
    low, high = month_range(items)
    out = tr(
        "{count} picked: about {cost} a month for their Saturday reviews, plus a quick review "
        "when one changes.",
        count=len(items),
        cost=money_range(low, high),
    )
    if costs is not None:
        out = " ".join([out, *picked_warnings(items, costs)])
    return out


def picked_warnings(items: Sequence[ScanItem], costs: Costs) -> list[str]:
    """What a limit would stop once ``items`` are watched too: more Saturday reviews than
    the scheduled reviews allowed in a day, or a month of them over the monthly limit."""
    out: list[str] = []
    new = [i for i in items if i.state != "watched"]
    total = costs.watched_weekly + len(new)
    if costs.reviews_per_day is not None and total > costs.reviews_per_day:
        out.append(
            tr(
                "That makes {total} Saturday reviews, over your limit of {limit} scheduled "
                "reviews a day, so some would be skipped (questionme caps set reviews-per-day).",
                total=total,
                limit=costs.reviews_per_day,
            )
        )
    _, high = month_range(new)
    if costs.monthly_cap is not None and high > costs.monthly_cap - costs.month_spent:
        out.append(
            tr(
                "Up to {cost} a month is more than is left of your ${cap} monthly limit, which "
                "stops every review when it is reached.",
                cost=money_range(high, high),
                cap=f"{costs.monthly_cap:.2f}",
            )
        )
    return out
