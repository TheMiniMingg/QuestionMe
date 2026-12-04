"""Question formats wherever questions are delivered: the data folder, HTML pages, the MCP
server and the CLI."""

from __future__ import annotations

import base64
import json
import stat
import subprocess
from pathlib import Path
from typing import Any

import anyio
import pytest
from mcp.shared.memory import create_connected_server_and_client_session
from typer.testing import CliRunner

from present_fakes import requests, sources
from questionme.config.paths import UnsafeLocationError
from questionme.interfaces.cli.app import build_app
from questionme.interfaces.mcp_server import create_server
from questionme.present import PresentationOut, build_presentation, files, html
from questionme.review.render import question_view
from questionme.schemas import Question, Review
from questionme.store import Store

from factories import evidence, hypothesis, question, review, target

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _stored(
    store: Store, fmt: str = "chart", title: str = "Fake closes"
) -> tuple[Question, Review]:
    data, refs = sources()
    p = build_presentation(
        PresentationOut(
            format=fmt, title=title, mark_note="the entry day", request=requests(refs)[fmt]
        ),
        data,
    )
    t = store.targets.add(target())
    e = store.evidence.add(evidence(t))
    h = store.hypotheses.add(hypothesis(t))
    rv = store.reviews.add(review(t))
    q = question(t, [e.id], h.id).model_copy(update={"presentation": p, "review_id": rv.id})
    q = store.questions.add(Question.model_validate(q.model_dump()))
    rv = store.reviews.update(rv.model_copy(update={"question_ids": [q.id]}))
    return q, rv


def test_visual_files_live_in_the_data_folder_private_and_reused(isolated_data_dir: Path) -> None:
    with Store.open() as store:
        q, _ = _stored(store)
    written = files.write_visuals(q)
    assert written is not None
    assert written.html.parent == isolated_data_dir / "visuals"
    assert written.png is not None
    assert written.png.read_bytes().startswith(PNG_MAGIC)
    for path in (written.html, written.png):
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    before = written.html.stat().st_mtime_ns
    again = files.write_visuals(q)
    assert again == written
    assert written.html.stat().st_mtime_ns == before
    assert written.html_url.startswith("file://")


def test_pages_show_the_current_status(isolated_data_dir: Path) -> None:
    from questionme.schemas import QuestionStatus

    with Store.open() as store:
        q, _ = _stored(store)
    first = files.write_visuals(q)
    assert first is not None
    assert "status open" in first.html.read_text()
    addressed = q.model_copy(update={"status": QuestionStatus.ADDRESSED_NO_ACTION})
    again = files.write_visuals(addressed)
    assert again is not None
    assert "status addressed no action" in again.html.read_text()


def test_plain_text_questions_write_nothing() -> None:
    t = target()
    assert files.write_visuals(question(t)) is None


def test_visuals_are_never_written_inside_a_git_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    with Store.open() as store:
        q, _ = _stored(store)
    with pytest.raises(UnsafeLocationError):
        files.write_visuals(q, repo)


def test_html_is_escaped_scriptless_and_self_contained() -> None:
    with Store.open() as store:
        q, rv = _stored(store, "table", title='<script>alert("x")</script> fills')
        page = html.question_page(q)
        review_page = html.review_page(store, rv)
    for doc in (page, review_page):
        assert "<script" not in doc
        assert "&lt;script&gt;" in doc
        assert "Content-Security-Policy" in doc
        assert "http://" not in doc
        assert "https://" not in doc
    assert 'class="qm-table"' in page  # tables use native HTML
    assert "Text version" in page
    fragment = html.question_fragment(q)
    assert fragment.startswith('<section class="q"')
    assert "<html" not in fragment


def test_drawn_formats_embed_a_data_image() -> None:
    with Store.open() as store:
        q, _ = _stored(store, "chart")
    doc = html.question_page(q)
    assert 'src="data:image/svg+xml;base64,' in doc
    svg = base64.b64decode(doc.split('src="data:image/svg+xml;base64,')[1].split('"')[0])
    assert b"<script" not in svg


def test_question_view_carries_the_text_version() -> None:
    with Store.open() as store:
        q, _ = _stored(store)
    view = question_view(q)
    shown = view["presentation"]
    assert shown["format"] == "chart"
    assert "Marked point" in shown["text"]
    assert shown["marked"] == "the entry day"
    assert shown["sources"][0]["untrusted"] is True
    assert q.id in view["picture"]
    plain = question_view(question(target()))
    assert "presentation" not in plain


def _call(server: Any, name: str, args: dict[str, Any]) -> Any:
    async def go() -> Any:
        async with create_connected_server_and_client_session(server) as client:
            return await client.call_tool(name, args)

    return anyio.run(go)


def test_mcp_show_question_returns_the_picture_as_an_image() -> None:
    with Store.open() as store:
        q, _ = _stored(store)
        server = create_server(store, assistant_name="claude-code")
        result = _call(server, "show_question", {"question_id": q.id})
        assert not result.isError
        text, image = result.content
        payload = json.loads(text.text)
        assert "notice" in payload
        assert payload["question"]["presentation"]["format"] == "chart"
        assert Path(payload["page"]).exists()
        assert image.type == "image"
        assert image.mimeType == "image/png"
        assert base64.b64decode(image.data).startswith(PNG_MAGIC)

        plain = store.questions.add(question(target(), hypothesis_id=q.hypothesis_id))
        result = _call(server, "show_question", {"question_id": plain.id})
        assert [c.type for c in result.content] == ["text"]
        missing = _call(server, "show_question", {"question_id": "qst_" + "0" * 32})
        assert "no question" in missing.content[0].text


def test_mcp_list_questions_points_at_the_picture() -> None:
    with Store.open() as store:
        q, rv = _stored(store)
        server = create_server(store, assistant_name="claude-code")
        result = _call(server, "list_questions", {"review_id": rv.id})
        data = result.structuredContent
        data = data.get("result", data)
        shown = next(x for x in data["questions"] if x["id"] == q.id)
        assert shown["presentation"]["format"] == "chart"
        assert "show_question" in shown["picture"]


def test_cli_show_writes_files_and_prints_the_text_version(isolated_data_dir: Path) -> None:
    with Store.open() as store:
        q, rv = _stored(store, "code")
    runner = CliRunner()
    app = build_app(plugins=False)
    out = runner.invoke(app, ["show", q.id])
    assert out.exit_code == 0, out.output
    assert ">> 4 |" in out.output
    assert str(isolated_data_dir / "visuals") in out.output
    as_json = json.loads(runner.invoke(app, ["show", q.id, "--json"]).output)
    assert Path(as_json["html"]).exists()
    assert as_json["png"]
    page = runner.invoke(app, ["show", "--review", rv.id])
    assert page.exit_code == 0
    assert f"{rv.id}.html" in page.output
    assert runner.invoke(app, ["show"]).exit_code != 0
    listed = runner.invoke(app, ["questions", "--review", rv.id])
    assert "shown as a code excerpt:" in listed.output
    assert f"questionme show {q.id}" in listed.output

    # Like `respond`, it takes the number from the last list or a unique part of the id.
    by_number = runner.invoke(app, ["show", "1"])
    assert by_number.exit_code == 0, by_number.output
    assert ">> 4 |" in by_number.output
    by_part = runner.invoke(app, ["show", q.id[-8:]])
    assert by_part.exit_code == 0, by_part.output
    assert ">> 4 |" in by_part.output
    unknown = runner.invoke(app, ["show", "99"])
    assert unknown.exit_code != 0
    assert "no question 99: your last list has 1" in unknown.output
