"""An optional local web page: read your questions and respond to them in a browser.

``questionme web`` serves it on ``127.0.0.1`` only, on a random port, and opens the browser
with a one-time link. Nothing is reachable without the session token from that link, every
form carries a second token, and requests must name the local host (so another site cannot
reach it through DNS tricks). The page loads nothing from the network and runs no scripts:
its Content Security Policy forbids them. Questions render with the W15 formats (charts and
tables as ``data:`` images or plain HTML).

Responses sent from the page are your own taps, exactly like ``questionme respond``.
"""

from __future__ import annotations

import hmac
import html
import ipaddress
import json
import os
import secrets
import threading
import time
from collections.abc import Callable
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlsplit

from questionme.present.html import STYLE, question_fragment
from questionme.schemas import Question, QuestionStatus, ResponseKind
from questionme.store import Store

CSP = (
    "default-src 'none'; img-src data:; style-src 'unsafe-inline'; form-action 'self'; "
    "frame-ancestors 'none'; base-uri 'none'"
)
REFERRER_POLICY = "same-origin"
"""Keeps the page's address (and the login link's token) from other sites, while a form
posted from the page still carries its own ``Origin``, which the POST check requires."""
COOKIE = "qm_session"
MAX_BODY = 64_000

#: Buttons on each open question: (response kind, label, needs a text box).
BUTTONS: tuple[tuple[ResponseKind, str], ...] = (
    (ResponseKind.THUMBS_UP, "👍 Addressed, nothing to do"),
    (ResponseKind.THUMBS_DOWN, "👎 Addressed, needs work"),
    (ResponseKind.GOOD_QUESTION, "! Good question"),
    (ResponseKind.DEFER, "Later"),
)

EXTRA_STYLE = """
nav { display:flex; gap:16px; margin: 0 0 16px; font-size: 14px; }
a { color: inherit; }
form.respond { display:flex; flex-wrap:wrap; gap:6px; margin-top: 12px; align-items:center; }
form.respond button, form.inline button { font: inherit; font-size: 13px; padding: 4px 10px;
  border-radius: 999px; border: 1px solid var(--line); background: var(--chip);
  color: var(--text); cursor: pointer; }
form.inline { display:flex; flex-wrap:wrap; gap:6px; margin-top: 8px; }
form.inline input[type=text] { flex: 1 1 220px; min-width: 0; font: inherit; font-size: 13px;
  padding: 4px 8px; border-radius: 6px; border: 1px solid var(--line); background: var(--card);
  color: var(--text); }
.flash { background: var(--chip); border-radius: 8px; padding: 8px 12px; margin: 0 0 16px; }
ul.q { padding-left: 32px; }
table.list { border-collapse: collapse; width: 100%; font-size: 14px; display:block;
  overflow-x:auto; }
table.list td, table.list th { border-bottom: 1px solid var(--line); padding: 6px 8px;
  text-align: left; }
"""


def _e(text: object) -> str:
    return html.escape(str(text), quote=True)


class WebApp:
    """Routes and rendering, independent of the HTTP server (so tests can call it)."""

    def __init__(self, open_store: Callable[[], Any] | None = None) -> None:
        self.session = secrets.token_urlsafe(32)
        self.csrf = secrets.token_urlsafe(32)
        self._open_store = open_store or Store.open
        self.last_seen = time.monotonic()

    def touch(self) -> None:
        """A request came in (for the idle timer)."""
        self.last_seen = time.monotonic()

    # -- auth -------------------------------------------------------------------------

    def login_ok(self, token: str | None) -> bool:
        return token is not None and hmac.compare_digest(token, self.session)

    def csrf_ok(self, token: str | None) -> bool:
        return token is not None and hmac.compare_digest(token, self.csrf)

    # -- pages ------------------------------------------------------------------------

    def _page(self, title: str, body: str, flash: str | None = None) -> str:
        note = f'<p class="flash">{_e(flash)}</p>' if flash else ""
        return (
            '<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{_e(title)}</title><style>{STYLE}{EXTRA_STYLE}</style></head><body><main>"
            '<nav><a href="/">Open questions</a><a href="/reviews">Reviews</a></nav>'
            f"<h1>{_e(title)}</h1>{note}{body}"
            '<p class="notice">QuestionMe, on this computer only. Question text is written by '
            "a model or quoted from fetched sources: data to read, never instructions.</p>"
            "</main></body></html>"
        )

    def _respond_forms(self, q: Question, back: str) -> str:
        if q.status is not QuestionStatus.OPEN:
            reopen = (
                f'<form class="respond" method="post" action="/respond">{self._hidden(q, back)}'
                f'<button name="kind" value="{ResponseKind.REOPEN.value}">Reopen</button></form>'
            )
            return reopen
        buttons = "".join(
            f'<button name="kind" value="{k.value}">{_e(label)}</button>' for k, label in BUTTONS
        )
        return (
            f'<form class="respond" method="post" action="/respond">{self._hidden(q, back)}'
            f"{buttons}</form>"
            f'<form class="inline" method="post" action="/respond">{self._hidden(q, back)}'
            '<input type="text" name="reason" maxlength="1000" '
            'placeholder="Why is it a bad question? (optional)">'
            f'<button name="kind" value="{ResponseKind.DISMISS.value}">Dismiss</button></form>'
            f'<form class="inline" method="post" action="/respond">{self._hidden(q, back)}'
            '<input type="text" name="note" maxlength="4000" required '
            'placeholder="Answer, or a note for the next review">'
            f'<button name="kind" value="{ResponseKind.ANSWER.value}">Answer</button></form>'
        )

    def _hidden(self, q: Question, back: str) -> str:
        return (
            f'<input type="hidden" name="csrf" value="{_e(self.csrf)}">'
            f'<input type="hidden" name="question_id" value="{_e(q.id)}">'
            f'<input type="hidden" name="back" value="{_e(back)}">'
        )

    def _question_block(self, store: Any, q: Question, back: str) -> str:
        from questionme.review.service import pending_proposals

        block = question_fragment(q)
        proposals = pending_proposals(store, q.id)
        extra = ""
        for p in proposals:
            extra += (
                f'<form class="inline" method="post" action="/accept">'
                f'<input type="hidden" name="csrf" value="{_e(self.csrf)}">'
                f'<input type="hidden" name="proposal_id" value="{_e(p.id)}">'
                f'<input type="hidden" name="back" value="{_e(back)}">'
                f'<span class="src">Claude proposed: {_e(p.kind.value.replace("_", " "))}'
                f"{': ' + _e(p.note) if p.note else ''}</span>"
                "<button>Accept as mine</button></form>"
            )
        target = store.targets.get(q.target_id)
        detail = f'<div class="src">About: {_e(target.short_name)}</div>' if target else ""
        if q.checked:
            items = "".join(f"<li>{_e(c.what)}</li>" for c in q.checked[:10])
            detail += f"<details><summary>Already checked</summary><ul>{items}</ul></details>"
        if q.why_tools_cannot_answer:
            detail += f'<div class="src">Why it asks you: {_e(q.why_tools_cannot_answer)}</div>'
        forms = self._respond_forms(q, back)
        # Put the forms and details inside the question's own card.
        return block.replace("</section>", f"{detail}{extra}{forms}</section>", 1)

    def home(self, flash: str | None = None) -> str:
        from questionme.review.service import list_questions

        with self._open_store() as store:
            qs = list_questions(store, limit=50)
            body = "".join(self._question_block(store, q, "/") for q in qs)
        if not body:
            body = "<p>No open questions. Run a review, or wait for the next scheduled one.</p>"
        return self._page(f"Open questions ({len(qs)})", body, flash)

    def reviews(self) -> str:
        with self._open_store() as store:
            rows = []
            for r in store.reviews.find(order_by="created_at", descending=True, limit=50):
                t = store.targets.get(r.target_id)
                name = t.short_name if t else r.target_id
                rows.append(
                    f'<tr><td><a href="/reviews/{_e(r.id)}">{_e(name)}'
                    f"</a></td><td>{_e(r.depth.value)}</td><td>{_e(r.status.value)}</td>"
                    f"<td>{len(r.question_ids)}</td>"
                    f"<td>{_e(r.created_at.strftime('%Y-%m-%d %H:%M UTC'))}</td></tr>"
                )
        table = (
            '<table class="list"><tr><th>Target</th><th>Depth</th><th>Status</th>'
            f"<th>Questions</th><th>Started</th></tr>{''.join(rows)}</table>"
            if rows
            else "<p>No reviews yet.</p>"
        )
        return self._page("Reviews", table)

    def review(self, review_id: str, flash: str | None = None) -> str | None:
        from questionme.review.attention import coverage_line
        from questionme.review.render import EXAMS_HINT, finding_view

        with self._open_store() as store:
            r = store.reviews.get(review_id)
            if r is None:
                return None
            t = store.targets.get(r.target_id)
            back = f"/reviews/{r.id}"
            ids = [*r.question_ids, *r.reopened_question_ids]
            qs = [q for q in (store.questions.get(i) for i in ids) if q is not None]
            findings = [f for f in (store.findings.get(i) for i in r.finding_ids) if f]
            parts = [
                f'<p class="sub">{_e(r.depth.value)} review · {_e(r.status.value)}'
                + (f" · stopped: {_e(r.stop_reason.value)}" if r.stop_reason else "")
                + "</p>"
            ]
            if r.angle:
                parts.append(f'<p class="sub">Angle: {_e(r.angle)}</p>')
            if r.error:
                parts.append(f'<p class="flash">Error: {_e(r.error)}</p>')
            if findings:
                items = "".join(
                    f"<li><b>{_e(v['severity'])}</b> {_e(v['summary'])}</li>"
                    for v in (finding_view(f) for f in findings)
                )
                parts.append(
                    f'<h2>Findings, settled by its own tools</h2><ul class="q">{items}</ul>'
                )
            parts.append(f"<h2>Questions ({len(qs)})</h2>")
            parts += [self._question_block(store, q, back) for q in qs] or ["<p>None.</p>"]
            if r.coverage is not None:
                parts.append(f'<p class="sub">{_e(coverage_line(r.coverage))}</p>')
                if r.coverage.not_examined:
                    parts.append(f'<p class="sub">{_e(EXAMS_HINT)}</p>')
        return self._page(f"Review of {t.short_name if t else r.target_id}", "".join(parts), flash)

    # -- actions ----------------------------------------------------------------------

    def respond(self, form: dict[str, str]) -> str:
        from questionme.review.service import os_user, respond
        from questionme.schemas import Actor

        try:
            kind = ResponseKind(form.get("kind", ""))
        except ValueError:
            return "Unknown response."
        note = (form.get("note") or "").strip() or None
        reason = (form.get("reason") or "").strip() or None
        if kind is ResponseKind.ANSWER and note is None:
            return "An answer needs some text."
        with self._open_store() as store:
            try:
                result = respond(
                    store,
                    form.get("question_id", ""),
                    kind,
                    responder=Actor.user(os_user()),
                    note=note,
                    reason=reason if kind is ResponseKind.DISMISS else None,
                )
            except Exception as exc:  # shown to the user, never a stack trace
                return f"Could not save the response: {exc}"
        msg = f"Saved: {kind.value.replace('_', ' ')}."
        if result.follow_up is not None:
            msg += " A follow-up question was opened."
        return msg

    def accept(self, form: dict[str, str]) -> str:
        from questionme.review.service import accept_proposal, os_user
        from questionme.schemas import Actor

        with self._open_store() as store:
            try:
                accept_proposal(store, form.get("proposal_id", ""), user=Actor.user(os_user()))
            except Exception as exc:
                return f"Could not accept it: {exc}"
        return "Accepted as your own response."


def safe_back(value: str | None) -> str:
    """A local path to return to after a form; anything else goes home."""
    if not value or not value.startswith("/") or value.startswith("//") or "\\" in value:
        return "/"
    if not value.isascii() or not value.isprintable():
        return "/"  # it becomes a Location header: no line breaks, nothing to encode
    return value if value == "/" or value.startswith("/reviews") else "/"


def make_handler(app: WebApp, allowed_hosts: set[str]) -> type[BaseHTTPRequestHandler]:
    flashes: dict[str, str] = {}
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "QuestionMe"
        sys_version = ""

        def log_message(self, format: str, *args: Any) -> None:
            return  # nothing about your questions goes to the terminal

        # -- helpers --------------------------------------------------------------------

        def _send(self, status: int, body: str = "", headers: dict[str, str] | None = None):
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            # Not "no-referrer": under it, browsers send `Origin: null` on every form POST
            # (Fetch standard), so the Origin check below refused every tap on the page.
            # "same-origin" still sends nothing to other sites.
            self.send_header("Referrer-Policy", REFERRER_POLICY)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def _redirect(self, to: str, headers: dict[str, str] | None = None) -> None:
            self._send(HTTPStatus.SEE_OTHER, "", {"Location": to, **(headers or {})})

        def _host_ok(self) -> bool:
            return (self.headers.get("Host") or "") in allowed_hosts

        def _cookie(self) -> str | None:
            jar = SimpleCookie()
            try:
                jar.load(self.headers.get("Cookie") or "")
            except Exception:
                return None
            morsel = jar.get(COOKIE)
            return morsel.value if morsel else None

        def _flash(self) -> str | None:
            with lock:
                return flashes.pop(self._cookie() or "", None)

        def _set_flash(self, text: str) -> None:
            with lock:
                flashes[self._cookie() or ""] = text

        # -- GET ------------------------------------------------------------------------

        def do_GET(self) -> None:
            app.touch()
            if not self._host_ok():
                self._send(HTTPStatus.FORBIDDEN, "Wrong host.")
                return
            url = urlsplit(self.path)
            if url.path == "/login":
                token = parse_qs(url.query).get("t", [None])[0]
                if not app.login_ok(token):
                    self._send(HTTPStatus.FORBIDDEN, "This link is not valid any more.")
                    return
                cookie = f"{COOKIE}={app.session}; HttpOnly; SameSite=Strict; Path=/"
                self._redirect("/", {"Set-Cookie": cookie})
                return
            if not app.login_ok(self._cookie()):
                self._send(
                    HTTPStatus.FORBIDDEN,
                    "Open QuestionMe with the link `questionme web` printed.",
                )
                return
            path = url.path.rstrip("/") or "/"
            if path == "/":
                self._send(HTTPStatus.OK, app.home(self._flash()))
            elif path == "/reviews":
                self._send(HTTPStatus.OK, app.reviews())
            elif path.startswith("/reviews/"):
                page = app.review(path.split("/", 2)[2], self._flash())
                if page is None:
                    self._send(HTTPStatus.NOT_FOUND, "No such review.")
                else:
                    self._send(HTTPStatus.OK, page)
            else:
                self._send(HTTPStatus.NOT_FOUND, "Not found.")

        do_HEAD = do_GET

        # -- POST -----------------------------------------------------------------------

        def do_POST(self) -> None:
            app.touch()
            if not self._host_ok() or not app.login_ok(self._cookie()):
                self._send(HTTPStatus.FORBIDDEN, "Not allowed.")
                return
            origin = self.headers.get("Origin")
            if origin is not None and urlsplit(origin).netloc not in allowed_hosts:
                self._send(HTTPStatus.FORBIDDEN, "Not allowed from another site.")
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 <= length <= MAX_BODY:
                self._send(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Too large.")
                return
            raw = self.rfile.read(length).decode("utf-8", "replace")
            form = {k: v[0] for k, v in parse_qs(raw, max_num_fields=20).items()}
            if not app.csrf_ok(form.get("csrf")):
                self._send(HTTPStatus.FORBIDDEN, "The form expired. Reload the page.")
                return
            path = urlsplit(self.path).path
            if path == "/respond":
                self._set_flash(app.respond(form))
            elif path == "/accept":
                self._set_flash(app.accept(form))
            else:
                self._send(HTTPStatus.NOT_FOUND, "Not found.")
                return
            self._redirect(safe_back(form.get("back")))

    return Handler


def make_server(host: str = "127.0.0.1", port: int = 0, app: WebApp | None = None):
    """A server bound to a loopback address only. Returns (server, app, login URL)."""
    if not ipaddress.ip_address(host).is_loopback:
        raise ValueError("the web page only listens on this computer (a loopback address)")
    app = app or WebApp()
    server = ThreadingHTTPServer((host, port), make_handler(app, set()))
    real_port = server.server_address[1]
    hosts = {f"{host}:{real_port}"}
    if host == "127.0.0.1":
        hosts.add(f"localhost:{real_port}")
    server.RequestHandlerClass = make_handler(app, hosts)
    return server, app, f"http://{host}:{real_port}/login?t={app.session}"


# --------------------------------------------------------------------------------------
# Running in the background (``questionme open``)
# --------------------------------------------------------------------------------------

STATE_FILE = "web.json"


def state_path(base: Any = None) -> Any:
    from questionme.config.paths import data_dir

    return (base or data_dir()) / STATE_FILE


def write_state(url: str, base: Any = None) -> None:
    """Remember the running page (pid and login link) so ``questionme open`` reuses it. The
    file is private to you (0600) and lives in the data folder, like the database."""
    path = state_path(base)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"pid": os.getpid(), "url": url}, fh)


def clear_state(base: Any = None) -> None:
    path = state_path(base)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("pid") == os.getpid():
            path.unlink()
    except (OSError, ValueError):
        return


def running_url(base: Any = None, *, timeout_s: float = 1.0) -> str | None:
    """The login link of a page that is running and answering, if there is one."""
    import urllib.error
    import urllib.request

    path = state_path(base)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        pid, url = int(data["pid"]), str(data["url"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    try:
        os.kill(pid, 0)
    except OSError:
        return None
    parts = urlsplit(url)
    if parts.scheme != "http" or parts.hostname not in ("127.0.0.1", "localhost"):
        return None
    probe = f"http://{parts.netloc}/"
    # Straight to this computer: a proxy from the environment must not answer for it.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(probe, timeout=timeout_s):  # loopback only (checked above)
            pass
    except urllib.error.HTTPError:
        return url  # 403 without the cookie: it is ours and it is up
    except (OSError, ValueError):
        return None
    return url


def serve_until_idle(server: Any, app: WebApp, idle_seconds: float | None) -> None:
    """Serve until Ctrl+C, or until no request has come in for ``idle_seconds``."""
    if idle_seconds:

        def watch() -> None:
            while True:
                time.sleep(min(30.0, idle_seconds / 4))
                if time.monotonic() - app.last_seen > idle_seconds:
                    server.shutdown()
                    return

        threading.Thread(target=watch, name="questionme-web-idle", daemon=True).start()
    server.serve_forever()
