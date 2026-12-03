"""The PR comment: short, readable, and safe to post.

Every piece of text in it came from a model that read untrusted input (the diff and the
pull request's description), so it is escaped before it is posted: no HTML, no images or
links that could carry data out, no @-mentions that notify people, no issue references that
leave backlinks elsewhere.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from questionme.prcheck.payload import VISIBLE_MARKER, PRCheckPayload, SettledSummary, block
from questionme.schemas import DOMAIN_INFO, Domain, Question, Severity

_WORD_JOINER = "⁠"
_MD_SPECIAL = re.compile(r"([\\`*_\[\]()!|~>])")


def safe_text(text: str, limit: int = 1000) -> str:
    """One line of untrusted text, made inert for GitHub Markdown."""
    text = " ".join(text.split())
    if len(text) > limit:
        text = text[: limit - 3] + "..."
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = _MD_SPECIAL.sub(r"\\\1", text)
    text = re.sub(r"@(?=[A-Za-z0-9])", "@" + _WORD_JOINER, text)
    text = re.sub(r"#(?=\d)", "#" + _WORD_JOINER, text)
    text = re.sub(r"(?i)\b(https?|ftp|ftps|data|javascript)(:)", r"\1" + _WORD_JOINER + r"\2", text)
    text = re.sub(r"(?i)\bwww\.", "www" + _WORD_JOINER + ".", text)
    return text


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


def _question_block(n: int, q: Question) -> list[str]:
    lines = [f"{n}. **{safe_text(q.text, 1000)}**"]
    lines.append(f"   _{_labels(q)}_")
    lines.append(f"   Why it matters: {safe_text(q.why_it_matters, 600)}")
    lines.append(f"   What would settle it: {safe_text(q.what_would_resolve, 400)}")
    if q.figures:
        figs = "; ".join(f"{safe_text(f.label, 80)} = {safe_text(f.value, 40)}" for f in q.figures)
        lines.append(f"   Computed by tested code: {figs}")
    if q.checked:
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
        f"{safe_text(payload.provider, 40)} `{safe_text(payload.model, 80)}`. "
        "It never sees your answers; import these into your local QuestionMe to respond._",
        "",
    ]
    for i, q in enumerate(payload.questions, start=1):
        lines += _question_block(i, q)
        lines.append("")
    if show_settled and payload.settled:
        lines += _settled_block(payload.settled)
    cov = payload.coverage
    if cov is not None:
        parts = []
        if cov.questioned:
            parts.append(f"questioned {_domain_list(cov.questioned)}")
        if cov.checked_clear:
            parts.append(f"checked and clear {_domain_list(cov.checked_clear)}")
        if cov.not_inspected:
            parts.append(
                f"not inspected {_domain_list(cov.not_inspected)} (exam not passed by this model)"
            )
        if parts:
            lines += ["", "Coverage: " + "; ".join(parts) + "."]
    for note in notes:
        lines += ["", f"> {safe_text(note, 500)}"]
    lines += [""]
    if encoded_payload is None:
        lines.append(
            "_These questions were too large to attach for import; run the check locally._"
        )
    else:
        lines.append(
            "_Bring these into your memory with `questionme pr-check import "
            f"--repo {safe_text(payload.repo, 140)} --pr {payload.number}`._"
        )
        lines += ["", block(encoded_payload)]
    return "\n".join(lines) + "\n"


def skipped_comment(reason: str) -> str:
    return f"{VISIBLE_MARKER}\n### QuestionMe did not review this change\n\n{safe_text(reason)}\n"
