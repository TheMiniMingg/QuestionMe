"""Where a presentation's data comes from: calculation results and fetched items, by ref.

The model never types a value it wants shown. It names a ``ref`` (``calc:<run id>`` of a
calculation this review ran, ``tool:<call id>`` of an item it fetched, or the id of an
evidence record that cites one) and a ``path`` into that result, and code looks the value
up here. A ref or path that does not exist is an error, so nothing made up can be drawn.

Path syntax: dot-separated keys with optional list steps, such as ``outputs.grid``,
``data.history[*].close`` (``[*]`` maps over a list) or ``data.rows[3]``. The root of a
calculation is ``{"inputs": ..., "outputs": ...}``; the root of a fetched item is
``{"data": ..., "text": ...}``.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from questionme.connectors.base import FetchedItem
from questionme.sandbox.base import CalcResult, CodeOrigin
from questionme.schemas import Evidence, PresentationSource, VerificationMethod

_TOKEN = re.compile(r"([A-Za-z_][A-Za-z0-9_\-]*)|\[(\d+|\*)\]")
MAX_PATH_CHARS = 300
_DATE_ONLY = re.compile(r"\d{4}-\d{2}-\d{2}")


class PresentationError(ValueError):
    """The requested presentation cannot be built from the review's data."""


@dataclass(frozen=True)
class _Step:
    key: str | None = None
    index: int | None = None
    every: bool = False


def parse_path(path: str) -> list[_Step]:
    """Parse a data path; raises :class:`PresentationError` on anything unexpected."""
    if not path or len(path) > MAX_PATH_CHARS:
        raise PresentationError(f"path {path!r} is empty or too long")
    steps: list[_Step] = []
    pos = 0
    while pos < len(path):
        if path[pos] == "." and steps:
            pos += 1
        m = _TOKEN.match(path, pos)
        if m is None:
            raise PresentationError(f"cannot read path {path!r} at character {pos + 1}")
        if m.group(1) is not None:
            steps.append(_Step(key=m.group(1)))
        elif m.group(2) == "*":
            steps.append(_Step(every=True))
        else:
            steps.append(_Step(index=int(m.group(2))))
        pos = m.end()
    return steps


def select(root: Any, path: str, *, lenient: bool = False) -> Any:
    """The value at ``path`` in ``root``. ``[*]`` returns a list of the per-item values.

    With ``lenient``, an item of a ``[*]`` list that lacks the rest of the path gives
    ``None`` in its place instead of failing the whole path; the path still fails when no
    item has it. For showing data only: calculation inputs stay strict."""
    return _walk(root, parse_path(path), path, lenient)


def _walk(value: Any, steps: Sequence[_Step], path: str, lenient: bool = False) -> Any:
    for i, step in enumerate(steps):
        if step.every:
            if not isinstance(value, list):
                raise PresentationError(f"{path!r}: [*] applied to something that is not a list")
            if not lenient:
                return [_walk(v, steps[i + 1 :], path) for v in value]
            out: list[Any] = []
            missing: PresentationError | None = None
            found = False
            for v in value:
                try:
                    out.append(_walk(v, steps[i + 1 :], path, lenient))
                    found = True
                except PresentationError as exc:
                    out.append(None)
                    missing = missing or exc
            if missing is not None and not found:
                raise missing
            return out
        if step.key is not None:
            if not isinstance(value, Mapping) or step.key not in value:
                raise PresentationError(f"{path!r}: no key {step.key!r} in the data")
            value = value[step.key]
        else:
            assert step.index is not None
            if not isinstance(value, list) or step.index >= len(value):
                raise PresentationError(f"{path!r}: index {step.index} is not in the data")
            value = value[step.index]
    return value


def rows_around(n: int, marked: set[int], limit: int, context: int = 2) -> list[int]:
    """Positions to show from ``n`` items: every marked one, then neighbours, nearest first.

    Raises :class:`PresentationError` when the marked items alone do not fit, so a picture
    never silently leaves out what the question is about.
    """
    if n <= limit:
        return list(range(n))
    if len(marked) > limit:
        raise PresentationError(f"{len(marked)} marked items cannot all be shown (limit {limit})")
    keep = set(marked)
    for d in range(1, context + 1):
        for i in sorted(marked):
            for j in (i - d, i + d):
                if 0 <= j < n and len(keep) < limit:
                    keep.add(j)
    if len(keep) < limit:
        keep.add(0)
    return sorted(keep)


@dataclass
class DataSources:
    """The data one review produced, which presentations may show."""

    calcs: Mapping[str, CalcResult] = field(default_factory=dict)
    fetched: Mapping[str, FetchedItem] = field(default_factory=dict)
    evidence: Sequence[Evidence] = ()

    def _evidence_for(self, ref: str) -> Evidence | None:
        for ev in self.evidence:
            if ev.verification is not None and ev.verification.check_ref == ref:
                return ev
        return None

    def canonical(self, ref: str) -> str:
        """``evd_...`` ids become the call they cite; other refs pass through."""
        ref = ref.strip()
        if ref.startswith("evd_"):
            for ev in self.evidence:
                if (
                    ev.id == ref
                    and ev.verification is not None
                    and ev.verification.method
                    in (VerificationMethod.SANDBOX, VerificationMethod.TOOL)
                ):
                    return ev.verification.check_ref
            raise PresentationError(f"evidence {ref} cites no calculation or fetched item")
        return ref

    def source(self, ref: str) -> PresentationSource:
        ref = self.canonical(ref)
        ev = self._evidence_for(ref)
        if ref in self.calcs:
            calc = self.calcs[ref]
            return PresentationSource(
                ref=ref,
                evidence_id=ev.id if ev else None,
                title=calc.function,
                untrusted=False,
                ad_hoc=calc.origin is CodeOrigin.MODEL_WRITTEN,
            )
        if ref in self.fetched:
            item = self.fetched[ref]
            return PresentationSource(
                ref=ref,
                evidence_id=ev.id if ev else None,
                title=item.source.locator[:500],
                untrusted=True,
            )
        raise PresentationError(f"{ref!r} is not a calculation or fetched item from this review")

    def root(self, ref: str) -> Any:
        ref = self.canonical(ref)
        if ref in self.calcs:
            calc = self.calcs[ref]
            if not calc.ok:
                raise PresentationError(f"{ref} failed; nothing to show")
            return {"inputs": calc.inputs, "outputs": calc.outputs or {}}
        if ref in self.fetched:
            item = self.fetched[ref]
            return {"data": item.data, "text": item.text}
        raise PresentationError(f"{ref!r} is not a calculation or fetched item from this review")

    def select(self, ref: str, path: str) -> Any:
        return select(self.root(ref), path)

    def is_calc(self, ref: str) -> bool:
        return self.canonical(ref) in self.calcs

    def text_of(self, ref: str) -> str:
        ref = self.canonical(ref)
        item = self.fetched.get(ref)
        if item is None or item.text is None:
            raise PresentationError(f"{ref!r} is not fetched text")
        return item.text

    # -- what the model is shown --------------------------------------------------------

    def catalog(
        self, refs: Iterable[str] | None = None, *, limit: int = 12
    ) -> list[dict[str, Any]]:
        """Refs and the shape of their data, so the model can name paths (no values).

        A read of the same data as one already listed (the same item read again for another
        concern) names that one instead of repeating its shape: the replay read one record
        six times, and the six shapes filled the list before the other reads were reached."""
        wanted = list(refs) if refs is not None else [*self.calcs, *self.fetched]
        out: list[dict[str, Any]] = []
        listed: dict[tuple[str, str], str] = {}
        for ref in wanted:
            if sum("same_data_as" not in e for e in out) >= limit:
                break
            try:
                ref = self.canonical(ref)
            except PresentationError:
                continue
            if ref in self.calcs and self.calcs[ref].ok:
                calc = self.calcs[ref]
                entry_calc: dict[str, Any] = {
                    "ref": ref,
                    "kind": "calculation",
                    "function": calc.function,
                    "shape": shape_of({"inputs": calc.inputs, "outputs": calc.outputs or {}}),
                }
                if calc.origin is CodeOrigin.MODEL_WRITTEN:
                    # Shown labelled "computed ad hoc", like its figures.
                    entry_calc["computed_ad_hoc"] = True
                out.append(entry_calc)
            elif ref in self.fetched:
                item = self.fetched[ref]
                entry: dict[str, Any] = {
                    "ref": ref,
                    "kind": "fetched",
                    "locator": item.source.locator[:200],
                }
                same = (item.source.locator, _content_key(item))
                if same in listed:
                    if listed[same] != ref:
                        entry["same_data_as"] = listed[same]
                        out.append(entry)
                    continue
                listed[same] = ref
                if item.data is not None:
                    entry["shape"] = shape_of({"data": item.data})
                if item.text is not None:
                    entry["text_lines"] = item.text.count("\n") + 1
                out.append(entry)
        return out


def _content_key(item: FetchedItem) -> str:
    """What makes two reads the same data: the connector's hash, else the content itself."""
    if item.source.content_hash:
        return item.source.content_hash
    if item.data is not None:
        return json.dumps(item.data, sort_keys=True, default=str)
    return item.text or ""


def shape_of(value: Any, depth: int = 0) -> Any:
    """A compact description of a JSON value's structure, without its values."""
    if depth > 4:
        return "..."
    if isinstance(value, Mapping):
        items = list(value.items())[:25]
        shape = {str(k): shape_of(v, depth + 1) for k, v in items}
        if len(value) > 25:
            shape["..."] = f"{len(value) - 25} more keys"
        return shape
    if isinstance(value, list):
        if not value:
            return "list (empty)"
        return {"list_of": shape_of(value[0], depth + 1), "length": len(value)}
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int | float):
        return "number"
    if value is None:
        return "null"
    return "text"


def as_number(value: Any) -> float | None:
    """A finite float for a JSON number (or numeric string); ``None`` for null.

    Raises :class:`PresentationError` for anything else, so text never turns into a point.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        raise PresentationError("a true/false value cannot be plotted as a number")
    if isinstance(value, int | float):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.replace(",", "").strip())
        except ValueError:
            raise PresentationError(f"{value[:40]!r} is not a number") from None
    else:
        raise PresentationError(f"a {type(value).__name__} is not a number")
    if not math.isfinite(number):
        return None
    return number


def as_scalar(value: Any, *, limit: int = 120) -> str | float | int | bool | None:
    """A value fit for a table cell: scalars as they are, anything nested as short JSON."""
    if value is None or isinstance(value, bool | int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        return value if len(value) <= limit else value[: limit - 1] + "…"
    text = json.dumps(value, default=str, ensure_ascii=False)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def same_value(a: Any, b: Any) -> bool:
    """True when a model-named value matches a data value (numbers within rounding)."""
    if a is None or b is None:
        return a is b
    if (isinstance(a, int | float) and not isinstance(a, bool)) or isinstance(b, int | float):
        try:
            x, y = float(a), float(b)
        except (TypeError, ValueError):
            return str(a).strip() == str(b).strip()
        return math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12)
    sa, sb = str(a).strip(), str(b).strip()
    if sa == sb:
        return True
    # A date names the same moment as a timestamp on that date ("2026-11-14" ~ "2026-11-14T00:00").
    short, long = sorted((sa, sb), key=len)
    return bool(_DATE_ONLY.fullmatch(short)) and long.startswith(short + "T")
