"""An optional local web page: read your questions and respond to them in a browser.

``questionme web`` serves it on ``127.0.0.1`` only, on a random port, and opens the browser
with a one-time link. Nothing is reachable without the session token from that link, every
form carries a second token, and requests must name the local host (so another site cannot
reach it through DNS tricks). The page loads nothing from the network and runs no scripts:
its Content Security Policy forbids them. Questions render with the W15 formats (charts and
tables as ``data:`` images or plain HTML).

Responses sent from the page are your own taps, exactly like ``questionme respond``.

Every page has the same header: Open questions, Reviews, a one-click language switch
(EN / 简体中文), light / follow the computer / dark, smaller and larger text, and Settings
(font, text size, line spacing, spacing between cards, page width, contrast, the language of
new questions), which previews each choice as it is picked. Choices are saved in
``settings.json`` (``display``), like ``questionme settings set``.
"""

from __future__ import annotations

import hmac
import html
import ipaddress
import json
import os
import re
import secrets
import socketserver
import threading
import time
from collections.abc import Callable, Sequence
from contextvars import ContextVar
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from questionme.config.display import DisplaySettings, load_display
from questionme.i18n import (
    HTML_LANG,
    LANGUAGES,
    N_,
    SHORT_NAMES,
    item_sep,
    labelled,
    lead,
    list_sep,
    term,
    tr,
    use_language,
)
from questionme.i18n import current as current_language
from questionme.present.html import STYLE, question_fragment, where_fragment
from questionme.present.theme import page_css, preview_css, root_attrs
from questionme.schemas import (
    Question,
    QuestionStatus,
    ResponseKind,
    ReviewStatus,
    SourceProblem,
)
from questionme.store import Store

#: The QuestionMe Mac app adds this to its web view's user agent. Inside the app the page
#: leaves out its own look controls (the app's Settings has every setting, in one place) and
#: its buttons ask the app to act, with ``questionme-app:`` links only the app follows. A
#: browser that sent it would only get those buttons, which do nothing there.
APP_AGENT = "QuestionMeApp/"
APP_LINK = "questionme-app://"
_IN_APP: ContextVar[bool] = ContextVar("questionme_in_app", default=False)


def in_app() -> bool:
    """Whether the page being made is for the Mac app's window."""
    return _IN_APP.get()


CSP = (
    "default-src 'none'; img-src data:; style-src 'unsafe-inline'; form-action 'self'; "
    "frame-ancestors 'none'; base-uri 'none'"
)
REFERRER_POLICY = "same-origin"
"""Keeps the page's address (and the login link's token) from other sites, while a form
posted from the page still carries its own ``Origin``, which the POST check requires."""
COOKIE = "qm_session"
MAX_BODY = 64_000
#: Fields the Scan page's form may send (a ticked row each, and the form's own).
SCAN_FIELDS = 410

#: Buttons on each open question: (response kind, label).
BUTTONS: tuple[tuple[ResponseKind, str], ...] = (
    (ResponseKind.THUMBS_UP, N_("👍 Addressed, nothing to do")),
    (ResponseKind.THUMBS_DOWN, N_("👎 Addressed, needs work")),
    (ResponseKind.GOOD_QUESTION, N_("! Good question")),
    (ResponseKind.DEFER, N_("Later")),
)

EXTRA_STYLE = """
header.bar { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between;
  gap: 8px 16px; margin: 0 0 16px; }
nav.main { display:flex; flex-wrap:wrap; gap: 4px 16px; font-size: 0.93rem; }
nav.main a { text-decoration: none; color: var(--text2); padding: 2px 0;
  border-bottom: 2px solid transparent; }
nav.main a[aria-current="page"] { color: var(--text); border-bottom-color: var(--accent); }
.tools { display:flex; flex-wrap:wrap; align-items:center; gap: 6px 8px; }
form.seg { display:inline-flex; margin:0; border: 1px solid var(--line); border-radius: 999px;
  overflow: hidden; background: var(--card); }
form.seg button { font: inherit; font-size: 0.8rem; line-height: 1.4; padding: 4px 10px;
  border: 0; background: transparent; color: var(--text2); cursor: pointer; min-width: 32px; }
form.seg button + button { border-left: 1px solid var(--line); }
form.seg button svg { display: block; margin: 2px 0; }
form.seg button[aria-pressed="true"] { background: var(--chip); color: var(--text);
  font-weight: 600; }
a.gear { font-size: 0.8rem; line-height: 1.4; padding: 4px 12px; border-radius: 999px;
  border: 1px solid var(--line); background: var(--card); color: var(--text);
  text-decoration: none; white-space: nowrap; }
a.gear[aria-current="page"] { background: var(--chip); font-weight: 600; }
.empty .acts { display:flex; flex-wrap:wrap; gap: 8px; margin: 14px 0 6px; }
a.btn { font-size: 0.93rem; padding: 6px 14px; border-radius: 999px; text-decoration: none;
  border: 1px solid var(--line); background: var(--chip); color: var(--text); }
a.btn.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
.empty code, .elsewhere code { font: 0.85em var(--mono); }
.elsewhere { border: 1px solid var(--line); border-radius: 10px; padding: 10px 14px;
  margin: 0 0 16px; background: var(--card); }
a { color: inherit; }
button:focus-visible, a:focus-visible, input:focus-visible, label:focus-within {
  outline: 2px solid var(--accent); outline-offset: 2px; }
form.respond { display:flex; flex-wrap:wrap; gap:6px; margin-top: 12px; align-items:center; }
form.respond button, form.inline button { font: inherit; font-size: 0.87rem; padding: 4px 10px;
  border-radius: 999px; border: 1px solid var(--line); background: var(--chip);
  color: var(--text); cursor: pointer; }
form.inline { display:flex; flex-wrap:wrap; gap:6px; margin-top: 8px; }
form.inline input[type=text] { flex: 1 1 18em; min-width: 0; font: inherit; font-size: 0.87rem;
  padding: 4px 8px; border-radius: 6px; border: 1px solid var(--line); background: var(--card);
  color: var(--text); }
.flash { background: var(--chip); border-radius: 8px; padding: 8px 12px; margin: 0 0 16px; }
ul.q { padding-left: 32px; }
table.list { border-collapse: collapse; width: 100%; font-size: 0.93rem; display:block;
  overflow-x:auto; }
table.list td, table.list th { border-bottom: 1px solid var(--line); padding: 6px 8px;
  text-align: left; }
table.list .why { margin-top: 2px; max-width: 32em; }
.qlist { display: none; }
nav.sort { font-size: 0.87rem; color: var(--text2); margin: -4px 0 14px; display: flex;
  flex-wrap: wrap; gap: 4px 6px; align-items: baseline; }
nav.sort a { color: var(--text2); text-decoration: none; padding: 2px 8px; border-radius: 999px;
  border: 1px solid transparent; }
nav.sort a:hover { color: var(--text); }
nav.sort a[aria-current="true"] { color: var(--text); border-color: var(--line);
  background: var(--card); }
.qexport { margin-left: auto; font-size: 0.8rem; color: var(--text2); display: flex;
  flex-wrap: wrap; gap: 2px 8px; align-items: baseline; }
.qexport a, nav.export a { color: var(--accent); text-decoration: none; white-space: nowrap; }
.qexport a:hover, nav.export a:hover { text-decoration: underline; }
nav.export { margin-top: -10px; }
.qg { font-size: 0.8rem; font-weight: 600; color: var(--text2); margin: 8px 2px 0; }
.qg:first-child { margin-top: 0; }
a.qi { display: block; text-decoration: none; color: var(--text); background: var(--card);
  border: 1px solid var(--line); border-radius: 10px; padding: 8px 10px; }
a.qi[aria-current="true"] { border-color: var(--accent); box-shadow: inset 3px 0 var(--accent); }
a.qi .qt { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical;
  overflow: hidden; font-size: 0.93rem; line-height: 1.35; margin-top: 4px; }
a.qi .qa { display: block; font-size: 0.8rem; color: var(--text2); margin-top: 4px;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
@media (min-width: 880px) {
  main:has(.split) { max-width: calc(var(--maxw) + 324px); }
  .split { display: grid; grid-template-columns: minmax(210px, 300px) minmax(0, 1fr);
    gap: 0 24px; align-items: start; }
  .qlist { display: flex; flex-direction: column; gap: 6px; position: sticky; top: 12px;
    max-height: calc(100vh - 24px); overflow-y: auto; padding: 1px; }
  .qcards > .q:not(.sel) { display: none; }
}
"""

SCAN_STYLE = """
form.scan .check { padding: 4px 0; }
form.scan .check b { font-weight: 600; }
form.scan .check .src, form.scan .check .cost { display: block; font-size: 0.8rem;
  color: var(--text2); overflow-wrap: anywhere; }
form.scan .check.off { cursor: default; color: var(--text2); }
form.scan .dot { width: 1em; text-align: center; }
"""

SETTINGS_STYLE = """
.set-grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 8px 24px; align-items: start; }
.preview { position: sticky; top: 12px; }
.preview .label { font-size: 0.8rem; color: var(--text2); margin: 0 0 6px; }
form.settings fieldset { border: 1px solid var(--line); border-radius: 10px;
  background: var(--card);
  margin: 0 0 var(--gap); padding: 10px var(--pad) 12px; min-width: 0; }
form.settings legend { font-weight: 600; padding: 0 6px; }
.opts { display:flex; flex-wrap:wrap; gap: 6px; }
.opts label { display:inline-flex; align-items:center; gap: 6px; border: 1px solid var(--line);
  border-radius: 8px; padding: 4px 10px; cursor: pointer; background: var(--bg); }
.opts label:has(input:checked) { border-color: var(--accent); background: var(--chip);
  font-weight: 600; }
.opts input { margin: 0; accent-color: var(--accent); }
.opts.fonts label { flex: 1 1 140px; flex-direction: column; align-items: flex-start; gap: 0; }
.opts.fonts .sample { font-size: 1.2rem; line-height: 1.4; font-weight: 400; }
.opts.fonts .name { font-size: 0.8rem; color: var(--text2); font-family: var(--font); }
.ff-system { font-family: FAMILY_SYSTEM; } .ff-serif { font-family: FAMILY_SERIF; }
.ff-rounded { font-family: FAMILY_ROUNDED; } .ff-legible { font-family: FAMILY_LEGIBLE; }
.ff-mono { font-family: FAMILY_MONO; }
.row { display:flex; flex-wrap:wrap; align-items:center; gap: 6px 10px; margin-top: 8px; }
.row input[type=text] { font: inherit; padding: 4px 8px; border-radius: 6px; min-width: 0;
  border: 1px solid var(--line); background: var(--bg); color: var(--text); flex: 1 1 180px; }
.check { display:flex; align-items:flex-start; gap: 8px; margin: 6px 0; cursor: pointer; }
.check input { margin-top: 0.3em; accent-color: var(--accent); }
.hint { font-size: 0.8rem; color: var(--text2); margin: 6px 0 0; }
.actions { display:flex; flex-wrap:wrap; gap: 8px; margin: 4px 0 16px; }
.actions button { font: inherit; padding: 6px 16px; border-radius: 999px; cursor: pointer;
  border: 1px solid var(--line); background: var(--card); color: var(--text); }
.actions button.primary { background: var(--accent); border-color: var(--accent);
  color: #ffffff; font-weight: 600; }
pre.cli, pre.log { white-space: pre-wrap; font: 0.8rem/1.5 var(--mono); background: var(--chip);
  padding: 8px; border-radius: 6px; margin: 6px 0 0; overflow-wrap: anywhere; }
details.log { margin-top: 16px; }
"""


def _settings_style() -> str:
    from questionme.config.display import FontChoice
    from questionme.present.theme import FONT_STACKS

    out = SETTINGS_STYLE
    for choice in ("system", "serif", "rounded", "legible", "mono"):
        out = out.replace(f"FAMILY_{choice.upper()}", FONT_STACKS[FontChoice(choice)])
    return out


_CODE = re.compile(r"`([^`]+)`")


def _e(text: object) -> str:
    return html.escape(str(text), quote=True)


def _code(text: str) -> str:
    """``text`` escaped, with its `commands` shown as code."""
    return _CODE.sub(r"<code>\1</code>", _e(text))


#: (setting, value, label) for the Settings form; labels are translated when shown.
THEMES = (("system", N_("Follow the computer")), ("light", N_("Light")), ("dark", N_("Dark")))
FONTS = (
    ("system", N_("System")),
    ("serif", N_("Serif")),
    ("rounded", N_("Rounded")),
    ("legible", N_("Easy to read")),
    ("mono", N_("Monospace")),
    ("custom", N_("Another font on this computer")),
)
LINE_LABELS = {
    1.3: N_("Tight"),
    1.5: N_("Normal"),
    1.7: N_("Relaxed"),
    1.9: N_("Loose"),
    2.1: N_("Very loose"),
}
DENSITIES = (("comfortable", N_("Comfortable")), ("compact", N_("Compact")))
#: Longest line the context page shows whole (a minified file has lines of megabytes).
CONTEXT_LINE_CHARS = 400


def _cut_line(line: str) -> str:
    return line if len(line) <= CONTEXT_LINE_CHARS else line[: CONTEXT_LINE_CHARS - 1] + "…"


#: How sure the review is of what it read, in words (the context page).
EVIDENCE_STATUS = {
    "unchecked": N_("not checked yet"),
    "insufficient": N_("not enough to tell"),
    "supported": N_("confirmed"),
    "contradicted": N_("contradicted"),
    "stale": N_("out of date"),
}
EDITOR_LABELS = (
    ("vscode", N_("VS Code")),
    ("cursor", N_("Cursor")),
    ("none", N_("No editor link")),
)
WIDTH_LABELS = (
    ("narrow", N_("Narrow")),
    ("normal", N_("Normal")),
    ("wide", N_("Wide")),
    ("full", N_("Full width")),
)
QUESTION_LANGUAGES = (
    ("auto", N_("Same as the interface")),
    ("en", "English"),
    ("zh-CN", "简体中文"),
)


# Theme icons drawn inline (not font glyphs, which differ from one computer to the next).
_SVG = (
    '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false" '
    'fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">'
)
_ICON_SUN = (
    f'{_SVG}<circle cx="8" cy="8" r="3"/><path d="M8 1v1.5M8 13.5V15M1 8h1.5M13.5 8H15'
    'M3 3l1.1 1.1M11.9 11.9L13 13M3 13l1.1-1.1M11.9 4.1L13 3"/></svg>'
)
_ICON_AUTO = (
    f'{_SVG}<circle cx="8" cy="8" r="6"/><path d="M8 2a6 6 0 0 0 0 12z" fill="currentColor"/></svg>'
)
_ICON_MOON = f'{_SVG}<path d="M13.5 9.6A6 6 0 1 1 6.4 2.5a4.6 4.6 0 0 0 7.1 7.1z"/></svg>'


class WebApp:
    """Routes and rendering, independent of the HTTP server (so tests can call it)."""

    def __init__(
        self, open_store: Callable[[], Any] | None = None, base: Path | None = None
    ) -> None:
        self.session = secrets.token_urlsafe(32)
        self.csrf = secrets.token_urlsafe(32)
        self._open_store = open_store or Store.open
        self._base = base
        self.last_seen = time.monotonic()

    def touch(self) -> None:
        """A request came in (for the idle timer)."""
        self.last_seen = time.monotonic()

    # -- auth -------------------------------------------------------------------------

    def login_ok(self, token: str | None) -> bool:
        return token is not None and hmac.compare_digest(token, self.session)

    def csrf_ok(self, token: str | None) -> bool:
        return token is not None and hmac.compare_digest(token, self.csrf)

    # -- display ----------------------------------------------------------------------

    def display(self) -> DisplaySettings:
        """The saved look and language, read for every page so a change applies at once."""
        return load_display(self._base)

    # -- pages ------------------------------------------------------------------------

    def _header(self, d: DisplaySettings, here: str) -> str:
        def current(path: str) -> str:
            page = here.split("?", 1)[0]  # the questions page sorted, or with one picked
            on = page == path or (path == "/reviews" and here.startswith("/reviews/"))
            return ' aria-current="page"' if on else ""

        def pressed(on: bool) -> str:
            return f' aria-pressed="{"true" if on else "false"}"'

        hidden = (
            f'<input type="hidden" name="csrf" value="{_e(self.csrf)}">'
            f'<input type="hidden" name="back" value="{_e(here)}">'
        )
        langs = "".join(
            f'<button name="language" value="{code}" lang="{HTML_LANG[code]}" '
            f'title="{_e(name)}"{pressed(d.language == code)}>{_e(SHORT_NAMES[code])}</button>'
            for code, name in LANGUAGES.items()
        )
        themes = "".join(
            f'<button name="theme" value="{value}" title="{_e(tr(label))}" '
            f'aria-label="{_e(tr(label))}"{pressed(d.theme.value == value)}>{icon}</button>'
            for value, label, icon in (
                ("light", "Light", _ICON_SUN),
                ("system", "Follow the computer", _ICON_AUTO),
                ("dark", "Dark", _ICON_MOON),
            )
        )
        sizes = (
            f'<button name="size" value="down" title="{_e(tr("Smaller text"))}" '
            f'aria-label="{_e(tr("Smaller text"))}">A\u2212</button>'
            f'<button name="size" value="up" title="{_e(tr("Larger text"))}" '
            f'aria-label="{_e(tr("Larger text"))}">A+</button>'
        )
        # Scan and Help are in the Mac app's own window, so the page shows them only in a
        # browser.
        scan = "" if in_app() else f'<a href="/scan"{current("/scan")}>{_e(tr("Scan"))}</a>'
        help_link = "" if in_app() else f'<a href="/help"{current("/help")}>{_e(tr("Help"))}</a>'
        nav = (
            f'<nav class="main"><a href="/"{current("/")}>{_e(tr("Open questions"))}</a>'
            f'<a href="/reviews"{current("/reviews")}>{_e(tr("Reviews"))}</a>'
            f'<a href="/learning"{current("/learning")}>{_e(tr("Problems and learning"))}</a>'
            f"{scan}{help_link}</nav>"
        )
        if in_app():
            # The app's own Settings has the language and every look setting: one place.
            return f'<header class="bar">{nav}</header>'
        return (
            '<header class="bar">'
            f"{nav}"
            '<div class="tools">'
            f'<form class="seg" method="post" action="/prefs" aria-label="{_e(tr("Language"))}">'
            f"{hidden}{langs}</form>"
            f'<form class="seg" method="post" action="/prefs" aria-label="{_e(tr("Theme"))}">'
            f"{hidden}{themes}</form>"
            f'<form class="seg" method="post" action="/prefs" aria-label="{_e(tr("Text size"))}">'
            f"{hidden}{sizes}</form>"
            f'<a class="gear" href="/settings"{current("/settings")}>⚙\ufe0e '
            f"{_e(tr('Settings'))}</a>"
            "</div></header>"
        )

    def _page(
        self,
        title: str,
        body: str,
        flash: str | None = None,
        *,
        here: str = "/",
        d: DisplaySettings | None = None,
        extra_style: str = "",
    ) -> str:
        d = d or self.display()
        note = f'<p class="flash" role="status">{_e(flash)}</p>' if flash else ""
        lang = HTML_LANG.get(current_language(), "en")
        return (
            f'<!doctype html><html {root_attrs(d, lang)}><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{_e(title)} · QuestionMe</title>"
            f"<style>{page_css(d)}{STYLE}{EXTRA_STYLE}{extra_style}</style></head><body><main>"
            f"{self._header(d, here)}"
            f"<h1>{_e(title)}</h1>{note}{body}"
            f'<p class="notice">{_e(tr(PAGE_NOTICE))}</p>'
            "</main></body></html>"
        )

    def not_found(self, message: str) -> str:
        """A missing page or review, inside the usual page, so its links lead back."""
        return self._page(tr("Not found"), f"<p>{_e(message)}</p>", here="")

    def refusal(self, message: str) -> str:
        """A refused request as a small page in the saved look and language. It has no
        links: the reader is not signed in, or the request did not come from the page."""
        d = self.display()
        lang = HTML_LANG.get(current_language(), "en")
        text = _CODE.sub(r"<code>\1</code>", _e(message))
        return (
            f'<!doctype html><html {root_attrs(d, lang)}><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>QuestionMe</title><style>{page_css(d)}{STYLE}{EXTRA_STYLE}</style></head>"
            f"<body><main><h1>QuestionMe</h1><p>{text}</p></main></body></html>"
        )

    def _respond_forms(self, q: Question, back: str) -> str:
        if q.status is not QuestionStatus.OPEN:
            reopen = (
                f'<form class="respond" method="post" action="/respond">{self._hidden(q, back)}'
                f'<button name="kind" value="{ResponseKind.REOPEN.value}">'
                f"{_e(tr('Reopen'))}</button></form>"
            )
            return reopen
        buttons = "".join(
            f'<button name="kind" value="{k.value}">{_e(tr(label))}</button>'
            for k, label in BUTTONS
        )
        return (
            f'<form class="respond" method="post" action="/respond">{self._hidden(q, back)}'
            f"{buttons}</form>"
            f'<form class="inline" method="post" action="/respond">{self._hidden(q, back)}'
            '<input type="text" name="reason" maxlength="1000" '
            f'placeholder="{_e(tr("Why is it a bad question? (optional)"))}">'
            f'<button name="kind" value="{ResponseKind.DISMISS.value}">'
            f"{_e(tr('Dismiss'))}</button></form>"
            f'<form class="inline" method="post" action="/respond">{self._hidden(q, back)}'
            '<input type="text" name="note" maxlength="4000" required '
            f'placeholder="{_e(tr("Answer, or a note for the next review"))}">'
            f'<button name="kind" value="{ResponseKind.ANSWER.value}">'
            f"{_e(tr('Answer'))}</button></form>"
        )

    def _hidden(self, q: Question, back: str) -> str:
        return (
            f'<input type="hidden" name="csrf" value="{_e(self.csrf)}">'
            f'<input type="hidden" name="question_id" value="{_e(q.id)}">'
            f'<input type="hidden" name="back" value="{_e(back)}">'
        )

    def _question_block(self, store: Any, q: Question, back: str, d: DisplaySettings) -> str:
        from questionme.present.where import question_places
        from questionme.review.service import pending_proposals

        block = question_fragment(
            q,
            expand=d.expand_details,
            places=question_places(store, q),
            context=lambda i: f"/where/{q.id}/{i}",
            editor=d.editor.value,
            actions=_export_links(
                tr("Export this question:"), {"q": q.id}, QUESTION_EXPORT_FORMATS, "qexport"
            ),
        )
        proposals = pending_proposals(store, q.id)
        extra = ""
        for p in proposals:
            proposed = tr("Claude proposed: {response}", response=term(p.kind))
            extra += (
                f'<form class="inline" method="post" action="/accept">'
                f'<input type="hidden" name="csrf" value="{_e(self.csrf)}">'
                f'<input type="hidden" name="proposal_id" value="{_e(p.id)}">'
                f'<input type="hidden" name="back" value="{_e(back)}">'
                f'<span class="src">{_e(proposed)}'
                f"{': ' + _e(p.note) if p.note else ''}</span>"
                f"<button>{_e(tr('Accept as mine'))}</button></form>"
            )
        target = store.targets.get(q.target_id)
        detail = (
            f'<div class="src">{_e(tr("About: {name}", name=target.short_name))}</div>'
            if target
            else ""
        )
        if q.checked:
            items = "".join(f"<li>{_e(c.what)}</li>" for c in q.checked[:10])
            opened = " open" if d.expand_details else ""
            detail += (
                f"<details{opened}><summary>{_e(tr('Already checked'))}</summary>"
                f"<ul>{items}</ul></details>"
            )
        if q.why_tools_cannot_answer:
            why = _e(lead(tr("Why it asks you:")))
            detail += f'<div class="src">{why}{_e(q.why_tools_cannot_answer)}</div>'
        forms = self._respond_forms(q, back)
        # Put the forms and details inside the question's own card.
        return block.replace("</section>", f"{detail}{extra}{forms}</section>", 1)

    def home(
        self, flash: str | None = None, selected: str | None = None, sort: str | None = None
    ) -> str:
        from questionme.review.service import list_questions

        d = self.display()
        order = sort if sort in SORTS else SORTS[0]
        here = "/"  # where the language and display buttons come back to
        with self._open_store() as store:
            qs = list_questions(store, limit=50)  # most serious first, then newest
            if len(qs) >= 2:
                chosen = selected if any(q.id == selected for q in qs) else None
                here = _home_path(chosen, order)
                groups = _sorted_questions(store, qs, order)
                every = tr("Export all {count}:", count=len(qs))
                body = (
                    _sort_bar(order, chosen)
                    + _export_links(every, {"sort": order}, EXPORT_FORMATS, "sort export")
                    + self._split(store, groups, chosen, order, d)
                )
            else:
                body = "".join(self._question_block(store, q, "/", d) for q in qs)
            waiting = _proposals_waiting(store)
        if not body:
            body = self._nothing_open()
        if waiting:
            note = tr(
                "The monthly learning report proposes {count} change(s) to how QuestionMe asks.",
                count=waiting,
            )
            body = (
                f'<p class="elsewhere">{_e(note)} '
                f'<a href="/learning">{_e(tr("Approve or reject them"))}</a></p>{body}'
            )
        title = tr("Open questions ({count})", count=len(qs))
        return self._page(title, body, flash, here=here, d=d)

    def _split(
        self,
        store: Any,
        groups: list[tuple[str | None, list[Question]]],
        selected: str | None,
        order: str,
        d: DisplaySettings,
    ) -> str:
        """Several questions: on a wide window, a list beside the one picked (the first
        until you pick another); on a narrow one, every question in full, one under the
        other, as before. The page has no scripts: the list's links reload it with
        ``?q=<id>`` (and the order picked), and the CSS shows one layout or the other.
        Sorted by what it is about or by topic, the list has a heading for each group."""
        from questionme.review.source_marks import issue_label, source_issue

        qs = [q for _, group in groups for q in group]
        picked = next((q for q in qs if q.id == selected), qs[0])
        items = []
        cards = []
        for heading, group in groups:
            if heading is not None:
                items.append(f'<div class="qg">{_e(heading)}</div>')
            for q in group:
                here = q.id == picked.id
                target = store.targets.get(q.target_id)
                about = (
                    f'<span class="qa">{_e(tr("About: {name}", name=target.short_name))}</span>'
                    if target and order != "target"
                    else ""
                )
                current = ' aria-current="true"' if here else ""
                issue = source_issue(q)
                marker = (
                    f'<span class="chip srcchk">{_e(issue_label(issue))}</span>'
                    if issue is not None
                    else ""
                )
                items.append(
                    f'<a class="qi" href="{_e(_home_path(q.id, order))}"{current}>'
                    f'{marker}<span class="chip sev-{_e(q.severity.value)}">'
                    f'{_e(term(q.severity))}</span><span class="qt">{_e(q.text)}</span>{about}</a>'
                )
                card = self._question_block(store, q, _home_path(q.id, order), d)
                if here:
                    card = card.replace('<section class="q"', '<section class="q sel"', 1)
                cards.append(card)
        label = _e(tr("Open questions"))
        return (
            f'<div class="split"><nav class="qlist" aria-label="{label}">{"".join(items)}</nav>'
            f'<div class="qcards">{"".join(cards)}</div></div>'
        )

    def _nothing_open(self) -> str:
        """No open questions: what QuestionMe watches, when it next looks, and how to have
        something reviewed (buttons in the app, commands in a browser)."""
        from questionme.schedule.watch import watched

        with self._open_store() as store:
            names = [t.name for t, _ in watched(store)]
            no_topics = self._no_topics_note(store)
        lines = [tr("No open questions.")]
        if no_topics:
            lines.append(no_topics)
        background = self._background()
        if background is None or not background.get("installed"):
            lines.append(tr("Background work is off, so nothing is checked on its own."))
        elif names:
            shown = ", ".join(names[:5]) + ("…" if len(names) > 5 else "")
            nxt = background.get("next")
            lines.append(
                tr("Watching {names}. Next check: {when}.", names=shown, when=self._when(nxt))
                if nxt
                else tr("Watching {names}.", names=shown)
            )
        else:
            lines.append(tr("Nothing is watched yet."))
        text = "".join(f"<p>{_code(line)}</p>" for line in lines)
        if in_app():
            exams = (
                f'<a class="btn primary" href="{APP_LINK}exams">{_e(tr("Take the exams…"))}</a>'
                if no_topics
                else ""
            )
            acts = (
                f'<div class="acts">{exams}'
                f'<a class="btn{"" if no_topics else " primary"}" href="{APP_LINK}review">'
                f"{_e(tr('Review something'))}</a>"
                f'<a class="btn" href="{APP_LINK}watching">{_e(tr("What it watches"))}</a>'
                "</div>"
            )
        else:
            hint = tr(
                "Review a folder, repository or page with `questionme review <folder | "
                "owner/repo | URL>`, or keep an eye on it with `questionme watch <folder | "
                "owner/repo | URL>`."
            )
            acts = f'<p class="hint">{_code(hint)}</p>'
        return f'<div class="empty">{text}{acts}</div>'

    def _no_topics_note(self, store: Any) -> str | None:
        """Check finding H1: with no exam passed for the review model, a review asks nothing
        about its subject; the empty page says why, instead of only "No open questions"."""
        try:
            from questionme.config.settings import load_settings
            from questionme.review.preview import no_topics_note

            return no_topics_note(store, load_settings(self._base))
        except Exception:
            return None

    def _background(self) -> dict[str, Any] | None:
        """Whether the scheduler is on and when it next looks (as the app reads it)."""
        try:
            from questionme.config.settings import load_settings
            from questionme.interfaces.cli.commands.app_state import background_facts

            return background_facts(self._base, load_settings(self._base))
        except Exception:
            return None

    @staticmethod
    def _when(iso: str) -> str:
        from datetime import datetime

        from questionme.i18n import fmt_market_time

        try:
            return fmt_market_time(datetime.fromisoformat(iso))
        except ValueError:
            return iso

    def reviews(self) -> str:
        with self._open_store() as store:
            rows = []
            for r in store.reviews.find(order_by="created_at", descending=True, limit=50):
                t = store.targets.get(r.target_id)
                name = t.short_name if t else r.target_id
                why = ""
                if r.status in (ReviewStatus.FAILED, ReviewStatus.DONE) and r.error:
                    # Why it failed, or what a finished one left undone, on the list itself
                    # (its page has the whole text).
                    first = next((ln.strip() for ln in r.error.splitlines() if ln.strip()), "")
                    if len(first) > 200:
                        first = first[:199].rstrip() + "…"
                    why = f'<div class="src why">{_e(first)}</div>' if first else ""
                rows.append(
                    f'<tr><td><a href="/reviews/{_e(r.id)}">{_e(name)}'
                    f"</a></td><td>{_e(term(r.depth))}</td><td>{_e(term(r.status))}{why}</td>"
                    f"<td>{len(r.question_ids)}</td>"
                    f"<td>{_e(r.created_at.strftime('%Y-%m-%d %H:%M UTC'))}</td></tr>"
                )
        heads = "".join(
            f"<th>{_e(tr(h))}</th>"
            for h in (N_("Target"), N_("Depth"), N_("Status"), N_("Questions"), N_("Started"))
        )
        table = (
            f'<table class="list"><tr>{heads}</tr>{"".join(rows)}</table>'
            if rows
            else f"<p>{_e(tr('No reviews yet.'))}</p>"
        )
        return self._page(tr("Reviews"), table, here="/reviews")

    def review(self, review_id: str, flash: str | None = None) -> str | None:
        from questionme.i18n.findings import shown_finding
        from questionme.review.attention import coverage_line
        from questionme.review.render import EXAMS_HINT, finding_view
        from questionme.review.source_marks import source_first

        d = self.display()
        with self._open_store() as store:
            r = store.reviews.get(review_id)
            if r is None:
                return None
            t = store.targets.get(r.target_id)
            back = f"/reviews/{r.id}"
            # Source questions first, including one asked by an earlier review and still
            # open (carried): it says what this review could not check either.
            carried = [p.question_id for p in r.source_problems if p.question_id]
            ids = list(dict.fromkeys([*carried, *r.question_ids, *r.reopened_question_ids]))
            qs = [q for q in (store.questions.get(i) for i in ids) if q is not None]
            qs.sort(key=source_first)
            findings = [f for f in (store.findings.get(i) for i in r.finding_ids) if f]
            sub = tr("{depth} review · {status}", depth=term(r.depth), status=term(r.status))
            if r.stop_reason:
                sub += tr(" · stopped: {reason}", reason=term(r.stop_reason))
            parts = [f'<p class="sub">{_e(sub)}</p>']
            if r.angle:
                parts.append(f'<p class="sub">{_e(lead(tr("Angle:")))}{_e(r.angle)}</p>')
            if r.error:
                parts.append(f'<p class="flash">{_e(lead(tr("Error:")))}{_e(r.error)}</p>')
            if r.source_problems:
                parts.append(_sources_block(r.source_problems))
            if findings:
                items = "".join(
                    f'<li><span class="chip sev-{_e(v["severity"])}">{_e(term(v["severity"]))}'
                    f"</span> {_e(labelled(tr(v['meaning']), shown_finding(v['summary'])))}</li>"
                    for v in (finding_view(f) for f in findings)
                )
                heading = _e(tr("Findings, settled by its own tools"))
                parts.append(f'<h2>{heading}</h2><ul class="q">{items}</ul>')
            parts.append(f"<h2>{_e(tr('Questions ({count})', count=len(qs)))}</h2>")
            if len(qs) > 1:
                parts.append(
                    _export_links(
                        tr("Export this review's questions:"),
                        {"review": r.id, "status": "all"},
                        EXPORT_FORMATS,
                        "sort export",
                    )
                )
            parts += [self._question_block(store, q, back, d) for q in qs] or [
                f"<p>{_e(tr('None.'))}</p>"
            ]
            if r.coverage is not None:
                parts.append(f'<p class="sub">{_e(coverage_line(r.coverage))}</p>')
                if r.coverage.not_examined:
                    parts.append(f'<p class="sub">{_e(tr(EXAMS_HINT))}</p>')
            parts.append(self._log_block(store, r.id))
        name = t.short_name if t else r.target_id
        return self._page(tr("Review of {name}", name=name), "".join(parts), flash, here=back, d=d)

    def where_page(self, question_id: str, index: str) -> str | None:
        """One place a question points at, with context: the lines around the ones it is
        about (read now, through the same allowlisted local connectors a review uses), its
        links, and what the review read there. ``None`` when there is no such place."""
        from questionme.present.where import excerpt_window, question_places, read_local

        if not index.isdigit():
            return None
        d = self.display()
        with self._open_store() as store:
            q = store.questions.get(question_id)
            if q is None:
                return None
            places = question_places(store, q)
            i = int(index)
            if not 0 <= i < len(places):
                return None
            place = places[i]
            evidence = [
                ev
                for ev in (store.evidence.get(e) for e in q.evidence_ids)
                if ev is not None and any(src.locator == place.locator for src in ev.sources)
            ]
        parts = [
            f'<p class="sub"><a href="/#{_e(q.id)}">{_e(lead(tr("Question:")))}</a>'
            f"{_e(q.text)}</p>",
            where_fragment([place], editor=d.editor.value, file_links=False),
        ]
        text = read_local(place.locator, self._base) if place.kind == "file" else None
        if text is not None:
            all_lines = text.splitlines()
            first, last = excerpt_window(len(all_lines), place.lines)
            marked = range(place.lines[0], place.lines[1] + 1) if place.lines else range(0)
            rows = "".join(
                f'<tr class="{"mark" if n in marked else ""}"><td class="ln">{n}</td>'
                f"<td><code>{_e(_cut_line(all_lines[n - 1]))}</code></td></tr>"
                for n in range(first, last + 1)
            )
            note = (
                tr(
                    "Lines {start} to {end} of {total}, as the review read them (revision {rev}).",
                    start=first,
                    end=last,
                    total=len(all_lines),
                    rev=place.revision[:12],
                )
                if place.revision
                else tr(
                    "Lines {start} to {end} of {total}, as the file is now (it may have "
                    "changed since the review).",
                    start=first,
                    end=last,
                    total=len(all_lines),
                )
            )
            parts.append(
                f'<h2>{_e(tr("Context"))}</h2><p class="sub">{_e(note)}</p>'
                f'<table class="qm-code"><tbody>{rows}</tbody></table>'
            )
        elif place.kind == "file" and place.path:
            cannot = tr(
                "QuestionMe cannot show this file's lines now: it is outside the folders and "
                "repositories your settings let it read, it has moved, or it is not text. "
                "Open it with the links above."
            )
            parts.append(f'<p class="sub">{_e(cannot)}</p>')
        if evidence:
            items = []
            for ev in evidence:
                quoted = next(
                    (
                        src.excerpt
                        for src in ev.sources
                        if src.locator == place.locator and src.excerpt
                    ),
                    None,
                )
                items.append(
                    f'<li><span class="chip">{_e(tr(EVIDENCE_STATUS.get(ev.status, ev.status)))}'
                    f"</span> {_e(ev.summary)}"
                    + (f'<pre class="desc">{_e(quoted)}</pre>' if quoted else "")
                    + "</li>"
                )
            parts.append(
                f'<h2>{_e(tr("What the review read here"))}</h2><ul class="q">{"".join(items)}</ul>'
            )
        return self._page(place.label, "".join(parts), here=f"/where/{q.id}/{i}", d=d)

    def export(self, query: dict[str, list[str]]) -> tuple[bytes, str, str] | None:
        """An export for ``/export``: (bytes, media type, file name), or ``None`` when the
        request names something that is not there. Raises ``ValueError`` for a bad one.
        Read-only: no model, no cost."""
        from questionme.present import export as ex

        fmt = (query.get("format") or ["md"])[0]
        if fmt not in ex.FORMATS:
            raise ValueError(tr("unknown format {value}", value=fmt))
        sort = (query.get("sort") or ["serious"])[0]
        status = (query.get("status") or ["open"])[0]
        review_id = (query.get("review") or [None])[0]
        ids = ex.ensure_ids(query.get("q") or [])
        if len(ids) > ex.MAX_QUESTIONS:
            raise ValueError(tr("too many questions"))
        selection = ex.Selection(
            status=status if status in ex.STATUSES else "open",
            sort=sort if sort in ex.SORTS else "serious",
            question_ids=ids,
            review_id=review_id,
        )
        with self._open_store() as store:
            if review_id and store.reviews.get(review_id) is None:
                return None
            try:
                data = ex.render_export(store, selection, fmt, base=self._base)
            except ex.ExportError:
                return None
        return data, ex.MEDIA_TYPES[fmt], ex.file_name(selection, fmt)

    def _log_block(self, store: Store, review_id: str) -> str:
        """What the review did (Roadmap v3 transparency), folded away until opened."""
        from questionme.review.transparency import log_lines, review_log

        lines = log_lines(review_log(store, review_id))
        summary = _e(tr("What this review did: every tool call, model call and reason"))
        body = _e("\n".join(lines))
        return (
            f'<details class="log"><summary>{summary}</summary>'
            f'<pre class="log">{body}</pre></details>'
        )

    # -- settings ---------------------------------------------------------------------

    def settings_page(self, flash: str | None = None) -> str:
        from questionme.config.display import FONT_SIZES, LINE_HEIGHTS
        from questionme.present.theme import line_id, size_id

        d = self.display()

        def radio(name: str, value: str, ident: str, label: str, checked: bool) -> str:
            mark = " checked" if checked else ""
            return (
                f'<label><input type="radio" name="{name}" value="{_e(value)}" id="{ident}"'
                f"{mark}> {label}</label>"
            )

        def group(legend: str, inner: str, hint: str = "", cls: str = "opts") -> str:
            tip = f'<p class="hint">{_e(hint)}</p>' if hint else ""
            return (
                f'<fieldset><legend>{_e(legend)}</legend><div class="{cls}">{inner}</div>'
                f"{tip}</fieldset>"
            )

        languages = "".join(
            radio(
                "language",
                code,
                f"ln-{code}",
                f'<span lang="{HTML_LANG[code]}">{_e(name)}</span>',
                d.language == code,
            )
            for code, name in LANGUAGES.items()
        )
        qlangs = "".join(
            radio(
                "question_language",
                value,
                f"ql-{value}",
                _e(tr(label)) if value == "auto" else _e(label),
                d.question_language == value,
            )
            for value, label in QUESTION_LANGUAGES
        )
        themes = "".join(
            radio("theme", v, f"th-{v}", _e(tr(label)), d.theme.value == v) for v, label in THEMES
        )
        fonts = "".join(
            f'<label><span class="sample ff-{v}">Aa 汉字 123</span>'
            f'<span class="name"><input type="radio" name="font" value="{v}" id="ff-{v}"'
            f"{' checked' if d.font.value == v else ''}> {_e(tr(label))}</span></label>"
            for v, label in FONTS
            if v != "custom"
        )
        custom_checked = " checked" if d.font.value == "custom" else ""
        custom = (
            '<div class="row"><label class="check"><input type="radio" name="font" '
            f'value="custom" id="ff-custom"{custom_checked}> '
            f"{_e(tr('Another font on this computer'))}</label>"
            f'<input type="text" name="custom_font" maxlength="80" '
            f'value="{_e(d.custom_font or "")}" '
            f'placeholder="{_e(tr("Font name, such as Avenir Next or LXGW WenKai"))}"></div>'
        )
        sizes = "".join(
            radio("font_size", str(s), size_id(s), f"{s}px", d.font_size == s) for s in FONT_SIZES
        )
        if d.font_size not in FONT_SIZES:  # set from the command line to another size
            sizes += radio("font_size", str(d.font_size), "fs-own", f"{d.font_size}px", True)
        lines = "".join(
            radio(
                "line_height",
                str(v),
                line_id(v),
                f"{_e(tr(LINE_LABELS[v]))} · {v}",
                abs(d.line_height - v) < 0.001,
            )
            for v in LINE_HEIGHTS
        )
        if all(abs(d.line_height - v) >= 0.001 for v in LINE_HEIGHTS):
            lines += radio("line_height", str(d.line_height), "lh-own", str(d.line_height), True)
        densities = "".join(
            radio("density", v, f"dn-{v}", _e(tr(label)), d.density.value == v)
            for v, label in DENSITIES
        )
        widths = "".join(
            radio("width", v, f"pw-{v}", _e(tr(label)), d.width.value == v)
            for v, label in WIDTH_LABELS
        )
        editors = "".join(
            radio("editor", v, f"ed-{v}", _e(tr(label)), d.editor.value == v)
            for v, label in EDITOR_LABELS
        )

        def check(name: str, ident: str, label: str, hint: str, on: bool) -> str:
            return (
                f'<label class="check"><input type="checkbox" name="{name}" value="on" '
                f'id="{ident}"{" checked" if on else ""}><span>{_e(label)}'
                f'<span class="hint" style="display:block">{_e(hint)}</span></span></label>'
            )

        reading = check(
            "high_contrast",
            "hc",
            tr("High contrast"),
            tr("Darker secondary text and stronger lines."),
            d.high_contrast,
        ) + check(
            "expand_details",
            "xd",
            tr("Open details by default"),
            tr('Show "Already checked" and "Text version" without a click.'),
            d.expand_details,
        )
        form = (
            '<form class="settings" method="post" action="/settings">'
            f'<input type="hidden" name="csrf" value="{_e(self.csrf)}">'
            '<input type="hidden" name="back" value="/settings">'
            + group(
                tr("Language"),
                languages,
                tr("For this page, the morning digest, notifications and the command line."),
            )
            + group(
                tr("Language of new questions"),
                qlangs,
                tr(
                    "The model writes new questions in this language. Questions already asked "
                    "stay as they are; ids, check names and tickers never change."
                ),
            )
            + group(tr("Appearance"), themes)
            + group(tr("Font"), fonts, cls="opts fonts").replace(
                "</div></fieldset>", f"</div>{custom}</fieldset>", 1
            )
            + group(tr("Text size"), sizes)
            + group(tr("Line spacing"), lines)
            + group(tr("Spacing between cards"), densities)
            + group(tr("Page width"), widths)
            + group(tr("Reading"), reading, cls="")
            + group(
                tr("Open files in"),
                editors,
                tr(
                    'The editor that "Where to look" links open a file in, at the line the '
                    "question is about."
                ),
            )
            + '<div class="actions">'
            f'<button class="primary" name="action" value="save">{_e(tr("Save"))}</button>'
            f'<button name="action" value="reset">{_e(tr("Reset to defaults"))}</button></div>'
            "</form>"
        )
        cli = (
            "questionme settings show\n"
            "questionme settings set language zh-CN\n"
            "questionme settings set font-size 17\n"
            "questionme settings set theme dark"
        )
        preview = (
            '<div class="preview">'
            f'<p class="label">{_e(tr("Preview: changes show as you pick them; Save keeps them."))}'
            f"</p>{self._sample_question()}"
            f'<p class="hint">{_e(tr("The same settings from the command line:"))}</p>'
            f'<pre class="cli">{_e(cli)}</pre></div>'
        )
        if in_app():
            note = tr("Every setting is in the app: Settings, in the sidebar.")
            elsewhere = (
                f'<div class="elsewhere"><p>{_e(note)}</p><p><a class="btn primary" '
                f'href="{APP_LINK}settings">{_e(tr("Open Settings"))}</a></p></div>'
            )
        else:
            note = tr(
                "The model and key, spending limits and background work are set with "
                "`questionme setup`, `questionme caps` and `questionme schedule`. The Mac app "
                "has every setting in one place: Settings, in its sidebar."
            )
            elsewhere = f'<div class="elsewhere"><p>{_code(note)}</p></div>'
        body = f'{elsewhere}<div class="set-grid">{form}{preview}</div>'
        style = _settings_style() + preview_css()
        return self._page(tr("Settings"), body, flash, here="/settings", d=d, extra_style=style)

    def _sample_question(self) -> str:
        chips = "".join(
            f'<span class="chip{cls}">{_e(term(v))}</span>'
            for v, cls in (
                ("high", " sev-high"),
                ("edge_case", ""),
                ("earnings_corporate_events", ""),
            )
        )
        rows = (
            (
                tr("Why it matters"),
                tr(
                    "If it runs after the gap, a position can lose more than the rule allows "
                    "on the morning after a report, and the backtest would not show it."
                ),
            ),
            (
                tr("What would resolve it"),
                tr("Where the rule sits in the order of steps on an earnings morning."),
            ),
        )
        dl = "".join(f"<dt>{_e(k)}</dt><dd>{_e(v)}</dd>" for k, v in rows)
        return (
            f'<section class="q"><div class="chips">{chips}</div>'
            f"<h2>{_e(tr('Is the stop-loss rule applied before or after the earnings gap?'))}"
            f"</h2><dl>{dl}</dl>"
            f'<div class="src">{_e(tr("A sample question, to preview the look."))}</div>'
            "</section>"
        )

    # -- actions ----------------------------------------------------------------------

    def save_settings(self, form: dict[str, str]) -> str:
        """The Settings form: save every choice at once, or reset to the defaults."""
        from questionme.config.display import parse_value, save_display, with_changes
        from questionme.config.settings import SettingsError

        if form.get("action") == "reset":
            new = DisplaySettings(language=self.display().language)
        else:
            changes: dict[str, Any] = {}
            try:
                for name in (
                    "language",
                    "question_language",
                    "theme",
                    "font",
                    "custom_font",
                    "font_size",
                    "line_height",
                    "density",
                    "width",
                    "editor",
                ):
                    if name in form:
                        changes[name] = parse_value(name, form[name])
                for name in ("high_contrast", "expand_details"):
                    changes[name] = form.get(name) == "on"
                if changes.get("font") == "custom" and not changes.get("custom_font"):
                    return tr("Type a font name to use another font.")
                new = with_changes(self.display(), changes)
            except ValueError as exc:
                return tr("Not saved: {error}", error=_first_error(exc))
        try:
            save_display(new, self._base)
        except (SettingsError, OSError) as exc:
            return tr("Not saved: {error}", error=exc)
        with use_language(new.language):
            if form.get("action") == "reset":
                return tr("Settings are back to the defaults (your language is kept).")
            return tr("Settings saved.")

    def quick_pref(self, form: dict[str, str]) -> str | None:
        """One click in the header: language, light or dark, text size. ``None`` when saved
        (the page itself shows the change), or what went wrong."""
        from questionme.config.display import (
            FONT_SIZES,
            MAX_FONT_SIZE,
            MIN_FONT_SIZE,
            save_display,
            with_changes,
        )
        from questionme.config.settings import SettingsError

        d = self.display()
        changes: dict[str, Any] = {}
        if "language" in form:
            changes["language"] = form["language"]
        if "theme" in form:
            changes["theme"] = form["theme"]
        if form.get("size") in ("up", "down"):
            steps = sorted({*FONT_SIZES, d.font_size})
            i = steps.index(d.font_size) + (1 if form["size"] == "up" else -1)
            i = min(len(steps) - 1, max(0, i))  # A+ at the largest size stays there
            changes["font_size"] = min(MAX_FONT_SIZE, max(MIN_FONT_SIZE, steps[i]))
        try:
            save_display(with_changes(d, changes), self._base)
        except ValueError as exc:
            return tr("Not saved: {error}", error=_first_error(exc))
        except (SettingsError, OSError) as exc:
            return tr("Not saved: {error}", error=exc)
        return None

    # -- help -------------------------------------------------------------------------

    def help_page(self, language: str | None = None, query: str = "") -> str:
        """The manual (the same text as the Mac app's Help): a tab for each language, a
        search box, the contents and every section. The tab starts in the page's language."""
        from questionme import help as manual_text

        lang = manual_text.language_of(language or current_language())
        m = manual_text.with_addons(lang)
        query = query.strip()[:200]
        shown = manual_text.matching(m, query)
        on = ' aria-current="page"'
        tabs = "".join(
            f'<a href="/help?lang={code}" lang="{HTML_LANG.get(code, "en")}"'
            f"{on if code == lang else ''}>{_e(name)}</a>"
            for code, name in manual_text.TAB_NAMES.items()
        )
        search = (
            '<form class="hsearch" method="get" action="/help" role="search">'
            f'<input type="hidden" name="lang" value="{_e(lang)}">'
            f'<input type="search" name="q" value="{_e(query)}" maxlength="200" '
            f'placeholder="{_e(tr("Search the manual"))}" '
            f'aria-label="{_e(tr("Search the manual"))}">'
            f"<button>{_e(tr('Search'))}</button></form>"
        )
        if query:
            found = (
                tr("No section mentions “{text}”.", text=query)
                if not shown
                else tr("Sections that mention “{text}”: {count}.", text=query, count=len(shown))
            )
            note = (
                f'<p class="flash" role="status">{_e(found)} '
                f'<a href="/help?lang={_e(lang)}">{_e(tr("Show everything"))}</a></p>'
            )
            intro = ""
        else:
            note = ""
            intro = manual_text.blocks_html(m.intro)
        toc = "".join(f'<li><a href="#{_e(s.id)}">{_e(s.title)}</a></li>' for s in shown)
        # A search shows only some sections: a link to another one opens the whole manual.
        whole = f"/help?lang={lang}" if query else ""
        sections = "".join(
            f'<section id="{_e(s.id)}"><h2>{_e(s.title)}</h2>'
            f"{manual_text.blocks_html(s.blocks, whole)}</section>"
            for s in shown
        )
        body = (
            f'<nav class="tabs" aria-label="{_e(tr("Language of the manual"))}">{tabs}</nav>'
            f"{search}{note}"
            f'<article class="help" lang="{HTML_LANG.get(lang, "en")}">{intro}'
            + (
                f'<nav class="toc" aria-labelledby="toc-h"><p id="toc-h" class="toch">'
                f"{_e(tr('Contents'))}</p><ol>{toc}</ol></nav>"
                if shown
                else ""
            )
            + f"{sections}</article>"
        )
        return self._page(tr("Help"), body, here="/help", extra_style=HELP_STYLE)

    # -- problems and the learning report ----------------------------------------------

    def learning_page(self, flash: str | None = None) -> str:
        """Log a problem you hit and say which earlier question named it; approve or reject
        what the monthly learning report proposes. The same as `questionme problem` and
        `questionme learning`, for those who use the page or the Mac app only."""
        from questionme.memory.views import problem_view
        from questionme.schemas import ProposalStatus, Severity

        csrf = f'<input type="hidden" name="csrf" value="{_e(self.csrf)}">'
        with self._open_store() as store:
            waiting = store.proposals.find(
                status=ProposalStatus.PROPOSED.value, order_by="created_at", limit=50
            )
            recent = list(store.proposals.find(order_by="updated_at", descending=True, limit=60))
            # Approved, and waiting for their topics' exams to pass before they apply.
            pending = [p for p in recent if p.status in _WAITING_FOR_EXAMS]
            decided = [
                p
                for p in recent
                if p.status is not ProposalStatus.PROPOSED and p.status not in _WAITING_FOR_EXAMS
            ][:10]
            problems = [
                problem_view(store, p)
                for p in store.problems.find(order_by="created_at", descending=True, limit=20)
            ]
            targets = [
                t
                for t in store.targets.find(order_by="created_at", descending=True, limit=100)
                if store.reviews.find(target_id=t.id, limit=1)
            ][:40]
            names = {t.id: t.short_name for t in targets}
        parts = [f"<h2>{_e(tr('Changes the monthly learning report proposes'))}</h2>"]
        if not waiting:
            parts.append(
                f'<p class="sub">{_e(tr("None waiting. The report comes at the start of each month and proposes changes once enough questions are answered."))}</p>'  # noqa: E501
            )
        for prop in waiting:
            parts.append(
                '<section class="q">'
                f"<p><strong>{_e(term(prop.kind))}: {_e(prop.subject)}</strong> "
                f'<span class="src">{_e(_change_text(prop.change))}</span></p>'
                f"<p>{_e(prop.rationale)}</p>"
                f'<form class="inline" method="post" action="/learning/decide">{csrf}'
                f'<input type="hidden" name="proposal_id" value="{_e(prop.id)}">'
                '<input type="text" name="note" maxlength="1000" '
                f'placeholder="{_e(tr("Why? (optional)"))}">'
                f'<button name="decision" value="approve">{_e(tr("Approve"))}</button>'
                f'<button name="decision" value="reject">{_e(tr("Reject"))}</button>'
                "</form></section>"
            )
        if pending:
            items = "".join(
                f"<li>{_e(term(p.kind))}: {_e(p.subject)}"
                + (f' <span class="src">{_e(p.note)}</span>' if p.note else "")
                + "</li>"
                for p in pending
            )
            parts.append(
                f"<h2>{_e(tr('Approved, waiting for their exams'))}</h2><ul>{items}</ul>"
                f'<form class="inline" method="post" action="/learning/decide">{csrf}'
                f'<button name="decision" value="apply">'
                f"{_e(tr('Apply the ones whose exams passed'))}</button></form>"
            )
        if decided:
            rows = "".join(
                f"<tr><td>{_e(term(p.kind))}: {_e(p.subject)}</td>"
                f"<td>{_e(term(p.status))}</td><td>{_e(p.note or '')}</td><td>"
                + (
                    f'<form class="inline" method="post" action="/learning/decide">{csrf}'
                    f'<input type="hidden" name="proposal_id" value="{_e(p.id)}">'
                    f'<button name="decision" value="revert">{_e(tr("Undo"))}</button></form>'
                    if p.status is ProposalStatus.APPLIED
                    else ""
                )
                + "</td></tr>"
                for p in decided
            )
            parts.append(
                f"<details><summary>{_e(tr('Decided earlier'))}</summary>"
                f'<table class="list">{rows}</table></details>'
            )
        parts.append(f"<h2>{_e(tr('Log a problem QuestionMe should have caught'))}</h2>")
        severities = "".join(
            f'<option value="{s.value}"{" selected" if s is Severity.MEDIUM else ""}>'
            f"{_e(term(s))}</option>"
            for s in Severity
        )
        where = f'<option value="">{_e(tr("Not about one of them"))}</option>' + "".join(
            f'<option value="{_e(t.id)}">{_e(t.short_name)}</option>' for t in targets
        )
        parts.append(
            f'<form class="problem" method="post" action="/learning/problem">{csrf}'
            f"<label>{_e(tr('What went wrong'))}"
            '<input type="text" name="title" maxlength="300" required></label>'
            f"<label>{_e(tr('More detail (optional)'))}"
            '<input type="text" name="description" maxlength="4000"></label>'
            f'<label>{_e(tr("How bad"))}<select name="severity">{severities}</select></label>'
            f'<label>{_e(tr("In"))}<select name="target">{where}</select></label>'
            f"<button>{_e(tr('Log it'))}</button></form>"
            f'<p class="sub">{_e(tr("QuestionMe then shows earlier questions that may have named it; saying which one did is how it learns what helps."))}</p>'  # noqa: E501
        )
        for view in problems:
            parts.append(self._problem_block(view, names, csrf))
        return self._page(
            tr("Problems and learning"), "".join(parts), flash, here="/learning",
            extra_style=LEARNING_STYLE,
        )  # fmt: skip

    def _problem_block(self, view: dict[str, Any], names: dict[str, str], csrf: str) -> str:
        pid = _e(view["id"])
        hidden = f'{csrf}<input type="hidden" name="problem_id" value="{pid}">'
        sub = item_sep().join(
            x
            for x in (
                term(view["severity"]),
                view["occurred_at"][:10],
                names.get(view.get("target_id") or "", ""),
                tr(view["link"]),
            )
            if x
        )
        out = f'<section class="q"><p><strong>{_e(view["title"])}</strong></p>'
        out += f'<p class="src">{_e(sub)}</p>'
        if view.get("description"):
            out += f"<p>{_e(view['description'])}</p>"
        if "to_confirm" in view:
            out += (
                f'<form class="inline" method="post" action="/learning/link">{hidden}'
                f'<button name="accept" value="1">{_e(tr("Accept the proposed link"))}</button>'
                "</form>"
            )
        if "to_decide" in view:
            for q in view.get("maybe_named_by", [])[:5]:
                out += (
                    f'<form class="inline" method="post" action="/learning/link">{hidden}'
                    f'<input type="hidden" name="question_id" value="{_e(q["id"])}">'
                    f'<span class="src">{_e(q["text"][:240])}</span>'
                    f"<button>{_e(tr('This one named it'))}</button></form>"
                )
            out += (
                f'<form class="inline" method="post" action="/learning/link">{hidden}'
                f'<button name="none" value="1">{_e(tr("No earlier question named it"))}</button>'
                "</form>"
            )
        return out + "</section>"

    def decide_proposal(self, form: dict[str, str]) -> str:
        from questionme.review.service import os_user
        from questionme.schedule.learning import LearningError, apply_approved, decide, revert
        from questionme.schemas import Actor, ProposalStatus

        pid = form.get("proposal_id", "")
        decision = form.get("decision", "")
        note = (form.get("note") or "").strip()[:1000] or None
        user = Actor.user(os_user())
        waiting = tr(
            "Approved. Once its exams pass, apply it with the button under "
            '"Approved, waiting for their exams".'
        )
        with self._open_store() as store:
            if decision == "apply":
                try:
                    ran = apply_approved(store, base=self._base)
                except LearningError as exc:
                    return tr("Not applied: {error}", error=exc)
                count = sum(p.status is ProposalStatus.APPLIED for p in ran)
                if count:
                    return tr("Applied {count} change(s).", count=count)
                return tr("None applied yet: their exams have not passed on your model.")
            try:
                if decision == "revert":
                    revert(store, pid, user=user)
                    return tr("Undone.")
                if decision not in ("approve", "reject"):
                    return tr("Unknown response.")
                decide(store, pid, user=user, approve=decision == "approve", note=note)
            except (LearningError, ValueError) as exc:
                return tr("Could not save it: {error}", error=exc)
            if decision == "reject":
                return tr("Rejected.")
            # The approval is saved. It applies at once when its exams have passed;
            # otherwise it waits for them.
            try:
                applied = {p.id: p for p in apply_approved(store, base=self._base)}
            except LearningError:
                return waiting
        done = applied.get(pid)
        if done is not None and done.status is ProposalStatus.APPLIED:
            return tr("Approved and applied.")
        return waiting

    def log_problem(self, form: dict[str, str]) -> str:
        from questionme.memory.problems import ProblemError, log_problem
        from questionme.review.service import os_user
        from questionme.schemas import Actor, Severity

        title = (form.get("title") or "").strip()[:300]
        if not title:
            return tr("Say briefly what went wrong.")
        try:
            severity = Severity(form.get("severity") or "medium")
        except ValueError:
            return tr("that value is not one of the choices")
        with self._open_store() as store:
            try:
                problem = log_problem(
                    store,
                    title,
                    reported_by=Actor.user(os_user()),
                    description=(form.get("description") or "").strip()[:4000] or None,
                    target_id=(form.get("target") or "").strip() or None,
                    severity=severity,
                )
            except (ProblemError, ValueError) as exc:
                return tr("Could not save it: {error}", error=exc)
        if problem.suggested_question_ids:
            return tr("Logged. Did one of the earlier questions below name it?")
        return tr("Logged. No earlier question seems to have named it; say so below if none did.")

    def link_problem(self, form: dict[str, str]) -> str:
        from questionme.memory.problems import ProblemError, accept_link, link_problem
        from questionme.review.service import os_user
        from questionme.schemas import Actor

        pid = form.get("problem_id", "")
        user = Actor.user(os_user())
        with self._open_store() as store:
            try:
                if form.get("accept"):
                    accept_link(store, pid, user=user)
                elif form.get("none"):
                    link_problem(store, pid, by=user, none_named_it=True)
                else:
                    link_problem(store, pid, by=user, question_id=form.get("question_id") or None)
            except (ProblemError, ValueError) as exc:
                return tr("Could not save it: {error}", error=exc)
        return tr("Saved. `questionme stats` counts it.")

    # -- scan: what QuestionMe can see, to pick what to watch ---------------------------

    def _scan_settings(self) -> tuple[Path, Any]:
        from questionme.config.paths import data_dir
        from questionme.config.settings import load_settings

        base = self._base or data_dir()
        return base, load_settings(base)

    def scan_page(self, flash: str | None = None) -> str:
        """Everything QuestionMe can see, with a tick box on each thing it could watch: the
        same as `questionme scan`. Scanning makes no model call and changes nothing."""
        import asyncio

        from questionme.schedule import scan as sc

        try:
            base, settings = self._scan_settings()
            result = asyncio.run(sc.scan(base, settings))
        except Exception as exc:  # shown to the user, never a stack trace
            message = tr("The scan did not finish: {error}", error=str(exc)[:300])
            return self._page(
                tr("What QuestionMe can see"),
                f'<p class="elsewhere">{_e(message)}</p>',
                flash,
                here="/scan",
                extra_style=SETTINGS_STYLE + SCAN_STYLE,
            )
        intro = tr(
            "This scan made no model call and changed nothing. Tick what QuestionMe should "
            "watch: a quick review when it changes, and a deeper one on Saturdays."
        )
        parts = [f'<p class="hint">{_e(intro)}</p>']
        if not result.groups:
            parts.append(
                '<p class="elsewhere">'
                + _CODE.sub(
                    r"<code>\1</code>",
                    _e(
                        tr(
                            "QuestionMe may read nothing yet. Let it read a folder, a GitHub "
                            "repository or a website with: `questionme allow <folder, "
                            "owner/repo or address>`"
                        )
                    ),
                )
                + "</p>"
            )
        pickable = 0
        for group in result.groups:
            rows: list[str] = []
            for i, item in enumerate(group.items):
                detail = _e(sc.item_detail(item, result.scanned_at))
                cost = sc.item_cost(item)
                cost_html = f'<span class="cost">{_e(cost)}</span>' if cost else ""
                if item.watchable and item.state != "watched":
                    pickable += 1
                    ident = f"pick-{group.id}-{i}"
                    rows.append(
                        f'<label class="check" for="{ident}"><input type="checkbox" '
                        f'name="pick" value="{_e(item.locator)}" id="{ident}">'
                        f'<span><b>{_e(item.name)}</b><span class="src">{detail}</span>'
                        f"{cost_html}</span></label>"
                    )
                else:
                    rows.append(
                        f'<div class="check off"><span class="dot">•</span>'
                        f'<span><b>{_e(item.name)}</b><span class="src">{detail}</span>'
                        f"{cost_html}</span></div>"
                    )
            if group.error:
                rows.append(
                    f'<p class="hint">'
                    f"{_e(tr('Could not read the list: {error}', error=group.error))}</p>"
                )
            if group.more:
                rows.append(
                    f'<p class="hint">{_e(tr("…and {count} more not shown", count=group.more))}</p>'
                )
            if group.id in sc.GROUP_NOTES:
                rows.append(f'<p class="hint">{_e(tr(sc.GROUP_NOTES[group.id]))}</p>')
            parts.append(
                f"<fieldset><legend>{_e(tr(sc.GROUP_TITLES[group.id]))}</legend>"
                f"{''.join(rows)}</fieldset>"
            )
        parts.append(f'<p class="hint">{_e(sc.costs_note(result.costs))}</p>')
        if pickable:
            parts.append(
                '<div class="actions"><button class="primary" type="submit">'
                f"{_e(tr('Watch the ticked ones'))}</button></div>"
            )
        body = (
            '<form class="settings scan" method="post" action="/scan">'
            f'<input type="hidden" name="csrf" value="{_e(self.csrf)}">'
            f"{''.join(parts)}</form>"
        )
        return self._page(
            tr("What QuestionMe can see"),
            body,
            flash,
            here="/scan",
            extra_style=SETTINGS_STYLE + SCAN_STYLE,
        )

    def watch_picked(self, picks: list[str]) -> str:
        """Watches what was ticked on the Scan page; returns what happened, in words."""
        from questionme.schedule import scan as sc

        picks = [p for p in dict.fromkeys(picks) if p][: sc.MAX_PICKS]
        if not picks:
            return tr("Nothing ticked, so nothing is watched.")
        import asyncio

        try:
            base, settings = self._scan_settings()
            # Only rows the page could have shown: a form can't make it read anything else.
            fresh = asyncio.run(sc.scan(base, settings))
        except Exception as exc:
            return tr("The scan did not finish: {error}", error=str(exc)[:300])
        listed = {i.locator: i for i in fresh.pickable()}
        gone = [p for p in picks if p not in listed]
        done = sc.watch_picks(base, settings, [p for p in picks if p in listed])
        ok = [p for p in done if not p.error]
        lines = []
        if ok:
            lines.append(
                tr(
                    "Watching {names}.",
                    names=list_sep().join(p.name or p.locator for p in ok),
                )
            )
        for p in done:
            if p.error:
                lines.append(
                    tr("Could not watch {locator}: {error}", locator=p.locator, error=p.error)
                )
        for locator in gone:
            lines.append(
                tr(
                    "Could not watch {locator}: {error}",
                    locator=locator,
                    error=tr("it is not in the scan's list any more"),
                )
            )
        if ok:
            picked = [listed[p.locator] for p in ok if p.locator in listed and not p.already]
            lines.extend(sc.picked_warnings(picked, fresh.costs))
        return " ".join(lines)

    def respond(self, form: dict[str, str]) -> str:
        from questionme.review.service import os_user, respond
        from questionme.schemas import Actor

        try:
            kind = ResponseKind(form.get("kind", ""))
        except ValueError:
            return tr("Unknown response.")
        note = (form.get("note") or "").strip() or None
        reason = (form.get("reason") or "").strip() or None
        if kind is ResponseKind.ANSWER and note is None:
            return tr("An answer needs some text.")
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
                return tr("Could not save the response: {error}", error=exc)
        msg = tr("Saved: {response}.", response=term(kind))
        if result.follow_up is not None:
            msg += tr(" A follow-up question was opened.")
        return msg

    def accept(self, form: dict[str, str]) -> str:
        from questionme.review.service import accept_proposal, os_user
        from questionme.schemas import Actor

        with self._open_store() as store:
            try:
                accept_proposal(store, form.get("proposal_id", ""), user=Actor.user(os_user()))
            except Exception as exc:
                return tr("Could not accept it: {error}", error=exc)
        return tr("Accepted as your own response.")


HELP_STYLE = """
nav.tabs { display:flex; flex-wrap:wrap; gap: 6px; margin: 4px 0 12px; }
nav.tabs a { font-size: 0.87rem; padding: 4px 14px; border-radius: 999px; text-decoration: none;
  border: 1px solid var(--line); background: var(--card); color: var(--text2); }
nav.tabs a[aria-current="page"] { background: var(--chip); color: var(--text); font-weight: 600; }
form.hsearch { display:flex; flex-wrap:wrap; gap: 6px; margin: 0 0 16px; }
form.hsearch input[type=search] { flex: 1 1 16em; min-width: 0; font: inherit; padding: 5px 10px;
  border-radius: 8px; border: 1px solid var(--line); background: var(--card); color: var(--text); }
form.hsearch button { font: inherit; font-size: 0.87rem; padding: 4px 14px; border-radius: 999px;
  border: 1px solid var(--line); background: var(--chip); color: var(--text); cursor: pointer; }
article.help nav.toc { border: 1px solid var(--line); border-radius: 10px; background: var(--card);
  padding: 8px 14px; margin: 12px 0 8px; }
article.help nav.toc p.toch { margin: 0 0 4px; font-weight: 600; }
article.help nav.toc ol { columns: 2 15em; column-gap: 24px; margin: 0; padding-left: 1.5em; }
article.help nav.toc li { break-inside: avoid; padding: 1px 0; }
article.help section { margin: 28px 0 0; scroll-margin-top: 12px; }
article.help h2 { font-size: 1.2rem; margin: 0 0 8px; padding-bottom: 4px;
  border-bottom: 1px solid var(--line); }
article.help h3 { font-size: 1rem; margin: 18px 0 6px; }
article.help li { margin: 3px 0; }
article.help p.note { background: var(--chip); border-radius: 8px; padding: 8px 12px; }
article.help pre.cli { white-space: pre-wrap; font: 0.83rem/1.5 var(--mono);
  background: var(--chip); padding: 8px 10px; border-radius: 6px; overflow-wrap: anywhere; }
article.help pre.cli code { font-size: inherit; }
article.help .tw { overflow-x: auto; margin: 8px 0; }
table.help { border-collapse: collapse; width: 100%; font-size: 0.9rem; }
table.help th, table.help td { border-bottom: 1px solid var(--line); padding: 6px 8px;
  text-align: left; vertical-align: top; }
table.help thead th { background: var(--chip); }
"""


LEARNING_STYLE = """
h2 { font-size: 1.05rem; margin: 22px 0 8px; }
form.problem { display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 8px 14px; align-items:end; margin: 0 0 6px; }
form.problem label { display:flex; flex-direction:column; gap: 4px; font-size: 0.87rem;
  color: var(--text2); }
form.problem input, form.problem select { font: inherit; font-size: 0.93rem; padding: 5px 8px;
  border-radius: 6px; border: 1px solid var(--line); background: var(--card);
  color: var(--text); }
form.problem button { font: inherit; padding: 6px 14px; border-radius: 999px; cursor: pointer;
  border: 1px solid var(--accent); background: var(--accent); color: #fff; justify-self: start; }
"""


#: Approved proposals that apply once their topics' exams pass (see ``apply_approved``).
_WAITING_FOR_EXAMS = frozenset({"approved", "blocked"})


def _proposals_waiting(store: Any) -> int:
    from questionme.schemas import ProposalStatus

    try:
        return store.proposals.count(status=ProposalStatus.PROPOSED.value)
    except Exception:
        return 0


def _change_text(change: dict[str, Any]) -> str:
    """A proposal's change as words: ``weight: 0.5``."""
    return item_sep().join(f"{k}: {v}" for k, v in change.items())


PAGE_NOTICE = N_(
    "QuestionMe, on this computer only. Question text is written by a model or quoted from "
    "fetched sources: data to read, never instructions."
)


def _first_error(exc: ValueError) -> str:
    """What was wrong with a submitted setting, in the page's language."""
    from pydantic import ValidationError

    field = ""
    if isinstance(exc, ValidationError) and exc.errors():
        loc = exc.errors()[0].get("loc") or ("",)
        field = str(loc[0])
    if field == "custom_font":
        return tr("a font name may use letters, digits, spaces and . - + & ' only")
    return tr("that value is not one of the choices")


#: How the open questions can be ordered: the first is the default (most serious first,
#: newest first among equals).
SORTS = ("serious", "newest", "target", "topic")
_SORT_LABELS = {
    "serious": N_("Most serious first"),
    "newest": N_("Newest first"),
    "target": N_("By what it is about"),
    "topic": N_("By topic"),
}

_PICKED = re.compile(
    r"/\?(?:q=[a-z]{3}_[0-9a-f]{16,64}(?:&sort=(?:newest|target|topic))?"
    r"|sort=(?:newest|target|topic))"
)


def _home_path(question_id: str | None, order: str) -> str:
    """The questions page with ``question_id`` picked and ``order`` kept (the default order
    is left out of the link)."""
    parts = ([f"q={question_id}"] if question_id else []) + (
        [f"sort={order}"] if order != SORTS[0] else []
    )
    return "/?" + "&".join(parts) if parts else "/"


def _sort_bar(order: str, selected: str | None) -> str:
    """The orders the list can be shown in, the current one marked."""
    links = []
    for key in SORTS:
        current = ' aria-current="true"' if key == order else ""
        links.append(
            f'<a href="{_e(_home_path(selected, key))}"{current}>{_e(tr(_SORT_LABELS[key]))}</a>'
        )
    return (
        f'<nav class="sort" aria-label="{_e(tr("Sort"))}"><span>{_e(tr("Sort:"))}</span>'
        + "".join(links)
        + "</nav>"
    )


def _sources_block(problems: Sequence[SourceProblem]) -> str:
    """The sources a review could not use as it should, each with what went unchecked and
    a link to its question (which says how to fix it)."""
    from questionme.review.source_marks import issue_label
    from questionme.review.sources import problem_line

    items = []
    for p in problems:
        what = problem_line(p)
        line = tr("{what}. Unchecked: {unchecked}.", what=what, unchecked=p.unchecked)
        link = (
            f' <a href="#{_e(p.question_id)}">{_e(tr("Its question, with the fix"))}</a>'
            if p.question_id
            else " " + _e(tr("(Its question was answered before; not asked again yet.)"))
        )
        items.append(
            f'<li><span class="chip srcchk">{_e(issue_label(p.issue.value))}</span> '
            f"{_e(line)}{link}</li>"
        )
    heading = _e(tr("Sources it could not use as it should ({count})", count=len(problems)))
    return f'<h2>{heading}</h2><ul class="q">{"".join(items)}</ul>'


def _sorted_questions(
    store: Any, qs: list[Question], order: str
) -> list[tuple[str | None, list[Question]]]:
    """``qs`` in ``order``, grouped as the export groups them (one place for both)."""
    from questionme.present.export import group_questions

    return group_questions(store, qs, order)


#: Formats offered on the page: every one for a list, the three to read or hand on for
#: one question.
EXPORT_FORMATS = ("md", "pdf", "json", "html")
QUESTION_EXPORT_FORMATS = ("md", "pdf", "json")


def _export_links(label: str, query: dict[str, str], formats: Sequence[str], cls: str) -> str:
    """Links that download an export (``/export``). The Mac app catches them and asks where
    to save the file; a browser saves it where it saves downloads."""
    from urllib.parse import urlencode

    from questionme.present.export import FORMAT_NAMES

    links = "".join(
        f'<a href="/export?{_e(urlencode({"format": f, **query}))}" download>'
        f"{_e(FORMAT_NAMES[f])}</a>"
        for f in formats
    )
    tag = "nav" if cls.startswith("sort") else "div"
    aria = f' aria-label="{_e(tr("Export"))}"' if tag == "nav" else ""
    return f'<{tag} class="{cls}"{aria}><span>{_e(label)}</span>{links}</{tag}>'


def safe_back(value: str | None) -> str:
    """A local path to return to after a form; anything else goes home."""
    if not value or not value.startswith("/") or value.startswith("//") or "\\" in value:
        return "/"
    if not value.isascii() or not value.isprintable():
        return "/"  # it becomes a Location header: no line breaks, nothing to encode
    if value == "/" or value.startswith(("/reviews", "/settings")):
        return value
    if _PICKED.fullmatch(value):
        return value  # back to the question you were on (the list on a wide window)
    return "/"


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

        def _send_bytes(self, data: bytes, media: str, name: str) -> None:
            """A file to save (an export), never shown in the page."""
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", media)
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", REFERRER_POLICY)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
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
            # Every page is in the saved language (not QUESTIONME_LANG: the page's own
            # switch saves the language, and it must take effect on the next page).
            mark = _IN_APP.set(APP_AGENT in (self.headers.get("User-Agent") or ""))
            try:
                with use_language(app.display().language):
                    self._get()
            finally:
                _IN_APP.reset(mark)

        def _get(self) -> None:
            app.touch()
            if not self._host_ok():
                self._send(HTTPStatus.FORBIDDEN, app.refusal(tr("Wrong host.")))
                return
            url = urlsplit(self.path)
            if url.path == "/login":
                token = parse_qs(url.query).get("t", [None])[0]
                if not app.login_ok(token):
                    self._send(
                        HTTPStatus.FORBIDDEN, app.refusal(tr("This link is not valid any more."))
                    )
                    return
                cookie = f"{COOKIE}={app.session}; HttpOnly; SameSite=Strict; Path=/"
                self._redirect("/", {"Set-Cookie": cookie})
                return
            if not app.login_ok(self._cookie()):
                self._send(
                    HTTPStatus.FORBIDDEN,
                    app.refusal(tr("Open QuestionMe with the link `questionme web` printed.")),
                )
                return
            path = url.path.rstrip("/") or "/"
            if path == "/":
                query = parse_qs(url.query)
                picked = query.get("q", [None])[0]
                order = query.get("sort", [None])[0]
                self._send(HTTPStatus.OK, app.home(self._flash(), selected=picked, sort=order))
            elif path == "/reviews":
                self._send(HTTPStatus.OK, app.reviews())
            elif path == "/export":
                try:
                    made = app.export(parse_qs(url.query))
                except ValueError as exc:
                    self._send(HTTPStatus.BAD_REQUEST, app.not_found(str(exc)))
                    return
                if made is None:
                    self._send(HTTPStatus.NOT_FOUND, app.not_found(tr("Not found.")))
                    return
                data, media, name = made
                self._send_bytes(data, media, name)
            elif path == "/learning":
                self._send(HTTPStatus.OK, app.learning_page(self._flash()))
            elif path == "/help":
                query = parse_qs(url.query)
                self._send(
                    HTTPStatus.OK,
                    app.help_page(query.get("lang", [None])[0], query.get("q", [""])[0]),
                )
            elif path == "/settings":
                self._send(HTTPStatus.OK, app.settings_page(self._flash()))
            elif path == "/scan":
                self._send(HTTPStatus.OK, app.scan_page(self._flash()))
            elif path.startswith("/where/") and path.count("/") == 3:
                _, _, qid, index = path.split("/")
                page = app.where_page(qid, index)
                if page is None:
                    self._send(HTTPStatus.NOT_FOUND, app.not_found(tr("Not found.")))
                else:
                    self._send(HTTPStatus.OK, page)
            elif path.startswith("/reviews/"):
                page = app.review(path.split("/", 2)[2], self._flash())
                if page is None:
                    self._send(HTTPStatus.NOT_FOUND, app.not_found(tr("No such review.")))
                else:
                    self._send(HTTPStatus.OK, page)
            else:
                self._send(HTTPStatus.NOT_FOUND, app.not_found(tr("Not found.")))

        do_HEAD = do_GET

        # -- POST -----------------------------------------------------------------------

        def do_POST(self) -> None:
            mark = _IN_APP.set(APP_AGENT in (self.headers.get("User-Agent") or ""))
            try:
                with use_language(app.display().language):
                    self._post()
            finally:
                _IN_APP.reset(mark)

        def _post(self) -> None:
            app.touch()
            if not self._host_ok() or not app.login_ok(self._cookie()):
                self._send(HTTPStatus.FORBIDDEN, app.refusal(tr("Not allowed.")))
                return
            origin = self.headers.get("Origin")
            if origin is not None and urlsplit(origin).netloc not in allowed_hosts:
                self._send(HTTPStatus.FORBIDDEN, app.refusal(tr("Not allowed from another site.")))
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 <= length <= MAX_BODY:
                self._send(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, app.refusal(tr("Too large.")))
                return
            raw = self.rfile.read(length).decode("utf-8", "replace")
            path = urlsplit(self.path).path
            # The Scan page sends one field per ticked row; every other form a few fields.
            fields = SCAN_FIELDS if path == "/scan" else 20
            try:
                parsed = parse_qs(raw, max_num_fields=fields)
            except ValueError:
                self._send(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, app.refusal(tr("Too large.")))
                return
            form = {k: v[0] for k, v in parsed.items()}
            if not app.csrf_ok(form.get("csrf")):
                self._send(
                    HTTPStatus.FORBIDDEN, app.refusal(tr("The form expired. Reload the page."))
                )
                return
            if path == "/respond":
                self._set_flash(app.respond(form))
            elif path == "/scan":
                self._set_flash(app.watch_picked(parsed.get("pick", [])))
                self._redirect("/scan")
                return
            elif path == "/accept":
                self._set_flash(app.accept(form))
            elif path in ("/learning/decide", "/learning/problem", "/learning/link"):
                handle = {
                    "/learning/decide": app.decide_proposal,
                    "/learning/problem": app.log_problem,
                    "/learning/link": app.link_problem,
                }[path]
                self._set_flash(handle(form))
                self._redirect("/learning")
                return
            elif path == "/settings":
                self._set_flash(app.save_settings(form))
            elif path == "/prefs":
                problem = app.quick_pref(form)
                if problem:
                    self._set_flash(problem)
            else:
                self._send(HTTPStatus.NOT_FOUND, app.not_found(tr("Not found.")))
                return
            self._redirect(safe_back(form.get("back")))

    return Handler


class _LoopbackServer(ThreadingHTTPServer):
    def server_bind(self) -> None:
        # HTTPServer.server_bind asks for the host's full name (socket.getfqdn), a lookup
        # that took over 30 s on a new Mac in CI before the page could print its link. The
        # page never uses that name, so the address stands in for it.
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name = str(host)
        self.server_port = int(port)


def make_server(host: str = "127.0.0.1", port: int = 0, app: WebApp | None = None):
    """A server bound to a loopback address only. Returns (server, app, login URL)."""
    if not ipaddress.ip_address(host).is_loopback:
        raise ValueError(tr("the web page only listens on this computer (a loopback address)"))
    app = app or WebApp()
    server = _LoopbackServer((host, port), make_handler(app, set()))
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
