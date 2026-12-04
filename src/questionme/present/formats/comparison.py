"""Side-by-side comparison of two results: two runs, two claims, model price vs real fill."""

from __future__ import annotations

import html
from collections.abc import Mapping
from typing import Any

from pydantic import Field

from questionme.i18n import tr
from questionme.present import style
from questionme.present.data import (
    DataSources,
    PresentationError,
    as_number,
    as_scalar,
    same_value,
)
from questionme.present.formats.base import (
    FormatHandler,
    RequestModel,
    Resolved,
    SpecModel,
    register,
    wrap,
)

MAX_ROWS = 16

Cell = str | float | int | bool | None


class SideRequest(RequestModel):
    label: str = Field(min_length=1, max_length=60)
    ref: str
    path: str
    """Path to a record (key -> value) or to a single value."""


class ComparisonRequest(RequestModel):
    left: SideRequest
    right: SideRequest
    keys: list[str] | None = None
    """Which keys to compare, in order (default: keys both sides share)."""
    highlight: list[str] | None = None
    """Keys the question is about (default: the keys whose values differ)."""
    labels: dict[str, str] | None = None
    """Names to show for keys and for text values ("strike" -> "Strike price", "put" ->
    "Put"), for data whose keys are field names. The data itself is unchanged."""


class ComparisonRow(SpecModel):
    key: str
    left: Cell
    right: Cell
    differs: bool
    delta: float | None = None
    """right minus left, when both are numbers."""
    marked: bool


class ComparisonSpec(SpecModel):
    left_label: str
    right_label: str
    rows: list[ComparisonRow]
    labels: dict[str, str] = Field(default_factory=dict)

    def shown(self, value: Cell) -> str:
        """A key or cell as it is shown: its label when it has one."""
        if isinstance(value, str) and value in self.labels:
            return self.labels[value]
        return _fmt(value)


def _fmt(v: Cell) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:,.6g}"
    return str(v)


def _delta(r: ComparisonRow) -> str:
    if r.delta is not None:
        return _fmt(r.delta)
    return tr("differs") if r.differs else tr("same")


def _as_record(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return {str(k): v for k, v in value.items()}
    if isinstance(value, list):
        raise PresentationError("a comparison side must be a record or a single value")
    return {"value": value}


class ComparisonHandler(FormatHandler):
    name = "comparison"
    label = "Side-by-side comparison"
    when = (
        "Two things that should agree and may not: model price vs real fill, backtest vs "
        "live, two runs of an engine, a claim vs what the data shows, before vs after a change."
    )
    request_help = (
        '{"left": {"label": str, "ref": ref, "path": path to a record or value}, '
        '"right": {same}, "keys": [str]|null, "highlight": [key]|null, "labels": {key or text '
        "value: name}|null (names in the question's language for keys and values that are "
        "code fields or English words)}"
    )
    request_model = ComparisonRequest
    spec_model = ComparisonSpec

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        req: ComparisonRequest = request
        left = _as_record(data.select(req.left.ref, req.left.path))
        right = _as_record(data.select(req.right.ref, req.right.path))
        keys = req.keys or [k for k in left if k in right]
        if not keys:
            raise PresentationError("the two sides share no keys to compare")
        missing = [k for k in keys if k not in left and k not in right]
        if missing:
            raise PresentationError(f"neither side has {missing[0]!r}")
        rows: list[ComparisonRow] = []
        for k in keys:
            lv, rv = as_scalar(left.get(k)), as_scalar(right.get(k))
            delta = None
            try:
                ln, rn = as_number(lv), as_number(rv)
                if ln is not None and rn is not None and not isinstance(lv, str):
                    delta = rn - ln
            except PresentationError:
                pass
            differs = not same_value(lv, rv)
            rows.append(
                ComparisonRow(key=k, left=lv, right=rv, differs=differs, delta=delta, marked=False)
            )
        want = req.highlight if req.highlight else [r.key for r in rows if r.differs]
        unknown = [k for k in want if k not in keys]
        if unknown:
            raise PresentationError(f"highlight names unknown key {unknown[0]!r}")
        if not want:
            raise PresentationError("the two sides agree on every key; nothing to mark")
        for r in rows:
            r.marked = r.key in want
        if len(rows) > MAX_ROWS:  # keep every marked key, then the others in order
            keep = {i for i, r in enumerate(rows) if r.marked}
            if len(keep) > MAX_ROWS:
                raise PresentationError(
                    f"{len(keep)} marked keys cannot all be shown (limit {MAX_ROWS})"
                )
            for i in range(len(rows)):
                if len(keep) >= MAX_ROWS:
                    break
                keep.add(i)
            rows = [r for i, r in enumerate(rows) if i in keep]
        labels = {str(k)[:60]: str(v)[:60] for k, v in (req.labels or {}).items() if str(v).strip()}
        spec = ComparisonSpec(
            left_label=req.left.label, right_label=req.right.label, rows=rows, labels=labels
        )
        refs = [data.canonical(req.left.ref), data.canonical(req.right.ref)]
        return Resolved(spec=spec, refs=list(dict.fromkeys(refs)))

    def describe(self, spec: Any) -> str:
        s: ComparisonSpec = spec
        lines = [
            tr(
                "Comparison of {left} and {right} on {count} items.",
                left=s.left_label,
                right=s.right_label,
                count=len(s.rows),
            )
        ]
        for r in s.rows:
            if r.marked:
                delta = (
                    tr(" (difference {delta})", delta=_fmt(r.delta)) if r.delta is not None else ""
                )
                lines.append(
                    tr(
                        "Marked: {key}: {left} {left_value}, {right} {right_value}{delta}.",
                        key=s.shown(r.key),
                        left=s.left_label,
                        left_value=s.shown(r.left),
                        right=s.right_label,
                        right_value=s.shown(r.right),
                        delta=delta,
                    )
                )
        same = sum(1 for r in s.rows if not r.differs)
        if same:
            lines.append(tr("{count} item(s) agree.", count=same))
        return "\n".join(lines)

    def model_texts(self, spec: Any) -> list[str]:
        s: ComparisonSpec = spec
        return [s.left_label, s.right_label, *s.labels.values()]

    def size(self, spec: Any) -> tuple[float, float]:
        s: ComparisonSpec = spec
        return (8.0, 0.3 * (len(s.rows) + 1))

    def draw(self, spec: Any, fig: Any) -> None:
        s: ComparisonSpec = spec
        ax = fig.add_subplot(111)
        ax.axis("off")
        cells = [
            [
                style.short(s.shown(r.key), 28),
                style.short(s.shown(r.left), 20),
                style.short(s.shown(r.right), 20),
                _delta(r),
            ]
            for r in s.rows
        ]
        table = ax.table(
            cellText=cells,
            colLabels=["", style.short(s.left_label, 22), style.short(s.right_label, 22), "Δ"],
            loc="upper center",
            bbox=(0.0, 0.0, 1.0, 1.0),
            cellLoc="left",
            colWidths=[0.34, 0.24, 0.24, 0.18],
        )
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        for (r, _c), cell in table.get_celld().items():
            cell.set_edgecolor(style.GRID)
            if r == 0:
                cell.set_text_props(fontweight="bold", color=style.TEXT)
                cell.set_facecolor(style.NEUTRAL_FILL)
            elif s.rows[r - 1].marked:
                cell.set_facecolor(style.MARK_FILL)
                cell.set_text_props(fontweight="bold")

    def html(self, spec: Any) -> str:
        s: ComparisonSpec = spec
        rows = "".join(
            f'<tr class="{"markrow" if r.marked else ""}">'
            f"<th{wrap(s.shown(r.key))}>{html.escape(s.shown(r.key))}</th>"
            f"<td{wrap(s.shown(r.left))}>{html.escape(s.shown(r.left))}</td>"
            f"<td{wrap(s.shown(r.right))}>{html.escape(s.shown(r.right))}</td>"
            f"<td>{html.escape(_delta(r))}</td></tr>"
            for r in s.rows
        )
        return (
            f'<table class="qm-table"><thead><tr><th></th><th>{html.escape(s.left_label)}</th>'
            f"<th>{html.escape(s.right_label)}</th><th>{html.escape(tr('Difference'))}</th>"
            "</tr></thead>"
            f"<tbody>{rows}</tbody></table>"
        )


register(ComparisonHandler())
