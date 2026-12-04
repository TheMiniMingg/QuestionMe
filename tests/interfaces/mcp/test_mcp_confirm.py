"""Answering from Claude in one tap: the app's confirmation form (MCP elicitation).

The model can only propose a response. When the app can show the user a form, the server
asks there, and the user's click makes it their own response; without a form the response
stays a proposal the user accepts elsewhere.
"""

from __future__ import annotations

import json
from typing import Any

import anyio
from mcp import types
from mcp.shared.memory import create_connected_server_and_client_session

from questionme.interfaces.mcp_server import CONFIRMED_IN_APP, create_server
from questionme.review import service
from questionme.schemas import (
    ActorKind,
    QuestionStatus,
    ResponseKind,
    Severity,
    Target,
    TargetKind,
)
from questionme.store import Store
from schedule_fakes import finished_review


def payload(result: Any) -> dict[str, Any]:
    assert not result.isError, result.content
    if result.structuredContent is not None:
        data = result.structuredContent
        return data.get("result", data) if isinstance(data, dict) else data
    return json.loads(result.content[0].text)


def _question(store: Store) -> str:
    fake = Target.create(TargetKind.DOCUMENT, "file:/tmp/fake-thesis", "FAKE thesis")
    _, (q,) = finished_review(store, fake, severities=[Severity.HIGH])
    return q.id


def _call(store: Store, args: dict[str, Any], answer: Any | None) -> tuple[dict[str, Any], list]:
    shown: list[types.ElicitRequestParams] = []

    async def elicit(context: Any, params: types.ElicitRequestParams) -> Any:
        shown.append(params)
        return answer

    async def flow() -> dict[str, Any]:
        server = create_server(store, assistant_name="claude-code")
        callback = elicit if answer is not None else None
        async with create_connected_server_and_client_session(
            server, elicitation_callback=callback
        ) as client:
            return payload(await client.call_tool("respond", args))

    return anyio.run(flow), shown


def test_a_confirmed_tap_is_the_users_own_response_in_one_step() -> None:
    with Store.open() as store:
        qid = _question(store)
        out, shown = _call(
            store,
            {"question_id": qid, "response": "thumbs_up"},
            types.ElicitResult(action="accept", content={"confirm": True}),
        )
        assert len(shown) == 1
        message = shown[0].message
        assert "Addressed, nothing to do" in message
        assert "FAKE" in message or "Question:" in message
        assert out["applied"] is True
        assert "own response" in out["recorded_as"]
        mine = store.responses.require(out["response_id"])
        assert mine.responder.kind is ActorKind.USER
        assert CONFIRMED_IN_APP in mine.tags
        assert mine.revision_of is not None  # the assistant's proposal it confirms
        assert store.questions.require(qid).status is not QuestionStatus.OPEN


def test_a_dismissal_lets_the_user_edit_the_reason_in_the_form() -> None:
    with Store.open() as store:
        qid = _question(store)
        out, shown = _call(
            store,
            {"question_id": qid, "response": "dismiss", "reason": "Claude's guess"},
            types.ElicitResult(action="accept", content={"confirm": True, "reason": "Not mine"}),
        )
        schema = shown[0].requestedSchema
        assert schema["properties"]["reason"]["default"] == "Claude's guess"
        mine = store.responses.require(out["response_id"])
        assert mine.kind is ResponseKind.DISMISS
        assert mine.reason == "Not mine"
        assert store.questions.require(qid).status is QuestionStatus.DISMISSED


def test_declining_in_the_app_changes_nothing() -> None:
    with Store.open() as store:
        qid = _question(store)
        out, _ = _call(
            store,
            {"question_id": qid, "response": "thumbs_down"},
            types.ElicitResult(action="decline"),
        )
        assert out["applied"] is False
        assert "did not confirm" in out["user_declined"]
        assert store.questions.require(qid).status is QuestionStatus.OPEN
        # The refused proposal is gone, so "accept all" can never apply it later.
        assert service.pending_proposals(store, qid) == []


def test_unticking_confirm_changes_nothing() -> None:
    with Store.open() as store:
        qid = _question(store)
        out, _ = _call(
            store,
            {"question_id": qid, "response": "good_question"},
            types.ElicitResult(action="accept", content={"confirm": False}),
        )
        assert out["applied"] is False
        assert store.questions.require(qid).status is QuestionStatus.OPEN
        assert service.pending_proposals(store, qid) == []


def test_an_app_without_forms_gets_a_proposal_and_how_to_accept_it() -> None:
    with Store.open() as store:
        qid = _question(store)
        out, shown = _call(store, {"question_id": qid, "response": "thumbs_up"}, None)
        assert shown == []
        assert out["recorded_as"] == "proposal"
        assert "questionme open" in out["to_confirm"]
        assert store.questions.require(qid).status is QuestionStatus.OPEN


def test_the_form_is_in_the_users_language_and_what_claude_reads_stays_english(
    monkeypatch: Any,
) -> None:
    """The user reads the form, so it follows their language as set now; the tool result is
    for Claude and stays English (``questionme mcp`` sets English for the server)."""
    from questionme.i18n import EN, ENV_VAR, set_language, tr_in

    set_language(EN)
    monkeypatch.setenv(ENV_VAR, "zh-CN")
    with Store.open() as store:
        qid = _question(store)
        out, shown = _call(
            store,
            {"question_id": qid, "response": "dismiss", "reason": "too vague"},
            types.ElicitResult(action="accept", content={"confirm": True, "reason": "太笼统"}),
        )
    message = shown[0].message
    assert tr_in("zh-CN", "QuestionMe: record this as your answer?") in message
    assert tr_in("zh-CN", "Dismiss: a bad question") in message
    schema = json.dumps(shown[0].requestedSchema, ensure_ascii=False)
    assert tr_in("zh-CN", "Yes, dismiss it") in schema
    assert tr_in("zh-CN", "Why (optional)") in schema
    assert "own response" in out["recorded_as"]  # English for Claude
