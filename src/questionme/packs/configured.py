"""The packs a user's reviews use: the built-in ones, their own pack folders, and the packs
and checks they turned off (Roadmap v3 operator controls: "Packs: turn on or off; edit
knowledge and checks (versioned, re-examined)").

Settings (``packs`` in settings.json, or ``questionme packs``):

* ``dirs``: folders with packs of the user's own, in the public pack format (see
  docs/packs.md). A folder is one pack (it has a ``pack.toml``) or holds packs one level
  down, like the private repo's ``packs/``. A pack whose id is a built-in one **replaces**
  it: that is how a user edits a built-in pack (copy it, change it, raise its version). Its
  exam fingerprint then covers the whole pack folder, so the topic waits for a new exam run
  after every edit. A pack with a new id **adds** checks and knowledge to its topic; that
  topic's exam stays the built-in one.
* ``off``: pack ids or single check ids reviews leave out (``FIN-BT-003``). A pack that is
  off adds no checks and no knowledge; its topic can still be questioned by open reasoning
  (to stop that too, leave the topic out: ``questionme settings set skip-domains``).

Exams, ``questionme thresholds`` and the doctor see every installed pack, including those
that are off, so turning one back on needs nothing else.
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

from questionme.packs.loader import Pack, builtin_pack_dirs, load_packs

if TYPE_CHECKING:
    from questionme.config.settings import Settings

log = logging.getLogger(__name__)


def pack_folders(folder: Path) -> list[Path]:
    """``folder`` if it is a pack, else the packs directly inside it."""
    folder = folder.expanduser()
    if (folder / "pack.toml").is_file():
        return [folder]
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if (p / "pack.toml").is_file())


def pack_id(folder: Path) -> str:
    """The id in ``folder``'s ``pack.toml`` (the folder's name if it cannot be read)."""
    import tomllib

    try:
        meta = tomllib.loads((folder / "pack.toml").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return folder.name
    return str(meta.get("id") or folder.name)


@cache
def builtin_ids() -> frozenset[str]:
    """The ids of the packs that ship with QuestionMe."""
    return frozenset(pack_id(p) for p in builtin_pack_dirs())


@cache
def _builtin_roots() -> frozenset[Path]:
    return frozenset(p.resolve() for p in builtin_pack_dirs())


def is_builtin_folder(folder: Path) -> bool:
    """Whether ``folder`` is one of the packs that ship with QuestionMe (unchanged)."""
    try:
        return folder.resolve() in _builtin_roots()
    except OSError:
        return False


@dataclass
class Installed:
    """What is installed: the packs, and the user's pack folders that could not be used."""

    packs: list[Pack]
    own: dict[str, Path] = field(default_factory=dict)
    """The user's own packs that loaded: id -> folder."""
    replaced: set[str] = field(default_factory=set)
    """Built-in pack ids a pack of the user's replaces."""
    problems: list[tuple[str, str]] = field(default_factory=list)
    """``(folder, why)`` for each folder or pack of the user's left out."""


def _first_line(exc: Exception) -> str:
    text = str(exc).strip()
    return text if len(text) <= 600 else text[:600] + "..."


def inspect_installed(user_dirs: Iterable[Path | str]) -> Installed:
    """The built-in packs (minus those the user's replace) and the user's own packs.

    A user pack that fails to load is left out with the reason, so a broken pack of the
    user's never stops reviews: the rest still load."""
    problems: list[tuple[str, str]] = []
    own: list[Path] = []
    for d in user_dirs:
        folder = Path(d).expanduser()
        found = pack_folders(folder)
        if not found:
            why = "has no pack.toml, and no folder in it has one"
            problems.append((str(d), "not found" if not folder.exists() else why))
        own += found
    seen: dict[str, Path] = {}
    unique: list[Path] = []
    for p in own:
        pid = pack_id(p)
        if pid in seen:
            why = f"pack id {pid!r} is also in {seen[pid]}; this one is left out"
            problems.append((str(p), why))
            continue
        seen[pid] = p
        unique.append(p)
    builtin = builtin_pack_dirs()
    if not unique:
        return Installed(load_packs(builtin), problems=problems)

    def dirs_with(chosen: Sequence[Path]) -> list[Path]:
        ids = {pack_id(p) for p in chosen}
        return [*(p for p in builtin if pack_id(p) not in ids), *chosen]

    try:
        packs = load_packs(dirs_with(unique))
        kept = unique
    except Exception:
        # Find the packs that break loading, one at a time, and leave only those out.
        kept = []
        for p in unique:
            try:
                load_packs(dirs_with([*kept, p]))
            except Exception as exc:
                problems.append((str(p), _first_line(exc)))
                continue
            kept.append(p)
        try:
            packs = load_packs(dirs_with(kept))
        except Exception as exc:  # pragma: no cover - each one loaded with the others kept
            problems.append((", ".join(str(p) for p in kept), _first_line(exc)))
            kept = []
            packs = load_packs(builtin)
    own_ids = {pack_id(p): p for p in kept}
    return Installed(
        packs,
        own=own_ids,
        replaced=set(own_ids) & builtin_ids(),
        problems=problems,
    )


def _settings(settings: Settings | None) -> Settings | None:
    if settings is not None:
        return settings
    try:
        from questionme.config.settings import load_settings

        return load_settings()
    except Exception:  # no or broken settings: the built-in packs
        return None


#: Packs already loaded inside :func:`loaded_once` (folders -> packs); ``None`` outside it.
_ONCE: ContextVar[dict[tuple[str, ...], list[Pack]] | None] = ContextVar(
    "questionme_packs_once", default=None
)


@contextmanager
def loaded_once() -> Iterator[None]:
    """Inside this block :func:`load_installed` reads each set of pack folders only once.
    For one short answer that asks several questions of the same packs (the Mac app's
    ``app-state --full`` read them four times, about 0.6 s each); long-running processes
    never use it, so an edited pack is always read afresh."""
    token = _ONCE.set({})
    try:
        yield
    finally:
        _ONCE.reset(token)


def load_installed(settings: Settings | None = None) -> list[Pack]:
    """Every installed pack (built-in and the user's own folders), on or off.

    A user pack that fails to load is logged and left out; ``questionme packs`` and the
    doctor show why."""
    s = _settings(settings)
    user_dirs = list(s.packs.dirs) if s is not None else []
    once = _ONCE.get()
    key = tuple(str(d) for d in user_dirs)
    if once is not None and key in once:
        return list(once[key])
    if not user_dirs:
        packs = load_packs()
    else:
        found = inspect_installed(user_dirs)
        for folder, why in found.problems:
            log.warning("pack folder %s left out: %s", folder, why)
        packs = found.packs
    if once is not None:
        once[key] = list(packs)
    return packs


def turned_off(packs: Sequence[Pack], off: Iterable[str]) -> tuple[list[Pack], list[str]]:
    """``packs`` without the packs and checks named in ``off``, and the names that match
    no pack or check (``questionme packs`` and the doctor report those)."""
    names = {n.strip() for n in off if n.strip()}
    if not names:
        return list(packs), []
    pack_ids = {p.id for p in packs}
    check_ids = {c.id for p in packs for c in p.checks()}
    unknown = sorted(n for n in names if n not in pack_ids and n.upper() not in check_ids)
    off_checks = {n.upper() for n in names} & check_ids
    out: list[Pack] = []
    for pack in packs:
        if pack.id in names:
            continue
        if off_checks & {c.id for c in pack.checks()}:
            kept = tuple(c for c in pack.checks() if c.id not in off_checks)
            pack = dataclasses.replace(pack, check_list=kept, _by_id={})
        out.append(pack)
    return out, unknown


def review_packs(
    settings: Settings | None = None, *, installed: Sequence[Pack] | None = None
) -> list[Pack]:
    """The packs a review uses: installed (``installed`` when already loaded), minus what is
    off, with the user's thresholds."""
    s = _settings(settings)
    packs = list(installed) if installed is not None else load_installed(s)
    if s is None:
        return packs
    packs, unknown = turned_off(packs, s.packs.off)
    for name in unknown:
        log.warning("pack setting skipped: no pack or check named %s", name)
    if s.thresholds:
        from questionme.packs.thresholds import with_overrides

        applied, problems = with_overrides(packs, s.thresholds)
        for problem in problems:
            log.warning("threshold setting skipped: %s", problem)
        packs = list(applied)
    return packs


def exam_packs(packs: Iterable[Pack]) -> list[Pack]:
    """The packs whose exam is their topic's current one (see
    :func:`questionme.exams.standing.current_exams`): one per topic."""
    from questionme.exams.framework import PackExam
    from questionme.exams.standing import current_exams

    rows = [p for p in packs if isinstance(p.exam(), PackExam)]
    current = {info.pack_id for info in current_exams(rows).values()}
    return [p for p in rows if p.id in current]


__all__ = [
    "Installed",
    "builtin_ids",
    "exam_packs",
    "inspect_installed",
    "is_builtin_folder",
    "load_installed",
    "loaded_once",
    "pack_folders",
    "pack_id",
    "review_packs",
    "turned_off",
]
