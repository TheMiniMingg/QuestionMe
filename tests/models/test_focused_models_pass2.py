"""Focused model-layer audit, pass 2 (2026-12-04): what the first pass did not look at."""

from __future__ import annotations

import asyncio
import re

import httpx2
import pytest
from pydantic import SecretStr

from questionme.models.base import Message, ModelRequest
from questionme.models.mock import MockProvider, MockReply
from questionme.models.openai_provider import OpenAICompatibleProvider, OpenAIProvider
from questionme.review.llm import ModelClient, StepError, StepOutput

from fakes import FAKE_OPENAI_KEY, mock_http


class Answer(StepOutput):
    answer: str


@pytest.mark.parametrize(
    ("stop_reason", "said"),
    [
        ("refusal", "declined to answer (refusal)"),
        ("content_filter", "declined to answer (content_filter)"),
        ("model_context_window_exceeded", "filled the model's context window"),
    ],
)
def test_a_refusal_or_a_full_context_fails_the_step_without_asking_again(
    stop_reason: str, said: str
) -> None:
    """These used to be read as invalid JSON and asked again with "that output was
    invalid", which cannot change a refusal or make the prompt fit, and paid for a call."""
    provider = MockProvider(responder=lambda _r: MockReply(text="", stop_reason=stop_reason))
    client = ModelClient(provider, "mock")
    with pytest.raises(StepError, match=re.escape(said)):
        asyncio.run(client.structured("frame", system="s", prompt="p", output=Answer))
    assert len(provider.calls) == 1


def test_a_cut_off_answer_is_still_asked_again_with_more_room() -> None:
    replies = iter(
        [MockReply(text='{"ans', stop_reason="max_tokens"), MockReply(data={"answer": "a"})]
    )
    provider = MockProvider(responder=lambda _r: next(replies))
    client = ModelClient(provider, "mock")
    out = asyncio.run(client.structured("frame", system="s", prompt="p", output=Answer))
    assert out.answer == "a"
    assert [c.max_tokens for c in provider.calls] == [client.max_tokens, 2 * client.max_tokens]


# -- OpenAI account ids sent to other companies' servers --------------------------------------


def _ok(request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 1,
            "model": "m",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "ok"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        },
    )


def test_openai_account_ids_go_only_to_openai(monkeypatch: pytest.MonkeyPatch) -> None:
    """The SDK fills ``OpenAI-Organization`` and ``OpenAI-Project`` from the environment, and
    sent them to DeepSeek, OpenRouter or a local server too."""
    monkeypatch.setenv("OPENAI_ORG_ID", "org-PRIVATE")
    monkeypatch.setenv("OPENAI_PROJECT_ID", "proj_PRIVATE")
    request = ModelRequest(
        model="deepseek-v4-pro", purpose="t", messages=[Message(role="user", content="hi")]
    )

    http, seen = mock_http(_ok)
    other = OpenAICompatibleProvider(
        None, base_url="https://api.deepseek.com", max_retries=0, http_client=http
    )
    asyncio.run(other.complete(request))
    assert "PRIVATE" not in str(dict(seen[0].headers))
    assert "openai-organization" not in seen[0].headers

    http, seen = mock_http(_ok)
    own = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    asyncio.run(own.complete(request))
    assert seen[0].headers["openai-organization"] == "org-PRIVATE"
    assert seen[0].headers["openai-project"] == "proj_PRIVATE"


# -- setup takes only the exams not passed yet ----------------------------------------------


def test_setup_takes_only_the_exams_not_passed_yet(monkeypatch: pytest.MonkeyPatch) -> None:
    """Setup used to start `exams run --yes` for every exam whenever one was missing, so
    running it again paid for every exam the model had already passed."""
    from questionme.config.settings import ModelChoice, ProviderKind, Settings
    from questionme.exams.standing import exam_version
    from questionme.onboarding import steps
    from questionme.packs.loader import load_packs
    from questionme.schemas import Domain, ExamResult
    from questionme.store import Store

    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5")
    )
    every = steps.exams_to_take(settings)
    pack = next(p for p in load_packs() if p.domain is Domain.DERIVATIVES)
    derivatives = pack.id
    assert derivatives in every
    with Store.open() as store:
        store.exam_results.add(
            ExamResult(
                id=ExamResult.make_id(),
                domain=Domain.DERIVATIVES,
                pack_ref=pack.ref,
                provider="anthropic",
                model="claude-opus-5-5",
                seed=7,
                items_total=every[derivatives],
                items_correct=every[derivatives],
                pass_threshold=0.8,
                passed=True,
                items_required=every[derivatives],
                exam_version=exam_version(pack.exam()),
            )
        )
    todo = steps.exams_to_take(settings)
    assert derivatives not in todo
    assert set(todo) == set(every) - {derivatives}

    started: list[list[str]] = []
    real_popen = steps.subprocess.Popen

    def popen(argv: list[str], **kwargs: object) -> object:
        if "exams" not in argv:
            return real_popen(argv, **kwargs)  # type: ignore[call-overload]
        started.append(argv)
        return None

    monkeypatch.setattr(steps.subprocess, "Popen", popen)
    steps.start_exams_in_background()
    argv = started[0]
    # Without pack ids, `exams run` takes only what each review model has not passed
    # (tests/interfaces/cli/test_examples_exams_cli.py checks that it skips the rest).
    assert argv[argv.index("run") + 1 :] == ["--yes"]
