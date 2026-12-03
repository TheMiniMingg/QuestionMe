"""Regression tests for the W15 audit: each one failed before its fix."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, ClassVar

import pytest

from present_fakes import fetched, sources
from questionme.present import PresentationError, PresentationOut, build_presentation, render
from questionme.present.build import model_texts
from questionme.present.data import DataSources, rows_around
from questionme.present.formats import FormatHandler, register, unregister
from questionme.present.formats.base import RequestModel, Resolved, SpecModel
from questionme.review.steps import QuestionOut


def _data(**items: Any) -> DataSources:
    base, _ = sources()
    extra = {ref: fetched(f"mcp:fake/{ref}", data=value) for ref, value in items.items()}
    return DataSources(calcs=base.calcs, fetched={**base.fetched, **extra}, evidence=base.evidence)


def _build(fmt: str, request: dict[str, Any], data: DataSources) -> Any:
    return build_presentation(
        PresentationOut(format=fmt, title="Fake", mark_note="the spot", request=request), data
    )


def test_question_out_survives_a_malformed_presentation() -> None:
    base = {
        "hypothesis_id": "hyp_x",
        "text": "Why?",
        "why_it_matters": "money",
        "what_would_resolve": "a check",
    }
    long = QuestionOut.model_validate(
        {**base, "presentation": {"format": "chart", "title": "t" * 900, "mark_note": "m" * 900}}
    )
    assert long.presentation is not None  # kept; trimmed later by the builder
    listed = QuestionOut.model_validate(
        {**base, "presentation": {"format": "chart", "request": []}}
    )
    assert listed.presentation is not None
    with pytest.raises(PresentationError, match="malformed"):
        build_presentation(listed.presentation, sources()[0])
    assert QuestionOut.model_validate({**base, "presentation": "a chart"}).presentation is None


class _Boom(FormatHandler):
    name = "boom_fmt"
    label = "Boom"
    when = "never"
    request_help = "{}"
    request_model: ClassVar[type[RequestModel]] = RequestModel
    spec_model: ClassVar[type[SpecModel]] = SpecModel

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        return Resolved(spec=SpecModel(), refs=[])

    def describe(self, spec: Any) -> str:
        return str(min([]))  # ValueError, as a buggy describe would raise

    def draw(self, spec: Any, fig: Any) -> None:
        pass


def test_any_build_failure_becomes_a_presentation_error() -> None:
    register(_Boom())
    try:
        with pytest.raises(PresentationError, match="ValueError"):
            _build("boom_fmt", {}, sources()[0])
    finally:
        unregister("boom_fmt")


def test_chart_description_handles_a_series_with_no_values() -> None:
    rows = [{"d": i, "v": None} for i in range(10)]
    data = _data(**{"tool:0193ab01": {"rows": rows}})
    req = {
        "chart": "line",
        "series": [
            {"name": "v", "ref": "tool:0193ab01", "x": "data.rows[*].d", "y": "data.rows[*].v"}
        ],
        "marks": [{"kind": "range", "label": "here", "x": 2, "x_end": 4}],
    }
    try:
        p = _build("chart", req, data)
    except PresentationError:
        return  # refusing is fine too; crashing is not
    assert "no values" in p.description


def test_timeline_orders_by_instant_across_time_zones() -> None:
    events = [
        {"at": "2026-01-01T06:00:00Z", "what": "later"},
        {"at": "2026-01-01T10:00:00+05:00", "what": "earlier"},  # 05:00 UTC
    ]
    data = _data(**{"tool:0193ab02": {"events": events}})
    p = _build(
        "timeline",
        {
            "ref": "tool:0193ab02",
            "path": "data.events",
            "at": "at",
            "label": "what",
            "mark": ["2026-01-01T06:00:00Z"],
        },
        data,
    )
    assert [e["label"] for e in p.spec["events"]] == ["earlier", "later"]


def test_timeline_keeps_every_marked_event() -> None:
    events = [{"at": f"2026-01-{d:02d}", "what": f"e{d}"} for d in range(1, 31)]
    events += [{"at": f"2026-02-{d:02d}", "what": f"f{d}"} for d in range(1, 29)]
    events += [{"at": f"2026-03-{d:02d}", "what": f"g{d}"} for d in range(1, 31)]
    marks = ["2026-01-03", "2026-01-20", "2026-02-05", "2026-02-25", "2026-03-10", "2026-03-28"]
    data = _data(**{"tool:0193ab03": {"events": events}})
    p = _build(
        "timeline",
        {"ref": "tool:0193ab03", "path": "data.events", "at": "at", "label": "what", "mark": marks},
        data,
    )
    shown = [e for e in p.spec["events"] if e["marked"]]
    assert len(shown) == 6
    assert len(p.spec["events"]) <= 24


def test_tables_never_hide_a_highlight() -> None:
    rows = [{"n": i, "bad": i % 9 == 0} for i in range(400)]
    data = _data(**{"tool:0193ab04": {"rows": rows}})
    spread = {"ref": "tool:0193ab04", "path": "data.rows", "highlight": [{"row": 5}, {"row": 390}]}
    p = _build("table", spread, data)
    assert {5, 390} <= {r["index"] for r in p.spec["rows"]}
    too_many = {
        "ref": "tool:0193ab04",
        "path": "data.rows",
        "highlight": [{"where": {"bad": True}}],
    }
    with pytest.raises(PresentationError, match="cannot all be shown"):
        _build("table", too_many, data)


def test_rows_around_fills_with_the_nearest_neighbours() -> None:
    assert rows_around(5, {2}, 10) == [0, 1, 2, 3, 4]
    assert rows_around(100, {50}, 3) == [49, 50, 51]
    assert rows_around(100, {10, 90}, 6) == [9, 10, 11, 89, 90, 91]


def test_column_names_the_model_wrote_are_checked_as_labels() -> None:
    data = _data(**{"tool:0193ab05": {"rows": [[1, 2], [3, 4]]}})
    p = _build(
        "table",
        {
            "ref": "tool:0193ab05",
            "path": "data.rows",
            "columns": ["price", "loss 42%"],
            "highlight": [{"row": 1}],
        },
        data,
    )
    assert "loss 42%" in model_texts(p)
    named = _data(**{"tool:0193ab06": {"rows": [{"price": 1}, {"price": 3}]}})
    q = _build(
        "table", {"ref": "tool:0193ab06", "path": "data.rows", "highlight": [{"row": 1}]}, named
    )
    assert "price" not in model_texts(q)  # names from the data are not the model's


def test_categorical_series_share_one_axis() -> None:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    from questionme.present.formats import get_handler

    a = [{"s": "AAPL", "v": 1.0}, {"s": "MSFT", "v": 2.0}]
    b = [{"s": "MSFT", "v": 5.0}, {"s": "AAPL", "v": 4.0}, {"s": "NVDA", "v": 3.0}]
    data = _data(**{"tool:0193ab07": {"a": a, "b": b}})
    p = _build(
        "chart",
        {
            "chart": "bar",
            "series": [
                {"name": "a", "ref": "tool:0193ab07", "x": "data.a[*].s", "y": "data.a[*].v"},
                {"name": "b", "ref": "tool:0193ab07", "x": "data.b[*].s", "y": "data.b[*].v"},
            ],
            "marks": [{"kind": "point", "label": "here", "series": "b", "x": "MSFT"}],
        },
        data,
    )
    handler = get_handler("chart")
    assert handler is not None
    fig = Figure()
    FigureCanvasAgg(fig)
    handler.draw(handler.parse_spec(p.spec), fig)
    ax = fig.axes[0]
    labels = [t.get_text() for t in ax.get_xticklabels()]
    assert labels == ["AAPL", "MSFT", "NVDA"]
    b_bars = ax.containers[1]
    heights = {round(r.get_x() + r.get_width() / 2): r.get_height() for r in b_bars}
    assert heights == {0: 4.0, 1: 5.0, 2: 3.0}  # MSFT's bar sits under "MSFT"
    assert render.png(p) is not None


def test_concurrent_writes_of_one_file_do_not_collide(tmp_path: Path) -> None:
    from questionme.present.files import _write  # pyright: ignore[reportPrivateUsage]

    target = tmp_path / "same.png"
    errors: list[BaseException] = []

    def go(n: int) -> None:
        try:
            for i in range(30):
                _write(target, f"{n}-{i}".encode())
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=go, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    assert not list(tmp_path.glob("*.tmp"))


def test_comparisons_and_worked_examples_keep_marked_keys_past_the_limit() -> None:
    left = {f"k{i:02d}": i for i in range(40)}
    right = {**left, "k33": 999}
    data = _data(**{"tool:0193ab08": {"l": left, "r": right}})
    p = _build(
        "comparison",
        {
            "left": {"label": "ours", "ref": "tool:0193ab08", "path": "data.l"},
            "right": {"label": "theirs", "ref": "tool:0193ab08", "path": "data.r"},
        },
        data,
    )
    marked = [r["key"] for r in p.spec["rows"] if r["marked"]]
    assert marked == ["k33"]
    assert len(p.spec["rows"]) <= 16

    out = {f"o{i:02d}": float(i) for i in range(40)}
    data = _data(**{"tool:0193ab09": out})
    w = _build("worked_example", {"ref": "tool:0193ab09", "mark": ["o35"]}, data)
    shown = [i for i in w.spec["outputs"] if i["marked"]]
    assert [i["key"] for i in shown] == ["o35"]
