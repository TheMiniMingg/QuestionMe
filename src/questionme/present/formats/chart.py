"""Annotated chart: a series from the evidence with the point, range or level marked."""

from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from questionme.i18n import N_, tr
from questionme.present import style
from questionme.present.data import DataSources, PresentationError, as_number, same_value
from questionme.present.formats.base import (
    FormatHandler,
    RequestModel,
    Resolved,
    SpecModel,
    register,
)

MAX_POINTS = 600
MAX_SERIES = 4

Scalar = str | float | int


class SeriesRequest(RequestModel):
    name: str = Field(min_length=1, max_length=60)
    ref: str
    y: str
    """Path to the values, such as ``data.history[*].close``."""
    x: str | None = None
    """Path to the x values (dates or numbers); omit to use the position."""


class MarkRequest(RequestModel):
    kind: Literal["point", "range", "level"]
    label: str = Field(min_length=1, max_length=120)
    series: str | None = None
    """For a point: which series (default the first)."""
    x: Scalar | None = None
    """A point's x, or a range's start: must be an x value present in the data."""
    x_end: Scalar | None = None
    at: Literal["max", "min", "first", "last"] | None = None
    """A point picked by code instead of by x."""
    ref: str | None = None
    path: str | None = None
    """A level's value, looked up in a calculation or fetched item."""


class ChartRequest(RequestModel):
    chart: Literal["line", "bar", "scatter", "histogram"] = "line"
    x_label: str = Field(default="", max_length=60)
    y_label: str = Field(default="", max_length=60)
    series: list[SeriesRequest] = Field(min_length=1)
    marks: list[MarkRequest] = Field(min_length=1, max_length=4)


class ChartSeries(SpecModel):
    name: str
    x: list[Scalar]
    y: list[float | None]


class ChartMark(SpecModel):
    kind: Literal["point", "range", "level"]
    label: str
    series: str | None = None
    x: Scalar | None = None
    x_end: Scalar | None = None
    y: float | None = None


class ChartSpec(SpecModel):
    chart: Literal["line", "bar", "scatter", "histogram"]
    x_label: str = ""
    y_label: str = ""
    x_is_date: bool = False
    series: list[ChartSeries]
    marks: list[ChartMark]
    points_total: int
    """Points before thinning (charts keep at most 600 per series)."""


def _parse_date(value: Any) -> datetime | None:
    if not isinstance(value, str) or len(value) < 10:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        if value != 0 and (abs(value) >= 1e6 or abs(value) < 1e-3):
            return f"{value:.4g}"
        return f"{value:,.4f}".rstrip("0").rstrip(".")
    return str(value)


def _thin(n: int, keep: set[int]) -> list[int]:
    """Indexes to keep when a series is longer than MAX_POINTS (marked points always kept)."""
    if n <= MAX_POINTS:
        return list(range(n))
    step = math.ceil(n / (MAX_POINTS - len(keep) - 2))
    chosen = set(range(0, n, step)) | keep | {0, n - 1}
    return sorted(chosen)


class ChartHandler(FormatHandler):
    name = "chart"
    label = "Annotated chart"
    when = (
        "A series or distribution from the evidence (prices, returns, an equity curve, fills, "
        "a backtest metric over time) where the question is about a specific point, stretch "
        "or level that is easier to see than to describe."
    )
    request_help = (
        '{"chart": "line"|"bar"|"scatter"|"histogram", "x_label": str, "y_label": str, '
        '"series": [{"name": str, "ref": ref, "y": path, "x": path|null}] (1 to 4), '
        '"marks": [{"kind": "point", "label": str, "series": name|null, "x": an x value in '
        'the data | "at": "max"|"min"|"first"|"last"} | {"kind": "range", "label": str, "x": '
        'start x, "x_end": end x} | {"kind": "level", "label": str, "ref": ref, "path": '
        "path}] (1 to 4)}. For a histogram, y is the list of values and marks are levels."
    )
    request_model = ChartRequest
    spec_model = ChartSpec

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        req: ChartRequest = request
        if len(req.series) > MAX_SERIES:
            raise PresentationError(f"a chart shows at most {MAX_SERIES} series")
        refs: list[str] = []
        raw: list[tuple[str, list[Scalar], list[float | None]]] = []
        for s in req.series:
            ys_raw = data.select(s.ref, s.y)
            if not isinstance(ys_raw, list) or not ys_raw:
                raise PresentationError(f"series {s.name!r}: {s.y!r} is not a non-empty list")
            ys = [as_number(v) for v in ys_raw]
            if all(v is None for v in ys):
                raise PresentationError(f"series {s.name!r} has no numeric values")
            if s.x is not None:
                xs_raw = data.select(s.ref, s.x)
                if not isinstance(xs_raw, list) or len(xs_raw) != len(ys):
                    raise PresentationError(f"series {s.name!r}: x and y lengths differ")
                xs: list[Scalar] = []
                for v in xs_raw:
                    if isinstance(v, bool) or not isinstance(v, str | int | float):
                        raise PresentationError(f"series {s.name!r}: x values must be scalars")
                    xs.append(v)
            else:
                xs = list(range(len(ys)))
            raw.append((s.name[:60], xs, ys))
            refs.append(data.canonical(s.ref))
        names = [r[0] for r in raw]
        if len(set(names)) != len(names):
            raise PresentationError("series names must differ")

        marks: list[ChartMark] = []
        keep: dict[str, set[int]] = {n: set() for n in names}
        for m in req.marks:
            if m.kind == "level":
                if not (m.ref and m.path):
                    raise PresentationError("a level mark needs a ref and a path")
                level = as_number(data.select(m.ref, m.path))
                if level is None:
                    raise PresentationError("a level mark's value is empty")
                marks.append(ChartMark(kind="level", label=m.label, y=level))
                refs.append(data.canonical(m.ref))
                continue
            if req.chart == "histogram":
                raise PresentationError("a histogram marks levels, not points or ranges")
            name = m.series or names[0]
            found = next((r for r in raw if r[0] == name), None)
            if found is None:
                raise PresentationError(f"mark names unknown series {name!r}")
            _, xs, ys = found
            if m.kind == "point":
                idx = self._point_index(m, xs, ys)
                keep[name].add(idx)
                marks.append(
                    ChartMark(kind="point", label=m.label, series=name, x=xs[idx], y=ys[idx])
                )
            else:
                if m.x is None or m.x_end is None:
                    raise PresentationError("a range mark needs x and x_end from the data")
                i0 = self._x_index(m.x, xs)
                i1 = self._x_index(m.x_end, xs)
                lo, hi = sorted((i0, i1))
                keep[name] |= {lo, hi}
                marks.append(
                    ChartMark(kind="range", label=m.label, series=name, x=xs[lo], x_end=xs[hi])
                )

        total = max(len(r[1]) for r in raw)
        series: list[ChartSeries] = []
        for name, xs, ys in raw:
            if req.chart == "histogram":
                idx = list(range(min(len(ys), 5000)))
            else:
                idx = _thin(len(xs), keep[name])
            series.append(ChartSeries(name=name, x=[xs[i] for i in idx], y=[ys[i] for i in idx]))
        x_is_date = req.chart != "histogram" and all(
            _parse_date(x) is not None for s in series for x in s.x[:50]
        )
        spec = ChartSpec(
            chart=req.chart,
            x_label=req.x_label,
            y_label=req.y_label,
            x_is_date=x_is_date,
            series=series,
            marks=marks,
            points_total=total,
        )
        return Resolved(spec=spec, refs=list(dict.fromkeys(refs)))

    @staticmethod
    def _x_index(x: Scalar, xs: list[Scalar]) -> int:
        for i, v in enumerate(xs):
            if same_value(x, v):
                return i
        raise PresentationError(f"x value {str(x)[:40]!r} is not in the data")

    def _point_index(self, m: MarkRequest, xs: list[Scalar], ys: list[float | None]) -> int:
        if m.at is not None:
            valid = [(i, y) for i, y in enumerate(ys) if y is not None]
            if m.at == "first":
                return valid[0][0]
            if m.at == "last":
                return valid[-1][0]
            pick = max if m.at == "max" else min
            return pick(valid, key=lambda t: t[1])[0]
        if m.x is None:
            raise PresentationError("a point mark needs an x from the data or 'at'")
        idx = self._x_index(m.x, xs)
        if ys[idx] is None:
            raise PresentationError("the marked point has no value")
        return idx

    # -- words --------------------------------------------------------------------------

    def describe(self, spec: Any) -> str:
        s: ChartSpec = spec
        kind = tr(
            {"line": N_("Line chart"), "bar": N_("Bar chart"), "scatter": N_("Scatter plot")}.get(
                s.chart, N_("Histogram")
            )
        )
        lines = []
        for ser in s.series:
            vals = [v for v in ser.y if v is not None]
            if not vals:
                lines.append(
                    tr("{kind} of {series}: no values to show.", kind=kind, series=ser.name)
                )
            elif s.chart == "histogram":
                lines.append(
                    tr(
                        "{kind} of {series}: {count} values from {low} to {high}.",
                        kind=kind,
                        series=ser.name,
                        count=len(vals),
                        low=_fmt(min(vals)),
                        high=_fmt(max(vals)),
                    )
                )
            else:
                lines.append(
                    tr(
                        "{kind} of {series}: {count} points from {start} to {end}, low {low}, "
                        "high {high}, last {last}.",
                        kind=kind,
                        series=ser.name
                        + (
                            tr(" ({detail})", detail=s.y_label)
                            if s.y_label and s.y_label.casefold() not in ser.name.casefold()
                            else ""
                        ),
                        count=len(ser.x),
                        start=ser.x[0],
                        end=ser.x[-1],
                        low=_fmt(min(vals)),
                        high=_fmt(max(vals)),
                        last=_fmt(vals[-1]),
                    )
                )
        if s.points_total > max(len(ser.x) for ser in s.series):
            lines.append(
                tr("Thinned from {count} points; marked points kept.", count=s.points_total)
            )
        for m in s.marks:
            if m.kind == "point":
                lines.append(
                    tr(
                        "Marked point: {series} at {x} = {y} ({label}).",
                        series=m.series,
                        x=m.x,
                        y=_fmt(m.y),
                        label=m.label,
                    )
                )
            elif m.kind == "range":
                lines.append(
                    tr(
                        "Marked range: {start} to {end} on {series} ({label}).",
                        start=m.x,
                        end=m.x_end,
                        series=m.series,
                        label=m.label,
                    )
                )
            else:
                lines.append(tr("Marked level: {y} ({label}).", y=_fmt(m.y), label=m.label))
        return "\n".join(lines)

    def model_texts(self, spec: Any) -> list[str]:
        s: ChartSpec = spec
        return [s.x_label, s.y_label, *(x.name for x in s.series), *(m.label for m in s.marks)]

    # -- picture ------------------------------------------------------------------------

    def draw(self, spec: Any, fig: Any) -> None:
        s: ChartSpec = spec
        ax = fig.add_subplot(111)
        style.base_axes(ax)

        def xv(values: list[Scalar]) -> list[Any]:
            return [_parse_date(v) for v in values] if s.x_is_date else list(values)

        # Text x values, and every bar chart without dates, share one list of categories
        # across all series, so each value and mark sits under its own label.
        categorical = s.chart != "histogram" and (
            (s.chart == "bar" and not s.x_is_date)
            or (not s.x_is_date and any(isinstance(v, str) for ser in s.series for v in ser.x))
        )
        cats: dict[Any, int] = {}
        if categorical:
            for ser in s.series:
                for v in ser.x:
                    cats.setdefault(v, len(cats))
        if s.chart == "histogram":
            for i, ser in enumerate(s.series):
                vals = [v for v in ser.y if v is not None]
                ax.hist(
                    vals,
                    bins=min(40, max(5, int(math.sqrt(len(vals))))),
                    color=style.SERIES[i],
                    alpha=0.85 if len(s.series) == 1 else 0.55,
                    edgecolor=style.SURFACE,
                    linewidth=1,
                    label=ser.name,
                )
        else:
            n = len(s.series)
            width = 0.8 / n
            for i, ser in enumerate(s.series):
                color = style.SERIES[i]
                xs = [cats[v] for v in ser.x] if categorical else xv(ser.x)
                if s.chart == "line":
                    ax.plot(xs, ser.y, color=color, linewidth=2, label=ser.name)
                elif s.chart == "scatter":
                    ax.scatter(xs, ser.y, color=color, s=18, label=ser.name, zorder=3)
                else:
                    if categorical:
                        pos = [p + (i - (n - 1) / 2) * width for p in xs]
                        ax.bar(
                            pos,
                            [v or 0 for v in ser.y],
                            width=width * 0.92,
                            color=color,
                            label=ser.name,
                        )
                    else:
                        ax.bar(xs, [v or 0 for v in ser.y], color=color, label=ser.name)
            if categorical:
                labels = [style.short(str(v), 14) for v in cats]
                ax.set_xticks(range(len(labels)), labels, rotation=30 if len(labels) > 6 else 0)

        for m in s.marks:
            label = style.short(m.label, 60)
            if m.kind == "level" and m.y is not None:
                if s.chart == "histogram":
                    ax.axvline(m.y, color=style.MARK, linewidth=2, linestyle="--")
                    right_side = _axes_fraction(ax, m.y, None)[0] > 0.6
                    ax.annotate(
                        label,
                        xy=(m.y, 1),
                        xycoords=("data", "axes fraction"),
                        xytext=(-4 if right_side else 4, -12),
                        textcoords="offset points",
                        ha="right" if right_side else "left",
                        color=style.TEXT,
                        fontsize=9,
                        fontweight="bold",
                    )
                else:
                    ax.axhline(m.y, color=style.MARK, linewidth=1.5, linestyle="--")
                    ax.annotate(
                        label,
                        xy=(0, m.y),
                        xycoords=("axes fraction", "data"),
                        xytext=(4, 4),
                        textcoords="offset points",
                        color=style.TEXT,
                        fontsize=9,
                        fontweight="bold",
                    )
                continue
            if m.kind == "point" and m.x is not None:
                px: Any = cats[m.x] if categorical else xv([m.x])[0]
                ax.scatter(
                    [px],
                    [m.y],
                    s=120,
                    facecolor="none",
                    edgecolor=style.MARK,
                    linewidth=2.5,
                    zorder=5,
                )
                ax.scatter([px], [m.y], s=22, color=style.MARK, zorder=6)
                # Near the right or top edge the callout goes the other way, so it stays
                # inside the chart (check finding L6: a last-point callout ran past it).
                fx, fy = _axes_fraction(ax, px, m.y)
                left, below = fx > 0.6, fy > 0.85
                ax.annotate(
                    label,
                    xy=(px, m.y),
                    xytext=(-10 if left else 10, -16 if below else 14),
                    textcoords="offset points",
                    ha="right" if left else "left",
                    va="top" if below else "baseline",
                    color=style.TEXT,
                    fontsize=9,
                    fontweight="bold",
                    arrowprops={"arrowstyle": "-", "color": style.MARK, "linewidth": 1.2},
                    bbox={"boxstyle": "round,pad=0.25", "fc": style.SURFACE, "ec": style.MARK},
                    zorder=7,
                )
            elif m.kind == "range" and m.x is not None and m.x_end is not None:
                if categorical:
                    x0, x1 = cats[m.x] - 0.5, cats[m.x_end] + 0.5
                else:
                    x0, x1 = xv([m.x])[0], xv([m.x_end])[0]
                ax.axvspan(x0, x1, color=style.MARK_FILL, zorder=0)
                ax.axvline(x0, color=style.MARK, linewidth=1)
                ax.axvline(x1, color=style.MARK, linewidth=1)
                right_side = _axes_fraction(ax, x0, None)[0] > 0.6
                ax.annotate(
                    label,
                    xy=(x1 if right_side else x0, 1),
                    xycoords=("data", "axes fraction"),
                    xytext=(-4 if right_side else 4, -12),
                    textcoords="offset points",
                    ha="right" if right_side else "left",
                    color=style.TEXT,
                    fontsize=9,
                    fontweight="bold",
                )
        if s.x_label:
            ax.set_xlabel(s.x_label, color=style.TEXT_2, fontsize=9)
        if s.y_label:
            ax.set_ylabel(s.y_label, color=style.TEXT_2, fontsize=9)
        if len(s.series) > 1:
            ax.legend(frameon=False, fontsize=9, loc="best")
        if s.x_is_date:
            ax.xaxis.set_major_formatter(_date_axis(ax, [d for ser in s.series for d in xv(ser.x)]))


def _date_axis(ax: Any, dates: list[Any]) -> Any:
    """Tick labels for a date axis, in the interface language.

    Ticks name days and months (Chinese ones as numbers with 年/月 and no leading zero:
    "6月", not "06月"). The corner label gives what the ticks leave out: the year, plus the
    month only when every point is in one month (matplotlib's default names the last tick's
    month, so a June to September chart said "2026-Oct")."""
    from matplotlib.dates import AutoDateLocator, ConciseDateFormatter

    from questionme.i18n import ZH_CN, current

    locator = AutoDateLocator()
    ax.xaxis.set_major_locator(locator)
    one_month = len({(d.year, d.month) for d in dates if hasattr(d, "month")}) <= 1
    if current() != ZH_CN:
        month = "%Y-%b" if one_month else "%Y"
        offsets = ["", "%Y", month, "%Y-%b-%d", "%Y-%b-%d", "%Y-%b-%d %H:%M"]
        return ConciseDateFormatter(locator, offset_formats=offsets)

    class ZhDates(ConciseDateFormatter):
        """Month names would be English; Chinese dates are numbers with 年/月/日."""

        def format_ticks(self, values: Any) -> list[str]:
            return [_zh_unpadded(label) for label in super().format_ticks(values)]

        def get_offset(self) -> str:
            return _zh_unpadded(super().get_offset())

    month = "%Y年%m月" if one_month else "%Y年"
    return ZhDates(
        locator,
        formats=["%Y年", "%m月", "%d", "%H:%M", "%H:%M", "%S.%f"],
        zero_formats=["", "%Y年", "%m月", "%m月%d日", "%H:%M", "%H:%M"],
        offset_formats=["", "%Y年", month, "%Y年%m月%d日", "%Y年%m月%d日", "%Y年%m月%d日 %H:%M"],
    )


#: A zero strftime puts before a month or day number ("06月", "05").
_LEADING_ZERO = re.compile(r"(?<![0-9])0(?=[1-9](?:[月日]|$))")


def _zh_unpadded(label: str) -> str:
    return _LEADING_ZERO.sub("", label)


register(ChartHandler())


def _axes_fraction(ax: Any, x: Any, y: Any) -> tuple[float, float]:
    """Where a data point sits in the chart, 0 to 1 across and up (0, 0 when unknown; ``y``
    may be ``None`` for an x position only)."""
    try:
        ax.autoscale_view()
        ylo, yhi = ax.get_ylim()
        yv = ax.convert_yunits(y) if y is not None else (ylo + yhi) / 2
        point = ax.transData.transform((ax.convert_xunits(x), yv))
        fx, fy = ax.transAxes.inverted().transform(point)
        return float(fx), float(fy)
    except Exception:  # a picture never fails over where a label goes
        return 0.0, 0.0
