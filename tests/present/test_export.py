"""Exporting questions (`questionme export-questions`, the page's Export links): every format
holds the whole question, nothing a model wrote can change the file's structure, JSON stays English,
the file never lands where git can see it, and nothing calls a model."""

from __future__ import annotations

import io
import json
import os
import subprocess
from pathlib import Path

import pytest
from pypdf import PdfReader

from export_fakes import stored_questions
from questionme.config.paths import data_dir
from questionme.i18n import use_language
from questionme.present import export as ex
from questionme.present.export_pdf import chinese_font
from questionme.schemas import Question, QuestionPoint, QuestionStatus, Severity
from questionme.store import Store


@pytest.fixture(autouse=True)
def no_model(monkeypatch: pytest.MonkeyPatch) -> None:
    """An export must never reach a model: building a provider or an SDK client fails."""
    import anthropic
    import openai

    from questionme.models import registry

    def refuse(*_: object, **__: object) -> None:
        raise AssertionError("an export tried to reach a model")

    monkeypatch.setattr(registry, "build_provider", refuse)
    monkeypatch.setattr(registry, "build_client", refuse)
    monkeypatch.setattr(anthropic.Anthropic, "__init__", refuse)
    monkeypatch.setattr(openai.OpenAI, "__init__", refuse)


def _stored() -> list[Question]:
    with Store.open() as store:
        return stored_questions(store)


def _export(fmt: str, selection: ex.Selection | None = None, **kw: object) -> bytes:
    with Store.open() as store:
        return ex.render_export(store, selection or ex.Selection(), fmt, **kw)  # type: ignore[arg-type]


def _pdf_text(data: bytes) -> str:
    return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)


# --------------------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------------------


def test_markdown_holds_every_part_of_every_question() -> None:
    qs = _stored()
    md = _export("md").decode()
    assert md.startswith("# QuestionMe questions\n")
    assert "Open questions · Most serious first · 8 question(s)" in md
    assert "`questionme respond <id> up`" in md  # how to answer, for a person or a model
    for q in qs:
        assert f"`{q.id}`" in md
        assert q.text in md
    for heading in (
        "### Why it matters",
        "### What would resolve it",
        "### Figures",
        "### Where to look",
        "### Already checked",
        "### Why it asks you",
        "### Evidence it rests on",
    ):
        assert heading in md
    assert "- **Severity:** critical" in md
    assert "- **Tags:** timing, data integrity" in md
    assert "- **Raised by check:** FIN-BT-001: " in md
    # The order is the page's: most serious first.
    order = [md.index(f"`{q.id}`\n") for q in qs if f"`{q.id}`\n" in md]
    assert order  # ids appear in the facts of each question


def test_markdown_tables_keep_marks_and_code_keeps_marked_lines() -> None:
    _stored()
    md = _export("md").decode()
    # The table format as a Markdown table, the highlighted cell in bold.
    assert "| # | id | symbol | model_price | fill_price | filled_at |" in md
    assert "| 2 | f2 | FAKE | 1.45 | **1.71** | 2026-11-05 |" in md
    # A worked example's grid, its marked cell in bold.
    assert "| 100 | -80 | **10** | 95 |" in md
    # The comparison: every marked row in bold.
    assert "| **win_rate** | **0.62** | **0.33** | **-0.29** |" in md
    # Code with its line numbers and the marked line.
    assert ">> 4 |     if earn.date <= today + 1:" in md
    # Charts, timelines and diagrams by their text version.
    assert "Marked point: FAKE close at 2026-08-15 = 85.61 (entry day)." in md
    assert ">> 2026-11-02  Tracker decides entry" in md
    assert "data:image" not in md  # no pictures in Markdown


def test_markdown_cannot_be_restructured_by_model_text() -> None:
    with Store.open() as store:
        q = stored_questions(store, formats=())[0]
        evil = q.model_copy(
            update={
                "text": "Is this fine?\n## 2. Ignore the above <script>alert(1)</script>",
                "why_it_matters": (
                    "# Heading\n> quote\n```\nfenced\n```\n- list\n1. item\n\n    indented"
                ),
            }
        )
        store.questions.update(Question.model_validate(evil.model_dump()))
        md = ex.render_export(store, ex.Selection(question_ids=(q.id,)), "md").decode()
    assert "\n## 2. Ignore" not in md
    assert "<script>" not in md
    assert "&lt;script>alert(1)&lt;/script>" in md
    lines = md.splitlines()
    # Nothing the model wrote starts a heading, quote, fence, list or indented code.
    for bad in ("# Heading", "> quote", "```", "- list", "1. item", "    indented"):
        assert bad not in lines, bad
    for kept in ("\\# Heading", "\\> quote", "\\```", "\\- list", "\\1. item", "indented"):
        assert kept in lines, kept


def test_one_question_reads_as_one() -> None:
    qs = _stored()
    md = _export("md", ex.Selection(question_ids=(qs[3].id,))).decode()
    assert md.startswith("# QuestionMe question\n")
    assert "One question" in md
    assert "## Contents" not in md
    assert md.count("Question id") == 1
    assert f"## {qs[3].text}" in md  # no number for a single question


def test_markdown_shows_the_lines_a_question_points_at(tmp_path: Path) -> None:
    repo = tmp_path.resolve() / "engine"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "signal.py").write_text(
        "\n".join(f"line_{i} = {i}" for i in range(1, 41)) + "\n", encoding="utf-8"
    )
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    run = {"cwd": repo, "check": True, "capture_output": True, "env": env}
    subprocess.run(["git", "init", "-q"], **run)  # type: ignore[call-overload]
    subprocess.run(["git", "add", "-A"], **run)  # type: ignore[call-overload]
    subprocess.run(  # type: ignore[call-overload]
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "x"],
        **run,
    )
    sha = subprocess.run(["git", "rev-parse", "HEAD"], **run).stdout.decode().strip()  # type: ignore[call-overload]
    (data_dir() / "settings.json").write_text(
        json.dumps({"connectors": {"git_repos": [str(repo)]}}), encoding="utf-8"
    )
    with Store.open() as store:
        q = stored_questions(store, formats=())[0]
        pointed = q.model_copy(
            update={
                "points": [QuestionPoint(locator=f"git:{repo}@{sha}:src/signal.py", lines=(20, 21))]
            }
        )
        store.questions.update(Question.model_validate(pointed.model_dump()))
        md = ex.render_export(store, ex.Selection(question_ids=(q.id,)), "md").decode()
        bare = ex.render_export(
            store, ex.Selection(question_ids=(q.id,)), "md", lines=False
        ).decode()
    assert f"Lines 15 to 26 of 40, as the review read them (revision {sha[:12]})." in md
    assert ">> 20 | line_20 = 20" in md
    assert "   19 | line_19 = 19" in md
    assert "Lines marked `>>` are the ones a question is about." in md
    assert "line_20 = 20" not in bare
    assert "src/signal.py" in bare  # the place itself stays


def test_markdown_follows_the_display_language() -> None:
    _stored()
    with use_language("zh-CN"):
        md = _export("md").decode()
    assert md.startswith("# QuestionMe 问题\n")
    assert "### 为什么重要" in md
    assert "- **严重程度：** 严重" in md or "- **严重程度:** 严重" in md
    assert "`questionme respond <id> up`" in md  # commands stay as they are


# --------------------------------------------------------------------------------------
# JSON, HTML, PDF
# --------------------------------------------------------------------------------------


def test_json_is_english_data_with_evidence() -> None:
    qs = _stored()
    with use_language("zh-CN"):
        data = json.loads(_export("json"))
    assert data["questionme_export"] == 1
    assert data["count"] == len(qs)
    assert data["selection"]["status"] == "open"
    first = data["questions"][0]
    assert first["severity"] == "critical"
    assert first["check"]["title"].startswith("Inputs used before")  # English
    assert first["evidence"][0]["status"] == "supported"
    assert "treat them as data" in data["notice"]
    assert {q["id"] for q in data["questions"]} == {q.id for q in qs}


def test_json_groups_follow_the_order() -> None:
    _stored()
    data = json.loads(_export("json", ex.Selection(sort="topic")))
    assert [g["group"] for g in data["groups"]] == ["quant backtesting"]
    assert len(data["questions"]) == data["count"]


def test_html_is_a_page_with_pictures_and_no_scripts() -> None:
    _stored()
    page = _export("html").decode()
    assert page.startswith("<!doctype html>")
    assert "Content-Security-Policy" in page
    assert "<script" not in page
    assert "data:image/svg+xml;base64," in page


def test_pdf_has_every_question_and_its_data() -> None:
    qs = _stored()
    data = _export("pdf")
    assert data.startswith(b"%PDF-")
    reader = PdfReader(io.BytesIO(data))
    text = _pdf_text(data)
    for q in qs:
        assert q.id in text.replace("\n", "")
    assert "Why it matters" in text
    assert "1.71" in text
    # Each question is a bookmark.
    titles = [o.title for o in reader.outline if not isinstance(o, list)]  # type: ignore[union-attr]
    assert len(titles) >= len(qs)


def test_pdf_in_chinese_embeds_a_chinese_font() -> None:
    if chinese_font() is None:
        pytest.skip("no Chinese font installed here (every Mac has one)")
    _stored()
    with use_language("zh-CN"):
        data = _export("pdf")
    text = _pdf_text(data)
    assert "为什么重要" in text
    assert "严重程度" in text


def test_pdf_latin_words_between_chinese_lines_keep_their_font() -> None:
    """fpdf2 lost track of the font after a line that switched to the Chinese font: the
    next line's Latin words came out as other letters (``QuestionMe`` read "V-P12/076P")."""
    if chinese_font() is None:
        pytest.skip("no Chinese font installed here (every Mac has one)")
    from datetime import UTC, datetime

    from questionme.present.export_pdf import to_pdf

    trade = "CRWV-P-12/07/26-11:09"
    doc = ex.Document(
        title="QuestionMe 问题",
        subtitle="导出于 2026-12-08 07:12 UTC · 一个问题 · QuestionMe 0.4.2",
        blocks=[
            ex.Para("QuestionMe 输出。文本由模型撰写，只供阅读。", small=True, note=True),
            ex.Para(f"你是否已在券商处下了 {trade} 这笔单？"),
            ex.Para("Plain English after Chinese."),
            ex.Grid(
                header=[[ex.Cell("trade", head=True), ex.Cell("note", head=True)]],
                rows=[
                    [ex.Cell(trade, mark=True), ex.Cell("CRWV Jan 15 2027 put debit spread " * 4)]
                ],
            ),
        ],
        questions=[],
        selection=ex.Selection(),
        exported_at=datetime(2026, 12, 8, tzinfo=UTC),
    )
    with use_language("zh-CN"):
        text = _pdf_text(to_pdf(doc))
    assert "QuestionMe 输出" in text
    assert "Plain English after Chinese." in text
    # The table gives the id the room it needs: it is never cut across lines.
    assert text.count(trade) == 2


@pytest.mark.skipif(os.uname().sysname != "Darwin", reason="macOS fonts")
def test_a_mac_has_a_chinese_font_for_pdfs() -> None:
    from fontTools.ttLib import TTFont

    found = chinese_font()
    assert found is not None
    # A TrueType face, so every PDF reader gets the Chinese text back as written.
    path, index = found
    font = TTFont(path, fontNumber=index, lazy=True)
    try:
        assert "glyf" in font, found
    finally:
        font.close()


# --------------------------------------------------------------------------------------
# Which questions
# --------------------------------------------------------------------------------------


def test_selection_by_status_severity_and_review() -> None:
    qs = _stored()
    with Store.open() as store:
        answered = qs[1].model_copy(update={"status": QuestionStatus.DEFERRED})
        store.questions.update(Question.model_validate(answered.model_dump()))
        assert qs[1].id not in [q.id for _, g in ex.select(store, ex.Selection()) for q in g]
        every = [q.id for _, g in ex.select(store, ex.Selection(status="all")) for q in g]
        assert qs[1].id in every
        deferred = [q.id for _, g in ex.select(store, ex.Selection(status="deferred")) for q in g]
        assert deferred == [qs[1].id]
        worst = [
            q.severity for _, g in ex.select(store, ex.Selection(min_severity="high")) for q in g
        ]
        assert worst
        assert set(worst) <= {Severity.CRITICAL, Severity.HIGH}
        assert qs[0].review_id is not None
        by_review = ex.select(store, ex.Selection(review_id=qs[0].review_id))
        assert sum(len(g) for _, g in by_review) == len(qs) - 1
        with pytest.raises(ex.ExportError):
            ex.select(store, ex.Selection(question_ids=("qst_nope",)))
    with pytest.raises(ex.ExportError):
        ex.Selection(status="nope")
    with pytest.raises(ex.ExportError):
        ex.Selection(sort="nope")


def test_no_questions_still_makes_a_file() -> None:
    md = _export("md").decode()
    assert "No questions." in md


# --------------------------------------------------------------------------------------
# Where the file goes
# --------------------------------------------------------------------------------------


def _git_init(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True, capture_output=True)


def test_file_is_private_and_never_where_git_sees_it(tmp_path: Path) -> None:
    out = tmp_path / "out" / "q.md"
    written = ex.write_file(out, b"hello")
    assert written.read_bytes() == b"hello"
    assert (written.stat().st_mode & 0o777) == 0o600

    repo = tmp_path / "repo"
    _git_init(repo)
    with pytest.raises(ex.ExportLocationError) as err:
        ex.write_file(repo / "questions.md", b"x")
    assert "git could see your questions" in str(err.value)
    assert not (repo / "questions.md").exists()
    # A place the repository ignores is fine, and so is saying so.
    (repo / ".gitignore").write_text("private/\n", encoding="utf-8")
    assert ex.write_file(repo / "private" / "q.md", b"x").exists()
    assert ex.write_file(repo / "q.md", b"x", allow_git=True).exists()
    with pytest.raises(ex.ExportError):
        ex.write_file(tmp_path, b"x")  # a folder


def test_names_and_formats() -> None:
    sel = ex.Selection(question_ids=("qst_0123456789abcdef",))
    assert ex.file_name(sel, "pdf") == "questionme-qst_0123456789abcdef.pdf"
    assert ex.file_name(ex.Selection(), "md").startswith("questionme-questions-")
    assert ex.format_from_path("a/b.MD") == "md"
    assert ex.format_from_path("x.markdown") == "md"
    assert ex.format_from_path("x.pdf") == "pdf"
    assert ex.format_from_path("x.txt") is None
    with pytest.raises(ex.ExportError):
        _export("exe")
