"""Point-in-time reads: what a source looked like at a past moment, and nothing later.

A replay pretends it is a past moment (the *cutoff*). Every read goes through
:class:`PointInTimeConnector`, which wraps an ordinary read-only connector and applies one
:class:`AsOfRule` per kind of read:

* **No rule, no read.** A locator that no rule covers is refused. Live quotes, health pages
  and anything else that only exists "now" cannot be rebuilt, so the review is told they are
  not available rather than shown today's values.
* **Arguments are clipped.** A rule can rewrite a call's arguments, for example to ask for
  the archived file of the cutoff day, or to read a journal only up to that day. A call that
  asks for a later day is refused.
* **Payloads are filtered.** A rule can drop rows that were written after the cutoff and
  fields that hold later state (marks, exits, outcomes). Rows without a date are dropped.
* **A final leak scan fails closed.** After the rule has run, every date in the payload is
  checked. Anything later than the cutoff, outside the keys a rule marks as forward-looking
  by nature (an option expiry, a scheduled report), refuses the whole item and names where
  the date was. Dates are found as ISO values (``2026-11-24``, ``2026-11-24T20:33:00Z``),
  inside longer strings too; as numeric dates (``11/24/26`` month first as US data writes
  it, ``24/11/2026`` day first when the first number cannot be a month, ``24.11.2026`` and
  ``24-11-2026`` day first, ``2026/11/24``); as compact digits (``20261124``) and ISO weeks
  (``2026-W48``); in Chinese (``2026年11月24日``); and with month names (``Nov 24, 2026``,
  ``Nov-24-2026``, ``24th of November, 2026``), a month alone counting from its first day
  (``December 2026``). Epoch numbers and dates without a year are not dates to the scan; a
  rule must drop fields that hold them.
* **Refusals do not repeat what they refuse.** The reason the review sees never quotes the
  later value or names the later date; the full detail is kept for the report only.

Each item says how it was rebuilt (:class:`Provenance`): ``dated`` (the source answered for
the past moment itself, such as a daily archive; its own ``as_of`` must not be later than the
cutoff), ``rebuilt`` (a current file filtered down to what existed then; fields that were
filled in later by newer code can still slip through, so reports count these reads) or
``static`` (reference content that does not change with time).
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from enum import StrEnum
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from questionme.connectors._common import make_item
from questionme.connectors.base import (
    AccessDeniedError,
    Connector,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.mcp_client import AS_OF_KEYS, mcp_locator, parse_mcp_locator

Json = Any
Transform = Callable[[Json, datetime], Json]
ArgsRewrite = Callable[[dict[str, Any], datetime], dict[str, Any]]

#: Keys that only say when an answer was produced; always removed from replayed payloads.
VOLATILE_KEYS: frozenset[str] = frozenset({"generated_at", "generatedAt"})


class Provenance(StrEnum):
    DATED = "dated"
    REBUILT = "rebuilt"
    STATIC = "static"


class NotAsOfError(AccessDeniedError):
    """The read cannot be answered as of the replay's cutoff, so it is refused."""


# --------------------------------------------------------------------------------------
# Dates
# --------------------------------------------------------------------------------------

_ISO = re.compile(
    r"(?<![0-9])((?:19|20)\d{2})-(\d{2})-(\d{2})"
    r"(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*(Z|[+-]\d{2}:?\d{2})?)?(?![0-9])"
)
_US_SHORT = re.compile(r"(?<![0-9/])(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})(?![0-9/])")
#: Day and month in either order with a four-digit year: 24.11.2026, 24-11-2026.
_NUMERIC_DMY = re.compile(r"(?<![0-9./-])(\d{1,2})([.-])(\d{1,2})\2((?:19|20)\d{2})(?![0-9./-])")
#: Year first with slashes or dots: 2026/11/24, 2026.11.24.
_YEAR_FIRST = re.compile(r"(?<![0-9./])((?:19|20)\d{2})([/.])(\d{1,2})\2(\d{1,2})(?![0-9./])")
_COMPACT = re.compile(r"(?<![0-9])((?:19|20)\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?![0-9])")
_ISO_WEEK = re.compile(r"(?<![0-9A-Za-z])((?:19|20)\d{2})-?W(\d{2})(?:-?([1-7]))?(?![0-9])")
_ZH = re.compile(r"((?:19|20)\d{2})\s*年\s*(\d{1,2})\s*月(?:\s*(\d{1,2})\s*[日号])?")
_MONTHS = {
    name: i + 1
    for i, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ]
    )
    for name in names
}
_MONTH = "|".join(sorted(_MONTHS, key=len, reverse=True))
_MONTH_FIRST = re.compile(
    rf"(?<![A-Za-z])({_MONTH})\.?(?:\s+|-)(\d{{1,2}})(?:st|nd|rd|th)?,?(?:\s+|-)"
    rf"((?:19|20)\d{{2}})(?![0-9])",
    re.IGNORECASE,
)
_DAY_FIRST = re.compile(
    rf"(?<![0-9])(\d{{1,2}})(?:st|nd|rd|th)?(?:\s+of)?(?:\s+|-)({_MONTH})\.?,?(?:\s+|-)"
    rf"((?:19|20)\d{{2}})(?![0-9])",
    re.IGNORECASE,
)
#: A month and year with no day ("December 2026"): it counts from the month's first day.
_MONTH_YEAR = re.compile(
    rf"(?<![A-Za-z])({_MONTH})\.?,?\s+((?:19|20)\d{{2}})(?![0-9])", re.IGNORECASE
)


def zone(name: str) -> tzinfo:
    """An IANA time zone by name (``America/New_York``); ``UTC`` for "UTC"."""
    if name.upper() in ("UTC", "Z"):
        return UTC
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"unknown time zone {name!r}") from exc


def as_utc(value: datetime | date, tz: tzinfo = UTC) -> datetime:
    """A date or datetime as an aware UTC datetime. A bare date is the start of its day, and
    a datetime without a zone is read in ``tz`` (UTC unless the replay says otherwise)."""
    if isinstance(value, datetime):
        return (
            value.replace(tzinfo=tz).astimezone(UTC)
            if value.tzinfo is None
            else (value.astimezone(UTC))
        )
    return datetime.combine(value, time.min, tzinfo=tz).astimezone(UTC)


def _day(d: date, tz: tzinfo) -> datetime:
    """A bare date: the start of that day in ``tz``, kept in ``tz`` so ``.date()`` is the
    day itself (see :func:`is_after`)."""
    return datetime.combine(d, time.min, tzinfo=tz)


def _iso_match(m: re.Match[str], tz: tzinfo = UTC) -> tuple[datetime, bool] | None:
    """(moment, has_time) for an ISO match, or None if it is not a real date."""
    year, month, day, hh, mm, ss, zone_text = m.groups()
    try:
        d = date(int(year), int(month), int(day))
    except ValueError:
        return None
    if hh is None:
        return _day(d, tz), False
    text = f"{year}-{month}-{day}T{hh}:{mm}:{ss or '00'}"
    if zone_text:
        text += (
            "+00:00"
            if zone_text == "Z"
            else (zone_text if ":" in zone_text else f"{zone_text[:3]}:{zone_text[3:]}")
        )
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    return as_utc(moment, tz), True


def dates_in(text: str, tz: tzinfo = UTC) -> list[tuple[datetime, bool]]:
    """Every date found in ``text``: (moment, has_time). US short dates have no time.

    A bare date is a day in ``tz`` and a time without a zone is read in ``tz``: the replay's
    day zone, so ``2026-11-25`` in data written in New York is not read as a UTC day.
    """
    found: list[tuple[datetime, bool]] = []
    for m in _ISO.finditer(text):
        parsed = _iso_match(m, tz)
        if parsed is not None:
            found.append(parsed)
    days: list[date] = []
    for m in _US_SHORT.finditer(text):
        first, second, year = (int(g) for g in m.groups())
        year = year + 2000 if year < 100 else year
        # Month first, as US data writes it (Mingstreet's trade ids: 12/02/26), unless the
        # first number cannot be a month (26/11/2026 is day first).
        days += _real_days(*_one_reading((year, first, second), (year, second, first)))
    for m in _NUMERIC_DMY.finditer(text):
        first, _, second, year = m.groups()
        # Dots and dashes are day first (24.11.2026), unless the second cannot be a month.
        y, a, b = int(year), int(first), int(second)
        days += _real_days(*_one_reading((y, b, a), (y, a, b)))
    for m in _YEAR_FIRST.finditer(text):
        year, _, month, day = m.groups()
        days += _real_days((int(year), int(month), int(day)))
    for m in _COMPACT.finditer(text):
        days += _real_days(tuple(int(g) for g in m.groups()))  # type: ignore[arg-type]
    for m in _ISO_WEEK.finditer(text):
        year, week, weekday = m.groups()
        try:
            days.append(date.fromisocalendar(int(year), int(week), int(weekday or 1)))
        except ValueError:
            continue
    for m in _ZH.finditer(text):
        year, month, day = m.groups()
        days += _real_days((int(year), int(month), int(day or 1)))
    full: list[tuple[int, int]] = []
    for pattern, order in ((_MONTH_FIRST, (0, 1, 2)), (_DAY_FIRST, (1, 0, 2))):
        for m in pattern.finditer(text):
            groups = m.groups()
            month_name, day_text, year_text = (groups[i] for i in order)
            month = _MONTHS.get(month_name.lower())
            if month is not None:
                days += _real_days((int(year_text), month, int(day_text)))
                full.append(m.span())
    for m in _MONTH_YEAR.finditer(text):
        if any(start < m.end() and m.start() < end for start, end in full):
            continue  # the month and year of a full date read above
        month_name, year_text = m.groups()
        if month_name == "may":
            continue  # the word, not the month ("it may 2027..." is not a date)
        month = _MONTHS.get(month_name.lower())
        if month is not None:
            days += _real_days((int(year_text), month, 1))
    found += [(_day(d, tz), False) for d in days]
    return found


def _one_reading(
    usual: tuple[int, int, int], other: tuple[int, int, int]
) -> list[tuple[int, int, int]]:
    """The usual (year, month, day) reading when it is a real date, else the other one."""
    return [usual] if _real_days(usual) else [other]


def _real_days(*readings: tuple[int, int, int]) -> list[date]:
    """The readings (year, month, day) that are real dates, each once."""
    out: list[date] = []
    for year, month, day in readings:
        try:
            d = date(year, month, day)
        except ValueError:
            continue
        if d not in out:
            out.append(d)
    return out


def is_after(moment: datetime, has_time: bool, cutoff: datetime) -> bool:
    """Whether a date found in data is later than the cutoff.

    A bare date counts from the start of its day, so the cutoff's own day passes: the day
    existed at the cutoff. The day is compared in the bare date's own zone (the replay's day
    zone), so an evening moment in New York (after midnight UTC) does not let the next New
    York day through. Rules must drop same-day rows written after the cutoff by their
    timestamps.
    """
    if has_time:
        return moment > cutoff
    tz = moment.tzinfo or UTC
    return moment.date() > cutoff.astimezone(tz).date()


def day_over(moment: datetime, cutoff: datetime) -> bool:
    """Whether a bare date's day had ended by the cutoff (in the date's own zone)."""
    tz = moment.tzinfo or UTC
    end = datetime.combine(moment.date() + timedelta(days=1), time.min, tzinfo=tz)
    return end <= cutoff


def first_moment(value: object, tz: tzinfo = UTC) -> datetime | None:
    """The first ISO date in a value (string); None if it holds none. A bare date is the
    start of its day in ``tz``; a time without a zone is read in ``tz``."""
    if not isinstance(value, str):
        return None
    m = _ISO.search(value)
    if not m:
        return None
    parsed = _iso_match(m, tz)
    return parsed[0] if parsed else None


@dataclass(frozen=True)
class Leak:
    path: str
    value: str


def scan_for_leaks(
    data: Json,
    cutoff: datetime,
    *,
    future_keys: frozenset[str] = frozenset(),
    tz: tzinfo | None = None,
) -> list[Leak]:
    """Every value in ``data`` that holds a date later than ``cutoff``.

    Keys listed in ``future_keys`` (and everything under them) are skipped: they are dates
    that point forward by nature, such as an option's expiry. Dict keys are checked too.
    Bare dates are days in ``tz`` (the cutoff's own zone unless given).
    """
    tz = tz or cutoff.tzinfo or UTC
    leaks: list[Leak] = []

    def walk(node: Json, path: str) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                child = f"{path}.{key}" if path else str(key)
                if str(key) in future_keys:
                    continue
                if any(is_after(m, t, cutoff) for m, t in dates_in(str(key), tz)):
                    leaks.append(Leak(child, str(key)[:200]))
                walk(value, child)
        elif isinstance(node, list):
            for i, value in enumerate(node):
                walk(value, f"{path}.{i}" if path else str(i))
        elif isinstance(node, str) and any(is_after(m, t, cutoff) for m, t in dates_in(node, tz)):
            leaks.append(Leak(path or "$", node[:200]))

    walk(data, "")
    return leaks


# --------------------------------------------------------------------------------------
# Rules
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class AsOfRule:
    """How one kind of read is answered as of a past moment.

    ``source`` is the locator without arguments (``mcp:mingstreet/get_journal``, or a
    prefix such as ``file:/data/archive/``); ``when`` narrows an MCP rule to calls whose
    arguments have these values (``{"feature_id": "picks", "dataset": "runs"}``). The most
    specific matching rule wins (the longest ``source``, then the most ``when`` keys).
    """

    source: str
    provenance: Provenance
    when: Mapping[str, Any] = field(default_factory=dict)
    args: ArgsRewrite | None = None
    transform: Transform | None = None
    future_keys: frozenset[str] = frozenset()
    note: str = ""

    def matches(self, base: str, arguments: Mapping[str, Any]) -> bool:
        if self.source.endswith("/") or self.source.endswith(":"):
            ok = base.startswith(self.source)
        else:
            ok = base == self.source
        return ok and all(arguments.get(k) == v for k, v in self.when.items())

    @property
    def specificity(self) -> tuple[int, int]:
        return (len(self.source), len(self.when))


def _split(locator: str) -> tuple[str, dict[str, Any], bool]:
    """(locator without arguments, arguments, is_mcp)."""
    if locator.startswith("mcp:"):
        loc = parse_mcp_locator(locator)
        base = mcp_locator(loc.server, loc.tool)
        return base, dict(loc.arguments or {}), True
    return locator.split("?", 1)[0], {}, False


def _join(base: str, arguments: Mapping[str, Any], is_mcp: bool, original: str) -> str:
    if not is_mcp:
        return original
    loc = parse_mcp_locator(base)
    return mcp_locator(loc.server, loc.tool, dict(arguments) or None)


def find_rule(rules: Sequence[AsOfRule], locator: str) -> AsOfRule | None:
    base, arguments, _ = _split(locator)
    found = [r for r in rules if r.matches(base, arguments)]
    if not found:
        return None
    return max(found, key=lambda r: r.specificity)


# -- argument rewrites -----------------------------------------------------------------


def day_of(cutoff: datetime) -> str:
    """The cutoff's day in its own zone (the replay's day zone)."""
    return cutoff.date().isoformat()


def clip_day(arg: str = "date") -> ArgsRewrite:
    """A per-day dataset: default to the cutoff day; refuse a later day."""

    def rewrite(arguments: dict[str, Any], cutoff: datetime) -> dict[str, Any]:
        out = dict(arguments)
        given = out.get(arg)
        if given in (None, ""):
            out[arg] = day_of(cutoff)
            return out
        try:
            asked = date.fromisoformat(str(given))
        except ValueError as exc:
            raise NotAsOfError(f"{arg}={given!r} is not a YYYY-MM-DD day") from exc
        if asked > cutoff.date():
            raise NotAsOfError(f"{arg}={given} is after the replay moment ({day_of(cutoff)})")
        return out

    return rewrite


def clip_until(until: str = "until", since: str | None = "since") -> ArgsRewrite:
    """A history read: ``until`` never later than the cutoff day; ``since`` not after it."""

    def rewrite(arguments: dict[str, Any], cutoff: datetime) -> dict[str, Any]:
        out = dict(arguments)
        last = cutoff.date()
        if since and out.get(since) not in (None, ""):
            try:
                start = date.fromisoformat(str(out[since]))
            except ValueError as exc:
                raise NotAsOfError(f"{since}={out[since]!r} is not a YYYY-MM-DD day") from exc
            if start > last:
                raise NotAsOfError(f"{since}={start} is after the replay moment ({last})")
        given = out.get(until)
        if given not in (None, ""):
            try:
                asked = date.fromisoformat(str(given))
            except ValueError as exc:
                raise NotAsOfError(f"{until}={given!r} is not a YYYY-MM-DD day") from exc
            last = min(last, asked)
        out[until] = last.isoformat()
        return out

    return rewrite


def refuse_args(*names: str) -> ArgsRewrite:
    """Refuse calls that pass any of these arguments (they would read later state)."""

    def rewrite(arguments: dict[str, Any], cutoff: datetime) -> dict[str, Any]:
        bad = [n for n in names if arguments.get(n) not in (None, "", False)]
        if bad:
            raise NotAsOfError(f"argument(s) {', '.join(bad)} cannot be answered for a past moment")
        return dict(arguments)

    return rewrite


def chain_args(*rewrites: ArgsRewrite) -> ArgsRewrite:
    def rewrite(arguments: dict[str, Any], cutoff: datetime) -> dict[str, Any]:
        for r in rewrites:
            arguments = r(arguments, cutoff)
        return arguments

    return rewrite


# -- payload transforms ----------------------------------------------------------------


def _get(node: Json, path: str) -> Json:
    for part in path.split(".") if path else []:
        if isinstance(node, dict):
            node = node.get(part)
        elif isinstance(node, list) and part.lstrip("-").isdigit():
            idx = int(part)
            node = node[idx] if -len(node) <= idx < len(node) else None
        else:
            return None
    return node


def _set(node: Json, path: str, value: Json) -> None:
    parts = path.split(".")
    parent = _get(node, ".".join(parts[:-1]))
    if isinstance(parent, dict) and parts[-1] in parent:
        parent[parts[-1]] = value


def row_moment(row: Json, keys: Sequence[str], tz: tzinfo = UTC) -> datetime | None:
    """The first of ``keys`` that holds a date (a bare date is a day in ``tz``)."""
    if not isinstance(row, dict):
        return None
    for key in keys:
        moment = first_moment(row.get(key), tz)
        if moment is not None:
            return moment
    return None


def _row_is_after(
    row: Json, keys: Sequence[str], cutoff: datetime, *, day_ends: bool = False
) -> bool | None:
    if not isinstance(row, dict):
        return None
    for key in keys:
        value = row.get(key)
        if isinstance(value, str):
            found = dates_in(value, cutoff.tzinfo or UTC)
            if found:
                moment, has_time = found[0]
                if day_ends and not has_time:
                    # Known only once its day is over (a daily close, a daily index value).
                    return not day_over(moment, cutoff)
                return is_after(moment, has_time, cutoff)
    return None


def keep_rows(path: str, *date_keys: str, day_ends: bool = False) -> Transform:
    """Keep the rows of the list at ``path`` dated at or before the cutoff.

    A row's date is the first of ``date_keys`` it has. Rows with none (including trim
    placeholders) are dropped: a row that cannot be placed in time is not shown. With
    ``day_ends``, a row dated by a bare day (a daily bar, a daily index value) counts as
    known only at the end of that day (in the replay's day zone), so the moment's own
    unfinished day is dropped. ``path`` may be empty for a payload that is itself the list.
    """

    def transform(data: Json, cutoff: datetime) -> Json:
        rows = _get(data, path)
        if isinstance(rows, list):
            kept = [
                r for r in rows if _row_is_after(r, date_keys, cutoff, day_ends=day_ends) is False
            ]
            if not path:
                return kept
            _set(data, path, kept)
        return data

    return transform


def drop_keys(*keys: str) -> Transform:
    """Remove these keys wherever they appear (later marks, exits, outcomes)."""
    names = frozenset(keys)

    def transform(data: Json, cutoff: datetime) -> Json:
        def walk(node: Json) -> Json:
            if isinstance(node, dict):
                return {k: walk(v) for k, v in node.items() if k not in names}
            if isinstance(node, list):
                return [walk(v) for v in node]
            return node

        return walk(data)

    return transform


def only_keys(path: str, *keys: str) -> Transform:
    """Keep only ``keys`` in each row of the list (or the dict) at ``path``: an allowlist,
    safer than :func:`drop_keys` when later code may add new fields."""
    allowed = frozenset(keys)

    def transform(data: Json, cutoff: datetime) -> Json:
        node = _get(data, path)
        if isinstance(node, list):
            kept = [
                {k: v for k, v in r.items() if k in allowed} if isinstance(r, dict) else r
                for r in node
            ]
            if not path:
                return kept
            _set(data, path, kept)
        elif isinstance(node, dict):
            for k in [k for k in node if k not in allowed]:
                del node[k]
        return data

    return transform


def chain(*transforms: Transform) -> Transform:
    def transform(data: Json, cutoff: datetime) -> Json:
        for t in transforms:
            data = t(data, cutoff)
        return data

    return transform


# --------------------------------------------------------------------------------------
# The connector
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Refusal:
    locator: str
    reason: str
    """What the review was told (never the later value itself)."""
    detail: str = ""
    """What was found, for the report only (it may quote later data)."""


@dataclass(frozen=True)
class ServedRead:
    locator: str
    """What the review asked for."""
    read: str
    """What was read from the source (arguments clipped)."""
    provenance: Provenance
    as_of: datetime | None


def _payload_as_of(data: Json, tz: tzinfo = UTC) -> datetime | None:
    scopes = [data] if isinstance(data, dict) else []
    if isinstance(data, dict):
        for key in ("results", "data", "meta", "result"):
            if isinstance(data.get(key), dict):
                scopes.append(data[key])
    for scope in scopes:
        for key in AS_OF_KEYS:
            moment = first_moment(scope.get(key), tz)
            if moment is not None:
                return moment
    return None


def _stamp_as_of(data: Json, cutoff: datetime) -> None:
    """Rewrite the payload's own as_of keys to the cutoff (for rebuilt items)."""
    stamp = cutoff.astimezone(UTC).isoformat().replace("+00:00", "Z")
    scopes = [data] if isinstance(data, dict) else []
    if isinstance(data, dict):
        for key in ("results", "data", "meta", "result"):
            if isinstance(data.get(key), dict):
                scopes.append(data[key])
    for scope in scopes:
        for key in AS_OF_KEYS:
            if isinstance(scope.get(key), str):
                scope[key] = stamp


class PointInTimeConnector:
    """A read-only connector that answers only as of ``cutoff`` (see the module docs).

    It exposes only the four read methods of the connector protocol. Every refusal and
    every served read is recorded in :attr:`refusals` and :attr:`served` for the replay
    report.

    ``day_tz`` is the zone the source's bare dates (``2026-11-24``) and zone-less times are
    written in: New York for a US market source. The moment's own day, ``clip_day``,
    ``clip_until`` and ``day_ends`` follow it. Rules get the cutoff in this zone.
    """

    def __init__(
        self,
        inner: Connector,
        cutoff: datetime,
        rules: Sequence[AsOfRule],
        *,
        day_tz: tzinfo = UTC,
    ) -> None:
        if cutoff.tzinfo is None:
            raise ValueError("the cutoff must be timezone-aware")
        self._inner = inner
        self.tz = day_tz
        self.cutoff = cutoff.astimezone(day_tz)
        self._rules = list(rules)
        self.refusals: list[Refusal] = []
        self.served: list[ServedRead] = []

    @property
    def name(self) -> str:
        return self._inner.name

    def info(self) -> ConnectorInfo:
        inner = self._inner.info()
        return inner.model_copy(
            update={
                "description": f"{inner.description} Replay: answers only as of "
                f"{self.cutoff.isoformat()}; later data is refused."
            }
        )

    def can_read(self, locator: str) -> bool:
        # Claimed whenever the inner connector can read it, so an uncovered read is refused
        # with a reason the review can see, instead of looking like a missing connector.
        return self._inner.can_read(locator)

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        refs = await self._inner.list_items(locator, limit=limit)
        return [
            r
            for r in refs
            if find_rule(self._rules, r.locator) is not None
            and not self._later_in(r.title)
            and not self._later_in(r.locator)
        ]

    def _later_in(self, text: str | None) -> bool:
        return bool(text) and any(
            is_after(m, t, self.cutoff) for m, t in dates_in(text or "", self.tz)
        )

    def _refuse(self, locator: str, reason: str, detail: str = "") -> NotAsOfError:
        self.refusals.append(Refusal(locator, reason, detail))
        return NotAsOfError(
            f"not available as of the replay moment {self.cutoff.isoformat()}: {reason}"
        )

    async def fetch(self, locator: str) -> FetchedItem:
        try:
            base, arguments, is_mcp = _split(locator)
        except AccessDeniedError as exc:
            raise self._refuse(locator, str(exc)) from exc
        rule = find_rule(self._rules, locator)
        if rule is None:
            raise self._refuse(locator, f"{base} has no point-in-time rule, so it is not read")
        if rule.args is not None:
            try:
                arguments = rule.args(dict(arguments), self.cutoff)
            except NotAsOfError as exc:
                raise self._refuse(locator, str(exc)) from exc
        read = _join(base, arguments, is_mcp, locator)
        item = await self._inner.fetch(read)
        return self._filter(locator, read, rule, item)

    def _filter(self, locator: str, read: str, rule: AsOfRule, item: FetchedItem) -> FetchedItem:
        data: Json = copy.deepcopy(item.data) if item.data is not None else None
        if data is None:
            text = item.text or ""
            try:
                data = json.loads(text)
            except ValueError:
                data = None
            if data is None or not isinstance(data, (dict, list)):
                return self._filter_text(locator, read, rule, item, text)
        data = drop_keys(*VOLATILE_KEYS)(data, self.cutoff)
        own = _payload_as_of(data, self.tz) or item.source.as_of
        provenance = rule.provenance
        if provenance is Provenance.DATED:
            if own is None:
                raise self._refuse(locator, "the source does not say when its answer is from")
            if own > self.cutoff:
                # An archive that runs past the moment (the moment's own day, say) is only
                # usable if the rule filters it down; it then counts as rebuilt.
                if rule.transform is None:
                    raise self._refuse(
                        locator,
                        "the source's answer is from after the moment and the rule cannot "
                        "filter it",
                        f"the source answered as of {own.isoformat()}",
                    )
                provenance = Provenance.REBUILT
        if rule.transform is not None:
            try:
                data = rule.transform(data, self.cutoff)
            except NotAsOfError as exc:  # a rule that cannot place the answer in time
                raise self._refuse(locator, str(exc)) from exc
        as_of = own
        if provenance is Provenance.REBUILT:
            _stamp_as_of(data, self.cutoff)
            as_of = self.cutoff
        elif provenance is Provenance.STATIC and own is not None and own > self.cutoff:
            _stamp_as_of(data, self.cutoff)
            as_of = None
        leaks = scan_for_leaks(data, self.cutoff, future_keys=rule.future_keys, tz=self.tz)
        if self._later_in(item.source.title):
            leaks.append(Leak("(title)", item.source.title or ""))
        if leaks:
            shown = "; ".join(f"{leak.path}={leak.value[:60]!r}" for leak in leaks[:3])
            raise self._refuse(
                locator,
                f"{len(leaks)} value(s) dated after the moment remain after the rule ran",
                shown,
            )
        self.served.append(ServedRead(locator, read, provenance, as_of))
        return self._read_at_moment(
            make_item(
                kind=item.source.kind,
                locator=read,
                raw=json.dumps(data, indent=1, ensure_ascii=False, default=str),
                title=item.source.title,
                as_of=as_of,
                media_type="application/json",
                data=data if isinstance(data, (dict, list)) else None,
                truncated=item.truncated,
            )
        )

    def _read_at_moment(self, item: FetchedItem) -> FetchedItem:
        """The item as read at the moment: a replayed review weighs how old its data was
        (``as_of`` against ``retrieved_at``), so the read is dated at the moment it replays,
        not the day the replay runs."""
        return item.model_copy(
            update={"source": item.source.model_copy(update={"retrieved_at": self.cutoff})}
        )

    def _filter_text(
        self, locator: str, read: str, rule: AsOfRule, item: FetchedItem, text: str
    ) -> FetchedItem:
        if rule.provenance is Provenance.DATED and (
            item.source.as_of is None or item.source.as_of > self.cutoff
        ):
            raise self._refuse(locator, "the source does not show it is from before the moment")
        later = [m for m, t in dates_in(text, self.tz) if is_after(m, t, self.cutoff)]
        if self._later_in(item.source.title):
            later.append(self.cutoff)
        if later:
            raise self._refuse(locator, f"the text names {len(later)} date(s) after the moment")
        self.served.append(ServedRead(locator, read, rule.provenance, item.source.as_of))
        return self._read_at_moment(
            make_item(
                kind=item.source.kind,
                locator=read,
                raw=text,
                title=item.source.title,
                as_of=item.source.as_of
                if item.source.as_of is None or item.source.as_of <= self.cutoff
                else None,
                media_type=item.media_type,
                truncated=item.truncated,
            )
        )
