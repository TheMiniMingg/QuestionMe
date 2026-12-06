"""Turning trade reading on and off, importing, syncing, checking and forgetting.

Every function that reads a trade goes through :func:`require_enabled` (or
:meth:`TradeSettings.active_sources`), so with trade reading off nothing is read: no file is
opened, no broker is contacted, no plan source is loaded. That is tested.
"""

from __future__ import annotations

import shutil
from collections import defaultdict
from collections.abc import Callable, Collection, Sequence
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from questionme.brokers.importers import (
    IMPORTERS,
    ImportFormatError,
    ImportOptions,
    ImportResult,
    import_file,
)
from questionme.brokers.importers.base import sha256
from questionme.brokers.parsing import DEFAULT_TZ
from questionme.brokers.schema import Fill
from questionme.brokers.settings import TradeSettings, TradeSourceConfig, consent_text
from questionme.brokers.store import TradeStore, trades_dir
from questionme.config.settings import Settings, load_settings, save_settings
from questionme.i18n import tr, use_language
from questionme.schemas import utcnow

#: How far back the first read of an API source goes (``first_sync_days`` on the source
#: changes it), and the overlap kept on later reads (fills are stored by id, so reading one
#: twice changes nothing).
FIRST_SYNC = timedelta(days=30)
OVERLAP = timedelta(days=3)
#: Two sources' fills this close in time (same broker, contract, side, size and price) are
#: one fill read twice, such as a Webull export and the Webull connection.
SAME_FILL_WITHIN = timedelta(minutes=2)
MAX_FILES_PER_SYNC = 50
EXPORT_SUFFIXES = frozenset(s for i in IMPORTERS for s in i.suffixes) | {".txt"}


class TradesDisabledError(RuntimeError):
    """Trade reading (or this source) is off; nothing was read."""


def require_enabled(trade: TradeSettings, source: str | None = None) -> TradeSourceConfig | None:
    if not trade.enabled:
        raise TradesDisabledError(
            tr(
                "Trade reading is off. Turn it on for a source with `questionme trades enable` "
                "(nothing is read until you agree to what it reads)."
            )
        )
    if source is None:
        return None
    cfg = trade.source(source)
    if cfg is None:
        raise TradesDisabledError(
            tr(
                "There is no trade source named {name}. Add it with `questionme trades enable`.",
                name=repr(source),
            )
        )
    if not cfg.enabled:
        raise TradesDisabledError(tr("The trade source {name} is turned off.", name=repr(source)))
    return cfg


# --------------------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------------------


def load_trade_settings(base: Path | None = None) -> TradeSettings:
    return load_settings(base).trade_settings()


def save_trade_settings(trade: TradeSettings, base: Path | None = None) -> Path:
    settings = load_settings(base)
    updated = Settings.model_validate(
        {**settings.model_dump(mode="json"), "trades": trade.model_dump(mode="json")}
    )
    return save_settings(updated, base)


def enable_source(
    source: TradeSourceConfig,
    *,
    agreed: bool,
    base: Path | None = None,
) -> TradeSettings:
    """Turn trade reading on for ``source``. ``agreed`` must be the user's answer to
    :func:`consent_text` for this source; without it nothing changes."""
    if not agreed:
        raise TradesDisabledError(tr("Not turned on: reading trades needs your agreement."))
    trade = load_trade_settings(base)
    updated = trade.with_source(source, now=utcnow())
    save_trade_settings(updated, base)
    return updated


def disable(name: str | None = None, *, base: Path | None = None) -> TradeSettings:
    """Turn one source off, or (no name) all trade reading. Stored trades are kept until
    :func:`forget`."""
    trade = load_trade_settings(base)
    if name is None:
        updated = trade.model_copy(update={"enabled": False, "last_changed": utcnow()})
    else:
        if trade.source(name) is None:
            raise TradesDisabledError(tr("There is no trade source named {name}.", name=repr(name)))
        sources = [
            s.model_copy(update={"enabled": False}) if s.name == name else s for s in trade.sources
        ]
        updated = trade.model_copy(update={"sources": sources, "last_changed": utcnow()})
    save_trade_settings(updated, base)
    return updated


def remove_source(name: str, *, base: Path | None = None) -> TradeSettings:
    trade = load_trade_settings(base)
    sources = [s for s in trade.sources if s.name != name]
    updated = trade.model_copy(update={"sources": sources, "last_changed": utcnow()})
    if not sources:
        updated = updated.model_copy(update={"enabled": False})
    save_trade_settings(updated, base)
    return updated


def forget(name: str | None = None, *, base: Path | None = None) -> int:
    """Delete stored trades and Webull sign-in tokens: one source's, or (no name) all of
    them, and the fill lists and calculation inputs the trade check kept as evidence for its
    questions (the questions stay, with the figures they quote). Works whether trade reading
    is on or off."""
    from questionme.brokers.adapters.webull_mcp import TOKEN_FOLDER, token_dir
    from questionme.brokers.check import scrub_trades
    from questionme.store import Store

    store = TradeStore.open(base)
    count = store.forget(name)
    folder = trades_dir(base)
    token = folder / TOKEN_FOLDER if name is None else token_dir(folder, name)
    if token.exists():
        shutil.rmtree(token, ignore_errors=True)
    with Store.open(base) as questions:
        scrub_trades(questions, None if name is None else {name})
    return count


def archive_holds_trade_details(path: Path) -> bool:
    """Whether the export or backup at ``path`` still holds fill lists or calculation
    inputs the trade check kept as evidence. Archives made since these were cleared from
    every archive hold none; older ones can (``forget`` cannot reach into them)."""
    import json
    import zipfile

    from questionme.brokers.check import LOCATOR_SCHEME, SCRUBBED_CALC, SCRUBBED_FILLS
    from questionme.i18n import LANGUAGES, catalog

    marks = (SCRUBBED_FILLS, SCRUBBED_CALC)
    cleared = {*marks, *(catalog(lang).get(text, text) for lang in LANGUAGES for text in marks)}
    try:
        with zipfile.ZipFile(path) as zf:
            raw = zf.read("records/evidence.jsonl").decode("utf-8", errors="replace")
    except (OSError, KeyError, zipfile.BadZipFile):
        return False
    for line in raw.splitlines():
        if LOCATOR_SCHEME not in line and "trades.compare_to_plan" not in line:
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        refs = ev.get("sources") or []
        fills = any(str(r.get("locator", "")).startswith(LOCATOR_SCHEME) for r in refs)
        calc = any(r.get("title") == "trades.compare_to_plan" for r in refs)
        if (fills or calc) and ev.get("summary") not in cleared:
            return True
    return False


def backups_with_trade_details(base: Path | None = None) -> tuple[Path | None, list[Path]]:
    """The backup folder, and the backups in it that still hold trade-check fill lists."""
    from questionme.config.settings import load_settings
    from questionme.data.backup import list_backups

    folder = load_settings(base).backup.folder
    if folder is None:
        return None, []
    folder = folder.expanduser()
    return folder, [p for _, p in list_backups(folder) if archive_holds_trade_details(p)]


# --------------------------------------------------------------------------------------
# Importing and syncing
# --------------------------------------------------------------------------------------


#: Trades-database state key: when a source was last read without an error.
READ_OK = "read_ok_at"


@dataclass
class SourceRun:
    source: str
    added: int = 0
    already: int = 0
    skipped: int = 0
    ignored: int = 0
    files: int = 0
    warnings: list[str] = field(default_factory=list)
    error: str | None = None
    last_ok: datetime | None = None
    """When this source was last read without an error, before this run (the source check
    asks again about a failure only after the source read fine since it was answered)."""


def _options(cfg: TradeSourceConfig) -> ImportOptions:
    mapping = None
    if cfg.mapping is not None:
        import tomllib

        mapping = tomllib.loads(cfg.mapping.expanduser().read_text(encoding="utf-8"))
    return ImportOptions(tz=cfg.tz or DEFAULT_TZ, account=cfg.account, mapping=mapping)


def import_into(
    source: str,
    path: Path,
    *,
    broker: str | None = None,
    dry_run: bool = False,
    base: Path | None = None,
    trade: TradeSettings | None = None,
) -> tuple[ImportResult, int, int]:
    """Read one export for an enabled source; store it unless ``dry_run``.

    Returns the import result and (added, already stored)."""
    trade = trade or load_trade_settings(base)
    cfg = require_enabled(trade, source)
    assert cfg is not None
    if cfg.kind != "file":
        raise TradesDisabledError(
            tr(
                "{source} reads from {kind}; use `questionme trades sync`",
                source=source,
                kind=cfg.kind,
            )
        )
    result = import_file(path, broker=broker or cfg.importer, options=_options(cfg))
    if dry_run:
        return result, 0, 0
    added, already = TradeStore.open(base).add(
        source,
        result.fills,
        importer=result.importer,
        file_name=result.file_name,
        sha256=result.sha256,
        skipped=len(result.skipped),
        ignored=result.ignored,
    )
    return result, added, already


def _export_files(path: Path) -> list[Path]:
    p = path.expanduser()
    if p.is_file():
        return [p]
    if not p.is_dir():
        return []
    files = [f for f in p.iterdir() if f.is_file() and f.suffix.lower() in EXPORT_SUFFIXES]
    return sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)[:MAX_FILES_PER_SYNC]


def _sync_files(cfg: TradeSourceConfig, store: TradeStore, run: SourceRun) -> None:
    assert cfg.path is not None
    files = _export_files(cfg.path)
    if not files:
        run.warnings.append(tr("nothing to read at {path}", path=cfg.path))
        return
    options = _options(cfg)
    for f in files:
        data = f.read_bytes() if f.stat().st_size <= 50 * 1024 * 1024 else None
        if data is None:
            run.warnings.append(tr("{file} is over {size} MB; skipped", file=f.name, size=50))
            continue
        if store.seen_file(cfg.name, sha256(data)):
            continue
        try:
            result = import_file(f, broker=cfg.importer, options=options)
        except ImportFormatError as exc:
            run.warnings.append(f"{f.name}: {exc}")
            continue
        added, already = store.add(
            cfg.name,
            result.fills,
            importer=result.importer,
            file_name=result.file_name,
            sha256=result.sha256,
            skipped=len(result.skipped),
            ignored=result.ignored,
        )
        run.files += 1
        run.added += added
        run.already += already
        run.skipped += len(result.skipped)
        run.ignored += result.ignored
        run.warnings += [f"{f.name}: {w}" for w in result.warnings]


async def sync(
    *,
    base: Path | None = None,
    now: datetime | None = None,
    secrets: Callable[[str], str | None] | None = None,
    trade: TradeSettings | None = None,
    only: str | None = None,
    adapter_kwargs: dict[str, Any] | None = None,
) -> list[SourceRun]:
    """Read new trades from every enabled source (or one). Nothing runs while trades are off."""
    from questionme.brokers.adapters import AdapterError, build_adapter

    trade = trade or load_trade_settings(base)
    if only is not None:
        require_enabled(trade, only)
    sources = [s for s in trade.active_sources() if only is None or s.name == only]
    if not sources:
        return []
    now = now or utcnow()
    store = TradeStore.open(base)
    lookup = secrets or default_secrets()
    runs: list[SourceRun] = []
    for cfg in sources:
        run = SourceRun(cfg.name)
        runs.append(run)
        last_ok = store.state_get(cfg.name, READ_OK)
        if isinstance(last_ok, str):
            with suppress(ValueError):
                run.last_ok = datetime.fromisoformat(last_ok)
        try:
            if cfg.kind == "file":
                _sync_files(cfg, store, run)
                store.state_set(cfg.name, READ_OK, now.isoformat())
                continue
            last = store.state_get(cfg.name, "synced_until")
            first = timedelta(days=cfg.first_sync_days) if cfg.first_sync_days else FIRST_SYNC
            since = (datetime.fromisoformat(str(last)) - OVERLAP) if last else now - first
            adapter = build_adapter(
                cfg, secrets=lookup, trades_folder=store.folder, **(adapter_kwargs or {})
            )
            result = await adapter.fetch(since, now)
            added, already = store.add(
                cfg.name,
                result.fills,
                importer=result.importer,
                skipped=len(result.skipped),
                ignored=result.ignored,
            )
            run.added, run.already = added, already
            run.skipped, run.ignored = len(result.skipped), result.ignored
            run.warnings += result.warnings
            store.state_set(cfg.name, "synced_until", now.isoformat())
            store.state_set(cfg.name, READ_OK, now.isoformat())
        except (AdapterError, ImportFormatError, OSError, ValueError) as exc:
            run.error = str(exc)[:300]
    return runs


def default_secrets() -> Callable[[str], str | None]:
    from questionme.config.secrets import SecretStore

    store = SecretStore()
    return store.lookup


# --------------------------------------------------------------------------------------
# Checking
# --------------------------------------------------------------------------------------


@dataclass
class CheckRun:
    report: Any = None
    """A :class:`~questionme.brokers.check.CheckReport`."""
    fills: int = 0
    plan_sources: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


async def check(
    store: Any,
    *,
    base: Path | None = None,
    now: datetime | None = None,
    fetch: Any = None,
    requested_by: Any = None,
    settings: Settings | None = None,
    plan_factories: dict[str, Any] | None = None,
    skip_sources: Collection[str] = (),
) -> CheckRun:
    """Compare stored trades from enabled sources with plans from enabled plan sources.

    ``skip_sources``: trade sources whose read failed this run; their trades wait for a run
    that reads them, so a sale the failed read missed is not taken for a missed exit. A
    configured plan source that could not be made (a plugin that is not installed) leaves
    the plans incomplete, so nothing is said to be missing from them."""
    from questionme.brokers.check import find_issues, record
    from questionme.brokers.plans import PlanContext, build_sources, load_all
    from questionme.schemas import Actor

    settings = settings or load_settings(base)
    trade = settings.trade_settings()
    require_enabled(trade)
    now = now or utcnow()
    run = CheckRun()
    names = [s.name for s in trade.active_sources() if s.name not in skip_sources]
    run.warnings += [
        tr("{source}: not checked this run (its trades could not be read)", source=n)
        for n in sorted(skip_sources)
    ]
    # Every stored fill: a position is worked out from its first fill, so a holding bought
    # long ago and sold now is a sale of that holding, not a new short position.
    trades = TradeStore.open(base)
    fills, twice = one_copy(
        [_from_source(f, name) for name in names for f in trades.fills(sources=[name])], names
    )
    if twice:
        run.warnings.append(
            tr("{count} fill(s) read by more than one source were counted once", count=twice)
        )
    run.fills = len(fills)
    sources, problems = build_sources(
        trade.active_plans(), PlanContext(fetch=fetch), factories=plan_factories
    )
    run.warnings += problems
    bundle = await load_all(sources, now - timedelta(days=trade.checks.lookback_days + 30), now)
    if problems:
        bundle.complete = False
    run.warnings += bundle.warnings
    run.plan_sources = bundle.sources
    # Questions are written in the question language (``display.question_language``).
    with use_language(settings.display.questions_in()):
        issues, calcs, positions = find_issues(fills, bundle, trade.checks, now=now)
        report = record(
            store,
            issues,
            calcs,
            requested_by=requested_by or Actor.system(),
            priorities=settings.priorities,
            max_questions=trade.checks.max_questions,
            now=now,
        )
    report.positions = positions
    run.report = report
    return run


def _from_source(fill: Fill, name: str) -> Fill:
    """The fill labelled with the trade source it was read for (``source.name``)."""
    if fill.source.name == name:
        return fill
    return fill.model_copy(update={"source": fill.source.model_copy(update={"name": name})})


def one_copy(fills: Sequence[Fill], order: Sequence[str]) -> tuple[list[Fill], int]:
    """The fills with each fill that two trade sources read (an export and an API for the
    same account) kept once: the copy from the source listed first (``source.name`` is the
    trade source). Returns the fills and how
    many copies were dropped. Fills from one source are never merged: two identical rows in
    one export are two fills."""
    rank = {name: i for i, name in enumerate(order)}
    by_source: dict[str, list[Fill]] = defaultdict(list)
    for f in fills:
        by_source[f.source.name].append(f)
    kept: list[Fill] = []
    # Fills of the sources already gone through, by what a copy must share with them.
    index: dict[tuple[Any, ...], list[Fill]] = defaultdict(list)
    dropped = 0
    for source in sorted(by_source, key=lambda n: (rank.get(n, len(rank)), n)):
        claimed: set[str] = set()
        mine: list[Fill] = []
        for f in by_source[source]:
            same = index[_fill_key(f)]
            match = next((k for k in same if k.id not in claimed and _same_time(k, f)), None)
            if match is not None:
                claimed.add(match.id)
                dropped += 1
                continue
            mine.append(f)
        for f in mine:
            index[_fill_key(f)].append(f)
        kept += mine
    return kept, dropped


def _fill_key(f: Fill) -> tuple[Any, ...]:
    return (f.broker, f.instrument.key, f.side, f.event, f.quantity, f.price)


def _same_time(a: Fill, b: Fill) -> bool:
    if a.time_known and b.time_known:
        return abs(a.executed_at - b.executed_at) <= SAME_FILL_WITHIN
    from questionme.schedule.calendar import MARKET_TZ

    return a.executed_at.astimezone(MARKET_TZ).date() == b.executed_at.astimezone(MARKET_TZ).date()


# --------------------------------------------------------------------------------------
# Status
# --------------------------------------------------------------------------------------


def status(trade: TradeSettings, base: Path | None = None) -> dict[str, Any]:
    """What ``doctor`` and ``questionme trades status`` show (no trade is read)."""
    counts = TradeStore.open(base).counts()
    return {
        "enabled": trade.enabled,
        "sources": [
            {
                "name": s.name,
                "kind": s.kind,
                "enabled": s.enabled and trade.enabled,
                "consented_at": s.consented_at.isoformat(),
                "stored": counts.sources.get(s.name, 0),
                # Which account a connection reads: Alpaca's paper account, or a Webull
                # paper trading key in Webull's test environment (None: not an API source).
                "paper": s.paper
                if s.kind == "alpaca_api"
                else s.webull_paper
                if s.kind == "webull_mcp"
                else None,
            }
            for s in trade.sources
        ],
        "plans": [{"name": p.name, "kind": p.kind, "enabled": p.enabled} for p in trade.plans],
        "stored_fills": counts.fills,
        "first": counts.first.isoformat() if counts.first else None,
        "last": counts.last.isoformat() if counts.last else None,
    }


__all__ = [
    "SourceRun",
    "TradesDisabledError",
    "check",
    "consent_text",
    "disable",
    "enable_source",
    "forget",
    "import_into",
    "load_trade_settings",
    "remove_source",
    "require_enabled",
    "status",
    "sync",
]
