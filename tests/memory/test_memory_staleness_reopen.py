"""Stale propagation and the reopen rules, as units."""

from __future__ import annotations

from typing import Any

from questionme.memory.reopen import Action, decide
from questionme.memory.staleness import propagate
from questionme.schemas import (
    Actor,
    Claim,
    ClaimKind,
    ClaimProvenance,
    ClaimStatus,
    Evidence,
    EvidenceStatus,
    QuestionStatus,
    Severity,
    Snapshot,
    SnapshotItem,
    SourceKind,
    SourceRef,
    Verification,
    VerificationMethod,
    content_hash,
)
from questionme.store import Store

from factories import hypothesis, question, target


def snap(t_id: str, **items: str) -> Snapshot:
    return Snapshot(
        id=Snapshot.make_id(),
        target_id=t_id,
        items=[SnapshotItem(locator=k, content_hash=content_hash(v)) for k, v in items.items()],
    )


def ev(t_id: str, snapshot_id: str, *sources: SourceRef) -> Evidence:
    return Evidence(
        id=Evidence.make_id(),
        target_id=t_id,
        snapshot_id=snapshot_id,
        summary="FAKE check",
        status=EvidenceStatus.SUPPORTED,
        sources=list(sources),
        verification=Verification(method=VerificationMethod.TOOL, check_ref="t", scope="s"),
    )


def src(locator: str, kind: SourceKind = SourceKind.FILE) -> SourceRef:
    return SourceRef(kind=kind, locator=locator)


def test_changes_mark_dependent_evidence_claims_and_questions_stale() -> None:
    with Store.open() as store:
        t = store.targets.add(target())
        old = store.snapshots.add(snap(t.id, **{"fills.json": "a", "readme.md": "r"}))
        on_fills = store.evidence.add(ev(t.id, old.id, src("fills.json")))
        on_readme = store.evidence.add(ev(t.id, old.id, src("readme.md")))
        calc = store.evidence.add(ev(t.id, old.id, src("calc:abc", SourceKind.SANDBOX)))
        outside = store.evidence.add(ev(t.id, old.id, src("fred:DGS10", SourceKind.FREE_DATA)))
        read_claim = store.claims.add(
            Claim(
                id=Claim.make_id(),
                target_id=t.id,
                snapshot_id=old.id,
                statement="Fills use model closes",
                kind=ClaimKind.OBSERVED_BEHAVIOUR,
                provenance=ClaimProvenance.SOURCED,
                sources=[src("fills.json")],
            )
        )
        answer = store.claims.add(
            Claim(
                id=Claim.make_id(),
                target_id=t.id,
                snapshot_id=old.id,
                statement="The user said fills are from the broker",
                kind=ClaimKind.FACT,
                provenance=ClaimProvenance.CONFIRMED,
                confirmed_by=Actor.user(),
                sources=[src("fills.json", SourceKind.USER)],
            )
        )
        h = store.hypotheses.add(hypothesis(t))
        q_fills = store.questions.add(question(t, [on_fills.id], h.id))
        q_readme = store.questions.add(question(t, [on_readme.id], h.id))

        # fills.json changed; readme.md did not; a new file appeared; nothing was removed.
        new = store.snapshots.add(
            snap(t.id, **{"fills.json": "b", "readme.md": "r", "new.md": "n"})
        )
        report = propagate(store, new)
        assert report.changed_items == {"fills.json"}
        assert set(report.evidence_ids) == {on_fills.id, calc.id}
        stale = store.evidence.require(on_fills.id)
        assert stale.status is EvidenceStatus.STALE
        assert stale.status_before_stale is EvidenceStatus.SUPPORTED
        assert stale.stale_since is not None
        assert "fills.json" in (stale.stale_reason or "")
        assert store.evidence.require(on_readme.id).status is EvidenceStatus.SUPPORTED
        assert store.evidence.require(outside.id).status is EvidenceStatus.SUPPORTED
        assert store.claims.require(read_claim.id).status is ClaimStatus.STALE
        assert store.claims.require(answer.id).status is ClaimStatus.ACTIVE  # the user's word
        assert store.questions.require(q_fills.id).stale_since is not None
        assert store.questions.require(q_readme.id).stale_since is None
        # Running it again changes nothing more.
        assert not propagate(store, new).anything


def test_a_missing_item_is_not_a_change() -> None:
    with Store.open() as store:
        t = store.targets.add(target())
        old = store.snapshots.add(snap(t.id, **{"a.py": "1", "b.py": "2"}))
        e = store.evidence.add(ev(t.id, old.id, src("b.py")))
        new = store.snapshots.add(snap(t.id, **{"a.py": "1"}))
        assert not propagate(store, new).anything
        assert store.evidence.require(e.id).status is EvidenceStatus.SUPPORTED


def _q(severity: Severity, status: QuestionStatus, *, backed: bool):
    t = target()
    q = question(t, ["evd_" + "1" * 32] if backed else None)
    return q.model_copy(update={"severity": severity, "status": status})


def _decide(prior, cand, **kw):
    args: dict[str, Any] = {
        "same_version": False,
        "candidate_verified": cand.hypothetical_premise is None and bool(cand.evidence_ids),
        "prior_verified": prior.hypothetical_premise is None and bool(prior.evidence_ids),
        "deps_changed": True,
    }
    args.update(kw)
    return decide(prior, cand, **args).action


def test_reopen_rules() -> None:
    S, Q = Severity, QuestionStatus
    open_prior = _q(S.HIGH, Q.OPEN, backed=False)
    cand = _q(S.HIGH, Q.OPEN, backed=False)
    assert _decide(open_prior, cand) is Action.CARRY
    assert _decide(_q(S.HIGH, Q.DEFERRED, backed=False), cand) is Action.CARRY

    up = _q(S.HIGH, Q.ADDRESSED_NO_ACTION, backed=False)
    # Same version: answered, never asked again, whatever the candidate says.
    worse = _q(S.CRITICAL, Q.OPEN, backed=True)
    assert _decide(up, worse, same_version=True) is Action.DROP_RESOLVED
    # Changed, but the concern did not get worse.
    assert _decide(up, cand) is Action.DROP_NOT_MATERIAL
    # Changed and worse (severity up, or newly evidence-backed): reopen.
    assert _decide(up, worse) is Action.REOPEN
    assert _decide(up, _q(S.HIGH, Q.OPEN, backed=True)) is Action.REOPEN
    # A higher severity alone, without verified evidence, is the model's guess: not material.
    assert _decide(up, _q(S.CRITICAL, Q.OPEN, backed=False)) is Action.DROP_NOT_MATERIAL
    # A higher severity that verified evidence backs is, even if the prior was backed too.
    backed_up = _q(S.HIGH, Q.ADDRESSED_NO_ACTION, backed=True)
    assert _decide(backed_up, worse) is Action.REOPEN
    assert _decide(backed_up, _q(S.HIGH, Q.OPEN, backed=True)) is Action.DROP_NOT_MATERIAL
    # Worse, but nothing it rested on changed: not material.
    assert _decide(up, worse, deps_changed=False) is Action.DROP_NOT_MATERIAL

    # A pack check's threshold decides when both sides have facts.
    def rule(old, new):
        return abs(float(new["gap"]) - float(old["gap"])) >= 2

    small = {"prior_facts": {"gap": 3}, "candidate_facts": {"gap": 4}, "reopen_check": rule}
    big = {"prior_facts": {"gap": 3}, "candidate_facts": {"gap": 6}, "reopen_check": rule}
    assert _decide(up, worse, **small) is Action.DROP_NOT_MATERIAL
    assert _decide(up, cand, **big) is Action.REOPEN

    def broken(old, new):
        raise TypeError("not comparable")

    assert (
        _decide(up, cand, prior_facts={"x": 1}, candidate_facts={"x": 2}, reopen_check=broken)
        is Action.DROP_NOT_MATERIAL
    )

    # Dismissed stays dismissed unless critical and evidence-backed.
    dismissed = _q(S.HIGH, Q.DISMISSED, backed=False)
    assert _decide(dismissed, _q(S.HIGH, Q.OPEN, backed=True)) is Action.DROP_NOT_MATERIAL
    assert _decide(dismissed, _q(S.CRITICAL, Q.OPEN, backed=False)) is Action.DROP_NOT_MATERIAL
    assert _decide(dismissed, worse) is Action.REOPEN
