"""Table with the problem rows or cells highlighted, from rows in the evidence."""

from __future__ import annotations

import html
from collections.abc import Mapping
from typing import Any

from pydantic import Field

from questionme.i18n import item_sep, list_sep, tr
from questionme.present import style
from questionme.present.data import (
    DataSources,
    PresentationError,
    as_scalar,
    rows_around,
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

MAX_ROWS = 30
MAX_COLS = 10
CONTEXT = 2

Cell = str | float | int | bool | None


class HighlightRequest(RequestModel):
    row: int | None = Field(default=None, ge=0)
    """Row position in the data (0 = first)."""
    where: dict[str, Cell] | None = None
    """Or: the rows whose columns equal these values."""
    column: str | None = None
    """Highlight one cell of the row instead of the whole row."""


class TableRequest(RequestModel):
    ref: str
    path: str
    """Path to a list of records (dicts) or of rows (lists)."""
    columns: list[str] | None = None
    """For records: which keys to show, in order. For lists: the header names."""
    highlight: list[HighlightRequest] = Field(min_length=1, max_length=10)
    labels: dict[str, str] | None = None
    """Headings to show for columns whose names are field names ("fill_price" -> "Fill
    price"); highlights still name the column itself."""


class TableRow(SpecModel):
    index: int
    """Position in the source data."""
    cells: list[Cell]


class TableHighlight(SpecModel):
    row: int
    """Source position of the row."""
    column: int | None = None


class TableSpec(SpecModel):
    columns: list[str]
    rows: list[TableRow]
    highlights: list[TableHighlight]
    total_rows: int
    columns_named_by_model: bool = False
    """True when the rows had no names and the model named the columns (checked as labels)."""
    labels: dict[str, str] = Field(default_factory=dict)

    def heading(self, column: str) -> str:
        """A column as it is shown: its label when it has one."""
        return self.labels.get(column, column)


def _fmt(value: Cell) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:,.6g}"
    return str(value)


class TableHandler(FormatHandler):
    name = "table"
    label = "Table with highlights"
    when = (
        "Records or rows in the evidence (trades, fills, inputs with their timestamps, "
        "positions, a data-health listing) where the question is about particular rows or "
        "cells."
    )
    request_help = (
        '{"ref": ref, "path": path to a list of records or rows, "columns": [str]|null, '
        '"highlight": [{"row": position} | {"where": {"column": value}}, optionally with '
        '"column": name to highlight one cell] (1 to 10), "labels": {column: heading}|null '
        "(headings in the question's language for columns named like code fields)}"
    )
    request_model = TableRequest
    spec_model = TableSpec

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        req: TableRequest = request
        rows_raw = data.select(req.ref, req.path)
        if not isinstance(rows_raw, list) or not rows_raw:
            raise PresentationError(f"{req.path!r} is not a non-empty list of rows")
        named_by_model = False
        if all(isinstance(r, Mapping) for r in rows_raw):
            keys: list[str] = list(req.columns or [])
            if not keys:
                for r in rows_raw:
                    for k in r:
                        if k not in keys:
                            keys.append(str(k))
            for k in keys:
                if not any(k in r for r in rows_raw):
                    raise PresentationError(f"no row has a column {k!r}")
            keys = keys[:MAX_COLS]
            matrix = [[as_scalar(r.get(k)) for k in keys] for r in rows_raw]
        elif all(isinstance(r, list) for r in rows_raw):
            width = max(len(r) for r in rows_raw)
            named_by_model = bool(req.columns)
            keys = list(req.columns or [f"col {i + 1}" for i in range(width)])[:MAX_COLS]
            if len(keys) < min(width, MAX_COLS):
                raise PresentationError("columns must name every column of the rows")
            matrix = [
                [as_scalar(r[i]) if i < len(r) else None for i in range(len(keys))]
                for r in rows_raw
            ]
        else:
            raise PresentationError("rows must all be records or all be lists")

        highlights: list[TableHighlight] = []
        for h in req.highlight:
            col = None
            if h.column is not None:
                if h.column not in keys:
                    raise PresentationError(f"highlight names unknown column {h.column!r}")
                col = keys.index(h.column)
            if h.row is not None:
                if h.row >= len(matrix):
                    raise PresentationError(f"row {h.row} is not in the data")
                hits = [h.row]
            elif h.where:
                for k in h.where:
                    if k not in keys:
                        raise PresentationError(f"highlight matches unknown column {k!r}")
                hits = [
                    i
                    for i, row in enumerate(matrix)
                    if all(same_value(v, row[keys.index(k)]) for k, v in h.where.items())
                ]
                if not hits:
                    raise PresentationError("no row matches the highlight")
            else:
                raise PresentationError("a highlight needs a row or a where")
            highlights.extend(TableHighlight(row=i, column=col) for i in hits)
        if not highlights:
            raise PresentationError("nothing to highlight")

        shown = rows_around(len(matrix), {h.row for h in highlights}, MAX_ROWS, CONTEXT)
        spec = TableSpec(
            columns=keys,
            rows=[TableRow(index=i, cells=matrix[i]) for i in shown],
            highlights=highlights,
            total_rows=len(matrix),
            columns_named_by_model=named_by_model,
            labels={k: str(v)[:40] for k, v in (req.labels or {}).items() if k in keys and v},
        )
        return Resolved(spec=spec, refs=[data.canonical(req.ref)])

    def model_texts(self, spec: Any) -> list[str]:
        s: TableSpec = spec
        return [*(s.columns if s.columns_named_by_model else []), *s.labels.values()]

    def describe(self, spec: Any) -> str:
        s: TableSpec = spec
        columns = list_sep().join(s.heading(c) for c in s.columns)
        lines = [
            tr(
                "Table of {total} rows with columns {columns} ({shown} shown).",
                total=s.total_rows,
                columns=columns,
                shown=len(s.rows),
            )
            if len(s.rows) < s.total_rows
            else tr(
                "Table of {total} rows with columns {columns}.", total=s.total_rows, columns=columns
            )
        ]
        by_index = {r.index: r for r in s.rows}
        for h in s.highlights:
            row = by_index.get(h.row)
            if row is None:
                continue
            if h.column is not None:
                lines.append(
                    tr(
                        "Highlighted cell: row {row}, {column} = {value}.",
                        row=h.row + 1,
                        column=s.heading(s.columns[h.column]),
                        value=_fmt(row.cells[h.column]),
                    )
                )
            else:
                cells = item_sep().join(
                    f"{s.heading(c)} = {_fmt(v)}"
                    for c, v in zip(s.columns, row.cells, strict=False)
                )
                lines.append(tr("Highlighted row {row}: {cells}.", row=h.row + 1, cells=cells))
        return "\n".join(lines)

    def size(self, spec: Any) -> tuple[float, float]:
        s: TableSpec = spec
        return (min(12.0, 1.6 + 1.3 * len(s.columns)), 0.3 * (len(s.rows) + 1))

    def draw(self, spec: Any, fig: Any) -> None:
        s: TableSpec = spec
        ax = fig.add_subplot(111)
        ax.axis("off")
        cells = [[style.short(_fmt(v), 22) for v in r.cells] for r in s.rows]
        table = ax.table(
            cellText=cells,
            colLabels=[style.short(s.heading(c), 18) for c in s.columns],
            rowLabels=[str(r.index + 1) for r in s.rows],
            loc="upper center",
            bbox=(0.0, 0.0, 1.0, 1.0),
            cellLoc="left",
        )
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        pos = {r.index: i + 1 for i, r in enumerate(s.rows)}
        for (r, _c), cell in table.get_celld().items():
            cell.set_edgecolor(style.GRID)
            if r == 0:
                cell.set_text_props(color=style.TEXT, fontweight="bold")
                cell.set_facecolor(style.NEUTRAL_FILL)
        for h in s.highlights:
            r = pos.get(h.row)
            if r is None:
                continue
            cols = [h.column] if h.column is not None else list(range(len(s.columns)))
            for c in cols:
                cell = table[(r, c)]
                # Fill and weight only: a table draws neighbouring edges over this cell's.
                cell.set_facecolor(style.MARK_FILL)
                cell.set_text_props(fontweight="bold", color=style.TEXT)

    def html(self, spec: Any) -> str:
        s: TableSpec = spec
        marks = {(h.row, h.column) for h in s.highlights}
        head = "".join(
            f"<th{wrap(s.heading(c))}>{html.escape(s.heading(c))}</th>" for c in s.columns
        )
        body: list[str] = []
        last = -1
        for r in s.rows:
            if last >= 0 and r.index != last + 1:
                body.append(f'<tr class="gap"><td colspan="{len(s.columns) + 1}">…</td></tr>')
            last = r.index
            whole = (r.index, None) in marks
            tds = "".join(
                f"<td{wrap(_fmt(v), 'mark' if whole or (r.index, i) in marks else '')}>"
                f"{html.escape(_fmt(v))}</td>"
                for i, v in enumerate(r.cells)
            )
            body.append(
                f'<tr class="{"markrow" if whole else ""}"><th>{r.index + 1}</th>{tds}</tr>'
            )
        return (
            f'<table class="qm-table"><thead><tr><th>#</th>{head}</tr></thead>'
            f"<tbody>{''.join(body)}</tbody></table>"
        )


register(TableHandler())
