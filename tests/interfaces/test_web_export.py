"""The page's Export links: on each question's own card, for the whole list (in the order
shown) and for a review; `/export` answers with a file to save, only when signed in."""

from __future__ import annotations

import http.client
import threading
from collections.abc import Iterator
from urllib.parse import urlsplit

import pytest

from export_fakes import stored_questions
from questionme.i18n import use_language
from questionme.interfaces.web import APP_AGENT, WebApp, make_server
from questionme.schemas import Question
from questionme.store import Store


@pytest.fixture
def qs() -> list[Question]:
    with Store.open() as store:
        return stored_questions(store)


def test_each_question_card_has_its_own_export_links(qs: list[Question]) -> None:
    page = WebApp().home(selected=qs[3].id)
    for q in qs:
        assert f'href="/export?format=md&amp;q={q.id}" download>Markdown</a>' in page
        assert f'href="/export?format=pdf&amp;q={q.id}" download>PDF</a>' in page
        assert f'href="/export?format=json&amp;q={q.id}" download>JSON</a>' in page
    # The link sits on the card's first line, with the chips.
    card = page[page.index(f'<section class="q sel" id="{qs[3].id}"') :]
    assert card.index("Export this question:") < card.index("<h2>")
    # And the whole list, in the order picked.
    assert f"Export all {len(qs)}:" in page
    sorted_page = WebApp().home(sort="topic")
    assert 'href="/export?format=pdf&amp;sort=topic" download>PDF</a>' in sorted_page


def test_one_question_and_a_review_have_links_too(qs: list[Question]) -> None:
    app = WebApp()
    assert qs[0].review_id is not None
    review = app.review(qs[0].review_id) or ""
    assert "Export this review&#x27;s questions:" in review
    assert f"/export?format=md&amp;review={qs[0].review_id}&amp;status=all" in review


def test_links_are_in_chinese_when_the_page_is(qs: list[Question]) -> None:
    with use_language("zh-CN"):
        page = WebApp().home()
    assert "导出这个问题：" in page
    assert f"导出全部 {len(qs)} 个：" in page


def test_export_route_makes_each_format(qs: list[Question]) -> None:
    app = WebApp()
    made = app.export({"format": ["md"], "q": [qs[2].id]})
    assert made is not None
    data, media, name = made
    assert media.startswith("text/markdown")
    assert name == f"questionme-{qs[2].id}.md"
    assert qs[2].text.encode() in data
    pdf = app.export({"format": ["pdf"], "sort": ["newest"]})
    assert pdf is not None
    assert pdf[0].startswith(b"%PDF-")
    assert app.export({"format": ["md"], "q": ["qst_nope"]}) is None
    assert app.export({"format": ["md"], "review": ["rev_nope"]}) is None
    with pytest.raises(ValueError, match="unknown format"):
        app.export({"format": ["exe"]})
    # Unknown orders and statuses fall back to the page's own.
    odd = app.export({"format": ["json"], "sort": ["x"], "status": ["y"]})
    assert odd is not None
    assert b'"sort": "serious"' in odd[0]


@pytest.fixture
def served() -> Iterator[tuple[int, str]]:
    srv, _, url = make_server("127.0.0.1", 0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield srv.server_address[1], url
    finally:
        srv.shutdown()
        srv.server_close()


def _get(port: int, path: str, cookie: str | None = None, agent: str = "test"):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    headers = {"Host": f"127.0.0.1:{port}", "User-Agent": agent}
    if cookie:
        headers["Cookie"] = cookie
    conn.request("GET", path, headers=headers)
    resp = conn.getresponse()
    body = resp.read()
    out = {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    return resp.status, out, body


def test_export_downloads_only_when_signed_in(qs: list[Question], served) -> None:
    port, url = served
    path = f"/export?format=md&q={qs[0].id}"
    assert _get(port, path)[0] == 403
    u = urlsplit(url)
    status, headers, _ = _get(port, f"{u.path}?{u.query}")
    assert status == 303
    cookie = headers["set-cookie"].split(";", 1)[0]
    status, headers, body = _get(port, path, cookie)
    assert status == 200
    assert headers["content-disposition"] == f'attachment; filename="questionme-{qs[0].id}.md"'
    assert headers["content-type"].startswith("text/markdown")
    assert headers["x-content-type-options"] == "nosniff"
    assert qs[0].text.encode() in body
    assert _get(port, "/export?format=exe", cookie)[0] == 400
    assert _get(port, "/export?format=md&q=qst_nope", cookie)[0] == 404
    # In the Mac app the same link is caught by the app, which asks where to save it.
    status, _, page = _get(port, "/", cookie, agent=f"Mozilla {APP_AGENT}0.4.2")
    assert status == 200
    assert b"/export?format=md&amp;q=" in page
