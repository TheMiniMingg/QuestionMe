"""Memory across real review runs (fake bottom tracker, scripted mock provider).

Roadmap step 4 exit checks covered here:

* a restart keeps context and answers;
* a resolved question never repeats for the same version;
* only a material change reopens a resolved question (pack reopen thresholds);
* an interrupted review is resumed without losing its work.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, fields
from datetime import timedelta
from typing import Any

from questionme.jobs.runner import recover_interrupted
from questionme.review import service
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.schemas import (
    Actor,
    Domain,
    Evidence,
    EvidenceStatus,
    Finding,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    QuestionStatus,
    ResponseKind,
    Review,
    ReviewStatus,
    Severity,
    SourceKind,
    SourceRef,
    TargetKind,
    Verification,
    VerificationMethod,
    utcnow,
)
from questionme.store import Store
from review_fakes import (
    LOOKAHEAD,
    STALE_FEED,
    TRACKER,
    FakeCheck,
    FakePack,
    ScriptedProvider,
    ready_store,
    tracker_config,
    tracker_connector,
    tracker_handlers,
)

ME = Actor.user("me")


@dataclass(frozen=True)
class ReopeningCheck(FakeCheck):
    """DATA-INT-002 with a reopen threshold: a 2-day move in staleness is material."""

    def should_reopen(self, old: Any, new: Any) -> bool:
        return abs(int(new["max_staleness_days"]) - int(old["max_staleness_days"])) >= 2


STALE_FEED_WITH_RULE = ReopeningCheck(
    **{f.name: getattr(STALE_FEED, f.name) for f in fields(STALE_FEED)}
)


def packs_with_rule() -> list[FakePack]:
    return [
        FakePack("backtesting", "0.1.0", Domain.QUANT_BACKTESTING, (LOOKAHEAD,)),
        FakePack("data_integrity", "0.1.0", Domain.DATA_SYSTEMS_INTEGRITY, (STALE_FEED_WITH_RULE,)),
    ]


class Feed:
    """The fake feed's as-of dates: in the connector's item and in the calc inputs."""

    def __init__(self) -> None:
        self.as_of = ["2026-11-28", "2026-11-30"]
        self.today = "2026-12-01"

    def item(self) -> dict[str, Any]:
        return {"as_of": list(self.as_of), "today": self.today}


def provider_for(feed: Feed) -> ScriptedProvider:
    handlers = tracker_handlers()
    base_investigate = handlers["investigate"]

    def investigate(r):
        out = dict(base_investigate(r))
        for call in out.get("calls", []):
            if call.get("function") == "data.feed_staleness":
                call["inputs"] = feed.item()
        return out

    handlers["investigate"] = investigate
    return ScriptedProvider(handlers)


def run(store: Store, feed: Feed | None = None, provider: ScriptedProvider | None = None):
    feed = feed or Feed()
    provider = provider or provider_for(feed)
    connector = tracker_connector({f"{TRACKER}/feed_health.json": feed.item()})
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=ME)
    engine = build_engine(
        store,
        review,
        tracker_config(provider, connectors=[connector], packs=packs_with_rule()),
    )
    done = asyncio.run(ReviewLoop(store, engine).run(review.id))
    assert done.status is ReviewStatus.DONE, done.error
    return done, provider


def check_of(store: Store, qid: str) -> str | None:
    return store.questions.require(qid).provenance.check_id


def test_a_resolved_question_never_repeats_for_the_same_version() -> None:
    with Store.open() as store:
        ready_store(store)
        first, _ = run(store)
        assert len(first.question_ids) == 3  # incl. the triggered check's judgement
        for qid in first.question_ids:
            service.respond(store, qid, ResponseKind.THUMBS_UP, responder=ME)
        second, _ = run(store)
        assert second.question_ids == []
        assert second.reopened_question_ids == []
        assert second.carried_question_ids == []
        assert store.questions.count(target_id=first.target_id) == 3
        for qid in first.question_ids:
            assert store.questions.require(qid).fingerprint


def test_open_questions_are_carried_not_asked_again() -> None:
    with Store.open() as store:
        ready_store(store)
        first, _ = run(store)
        second, _ = run(store)
        assert second.question_ids == []
        assert sorted(second.carried_question_ids) == sorted(first.question_ids)
        from questionme.review.render import review_view

        view = review_view(store, second)
        assert {q["id"] for q in view["still_open_from_earlier"]} == set(first.question_ids)


def test_a_restart_keeps_context_and_answers(isolated_data_dir) -> None:
    with Store.open() as store:
        ready_store(store)
        first, _ = run(store)
        qid = first.question_ids[0]
        service.respond(
            store, qid, ResponseKind.ANSWER, responder=ME, note="FAKE: fills come from the broker"
        )
        service.respond(store, first.question_ids[1], ResponseKind.THUMBS_DOWN, responder=ME)
    # A new process: a fresh Store on the same data folder.
    with Store.open() as store:
        assert store.responses.count(question_id=qid) == 1
        second, provider = run(store)
        prompts = "\n".join(provider.prompts("hypothesize") + provider.prompts("ask"))
        assert "fills come from the broker" in prompts
        # The answered question stays open (an answer changes no status) and is carried;
        # the thumbs-down one is represented by its open follow-up.
        follow = store.questions.find(follow_up_of=first.question_ids[1])
        assert len(follow) == 1
        assert set(second.carried_question_ids) == {qid, follow[0].id, *first.question_ids[2:]}
        assert second.question_ids == []


def test_only_a_material_change_reopens_a_resolved_question() -> None:
    feed = Feed()
    with Store.open() as store:
        ready_store(store)
        first, _ = run(store, feed)
        stale_q = next(q for q in first.question_ids if check_of(store, q) == "DATA-INT-002")
        other_q = next(q for q in first.question_ids if q != stale_q)
        hyp = store.hypotheses.require(store.questions.require(stale_q).hypothesis_id or "")
        assert hyp.facts.get("max_staleness_days") == 3  # kept for the reopen threshold
        for qid in first.question_ids:
            service.respond(store, qid, ResponseKind.THUMBS_UP, responder=ME)

        # The feed moves by a day: the target changed, but inside the check's threshold.
        feed.as_of = ["2026-11-29", "2026-11-30"]
        second, _ = run(store, feed)
        assert second.reopened_question_ids == []
        assert second.question_ids == []
        assert store.questions.require(stale_q).status is QuestionStatus.ADDRESSED_NO_ACTION
        assert store.questions.require(stale_q).stale_since is None  # rechecked
        assert any(
            e.status is EvidenceStatus.STALE for e in store.evidence.find(target_id=first.target_id)
        )

        # Now it is a week stale: past the threshold measured from when you answered.
        feed.as_of = ["2026-11-24", "2026-11-30"]
        third, _ = run(store, feed)
        assert third.reopened_question_ids == [stale_q]
        reopened = store.questions.require(stale_q)
        assert reopened.status is QuestionStatus.OPEN
        assert len(reopened.reopens) == 1
        assert reopened.reopens[0].previous_status is QuestionStatus.ADDRESSED_NO_ACTION
        assert "threshold" in reopened.reopens[0].reason
        assert reopened.figures[0].value == "7"  # fresh number from this review's calculation
        # The generic question did not get worse, so it stays resolved.
        assert store.questions.require(other_q).status is QuestionStatus.ADDRESSED_NO_ACTION
        assert third.question_ids == []


def test_an_interrupted_review_is_resumed_with_its_work() -> None:
    with Store.open() as store:
        ready_store(store)
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
        old = store.reviews.add(
            Review(
                id=Review.make_id(),
                target_id=target.id,
                requested_by=ME,
                status=ReviewStatus.RUNNING,
                started_at=utcnow() - timedelta(hours=3),
            )
        )
        ev = store.evidence.add(
            Evidence(
                id=Evidence.make_id(),
                target_id=target.id,
                summary="FAKE: win rate recomputed with a confidence interval",
                status=EvidenceStatus.SUPPORTED,
                sources=[SourceRef(kind=SourceKind.SANDBOX, locator="calc:" + "a" * 32)],
                verification=Verification(
                    method=VerificationMethod.SANDBOX, check_ref="calc:x", scope="all fake trades"
                ),
            )
        )
        settled = store.hypotheses.add(
            Hypothesis(
                id=Hypothesis.make_id(),
                target_id=target.id,
                review_id=old.id,
                kind=HypothesisKind.FAILURE_MODE,
                statement="FAKE: the win rate could be luck",
                stake="It would look like skill",
                stake_severity=Severity.MEDIUM,
                status=HypothesisStatus.REFUTED,
                evidence_ids=[ev.id],
            )
        )
        store.findings.add(
            Finding(
                id=Finding.make_id(),
                target_id=target.id,
                review_id=old.id,
                hypothesis_id=settled.id,
                outcome=HypothesisStatus.REFUTED,
                summary="FAKE: the interval excludes zero",
                evidence_ids=[ev.id],
            )
        )
        queued = recover_interrupted(store)
        assert store.reviews.require(old.id).status is ReviewStatus.FAILED
        (resumed,) = [store.reviews.require(i) for i in queued]
        assert resumed.resumed_from == old.id

        provider = provider_for(Feed())
        connector = tracker_connector({f"{TRACKER}/feed_health.json": Feed().item()})
        engine = build_engine(
            store,
            resumed,
            tracker_config(provider, connectors=[connector], packs=packs_with_rule()),
        )
        done = asyncio.run(ReviewLoop(store, engine).run(resumed.id))
        assert done.status is ReviewStatus.DONE, done.error
        carried = [
            h
            for h in store.hypotheses.find(review_id=done.id)
            if "win rate could be luck" in h.statement
        ]
        assert len(carried) == 1
        assert carried[0].status is HypothesisStatus.REFUTED
        findings = [store.findings.require(i) for i in done.finding_ids]
        assert any(f.hypothesis_id == carried[0].id for f in findings)
        # A resumed review that is interrupted again is not resumed a second time.
        store.reviews.update(
            store.reviews.require(done.id).model_copy(
                update={"status": ReviewStatus.RUNNING, "started_at": utcnow() - timedelta(hours=3)}
            )
        )
        assert done.id not in [
            store.reviews.require(i).resumed_from for i in recover_interrupted(store)
        ]


def test_a_review_lists_what_it_carried_and_reopened() -> None:
    feed = Feed()
    with Store.open() as store:
        ready_store(store)
        first, _ = run(store, feed)
        second, _ = run(store, feed)
        listed = {q.id for q in service.list_questions(store, review_id=second.id)}
        assert listed == set(first.question_ids)
        # Carrying moves the question onto this review's hypothesis: its facts are the
        # baseline the next reopen check measures from.
        second_hyps = {h.id for h in store.hypotheses.find(review_id=second.id)}
        for qid in first.question_ids:
            assert store.questions.require(qid).hypothesis_id in second_hyps

        stale_q = next(q for q in first.question_ids if check_of(store, q) == "DATA-INT-002")
        service.respond(store, stale_q, ResponseKind.THUMBS_UP, responder=ME)
        feed.as_of = ["2026-11-24", "2026-11-30"]
        third, _ = run(store, feed)
        assert third.reopened_question_ids == [stale_q]
        assert stale_q in {q.id for q in service.list_questions(store, review_id=third.id)}


def test_small_changes_add_up_from_the_answer() -> None:
    """Each move stays inside the threshold, but together they cross it."""
    feed = Feed()
    with Store.open() as store:
        ready_store(store)
        first, _ = run(store, feed)
        stale_q = next(q for q in first.question_ids if check_of(store, q) == "DATA-INT-002")
        service.respond(store, stale_q, ResponseKind.THUMBS_UP, responder=ME)
        feed.as_of = ["2026-11-29", "2026-11-30"]  # 3 -> 2 days: inside
        assert run(store, feed)[0].reopened_question_ids == []
        feed.as_of = ["2026-11-30", "2026-11-30"]  # 2 -> 1, but 3 -> 1 since you answered
        assert run(store, feed)[0].reopened_question_ids == [stale_q]


def test_a_reopen_counts_against_the_attention_budget(monkeypatch) -> None:
    from questionme.review import loop

    feed = Feed()
    with Store.open() as store:
        ready_store(store)
        first, _ = run(store, feed)
        for qid in first.question_ids:
            service.respond(store, qid, ResponseKind.THUMBS_UP, responder=ME)
        monkeypatch.setattr(loop, "select", lambda review, cands: ([], list(cands)))
        feed.as_of = ["2026-11-24", "2026-11-30"]
        held, _ = run(store, feed)
        assert held.reopened_question_ids == []
        for qid in first.question_ids:
            assert store.questions.require(qid).status is QuestionStatus.ADDRESSED_NO_ACTION
