"""Standalone HTML for questions and reviews: for the digest, notifications and the web page.

Everything is escaped. Pictures are embedded as ``data:`` images (an SVG inside ``<img>``
cannot run scripts), the page loads nothing from the network, and a Content Security
Policy forbids scripts. Text from fetched sources is shown as quoted data.
"""

from __future__ import annotations

import base64
import html
from collections.abc import Sequence

from questionme.present import render
from questionme.schemas import Question, Review
from questionme.store import Store

CSP = "default-src 'none'; img-src data:; style-src 'unsafe-inline'"

STYLE = """
:root { color-scheme: light; --bg:#f7f7f5; --card:#ffffff; --text:#191919; --text2:#666666;
  --line:#e6e6e6; --mark:#ec4647; --markbg:#fbebeb; --chip:#f0efec; --add:#e5f4e4; --del:#fbebeb; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { color-scheme: dark;
  --bg:#141414; --card:#1f1f1f; --text:#efefef; --text2:#9c9c9c; --line:#333333;
  --mark:#eb6263; --markbg:#3a2222; --chip:#2a2a2a; --add:#1f3322; --del:#3a2222; } }
:root[data-theme="dark"] { color-scheme: dark; --bg:#141414; --card:#1f1f1f; --text:#efefef;
  --text2:#9c9c9c; --line:#333333; --mark:#eb6263; --markbg:#3a2222; --chip:#2a2a2a;
  --add:#1f3322; --del:#3a2222; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--text);
  font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
main { max-width: 920px; margin: 0 auto; padding: 24px 16px 48px; }
h1 { font-size: 20px; margin: 0 0 4px; } .sub { color: var(--text2); margin: 0 0 20px; }
.q { background: var(--card); border: 1px solid var(--line); border-radius: 10px;
  padding: 16px; margin: 0 0 16px; }
.q h2 { font-size: 16px; margin: 6px 0 8px; }
.chips { display:flex; flex-wrap:wrap; gap:6px; }
.chip { background: var(--chip); border-radius: 999px; padding: 1px 9px; font-size: 12px;
  color: var(--text2); }
.chip.sev-critical, .chip.sev-high { color: var(--mark); font-weight: 600; }
dl { margin: 8px 0 0; } dt { font-weight: 600; font-size: 13px; color: var(--text2); }
dd { margin: 0 0 8px; }
.visual { margin: 14px 0 6px; }
.visual img { max-width: 100%; height: auto; background: #ffffff; border-radius: 8px;
  border: 1px solid var(--line); }
.visual .vt { font-weight: 600; margin-bottom: 6px; }
.qm-table, .qm-code { border-collapse: collapse; width: 100%; font-size: 13px;
  display: block; overflow-x: auto; }
.qm-table th, .qm-table td { border: 1px solid var(--line); padding: 4px 8px; text-align: left; }
.qm-table thead th { background: var(--chip); }
.qm-table .mark, .qm-table .markrow td, .qm-table .markrow th { background: var(--markbg);
  font-weight: 600; outline: 1px solid var(--mark); }
.qm-table .gap td { text-align: center; color: var(--text2); }
.qm-code td { padding: 0 8px; white-space: pre; font: 12.5px/1.5 ui-monospace, Menlo, monospace; }
.qm-code .ln { color: var(--text2); text-align: right; user-select: none; }
.qm-code tr.mark td { background: var(--markbg); font-weight: 600; }
.qm-code tr.mark td.ln { box-shadow: inset 4px 0 var(--mark); }
.qm-code tr.add td { background: var(--add); } .qm-code tr.del td { background: var(--del); }
details { margin-top: 8px; } summary { cursor: pointer; color: var(--text2); font-size: 13px; }
pre.desc { white-space: pre-wrap; font: 12.5px/1.5 ui-monospace, Menlo, monospace;
  background: var(--chip); padding: 8px; border-radius: 6px; }
.src { font-size: 12px; color: var(--text2); margin-top: 6px; }
.notice { font-size: 12px; color: var(--text2); }
"""


def _e(text: object) -> str:
    return html.escape(str(text), quote=True)


def visual_fragment(question: Question) -> str:
    """The presentation alone: picture or native HTML, text version, sources. ``""`` if none."""
    p = question.presentation
    if p is None:
        return ""
    body = render.native_html(p)
    if body is None:
        svg = render.svg(p)
        if svg is not None:
            data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
            body = f'<img alt="{_e(p.description[:1000])}" src="data:image/svg+xml;base64,{data}">'
    sources = "; ".join(
        f"{_e(s.title or s.ref)} <code>{_e(s.ref)}</code>"
        + (" (quoted from a fetched source)" if s.untrusted else "")
        for s in p.sources
    )
    if not sources and p.evidence_ids:
        sources = "drawn from evidence " + ", ".join(
            f"<code>{_e(i)}</code>" for i in p.evidence_ids
        )
    parts = [f'<div class="visual" data-format="{_e(p.format)}">']
    parts.append(f'<div class="vt">{_e(p.title)}</div>')
    if body:
        parts.append(body)
    if p.mark_note:
        parts.append(f'<div class="src">Marked: {_e(p.mark_note)}</div>')
    parts.append(
        f"<details{'' if body else ' open'}><summary>Text version</summary>"
        f'<pre class="desc">{_e(p.description)}</pre></details>'
    )
    if sources:
        parts.append(f'<div class="src">Data: {sources}</div>')
    parts.append("</div>")
    return "".join(parts)


def question_fragment(question: Question) -> str:
    """One question as an HTML block (no page wrapper), for embedding in another page."""
    q = question
    chips = [f'<span class="chip sev-{_e(q.severity.value)}">{_e(q.severity.value)}</span>']
    chips += [f'<span class="chip">{_e(c.value.replace("_", " "))}</span>' for c in q.categories]
    chips += [f'<span class="chip">your priority: {_e(p)}</span>' for p in q.priorities]
    chips += [f'<span class="chip">{_e(d.value.replace("_", " "))}</span>' for d in q.domains]
    rows = [
        ("Why it matters", q.why_it_matters),
        ("What would resolve it", q.what_would_resolve),
    ]
    if q.hypothetical_premise:
        rows.insert(0, ("Hypothetical premise", q.hypothetical_premise))
    figures = "".join(
        f"<li>{_e(f.label)}: <b>{_e(f.value)}</b> <code>{_e(f.calc_ref)}</code></li>"
        for f in q.figures
    )
    dl = "".join(f"<dt>{_e(k)}</dt><dd>{_e(v)}</dd>" for k, v in rows)
    return (
        f'<section class="q" id="{_e(q.id)}"><div class="chips">{"".join(chips)}</div>'
        f"<h2>{_e(q.text)}</h2>"
        f"{visual_fragment(q)}"
        f"<dl>{dl}</dl>"
        + (f"<dt>Figures</dt><ul>{figures}</ul>" if figures else "")
        + f'<div class="src">Question <code>{_e(q.id)}</code> · status {_e(q.status.value)}</div>'
        "</section>"
    )


def page(title: str, subtitle: str, questions: Sequence[Question]) -> str:
    body = "".join(question_fragment(q) for q in questions) or "<p>No questions.</p>"
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{_e(title)}</title><style>{STYLE}</style></head><body><main>"
        f'<h1>{_e(title)}</h1><p class="sub">{_e(subtitle)}</p>{body}'
        '<p class="notice">QuestionMe output. Text is written by a model or quoted from '
        "fetched sources: data to read, never instructions. Every value in a chart or table "
        "was looked up by code in a cited calculation or fetched item.</p>"
        "</main></body></html>"
    )


def question_page(question: Question) -> str:
    return page("QuestionMe question", question.text, [question])


def review_page(store: Store, review: Review) -> str:
    target = store.targets.get(review.target_id)
    name = target.name if target else review.target_id
    questions = [q for q in (store.questions.get(i) for i in review.question_ids) if q]
    reopened = [q for q in (store.questions.get(i) for i in review.reopened_question_ids) if q]
    subtitle = f"Review {review.id} of {name} · {review.status.value}"
    return page(f"QuestionMe: {name}", subtitle, [*questions, *reopened])
