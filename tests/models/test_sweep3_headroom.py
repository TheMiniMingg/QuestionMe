"""Sweep 3: thinking models count their thinking against max_tokens, so a cut-off answer is
retried with more room rather than failing a review step or an exam item; OpenAI reasoning
models get no temperature."""

from __future__ import annotations

import asyncio
import json

from pydantic import SecretStr

from questionme.models.base import EXAM_MAX_TOKENS, STEP_MAX_TOKENS, ModelRequest
from questionme.models.mock import MockProvider, MockReply
from questionme.models.openai_provider import OpenAICompatibleProvider, OpenAIProvider
from questionme.review.llm import ModelClient, StepOutput

from fakes import FAKE_OPENAI_KEY, mock_http, openai_completion


class Answer(StepOutput):
    answer: str


def cut_then_whole(request: ModelRequest) -> MockReply:
    if request.max_tokens <= STEP_MAX_TOKENS:
        return MockReply(text='{"answ', stop_reason="max_tokens")
    return MockReply(data={"answer": "done"})


def test_a_cut_off_step_is_asked_again_with_more_room() -> None:
    provider = MockProvider(responder=cut_then_whole)
    client = ModelClient(provider, "mock")
    out = asyncio.run(client.structured("ask", system="s", prompt="p", output=Answer))
    assert out.answer == "done"
    assert [c.max_tokens for c in provider.calls] == [STEP_MAX_TOKENS, 2 * STEP_MAX_TOKENS]
    assert all("invalid" not in c.messages[-1].content for c in provider.calls)


def test_step_and_exam_room_fits_thinking() -> None:
    assert STEP_MAX_TOKENS >= 8192
    assert EXAM_MAX_TOKENS >= 8192


def test_a_cut_off_exam_answer_is_asked_again_not_graded_on_the_cut() -> None:
    from questionme.exams.framework import build_exam
    from questionme.exams.runner import run_exam
    from questionme.packs.loader import load_packs

    exam = next(e for e in (build_exam(p) for p in load_packs()) if e is not None)

    def responder(request: ModelRequest) -> MockReply:
        if request.max_tokens <= EXAM_MAX_TOKENS:
            return MockReply(text="", stop_reason="max_tokens")
        return MockReply(text="{}")

    provider = MockProvider(responder=responder)
    run = asyncio.run(run_exam(exam, provider, "mock", seed=7, n=1))
    assert [c.max_tokens for c in provider.calls] == [EXAM_MAX_TOKENS, 2 * EXAM_MAX_TOKENS]
    assert len(run.grades) == 1
    assert len(run.cost_records) == 2, "both calls are paid for and recorded"


def test_openai_reasoning_models_get_no_temperature() -> None:
    for model, sent in (("gpt-6.2-sol", False), ("o4-mini", False), ("gpt-4.1", True)):
        http, seen = mock_http(lambda r: openai_completion("ok"))
        provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
        request = ModelRequest(
            model=model,
            purpose="t",
            messages=[{"role": "user", "content": "hi"}],  # type: ignore[list-item]
            temperature=0,
        )
        asyncio.run(provider.complete(request))
        assert ("temperature" in json.loads(seen[0].content)) is sent, model

    http, seen = mock_http(lambda r: openai_completion("ok"))
    local = OpenAICompatibleProvider(
        SecretStr("x"), base_url="http://localhost:11434/v1", max_retries=0, http_client=http
    )
    asyncio.run(
        local.complete(
            ModelRequest(
                model="gpt-oss-6",
                purpose="t",
                messages=[{"role": "user", "content": "hi"}],  # type: ignore[list-item]
                temperature=0,
            )
        )
    )
    assert json.loads(seen[0].content)["temperature"] == 0
