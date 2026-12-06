"""The review service: what the MCP server and the CLI call.

It creates targets and reviews, hands reviews to the background job runner, lists questions
and records responses. Every response records its responder; only the user's own responses
change a question (``schemas.response.apply_response``), so a response from an assistant
through the MCP server is stored as a proposal that the user can accept later.
"""

from __future__ import annotations

import importlib
import os
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from questionme.connectors import to_locator
from questionme.i18n import tr
from questionme.review.loop import ReviewEngine
from questionme.schemas import (
    Actor,
    Decision,
    DecisionKind,
    Question,
    QuestionStatus,
    Response,
    ResponseKind,
    Review,
    ReviewBudget,
    ReviewDepth,
    ReviewScope,
    ReviewStatus,
    Target,
    TargetKind,
    apply_response,
    content_hash,
    utcnow,
)
from questionme.store import DuplicateRecordError, Store, VersionConflictError

ENGINE_FACTORY_ENV = "QUESTIONME_ENGINE_FACTORY"

EngineFactory = Callable[[Store, Review, threading.Event | None], ReviewEngine]
"""Builds the engine for one review run (see ``review/engine.py`` ``build_engine``)."""


class EngineUnavailableError(RuntimeError):
    """No model provider is configured, so reviews cannot run yet."""


class NotFoundError(LookupError):
    pass


_factory: EngineFactory | None = None


def set_engine_factory(factory: EngineFactory | None) -> None:
    """Install the engine factory (tests, the private repo, or W2's settings at startup)."""
    global _factory
    _factory = factory


def get_engine_factory() -> EngineFactory:
    """The installed factory, or one named by ``QUESTIONME_ENGINE_FACTORY=module:function``."""
    if _factory is not None:
        return _factory
    spec = os.environ.get(ENGINE_FACTORY_ENV, "").strip()
    if spec:
        module_name, _, attr = spec.partition(":")
        if not module_name or not attr:
            raise EngineUnavailableError(
                tr("{env} must look like 'module:function'", env=ENGINE_FACTORY_ENV)
            )
        try:
            factory = getattr(importlib.import_module(module_name), attr)
        except (ImportError, AttributeError) as exc:
            raise EngineUnavailableError(
                tr("could not load {spec}: {error}", spec=spec, error=exc)
            ) from exc
        if not callable(factory):
            raise EngineUnavailableError(tr("{spec} is not callable", spec=spec))
        return cast(EngineFactory, factory)
    from questionme.config.settings import SettingsError, load_settings

    try:
        settings = load_settings()
    except SettingsError as exc:
        raise EngineUnavailableError(
            tr("Your settings could not be read: {error}", error=exc)
        ) from exc
    try:
        settings.model_for("review")
        configured = True
    except SettingsError:
        configured = False
    if configured:
        from questionme.review.engine import default_engine_factory

        return default_engine_factory
    raise EngineUnavailableError(
        tr(
            "No model provider is set up yet, so QuestionMe cannot run a review. Run "
            "`questionme setup`, or set {env} to a factory (see docs/review.md).",
            env=ENGINE_FACTORY_ENV,
        )
    )


# --------------------------------------------------------------------------------------
# Targets and reviews
# --------------------------------------------------------------------------------------

_GITHUB = re.compile(r"^(?:https?://github\.com/)?[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")


def normalize_locator(locator: str) -> str:
    """The locator in the form the connectors read (see ``questionme.connectors.to_locator``).

    Paths become ``file:``/``git:`` locators and GitHub links or ``owner/repo`` become
    ``github:`` locators, so one target never gets two ids from two spellings.
    """
    return to_locator(locator)


def infer_kind(locator: str) -> TargetKind:
    """A reasonable target kind from a locator; the caller can always say otherwise."""
    loc = locator.strip()
    if loc.startswith(("mcp:", "mingstreet:")):
        return TargetKind.MCP_RESOURCE
    if loc.startswith("github:"):
        return TargetKind.CODE_CHANGE if "/pull/" in loc else TargetKind.REPO
    if loc.startswith("git:"):
        return TargetKind.REPO
    if loc.startswith("file:"):
        loc = loc[len("file:") :]
    path = Path(loc).expanduser()
    try:
        if path.is_dir():
            return TargetKind.REPO if (path / ".git").exists() else TargetKind.DOCUMENT
        if path.is_file():
            return (
                TargetKind.DATASET
                if path.suffix.lower() in {".csv", ".parquet", ".json"}
                else TargetKind.DOCUMENT
            )
    except OSError:
        pass
    if _GITHUB.match(loc):
        return TargetKind.REPO
    if loc.startswith(("http://", "https://")):
        return TargetKind.DOCUMENT
    return TargetKind.OTHER


def resolve_target(
    store: Store,
    locator: str,
    *,
    kind: TargetKind | None = None,
    name: str | None = None,
    declared_intent: str | None = None,
    tags: list[str] | None = None,
    attributes: dict[str, object] | None = None,
) -> Target:
    """The stored target for ``kind`` and ``locator``, created or updated as needed."""
    locator = normalize_locator(locator)
    kind = kind or infer_kind(locator)
    target_id = Target.stable_id_for(kind, locator)
    for _ in range(5):
        existing = store.targets.get(target_id)
        if existing is None:
            attrs: dict[str, object] = dict(attributes or {})
            if tags:
                attrs["tags"] = list(tags)
            target = Target.create(
                kind, locator, name, declared_intent=declared_intent, attributes=attrs
            )
            try:
                return store.targets.add(target)
            except DuplicateRecordError:
                continue  # created concurrently; read it again
        update: dict[str, object] = {}
        if declared_intent and declared_intent != existing.declared_intent:
            update["declared_intent"] = declared_intent
        if name and name != existing.name:
            update["name"] = name
        new_attrs = dict(existing.attributes)
        if tags:
            new_attrs["tags"] = list(tags)
        if attributes:
            new_attrs.update(attributes)
        if new_attrs != existing.attributes:
            update["attributes"] = new_attrs
        if not update:
            return existing
        try:
            return store.targets.update(
                existing.model_copy(update={**update, "updated_at": utcnow()})
            )
        except VersionConflictError:
            continue
    raise VersionConflictError(f"target {target_id} kept changing")


def record_decision(
    store: Store,
    summary: str,
    *,
    decided_by: Actor,
    kind: DecisionKind = DecisionKind.OTHER,
    instrument: str | None = None,
    rationale: str | None = None,
    expected_outcome: str | None = None,
    horizon_end: datetime | None = None,
) -> tuple[Decision, Target]:
    """Store a decision the user is about to make and the target that reviews it."""
    locator = f"decision:{content_hash(summary + (instrument or ''))[7:23]}"
    decision = Decision(
        id=Decision.make_id(),
        kind=kind,
        summary=summary,
        rationale=rationale,
        decided_by=decided_by,
        instrument=instrument,
        expected_outcome=expected_outcome,
        horizon_end=horizon_end,
    )
    target = resolve_target(
        store,
        locator,
        kind=TargetKind.DECISION,
        name=(f"{instrument}: " if instrument else "") + summary[:200],
        declared_intent=summary,
    )
    decision = decision.model_copy(update={"target_id": target.id})
    store.decisions.add(decision)
    target = resolve_target(
        store, locator, kind=TargetKind.DECISION, attributes={"decision_id": decision.id}
    )
    return decision, target


def user_review_budget(store: Store) -> ReviewBudget:
    """The budget of a review the user starts (the CLI, Claude): the per-review cap in the
    settings next to ``store`` (``spend.per_review_usd``, ``questionme caps set review``).
    The default budget when the settings cannot be read (the review then fails with the
    settings error when it runs)."""
    from questionme.config.settings import SettingsError, load_settings

    try:
        cap = load_settings(store.path.parent).spend.per_review_usd
    except SettingsError:
        return ReviewBudget()
    return ReviewBudget(max_cost_usd=cap)


def create_review(
    store: Store,
    target: Target,
    *,
    requested_by: Actor,
    depth: ReviewDepth = ReviewDepth.STANDARD,
    angle: str | None = None,
    max_questions: int | None = None,
    budget: ReviewBudget | None = None,
    scope: ReviewScope | None = None,
    instance: str | None = None,
) -> Review:
    """A queued review. The job runner picks it up; nothing runs here.

    ``budget`` defaults to :class:`ReviewBudget`'s own; a review the user starts passes
    :func:`user_review_budget`, a scheduled one the scheduled-review budget. ``instance``
    names the one trade, pick or set of events a reused target is reviewed for
    (:attr:`Review.instance`)."""
    review = Review(
        id=Review.make_id(),
        target_id=target.id,
        requested_by=requested_by,
        depth=depth,
        angle=angle,
        instance=instance[:200] if instance else None,
        max_questions=max_questions,
        budget=budget or ReviewBudget(),
        scope=scope or ReviewScope(),
    )
    return store.reviews.add(review)


def cancel_review(store: Store, review_id: str) -> Review:
    for _ in range(5):
        review = store.reviews.get(review_id)
        if review is None:
            raise NotFoundError(tr("no review {id}", id=review_id))
        if review.status not in (ReviewStatus.QUEUED, ReviewStatus.RUNNING):
            return review
        try:
            return store.reviews.update(
                review.model_copy(
                    update={"status": ReviewStatus.CANCELLED, "finished_at": utcnow()}
                )
            )
        except VersionConflictError:
            continue
    raise VersionConflictError(f"review {review_id} kept changing")


# --------------------------------------------------------------------------------------
# Questions and responses
# --------------------------------------------------------------------------------------


def list_questions(
    store: Store,
    *,
    review_id: str | None = None,
    target_id: str | None = None,
    status: QuestionStatus | None = QuestionStatus.OPEN,
    limit: int = 50,
) -> list[Question]:
    filters: dict[str, Any] = {}
    if review_id:
        filters["review_id"] = review_id
    if target_id:
        filters["target_id"] = target_id
    if status is not None:
        filters["status"] = status
    questions = store.questions.find(order_by="created_at", descending=True, limit=500, **filters)
    if review_id:
        # A review also shows what it reopened and what it carried from earlier reviews.
        review = store.reviews.get(review_id)
        seen = {q.id for q in questions}
        extra = [
            *(review.reopened_question_ids if review else []),
            *(review.carried_question_ids if review else []),
        ]
        for qid in extra:
            q = store.questions.get(qid)
            if q is None or q.id in seen:
                continue
            if target_id and q.target_id != target_id:
                continue
            if status is not None and q.status is not status:
                continue
            seen.add(q.id)
            questions.append(q)
    from questionme.review.source_marks import source_first
    from questionme.schemas import SEVERITY_RANK

    # A source a review could not use comes first: it says what the others could not check.
    questions.sort(
        key=lambda q: (source_first(q), SEVERITY_RANK[q.severity], -q.created_at.timestamp())
    )
    return questions[:limit]


@dataclass
class RespondResult:
    response: Response
    question: Question
    applied: bool
    """True when the response changed the question (only the user's own responses can)."""
    follow_up: Question | None = None
    """The open follow-up a thumbs down opened (or the one already open)."""
    claim_id: str | None = None
    """The user-confirmed claim an answer or note became (context for the next review)."""
    notices: list[str] = field(default_factory=list)


def respond(
    store: Store,
    question_id: str,
    kind: ResponseKind,
    *,
    responder: Actor,
    note: str | None = None,
    reason: str | None = None,
    tags: list[str] | None = None,
    revision_of: str | None = None,
) -> RespondResult:
    """Store a response and, if it is the user's own, apply it to the question.

    A user's response also has memory effects (``memory.feedback``): thumbs down opens a
    follow-up, an answer or note becomes a user-confirmed claim. No response ever touches
    evidence.
    """
    from questionme.memory.feedback import FeedbackEffects, after_response

    for _ in range(5):
        question = store.questions.get(question_id)
        if question is None:
            raise NotFoundError(tr("no question {id}", id=question_id))
        response = Response(
            id=Response.make_id(),
            question_id=question.id,
            kind=kind,
            responder=responder,
            note=note,
            reason=reason if kind is ResponseKind.DISMISS else None,
            tags=tags or [],
            revision_of=revision_of,
        )
        updated = apply_response(question, response)
        effects = FeedbackEffects()
        try:
            with store.transaction():
                store.responses.add(response)
                if updated is not question:
                    updated = store.questions.update(updated)
                if not response.is_proposal:
                    effects = after_response(store, updated, response)
        except VersionConflictError:
            continue
        return RespondResult(
            response=response,
            question=updated,
            applied=updated is not question,
            follow_up=effects.follow_up,
            claim_id=effects.claim.id if effects.claim else None,
            notices=effects.notices,
        )
    raise VersionConflictError(f"question {question_id} kept changing")


def pending_proposals(store: Store, question_id: str | None = None) -> list[Response]:
    """Responses proposed by an assistant that the user has not accepted yet.

    A proposal made before the user's own latest response on that question is stale (the
    user has answered since), so it is left out, and only the newest proposal per question
    is kept.
    """
    filters: dict[str, Any] = {"responder_kind": ["assistant", "system", "scheduler", "ci"]}
    if question_id:
        filters["question_id"] = question_id
    proposals = store.responses.find(**filters)
    user_filters: dict[str, Any] = {"responder_kind": "user"}
    if question_id:
        user_filters["question_id"] = question_id
    accepted: set[str] = set()
    latest_mine: dict[str, datetime] = {}
    for r in store.responses.find(**user_filters):
        if r.revision_of is not None:
            accepted.add(r.revision_of)
        seen = latest_mine.get(r.question_id)
        if seen is None or r.created_at > seen:
            latest_mine[r.question_id] = r.created_at
    newest: dict[str, Response] = {}
    for p in proposals:
        if p.id in accepted:
            continue
        mine = latest_mine.get(p.question_id)
        if mine is not None and mine >= p.created_at:
            continue
        kept = newest.get(p.question_id)
        if kept is None or p.created_at >= kept.created_at:
            newest[p.question_id] = p
    return sorted(newest.values(), key=lambda p: p.created_at)


def withdraw_proposal(store: Store, proposal_id: str) -> bool:
    """Drop a proposal the user turned down, so it can never be accepted later."""
    proposal = store.responses.get(proposal_id)
    if proposal is None or not proposal.is_proposal:
        return False
    return store.responses.delete(proposal_id)


def accept_proposal(store: Store, proposal_id: str, *, user: Actor) -> RespondResult:
    """The user accepts an assistant's proposed response: it becomes the user's own."""
    if not user.is_user:
        raise PermissionError(tr("only the user can accept a proposal"))
    proposal = store.responses.get(proposal_id)
    if proposal is None:
        raise NotFoundError(tr("no response {id}", id=proposal_id))
    if not proposal.is_proposal:
        raise ValueError(tr("{id} is already the user's own response", id=proposal_id))
    return respond(
        store,
        proposal.question_id,
        proposal.kind,
        responder=user,
        note=proposal.note,
        reason=proposal.reason,
        tags=list(proposal.tags),
        revision_of=proposal.id,
    )


def os_user() -> str | None:
    try:
        import getpass

        return getpass.getuser()
    except (OSError, KeyError, ImportError):
        return None
