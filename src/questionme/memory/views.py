"""Structured views of problems for the MCP server and the CLI (data, not instructions)."""

from __future__ import annotations

from typing import Any

from questionme.i18n import N_, tr
from questionme.memory.problems import lead_time_days
from questionme.review.untrusted import clean
from questionme.schemas import Problem
from questionme.store import Store


def problem_view(store: Store, p: Problem) -> dict[str, Any]:
    view: dict[str, Any] = {
        "id": p.id,
        "title": clean(p.title),
        "description": clean(p.description) if p.description else None,
        "occurred_at": p.occurred_at.isoformat(),
        "severity": p.severity.value,
        "target_id": p.target_id,
        "reported_by": p.reported_by.kind.value,
        "tags": list(p.tags),
    }
    if p.link_confirmed:
        view["named_by"] = {
            "question_id": p.earlier_question_id,
            "lead_time_days": lead_time_days(store, p),
        }
        view["link"] = N_("confirmed by you")
    elif p.no_earlier_question:
        view["link"] = N_("you said no earlier question named it")
    elif p.earlier_question_id:
        view["link"] = N_("proposed, not yet confirmed by you")
        view["proposed_question_id"] = p.earlier_question_id
        view["to_confirm"] = f"questionme problem accept {p.id}"
    else:
        view["link"] = N_("not decided yet")
        view["to_decide"] = tr(
            "questionme problem link {id} <question id>, or questionme problem link {id} --none",
            id=p.id,
        )
    if p.suggested_question_ids:
        suggestions = []
        for qid in p.suggested_question_ids:
            q = store.questions.get(qid)
            if q is not None:
                suggestions.append(
                    {"id": q.id, "text": clean(q.text), "asked_at": q.created_at.isoformat()}
                )
        view["maybe_named_by"] = suggestions
    return view
