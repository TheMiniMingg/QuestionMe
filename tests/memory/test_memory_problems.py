"""Problems: logged, linked to the earlier question that named them, and measured."""

from __future__ import annotations

from datetime import timedelta

import pytest

from questionme.memory.measures import measures
from questionme.memory.problems import (
    ProblemError,
    accept_link,
    lead_time_days,
    link_problem,
    log_problem,
)
from questionme.review import service
from questionme.schemas import Actor, ActorKind, Question, ResponseKind, utcnow
from questionme.store import Store

from factories import hypothesis, question, target

CLAUDE = Actor(kind=ActorKind.ASSISTANT, name="claude-code")
ME = Actor.user("me")


def asked(store: Store, days_ago: float = 10, text: str | None = None) -> Question:
    t = store.targets.get(target().id) or store.targets.add(target())
    h = store.hypotheses.add(hypothesis(t))
    q = question(t, hypothesis_id=h.id).model_copy(
        update={"created_at": utcnow() - timedelta(days=days_ago)}
    )
    if text:
        q = q.model_copy(update={"text": text})
    return store.questions.add(q)


def test_a_logged_problem_links_to_the_earlier_question_that_named_it() -> None:
    """Roadmap step 4 exit: a logged problem links to the earlier question that named it."""
    with Store.open() as store:
        q = asked(store, days_ago=10)
        unrelated = asked(store, days_ago=5, text="Is the options chain refreshed hourly?")
        p = log_problem(
            store,
            "Backtest used inputs before they were available",
            description="The earnings dates were published after the simulated decisions.",
            reported_by=ME,
            target_id=q.target_id,
        )
        assert q.id in p.suggested_question_ids
        assert p.suggested_question_ids[0] == q.id
        assert unrelated.id not in p.suggested_question_ids[:1]
        assert not p.link_decided

        linked = link_problem(store, p.id, by=ME, question_id=q.id)
        assert linked.link_confirmed
        lead = lead_time_days(store, linked)
        assert lead is not None
        assert 9.9 < lead < 10.1
        assert store.problems.find(earlier_question_id=q.id) == [linked]


def test_a_question_asked_after_the_problem_did_not_name_it_first() -> None:
    with Store.open() as store:
        late = asked(store, days_ago=1)
        with pytest.raises(ProblemError, match="after the problem surfaced"):
            log_problem(
                store,
                "FAKE problem",
                reported_by=ME,
                occurred_at=utcnow() - timedelta(days=3),
                earlier_question_id=late.id,
            )
        with pytest.raises(ProblemError, match="future"):
            log_problem(store, "FAKE", reported_by=ME, occurred_at=utcnow() + timedelta(days=1))


def test_an_assistant_link_is_a_proposal_until_the_user_accepts_it() -> None:
    with Store.open() as store:
        q = asked(store)
        p = log_problem(store, "FAKE fills", reported_by=CLAUDE, earlier_question_id=q.id)
        assert p.earlier_question_id == q.id
        assert not p.link_confirmed
        assert p.target_id == q.target_id  # taken from the question
        with pytest.raises(ProblemError, match="only the user"):
            log_problem(store, "FAKE", reported_by=CLAUDE, no_earlier_question=True)
        with pytest.raises(ProblemError, match="only the user"):
            link_problem(store, p.id, by=CLAUDE, none_named_it=True)
        with pytest.raises(ProblemError, match="only the user"):
            accept_link(store, p.id, user=CLAUDE)
        accepted = accept_link(store, p.id, user=ME)
        assert accepted.link_confirmed
        # Once the user decided, an assistant cannot change it.
        other = asked(store)
        with pytest.raises(ProblemError, match="already decided"):
            link_problem(store, p.id, by=CLAUDE, question_id=other.id)
        # The user can.
        assert link_problem(store, p.id, by=ME, none_named_it=True).no_earlier_question


def test_measures_count_caught_missed_and_time_to_act() -> None:
    with Store.open() as store:
        q1 = asked(store, days_ago=20)
        q2 = asked(store, days_ago=15)
        asked(store, days_ago=12)
        service.respond(store, q1.id, ResponseKind.GOOD_QUESTION, responder=ME)
        service.respond(
            store, q2.id, ResponseKind.THUMBS_UP, responder=ME, tags=["changed_my_decision"]
        )
        service.respond(store, q2.id, ResponseKind.DISMISS, responder=CLAUDE, reason="x")
        caught = log_problem(store, "FAKE one", reported_by=ME)
        link_problem(store, caught.id, by=ME, question_id=q1.id)
        log_problem(store, "FAKE two", reported_by=ME, no_earlier_question=True)
        log_problem(store, "FAKE three", reported_by=CLAUDE, earlier_question_id=q2.id)

        m = measures(store)
        assert m["problems"] == {
            "logged": 3,
            "link_decided": 2,
            "caught_before": 1,
            "missed": 1,
            "awaiting_your_link": 1,
            "proposed_links": 1,
            "caught_but_dismissed": 0,
        }
        assert m["lead_time_days"]["count"] == 1
        assert m["questions"]["asked"] == 3
        assert m["questions"]["responded"] == 2  # the assistant's proposal does not count
        assert m["questions"]["good_or_changed_decision"] == 2
        assert m["time_to_act_minutes"]["count"] == 2
        assert m["burden"]["questions_per_problem_caught"] == 3.0
        assert measures(store, since=utcnow() + timedelta(days=1))["problems"]["logged"] == 0
