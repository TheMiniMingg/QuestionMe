"""The PR comment: short, readable, and safe to post.

Every piece of text in it came from a model that read untrusted input (the diff and the
pull request's description), so it is escaped before it is posted: no HTML, no images or
links that could carry data out, no @-mentions that notify people, no issue references that
leave backlinks elsewhere.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from questionme.prcheck.payload import (
    MAX_COMMENT_CHARS,
    MAX_ENCODED_CHARS,
    VISIBLE_MARKER,
    PRCheckPayload,
    SettledSummary,
    block,
    fit,
)
from questionme.review.adhoc import is_ad_hoc_figure, without_figure_suffix
from questionme.review.untrusted import clean
from questionme.schemas import DOMAIN_INFO, Domain, Question, Severity

_WORD_JOINER = "⁠"
_MD_SPECIAL = re.compile(r"([\\`*_\[\]()!|~>])")


def safe_text(text: str, limit: int = 1000) -> str:
    """One line of untrusted text, made inert for GitHub Markdown."""
    text = " ".join(clean(text).split())  # no hidden, reordering or control characters
    if len(text) > limit:
        text = text[: limit - 3] + "..."
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = _MD_SPECIAL.sub(r"\\\1", text)
    text = re.sub(r"@(?=[A-Za-z0-9])", "@" + _WORD_JOINER, text)
    text = re.sub(r"#(?=\d)", "#" + _WORD_JOINER, text)
    text = re.sub(r"(?i)\bGH-(?=\d)", lambda m: m.group(0)[:2] + _WORD_JOINER + "-", text)
    text = re.sub(r"(?i)\b(https?|ftp|ftps|data|javascript)(:)", r"\1" + _WORD_JOINER + r"\2", text)
    text = re.sub(r"(?i)\bwww\.", "www" + _WORD_JOINER + ".", text)
    return text


def code_text(text: str, limit: int = 200) -> str:
    """Untrusted text for inside a code span: no backticks, no line breaks, no escapes
    (GitHub shows backslashes inside code spans literally)."""
    text = " ".join(clean(text).replace("`", "'").split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


_SEVERITY_LABEL = {
    Severity.CRITICAL: "critical",
    Severity.HIGH: "high",
    Severity.MEDIUM: "medium",
    Severity.LOW: "low",
    Severity.INFO: "info",
}


def _labels(q: Question) -> str:
    parts = [_SEVERITY_LABEL.get(q.severity, str(q.severity))]
    parts += [c.value.replace("_", " ") for c in q.categories[:3]]
    return " · ".join(parts)


def _domain_list(domains: Sequence[Domain]) -> str:
    return ", ".join(DOMAIN_INFO[d].title for d in domains) if domains else "none"


def _question_block(n: int, q: Question, compact: bool = False) -> list[str]:
    k = 2 if compact else 1
    lines = [f"{n}. **{safe_text(q.text, 1000 // k)}**"]
    lines.append(f"   _{_labels(q)}_")
    lines.append(f"   Why it matters: {safe_text(q.why_it_matters, 600 // k)}")
    lines.append(f"   What would settle it: {safe_text(q.what_would_resolve, 400 // k)}")
    tested = [f for f in q.figures if not is_ad_hoc_figure(f.label)]
    ad_hoc = [f for f in q.figures if is_ad_hoc_figure(f.label)]
    if tested:
        figs = "; ".join(f"{safe_text(f.label, 80)} = {safe_text(f.value, 40)}" for f in tested)
        lines.append(f"   Computed by tested code: {figs}")
    if ad_hoc:
        figs = "; ".join(
            f"{safe_text(without_figure_suffix(f.label), 80)} = {safe_text(f.value, 40)}"
            for f in ad_hoc
        )
        lines.append(f"   Computed ad hoc (code the review wrote, not a tested function): {figs}")
    if q.checked and not compact:
        checked = "; ".join(safe_text(c.what, 160) for c in q.checked[:4])
        lines.append(f"   Already checked: {checked}")
    return lines


def _settled_block(items: Sequence[SettledSummary]) -> list[str]:
    lines = [
        "",
        f"<details><summary>Settled by the check itself ({len(items)})</summary>",
        "",
    ]
    for s in items[:12]:
        verdict = "problem confirmed" if s.outcome.value == "supported" else "checked, fine"
        lines.append(f"- {safe_text(s.statement, 300)}: {verdict}. {safe_text(s.summary, 300)}")
    lines += ["", "</details>"]
    return lines


def render(
    payload: PRCheckPayload,
    *,
    encoded_payload: str | None,
    show_settled: bool = True,
    notes: Sequence[str] = (),
    compact: bool = False,
) -> str:
    """The whole comment body: visible text, then the hidden payload."""
    count = len(payload.questions)
    head = payload.head_sha[:12] if payload.head_sha else "unknown"
    if count:
        title = f"### QuestionMe: {count} question{'s' if count != 1 else ''} on this change"
    else:
        title = "### QuestionMe: no questions on this change"
    lines = [
        VISIBLE_MARKER,
        title,
        "",
        f"_Read only the diff at `{head}` and the private pack knowledge, with "
        f"{safe_text(payload.provider, 40)} `{code_text(payload.model, 80)}`. "
        "It never sees your answers; import these into your local QuestionMe to respond._",
        "",
    ]
    for i, q in enumerate(payload.questions, start=1):
        lines += _question_block(i, q, compact)
        lines.append("")
    if show_settled and payload.settled and not compact:
        lines += _settled_block(payload.settled)
    cov = payload.coverage
    if cov is not None:
        parts = []
        if cov.questioned:
            parts.append(f"questioned {_domain_list(cov.questioned)}")
        if cov.checked_clear:
            parts.append(f"checked and clear {_domain_list(cov.checked_clear)}")
        if cov.nothing_to_check:
            parts.append(f"no check applied {_domain_list(cov.nothing_to_check)}")
        if cov.not_examined:
            parts.append(
                f"not inspected {_domain_list(cov.not_examined)} (exam not passed by this model)"
            )
        others = [d for d in cov.not_inspected if d not in cov.not_examined]
        if others:
            parts.append(f"not inspected or not finished {_domain_list(others)}")
        if parts:
            lines += ["", "Coverage: " + "; ".join(parts) + "."]
    for note in notes[:5]:
        lines += ["", f"> {safe_text(note, 500)}"]
    lines += [""]
    if encoded_payload is None:
        lines.append(
            "_These questions were too large to attach for import; run the check locally._"
        )
    else:
        lines.append(
            "_Bring these into your memory with `questionme pr-check import "
            f"--repo {code_text(payload.repo, 140)} --pr {payload.number}`._"
        )
        lines += ["", block(encoded_payload)]
    return "\n".join(lines) + "\n"


def skipped_comment(reason: str) -> str:
    return f"{VISIBLE_MARKER}\n### QuestionMe did not review this change\n\n{safe_text(reason)}\n"


def compose(
    payload: PRCheckPayload, *, show_settled: bool = True, notes: Sequence[str] = ()
) -> str:
    """The comment, kept inside GitHub's size limit as a whole.

    The visible text is rendered first (compactly if it is long); the payload gets whatever
    room is left, shrinking as :func:`fit` allows.
    """
    for compact in (False, True):
        visible = render(
            payload, encoded_payload=None, show_settled=show_settled, notes=notes, compact=compact
        )
        room = MAX_COMMENT_CHARS - len(visible) - len(block("")) - 200
        if room <= 0:
            continue
        encoded = fit(payload, max_chars=min(room, MAX_ENCODED_CHARS))
        body = render(
            payload,
            encoded_payload=encoded,
            show_settled=show_settled,
            notes=notes,
            compact=compact,
        )
        if len(body) <= MAX_COMMENT_CHARS:
            return body
    return skipped_comment("The questions were too long to post; run the check locally.")
