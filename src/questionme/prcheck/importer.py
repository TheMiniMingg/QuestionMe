"""Bring PR-check questions into local memory (``questionme pr-check import``).

The Action cannot write to the user's memory (it is stateless and runs on GitHub), so its
questions travel in its comment and come back here. On the way in a payload is untrusted:

* only comments by the expected bot account are read (``github-actions[bot]`` by default);
* the payload must name the same repository and pull request as the comment it sits in;
* every record is validated, and anything a payload must not decide is reset: questions
  arrive ``open`` with no quality signal, no responses are ever imported, and a record id
  that already exists locally is never overwritten.

Importing is idempotent: running it again adds nothing new. W10's scheduler can call
:func:`import_from_github` on each run.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pydantic import ValidationError

from questionme.connectors.github import GitHubLocator
from questionme.prcheck.github_api import GitHubClient
from questionme.prcheck.payload import PayloadError, PRCheckPayload, extract
from questionme.prcheck.run import CI_ACTOR
from questionme.review.service import resolve_target
from questionme.review.untrusted import clean as clean_text
from questionme.review.untrusted import looks_like_instructions
from questionme.schemas import (
    QualitySignal,
    Question,
    QuestionStatus,
    Review,
    ReviewStatus,
    TargetKind,
)
from questionme.store import Store

DEFAULT_AUTHORS: tuple[str, ...] = ("github-actions[bot]",)


@dataclass
class ImportReport:
    comments_seen: int = 0
    payloads: int = 0
    questions_added: int = 0
    questions_existing: int = 0
    rejected: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def merge(self, other: ImportReport) -> None:
        self.comments_seen += other.comments_seen
        self.payloads += other.payloads
        self.questions_added += other.questions_added
        self.questions_existing += other.questions_existing
        self.rejected += other.rejected
        self.warnings += other.warnings


def import_payload(store: Store, payload: PRCheckPayload) -> ImportReport:
    """Store one payload's review, hypotheses, evidence and questions (never responses)."""
    report = ImportReport(payloads=1)
    owner, _, name = payload.repo.partition("/")
    title = " ".join(clean_text(payload.title).split())
    target = resolve_target(
        store,
        GitHubLocator(owner, name, pull=payload.number).render(),
        kind=TargetKind.CODE_CHANGE,
        name=f"{payload.repo}#{payload.number}" + (f": {title}" if title else ""),
        attributes={"pr_check_head_sha": payload.head_sha},
    )
    hyp_ids = {h.id for h in payload.hypotheses}
    evidence_ids = {e.id for e in payload.evidence}
    with store.transaction():
        existing_review = store.reviews.get(payload.review_id)
        if existing_review is not None and existing_review.target_id != target.id:
            report.rejected.append(f"review {payload.review_id} already exists for another target")
            return report
        if existing_review is None:
            store.reviews.add(
                Review(
                    id=payload.review_id,
                    created_at=payload.reviewed_at,
                    target_id=target.id,
                    requested_by=CI_ACTOR,
                    status=ReviewStatus.DONE,
                    depth=payload.depth,
                    angle=f"Stateless PR check of {payload.repo}#{payload.number} at "
                    f"{(payload.head_sha or 'unknown')[:12]}",
                    started_at=payload.reviewed_at,
                    finished_at=payload.reviewed_at,
                    coverage=payload.coverage,
                    iterations=payload.iterations,
                    stop_reason=payload.stop_reason,
                    question_ids=[q.id for q in payload.questions],
                )
            )
        for e in payload.evidence:
            found = store.evidence.get(e.id)
            if found is None:
                store.evidence.add(e.model_copy(update={"target_id": target.id}))
            elif found.target_id != target.id:
                evidence_ids.discard(e.id)  # an id from elsewhere: never link to it
        for h in payload.hypotheses:
            found_h = store.hypotheses.get(h.id)
            if found_h is not None and found_h.target_id != target.id:
                hyp_ids.discard(h.id)
                report.rejected.append(f"hypothesis {h.id} already exists for another target")
            elif found_h is None:
                store.hypotheses.add(
                    h.model_copy(
                        update={
                            "target_id": target.id,
                            "review_id": payload.review_id,
                            "evidence_ids": [i for i in h.evidence_ids if i in evidence_ids],
                        }
                    )
                )
        for q in payload.questions:
            if store.questions.get(q.id) is not None:
                report.questions_existing += 1
                continue
            if q.hypothesis_id is not None and q.hypothesis_id not in hyp_ids:
                report.rejected.append(f"question {q.id} links a hypothesis it does not carry")
                continue
            # The same gate a local review applies, on the same fields: a payload is untrusted,
            # and its questions reach an assistant through the MCP server.
            phrase = looks_like_instructions(
                "\n".join(
                    [q.text, q.why_it_matters, q.what_would_resolve, q.hypothetical_premise or ""]
                )
            )
            if phrase:
                report.rejected.append(f"question {q.id} carries instruction-like text")
                continue
            # What was checked summarises tool calls on the PR's own files, so it can quote a
            # command ("rm -rf"); such a line is dropped rather than the whole question.
            kept_checked = [c for c in q.checked if not looks_like_instructions(c.what)]
            why_tools = q.why_tools_cannot_answer
            if looks_like_instructions(why_tools):
                why_tools = "Not shown: the imported text looked like instructions."
            clean = q.model_copy(
                update={
                    "target_id": target.id,
                    "review_id": payload.review_id,
                    "status": QuestionStatus.OPEN,
                    "quality": QualitySignal.NONE,
                    "follow_up_of": None,
                    "evidence_ids": [i for i in q.evidence_ids if i in evidence_ids],
                    "checked": kept_checked,
                    "why_tools_cannot_answer": why_tools,
                }
            )
            try:
                checked = Question.model_validate(clean.model_dump())
            except ValidationError as exc:
                report.rejected.append(f"question {q.id}: {exc.error_count()} problem(s)")
                continue
            store.questions.add(checked)
            report.questions_added += 1
    return report


def _issue_number(comment: dict[str, Any]) -> int | None:
    url = str(comment.get("issue_url") or "")
    tail = url.rstrip("/").rsplit("/", 1)[-1]
    return int(tail) if tail.isdigit() else None


def import_comments(
    store: Store,
    repo: str,
    comments: Iterable[dict[str, Any]],
    *,
    authors: Sequence[str] = DEFAULT_AUTHORS,
    pr: int | None = None,
) -> ImportReport:
    """Import every PR-check payload among ``comments`` (GitHub issue-comment objects)."""
    report = ImportReport()
    allowed = {a.lower() for a in authors}
    for c in comments:
        report.comments_seen += 1
        login = str((c.get("user") or {}).get("login") or "")
        body = str(c.get("body") or "")
        number = _issue_number(c) or pr
        try:
            payload = extract(body)
        except PayloadError as exc:
            if login.lower() in allowed:
                report.rejected.append(f"comment {c.get('id')}: {exc}")
            continue
        if payload is None:
            continue
        if login.lower() not in allowed:
            report.rejected.append(f"comment {c.get('id')}: written by {login!r}, not the check")
            continue
        if payload.repo.lower() != repo.lower() or (
            number is not None and payload.number != number
        ):
            report.rejected.append(
                f"comment {c.get('id')}: payload names {payload.repo}#{payload.number}, "
                f"but the comment is on {repo}#{number}"
            )
            continue
        try:
            report.merge(import_payload(store, payload))
        except ValueError as exc:
            report.rejected.append(f"comment {c.get('id')}: {exc}")
    return report


def import_from_github(
    store: Store,
    repo: str,
    *,
    token: str | None,
    pr: int | None = None,
    since: datetime | None = None,
    authors: Sequence[str] = DEFAULT_AUTHORS,
    api_url: str = "https://api.github.com",
    transport: Any | None = None,
) -> ImportReport:
    """Read the check's comments on ``repo`` (one PR, or all) and import their payloads."""
    with GitHubClient(repo, token, api_url=api_url, transport=transport, read_only=True) as gh:
        report = import_comments(
            store, repo, gh.list_comments(pr, since=since), authors=authors, pr=pr
        )
        if gh.truncated:
            report.warnings.append(
                "stopped at the listing cap; older comments were not read (use --pr or --since)"
            )
        return report
