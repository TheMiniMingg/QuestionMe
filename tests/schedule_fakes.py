"""Fakes for scheduler tests: a Mingstreet-shaped fetcher and finished reviews.

Generated data only; tickers start with FAKE-like names and nothing here is real.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import jsonschema

from questionme.connectors.base import ConnectorError, FetchedItem
from questionme.connectors.mcp_client import parse_mcp_locator
from questionme.schemas import (
    Actor,
    ActorKind,
    Question,
    Review,
    ReviewStatus,
    Severity,
    SourceKind,
    SourceRef,
    StopReason,
    Target,
)
from questionme.store import Store

import factories

AS_OF = "2026-12-03T16:10:00.000Z"

#: The live server's input limits for the tools QuestionMe calls with arguments.
TOOL_INPUTS: dict[str, Any] = {
    k: v
    for k, v in json.loads(
        (Path(__file__).parent / "fixtures" / "mingstreet" / "tool_inputs.json").read_text()
    ).items()
    if not k.startswith("_")
}


def check_arguments(tool: str, args: dict[str, Any]) -> None:
    """Refuse arguments the real Mingstreet server refuses (its ``INVALID_INPUT``)."""
    schema = TOOL_INPUTS.get(tool)
    if schema is None:
        return
    try:
        jsonschema.validate(args, schema)
    except jsonschema.ValidationError as exc:
        path = ".".join(str(p) for p in exc.absolute_path) or "arguments"
        raise ConnectorError(f"INVALID_INPUT {path!r}: {exc.message}") from None


class FakeSource:
    """Answers ``mcp:mingstreet/<tool>?...`` locators from per-tool handlers."""

    def __init__(
        self,
        handlers: dict[str, Callable[[dict[str, Any]], Any]] | None = None,
        *,
        as_of: str = AS_OF,
    ) -> None:
        self.handlers = dict(handlers or {})
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.as_of = as_of

    async def __call__(self, locator: str) -> FetchedItem:
        assert locator.startswith("mcp:mingstreet/"), locator
        parsed = parse_mcp_locator(locator)
        tool, args = str(parsed.tool), dict(parsed.arguments or {})
        self.calls.append((tool, args))
        check_arguments(tool, args)
        handler = self.handlers.get(tool)
        if handler is None:
            raise ConnectorError(f"fake has no {tool}")
        results = handler(args)
        return FetchedItem(
            source=SourceRef(
                kind=SourceKind.MCP_TOOL, locator=locator, as_of=datetime.fromisoformat(self.as_of)
            ),
            data={"tool": tool, "as_of": self.as_of, "warnings": [], "results": results},
        )

    def tools(self) -> list[str]:
        return [t for t, _ in self.calls]


def scheduler_actor() -> Actor:
    return Actor(kind=ActorKind.SCHEDULER, name="questionme-scheduler")


def finished_review(
    store: Store,
    target: Target,
    *,
    severities: list[Severity],
    backed: bool = True,
    requested_by: Actor | None = None,
    status: ReviewStatus = ReviewStatus.DONE,
) -> tuple[Review, list[Question]]:
    """A review that has finished with one question per severity."""
    if store.targets.get(target.id) is None:
        store.targets.add(target)
    questions = []
    for sev in severities:
        ev = store.evidence.add(factories.evidence(target))
        h = store.hypotheses.add(factories.hypothesis(target))
        q = factories.question(target, [ev.id] if backed else None, hypothesis_id=h.id)
        q = q.model_copy(
            update={"severity": sev, "text": f"FAKE {sev.value} question {q.id[-6:]}?"}
        )
        store.questions.add(q)
        questions.append(q)
    review = Review(
        id=Review.make_id(),
        target_id=target.id,
        requested_by=requested_by or scheduler_actor(),
        status=status,
        stop_reason=StopReason.NO_MATERIAL_CHANGE if status is ReviewStatus.DONE else None,
        finished_at=datetime.now(UTC),
        error="boom" if status is ReviewStatus.FAILED else None,
        question_ids=[q.id for q in questions],
    )
    store.reviews.add(review)
    for q in questions:
        store.questions.update(
            store.questions.require(q.id).model_copy(update={"review_id": review.id})
        )
    return review, [store.questions.require(q.id) for q in questions]
