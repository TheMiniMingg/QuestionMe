"""Worked example or scenario grid: a calculation's inputs and outputs, the result marked."""

from __future__ import annotations

import html
from typing import Any

from pydantic import Field

from questionme.i18n import N_, item_sep, tr
from questionme.present import style
from questionme.present.data import (
    DataSources,
    PresentationError,
    as_number,
    as_scalar,
)
from questionme.present.formats.base import (
    FormatHandler,
    RequestModel,
    Resolved,
    SpecModel,
    register,
    wrap,
)

MAX_ITEMS = 12
MAX_GRID = 15

Cell = str | float | int | bool | None


class GridCellRequest(RequestModel):
    row: int = Field(ge=0)
    col: int = Field(ge=0)


class GridRequest(RequestModel):
    path: str
    """Path (in the same result) to a list of rows of numbers."""
    rows: str | None = None
    """Path to the row labels (for example the prices)."""
    columns: str | None = None
    """Path to the column labels (for example the dates)."""
    row_label: str = Field(default="", max_length=40)
    column_label: str = Field(default="", max_length=40)
    mark: list[GridCellRequest] = Field(default_factory=list, max_length=6)


class WorkedRequest(RequestModel):
    ref: str
    inputs: list[str] | None = None
    """Input keys to show (default: up to 12 scalar inputs)."""
    outputs: list[str] | None = None
    """Output keys to show (default: up to 12 scalar outputs)."""
    mark: list[str] = Field(default_factory=list, max_length=4)
    """Output keys the question is about."""
    grid: GridRequest | None = None
    labels: dict[str, str] | None = None
    """Names to show for input and output keys ("max_drawdown" -> "Largest drawdown")."""


class Item(SpecModel):
    key: str
    value: Cell
    marked: bool = False


class Grid(SpecModel):
    row_label: str
    column_label: str
    row_values: list[Cell]
    column_values: list[Cell]
    cells: list[list[float | None]]
    marked: list[tuple[int, int]]


class WorkedSpec(SpecModel):
    source: str
    """Calculation function (or fetched locator) the example comes from."""
    calculated: bool
    ad_hoc: bool = False
    """The calculation is code the review wrote, not a tested function (computed ad hoc)."""
    inputs: list[Item]
    outputs: list[Item]
    grid: Grid | None = None
    labels: dict[str, str] = Field(default_factory=dict)

    def name(self, key: str) -> str:
        """An input or output as it is shown: its label when it has one."""
        return self.labels.get(key, key)


def _fmt(v: Cell) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:,.6g}"
    return str(v)


def _items(record: Any, keys: list[str] | None, marks: set[str]) -> list[Item]:
    if not isinstance(record, dict):
        return []
    if keys is None:
        keys = [k for k, v in record.items() if not isinstance(v, dict | list)]
    if len(keys) > MAX_ITEMS:  # keep every marked key, then the others in order
        marked = [k for k in keys if k in marks]
        if len(marked) > MAX_ITEMS:
            raise PresentationError(f"too many marked keys to show (limit {MAX_ITEMS})")
        room = MAX_ITEMS - len(marked)
        others = [k for k in keys if k not in marks][:room]
        keys = [k for k in keys if k in marked or k in others]
    out: list[Item] = []
    for k in keys:
        if k not in record:
            raise PresentationError(f"no key {k!r} in the result")
        out.append(Item(key=k, value=as_scalar(record[k], limit=60), marked=k in marks))
    return out


class WorkedExampleHandler(FormatHandler):
    name = "worked_example"
    label = "Worked example or scenario grid"
    when = (
        "The question turns on a calculation: show its inputs and outputs with the result in "
        "question marked, or a grid of outcomes (P/L over price and date, a parameter sweep) "
        "with the cells in question marked."
    )
    request_help = (
        '{"ref": calc ref (or a fetched item for a grid), "inputs": [key]|null, "outputs": '
        '[key]|null, "mark": [output keys in question], "grid": null | {"path": path to rows '
        'of numbers, "rows": path to row labels|null, "columns": path to column labels|null, '
        '"row_label": str, "column_label": str, "mark": [{"row": i, "col": j}]}, "labels": '
        "{key: name}|null (names in the question's language for keys named like code fields)}"
    )
    request_model = WorkedRequest
    spec_model = WorkedSpec

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        req: WorkedRequest = request
        root = data.root(req.ref)
        source = data.source(req.ref)
        calculated = data.is_calc(req.ref)
        outputs_root = root.get("outputs") if calculated else root.get("data")
        inputs_root = root.get("inputs") if calculated else None
        missing = [
            k for k in req.mark if not isinstance(outputs_root, dict) or k not in outputs_root
        ]
        if missing:
            raise PresentationError(f"marked output {missing[0]!r} is not in the result")
        inputs = _items(inputs_root, req.inputs, set())
        outputs = _items(outputs_root, req.outputs, set(req.mark))
        for k in req.mark:
            if k not in {o.key for o in outputs}:
                outputs.append(
                    Item(key=k, value=as_scalar(outputs_root[k], limit=60), marked=True)  # type: ignore[index]
                )
        grid = self._grid(req.grid, data, req.ref) if req.grid else None
        if not (req.mark or (grid and grid.marked)):
            raise PresentationError("a worked example must mark an output or grid cell")
        spec = WorkedSpec(
            source=source.title or source.ref,
            calculated=calculated,
            ad_hoc=source.ad_hoc,
            inputs=inputs,
            outputs=outputs,
            grid=grid,
            labels={
                k: str(v)[:40]
                for k, v in (req.labels or {}).items()
                if v and k in {i.key for i in [*inputs, *outputs]}
            },
        )
        return Resolved(spec=spec, refs=[source.ref])

    @staticmethod
    def _grid(req: GridRequest, data: DataSources, ref: str) -> Grid:
        rows = data.select(ref, req.path)
        if not isinstance(rows, list) or not rows or not all(isinstance(r, list) for r in rows):
            raise PresentationError("a grid must be a list of rows")
        if len(rows) > MAX_GRID or max(len(r) for r in rows) > MAX_GRID:
            raise PresentationError(f"a grid shows at most {MAX_GRID} by {MAX_GRID} cells")
        cells = [[as_number(v) for v in r] for r in rows]
        width = max(len(r) for r in cells)
        cells = [r + [None] * (width - len(r)) for r in cells]
        row_values = data.select(ref, req.rows) if req.rows else list(range(1, len(cells) + 1))
        col_values = data.select(ref, req.columns) if req.columns else list(range(1, width + 1))
        if not isinstance(row_values, list) or len(row_values) != len(cells):
            raise PresentationError("grid row labels do not match its rows")
        if not isinstance(col_values, list) or len(col_values) != width:
            raise PresentationError("grid column labels do not match its columns")
        marked = []
        for m in req.mark:
            if m.row >= len(cells) or m.col >= width:
                raise PresentationError(f"grid cell {m.row},{m.col} is outside the grid")
            marked.append((m.row, m.col))
        return Grid(
            row_label=req.row_label,
            column_label=req.column_label,
            row_values=[as_scalar(v, limit=20) for v in row_values],
            column_values=[as_scalar(v, limit=20) for v in col_values],
            cells=cells,
            marked=marked,
        )

    def describe(self, spec: Any) -> str:
        s: WorkedSpec = spec
        lines = [
            tr(
                "Worked example computed ad hoc by code this review wrote ({source}), not by a "
                "tested calculation.",
                source=s.source,
            )
            if s.ad_hoc
            else tr("Worked example from the tested calculation {source}.", source=s.source)
            if s.calculated
            else tr("Worked example from {source}.", source=s.source)
        ]
        if s.inputs:
            items = item_sep().join(f"{s.name(i.key)} = {_fmt(i.value)}" for i in s.inputs)
            lines.append(tr("Inputs: {items}.", items=items))
        if s.outputs:
            items = item_sep().join(
                f"{'>> ' if o.marked else ''}{s.name(o.key)} = {_fmt(o.value)}" for o in s.outputs
            )
            lines.append(tr("Outputs: {items}.", items=items))
        if s.grid:
            g = s.grid
            lines.append(
                tr(
                    "Grid of {rows} {row_label} by {columns} {column_label}.",
                    rows=len(g.cells),
                    row_label=g.row_label or tr("rows"),
                    columns=len(g.cells[0]),
                    column_label=g.column_label or tr("columns"),
                )
            )
            for r, c in g.marked:
                lines.append(
                    tr(
                        "Marked cell: {row_label} {row_value}, {column_label} {column_value} = "
                        "{value}.",
                        row_label=g.row_label or tr("row"),
                        row_value=_fmt(g.row_values[r]),
                        column_label=g.column_label or tr("column"),
                        column_value=_fmt(g.column_values[c]),
                        value=_fmt(g.cells[r][c]),
                    )
                )
        return "\n".join(lines)

    def model_texts(self, spec: Any) -> list[str]:
        s: WorkedSpec = spec
        grid = [s.grid.row_label, s.grid.column_label] if s.grid else []
        return [*grid, *s.labels.values()]

    def size(self, spec: Any) -> tuple[float, float]:
        s: WorkedSpec = spec
        items = len(s.inputs) + len(s.outputs)
        table = 0.3 * (items + 1) if items else 0.0
        if s.grid:
            width = min(12.0, 2.0 + 0.8 * len(s.grid.cells[0]))
            return (max(width, 6.0) if items else width, 1.4 + 0.42 * len(s.grid.cells) + table)
        return (8.0, table)

    def draw(self, spec: Any, fig: Any) -> None:
        s: WorkedSpec = spec
        items = len(s.inputs) + len(s.outputs)
        if s.grid and items:
            # Both: the inputs and outputs (a marked output must never be left out), then
            # the grid.
            top, bottom = fig.subplots(
                2, 1, height_ratios=[0.3 * (items + 1), 1.4 + 0.42 * len(s.grid.cells)]
            )
            self._draw_items(s, top)
            self._draw_grid(s.grid, bottom)
            return
        ax = fig.add_subplot(111)
        if s.grid:
            self._draw_grid(s.grid, ax)
            return
        self._draw_items(s, ax)

    @staticmethod
    def _draw_items(s: WorkedSpec, ax: Any) -> None:
        ax.axis("off")
        rows = [[tr(KIND_INPUT), s.name(i.key), _fmt(i.value)] for i in s.inputs] + [
            [tr(KIND_OUTPUT), s.name(o.key), _fmt(o.value)] for o in s.outputs
        ]
        table = ax.table(
            cellText=[[a, style.short(b, 30), style.short(c, 24)] for a, b, c in rows],
            colLabels=["", "", style.short(s.source, 30)],
            loc="upper center",
            bbox=(0.0, 0.0, 1.0, 1.0),
            cellLoc="left",
            colWidths=[0.16, 0.46, 0.38],
        )
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        marked_rows = {len(s.inputs) + i + 1 for i, o in enumerate(s.outputs) if o.marked}
        for (r, _c), cell in table.get_celld().items():
            cell.set_edgecolor(style.GRID)
            if r == 0:
                cell.set_text_props(fontweight="bold")
                cell.set_facecolor(style.NEUTRAL_FILL)
            elif r in marked_rows:
                cell.set_facecolor(style.MARK_FILL)
                cell.set_text_props(fontweight="bold")

    @staticmethod
    def _draw_grid(g: Grid, ax: Any) -> None:
        import numpy as np
        from matplotlib.colors import TwoSlopeNorm
        from matplotlib.patches import Rectangle

        values = np.array([[np.nan if v is None else v for v in r] for r in g.cells], dtype=float)
        finite = values[np.isfinite(values)]
        lo, hi = (float(finite.min()), float(finite.max())) if finite.size else (0.0, 1.0)
        if lo < 0 < hi:
            norm: Any = TwoSlopeNorm(vmin=lo, vcenter=0.0, vmax=hi)
            cmap = "RdBu"
        else:
            norm = None
            cmap = "Blues"
        ax.imshow(values, cmap=cmap, norm=norm, aspect="auto", alpha=0.55)
        for r, row in enumerate(g.cells):
            for c, v in enumerate(row):
                ax.text(
                    c,
                    r,
                    _fmt(v),
                    ha="center",
                    va="center",
                    fontsize=8,
                    color=style.TEXT,
                    fontweight="bold" if (r, c) in g.marked else "normal",
                )
        for r, c in g.marked:
            ax.add_patch(
                Rectangle((c - 0.5, r - 0.5), 1, 1, fill=False, edgecolor=style.MARK, linewidth=3)
            )
        ax.set_xticks(range(len(g.column_values)), [_fmt(v) for v in g.column_values], fontsize=8)
        ax.set_yticks(range(len(g.row_values)), [_fmt(v) for v in g.row_values], fontsize=8)
        ax.set_xlabel(g.column_label, color=style.TEXT_2, fontsize=9)
        ax.set_ylabel(g.row_label, color=style.TEXT_2, fontsize=9)
        ax.tick_params(length=0, colors=style.TEXT_2)
        for side in ax.spines.values():
            side.set_visible(False)

    def html(self, spec: Any) -> str | None:
        s: WorkedSpec = spec
        parts: list[str] = []
        if s.inputs or s.outputs:
            rows = "".join(
                f'<tr class="{"markrow" if i.marked else ""}"><th>{html.escape(tr(kind))}</th>'
                f"<td{wrap(s.name(i.key))}>{html.escape(s.name(i.key))}</td>"
                f"<td{wrap(_fmt(i.value))}>{html.escape(_fmt(i.value))}</td></tr>"
                for kind, items in ((KIND_INPUT, s.inputs), (KIND_OUTPUT, s.outputs))
                for i in items
            )
            parts.append(
                f'<table class="qm-table"><thead><tr><th class="w" colspan="3">'
                f"{html.escape(s.source)}</th></tr></thead><tbody>{rows}</tbody></table>"
            )
        if s.grid:
            parts.append(_grid_html(s.grid))
        return "".join(parts)


KIND_INPUT = N_("Input")
KIND_OUTPUT = N_("Output")


def _heat(value: float | None, scale: float) -> str:
    """A light background for a grid cell: blue for gains, red for losses, stronger with
    size. Translucent, so it reads on the light and the dark page alike."""
    if value is None or scale <= 0:
        return ""
    alpha = round(0.08 + 0.3 * min(1.0, abs(value) / scale), 2)
    rgb = "37,125,224" if value >= 0 else "236,70,71"
    return f' style="background: rgba({rgb},{alpha})"'


def _grid_html(g: Grid) -> str:
    finite = [abs(v) for row in g.cells for v in row if v is not None]
    scale = max(finite) if finite else 0.0
    marked = set(g.marked)
    corner = html.escape(" \\ ".join(x for x in (g.row_label, g.column_label) if x))
    head = "".join(f"<th>{html.escape(_fmt(v))}</th>" for v in g.column_values)
    body = "".join(
        f"<tr><th>{html.escape(_fmt(g.row_values[r]))}</th>"
        + "".join(
            f'<td class="mark"><b>{html.escape(_fmt(v))}</b></td>'
            if (r, c) in marked
            else f"<td{_heat(v, scale)}>{html.escape(_fmt(v))}</td>"
            for c, v in enumerate(row)
        )
        + "</tr>"
        for r, row in enumerate(g.cells)
    )
    return (
        f'<table class="qm-table qm-grid"><thead><tr><th>{corner}</th>{head}</tr></thead>'
        f"<tbody>{body}</tbody></table>"
    )


register(WorkedExampleHandler())
