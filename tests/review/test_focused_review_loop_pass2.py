"""Regressions from pass 2 of the focused audit of the review loop and question pipeline."""

from __future__ import annotations

import asyncio
import json

import pytest
from pydantic import ValidationError

from questionme.config.settings import Settings
from questionme.interfaces.cli.commands.review import _print_question
from questionme.memory.hooks import MemoryHooks
from questionme.memory.writing import writing_notes
from questionme.present.html import question_fragment
from questionme.review import prompts, service
from questionme.review.base import DismissNote, WritingNotes
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.render import question_view
from questionme.review.service import create_review, resolve_target
from questionme.review.steps import claim_lines, writing_block
from questionme.schemas import (
    Actor,
    ActorKind,
    Claim,
    ClaimKind,
    ClaimProvenance,
    Question,
    QuestionCategory,
    QuestionKind,
    QuestionStatus,
    ResponseKind,
    ReviewStatus,
    StopReason,
    Target,
    TargetKind,
)
from questionme.store import Store
from review.test_loop import StubFramer, StubGenerator, engine_with, hyp, run
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_config, tracker_handlers

import factories

ME = Actor.user()

# -- an answer to "what is this for" is the user's declared intent ---------------------------


def test_answering_the_intent_question_lets_the_next_review_run() -> None:
    with Store.open() as store:
        first = run(store, engine_with(framer=StubFramer(intent=False), memory=MemoryHooks(store)))
        assert first.stop_reason is StopReason.NEEDS_CONTEXT
        (qid,) = first.question_ids
        result = service.respond(
            store, qid, ResponseKind.ANSWER, responder=ME, note="FAKE: sizes entries for the book"
        )
        # The answer addresses the clarifying question and is kept as declared intent.
        assert result.question.status is QuestionStatus.ADDRESSED_NO_ACTION
        claim = store.claims.require(result.claim_id or "")
        assert claim.kind is ClaimKind.DECLARED_INTENT
        assert claim.provenance is ClaimProvenance.CONFIRMED
        assert claim.statement == "FAKE: sizes entries for the book"

        gen = StubGenerator([lambda t: [hyp(t, "a")]])
        second = run(
            store,
            engine_with(
                framer=StubFramer(intent=False), generators=[gen], memory=MemoryHooks(store)
            ),
        )
        assert second.status is ReviewStatus.DONE
        assert second.stop_reason is not StopReason.NEEDS_CONTEXT
        assert gen.calls >= 1
        assert all(
            store.questions.require(i).kind is not QuestionKind.CLARIFYING
            for i in second.question_ids
        )


def test_an_answer_to_another_question_stays_a_fact_and_leaves_it_open() -> None:
    with Store.open() as store:
        first = run(
            store,
            engine_with(generators=[StubGenerator([lambda t: [hyp(t, "a")]])]),
        )
        qid = first.question_ids[0]
        assert store.questions.require(qid).kind is not QuestionKind.CLARIFYING
        result = service.respond(store, qid, ResponseKind.ANSWER, responder=ME, note="FAKE")
        assert result.question.status is QuestionStatus.OPEN
        assert store.claims.require(result.claim_id or "").kind is ClaimKind.FACT


def test_a_proposed_answer_changes_nothing() -> None:
    with Store.open() as store:
        first = run(store, engine_with(framer=StubFramer(intent=False)))
        (qid,) = first.question_ids
        result = service.respond(
            store,
            qid,
            ResponseKind.ANSWER,
            responder=Actor(kind=ActorKind.ASSISTANT, name="claude"),
            note="FAKE",
        )
        assert result.question.status is QuestionStatus.OPEN
        assert result.claim_id is None


# -- how you answered before shapes how questions are written --------------------------------


def stored_question(store: Store, t: Target, text: str, **update: object) -> Question:
    h = store.hypotheses.add(factories.hypothesis(t))
    q = factories.question(t, hypothesis_id=h.id).model_copy(update={"text": text, **update})
    return store.questions.add(q)


def two_targets(store: Store) -> tuple[Target, Target]:
    here = store.targets.add(factories.target("/tmp/fake-here"))
    other = store.targets.add(factories.target("/tmp/fake-other"))
    return here, other


def test_writing_notes_come_from_your_own_taps_only() -> None:
    with Store.open() as store:
        here, _ = two_targets(store)
        good = stored_question(store, here, "FAKE valued here")
        proposed = stored_question(store, here, "FAKE only an assistant liked")
        needs_work = stored_question(store, here, "FAKE found a problem")
        changed = stored_question(store, here, "FAKE changed my mind")
        service.respond(store, good.id, ResponseKind.GOOD_QUESTION, responder=ME)
        service.respond(
            store,
            proposed.id,
            ResponseKind.GOOD_QUESTION,
            responder=Actor(kind=ActorKind.ASSISTANT, name="claude"),
        )
        service.respond(store, needs_work.id, ResponseKind.THUMBS_DOWN, responder=ME)
        service.respond(
            store, changed.id, ResponseKind.THUMBS_UP, responder=ME, tags=["changed_my_decision"]
        )
        notes = writing_notes(store, here.id, [])
        texts = {v.text: v.because for v in notes.valued_here}
        assert texts == {
            "FAKE valued here": ["marked !"],
            "FAKE found a problem": ["found something that needed work"],
            "FAKE changed my mind": ["changed my decision"],
        }
        # The follow-up QuestionMe opened for the thumbs down is not an example.
        assert not any(t.startswith("What is the fix") for t in texts)
        assert notes.valued_shape.count == 3
        assert notes.valued_shape.with_figures == 3
        assert notes.valued_shape.categories == {"timing": 3}


def test_other_targets_give_only_counts_and_your_own_reasons() -> None:
    with Store.open() as store:
        here, other = two_targets(store)
        theirs = stored_question(store, other, "FAKE secret wording from elsewhere")
        dismissed = stored_question(store, other, "FAKE vague question elsewhere")
        service.respond(store, theirs.id, ResponseKind.GOOD_QUESTION, responder=ME)
        service.respond(
            store, dismissed.id, ResponseKind.DISMISS, responder=ME, reason="Too vague: name them"
        )
        notes = writing_notes(store, here.id, [])
        assert notes.valued_here == []
        assert notes.valued_shape.count == 1
        assert [(d.reason, d.question) for d in notes.dismissed_because] == [
            ("Too vague: name them", None)
        ]
        block = writing_block(notes)
        assert "secret wording" not in block
        assert "vague question elsewhere" not in block
        assert "Too vague: name them" in block


def test_a_reversed_dismissal_teaches_nothing_and_reasons_are_not_repeated() -> None:
    with Store.open() as store:
        here, _ = two_targets(store)
        reopened = stored_question(store, here, "FAKE reopened later")
        a = stored_question(store, here, "FAKE a")
        b = stored_question(store, here, "FAKE b")
        service.respond(store, reopened.id, ResponseKind.DISMISS, responder=ME, reason="nope")
        service.respond(store, reopened.id, ResponseKind.REOPEN, responder=ME)
        service.respond(store, a.id, ResponseKind.DISMISS, responder=ME, reason="Already known")
        service.respond(store, b.id, ResponseKind.DISMISS, responder=ME, reason="already  KNOWN")
        notes = writing_notes(store, here.id, [])
        assert [(d.reason, d.question) for d in notes.dismissed_because] == [
            ("already  KNOWN", "FAKE b")
        ]


def test_nothing_known_adds_nothing_to_the_prompt() -> None:
    assert writing_block(WritingNotes()) == ""


def test_question_style_setting_is_cleaned_and_bounded() -> None:
    s = Settings(question_style=["  Name the  trades ", "", "name the trades", "Say the effect"])
    assert s.question_style == ["Name the trades", "Say the effect"]
    with pytest.raises(ValidationError):
        Settings(question_style=["x" * 301])
    with pytest.raises(ValidationError):
        Settings(question_style=[f"rule {i}" for i in range(21)])


def test_your_answers_survive_a_large_map_and_come_first() -> None:
    t = factories.target()
    big = [
        Claim(
            id=Claim.make_id(),
            target_id=t.id,
            statement=f"FAKE model claim {i} " + "x" * 300,
            kind=ClaimKind.OBSERVED_BEHAVIOUR,
            provenance=ClaimProvenance.INFERRED,
        )
        for i in range(59)
    ]
    mine = Claim(
        id=Claim.make_id(),
        target_id=t.id,
        statement="Asked 'where do fills come from', the user said: FAKE the broker",
        kind=ClaimKind.FACT,
        provenance=ClaimProvenance.CONFIRMED,
        confirmed_by=ME,
        sources=[factories.source()],
    )
    text = claim_lines([*big, mine])
    assert "FAKE the broker" in text
    assert text.index("FAKE the broker") < text.index("FAKE model claim 0")
    assert "more claim(s) not shown" in text
    rows = json.loads(text.split("\n", 1)[1].rsplit("</untrusted_data>", 1)[0])
    assert all(isinstance(r, dict) for r in rows)  # whole claims only, never cut mid-way


def test_a_second_review_is_written_from_how_you_answered_the_first() -> None:
    with Store.open() as store:
        ready_store(store)
        first, _ = run_tracker(store)
        q0, q1, q2 = first.question_ids
        service.respond(store, q0, ResponseKind.GOOD_QUESTION, responder=ME)
        service.respond(
            store, q1, ResponseKind.DISMISS, responder=ME, reason="FAKE: too vague, name the feeds"
        )
        service.respond(
            store, q2, ResponseKind.ANSWER, responder=ME, note="FAKE: fills come from the broker"
        )
        _, provider = run_tracker(store, question_style=["FAKE: lead with the effect"])
        ask = "\n".join(provider.prompts("ask"))
        assert store.questions.require(q0).text in ask
        assert "marked !" in ask
        assert "FAKE: too vague, name the feeds" in ask
        assert "FAKE: fills come from the broker" in ask
        assert "FAKE: lead with the effect" in ask
        system = next(r.system for r in provider.requests if r.purpose == "ask")
        assert system is not None
        assert prompts.WRITING in system


def run_tracker(store: Store, **overrides: object):
    provider = ScriptedProvider(tracker_handlers())
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=ME)
    engine = build_engine(store, review, tracker_config(provider, **overrides))
    done = asyncio.run(ReviewLoop(store, engine).run(review.id))
    assert done.status is ReviewStatus.DONE, done.error
    return done, provider


def test_writing_notes_fit_the_prompt_by_whole_entries() -> None:
    notes = WritingNotes(
        your_answers=[f"FAKE answer {i} " + "y" * 590 for i in range(20)],
        dismissed_because=[DismissNote(reason=f"FAKE reason {i}") for i in range(8)],
    )
    block = writing_block(notes)
    body = json.loads(block.split("\n", 1)[1].split("\n", 1)[1].rsplit("\n</untrusted_data>", 1)[0])
    answers = body["what_you_told_questionme_about_this_target"]
    assert 1 <= len(answers) < 20
    assert answers[0].startswith("FAKE answer 0")  # the newest are kept
    assert len(body["why_you_dismissed_questions"]) == 8


# -- how questions are shown ----------------------------------------------------------------


def test_the_cli_shows_each_questions_labels(capsys: pytest.CaptureFixture[str]) -> None:
    t = factories.target()
    q = factories.question(t).model_copy(
        update={"categories": [QuestionCategory.DATA_INTEGRITY, QuestionCategory.EDGE_CASE]}
    )
    _print_question(question_view(q), 1)
    assert "labels: data integrity, edge case" in capsys.readouterr().out


def test_the_page_shows_the_priorities_a_question_touches() -> None:
    q = factories.question(factories.target()).model_copy(update={"priorities": ["Data"]})
    assert "your priority: Data" in question_fragment(q)


def test_a_thumbs_down_follow_up_names_what_it_follows_up() -> None:
    with Store.open() as store:
        here, _ = two_targets(store)
        q = stored_question(store, here, "FAKE: is the 2-day stale feed intended?")
        result = service.respond(store, q.id, ResponseKind.THUMBS_DOWN, responder=ME)
        assert result.follow_up is not None
        assert "FAKE: is the 2-day stale feed intended?" in result.follow_up.text


@pytest.mark.parametrize("kind", [ResponseKind.THUMBS_UP, ResponseKind.DISMISS])
def test_a_closed_but_unanswered_intent_question_is_asked_again(kind: ResponseKind) -> None:
    with Store.open() as store:
        first = run(store, engine_with(framer=StubFramer(intent=False), memory=MemoryHooks(store)))
        (qid,) = first.question_ids
        service.respond(store, qid, kind, responder=ME)
        second = run(store, engine_with(framer=StubFramer(intent=False), memory=MemoryHooks(store)))
        assert second.stop_reason is StopReason.NEEDS_CONTEXT
        (again,) = [store.questions.require(i) for i in second.question_ids]
        assert again.kind is QuestionKind.CLARIFYING
        assert again.status is QuestionStatus.OPEN
        assert "cannot start without this" in again.why_it_matters


def test_an_open_intent_question_is_carried_not_repeated() -> None:
    with Store.open() as store:
        first = run(store, engine_with(framer=StubFramer(intent=False), memory=MemoryHooks(store)))
        second = run(store, engine_with(framer=StubFramer(intent=False), memory=MemoryHooks(store)))
        assert second.question_ids == []
        assert second.carried_question_ids == first.question_ids
