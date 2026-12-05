"""How a question the source check raised is told apart from the rest (light to import: the
pages, the digest and the question lists use it to show those questions first).

The check itself is ``questionme.review.sources``.
"""

from __future__ import annotations

from questionme.i18n import N_, tr
from questionme.schemas import Question

PROVIDER = "questionme"
MODEL = "source-check"
FINGERPRINT_PREFIX = "source:"
TRADE_SOURCE = "trade-source:"
"""A broker trade source, as a source key and as the locator of its target: ``trade-source:
<name>`` (not ``trades:``, the scheme of imported fills, which ``trades forget`` clears)."""


def is_source_question(q: Question) -> bool:
    """True for a question the source check raised."""
    return q.provenance.provider == PROVIDER and q.provenance.model == MODEL


def source_first(q: Question) -> int:
    """Sort key: source questions before every other (0), then the rest (1)."""
    return 0 if is_source_question(q) else 1


#: What each kind of source problem is called on a question's first chip.
ISSUE_LABELS: dict[str, str] = {
    "unreadable": N_("Source could not be read"),
    "stale": N_("Source data is old"),
    "blocked": N_("Source not allowed"),
    "key": N_("Source key or sign-in"),
}


def source_issue(q: Question) -> str | None:
    """The kind of source problem a source question is about (``key``, ``stale``...)."""
    if not is_source_question(q) or not q.fingerprint:
        return None
    if not q.fingerprint.startswith(FINGERPRINT_PREFIX):
        return None
    issue = q.fingerprint[len(FINGERPRINT_PREFIX) :].partition(":")[0]
    return issue if issue in ISSUE_LABELS else None


def issue_label(issue: str) -> str:
    """A source problem's kind as words, in the current language."""
    return tr(ISSUE_LABELS[issue]) if issue in ISSUE_LABELS else issue
