"""MCP memory tools: log_problem and list_problems; respond stays a proposal."""

from __future__ import annotations

import json
from typing import Any

import anyio
from mcp.shared.memory import create_connected_server_and_client_session

from questionme.interfaces.mcp_server import create_server
from questionme.schemas import QuestionStatus
from questionme.store import Store

from factories import hypothesis, question, target


def payload(result: Any) -> dict[str, Any]:
    assert not result.isError, result.content
    if result.structuredContent is not None:
        data = result.structuredContent
        return data.get("result", data) if isinstance(data, dict) else data
    return json.loads(result.content[0].text)


def test_log_problem_suggests_and_proposes_but_never_confirms() -> None:
    with Store.open() as store:
        t = store.targets.add(target())
        h = store.hypotheses.add(hypothesis(t))
        q = store.questions.add(question(t, hypothesis_id=h.id))
        server = create_server(store, assistant_name="claude-code")

        async def flow() -> None:
            async with create_connected_server_and_client_session(server) as client:
                names = {tool.name for tool in (await client.list_tools()).tools}
                assert {"log_problem", "list_problems"} <= names
                logged = payload(
                    await client.call_tool(
                        "log_problem",
                        {
                            "title": "Inputs were not available before the decision",
                            "target": t.id,
                            "earlier_question_id": q.id,
                        },
                    )
                )
                assert "notice" in logged
                problem = logged["problem"]
                assert problem["link"] == "proposed, not yet confirmed by you"
                assert problem["to_confirm"].startswith("questionme problem accept")
                assert problem["maybe_named_by"][0]["id"] == q.id

                bad = await client.call_tool(
                    "log_problem", {"title": "x", "occurred_at": "not a date"}
                )
                assert "ISO 8601" in json.dumps(payload(bad))

                listed = payload(await client.call_tool("list_problems", {}))
                assert [p["id"] for p in listed["problems"]] == [problem["id"]]

                proposed = payload(
                    await client.call_tool(
                        "respond",
                        {
                            "question_id": q.id,
                            "response": "thumbs_down",
                            "tags": ["changed_my_decision"],
                        },
                    )
                )
                assert proposed["recorded_as"] == "proposal"
                assert "follow-up" in proposed["on_accept"]

        anyio.run(flow)
        stored = store.problems.require(next(iter(store.problems.find())).id)
        assert not stored.link_confirmed
        assert store.questions.require(q.id).status is QuestionStatus.OPEN
        assert store.questions.count(follow_up_of=q.id) == 0
