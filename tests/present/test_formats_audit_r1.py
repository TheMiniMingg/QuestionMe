"""Question formats audit, round 1 (2026-12-04): every format shows on every surface.

Each test failed before its fix.
"""

from __future__ import annotations

import base64
import re
from pathlib import Path
from typing import Any

from present_fakes import calc, evidence_for, fetched, requests, sources
from questionme.i18n import ZH_CN, use_language
from questionme.present import PresentationOut, build_presentation, html, render
from questionme.present.data import DataSources
from questionme.present.formats.code import file_label
from questionme.present.render import format_name
from questionme.schedule.delivery import NullNotifier, question_block
from questionme.schedule.digest import build_and_send
from questionme.schedule.settings import NotificationSettings, ScheduleSettings
from questionme.schemas import Presentation, Question, VerificationMethod, utcnow
from questionme.store import Store

from factories import evidence, hypothesis, question, review, target

NO_QUIET = ScheduleSettings(notifications=NotificationSettings(quiet_start=None, quiet_end=None))


def _build(fmt: str, request: dict[str, Any], data: DataSources | None = None) -> Presentation:
    if data is None:
        data, _ = sources()
    return build_presentation(
        PresentationOut(format=fmt, title="Fake title", mark_note="the spot", request=request),
        data,
    )


def _stored(store: Store, p: Presentation | None, text: str | None = None) -> Question:
    t = store.targets.add(target())
    e = store.evidence.add(evidence(t))
    h = store.hypotheses.add(hypothesis(t))
    rv = store.reviews.add(review(t))
    q = question(t, [e.id], h.id)
    update: dict[str, object] = {"presentation": p, "review_id": rv.id}
    if text:
        update["text"] = text
    q = store.questions.add(Question.model_validate(q.model_copy(update=update).model_dump()))
    store.reviews.update(rv.model_copy(update={"question_ids": [q.id]}))
    return q


def _grid_with_output() -> Presentation:
    bs = calc(
        "options.black_scholes",
        {"spot": 100.0, "strike": 105.0},
        {"price": 4.88, "delta": 0.41, "grid": [[-1.0, 2.0], [3.0, 4.0]], "p": [95, 100]},
    )
    data = DataSources(
        calcs={bs.ref: bs}, evidence=[evidence_for(bs.ref, VerificationMethod.SANDBOX)]
    )
    return _build(
        "worked_example",
        {
            "ref": bs.ref,
            "mark": ["delta"],
            "grid": {"path": "outputs.grid", "rows": "outputs.p", "mark": [{"row": 1, "col": 1}]},
        },
        data,
    )


# -- the digest and notification files ------------------------------------------------


def test_the_digest_shows_each_questions_format_with_its_text_and_a_link(
    isolated_data_dir: Path,
) -> None:
    _, refs = sources()
    with Store.open() as store:
        q = _stored(store, _build("code", requests(refs)["code"]))
        sent = build_and_send(store, NO_QUIET, NullNotifier(), now=utcnow())
    assert sent.path is not None
    body = Path(sent.path).read_text(encoding="utf-8")
    assert "Shown as a code excerpt: Fake title" in body
    assert ">> 4 |     if earn.date <= today + 1:" in body  # the text version, marked line
    assert "Marked: the spot" in body
    page = re.search(r"\[open the page\]\(<(file://[^>]+)>\)", body)
    assert page is not None
    path = Path(page.group(1).removeprefix("file://"))
    assert path.parent == isolated_data_dir / "visuals"
    assert path.is_file()
    assert f"`questionme show {q.id} --open`" in body


def test_quoted_data_cannot_break_out_of_the_digests_code_block() -> None:
    text = "x = 1\n````\n# [click](https://example.invalid)"
    item = fetched("git:/repo@abc:a.py", text=text)
    data = DataSources(
        fetched={"tool:0193cc01": item},
        evidence=[evidence_for("tool:0193cc01", VerificationMethod.TOOL)],
    )
    p = _build("code", {"ref": "tool:0193cc01", "start": 1, "end": 3, "mark": [3]}, data)
    with Store.open() as store:
        q = _stored(store, p)
        block = question_block(store, q, 1)
    fences = [ln.strip() for ln in block.splitlines() if ln.strip().startswith("`````")]
    # Opened and closed with a fence longer than the four backticks in the code.
    assert fences == ["`````", "`````"]


def test_a_plain_question_has_no_picture_lines() -> None:
    with Store.open() as store:
        q = _stored(store, None)
        block = question_block(store, q, 1)
    assert "Shown as" not in block
    assert "Picture" not in block


def test_the_digest_in_chinese_names_the_format_in_chinese() -> None:
    _, refs = sources()
    with Store.open() as store:
        q = _stored(store, _build("table", requests(refs)["table"]))
        with use_language(ZH_CN):
            block = question_block(store, q, 1)
    assert "以表格形式展示" in block
    assert "打开页面" in block


# -- worked examples ---------------------------------------------------------------------


def test_a_worked_example_with_a_grid_still_shows_its_marked_output() -> None:
    p = _grid_with_output()
    page = render.native_html(p)
    assert page is not None
    # The marked output and the grid's marked cell are both on the page.
    assert re.search(r'<tr class="markrow"><th>Output</th><td>delta</td><td>0.41</td>', page)
    assert '<td class="mark"><b>4</b></td>' in page
    assert "qm-grid" in page
    # And in the picture: the drawing has a table above the grid.
    svg = render.svg(p)
    assert svg is not None
    assert "delta" in svg
    assert "0.41" in svg


def test_worked_example_and_comparison_labels_follow_the_language() -> None:
    data, refs = sources()
    worked = _grid_with_output()
    comparison = _build("comparison", requests(refs)["comparison"], data)
    with use_language(ZH_CN):
        worked_html = render.native_html(worked) or ""
        comparison_html = render.native_html(comparison) or ""
    assert "<th>输入</th>" in worked_html
    assert "<th>输出</th>" in worked_html
    assert "<th>差值</th>" in comparison_html
    assert "Difference" not in comparison_html


# -- code ----------------------------------------------------------------------------------


def test_the_code_picture_names_its_file_and_lines() -> None:
    _, refs = sources()
    p = _build("code", requests(refs)["code"])
    svg = render.svg(p)
    assert svg is not None
    assert "signal.py, lines 1 to 6" in svg


def test_file_label_keeps_the_file_name_of_any_locator() -> None:
    assert file_label("git:/Users/me/engine@abc123:src/engine/signal.py") == "src/engine/signal.py"
    assert file_label("github:o/r@0123abcd:pkg/mod.py") == "pkg/mod.py"
    assert file_label("file:/Users/me/notes.md") == "/Users/me/notes.md"
    long = file_label("file:/" + "a/" * 60 + "last_file.py", limit=30)
    assert len(long) == 30
    assert long.endswith("last_file.py")
    assert long.startswith("…")


def test_chinese_in_code_draws_with_a_chinese_font() -> None:
    from questionme.present import style

    families = style.mono_families()
    assert families[0] == style.MONO_FONT
    assert families[1:] == style.font_families()[1:]


# -- pages ---------------------------------------------------------------------------------


def test_a_page_does_not_draw_the_title_twice() -> None:
    data, refs = sources()
    p = _build("chart", requests(refs)["chart"], data)
    titled = render.svg(p)
    untitled = render.svg(p, titled=False)
    assert titled is not None
    assert untitled is not None
    assert "Fake title" in titled
    assert "Fake title" not in untitled
    with Store.open() as store:
        q = _stored(store, p)
    fragment = html.question_fragment(q)
    src = re.search(r'src="data:image/svg\+xml;base64,([^"]+)"', fragment)
    assert src is not None
    assert "Fake title" not in base64.b64decode(src.group(1)).decode("utf-8")
    assert '<div class="vt">Fake title</div>' in fragment  # the heading stays


# -- timeline --------------------------------------------------------------------------------


def test_a_timeline_of_dates_ticks_days_not_hours() -> None:
    data, refs = sources()
    p = _build("timeline", requests(refs)["timeline"], data)
    svg = render.svg(p)
    assert svg is not None
    assert "12:00" not in svg


def test_format_names_read_as_words() -> None:
    assert format_name("code") == "code excerpt"
    assert format_name("worked_example") == "worked example"
    assert format_name("chart") == "chart"
    assert format_name("some_new_format") == "some new format"
    with use_language(ZH_CN):
        assert format_name("code") == "代码片段"
    data, refs = sources()
    assert render.describe(_build("code", requests(refs)["code"], data)).startswith(
        "[code excerpt] Fake title"
    )
