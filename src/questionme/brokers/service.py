"""Turning trade reading on and off, importing, syncing, checking and forgetting.

Every function that reads a trade goes through :func:`require_enabled` (or
:meth:`TradeSettings.active_sources`), so with trade reading off nothing is read: no file is
opened, no broker is contacted, no plan source is loaded. That is tested.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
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
from questionme.brokers.settings import TradeSettings, TradeSourceConfig, consent_text
from questionme.brokers.store import TradeStore, trades_dir
from questionme.config.settings import Settings, load_settings, save_settings
from questionme.schemas import utcnow

#: How far back the first read of an API source goes, and the overlap kept on later reads
#: (fills are stored by id, so reading one twice changes nothing).
FIRST_SYNC = timedelta(days=30)
OVERLAP = timedelta(days=3)
MAX_FILES_PER_SYNC = 50
EXPORT_SUFFIXES = frozenset(s for i in IMPORTERS for s in i.suffixes) | {".txt"}


class TradesDisabledError(RuntimeError):
    """Trade reading (or this source) is off; nothing was read."""


def require_enabled(trade: TradeSettings, source: str | None = None) -> TradeSourceConfig | None:
    if not trade.enabled:
        raise TradesDisabledError(
            "Trade reading is off. Turn it on for a source with `questionme trades enable` "
            "(nothing is read until you agree to what it reads)."
        )
    if source is None:
        return None
    cfg = trade.source(source)
    if cfg is None:
        raise TradesDisabledError(
            f"There is no trade source named {source!r}. Add it with `questionme trades enable`."
        )
    if not cfg.enabled:
        raise TradesDisabledError(f"The trade source {source!r} is turned off.")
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
        raise TradesDisabledError("Not turned on: reading trades needs your agreement.")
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
            raise TradesDisabledError(f"There is no trade source named {name!r}.")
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
    them. Works whether trade reading is on or off."""
    from questionme.brokers.adapters.webull_mcp import TOKEN_FOLDER, token_dir

    store = TradeStore.open(base)
    count = store.forget(name)
    folder = trades_dir(base)
    token = folder / TOKEN_FOLDER if name is None else token_dir(folder, name)
    if token.exists():
        shutil.rmtree(token, ignore_errors=True)
    return count


# --------------------------------------------------------------------------------------
# Importing and syncing
# --------------------------------------------------------------------------------------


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
        raise TradesDisabledError(f"{source} reads from {cfg.kind}; use `questionme trades sync`")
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
        run.warnings.append(f"nothing to read at {cfg.path}")
        return
    options = _options(cfg)
    for f in files:
        data = f.read_bytes() if f.stat().st_size <= 50 * 1024 * 1024 else None
        if data is None:
            run.warnings.append(f"{f.name} is over 50 MB; skipped")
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
        try:
            if cfg.kind == "file":
                _sync_files(cfg, store, run)
                continue
            last = store.state_get(cfg.name, "synced_until")
            since = (datetime.fromisoformat(str(last)) - OVERLAP) if last else now - FIRST_SYNC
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
) -> CheckRun:
    """Compare stored trades from enabled sources with plans from enabled plan sources."""
    from questionme.brokers.check import find_issues, record
    from questionme.brokers.plans import PlanContext, build_sources, load_all
    from questionme.schemas import Actor

    settings = settings or load_settings(base)
    trade = settings.trade_settings()
    require_enabled(trade)
    now = now or utcnow()
    run = CheckRun()
    names = [s.name for s in trade.active_sources()]
    # Every stored fill: a position is worked out from its first fill, so a holding bought
    # long ago and sold now is a sale of that holding, not a new short position.
    fills = TradeStore.open(base).fills(sources=names)
    run.fills = len(fills)
    sources, problems = build_sources(
        trade.active_plans(), PlanContext(fetch=fetch), factories=plan_factories
    )
    run.warnings += problems
    bundle = await load_all(sources, now - timedelta(days=trade.checks.lookback_days + 30), now)
    run.warnings += bundle.warnings
    run.plan_sources = bundle.sources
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
            }
            for s in trade.sources
        ],
        "plans": [{"name": p.name, "kind": p.kind, "enabled": p.enabled} for p in trade.plans],
        "stored_fills": counts.fills,
        "first": counts.first.isoformat() if counts.first else None,
        "last": counts.last.isoformat() if counts.last else None,
        "model_follow_up": trade.model_follow_up,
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
