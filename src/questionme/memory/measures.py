"""Success measures from memory (Roadmap v3, "Success measures and evaluation").

Reported as counts, not percentages, until there is enough history for rates to mean
something. Only the user's own responses and links count.

* **Caught before**: problems whose earlier question the user confirmed, out of problems
  where the user decided the link (a question, or none).
* **Lead time**: days from that question to the problem.
* **Time to act**: minutes from a question being asked to the user's first response.
* **Hit rate**: questions marked "!" or tagged ``changed_my_decision``, out of questions the
  user responded to.
* **Burden**: questions asked per problem caught.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from statistics import median
from typing import Any

from questionme.memory.problems import lead_time_days
from questionme.schemas import QualitySignal, Response, ResponseKind
from questionme.store import Store

CHANGED_MY_DECISION = "changed_my_decision"


def _since(created: datetime, since: datetime | None) -> bool:
    return since is None or created >= since


def measures(store: Store, *, since: datetime | None = None) -> dict[str, Any]:
    problems = [p for p in store.problems.find() if _since(p.occurred_at, since)]
    decided = [p for p in problems if p.link_decided]
    caught = [p for p in decided if p.link_confirmed]
    missed = [p for p in decided if p.no_earlier_question]
    proposed = [p for p in problems if p.earlier_question_id and not p.link_confirmed]
    leads = [d for p in caught if (d := lead_time_days(store, p)) is not None]

    questions = [q for q in store.questions.find() if _since(q.created_at, since)]
    asked_ids = {q.id for q in questions}
    first_user: dict[str, Response] = {}
    kinds: Counter[str] = Counter()
    dismiss_reasons: list[str] = []
    changed_decision: set[str] = set()
    for r in store.responses.find(responder_kind="user", order_by="created_at"):
        if r.question_id not in asked_ids:
            continue
        first_user.setdefault(r.question_id, r)
        kinds[r.kind.value] += 1
        if r.kind is ResponseKind.DISMISS and r.reason:
            dismiss_reasons.append(r.reason)
        if CHANGED_MY_DECISION in r.tags:
            changed_decision.add(r.question_id)
    by_id = {q.id: q for q in questions}
    minutes = [
        (r.created_at - by_id[qid].created_at).total_seconds() / 60 for qid, r in first_user.items()
    ]
    good = {q.id for q in questions if q.quality is QualitySignal.GOOD}
    hits = good | changed_decision
    caught_dismissed = 0
    for p in caught:
        q = store.questions.get(p.earlier_question_id or "")
        if q is not None and q.status.value == "dismissed":
            caught_dismissed += 1

    return {
        "since": since.isoformat() if since else None,
        "problems": {
            "logged": len(problems),
            "link_decided": len(decided),
            "caught_before": len(caught),
            "missed": len(missed),
            "awaiting_your_link": len(problems) - len(decided),
            "proposed_links": len(proposed),
            "caught_but_dismissed": caught_dismissed,
        },
        "lead_time_days": {
            "count": len(leads),
            "median": round(median(leads), 2) if leads else None,
            "min": min(leads) if leads else None,
            "max": max(leads) if leads else None,
        },
        "questions": {
            "asked": len(questions),
            "responded": len(first_user),
            "good_or_changed_decision": len(hits),
            "responses_by_kind": dict(sorted(kinds.items())),
            "reopened": sum(1 for q in questions if q.reopens),
            "follow_ups": sum(1 for q in questions if q.follow_up_of),
        },
        "time_to_act_minutes": {
            "count": len(minutes),
            "median": round(median(minutes), 1) if minutes else None,
        },
        "burden": {
            "questions_asked": len(questions),
            "problems_caught": len(caught),
            "questions_per_problem_caught": round(len(questions) / len(caught), 1)
            if caught
            else None,
        },
        "dismiss_reasons": dismiss_reasons[-20:],
    }
