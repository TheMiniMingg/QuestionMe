"""Every structured-output schema QuestionMe sends fits Anthropic's JSON Schema subset.

The API answers 400 to a schema outside the subset (an object without
``additionalProperties: false``, a length or range limit, a value with no type, ``oneOf``),
and the mock and every other test would never notice. The limits are from
https://platform.claude.com/docs/en/build-with-claude/structured-outputs (checked
2026-12-04): at most 24 optional parameters and 16 union-typed parameters per request.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import pytest
from pydantic import SecretStr

import questionme.review.packs as review_packs
import questionme.review.steps as review_steps
from questionme.exams.framework import answer_schema
from questionme.models.anthropic_provider import AnthropicProvider, anthropic_schema
from questionme.models.base import Message, ModelRequest
from questionme.packs.base import ExamItem
from questionme.present.build import PresentationOut
from questionme.review.llm import StepOutput

from fakes import FAKE_ANTHROPIC_KEY, anthropic_sse, mock_http

_UNSUPPORTED = {
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "multipleOf",
    "minLength",
    "maxLength",
    "maxItems",
    "uniqueItems",
    "pattern",
    "minProperties",
    "maxProperties",
    "oneOf",
    "not",
}
_TYPED = ("type", "anyOf", "allOf", "const", "enum", "$ref")


def _step_outputs() -> list[type[StepOutput]]:
    found: set[type[StepOutput]] = set()
    stack = list(StepOutput.__subclasses__())
    while stack:
        cls = stack.pop()
        found.add(cls)
        stack.extend(cls.__subclasses__())
    assert {c.__module__ for c in found} >= {review_steps.__name__, review_packs.__name__}
    return sorted(found, key=lambda c: c.__name__)


def anthropic_problems(schema: dict[str, Any]) -> list[str]:
    """What the API would refuse in ``schema`` (empty when it fits)."""
    problems: list[str] = []
    defs: dict[str, Any] = schema.get("$defs", {})
    optional = unions = 0

    def walk(node: Any, where: str, refs: tuple[str, ...]) -> None:
        nonlocal optional, unions
        if not isinstance(node, dict):
            return
        if "$ref" in node:
            name = str(node["$ref"]).rsplit("/", 1)[-1]
            if name in refs:
                problems.append(f"{where}: recursive $ref {name}")
                return
            walk(defs.get(name), f"{where}->{name}", (*refs, name))
            return
        for key in _UNSUPPORTED & set(node):
            problems.append(f"{where}: {key}")
        if not any(k in node for k in _TYPED):
            problems.append(f"{where}: no type")
        if "anyOf" in node and ({"type", "properties"} & set(node)):
            problems.append(f"{where}: anyOf beside type or properties")
        if node.get("minItems", 0) not in (0, 1):
            problems.append(f"{where}: minItems {node['minItems']}")
        if node.get("type") == "object" or "properties" in node:
            if node.get("additionalProperties") is not False:
                problems.append(f"{where}: object without additionalProperties false")
            if not node.get("properties"):
                problems.append(f"{where}: object with no keys (the API allows only {{}})")
            required = set(node.get("required", []))
            for name, sub in node.get("properties", {}).items():
                optional += name not in required
                unions += "anyOf" in sub or isinstance(sub.get("type"), list)
                walk(sub, f"{where}.{name}", refs)
        for key in ("anyOf", "allOf"):
            for i, sub in enumerate(node.get(key, [])):
                walk(sub, f"{where}.{key}[{i}]", refs)
        if isinstance(node.get("items"), dict):
            walk(node["items"], f"{where}[]", refs)

    walk(schema, "$", ())
    if optional > 24:
        problems.append(f"{optional} optional parameters (limit 24)")
    if unions > 16:
        problems.append(f"{unions} union-typed parameters (limit 16)")
    return problems


def test_the_checker_catches_what_the_api_refuses() -> None:
    raw = review_steps.QuestionsOut.model_json_schema()
    assert anthropic_problems(raw)  # pydantic's own schema would be refused


@pytest.mark.parametrize("output", _step_outputs(), ids=lambda c: c.__name__)
def test_every_review_step_schema_fits_after_rewriting(output: type[StepOutput]) -> None:
    assert anthropic_problems(anthropic_schema(output.model_json_schema())) == []


def test_exam_answer_schemas_fit_as_they_are() -> None:
    item = ExamItem.model_validate(
        {
            "id": "X-1",
            "family": "X",
            "prompt": "p",
            "expected": {
                "n": {"kind": "number", "value": 1},
                "c": {"kind": "choice", "value": "a", "options": ["a", "b"]},
                "f": {"kind": "flag", "value": True},
                "p": {"kind": "pick", "value": ["a"], "options": ["a", "b"]},
            },
        }
    )
    schema = answer_schema(item)
    assert anthropic_problems(schema) == []
    assert anthropic_problems(anthropic_schema(schema)) == []


def test_the_rewritten_schema_is_sent_and_the_answer_checked_against_the_original() -> None:
    schema = review_steps.QuestionsOut.model_json_schema()
    answer = {
        "questions": [
            {
                "hypothesis_id": "h1",
                "text": "Was the fill assumption checked?",
                "why_it_matters": "w",
                "what_would_resolve": "r",
                "presentation": {
                    "format": "table",
                    "request": json.dumps({"ref": "calc:1", "path": "outputs.rows"}),
                },
            }
        ]
    }
    http, seen = mock_http(lambda r: anthropic_sse(json.dumps(answer)))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    request = ModelRequest(
        model="claude-opus-5-5",
        purpose="test",
        messages=[Message(role="user", content="hello")],
        response_schema=schema,
    )
    out = asyncio.run(provider.complete(request))
    sent = json.loads(seen[0].content)["output_config"]["format"]["schema"]
    assert anthropic_problems(sent) == []
    assert out.parsed is not None
    parsed = review_steps.QuestionsOut.model_validate(out.parsed)
    presentation = parsed.questions[0].presentation
    assert presentation is not None
    assert presentation.request == {"ref": "calc:1", "path": "outputs.rows"}


def test_a_presentation_request_may_arrive_as_an_object_or_as_json_text() -> None:
    as_object = PresentationOut.model_validate({"format": "chart", "request": {"ref": "a"}})
    as_text = PresentationOut.model_validate({"format": "chart", "request": '{"ref": "a"}'})
    assert as_object.request == as_text.request == {"ref": "a"}
    broken = PresentationOut.model_validate({"format": "chart", "request": "{not json"})
    assert broken.request == "{not json"  # left for the format's handler to refuse


def test_a_schema_the_api_cannot_take_is_left_out_not_fatal() -> None:
    odd = {"type": "object", "properties": {"x": {"enum": [{"a": 1}]}}, "required": ["x"]}
    http, seen = mock_http(lambda r: anthropic_sse(json.dumps({"x": {"a": 1}})))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    request = ModelRequest(
        model="claude-opus-5-5",
        purpose="test",
        messages=[Message(role="user", content="hello")],
        response_schema=odd,
    )
    out = asyncio.run(provider.complete(request))
    assert out.parsed == {"x": {"a": 1}}
    assert "output_config" not in json.loads(seen[0].content)


def test_calc_inputs_survive_as_json_text() -> None:
    """``CallOut.inputs`` is a map with open keys: closed, Claude could only send ``{}``, and
    every calculation would run without inputs."""
    sent = anthropic_schema(review_steps.PlanOut.model_json_schema())
    inputs = sent["$defs"]["CallOut"]["properties"]["inputs"]
    assert {"type": "string"} in [{"type": v.get("type")} for v in inputs["anyOf"]]
    plan = review_steps.PlanOut.model_validate(
        {
            "calls": [
                {
                    "tool": "calc",
                    "function": "stats.wilson_interval",
                    "inputs": '{"successes": 7, "trials": 12}',
                }
            ]
        }
    )
    assert plan.calls[0].inputs == {"successes": 7, "trials": 12}
