"""Question formats (W15): every built-in format resolves from evidence data only, says
the same thing in words, draws, and refuses anything that is not in the data."""

from __future__ import annotations

import copy
from typing import Any, ClassVar

import pytest

from present_fakes import CLOSES, requests, sources
from questionme.connectors.base import FetchedItem
from questionme.present import (
    PresentationError,
    PresentationOut,
    build_presentation,
    formats_prompt,
    render,
)
from questionme.present.build import model_texts, spec_strings
from questionme.present.data import DataSources, select, shape_of
from questionme.present.formats import (
    FormatHandler,
    RequestModel,
    Resolved,
    SpecModel,
    get_handler,
    handlers,
    register,
    unregister,
)
from questionme.schemas import BUILTIN_FORMATS, Presentation, PresentationSource

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def build(
    fmt: str, req: dict[str, Any], data: DataSources | None = None, **kw: Any
) -> Presentation:
    data = data or sources()[0]
    return build_presentation(
        PresentationOut(
            format=fmt,
            title=kw.get("title", f"Fake {fmt}"),
            mark_note=kw.get("mark", "the spot"),
            request=req,
        ),
        data,
    )


@pytest.fixture(scope="module")
def built() -> dict[str, Presentation]:
    data, refs = sources()
    return {fmt: build(fmt, req, data) for fmt, req in requests(refs).items()}


def test_every_builtin_format_is_registered_and_offered_to_the_model() -> None:
    names = {h.name for h in handlers()}
    assert set(BUILTIN_FORMATS) <= names
    menu = formats_prompt()
    for name in BUILTIN_FORMATS:
        assert f'"{name}"' in menu
    assert "Plain text is the default" in menu


@pytest.mark.parametrize("fmt", BUILTIN_FORMATS)
def test_each_format_resolves_describes_and_draws(built: dict[str, Presentation], fmt: str) -> None:
    p = built[fmt]
    assert p.format == fmt
    assert p.sources or p.evidence_ids
    # What is stored loads again through the handler, and survives a JSON round trip.
    handler = get_handler(fmt)
    assert handler is not None
    handler.parse_spec(p.spec)
    assert Presentation.model_validate_json(p.model_dump_json()) == p
    # Words: the description always carries the marker.
    text = render.describe(p)
    assert p.title in text
    assert "spot" in text
    # Pictures.
    png = render.png(p)
    assert png is not None
    assert png.startswith(PNG_MAGIC)
    svg = render.svg(p)
    assert svg is not None
    assert "<svg" in svg
    assert "<script" not in svg


def test_rendering_is_byte_stable(built: dict[str, Presentation]) -> None:
    p = built["chart"]
    assert render.png(p) == render.png(p)
    assert render.svg(p) == render.svg(p)


def test_values_come_from_the_data_not_the_request(built: dict[str, Presentation]) -> None:
    chart = built["chart"]
    series = chart.spec["series"][0]
    assert series["y"] == [r["close"] for r in CLOSES]
    point = next(m for m in chart.spec["marks"] if m["kind"] == "point")
    assert point["y"] == next(r["close"] for r in CLOSES if r["date"] == "2026-08-15")
    table = built["table"]
    marked = table.spec["highlights"][0]
    assert marked == {"row": 1, "column": table.spec["columns"].index("fill_price")}
    worked = built["worked_example"]
    assert worked.spec["grid"]["cells"][1][1] == 10.0
    assert worked.sources[0].untrusted is False  # a tested calculation
    assert built["table"].sources[0].untrusted is True  # fetched data is quoted, not trusted


def test_sources_cite_the_evidence_that_cites_the_same_call() -> None:
    data, refs = sources()
    for fmt, req in requests(refs).items():
        p = build(fmt, req, data)
        for s in p.sources:
            assert s.ref.startswith(("calc:", "tool:"))
            assert s.evidence_id in {e.id for e in data.evidence}
            assert s.evidence_id in p.evidence_ids


def test_an_evidence_id_can_stand_in_for_its_call() -> None:
    data, refs = sources()
    ev = next(
        e for e in data.evidence if e.verification and e.verification.check_ref == refs["fills"]
    )
    req = requests(refs)["table"]
    req["ref"] = ev.id
    p = build("table", req, data)
    assert p.sources[0].ref == refs["fills"]


BAD: list[tuple[str, Any, str]] = [
    ("chart", lambda r: r["series"][0].update(ref="calc:" + "0" * 32), "not a calculation"),
    ("chart", lambda r: r["series"][0].update(y="data.history[*].price"), "no key 'price'"),
    ("chart", lambda r: r["marks"][0].update(x="2026-01-01"), "not in the data"),
    (
        "chart",
        lambda r: r["marks"].__setitem__(
            0,
            {
                "kind": "level",
                "label": "x",
                "ref": r["series"][0]["ref"],
                "path": "data.history[0].nope",
            },
        ),
        "no key",
    ),
    ("chart", lambda r: r["series"][0].update(y="data.history[*].date"), "not a number"),
    ("table", lambda r: r["highlight"].__setitem__(0, {"where": {"id": "f9"}}), "no row matches"),
    ("table", lambda r: r["highlight"].__setitem__(0, {"row": 99}), "not in the data"),
    ("table", lambda r: r["highlight"][0].update(column="broker"), "unknown column"),
    ("comparison", lambda r: r.update(highlight=["sharpe"]), "unknown key"),
    ("comparison", lambda r: r["right"].update(path="data.backtest"), "agree on every key"),
    ("timeline", lambda r: r.update(mark=["2026-12-25"]), "no event at"),
    ("timeline", lambda r: r.update(at="when"), "every event needs"),
    ("diagram", lambda r: r.update(evidence_ids=["evd_" + "1" * 32]), "must cite evidence"),
    ("diagram", lambda r: r["edges"].append({"from": "vendor", "to": "ghost"}), "unknown node"),
    ("diagram", lambda r: r.update(highlight=["vendor->signal"]), "unknown node or edge"),
    ("worked_example", lambda r: r.update(mark=["gamma"]), "not in the result"),
    (
        "worked_example",
        lambda r: r["grid"]["mark"].__setitem__(0, {"row": 5, "col": 0}),
        "outside the grid",
    ),
    ("code", lambda r: r.update(end=400), "lines, not 400"),
    ("code", lambda r: r.update(mark=[9]), "outside the excerpt"),
    ("code", lambda r: r.update(ref=r["ref"].replace("aa04", "aa02")), "not fetched text"),
]


@pytest.mark.parametrize(("fmt", "change", "message"), BAD)
def test_anything_not_in_the_data_is_refused(fmt: str, change: Any, message: str) -> None:
    data, refs = sources()
    req = copy.deepcopy(requests(refs)[fmt])
    change(req)
    with pytest.raises(PresentationError, match=message):
        build(fmt, req, data)


def test_unknown_or_text_formats_and_malformed_requests_are_refused() -> None:
    with pytest.raises(PresentationError, match="unknown format"):
        build("hologram", {})
    with pytest.raises(PresentationError, match="plain text"):
        build("text", {})
    with pytest.raises(PresentationError, match="malformed"):
        build("chart", {"series": "all of them"})


def test_paths() -> None:
    root = {"data": {"rows": [{"a": 1}, {"a": 2}]}}
    assert select(root, "data.rows[*].a") == [1, 2]
    assert select(root, "data.rows[1]") == {"a": 2}
    for bad in ("", "data..rows", "data.rows[x]", "data.rows[5]", "data/rows", "x" * 400):
        with pytest.raises(PresentationError):
            select(root, bad)
    assert shape_of(root) == {"data": {"rows": {"list_of": {"a": "number"}, "length": 2}}}


def with_item(data: DataSources, ref: str, item: FetchedItem) -> DataSources:
    return DataSources(
        calcs=data.calcs, fetched={**data.fetched, ref: item}, evidence=data.evidence
    )


def test_long_series_are_thinned_but_marked_points_kept() -> None:
    data, _ = sources()
    long = [{"d": i, "v": float(i % 17)} for i in range(5000)]
    data = with_item(
        data,
        "tool:0193aa99",
        data.fetched["tool:0193aa01"].model_copy(update={"data": {"rows": long}}),
    )
    req = {
        "series": [
            {"name": "v", "ref": "tool:0193aa99", "x": "data.rows[*].d", "y": "data.rows[*].v"}
        ],
        "marks": [{"kind": "point", "label": "odd one", "x": 4321}],
    }
    p = build("chart", req, data)
    s = p.spec["series"][0]
    assert len(s["x"]) <= 600
    assert 4321 in s["x"]
    assert p.spec["points_total"] == 5000
    assert "Thinned from 5000 points" in p.description


def test_long_tables_keep_the_highlighted_rows_and_their_neighbours() -> None:
    data, _ = sources()
    rows = [{"n": i, "ok": i != 77} for i in range(300)]
    data = with_item(
        data,
        "tool:0193aa98",
        data.fetched["tool:0193aa02"].model_copy(update={"data": {"rows": rows}}),
    )
    p = build(
        "table",
        {"ref": "tool:0193aa98", "path": "data.rows", "highlight": [{"where": {"ok": False}}]},
        data,
    )
    shown = [r["index"] for r in p.spec["rows"]]
    assert 77 in shown
    assert {75, 76, 78, 79} <= set(shown)
    assert len(shown) <= 30
    assert "…" in render.native_html(p)  # type: ignore[operator]  # the gap is visible


def test_dollar_signs_in_quoted_code_are_not_read_as_math() -> None:
    data, _ = sources()
    data = with_item(
        data,
        "tool:0193aa97",
        data.fetched["tool:0193aa04"].model_copy(
            update={"text": 'price = "$5"\ncost = "$x^2$ \\frac{a}{b}"\n'}
        ),
    )
    p = build("code", {"ref": "tool:0193aa97", "start": 1, "end": 2, "mark": [2]}, data)
    assert render.png(p) is not None


def test_model_texts_and_spec_strings_feed_the_quality_gates(
    built: dict[str, Presentation],
) -> None:
    chart = built["chart"]
    assert {"entry day", "drawdown window", "FAKE close", chart.title} <= set(model_texts(chart))
    assert "    if earn.date <= today + 1:" in spec_strings(built["code"])


def test_an_unknown_stored_format_still_shows_as_text() -> None:
    p = Presentation(
        format="heatmap_v9",
        title="From a plugin that is not installed",
        description="Heatmap of fake values; the top-left cell is marked.",
        spec={"anything": [1, 2]},
        sources=[PresentationSource(ref="calc:0123abcd", untrusted=False)],
    )
    assert "top-left cell is marked" in render.describe(p)
    assert render.png(p) is None
    assert render.svg(p) is None
    assert render.native_html(p) is None
    assert model_texts(p) == [p.title]


class _Spark(SpecModel):
    values: list[float]


class _SparkReq(RequestModel):
    ref: str
    path: str


class SparkHandler(FormatHandler):
    name: ClassVar[str] = "sparkline_test"
    label: ClassVar[str] = "Sparkline"
    when: ClassVar[str] = "Never in production; a test format."
    request_help: ClassVar[str] = '{"ref": ref, "path": path}'
    request_model = _SparkReq
    spec_model = _Spark

    def resolve(self, request: Any, data: DataSources) -> Resolved:
        values = [float(v) for v in data.select(request.ref, request.path)]
        return Resolved(spec=_Spark(values=values), refs=[data.canonical(request.ref)])

    def describe(self, spec: Any) -> str:
        return f"Sparkline of {len(spec.values)} values."

    def draw(self, spec: Any, fig: Any) -> None:
        fig.add_subplot(111).plot(spec.values)


def test_new_formats_can_be_registered() -> None:
    data, refs = sources()
    register(SparkHandler())
    try:
        assert '"sparkline_test"' in formats_prompt()
        p = build("sparkline_test", {"ref": refs["history"], "path": "data.history[*].close"}, data)
        assert p.description.startswith("Sparkline of 120 values.")
        assert render.png(p) is not None
    finally:
        unregister("sparkline_test")
    assert get_handler("sparkline_test") is None
    # Stored before the handler went away: still readable as text.
    assert "Sparkline of 120 values." in render.describe(p)
