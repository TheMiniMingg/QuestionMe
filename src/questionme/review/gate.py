"""The understanding gate: what the review may ask, given how well it knows the target.

Understanding is a set of sourced claims, not a confidence score (Roadmap v3, Core concepts).

========  ===========================================================================
State     What QuestionMe may do
========  ===========================================================================
unknown   Discover the target; ask context (clarifying) questions only.
partial   Investigate; ask narrow questions with evidence, or clearly labelled
          hypotheticals.
ready     Ask substantive questions, each with evidence or an explicit hypothetical.
stale     Refresh first; hold dependent questions.
disputed  Clarify first; hold dependent questions.
========  ===========================================================================
"""

from __future__ import annotations

from questionme.review.base import ReviewContext
from questionme.schemas import (
    SEVERITY_RANK,
    Claim,
    ClaimKind,
    ClaimProvenance,
    ClaimStatus,
    GateState,
    HypothesisKind,
    HypothesisStatus,
    QMModel,
    QuestionKind,
    Severity,
)

INTENT_KINDS = frozenset(
    {ClaimKind.DECLARED_INTENT, ClaimKind.DOCUMENTED_INTENT, ClaimKind.INFERRED_INTENT}
)
MAP_KINDS = frozenset({ClaimKind.OBSERVED_BEHAVIOUR, ClaimKind.FACT, ClaimKind.DOCUMENTED_INTENT})

#: The gate's reason when nothing says what the target is for. A clarifying question asked
#: for it lists this under what was checked, so the user's answer is kept as declared intent.
NO_INTENT = "no declared, documented or inferable intent"


class GateAssessment(QMModel):
    state: GateState
    reasons: list[str]
    missing: list[str]
    """What is missing that only the user can supply (drives a clarifying question)."""

    def allows(self, kind: QuestionKind) -> bool:
        if kind is QuestionKind.CLARIFYING:
            return True
        return self.state in (GateState.READY, GateState.PARTIAL)

    @property
    def holds_loop(self) -> bool:
        """True when the loop should not run: discover or clarify first."""
        return self.state in (GateState.UNKNOWN, GateState.DISPUTED, GateState.STALE)


def assess(ctx: ReviewContext) -> GateAssessment:
    """Gate state from the claims and hypotheses in ``ctx``."""
    claims = [c for c in ctx.claims if c.status is not ClaimStatus.SUPERSEDED]
    reasons: list[str] = []
    missing: list[str] = []

    disputed = [c for c in claims if c.status is ClaimStatus.DISPUTED]
    if disputed:
        reasons.append(f"{len(disputed)} claim(s) are disputed")
        missing.extend(f"which is right: {c.statement}" for c in disputed[:3])
        return GateAssessment(state=GateState.DISPUTED, reasons=reasons, missing=missing)

    intents = [c for c in claims if c.kind in INTENT_KINDS]
    mapped = [
        c
        for c in claims
        if c.kind in MAP_KINDS and c.provenance is not ClaimProvenance.INFERRED and c.sources
    ]
    if not mapped and not intents:
        reasons.append("nothing about the target could be read or sourced")
        missing.append("what the target is and where QuestionMe can read it")
        return GateAssessment(state=GateState.UNKNOWN, reasons=reasons, missing=missing)
    if not intents:
        reasons.append(NO_INTENT)
        missing.append("what the target is for and which decision it feeds")
        return GateAssessment(state=GateState.UNKNOWN, reasons=reasons, missing=missing)

    stale = [c for c in claims if c.status is ClaimStatus.STALE]
    if stale:
        reasons.append(f"{len(stale)} claim(s) are stale and could not be refreshed")
        missing.extend(f"whether this still holds: {c.statement}" for c in stale[:3])
        return GateAssessment(state=GateState.STALE, reasons=reasons, missing=missing)

    partial = False
    if not mapped:
        partial = True
        reasons.append("only intent is known; no sourced claim about how it behaves")
    if not any(_firm_intent(c) for c in intents):
        partial = True
        reasons.append("intent is inferred, not declared or documented")
    key_unknowns = [
        h
        for h in ctx.hypotheses
        if h.kind is HypothesisKind.UNKNOWN
        and h.status in (HypothesisStatus.OPEN, HypothesisStatus.UNRESOLVED)
        and SEVERITY_RANK[h.stake_severity] <= SEVERITY_RANK[Severity.HIGH]
    ]
    if key_unknowns:
        partial = True
        reasons.append(f"{len(key_unknowns)} key fact(s) still unknown")
    if partial:
        return GateAssessment(state=GateState.PARTIAL, reasons=reasons, missing=[])
    return GateAssessment(
        state=GateState.READY, reasons=reasons or ["mapped with sources"], missing=[]
    )


def _firm_intent(claim: Claim) -> bool:
    """Declared by the user, or documented with a source to point at. Never a bare guess."""
    if claim.kind is ClaimKind.DECLARED_INTENT:
        return claim.provenance is not ClaimProvenance.INFERRED
    if claim.kind is ClaimKind.DOCUMENTED_INTENT:
        return claim.provenance is not ClaimProvenance.INFERRED and bool(claim.sources)
    return False
