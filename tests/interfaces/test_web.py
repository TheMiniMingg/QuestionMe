"""The optional local web page: loopback only, a session token from the printed link, a
form token on every response, no scripts, and responses saved as the user's own."""

from __future__ import annotations

import http.client
import re
import threading
from collections.abc import Iterator
from urllib.parse import urlencode, urlsplit

import pytest

from present_fakes import requests, sources
from questionme.interfaces.web import CSP, WebApp, make_server, safe_back
from questionme.present import PresentationOut, build_presentation
from questionme.schemas import ActorKind, Question, QuestionStatus, Review
from questionme.store import Store

from factories import evidence, finding, hypothesis, question, review, target


def stored(text: str | None = None, chart: bool = False) -> tuple[Question, Review]:
    with Store.open() as store:
        t = store.targets.add(target())
        e = store.evidence.add(evidence(t))
        h = store.hypotheses.add(hypothesis(t))
        f = store.findings.add(finding(t, h, e.id))
        rv = store.reviews.add(review(t))
        q = question(t, [e.id], h.id)
        update: dict[str, object] = {"review_id": rv.id}
        if text:
            update["text"] = text
        if chart:
            data, refs = sources()
            update["presentation"] = build_presentation(
                PresentationOut(
                    format="chart", title="Fake closes", request=requests(refs)["chart"]
                ),
                data,
            )
        q = store.questions.add(Question.model_validate(q.model_copy(update=update).model_dump()))
        rv = store.reviews.update(
            rv.model_copy(update={"question_ids": [q.id], "finding_ids": [f.id]})
        )
        return q, rv


class Client:
    def __init__(self, port: int, host: str) -> None:
        self.port = port
        self.host = host
        self.cookie: str | None = None

    def request(
        self,
        method: str,
        path: str,
        form: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], str]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Host": self.host, **(headers or {})}
        if self.cookie:
            h["Cookie"] = self.cookie
        body = None
        if form is not None:
            body = urlencode(form)
            h["Content-Type"] = "application/x-www-form-urlencoded"
        conn.request(method, path, body=body, headers=h)
        resp = conn.getresponse()
        text = resp.read().decode()
        out = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return resp.status, out, text

    def login(self, url: str) -> None:
        u = urlsplit(url)
        status, headers, _ = self.request("GET", f"{u.path}?{u.query}")
        assert status == 303
        self.cookie = headers["set-cookie"].split(";", 1)[0]


@pytest.fixture
def server() -> Iterator[tuple[Client, WebApp, str]]:
    srv, app, url = make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield Client(port, f"127.0.0.1:{port}"), app, url
    finally:
        srv.shutdown()
        srv.server_close()


def test_only_loopback() -> None:
    with pytest.raises(ValueError, match="loopback"):
        make_server("0.0.0.0", 0)


def test_nothing_without_the_link(server) -> None:
    client, _, url = server
    assert client.request("GET", "/")[0] == 403
    assert client.request("GET", "/login?t=wrong")[0] == 403
    client.cookie = "qm_session=guess"
    assert client.request("GET", "/")[0] == 403
    client.cookie = None
    client.login(url)
    status, headers, _ = client.request("GET", "/")
    assert status == 200
    assert headers["content-security-policy"] == CSP
    # Another host name (DNS rebinding) is refused even with the cookie.
    client.host = f"evil.example:{client.port}"
    assert client.request("GET", "/")[0] == 403


def test_questions_render_escaped_with_pictures_and_no_scripts(server) -> None:
    q, rv = stored(text="Is <script>alert(1)</script> safe?", chart=True)
    client, _, url = server
    client.login(url)
    status, _, page = client.request("GET", "/")
    assert status == 200
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "<script" not in page.lower()
    assert 'src="data:image/svg+xml;base64,' in page  # the W15 chart, embedded
    assert q.id in page
    status, _, review_page = client.request("GET", f"/reviews/{rv.id}")
    assert status == 200
    assert "Findings, settled by its own tools" in review_page
    assert q.id in review_page
    assert client.request("GET", "/reviews/rev_nope")[0] == 404
    status, _, listing = client.request("GET", "/reviews")
    assert rv.id in listing


def test_respond_needs_the_form_token_and_saves_the_users_own_tap(server) -> None:
    q, rv = stored()
    client, app, url = server
    client.login(url)
    form = {"question_id": q.id, "kind": "thumbs_up", "back": f"/reviews/{rv.id}"}
    assert client.request("POST", "/respond", form)[0] == 403  # no form token
    form["csrf"] = app.csrf
    evil = {"Origin": "http://evil.example"}
    assert client.request("POST", "/respond", form, evil)[0] == 403
    status, headers, _ = client.request("POST", "/respond", form)
    assert status == 303
    assert headers["location"] == f"/reviews/{rv.id}"
    with Store.open() as store:
        assert store.questions.require(q.id).status is QuestionStatus.ADDRESSED_NO_ACTION
        (resp,) = store.responses.find(question_id=q.id)
        assert resp.responder.kind is ActorKind.USER
    _, _, page = client.request("GET", f"/reviews/{rv.id}")
    assert "Saved: thumbs up." in page


def test_a_browser_tap_carries_the_pages_own_origin(server) -> None:
    """Under `Referrer-Policy: no-referrer` a browser sends `Origin: null` with every form
    POST (Fetch standard), so the Origin check refused every tap on the page. The policy
    must let a same-origin form send its own origin; `null` itself stays refused."""
    q, _rv = stored()
    client, app, url = server
    client.login(url)
    _, headers, _ = client.request("GET", "/")
    assert headers["referrer-policy"] == "same-origin"
    form = {"question_id": q.id, "kind": "thumbs_up", "back": "/", "csrf": app.csrf}
    assert client.request("POST", "/respond", form, {"Origin": "null"})[0] == 403
    own = {"Origin": f"http://{client.host}"}
    assert client.request("POST", "/respond", form, own)[0] == 303
    with Store.open() as store:
        assert store.questions.require(q.id).status is QuestionStatus.ADDRESSED_NO_ACTION


def test_a_review_page_says_what_it_did_not_inspect_and_why(server) -> None:
    """A review with no questions because the model has not passed the exams must say so,
    not just show "Questions (0)"."""
    from questionme.schemas import Coverage, Domain

    _q, rv = stored()
    with Store.open() as store:
        store.reviews.update(
            rv.model_copy(
                update={
                    "question_ids": [],
                    "coverage": Coverage(
                        not_inspected=[Domain.VALUATION, Domain.DERIVATIVES],
                        not_examined=[Domain.VALUATION],
                    ),
                }
            )
        )
    client, _, url = server
    client.login(url)
    _, _, page = client.request("GET", f"/reviews/{rv.id}")
    assert "Not inspected or not finished: valuation, derivatives." in page
    assert "Skipped until this model passes their exam: valuation." in page
    assert "questionme exams run" in page
    _, _, home = client.request("GET", "/")
    assert "About: Fake engine" in home


def test_answer_needs_text_and_dismiss_keeps_its_reason(server) -> None:
    q, _ = stored()
    client, app, url = server
    client.login(url)
    base = {"question_id": q.id, "csrf": app.csrf, "back": "/"}
    client.request("POST", "/respond", {**base, "kind": "answer", "note": " "})
    _, _, page = client.request("GET", "/")
    assert "An answer needs some text." in page
    client.request("POST", "/respond", {**base, "kind": "dismiss", "reason": "not relevant"})
    with Store.open() as store:
        assert store.questions.require(q.id).status is QuestionStatus.DISMISSED
        (resp,) = store.responses.find(question_id=q.id)
        assert resp.reason == "not relevant"


def test_several_questions_get_a_list_beside_the_one_picked(server) -> None:
    """A wide window shows the list and one question beside it (CSS picks the layout;
    the page has no scripts): the first until another is picked with ?q=<id>, and an
    answer comes back to the question it was about."""
    client, _, url = server
    with Store.open() as store:
        t = store.targets.add(target())
        e = store.evidence.add(evidence(t))
        h = store.hypotheses.add(hypothesis(t))
        first, second = (
            store.questions.add(
                Question.model_validate(
                    question(t, [e.id], h.id).model_copy(update={"text": text}).model_dump()
                )
            )
            for text in ("First question?", "Second question?")
        )
    client.login(url)
    _, _, page = client.request("GET", "/")
    assert 'class="split"' in page
    assert 'class="qlist"' in page
    assert page.count('class="qi"') == 2
    assert page.count('<section class="q sel"') == 1  # the rest only show on a narrow window
    _, _, page = client.request("GET", f"/?q={second.id}")
    picked = page.split('<section class="q sel"', 1)[1].split("</section>", 1)[0]
    assert "Second question?" in picked
    assert f'href="/?q={second.id}" aria-current="true"' in page
    assert f'name="back" value="/?q={second.id}"' in page
    # An unknown pick shows the first one.
    _, _, page = client.request("GET", "/?q=qst_0000000000000000")
    assert page.count('<section class="q sel"') == 1
    # One question alone needs no list.
    with Store.open() as store:
        store.questions.update(
            store.questions.require(first.id).model_copy(
                update={"status": QuestionStatus.DISMISSED}
            )
        )
    _, _, page = client.request("GET", "/")
    assert 'class="split"' not in page
    assert "Second question?" in page


def test_the_reviews_list_says_why_a_review_failed(server) -> None:
    from questionme.schemas import ReviewStatus, utcnow

    client, _, url = server
    _, rv = stored()
    with Store.open() as store:
        store.reviews.update(
            store.reviews.require(rv.id).model_copy(
                update={
                    "status": ReviewStatus.FAILED,
                    "finished_at": utcnow(),
                    "error": "ConnectorError: <could not read> it\nTraceback (most recent call)",
                }
            )
        )
    client.login(url)
    _, _, page = client.request("GET", "/reviews")
    assert '<div class="src why">ConnectorError: &lt;could not read&gt; it</div>' in page
    assert "Traceback" not in page  # the first line only: the review's page has the rest


def test_the_reviews_list_says_what_a_finished_review_left_undone(server) -> None:
    from questionme.schemas import ReviewStatus, StopReason, utcnow

    client, _, url = server
    _, rv = stored()
    with Store.open() as store:
        store.reviews.update(
            store.reviews.require(rv.id).model_copy(
                update={
                    "status": ReviewStatus.DONE,
                    "finished_at": utcnow(),
                    "stop_reason": StopReason.NO_MATERIAL_CHANGE,
                    "error": "Incomplete: it could not read the target itself.",
                }
            )
        )
    client.login(url)
    _, _, page = client.request("GET", "/reviews")
    assert '<div class="src why">Incomplete: it could not read the target itself.</div>' in page


def _two_questions() -> tuple[Question, Question]:
    """Two open questions on one target: a high one first, then a newer medium one."""
    from datetime import timedelta

    from questionme.schemas import Severity

    q1, _ = stored()
    with Store.open() as store:
        q2 = store.questions.add(
            Question.model_validate(
                q1.model_copy(
                    update={
                        "id": Question.make_id(),
                        "severity": Severity.MEDIUM,
                        "presentation": None,
                        "text": "Which fee schedule does the backtest assume?",
                        "created_at": q1.created_at + timedelta(minutes=1),
                    }
                ).model_dump()
            )
        )
    return q1, q2


def test_the_questions_can_be_sorted_and_the_order_is_shown(server) -> None:
    client, _, url = server
    q1, q2 = _two_questions()
    client.login(url)
    _, _, page = client.request("GET", "/")
    assert 'aria-current="true">Most serious first</a>' in page
    assert page.index(f'href="/?q={q1.id}"') < page.index(f'href="/?q={q2.id}"')
    _, _, newest = client.request("GET", "/?sort=newest")
    assert 'aria-current="true">Newest first</a>' in newest
    # Newest first, and the links keep the order.
    assert newest.index(f'href="/?q={q2.id}&amp;sort=newest"') < newest.index(
        f'href="/?q={q1.id}&amp;sort=newest"'
    )
    _, _, by_target = client.request("GET", f"/?sort=target&q={q2.id}")
    assert '<div class="qg">Fake engine</div>' in by_target
    assert "About: Fake engine" not in by_target.split('<div class="qcards">')[0]  # heading says it
    _, _, by_topic = client.request("GET", "/?sort=topic")
    assert '<div class="qg">' in by_topic
    # Switching the language or the look comes back to the same order.
    assert '<input type="hidden" name="back" value="/?sort=topic">' in by_topic
    assert '<a href="/" aria-current="page">Open questions</a>' in by_topic
    # An unknown order is the usual one; an unknown pick is not echoed into the links.
    _, _, odd = client.request("GET", "/?sort=%3Cx%3E&q=%3Cscript%3E")
    assert 'aria-current="true">Most serious first</a>' in odd
    assert "script" not in odd.split('<nav class="sort"')[1].split("</nav>")[0]


def test_back_links_stay_on_this_page() -> None:
    assert safe_back("/reviews/rev_1") == "/reviews/rev_1"
    assert safe_back("/?q=qst_01a245d847e6a7a3") == "/?q=qst_01a245d847e6a7a3"
    assert safe_back("/?q=qst_01a245d847e6a7a3&sort=topic") == "/?q=qst_01a245d847e6a7a3&sort=topic"
    assert safe_back("/?sort=newest") == "/?sort=newest"
    assert safe_back("/?sort=evil") == "/"
    for bad in ("/?q=x", "/?q=qst_01a245d847e6a7a3&x=1", "/?q=qst_01a245d847e6a7a3\r\nX: y"):
        assert safe_back(bad) == "/"
    for bad in ("https://evil.example/", "//evil.example", "/\\evil", "", None, "/login?t=x"):
        assert safe_back(bad) == "/"
    # sweep2: a line break would split the Location header; non-ASCII made it fail to send.
    for bad in ("/reviews/x\r\nSet-Cookie: a=b", "/reviews/\u00e9", "/reviews/x\ty"):
        assert safe_back(bad) == "/"


# --------------------------------------------------------------------------------------
# `questionme open`: reuse a running page, stop when idle
# --------------------------------------------------------------------------------------


def test_running_url_finds_a_live_page_and_ignores_a_stale_file(tmp_path) -> None:
    import json
    import os
    import threading

    from questionme.interfaces import web as web_mod

    assert web_mod.running_url(tmp_path) is None
    server, _app, url = make_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        web_mod.write_state(url, tmp_path)
        assert oct(os.stat(web_mod.state_path(tmp_path)).st_mode & 0o777) == "0o600"
        assert web_mod.running_url(tmp_path) == url
    finally:
        server.shutdown()
        server.server_close()
    assert web_mod.running_url(tmp_path, timeout_s=0.5) is None  # file left, page gone
    web_mod.state_path(tmp_path).write_text(
        json.dumps({"pid": os.getpid(), "url": "http://evil.example/login?t=x"})
    )
    assert web_mod.running_url(tmp_path) is None  # only ever a loopback page
    web_mod.clear_state(tmp_path)
    assert not web_mod.state_path(tmp_path).exists()


def test_a_page_started_by_open_stops_when_idle() -> None:
    import threading
    import time

    from questionme.interfaces.web import serve_until_idle

    server, app, _ = make_server("127.0.0.1", 0)
    app.last_seen = time.monotonic() - 10
    done = threading.Event()

    def run() -> None:
        serve_until_idle(server, app, 0.2)
        done.set()

    threading.Thread(target=run, daemon=True).start()
    try:
        assert done.wait(5)
    finally:
        server.server_close()


def test_open_prints_the_link_when_there_is_no_browser(monkeypatch) -> None:
    # On a machine with no browser (a server, an SSH session) `questionme open` used to
    # say "Opening..." and nothing else: the page ran for 30 minutes with no way to it.
    import subprocess
    import webbrowser

    from typer.testing import CliRunner

    from questionme.interfaces import web as web_mod
    from questionme.interfaces.cli.app import build_app

    def no_browser(*args: object, **kwargs: object) -> object:
        raise webbrowser.Error("could not locate runnable browser")

    url = "http://127.0.0.1:9/login?t=FAKE-TOKEN"
    monkeypatch.setattr(webbrowser, "get", no_browser)
    monkeypatch.setattr(webbrowser, "open", lambda *a, **k: False)
    started: list[object] = []
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: started.append(a))
    calls = iter([None, None, url])
    monkeypatch.setattr(web_mod, "running_url", lambda *a, **k: next(calls, url))

    result = CliRunner().invoke(build_app(plugins=False), ["open"])
    assert result.exit_code == 0, result.output
    assert started  # the page was started in the background
    assert url in result.output
    assert "No browser" in result.output

    # A page already running, and still no browser: the link again, not "Opened".
    monkeypatch.setattr(web_mod, "running_url", lambda *a, **k: url)
    result = CliRunner().invoke(build_app(plugins=False), ["open"])
    assert url in result.output
    assert "Opened" not in result.output


def test_web_on_a_taken_port_is_a_message_not_a_traceback() -> None:
    import socket

    from typer.testing import CliRunner

    from questionme.interfaces.cli.app import build_app

    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        port = taken.getsockname()[1]
        result = CliRunner().invoke(
            build_app(plugins=False), ["web", "--no-open", "--port", str(port)]
        )
    assert result.exit_code == 2, result.output
    assert f"Cannot listen on port {port}" in result.output
    assert not isinstance(result.exception, OSError)


def test_starting_the_page_never_looks_up_the_host_name(monkeypatch) -> None:
    # http.server looks up the host's full name when it binds, which took over 30 s on a
    # new Mac in CI; the page has no use for it (macOS app audit, round 3).
    import socket

    from questionme.interfaces.web import make_server

    def slow_lookup(*args: object) -> str:
        raise AssertionError("socket.getfqdn was called")

    monkeypatch.setattr(socket, "getfqdn", slow_lookup)
    server, _app, url = make_server("127.0.0.1", 0)
    try:
        assert url.startswith(f"http://127.0.0.1:{server.server_address[1]}/login?t=")
        assert server.server_name == "127.0.0.1"
        assert server.server_port == server.server_address[1]
    finally:
        server.server_close()


APP_UA = {"User-Agent": "Mozilla/5.0 (Macintosh) AppleWebKit/605.1.15 QuestionMeApp/0.4.0"}


def test_in_the_mac_app_the_page_has_no_settings_of_its_own(server) -> None:
    """One place for every setting: inside the app the page leaves out its language, theme,
    text size and Settings controls (the app's Settings has them all)."""
    client, _, url = server
    client.login(url)
    _, _, browser = client.request("GET", "/")
    assert 'href="/settings"' in browser
    assert 'action="/prefs"' in browser
    _, _, inside = client.request("GET", "/", headers=APP_UA)
    assert 'href="/settings"' not in inside
    assert 'action="/prefs"' not in inside
    assert 'href="/reviews"' in inside  # the page's own pages stay
    _, _, settings = client.request("GET", "/settings", headers=APP_UA)
    assert 'href="questionme-app://settings"' in settings


def test_with_nothing_open_the_page_says_what_is_watched_and_how_to_review(
    server, tmp_path
) -> None:
    from questionme.review.service import resolve_target
    from questionme.schedule.watch import WatchSettings, watch

    client, _, url = server
    client.login(url)
    _, _, page = client.request("GET", "/")
    assert "No open questions." in page
    assert "Background work is off" in page  # no scheduler in tests
    assert "<code>questionme review &lt;folder | owner/repo | URL&gt;</code>" in page
    assert "questionme-app://" not in page  # a browser gets commands, not app buttons
    with Store.open() as store:
        watch(store, resolve_target(store, str(tmp_path)), WatchSettings())
    _, _, inside = client.request("GET", "/", headers=APP_UA)
    assert 'href="questionme-app://review"' in inside
    assert 'href="questionme-app://watching"' in inside
    assert "questionme review &lt;" not in inside


def test_with_no_exam_passed_the_empty_page_says_why_it_asks_nothing(server) -> None:
    """Check finding H1: a new user's reviews ask nothing until the exams are taken; the page
    says so instead of only "No open questions", with a button for the exams in the app."""
    from questionme.config.settings import Settings, save_settings

    client, _, url = server
    client.login(url)
    _, _, mock = client.request("GET", "/")
    assert "exam is passed for your model yet" not in mock  # the mock takes no exams
    save_settings(
        Settings.model_validate(
            {"default_model": {"provider": "anthropic", "model": "claude-sonnet-5-5"}}
        )
    )
    _, _, page = client.request("GET", "/")
    assert "exam is passed for your model yet" in page
    assert "<code>questionme exams run</code>" in page
    _, _, inside = client.request("GET", "/", headers=APP_UA)
    assert 'href="questionme-app://exams"' in inside


def test_the_learning_report_can_be_approved_or_rejected_on_the_page(server) -> None:
    """Check finding M8: the monthly learning report's proposals were command-line only; the
    page (and so the Mac app) approves and rejects them, and the home page says they wait."""
    from tests.factories import proposal

    from questionme.schemas import ProposalStatus

    client, app, url = server
    client.login(url)
    with Store.open() as store:
        keep = store.proposals.add(proposal())
        drop = store.proposals.add(proposal())
    _, _, home = client.request("GET", "/")
    assert "proposes 2 change(s)" in home
    assert 'href="/learning"' in home
    _, _, page = client.request("GET", "/learning")
    assert "FIN-BT-001" in page
    assert "weight: 0.5" in page
    assert page.count('value="approve"') == 2
    status, headers, _ = client.request(
        "POST", "/learning/decide",
        {"csrf": app.csrf, "proposal_id": drop.id, "decision": "reject", "note": "too soon"},
    )  # fmt: skip
    assert status == 303
    assert headers["location"] == "/learning"
    status, _, _ = client.request(
        "POST", "/learning/decide",
        {"csrf": app.csrf, "proposal_id": keep.id, "decision": "approve"},
    )  # fmt: skip
    assert status == 303
    # Saved, and said so (it once said "Could not save it" when it could not apply yet).
    assert "Approved. Once its exams pass" in client.request("GET", "/learning")[2]
    with Store.open() as store:
        assert store.proposals.require(drop.id).status is ProposalStatus.REJECTED
        assert store.proposals.require(drop.id).note == "too soon"
        # Approved; it waits for its exams (none passed on the mock), as on the command line.
        assert store.proposals.require(keep.id).status in (
            ProposalStatus.APPLIED, ProposalStatus.BLOCKED, ProposalStatus.APPROVED
        )  # fmt: skip
    _, _, page = client.request("GET", "/learning")
    assert 'value="approve"' not in page
    assert "Decided earlier" in page
    with Store.open() as store:
        kept = store.proposals.require(keep.id).status
    if kept is not ProposalStatus.APPLIED:
        # Audit: approved but waiting for its exams, it is listed with a button that applies
        # it once they pass (`questionme learning apply`), so the page needs no terminal.
        assert "Approved, waiting for their exams" in page
        status, _, _ = client.request(
            "POST", "/learning/decide", {"csrf": app.csrf, "decision": "apply"}
        )
        assert status == 303
        _, _, page = client.request("GET", "/learning")
        # The mock is set up with no model here, so nothing can gate it: it says why.
        assert "Not applied: no model is configured" in page
    _, _, home = client.request("GET", "/")
    assert "proposes" not in home
    # Without the form's token nothing changes.
    assert client.request("POST", "/learning/decide", {"proposal_id": keep.id})[0] == 403


def test_a_problem_can_be_logged_and_linked_on_the_page(server) -> None:
    """Check finding M8: logging a problem QuestionMe should have caught, and saying which
    earlier question named it, was command-line only."""
    q, _ = stored(text="Does the backtest include the delisted names?")
    client, app, url = server
    client.login(url)
    _, _, page = client.request("GET", "/learning")
    assert 'action="/learning/problem"' in page
    status, _, _ = client.request(
        "POST", "/learning/problem",
        {"csrf": app.csrf, "title": "Backtest left out delisted names", "severity": "high",
         "target": q.target_id},
    )  # fmt: skip
    assert status == 303
    with Store.open() as store:
        (problem,) = store.problems.find()
    assert problem.title == "Backtest left out delisted names"
    assert problem.severity.value == "high"
    assert problem.target_id == q.target_id
    _, _, page = client.request("GET", "/learning")
    assert "Backtest left out delisted names" in page
    assert "No earlier question named it" in page
    form = {"csrf": app.csrf, "problem_id": problem.id}
    if problem.suggested_question_ids:
        assert "This one named it" in page
        form["question_id"] = problem.suggested_question_ids[0]
    else:
        form["none"] = "1"
    assert client.request("POST", "/learning/link", form)[0] == 303
    with Store.open() as store:
        assert store.problems.require(problem.id).link_decided
    # An empty title is refused with words, not an error page.
    client.request("POST", "/learning/problem", {"csrf": app.csrf, "title": " "})
    _, _, page = client.request("GET", "/learning")
    assert "Say briefly what went wrong." in page


def test_the_browser_settings_page_points_to_the_other_settings(server) -> None:
    client, _, url = server
    client.login(url)
    _, _, page = client.request("GET", "/settings")
    assert "<code>questionme caps</code>" in page
    assert "questionme-app://" not in page


_CJK = re.compile("[　-〿一-鿿＀-￯]")


@pytest.mark.parametrize("headers", [{}, APP_UA], ids=["browser", "mac-app"])
def test_every_word_switches_language_both_ways(server, headers) -> None:
    """English, then Chinese, then English again (the app's Settings saves the language and
    reloads the page): the last page has no Chinese left, and the middle one is Chinese."""
    from questionme.config.display import load_display, save_display

    client, _, url = server
    client.login(url)

    def pages() -> str:
        return "".join(client.request("GET", p, headers=headers)[2] for p in ("/", "/reviews"))

    def switch(code: str) -> None:
        save_display(load_display().model_copy(update={"language": code}))

    first = pages()
    switch("zh-CN")
    chinese = pages()
    switch("en")
    again = pages()
    assert not _CJK.search(_without_language_names(first))
    assert len(_CJK.findall(_without_language_names(chinese))) > 20
    assert not _CJK.search(_without_language_names(again)), _CJK.findall(again)[:20]


def _without_language_names(page: str) -> str:
    # The language picker names each language in itself ("简体中文"): that stays.
    return page.replace("简体中文", "")


def test_the_help_page_has_both_languages_a_search_and_every_section(server) -> None:
    from questionme import help as manual_text

    client, _, url = server
    assert client.request("GET", "/help")[0] == 403  # the link is needed here too
    client.login(url)
    status, _, page = client.request("GET", "/help")
    assert status == 200
    assert 'href="/help" aria-current="page"' in page  # in the header, marked as here
    assert '<a href="/help?lang=en" lang="en" aria-current="page">English</a>' in page
    assert '<a href="/help?lang=zh-CN" lang="zh-CN">简体中文</a>' in page
    english = manual_text.manual("en")
    for s in english.sections:
        assert f'<section id="{s.id}">' in page
    assert "<script" not in page

    _, _, chinese = client.request("GET", "/help?lang=zh-CN")
    assert '<article class="help" lang="zh-CN">' in chinese
    assert manual_text.manual("zh-CN").sections[0].title in chinese
    assert client.request("GET", "/help?lang=xx")[2].count('aria-current="page">English') == 1

    _, _, found = client.request("GET", "/help?q=Webull")
    assert "Sections that mention “Webull”" in found
    assert '<section id="trades">' in found
    assert '<section id="glossary">' not in found
    # A link to a section the search may hide opens the whole manual there.
    assert 'href="/help?lang=en#trades"' in found
    _, _, none = client.request("GET", "/help?q=%3Cb%3Ezzzz")
    assert "No section mentions “&lt;b&gt;zzzz”." in none
    assert "<b>zzzz" not in none


def test_in_the_mac_app_the_page_leaves_help_to_the_apps_sidebar(server) -> None:
    client, _, url = server
    client.login(url)
    _, _, inside = client.request("GET", "/", headers=APP_UA)
    assert 'href="/help"' not in inside
    _, _, browser = client.request("GET", "/")
    assert 'href="/help"' in browser


# -- Scan: what QuestionMe can see, with a tick box on each --------------------------------


def _scan_setup(tmp_path) -> tuple:
    from questionme.config.settings import ModelChoice, ProviderKind, Settings, save_settings

    root = tmp_path / "code"
    (root / "alpha" / ".git").mkdir(parents=True)
    (root / "beta").mkdir()
    (root / "beta" / "README.md").write_text("# beta\n")
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
            connectors={"files_roots": [str(root)], "web_domains": ["example.com"]},
        )
    )
    return root.resolve(), "https://example.com"


def test_the_scan_page_lists_with_tick_boxes_and_watches_what_was_ticked(server, tmp_path) -> None:
    from questionme.schedule.watch import watch_settings

    root, site = _scan_setup(tmp_path)
    client, app, url = server
    client.login(url)
    status, _, page = client.request("GET", "/scan")
    assert status == 200
    assert "What QuestionMe can see" in page
    assert 'action="/scan"' in page
    for locator in (f"file:{root}", f"file:{root / 'alpha'}", f"file:{root / 'beta'}", site):
        assert f'name="pick" value="{locator}"' in page
    assert "<script" not in page.lower()
    assert "mingstreet" not in page.lower()
    # Two ticked rows in one form.
    body = [("csrf", app.csrf), ("pick", f"file:{root / 'beta'}"), ("pick", site)]
    status, headers, _ = client.request("POST", "/scan", body)  # type: ignore[arg-type]
    assert status == 303
    assert headers["location"] == "/scan"
    _, _, after = client.request("GET", "/scan")
    assert "Watching beta" in after
    assert f'value="{root / "beta"}"' not in after  # watched rows have no tick box
    assert f'name="pick" value="file:{root / "beta"}"' not in after
    with Store.open() as store:
        watched = sorted(t.locator for t in store.targets.find() if watch_settings(t))
    assert watched == [f"file:{root / 'beta'}", site]


def test_the_scan_form_needs_its_token_and_an_empty_one_watches_nothing(server, tmp_path) -> None:
    root, _ = _scan_setup(tmp_path)
    client, app, url = server
    client.login(url)
    status, _, _ = client.request("POST", "/scan", {"pick": f"file:{root}"})
    assert status == 403
    status, _, _ = client.request("POST", "/scan", {"csrf": app.csrf})
    assert status == 303
    _, _, after = client.request("GET", "/scan")
    assert "Nothing ticked, so nothing is watched." in after
    with Store.open() as store:
        assert store.targets.find() == []
    # More fields than any scan could show is refused, not cut short.
    many = [("csrf", app.csrf)] + [("pick", f"file:/x{i}") for i in range(500)]
    status, _, _ = client.request("POST", "/scan", many)  # type: ignore[arg-type]
    assert status == 413


def test_the_scan_link_is_in_the_browser_header_but_not_inside_the_mac_app(server) -> None:
    client, _, url = server
    client.login(url)
    _, _, browser = client.request("GET", "/")
    assert 'href="/scan"' in browser
    _, _, inside = client.request("GET", "/", headers=APP_UA)
    assert 'href="/scan"' not in inside


def test_the_scan_form_watches_only_rows_the_scan_shows(server, tmp_path) -> None:
    """A form can't make QuestionMe read something the page never listed."""
    from questionme.config.settings import load_settings

    root, _ = _scan_setup(tmp_path)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    client, app, url = server
    client.login(url)
    body = [("csrf", app.csrf), ("pick", f"file:{elsewhere}"), ("pick", f"file:{root}")]
    status, _, _ = client.request("POST", "/scan", body)  # type: ignore[arg-type]
    assert status == 303
    _, _, after = client.request("GET", "/scan")
    assert "it is not in the scan&#x27;s list any more" in after or "not in the scan" in after
    assert str(elsewhere) not in load_settings().connector_settings().files_roots
    with Store.open() as store:
        assert [t.locator for t in store.targets.find()] == [f"file:{root}"]


def test_a_scan_that_fails_says_why_on_the_page(server, monkeypatch) -> None:
    from questionme.schedule import scan as sc

    async def broken(*args: object, **kwargs: object) -> object:
        raise RuntimeError("the store is locked")

    monkeypatch.setattr(sc, "scan", broken)
    client, _, url = server
    client.login(url)
    status, _, page = client.request("GET", "/scan")
    assert status == 200
    assert "The scan did not finish: the store is locked" in page
