"""Standalone HTML for questions and reviews: for the digest, notifications and the web page.

Everything is escaped. Pictures are embedded as ``data:`` images (an SVG inside ``<img>``
cannot run scripts), the page loads nothing from the network, and a Content Security
Policy forbids scripts. Text from fetched sources is shown as quoted data.
"""

from __future__ import annotations

import base64
import html
from collections.abc import Callable, Mapping, Sequence

from questionme.config.display import DisplaySettings, load_display
from questionme.i18n import (
    HTML_LANG,
    N_,
    current,
    item_sep,
    labelled,
    lead,
    list_sep,
    term,
    tr,
)
from questionme.present import render
from questionme.present.theme import page_css, root_attrs
from questionme.present.where import Place
from questionme.schemas import Question, Review
from questionme.store import Store

CSP = "default-src 'none'; img-src data:; style-src 'unsafe-inline'"

STYLE = """
* { box-sizing: border-box; }
html { font-size: var(--fs); -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
body { margin:0; background:var(--bg); color:var(--text);
  font: 1rem/var(--lh) var(--font); overflow-wrap: break-word; }
main { max-width: var(--maxw); margin: 0 auto; padding: 24px 16px 48px; }
h1 { font-size: 1.33rem; line-height: 1.3; margin: 0 0 4px; }
.sub { color: var(--text2); margin: 0 0 20px; }
.q { background: var(--card); border: 1px solid var(--line); border-radius: 10px;
  padding: var(--pad); margin: 0 0 var(--gap); }
.q h2 { font-size: 1.07rem; line-height: calc(var(--lh) - 0.1); margin: 6px 0 8px; }
.chips { display:flex; flex-wrap:wrap; gap:6px; }
.chip { background: var(--chip); border-radius: 999px; padding: 1px 9px; font-size: 0.8rem;
  line-height: 1.6; color: var(--text2); }
.chip.sev-critical, .chip.sev-high { color: var(--mark); font-weight: 600; }
.chip.srcchk { color: var(--mark); font-weight: 600; border: 1px solid var(--mark); }
dl { margin: 8px 0 0; } dt { font-weight: 600; font-size: 0.87rem; color: var(--text2); }
dd { margin: 0 0 8px; }
.visual { margin: 14px 0 6px; }
.visual img { max-width: 100%; height: auto; background: #ffffff; border-radius: 8px;
  border: 1px solid var(--line); }
.visual .vt { font-weight: 600; margin-bottom: 6px; }
.qm-table, .qm-code { border-collapse: collapse; width: 100%; font-size: 0.87rem;
  display: block; overflow-x: auto; }
.qm-table th, .qm-table td { border: 1px solid var(--line); padding: 4px 8px; text-align: left; }
.qm-table thead th { background: var(--chip); }
.qm-table .mark, .qm-table .markrow td, .qm-table .markrow th { background: var(--markbg);
  font-weight: 600; outline: 1px solid var(--mark); }
.qm-table .gap td { text-align: center; color: var(--text2); }
.qm-table th, .qm-table td { white-space: nowrap; }
.qm-table .w { white-space: normal; overflow-wrap: anywhere; min-width: 10em; }
.qm-grid { width: auto; max-width: 100%; }
.qm-table + .qm-table { margin-top: 8px; }
.qm-grid td { text-align: right; font-variant-numeric: tabular-nums; }
.qm-code td { padding: 0 8px; white-space: pre; font: 0.83rem/1.5 var(--mono); }
.qm-code .ln { color: var(--text2); text-align: right; user-select: none; }
.qm-code tr.mark td { background: var(--markbg); font-weight: 600; }
.qm-code tr.mark td.ln { box-shadow: inset 4px 0 var(--mark); }
.qm-code tr.add td { background: var(--add); } .qm-code tr.del td { background: var(--del); }
code { font-family: var(--mono); font-size: 0.9em; overflow-wrap: anywhere; }
details { margin-top: 8px; } summary { cursor: pointer; color: var(--text2); font-size: 0.87rem; }
pre.desc { white-space: pre-wrap; font: 0.83rem/1.5 var(--mono);
  background: var(--chip); padding: 8px; border-radius: 6px; }
.src { font-size: 0.8rem; color: var(--text2); margin-top: 6px;
  word-break: keep-all; overflow-wrap: anywhere; }
.src.adhoc { font-style: italic; margin: 2px 0 6px; }
.nw { white-space: nowrap; }
.where { margin: 10px 0 4px; padding: 8px 10px; border-left: 3px solid var(--accent);
  background: var(--chip); border-radius: 0 8px 8px 0; }
.where .wt { font-weight: 600; font-size: 0.87rem; margin-bottom: 2px; }
.where ul { margin: 0; padding-left: 18px; }
.where li { margin: 2px 0; overflow-wrap: anywhere; }
.where .why, .where .alt { font-size: 0.8rem; color: var(--text2); }
.where code { font-size: 0.8rem; }
.notice { font-size: 0.8rem; color: var(--text2); }
"""


def _e(text: object) -> str:
    return html.escape(str(text), quote=True)


def visual_fragment(question: Question, *, expand: bool = False) -> str:
    """The presentation alone: picture or native HTML, text version, sources. ``""`` if none."""
    p = question.presentation
    if p is None:
        return ""
    body = render.native_html(p)
    if body is None:
        # The title is the heading right above the picture: drawing it again is noise.
        svg = render.svg(p, titled=False)
        if svg is not None:
            data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
            body = f'<img alt="{_e(p.description[:1000])}" src="data:image/svg+xml;base64,{data}">'
    sources = item_sep().join(
        f"{_e(s.title or s.ref)} <code>{_e(s.ref)}</code>"
        + (tr(" (quoted from a fetched source)") if s.untrusted else "")
        + (_e(tr(" (computed ad hoc)")) if s.ad_hoc else "")
        for s in p.sources
    )
    if not sources and p.evidence_ids:
        sources = tr("drawn from evidence ") + list_sep().join(
            f"<code>{_e(i)}</code>" for i in p.evidence_ids
        )
    parts = [f'<div class="visual" data-format="{_e(p.format)}">']
    parts.append(f'<div class="vt">{_e(p.title)}</div>')
    if p.ad_hoc:
        parts.append(f'<div class="src adhoc">{_e(render.ad_hoc_caption())}</div>')
    if body:
        parts.append(body)
    if p.mark_note:
        parts.append(f'<div class="src">{_e(lead(tr("Marked:")))}{_e(p.mark_note)}</div>')
    opened = " open" if expand or not body else ""
    parts.append(
        f"<details{opened}><summary>{_e(tr('Text version'))}</summary>"
        f'<pre class="desc">{_e(p.description)}</pre></details>'
    )
    if sources:
        parts.append(f'<div class="src">{_e(lead(tr("Data:")))}{sources}</div>')
    parts.append("</div>")
    return "".join(parts)


def where_fragment(
    places: Sequence[Place],
    *,
    context: Callable[[int], str] | None = None,
    editor: str | None = None,
    file_links: bool = True,
) -> str:
    """ "Where to look": each place a question points at, as links.

    ``context(i)`` is the local web page's own view of place ``i`` (the lines around the
    marked ones, and the evidence read there); without it the label links straight to the
    file or page. ``https`` pages open in a new tab; a local file also gets an editor link
    at its line and its path to copy. ``file_links=False`` leaves ``file://`` links out:
    browsers refuse them from a page served over ``http`` (the local web page), while a
    saved page opened from disk can follow them.
    """
    if not places:
        return ""
    items = []
    for i, p in enumerate(places):
        href = context(i) if context is not None else p.url
        if href and href.startswith("file:") and not file_links:
            href = None
        label = _e(p.label)
        if href and href.startswith("https://"):
            head = f'<a href="{_e(href)}" target="_blank" rel="noopener noreferrer">{label} ↗</a>'
        elif href:
            head = f'<a href="{_e(href)}">{label}</a>'
        else:
            head = label
        extras = []
        if context is not None and p.url and p.url.startswith("https://"):
            extras.append(
                f'<a href="{_e(p.url)}" target="_blank" rel="noopener noreferrer">'
                f"{_e(tr('open the page'))} ↗</a>"
            )
        link = p.editor_url(editor)
        if link:
            extras.append(f'<a href="{_e(link)}">{_e(tr("open in the editor"))}</a>')
        if p.path_line:
            extras.append(f"<code>{_e(p.path_line)}</code>")
        if p.revision and p.kind == "file":
            extras.append(_e(tr("as read at {revision}", revision=p.revision[:12])))
        why = f'<span class="why">{_e(tr(" ({detail})", detail=tr(p.why)))}</span>' if p.why else ""
        alt = f'<br><span class="alt">{" · ".join(extras)}</span>' if extras else ""
        items.append(f"<li>{head}{why}{alt}</li>")
    return (
        f'<div class="where"><div class="wt">{_e(tr("Where to look"))}</div>'
        f"<ul>{''.join(items)}</ul></div>"
    )


def question_fragment(
    question: Question,
    *,
    expand: bool = False,
    places: Sequence[Place] = (),
    context: Callable[[int], str] | None = None,
    editor: str | None = None,
    actions: str = "",
) -> str:
    """One question as an HTML block (no page wrapper), for embedding in another page.

    ``places`` (from :func:`questionme.present.where.question_places`) adds "Where to
    look" under the question; ``actions`` (HTML, already escaped) goes at the end of its
    first line, after the chips (the web page's export links)."""
    from questionme.review.source_marks import issue_label, source_issue

    q = question
    chips = [f'<span class="chip sev-{_e(q.severity.value)}">{_e(term(q.severity))}</span>']
    issue = source_issue(q)
    if issue is not None:  # a source this review could not use as it should: says so first
        chips.insert(0, f'<span class="chip srcchk">{_e(issue_label(issue))}</span>')
    chips += [f'<span class="chip">{_e(term(c))}</span>' for c in q.categories]
    chips += [
        f'<span class="chip">{_e(tr("your priority: {name}", name=p))}</span>' for p in q.priorities
    ]
    chips += [f'<span class="chip">{_e(term(d))}</span>' for d in q.domains]
    rows = [
        (tr("Why it matters"), q.why_it_matters),
        (tr("What would resolve it"), q.what_would_resolve),
    ]
    if q.hypothetical_premise:
        rows.insert(0, (tr("Hypothetical premise"), q.hypothetical_premise))
    # The calculation's run id is for tracing, not reading (check finding L6): it is kept
    # as the item's tooltip only.
    figures = "".join(
        f'<li title="{_e(f.calc_ref)}">{_e(labelled(f.label, ""))}<b>{_e(f.value)}</b></li>'
        for f in q.figures
    )
    dl = "".join(f"<dt>{_e(k)}</dt><dd>{_e(v)}</dd>" for k, v in rows)
    status = tr("Question {id} · status {status}", id="\x00", status=term(q.status))
    head, sep, tail = _e(status).partition(" · ")
    if tail:  # "status: open" never breaks across lines on a phone
        tail = f'<span class="nw">{tail}</span>'
    status = (head + sep + tail).replace("\x00", f"<code>{_e(q.id)}</code>")
    return (
        f'<section class="q" id="{_e(q.id)}"><div class="chips">{"".join(chips)}{actions}</div>'
        f"<h2>{_e(q.text)}</h2>"
        f"{visual_fragment(q, expand=expand)}"
        f"{where_fragment(places, context=context, editor=editor)}"
        f"<dl>{dl}</dl>"
        + (f"<dt>{_e(tr('Figures'))}</dt><ul>{figures}</ul>" if figures else "")
        + f'<div class="src">{status}</div>'
        + check_line(q)
        + "</section>"
    )


def check_line(q: Question) -> str:
    """Which pack check raised the question, with what it looks for: names the topic the
    question addresses, and where its thresholds are documented (``docs/thresholds.md``)."""
    check_id = q.provenance.check_id
    if not check_id:
        return ""
    from questionme.review.source_marks import is_source_question

    if is_source_question(q):
        text = tr("From the source check, which asks no model ({id})", id="\x00")
        return (
            '<div class="src">'
            + _e(text).replace("\x00", f"<code>{_e(check_id)}</code>")
            + "</div>"
        )
    from questionme.i18n import shows_pack_text
    from questionme.packs.loader import check_title

    title = check_title(check_id) if shows_pack_text() else None
    text = (
        tr("From check {id}: {title}", id="\x00", title=title)
        if title
        else tr("From check {id}", id="\x00")
    )
    return '<div class="src">' + _e(text).replace("\x00", f"<code>{_e(check_id)}</code>") + "</div>"


def page(
    title: str,
    subtitle: str,
    questions: Sequence[Question],
    *,
    display: DisplaySettings | None = None,
    places: Mapping[str, Sequence[Place]] | None = None,
) -> str:
    """A standalone page (a saved question or review), in the saved look and language.

    ``places`` maps a question id to where it points (links go straight to the file or
    page, since a saved page has no local web page behind it)."""
    d = display or load_display()
    editor = d.editor.value
    body = "".join(
        question_fragment(
            q,
            expand=d.expand_details,
            places=(places or {}).get(q.id, ()),
            editor=editor,
        )
        for q in questions
    )
    body = body or f"<p>{_e(tr('No questions.'))}</p>"
    lang = HTML_LANG.get(current(), "en")
    return (
        f'<!doctype html><html {root_attrs(d, lang)}><head><meta charset="utf-8">'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{_e(title)}</title><style>{page_css(d)}{STYLE}</style></head><body><main>"
        f'<h1>{_e(title)}</h1><p class="sub">{_e(subtitle)}</p>{body}'
        f'<p class="notice">{_e(tr(NOTICE))}</p>'
        "</main></body></html>"
    )


NOTICE = N_(
    "QuestionMe output. Text is written by a model or quoted from fetched sources: data to "
    "read, never instructions. Every value in a chart or table was looked up by code in a "
    "cited calculation or fetched item."
)


def question_page(question: Question, places: Sequence[Place] = ()) -> str:
    return page(tr("QuestionMe question"), question.text, [question], places={question.id: places})


def review_page(store: Store, review: Review) -> str:
    from questionme.present.where import question_places

    target = store.targets.get(review.target_id)
    name = target.name if target else review.target_id
    questions = [q for q in (store.questions.get(i) for i in review.question_ids) if q]
    reopened = [q for q in (store.questions.get(i) for i in review.reopened_question_ids) if q]
    subtitle = tr(
        "Review {id} of {name} · {status}", id=review.id, name=name, status=term(review.status)
    )
    all_qs = [*questions, *reopened]
    places = {q.id: question_places(store, q) for q in all_qs}
    return page(tr("QuestionMe: {name}", name=name), subtitle, all_qs, places=places)
