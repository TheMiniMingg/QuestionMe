"""A whole review through the real Anthropic adapter, on canned HTTP replies.

The scripted model answers as usual, but every call goes through ``AnthropicProvider`` and
an HTTP transport that refuses (with the API's 400) any structured-output schema outside
the subset the API takes, and returns the answer the way the API would: a free-form
presentation request comes back as JSON text. Before sweep 4, every review step on Claude
was refused this way, and only exams worked.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

import httpx2
from pydantic import SecretStr

from models.test_anthropic_schema import anthropic_problems
from questionme.models.anthropic_provider import AnthropicProvider
from questionme.models.base import ModelRequest, ModelResponse, Pricing
from questionme.schemas import ExamResult, ReviewStatus
from questionme.store import Store
from review.test_presentations_in_loop import FILLS_REF
from review.test_thin_slice import run_tracker
from review_fakes import EXACT_MODEL, ScriptedProvider, prompt_of, ready_store, tracker_handlers

from fakes import FAKE_ANTHROPIC_KEY, anthropic_sse


def conform(value: Any, schema: dict[str, Any], defs: dict[str, Any]) -> Any:
    """``value`` as the API's grammar would let the model write it: a field the schema says
    is a string comes back as JSON text, and an object keeps only its listed keys."""
    if "$ref" in schema:
        return conform(value, defs[schema["$ref"].rsplit("/", 1)[-1]], defs)
    if "anyOf" in schema:
        if value is None:
            return None
        options = [o for o in schema["anyOf"] if o.get("type") != "null"]
        typed = next((o for o in options if _fits(value, o, defs)), options[0])
        return conform(value, typed, defs)
    kind = schema.get("type")
    if kind == "string" and not isinstance(value, str):
        return json.dumps(value)
    if kind == "object" and isinstance(value, dict):
        props = schema.get("properties", {})
        return {k: conform(v, props[k], defs) for k, v in value.items() if k in props}
    if kind == "array" and isinstance(value, list):
        return [conform(v, schema.get("items", {}), defs) for v in value]
    return value


def _fits(value: Any, schema: dict[str, Any], defs: dict[str, Any]) -> bool:
    if "$ref" in schema:
        schema = defs[schema["$ref"].rsplit("/", 1)[-1]]
    kind = schema.get("type")
    return {
        "object": isinstance(value, dict) and bool(schema.get("properties")),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
    }.get(str(kind), False)


class AnthropicOverHttp:
    """The scripted answers, served through the Anthropic adapter and a strict fake API."""

    def __init__(self, scripted: ScriptedProvider) -> None:
        self.scripted = scripted
        self.refused: list[str] = []
        self.calls = 0

    @property
    def name(self) -> str:
        return "anthropic"

    def pricing(self, model: str) -> Pricing | None:
        return Pricing(input_per_mtok=Decimal(1), output_per_mtok=Decimal(5))

    async def complete(self, request: ModelRequest) -> ModelResponse:
        scripted = await self.scripted.complete(request)
        answer: Any = json.loads(scripted.text)

        def handler(http_request: httpx2.Request) -> httpx2.Response:
            self.calls += 1
            body = json.loads(http_request.content)
            schema = body.get("output_config", {}).get("format", {}).get("schema")
            problems = anthropic_problems(schema) if schema is not None else []
            if problems:
                self.refused.append(f"{request.purpose}: {problems[:3]}")
                return httpx2.Response(
                    400,
                    json={
                        "type": "error",
                        "error": {"type": "invalid_request_error", "message": problems[0]},
                    },
                )
            shaped = conform(answer, schema, schema.get("$defs", {})) if schema else answer
            return anthropic_sse(json.dumps(shaped), model=EXACT_MODEL)

        http = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
        provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
        return await provider.complete(request)


def test_a_review_on_claude_is_not_refused_and_keeps_its_presentations() -> None:
    handlers = tracker_handlers()
    ask = handlers["ask"]

    def ask_with_a_table(r: ModelRequest) -> dict[str, Any]:
        out = json.loads(json.dumps(ask(r)))
        fills = FILLS_REF.search(prompt_of(r))
        if fills and out["questions"]:
            out["questions"][0]["presentation"] = {
                "format": "table",
                "title": "How fills are priced",
                "mark_note": "the price source",
                "request": {
                    "ref": fills.group(1),
                    "path": "data.fills",
                    "highlight": [{"row": 0, "column": "price_source"}],
                },
            }
        return out

    handlers["ask"] = ask_with_a_table
    wire = AnthropicOverHttp(ScriptedProvider(handlers))
    with Store.open() as store:
        ready_store(store)
        for result in store.exam_results.find():
            store.exam_results.add(
                result.model_copy(update={"id": ExamResult.make_id(), "provider": "anthropic"})
            )
        review, engine = run_tracker(store, wire)  # type: ignore[arg-type]
        assert engine.toolbox is not None
        calc_runs = [r for r in engine.toolbox.calc_results.values() if r.ok]
        assert wire.refused == []
        assert review.status is ReviewStatus.DONE, review.error
        assert {r.purpose for r in wire.scripted.requests} >= {"frame", "hypothesize", "ask"}
        questions = [store.questions.require(i) for i in review.question_ids]
    assert questions
    assert any(q.presentation is not None and q.presentation.format == "table" for q in questions)
    assert calc_runs, "a calculation ran with the inputs the model gave"
