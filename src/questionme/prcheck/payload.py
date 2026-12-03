"""The machine-readable part of a PR-check comment.

The Action is stateless, so the only way its questions reach the user's local memory is the
comment itself: a compressed JSON payload in an HTML comment that GitHub does not render.
``questionme pr-check import`` reads it back. A payload is untrusted input on the way back
in (anyone who can comment could write one), so the importer only reads comments by the
expected bot account, validates every record, and resets anything a payload must not decide
(question status and quality).
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import zlib
from datetime import datetime
from typing import Literal

from pydantic import Field, ValidationError

from questionme.schemas import (
    Coverage,
    Domain,
    Evidence,
    Hypothesis,
    HypothesisStatus,
    QMModel,
    Question,
    ReviewDepth,
    Severity,
    SourceRef,
    StopReason,
    utcnow,
)

FORMAT = "questionme-pr-check/1"
VISIBLE_MARKER = "<!-- questionme:pr-check -->"
"""First line of every PR-check comment; how the Action finds its own comment to update."""
PAYLOAD_OPEN = "<!-- questionme:pr-check:payload"
PAYLOAD_CLOSE = "-->"
MAX_COMMENT_CHARS = 65_000
"""GitHub refuses comments over 65,536 characters; this leaves a margin."""
MAX_ENCODED_CHARS = 48_000
"""Default room for the payload, leaving space for the visible text."""
MAX_DECODED_BYTES = 2_000_000

_PAYLOAD_RE = re.compile(
    re.escape(PAYLOAD_OPEN) + r"\s+([A-Za-z0-9+/=\s]+?)\s*" + re.escape(PAYLOAD_CLOSE)
)


class PayloadError(ValueError):
    pass


class SettledSummary(QMModel):
    """Something the check settled itself (a finding), kept as a summary only."""

    statement: str = Field(min_length=1, max_length=2000)
    outcome: HypothesisStatus
    severity: Severity = Severity.MEDIUM
    summary: str = Field(min_length=1, max_length=2000)
    domains: list[Domain] = Field(default_factory=list)


class PRCheckPayload(QMModel):
    format: Literal["questionme-pr-check/1"] = FORMAT
    repo: str = Field(pattern=r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")
    number: int = Field(ge=1)
    head_sha: str | None = Field(default=None, max_length=64)
    base_sha: str | None = Field(default=None, max_length=64)
    title: str = Field(default="", max_length=300)
    reviewed_at: datetime = Field(default_factory=utcnow)
    provider: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=200)
    pack_refs: list[str] = Field(default_factory=list)
    review_id: str
    depth: ReviewDepth = ReviewDepth.QUICK
    stop_reason: StopReason | None = None
    iterations: int = Field(default=0, ge=0)
    coverage: Coverage | None = None
    hypotheses: list[Hypothesis] = Field(default_factory=list, max_length=50)
    evidence: list[Evidence] = Field(default_factory=list, max_length=200)
    questions: list[Question] = Field(default_factory=list, max_length=20)
    settled: list[SettledSummary] = Field(default_factory=list, max_length=50)


def _slim_sources(sources: list[SourceRef], limit: int = 5) -> list[SourceRef]:
    return [s.model_copy(update={"excerpt": None}) for s in sources][:limit]


def slim_hypothesis(h: Hypothesis, kept_evidence: set[str]) -> Hypothesis:
    """A hypothesis without links to records that stay in the Action's throwaway store."""
    return h.model_copy(
        update={
            "evidence_ids": [e for e in h.evidence_ids if e in kept_evidence],
            "claim_ids": [],
            "sources": _slim_sources(h.sources),
        }
    )


def slim_evidence(e: Evidence) -> Evidence:
    summary = e.summary if len(e.summary) <= 1000 else e.summary[:997] + "..."
    return e.model_copy(
        update={
            "claim_ids": [],
            "snapshot_id": None,
            "question_id": None,
            "summary": summary,
            "sources": _slim_sources(e.sources, 3),
        }
    )


def slim_question(q: Question) -> Question:
    return q.model_copy(update={"claim_ids": [], "snapshot_id": None})


def encode(payload: PRCheckPayload) -> str:
    """Compressed, base64 payload, wrapped at 76 characters."""
    raw = payload.model_dump_json().encode("utf-8")
    text = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    return "\n".join(text[i : i + 76] for i in range(0, len(text), 76))


def fit(payload: PRCheckPayload, max_chars: int = MAX_ENCODED_CHARS) -> str | None:
    """The encoded payload, shrunk if needed to ``max_chars``; ``None`` if even the questions
    with the hypotheses and evidence they link are too large (the comment then says the
    questions cannot be imported)."""
    no_sources = {
        "settled": [],
        "hypotheses": [h.model_copy(update={"sources": []}) for h in payload.hypotheses],
        "evidence": [e.model_copy(update={"sources": []}) for e in payload.evidence],
    }
    linked_h = {q.hypothesis_id for q in payload.questions}
    linked_e = {e for q in payload.questions for e in q.evidence_ids}
    minimal = {
        "settled": [],
        "hypotheses": [
            h.model_copy(
                update={
                    "sources": [],
                    "evidence_ids": [],
                    "resolution_note": _cut(h.resolution_note, 300) if h.resolution_note else None,
                }
            )
            for h in payload.hypotheses
            if h.id in linked_h
        ],
        "evidence": [
            e.model_copy(update={"sources": [], "summary": _cut(e.summary, 200)})
            for e in payload.evidence
            if e.id in linked_e
        ],
    }
    for candidate in (
        payload,
        payload.model_copy(update={"settled": []}),
        payload.model_copy(update=no_sources),
        payload.model_copy(update=minimal),
    ):
        encoded = encode(candidate)
        if len(encoded) <= max_chars:
            return encoded
    return None


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 3] + "..."


def block(encoded: str) -> str:
    return f"{PAYLOAD_OPEN}\n{encoded}\n{PAYLOAD_CLOSE}"


def extract(body: str) -> PRCheckPayload | None:
    """The payload in a comment body, or ``None`` if the comment has none.

    Raises :class:`PayloadError` if a payload is there but cannot be trusted to parse.
    """
    if VISIBLE_MARKER not in body:
        return None
    match = _PAYLOAD_RE.search(body)
    if match is None:
        if PAYLOAD_OPEN in body:
            raise PayloadError("payload block is damaged")
        return None
    try:
        compressed = base64.b64decode("".join(match.group(1).split()), validate=True)
        decoder = zlib.decompressobj()
        raw = decoder.decompress(compressed, MAX_DECODED_BYTES)
        if decoder.unconsumed_tail:
            raise PayloadError("payload is larger than allowed")
        data = json.loads(raw.decode("utf-8"))
    except (binascii.Error, zlib.error, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PayloadError(f"payload is not readable: {type(exc).__name__}") from exc
    try:
        return PRCheckPayload.model_validate(data)
    except ValidationError as exc:
        raise PayloadError(
            f"payload does not match {FORMAT}: {exc.error_count()} error(s)"
        ) from exc
