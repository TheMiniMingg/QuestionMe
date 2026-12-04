"""A review's scope: the topics and files the user asked it to cover or leave out.

Roadmap v3, operator controls: "Scope: domains or files to include or skip". A review's
own scope (``questionme review --domain/--skip-domain/--only/--skip``, or ``review_target``'s
arguments in Claude) is merged with the user's standing defaults (``review.skip_domains``
and ``review.skip_paths`` in settings.json) when the review's engine is built.

* **Topics** are applied right after the target is mapped and before the exam gate, so a
  topic left out reads "left out as you asked" in the coverage line, never "not
  inspected". "Only these" topics are inspected even when the map did not pick them, as long
  as the model has passed their exams.
* **Files** are enforced at the connectors, like a source policy: a file outside the scope is
  never listed and never read, so it cannot reach a prompt. Patterns match a file's path
  inside the target (``tests/*``, ``*.ipynb``). A git diff or a GitHub pull request is read
  as one item and is not cut up by file.
"""

from __future__ import annotations

import fnmatch
import posixpath
import tomllib
from collections.abc import Sequence
from functools import cache
from pathlib import PurePosixPath

from questionme.connectors.base import (
    AccessDeniedError,
    Connector,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.files import parse_file_locator
from questionme.schemas import DOMAIN_INFO, Domain, ReviewScope


class ScopeError(ValueError):
    """A topic or pattern the user typed that QuestionMe cannot place."""


# --------------------------------------------------------------------------------------
# Topics
# --------------------------------------------------------------------------------------


@cache
def _pack_domains() -> dict[str, Domain]:
    """Built-in pack id -> the domain it covers (from each ``pack.toml``)."""
    from questionme.packs.loader import builtin_pack_dirs

    by_number = {info.number: d for d, info in DOMAIN_INFO.items()}
    out: dict[str, Domain] = {}
    for folder in builtin_pack_dirs():
        try:
            meta = tomllib.loads((folder / "pack.toml").read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        number = meta.get("domain")
        if isinstance(number, int) and number in by_number:
            out[str(meta.get("id") or folder.name)] = by_number[number]
    return out


def _own_pack_domains() -> dict[str, Domain]:
    """Pack id -> domain for the user's own packs (``questionme packs add-folder``)."""
    try:
        from questionme.config.settings import load_settings
        from questionme.packs.configured import load_installed

        settings = load_settings()
        if not settings.packs.dirs:
            return {}
        return {p.id: p.domain for p in load_installed(settings)}
    except Exception:  # broken settings or packs: only the built-in ids
        return {}


def _key(text: str) -> str:
    return "_".join(text.strip().lower().replace("-", " ").split())


def resolve_domain(text: str) -> Domain:
    """The topic ``text`` names: its slug (``valuation``), its number in the roadmap's
    domain table (``13``; core reasoning is ``0``) or the id of its pack (``backtesting``)."""
    key = _key(text)
    if not key:
        raise ScopeError("an empty topic name")
    try:
        return Domain(key)
    except ValueError:
        pass
    if key.isdigit():
        for d, info in DOMAIN_INFO.items():
            if info.number == int(key):
                return d
    found = _pack_domains().get(key) or _own_pack_domains().get(key)
    if found is not None:
        return found
    raise ScopeError(
        f"no topic named {text!r}; use a slug such as {Domain.VALUATION.value!r}, a number "
        "from 0 to 30, or a pack id (`questionme exams` lists them)"
    )


def resolve_domains(texts: Sequence[str] | None) -> list[Domain]:
    return list(dict.fromkeys(resolve_domain(t) for t in texts or ()))


def apply_domains(scope: ReviewScope, domains: Sequence[Domain]) -> tuple[list[Domain], list]:
    """``(inspect, left_out)``: the mapped ``domains`` narrowed to the scope.

    "Only these" replaces the mapped list (a topic the map did not pick is still looked at,
    and a mapped one not in the list is left out); skips are removed after that.
    """
    wanted = list(scope.domains) if scope.domains else list(domains)
    skip = set(scope.skip_domains)
    inspect = [d for d in wanted if d not in skip]
    left_out = [d for d in dict.fromkeys([*domains, *wanted]) if d not in inspect]
    return inspect, left_out


# --------------------------------------------------------------------------------------
# Files
# --------------------------------------------------------------------------------------


def _git_path(rest: str) -> str | None:
    """The file path in ``<repo>@<rev>:<path>`` (git and GitHub locators), if any."""
    _, at, after = rest.partition("@")
    if not at or ".." in after.split(":", 1)[0]:
        return None
    _, colon, path = after.partition(":")
    return path.strip("/") or None if colon else None


def path_in_target(locator: str, target_locator: str | None) -> str | None:
    """The path a scope pattern is matched against: a file's path inside the target, with
    ``/`` separators. ``None`` for locators that are not files (tools, pages, diffs)."""
    base = locator.split("?", 1)[0]
    path = parse_file_locator(base)
    if path is not None:
        root = parse_file_locator(target_locator.split("?", 1)[0]) if target_locator else None
        full = PurePosixPath(posixpath.normpath(path.as_posix()))
        if root is not None:
            root_p = PurePosixPath(posixpath.normpath(root.as_posix()))
            if full == root_p:
                return None  # the target folder itself
            if full.is_relative_to(root_p):
                return full.relative_to(root_p).as_posix()
        return full.as_posix().lstrip("/")
    scheme, sep, rest = base.partition(":")
    if sep and scheme in ("git", "github"):
        return _git_path(rest)
    return None


def _matches(path: str, patterns: Sequence[str]) -> bool:
    for pattern in patterns:
        p = pattern.rstrip("/")
        if fnmatch.fnmatchcase(path, p) or fnmatch.fnmatchcase(path, p + "/*"):
            return True
        # A bare name or a pattern without a folder matches at any depth (``*.ipynb``,
        # ``node_modules``), as in a .gitignore.
        if "/" not in p and any(fnmatch.fnmatchcase(part, p) for part in path.split("/")):
            return True
    return False


def path_allowed(scope: ReviewScope, path: str | None, *, listing: bool = False) -> bool:
    """Whether the scope lets a review read the file at ``path`` (``None``: not a file).

    ``listing``: ``path`` is a folder being listed; only skips apply to it, since a file
    under it may still match an "only" pattern (what it lists is checked one by one)."""
    if path is None:
        return True
    if scope.skip_paths and _matches(path, scope.skip_paths):
        return False
    return listing or not scope.paths or _matches(path, scope.paths)


#: Listings ask the connector for this many times the items wanted, so files outside the
#: scope (a big ``node_modules``) do not use up the listing before the ones in it.
LIST_HEADROOM = 10
MAX_LISTED = 5000


class ScopeGuard:
    """A read-only connector wrapper that refuses files outside the review's scope.

    Only the four read methods of the connector protocol are exposed.
    """

    def __init__(self, inner: Connector, scope: ReviewScope, target_locator: str | None) -> None:
        self._inner = inner
        self._scope = scope
        self._target = target_locator

    def _ok(self, locator: str, *, listing: bool = False) -> bool:
        return path_allowed(self._scope, path_in_target(locator, self._target), listing=listing)

    def _refuse(self, locator: str) -> AccessDeniedError:
        return AccessDeniedError(
            f"{locator.split('?', 1)[0]} is not read: it is outside this review's scope "
            "(the user's file patterns)"
        )

    @property
    def name(self) -> str:
        return self._inner.name

    def info(self) -> ConnectorInfo:
        return self._inner.info()

    def can_read(self, locator: str) -> bool:
        return self._inner.can_read(locator) and self._ok(locator)

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        if not self._ok(locator, listing=True):
            raise self._refuse(locator)
        wider = min(max(limit, limit * LIST_HEADROOM), MAX_LISTED)
        refs = await self._inner.list_items(locator, limit=wider)
        return [r for r in refs if self._ok(r.locator)][:limit]

    async def fetch(self, locator: str) -> FetchedItem:
        if not self._ok(locator):
            raise self._refuse(locator)
        item = await self._inner.fetch(locator)
        if item.source.locator != locator and not self._ok(item.source.locator):
            raise self._refuse(item.source.locator)
        return item


def has_paths(scope: ReviewScope) -> bool:
    return bool(scope.paths or scope.skip_paths)
