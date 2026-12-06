"""Memory in the review loop: what a review carries over from earlier reviews of its target.

The loop calls three hooks (see ``review/loop.py``):

1. :meth:`MemoryHooks.after_frame`, right after the target is mapped and snapshotted:

   * **resume** an interrupted review: its hypotheses, evidence and findings are picked up,
     so the work it did is not lost;
   * **stale propagation**: evidence, claims and questions resting on items that changed
     since they were gathered are marked stale (:mod:`questionme.memory.staleness`);
   * **context**: the user's own answers (confirmed claims) and stated intent from earlier
     reviews join the map, so a restart keeps context and answers, and the understanding
     gate sees what the user already said;
   * **writing notes**: what the user's answers and taps say about how they want questions
     written, for the steps that write them (:mod:`questionme.memory.writing`).

2. :meth:`MemoryHooks.dedupe`, after the quality gates and before the attention budget:
   every screened question is matched against earlier questions about the same target and
   is asked, carried, dropped or turns into a reopen (:mod:`questionme.memory.reopen`). A
   resolved question never repeats for the same version.

3. :meth:`MemoryHooks.finish`, inside the transaction that stores the review's questions:
   carried questions get fresh numbers, reopened ones go back to ``open`` with the reason
   recorded, and each pack check's facts are kept for its reopen thresholds next time.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from questionme.memory.reopen import (
    OPEN_LIKE,
    Action,
    Decision,
    ReopenCheck,
    changed_facts,
    decide,
)
from questionme.memory.similarity import (
    SAME_QUESTION,
    fingerprint,
    question_similarity,
    review_instances,
)
from questionme.memory.staleness import StaleReport, changed_items, propagate
from questionme.memory.writing import writing_notes
from questionme.review.base import AnsweredBefore, ReviewContext
from questionme.schemas import (
    Claim,
    ClaimKind,
    ClaimProvenance,
    ClaimStatus,
    EvidenceStatus,
    Finding,
    Hypothesis,
    HypothesisStatus,
    Question,
    QuestionKind,
    QuestionStatus,
    Reopen,
    Snapshot,
    SourceKind,
    utcnow,
)
from questionme.store import Store, VersionConflictError

log = logging.getLogger(__name__)

#: Statuses the user's own taps leave a question in once it is answered.
ANSWERED = (
    QuestionStatus.ADDRESSED_NO_ACTION,
    QuestionStatus.ADDRESSED_NEEDS_WORK,
    QuestionStatus.DISMISSED,
)
#: How many answered questions the hypothesis step is shown (newest first).
ANSWERED_LIMIT = 30

FactsFor = Callable[[str], Mapping[str, Any] | None]
"""Hypothesis id -> facts a pack check established for it in this run."""
ReopenRuleFor = Callable[[str], ReopenCheck | None]
"""Check id -> that check's ``should_reopen``, when it has reopen thresholds."""

ShownFactsFor = Callable[[str], Sequence[str]]
"""Check id -> the facts its finding and question show (its answer)."""


@dataclass
class Placed:
    """One screened question and what memory decided for it."""

    candidate: Question
    decision: Decision


@dataclass
class MemoryPlan:
    kept: list[Question] = field(default_factory=list)
    """New questions to ask (fingerprinted)."""
    placed: list[Placed] = field(default_factory=list)
    """Questions matched to an earlier one: carried, dropped or reopening it."""

    def with_action(self, *actions: Action) -> list[Placed]:
        return [p for p in self.placed if p.decision.action in actions]

    def reopening(self) -> list[Question]:
        """The candidates that would reopen an earlier question (they need attention too)."""
        return [p.candidate for p in self.with_action(Action.REOPEN)]

    def hold_reopens(self, shown_ids: set[str]) -> None:
        """Keep only the reopens the attention budget showed.

        A held reopen is left as it was (still resolved): the next review weighs it again.
        """
        self.placed = [
            p
            for p in self.placed
            if p.decision.action is not Action.REOPEN or p.candidate.id in shown_ids
        ]


@dataclass
class MemoryResult:
    carried_ids: list[str] = field(default_factory=list)
    reopened_ids: list[str] = field(default_factory=list)


@dataclass
class MemoryLog:
    """What memory did in one run, for the review's transparency log."""

    resumed_hypotheses: int = 0
    prior_claims: int = 0
    withheld: set[str] = field(default_factory=set)
    """Earlier items (by id) not carried over because a source policy keeps them from this
    review's model."""
    stale: StaleReport | None = None
    decisions: list[dict[str, str]] = field(default_factory=list)


def _json_safe(facts: Mapping[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(dict(facts), default=str))


class MemoryHooks:
    """One instance per review run (it keeps the run's log)."""

    def __init__(
        self,
        store: Store,
        *,
        facts_for: FactsFor | None = None,
        reopen_rule_for: ReopenRuleFor | None = None,
        shown_facts_for: ShownFactsFor | None = None,
        threshold: float = SAME_QUESTION,
        allowed: Callable[[Sequence[str]], bool] | None = None,
    ) -> None:
        self.store = store
        self.facts_for = facts_for or (lambda _hid: None)
        self.reopen_rule_for = reopen_rule_for or (lambda _cid: None)
        self.shown_facts_for = shown_facts_for or (lambda _cid: ())
        self.threshold = threshold
        self.allowed = allowed
        """Whether content from these sources may reach this review's model (the user's
        source policies). Earlier content from a source it refuses is not carried over."""
        self.carried_sources: set[str] = set()
        """Where the content carried from earlier reviews came from, so the model layer
        checks it like the sources this review reads itself."""
        self.log = MemoryLog()

    # -- carried content and source policies --------------------------------------------

    def _evidence_sources(self, evidence_ids: Sequence[str]) -> list[str]:
        from questionme.review.engine import policy_sources

        out: list[str] = []
        for eid in evidence_ids:
            ev = self.store.evidence.get(eid)
            if ev is not None:
                for src in ev.sources:
                    out += policy_sources(src.locator)
        return out

    def _record_sources(self, q: Question | Hypothesis) -> list[str]:
        """Where a question or hypothesis came from: its evidence and its claims."""
        out = self._evidence_sources(q.evidence_ids)
        for cid in q.claim_ids:
            claim = self.store.claims.get(cid)
            if claim is not None:
                out += self._claim_sources(claim, depth=1)
        return out

    def _claim_sources(self, claim: Claim, depth: int = 0) -> list[str]:
        """A claim's sources; a user's answer also carries the sources of the question it
        answers, since the answer quotes it."""
        from questionme.review.engine import policy_sources

        out: list[str] = []
        for src in claim.sources:
            if src.kind in (SourceKind.USER, SourceKind.MODEL) and src.locator.startswith(
                "response:"
            ):
                if depth == 0:
                    response = self.store.responses.get(src.locator.removeprefix("response:"))
                    question = self.store.questions.get(response.question_id) if response else None
                    if question is not None:
                        out += self._record_sources(question)
                continue
            if src.kind not in (SourceKind.USER, SourceKind.SANDBOX):
                out += policy_sources(src.locator)
        return out

    def _carry(self, item_id: str, sources: Sequence[str]) -> bool:
        """Whether content from ``sources`` may be carried into this review (and note it)."""
        if self.allowed is not None and sources and not self.allowed(sources):
            self.log.withheld.add(item_id)
            return False
        self.carried_sources.update(sources)
        return True

    def _carry_question(self, q: Question) -> bool:
        return self._carry(q.id, self._record_sources(q))

    # -- 1. after framing ---------------------------------------------------------------

    def after_frame(self, ctx: ReviewContext) -> ReviewContext:
        # Stale propagation first, so a resumed review never picks up evidence that the
        # change it is resuming into has just made stale.
        if ctx.snapshot is not None and self.store.snapshots.get(ctx.snapshot.id) is not None:
            self.log.stale = propagate(self.store, ctx.snapshot)
        if ctx.review.resumed_from:
            self._resume(ctx, ctx.review.resumed_from)
        self._prior_context(ctx)
        self._answered_before(ctx)
        ctx.writing = writing_notes(
            self.store,
            ctx.target.id,
            ctx.claims,
            keep=self._carry_question,
        ).model_copy(update={"guidance": ctx.writing.guidance})
        return ctx

    def _answered_before(self, ctx: ReviewContext) -> None:
        """What the user already answered about this target, newest first, so open
        reasoning does not raise it again in new words (dedup only catches near-verbatim
        rewordings). Open and deferred questions are left out: proposing those again is
        what carries them forward with fresh numbers."""
        answered = [
            q
            for q in self.store.questions.find(
                target_id=ctx.target.id, status=[s.value for s in ANSWERED]
            )
            if q.review_id != ctx.review.id and q.follow_up_of is None
        ]
        answered.sort(key=lambda q: q.updated_at, reverse=True)
        out: list[AnsweredBefore] = []
        for q in answered:
            if len(out) >= ANSWERED_LIMIT:
                break
            if not self._carry_question(q):
                continue
            reason = None
            if q.status is QuestionStatus.DISMISSED:
                mine = [
                    r
                    for r in self.store.responses.find(question_id=q.id, kind="dismiss")
                    if not r.is_proposal and r.reason
                ]
                reason = mine[-1].reason if mine else None
            out.append(
                AnsweredBefore(
                    text=q.text,
                    status=q.status.value,
                    reason=reason,
                    changed=q.stale_since is not None,
                )
            )
        ctx.answered_before = out

    def _prior_context(self, ctx: ReviewContext) -> None:
        have_ids = {c.id for c in ctx.claims}
        have_text = {(c.kind, c.statement.strip()) for c in ctx.claims}
        added = 0
        for claim in self.store.claims.find(target_id=ctx.target.id, status=ClaimStatus.ACTIVE):
            if claim.id in have_ids or (claim.kind, claim.statement.strip()) in have_text:
                continue
            if (
                claim.provenance is ClaimProvenance.CONFIRMED
                or claim.kind is ClaimKind.DECLARED_INTENT
            ) and self._carry(claim.id, self._claim_sources(claim)):
                ctx.claims.append(claim)
                have_text.add((claim.kind, claim.statement.strip()))
                added += 1
        self.log.prior_claims = added

    def _resume(self, ctx: ReviewContext, old_review_id: str) -> None:
        old_hyps = self.store.hypotheses.find(review_id=old_review_id)
        if not old_hyps:
            return
        seen = {h.statement.strip() for h in ctx.hypotheses}
        id_map: dict[str, str] = {}
        evidence_ids: set[str] = set()
        for h in old_hyps:
            if h.statement.strip() in seen:
                continue
            fresh = [eid for eid in h.evidence_ids if not self._is_stale(eid)]
            # Its statement was written from all its evidence, stale or not.
            if not self._carry(h.id, self._record_sources(h)):
                continue
            update: dict[str, Any] = {
                "id": Hypothesis.make_id(),
                "review_id": ctx.review.id,
                "iteration": 1,
                "version": 1,
                "created_at": utcnow(),
                "updated_at": utcnow(),
                "evidence_ids": fresh,
            }
            went_stale = len(fresh) < len(h.evidence_ids)
            if went_stale and h.status is not HypothesisStatus.OPEN:
                # What settled it has changed since: investigate it again.
                update["status"] = HypothesisStatus.OPEN
            copy = Hypothesis.model_validate({**h.model_dump(), **update})
            self.store.hypotheses.add(copy)
            ctx.hypotheses.append(copy)
            if not went_stale:
                id_map[h.id] = copy.id  # only a still-valid verdict keeps its finding
            evidence_ids |= set(fresh)
            seen.add(h.statement.strip())
        have = {e.id for e in ctx.evidence}
        for eid in sorted(evidence_ids - have):
            ev = self.store.evidence.get(eid)
            if ev is not None:
                ctx.evidence.append(ev)
        for f in self.store.findings.find(review_id=old_review_id):
            if f.hypothesis_id not in id_map:
                continue
            copy_f = Finding.model_validate(
                {
                    **f.model_dump(),
                    "id": Finding.make_id(),
                    "review_id": ctx.review.id,
                    "hypothesis_id": id_map[f.hypothesis_id],
                    "version": 1,
                    "created_at": utcnow(),
                }
            )
            self.store.findings.add(copy_f)
            ctx.findings.append(copy_f)
        self.log.resumed_hypotheses = len(id_map)

    # -- 2. dedup -----------------------------------------------------------------------

    def dedupe(self, ctx: ReviewContext, candidates: Sequence[Question]) -> MemoryPlan:
        plan = MemoryPlan()
        hyps = {h.id: h for h in ctx.hypotheses}
        instance = ctx.review.instance
        instance_of = review_instances(self.store)
        from questionme.review.source_marks import is_source_question

        # A source question is about reading the target, not about the target: it never
        # stands for a question the model writes (the source check carries its own).
        priors = [
            q
            for q in self.store.questions.find(target_id=ctx.target.id)
            if q.review_id != ctx.review.id and q.follow_up_of is None and not is_source_question(q)
        ]
        prior_hyps: dict[str, Hypothesis | None] = {}
        claimed: set[str] = set()

        def prior_hyp(q: Question) -> Hypothesis | None:
            if q.hypothesis_id is None:
                return None
            if q.hypothesis_id not in prior_hyps:
                prior_hyps[q.hypothesis_id] = self.store.hypotheses.get(q.hypothesis_id)
            return prior_hyps[q.hypothesis_id]

        def same_instance(q: Question) -> bool:
            # A review tied to no instance (one the user started) is about the whole target.
            return instance is None or instance_of(q.review_id) == instance

        for cand in candidates:
            hyp = hyps.get(cand.hypothesis_id or "")
            cand = cand.model_copy(update={"fingerprint": fingerprint(cand, hyp)})
            # Closest first; among equals, one about this same instance (trade), then the
            # latest, so a new trade is compared with what was asked last.
            scored = sorted(
                (
                    (
                        question_similarity(cand, prior, hyp, prior_hyp(prior)),
                        same_instance(prior),
                        prior,
                    )
                    for prior in priors
                ),
                key=lambda t: (t[0], t[1], t[2].created_at),
                reverse=True,
            )
            matches = [(prior, same) for score, same, prior in scored if score >= self.threshold]
            if not matches:
                plan.kept.append(cand)
                continue
            found = next(((p, same) for p, same in matches if p.id not in claimed), None)
            if found is None:
                # Every earlier question it resembles is taken by a closer match in this
                # review, so it is a different concern: ask it. (Exact repeats within one
                # review are already dropped by the quality gates.)
                self._note(cand, Decision(Action.ASK, "new: its look-alikes are taken"))
                plan.kept.append(cand)
                continue
            best, same = found
            claimed.add(best.id)
            decision = None if same else self._new_answer(ctx, best, cand, prior_hyp(best))
            decision = decision or self._decide(ctx, best, cand, prior_hyp(best))
            self._note(cand, decision)
            if decision.action is Action.ASK:
                plan.kept.append(cand)
            else:
                plan.placed.append(Placed(cand, decision))
        return plan

    def _new_answer(
        self, ctx: ReviewContext, prior: Question, cand: Question, prior_h: Hypothesis | None
    ) -> Decision | None:
        """For a review of another instance (a new trade on the same stock): ask a pack
        check's question again when the check's answer changed (a number its finding or
        question shows moved, however little next to its reopen threshold). ``None``: the
        same answer, or nothing to compare, so the usual rules decide.

        A question the user dismissed as a bad question stays dismissed by the usual rules,
        whichever trade it was about. A clarifying question asks for the same missing fact
        whatever the trade, so it is not asked again either."""
        check_id = cand.provenance.check_id
        if (
            not check_id
            or prior.provenance.check_id != check_id
            or cand.kind is QuestionKind.CLARIFYING
            or prior.status is QuestionStatus.DISMISSED
        ):
            return None
        new = self.facts_for(cand.hypothesis_id or "")
        old = prior_h.facts if prior_h is not None else None
        if not new or not old:
            return None
        moved = changed_facts(_json_safe(old), _json_safe(new), self.shown_facts_for(check_id))
        if not moved:
            return None
        what = ctx.review.instance or "this review"
        return Decision(
            Action.ASK,
            f"new for {what}: {check_id}'s answer differs from {prior.id} ({', '.join(moved[:5])})",
            prior,
        )

    def _note(self, cand: Question, decision: Decision) -> None:
        self.log.decisions.append(
            {
                "question": cand.text[:300],
                "action": decision.action.value,
                "earlier": decision.prior.id if decision.prior else "",
                "reason": decision.reason[:500],
            }
        )

    def _decide(
        self, ctx: ReviewContext, prior: Question, cand: Question, prior_h: Hypothesis | None
    ) -> Decision:
        if prior.status is QuestionStatus.ADDRESSED_NEEDS_WORK:
            follow = self._open_follow_up(prior.id)
            if follow is not None:
                return Decision(
                    Action.CARRY,
                    f"you marked {prior.id} as needing work; its follow-up {follow.id} is open",
                    follow,
                )
        deps_changed = prior.stale_since is not None or self._evidence_stale(prior)
        check_id = cand.provenance.check_id
        rule = self.reopen_rule_for(check_id) if check_id else None
        return decide(
            prior,
            cand,
            same_version=self._same_version(ctx, prior, deps_changed),
            candidate_verified=_verified(cand),
            prior_verified=_verified(prior),
            deps_changed=deps_changed,
            reopen_check=rule,
            prior_facts=prior_h.facts if prior_h is not None else None,
            candidate_facts=self.facts_for(cand.hypothesis_id or ""),
        )

    def _open_follow_up(self, question_id: str) -> Question | None:
        for q in self.store.questions.find(follow_up_of=question_id):
            if q.status in OPEN_LIKE:
                return q
            nested = self._open_follow_up(q.id)
            if nested is not None:
                return nested
        return None

    def _evidence_stale(self, q: Question) -> bool:
        return any(self._is_stale(eid) for eid in q.evidence_ids)

    def _same_version(self, ctx: ReviewContext, prior: Question, deps_changed: bool) -> bool:
        if ctx.snapshot is None or prior.snapshot_id is None:
            return not deps_changed
        if prior.snapshot_id == ctx.snapshot.id:
            return True
        old: Snapshot | None = self.store.snapshots.get(prior.snapshot_id)
        if old is None:
            return not deps_changed
        new_items = set(ctx.snapshot.item_hashes())
        if not new_items:
            return not deps_changed
        return not changed_items(ctx.snapshot, old) and new_items <= set(old.item_hashes())

    # -- 3. finish ----------------------------------------------------------------------

    def finish(self, ctx: ReviewContext, plan: MemoryPlan) -> MemoryResult:
        """Apply the plan. Call inside the transaction that stores the review's questions."""
        result = MemoryResult()
        snapshot_id = ctx.snapshot.id if ctx.snapshot else None
        now = utcnow()
        for placed in plan.placed:
            action = placed.decision.action
            prior = placed.decision.prior
            if prior is None:
                continue
            current = self.store.questions.get(prior.id)
            if current is None:
                continue
            cand = placed.candidate
            update: dict[str, Any] = {}
            if action in (Action.CARRY, Action.REOPEN):
                update |= self._regrounded(current, cand)
                if snapshot_id and current.snapshot_id != snapshot_id:
                    update["snapshot_id"] = snapshot_id
                if current.stale_since is not None:
                    update["stale_since"] = None
            if action is Action.REOPEN:
                update["status"] = QuestionStatus.OPEN
                update["reopens"] = [
                    *current.reopens,
                    Reopen(
                        previous_status=current.status,
                        reason=placed.decision.reason[:2000],
                        review_id=ctx.review.id,
                        snapshot_id=snapshot_id,
                    ),
                ]
            if action is Action.DROP_NOT_MATERIAL and current.stale_since is not None:
                # Rechecked: no longer flagged. Its snapshot, evidence and hypothesis stay
                # those it was answered on, so small changes are measured from the answer
                # and add up instead of resetting the baseline on every review.
                update["stale_since"] = None
            if update:
                update["updated_at"] = now
                try:
                    self.store.questions.update(
                        Question.model_validate({**current.model_dump(), **update})
                    )
                except VersionConflictError:
                    log.warning("question %s changed while memory updated it", current.id)
                    continue
            if action is Action.CARRY:
                result.carried_ids.append(current.id)
            elif action is Action.REOPEN:
                result.reopened_ids.append(current.id)
        self._keep_facts(ctx)
        result.carried_ids = list(dict.fromkeys(result.carried_ids))
        return result

    def _regrounded(self, current: Question, cand: Question) -> dict[str, Any]:
        """Carry or reopen: the question now rests on what this review found.

        It moves to the candidate's hypothesis (whose facts become the baseline for the next
        reopen check), drops evidence that went stale, adds this review's evidence and takes
        its premise and fresh numbers. The wording stays as first asked.
        """
        update: dict[str, Any] = {}
        if cand.hypothesis_id and cand.hypothesis_id != current.hypothesis_id:
            update["hypothesis_id"] = cand.hypothesis_id
        fresh = [eid for eid in current.evidence_ids if not self._is_stale(eid)]
        evidence = list(dict.fromkeys([*fresh, *cand.evidence_ids]))
        if evidence != current.evidence_ids:
            update["evidence_ids"] = evidence
        if cand.hypothetical_premise != current.hypothetical_premise and (
            cand.hypothetical_premise is not None or evidence
        ):
            update["hypothetical_premise"] = cand.hypothetical_premise
        if cand.figures and cand.provenance.check_id == current.provenance.check_id:
            update["figures"] = cand.figures
        return update

    def _is_stale(self, evidence_id: str) -> bool:
        ev = self.store.evidence.get(evidence_id)
        return ev is not None and ev.status is EvidenceStatus.STALE

    def _keep_facts(self, ctx: ReviewContext) -> None:
        updated: list[Hypothesis] = []
        for h in ctx.hypotheses:
            facts = self.facts_for(h.id)
            if not facts:
                updated.append(h)
                continue
            safe = _json_safe(facts)
            if safe == h.facts:
                updated.append(h)
                continue
            current = self.store.hypotheses.get(h.id)
            if current is None:
                updated.append(h)
                continue
            try:
                updated.append(
                    self.store.hypotheses.update(current.model_copy(update={"facts": safe}))
                )
            except VersionConflictError:
                updated.append(h)
        ctx.hypotheses = updated

    def report(self) -> dict[str, Any]:
        stale = self.log.stale
        return {
            "resumed_hypotheses": self.log.resumed_hypotheses,
            "prior_claims": self.log.prior_claims,
            "withheld_by_source_policy": len(self.log.withheld),
            "stale": {
                "changed_items": sorted(stale.changed_items)[:50],
                "evidence": len(stale.evidence_ids),
                "claims": len(stale.claim_ids),
                "questions": len(stale.question_ids),
            }
            if stale
            else None,
            "decisions": self.log.decisions,
        }


def _verified(q: Question) -> bool:
    """Backed by evidence a tool verified, not only a labelled hypothetical."""
    return q.hypothetical_premise is None and bool(q.evidence_ids)
