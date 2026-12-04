from __future__ import annotations

from decimal import Decimal

import pytest
from pydantic import BaseModel, ValidationError

from questionme.schemas import (
    DOMAIN_BY_NUMBER,
    DOMAIN_INFO,
    DOMAIN_NUMBER,
    DOMAIN_WAVE,
    RECORD_TYPES,
    Actor,
    ActorKind,
    BudgetUsage,
    Claim,
    ClaimKind,
    ClaimProvenance,
    Domain,
    Evidence,
    EvidenceStatus,
    ExamResult,
    Figure,
    Finding,
    Hypothesis,
    HypothesisStatus,
    QualitySignal,
    Question,
    QuestionKind,
    QuestionProvenance,
    QuestionStatus,
    Response,
    ResponseKind,
    Review,
    ReviewBudget,
    ReviewStatus,
    SourceKind,
    SourceRef,
    StopReason,
    Target,
    TargetKind,
    Verification,
    VerificationMethod,
    apply_response,
)

from factories import evidence, finding, hypothesis, one_of_each, question, response, review, target


def test_every_record_type_has_a_factory_and_round_trips_through_json() -> None:
    records = one_of_each()
    assert {type(r) for r in records} == set(RECORD_TYPES)
    for record in records:
        again = type(record).model_validate_json(record.model_dump_json())
        assert again == record


def test_ids_carry_their_type_prefix() -> None:
    t = target()
    assert t.id.startswith("tgt_")
    with pytest.raises(ValidationError, match="must start with 'qst_'"):
        Question.model_validate({**question(t).model_dump(), "id": t.id})


def test_target_ids_are_stable_for_the_same_thing() -> None:
    a = Target.create(TargetKind.REPO, "/work/engine/")
    b = Target.create(TargetKind.REPO, "/work/engine")
    c = Target.create(TargetKind.DOCUMENT, "/work/engine")
    assert a.id == b.id
    assert a.id != c.id


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ValidationError):
        Target.model_validate({**target().model_dump(), "surprise": 1})


def test_sources_are_untrusted_by_default_and_model_text_never_trusted() -> None:
    assert SourceRef(kind=SourceKind.URL, locator="https://example.com").untrusted
    with pytest.raises(ValidationError, match="never be marked trusted"):
        SourceRef(kind=SourceKind.MODEL, locator="generate", untrusted=False)


def test_sourced_claim_needs_a_source() -> None:
    with pytest.raises(ValidationError, match="at least one source"):
        Claim(
            id=Claim.make_id(),
            target_id=target().id,
            statement="x",
            kind=ClaimKind.FACT,
            provenance=ClaimProvenance.SOURCED,
        )


@pytest.mark.parametrize("kind", [ActorKind.ASSISTANT, ActorKind.SYSTEM])
def test_only_the_user_confirms_claims(kind: ActorKind) -> None:
    with pytest.raises(ValidationError, match="only the user"):
        Claim(
            id=Claim.make_id(),
            target_id=target().id,
            statement="x",
            kind=ClaimKind.FACT,
            provenance=ClaimProvenance.CONFIRMED,
            confirmed_by=Actor(kind=kind),
        )


def test_evidence_cannot_be_supported_without_a_verification() -> None:
    with pytest.raises(ValidationError, match="with a verification"):
        Evidence(
            id=Evidence.make_id(),
            target_id=target().id,
            summary="x",
            status=EvidenceStatus.SUPPORTED,
        )


@pytest.mark.parametrize("kind", [ActorKind.USER, ActorKind.ASSISTANT])
def test_no_tap_is_a_verification(kind: ActorKind) -> None:
    with pytest.raises(ValidationError, match="never by a tap"):
        Verification(
            method=VerificationMethod.TOOL,
            check_ref="x",
            scope="y",
            performed_by=Actor(kind=kind),
        )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            {"hypothetical_premise": None, "evidence_ids": []},
            "evidence or an explicit hypothetical",
        ),
        ({"hypothesis_id": None}, "link to an unresolved hypothesis"),
        ({"checked": []}, "list what QuestionMe checked"),
    ],
)
def test_substantive_questions_must_be_grounded(change: dict[str, object], message: str) -> None:
    base = question(target()).model_dump()
    base.update(change)
    with pytest.raises(ValidationError, match=message):
        Question.model_validate(base)
    base["kind"] = QuestionKind.CLARIFYING
    assert Question.model_validate(base).kind is QuestionKind.CLARIFYING


def test_every_question_says_why_its_tools_could_not_answer() -> None:
    base = question(target()).model_dump()
    base["why_tools_cannot_answer"] = ""
    with pytest.raises(ValidationError):
        Question.model_validate(base)


def test_settled_hypotheses_need_evidence_and_unresolved_ones_a_reason() -> None:
    t = target()
    with pytest.raises(ValidationError, match="must link the evidence"):
        hypothesis(t, HypothesisStatus.SUPPORTED)
    with pytest.raises(ValidationError, match="why the tools could not"):
        Hypothesis.model_validate({**hypothesis(t).model_dump(), "resolution_note": None})
    assert hypothesis(t, HypothesisStatus.OPEN).status is HypothesisStatus.OPEN


def test_findings_are_settled_hypotheses_with_evidence() -> None:
    t = target()
    h = hypothesis(t, HypothesisStatus.REFUTED, ["evd_0123456789abcdef"])
    f = finding(t, h, "evd_0123456789abcdef")
    with pytest.raises(ValidationError, match="supported or refuted"):
        Finding.model_validate({**f.model_dump(), "outcome": HypothesisStatus.UNRESOLVED})
    with pytest.raises(ValidationError):
        Finding.model_validate({**f.model_dump(), "evidence_ids": []})


def test_finished_reviews_record_why_the_loop_stopped() -> None:
    r = review(target())
    with pytest.raises(ValidationError, match="why the loop stopped"):
        Review.model_validate({**r.model_dump(), "status": ReviewStatus.DONE})
    done = Review.model_validate(
        {**r.model_dump(), "status": ReviewStatus.DONE, "stop_reason": StopReason.BUDGET}
    )
    assert done.stop_reason is StopReason.BUDGET


def test_budget_usage_adds_and_compares() -> None:
    budget = ReviewBudget(max_tool_calls=10, max_seconds=60, max_cost_usd=Decimal("1"))
    a = BudgetUsage(tool_calls=4, seconds=10, cost_usd=Decimal("0.4"))
    assert not a.exceeds(budget)
    assert (a + a + a).exceeds(budget)
    assert BudgetUsage(cost_usd=Decimal("1.00")).exceeds(budget)


def test_figures_must_cite_a_calculation() -> None:
    with pytest.raises(ValidationError):
        Figure(label="delta", value="0.42", calc_ref="model said so")


def test_pack_refs_must_be_versioned() -> None:
    with pytest.raises(ValidationError, match="pack_id@"):
        QuestionProvenance(provider="mock", model="m", pack_refs=["derivatives"])


def test_user_taps_change_status_and_assistant_taps_only_propose() -> None:
    t = target()
    q = question(t, [evidence(t).id])
    proposal = response(q, ResponseKind.THUMBS_DOWN, user=False)
    assert proposal.is_proposal
    assert apply_response(q, proposal) == q

    down = apply_response(q, response(q, ResponseKind.THUMBS_DOWN))
    assert down.status is QuestionStatus.ADDRESSED_NEEDS_WORK
    up = apply_response(q, response(q, ResponseKind.THUMBS_UP))
    assert up.status is QuestionStatus.ADDRESSED_NO_ACTION
    good = apply_response(q, response(q, ResponseKind.GOOD_QUESTION))
    assert good.quality is QualitySignal.GOOD
    assert good.status is QuestionStatus.OPEN
    dismissed = apply_response(q, response(q, ResponseKind.DISMISS))
    assert dismissed.status is QuestionStatus.DISMISSED


def test_apply_response_rejects_a_response_for_another_question() -> None:
    t = target()
    q1, q2 = question(t), question(t)
    with pytest.raises(ValueError, match="different question"):
        apply_response(q1, response(q2))


def test_responses_are_immutable_and_shaped() -> None:
    q = question(target())
    r = response(q)
    with pytest.raises(ValidationError):
        r.note = "changed"  # pyright: ignore[reportAttributeAccessIssue]
    with pytest.raises(ValidationError, match="only for dismiss"):
        Response(
            id=Response.make_id(),
            question_id=q.id,
            kind=ResponseKind.THUMBS_UP,
            responder=Actor.user(),
            reason="nope",
        )
    with pytest.raises(ValidationError, match="needs a note"):
        Response(
            id=Response.make_id(),
            question_id=q.id,
            kind=ResponseKind.ANSWER,
            responder=Actor.user(),
        )


def test_exam_result_pass_flag_must_match_score() -> None:
    with pytest.raises(ValidationError, match="passed must equal"):
        ExamResult(
            id=ExamResult.make_id(),
            domain=Domain.DERIVATIVES,
            pack_ref="derivatives@0.1.0",
            provider="mock",
            model="mock-1",
            seed=1,
            items_total=10,
            items_correct=5,
            pass_threshold=0.8,
            passed=True,
        )


def test_domain_map_matches_the_roadmap() -> None:
    assert set(DOMAIN_INFO) == set(Domain)
    assert sorted(DOMAIN_NUMBER.values()) == list(range(31))
    assert DOMAIN_BY_NUMBER[0] is Domain.CORE_REASONING
    assert DOMAIN_BY_NUMBER[15] is Domain.FIXED_INCOME_CREDIT
    assert DOMAIN_BY_NUMBER[17] is Domain.MICROSTRUCTURE_EXECUTION
    assert DOMAIN_BY_NUMBER[30] is Domain.MATH_NUMERICAL_METHODS
    wave1 = {DOMAIN_NUMBER[d] for d, w in DOMAIN_WAVE.items() if w == 1}
    wave2 = {DOMAIN_NUMBER[d] for d, w in DOMAIN_WAVE.items() if w == 2}
    assert wave1 == {0, 1, 2, 3, 4, 17, 30}
    assert wave2 == {5, 6, 7, 8, 9, 10, 11, 15, 21, 22, 23, 25, 27, 28, 29}
    assert all(1 <= w <= 3 for w in DOMAIN_WAVE.values())


class DomainHolder(BaseModel):
    domain: Domain


def test_renamed_domain_slugs_still_load() -> None:
    assert Domain("credit_capital_structure") is Domain.FIXED_INCOME_CREDIT
    stored = '{"domain": "credit_capital_structure"}'
    assert DomainHolder.model_validate_json(stored).domain is Domain.FIXED_INCOME_CREDIT
    with pytest.raises(ValueError, match="not a valid Domain"):
        Domain("no_such_domain")


def test_review_can_stop_for_missing_context() -> None:
    """The understanding gate may hold the loop and ask a clarifying question instead."""
    t = target()
    r = review(t)
    done = Review.model_validate(
        {**r.model_dump(), "status": ReviewStatus.DONE, "stop_reason": StopReason.NEEDS_CONTEXT}
    )
    assert done.stop_reason is StopReason.NEEDS_CONTEXT
    assert StopReason("needs_context") is StopReason.NEEDS_CONTEXT


# -- memory and responses (W9 contracts) ---------------------------------------------------


def test_problem_links_need_who_made_them_and_none_is_the_users_call() -> None:
    from questionme.schemas import Problem

    t = target()
    q = question(t)
    base = {"id": Problem.make_id(), "title": "FAKE problem", "reported_by": Actor.user()}
    with pytest.raises(ValidationError, match="records who made it"):
        Problem.model_validate({**base, "earlier_question_id": q.id})
    with pytest.raises(ValidationError, match="only set with a link decision"):
        Problem.model_validate({**base, "linked_by": Actor.user()})
    claude = Actor(kind=ActorKind.ASSISTANT, name="claude")
    proposed = Problem.model_validate({**base, "earlier_question_id": q.id, "linked_by": claude})
    assert not proposed.link_confirmed
    assert not proposed.link_decided
    mine = Problem.model_validate({**base, "earlier_question_id": q.id, "linked_by": Actor.user()})
    assert mine.link_confirmed
    assert mine.link_decided
    with pytest.raises(ValidationError, match="only the user"):
        Problem.model_validate({**base, "no_earlier_question": True, "linked_by": claude})
    with pytest.raises(ValidationError, match="both link"):
        Problem.model_validate(
            {
                **base,
                "no_earlier_question": True,
                "earlier_question_id": q.id,
                "linked_by": Actor.user(),
            }
        )
    missed = Problem.model_validate(
        {**base, "no_earlier_question": True, "linked_by": Actor.user()}
    )
    assert missed.link_decided
    assert not missed.link_confirmed


def test_stale_evidence_records_when_and_keeps_what_it_showed() -> None:
    from questionme.schemas import utcnow

    t = target()
    e = evidence(t)
    with pytest.raises(ValidationError, match="stale_since"):
        Evidence.model_validate({**e.model_dump(), "stale_since": utcnow()})
    stale = Evidence.model_validate(
        {
            **e.model_dump(),
            "status": EvidenceStatus.STALE,
            "stale_since": utcnow(),
            "status_before_stale": EvidenceStatus.SUPPORTED,
            "stale_reason": "engine.py changed",
        }
    )
    assert stale.verification is not None  # history kept; it just no longer counts
    # Evidence stored as stale before stale_since existed still loads.
    legacy = {**e.model_dump(mode="json"), "status": "stale"}
    legacy.pop("stale_since")
    loaded = Evidence.model_validate(legacy)
    assert loaded.stale_since == e.updated_at


def test_reopens_and_fingerprint_round_trip_on_questions() -> None:
    from questionme.schemas import QuestionStatus, Reopen

    t = target()
    q = question(t).model_copy(
        update={
            "fingerprint": "chk:FIN-BT-001",
            "reopens": [
                Reopen(previous_status=QuestionStatus.ADDRESSED_NO_ACTION, reason="threshold hit")
            ],
        }
    )
    again = Question.model_validate_json(q.model_dump_json())
    assert again == q
    assert again.reopens[0].by.kind is ActorKind.SYSTEM


@pytest.mark.parametrize(
    ("locator", "short"),
    [
        ("file:/Users/fake/code/backtest-repo", "backtest-repo"),
        ("/Users/fake/notes/thesis.md", "thesis.md"),
        ("git:/Users/fake/code/engine", "engine"),
        ("~/qm-examples/trade-journal/", "trade-journal"),
        ("fake-owner/fake-repo", "fake-owner/fake-repo"),
        ("mcp:mingstreet/top_pick/NVDA", "mcp:mingstreet/top_pick/NVDA"),
        ("https://fake.example", "fake.example"),
        ("https://fake.example/report", "fake.example/report"),
        ("https://fake.example/a/b/report.pdf", "fake.example/…/report.pdf"),
    ],
)
def test_a_target_shows_a_short_name_unless_it_was_given_one(locator: str, short: str) -> None:
    from questionme.schemas import Target, TargetKind

    assert Target.create(TargetKind.OTHER, locator).short_name == short
    assert Target.create(TargetKind.OTHER, locator, "My engine").short_name == "My engine"
    long = Target.create(TargetKind.OTHER, "/x/" + "y" * 200)
    assert len(long.short_name) == 80
    assert long.short_name.endswith("…")
