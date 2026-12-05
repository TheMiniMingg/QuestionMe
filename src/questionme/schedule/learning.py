"""The monthly learning report: what your responses and outcomes say about the questions.

Once a month QuestionMe looks back over the previous month: per pack check and per domain,
how many questions were asked, answered, marked "!" or "changed my decision", dismissed as
bad (and why), and how many problems an earlier question had named. From that it proposes
changes, never makes them:

* a check whose questions you mostly dismiss: rank it lower, or switch it off;
* a check whose questions you mark "!" or that caught problems: rank it higher;
* the same for a whole domain;
* a switched-off check in a domain where you later logged problems nothing named: switch it
  back on.

Each proposal is a :class:`~questionme.schemas.ChangeProposal`. It is applied only after you
approve it (``questionme learning approve``) and the exams for its domains have passed on
your configured model (on the current version of each exam, as reviews require; a pass does
not expire, so exams are never taken again just to apply a proposal); otherwise it waits as
``blocked``. Applied
changes go to the overrides file (:mod:`questionme.schedule.overrides`) and can be reverted.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from questionme.i18n import list_sep, term, tr
from questionme.memory.measures import CHANGED_MY_DECISION, measures
from questionme.schedule.overrides import (
    CheckOverride,
    DomainOverride,
    Overrides,
    load_overrides,
    save_overrides,
)
from questionme.schemas import (
    Actor,
    ChangeProposal,
    Domain,
    ProposalKind,
    ProposalStatus,
    QualitySignal,
    Question,
    ResponseKind,
    utcnow,
)
from questionme.store import Store

DISMISS_DISABLE = 0.8
DISMISS_DOWN = 0.6
HIT_UP = 0.4


class LearningError(RuntimeError):
    pass


def month_bounds(month: str) -> tuple[datetime, datetime]:
    year, mon = (int(x) for x in month.split("-"))
    start = datetime(year, mon, 1, tzinfo=UTC)
    end = datetime(year + (mon == 12), mon % 12 + 1, 1, tzinfo=UTC)
    return start, end


def previous_month(now: datetime) -> str:
    first = now.astimezone(UTC).replace(day=1)
    last = first - timedelta(days=1)
    return f"{last.year:04d}-{last.month:02d}"


@dataclass
class Tally:
    asked: int = 0
    answered: int = 0
    dismissed: int = 0
    good: int = 0
    caught: int = 0
    reasons: list[str] = field(default_factory=list)
    domains: set[Domain] = field(default_factory=set)

    @property
    def dismiss_rate(self) -> float:
        return self.dismissed / self.answered if self.answered else 0.0

    @property
    def hit_rate(self) -> float:
        return (self.good + self.caught) / self.answered if self.answered else 0.0

    def as_evidence(self) -> dict[str, Any]:
        return {
            "asked": self.asked,
            "answered": self.answered,
            "dismissed": self.dismissed,
            "good_or_changed_decision": self.good,
            "problems_caught": self.caught,
            "dismiss_reasons": self.reasons[-5:],
        }


def tally(
    store: Store, start: datetime, end: datetime
) -> tuple[dict[str, Tally], dict[Domain, Tally]]:
    questions: dict[str, Question] = {
        q.id: q for q in store.questions.find() if start <= q.created_at < end
    }
    by_check: dict[str, Tally] = defaultdict(Tally)
    by_domain: dict[Domain, Tally] = defaultdict(Tally)

    def buckets(q: Question) -> list[Tally]:
        out = [by_domain[d] for d in q.domains[:1]]
        if q.provenance.check_id:
            t = by_check[q.provenance.check_id]
            t.domains.update(q.domains[:1])
            out.append(t)
        return out

    answered: set[str] = set()
    dismissed: set[str] = set()
    good: set[str] = set()
    for r in store.responses.find(responder_kind="user", order_by="created_at"):
        q = questions.get(r.question_id)
        if q is None:
            continue
        if r.question_id not in answered:
            answered.add(r.question_id)
            for t in buckets(q):
                t.answered += 1
        if r.kind is ResponseKind.DISMISS and q.id not in dismissed:
            dismissed.add(q.id)  # a question dismissed twice counts once
            for t in buckets(q):
                t.dismissed += 1
                if r.reason:
                    t.reasons.append(r.reason[:200])
        if (
            CHANGED_MY_DECISION in r.tags or r.kind is ResponseKind.GOOD_QUESTION
        ) and q.id not in good:
            good.add(q.id)
            for t in buckets(q):
                t.good += 1
    for q in questions.values():
        if q.quality is QualitySignal.GOOD and q.id not in good:
            good.add(q.id)
            for t in buckets(q):
                t.good += 1
        for t in buckets(q):
            t.asked += 1
    for p in store.problems.find():
        if p.link_confirmed and p.earlier_question_id in questions:
            for t in buckets(questions[p.earlier_question_id]):
                t.caught += 1
    return dict(by_check), dict(by_domain)


def _missed_domains(store: Store, start: datetime, end: datetime) -> dict[Domain, int]:
    out: dict[Domain, int] = defaultdict(int)
    for p in store.problems.find():
        if start <= p.occurred_at < end and p.no_earlier_question:
            for d in p.domains:
                out[d] += 1
    return dict(out)


def propose(store: Store, month: str, *, min_questions: int = 5) -> list[ChangeProposal]:
    """Store this month's proposals (superseding older open ones for the same subject)."""
    start, end = month_bounds(month)
    by_check, by_domain = tally(store, start, end)
    current = load_overrides()
    proposals: list[ChangeProposal] = []

    def add(
        kind: ProposalKind,
        subject: str,
        change: dict[str, Any],
        why: str,
        evidence: dict[str, Any],
        domains: list[Domain],
    ) -> None:
        proposals.append(
            ChangeProposal(
                id=ChangeProposal.make_id(),
                report_month=month,
                kind=kind,
                subject=subject,
                change=change,
                rationale=why,
                evidence=evidence,
                domains=domains,
            )
        )

    for check_id, t in sorted(by_check.items()):
        if t.answered < min_questions:
            continue
        ev, doms = t.as_evidence(), sorted(t.domains)
        existing = current.checks.get(check_id)
        if t.dismiss_rate >= DISMISS_DISABLE and t.caught == 0:
            if not (existing and existing.disabled):
                add(
                    ProposalKind.DISABLE_CHECK,
                    check_id,
                    {"disabled": True},
                    tr(
                        "You dismissed {dismissed} of {answered} answered questions from "
                        "{check} as bad, and none named a problem.",
                        dismissed=t.dismissed,
                        answered=t.answered,
                        check=check_id,
                    ),
                    ev,
                    doms,
                )
        elif t.dismiss_rate >= DISMISS_DOWN and t.caught == 0:
            add(
                ProposalKind.CHECK_WEIGHT,
                check_id,
                {"weight": 0.5},
                tr(
                    "You dismissed {dismissed} of {answered} answered questions from {check}; "
                    "rank its questions lower.",
                    dismissed=t.dismissed,
                    answered=t.answered,
                    check=check_id,
                ),
                ev,
                doms,
            )
        elif t.hit_rate >= HIT_UP:
            add(
                ProposalKind.CHECK_WEIGHT,
                check_id,
                {"weight": 1.5},
                tr(
                    "{useful} of {answered} answered questions from {check} were marked useful "
                    "or named a problem; rank its questions higher.",
                    useful=t.good + t.caught,
                    answered=t.answered,
                    check=check_id,
                ),
                ev,
                doms,
            )
    for domain, t in sorted(by_domain.items(), key=lambda kv: kv[0].value):
        if t.answered < 2 * min_questions:
            continue
        ev = t.as_evidence()
        if t.dismiss_rate >= DISMISS_DOWN and t.caught == 0:
            add(
                ProposalKind.DOMAIN_WEIGHT,
                domain.value,
                {"weight": 0.7},
                tr(
                    "You dismissed {dismissed} of {answered} answered questions in {domain}; "
                    "rank the domain lower.",
                    dismissed=t.dismissed,
                    answered=t.answered,
                    domain=term(domain),
                ),
                ev,
                [domain],
            )
        elif t.hit_rate >= HIT_UP:
            add(
                ProposalKind.DOMAIN_WEIGHT,
                domain.value,
                {"weight": 1.3},
                tr(
                    "{useful} of {answered} answered questions in {domain} were marked useful or "
                    "named a problem; rank the domain higher.",
                    useful=t.good + t.caught,
                    answered=t.answered,
                    domain=term(domain),
                ),
                ev,
                [domain],
            )
    missed = _missed_domains(store, start, end)
    for check_id, override in current.checks.items():
        if not override.disabled:
            continue
        doms = sorted(by_check.get(check_id, Tally()).domains)
        hit = [d for d in doms if missed.get(d)]
        if hit:
            add(
                ProposalKind.ENABLE_CHECK,
                check_id,
                {"disabled": False},
                tr(
                    "{check} is switched off, and you logged problems in {domains} that no "
                    "question named.",
                    check=check_id,
                    domains=list_sep().join(term(d) for d in hit),
                ),
                {"missed_problems": {d.value: missed[d] for d in hit}},
                hit,
            )

    with store.transaction():
        subjects = {p.subject for p in proposals}
        for old in store.proposals.find(status=ProposalStatus.PROPOSED.value):
            if old.subject in subjects and old.report_month != month:
                store.proposals.update(
                    old.model_copy(
                        update={
                            "status": ProposalStatus.SUPERSEDED,
                            "updated_at": utcnow(),
                            "note": tr("superseded by the {month} report", month=month),
                        }
                    )
                )
        for old in store.proposals.find(report_month=month, status=ProposalStatus.PROPOSED.value):
            store.proposals.update(
                old.model_copy(
                    update={
                        "status": ProposalStatus.SUPERSEDED,
                        "updated_at": utcnow(),
                        "note": "replaced when the report was made again",
                    }
                )
            )
        for p in proposals:
            store.proposals.add(p)
    return proposals


def render_report(store: Store, month: str, proposals: list[ChangeProposal]) -> str:
    start, end = month_bounds(month)
    m = measures(store, since=start)
    probs, qs = m["problems"], m["questions"]
    na = tr("n/a")
    lines = [
        "# " + tr("QuestionMe learning report, {month}", month=month),
        "",
        "## " + tr("How the questions did"),
        "",
        "- "
        + tr(
            "Questions asked: {asked}, answered: {answered}, marked useful or changed a "
            "decision: {useful}.",
            asked=qs["asked"],
            answered=qs["responded"],
            useful=qs["good_or_changed_decision"],
        ),
        "- "
        + tr(
            "Problems logged: {logged}; an earlier question named {caught}, none named "
            "{missed}, {waiting} wait for your link.",
            logged=probs["logged"],
            caught=probs["caught_before"],
            missed=probs["missed"],
            waiting=probs["awaiting_your_link"],
        ),
        "- "
        + tr(
            "Median lead time: {lead}; median time to act: {act}; questions per problem "
            "caught: {burden}.",
            lead=tr("{count} days", count=lead) if (lead := m["lead_time_days"]["median"]) else na,
            act=(
                tr("{count} minutes", count=act)
                if (act := m["time_to_act_minutes"]["median"])
                else na
            ),
            burden=m["burden"]["questions_per_problem_caught"] or na,
        ),
        "",
        tr("Counts, not rates, until there is enough history for rates to mean something."),
        "",
        "## " + tr("Proposed changes ({count})", count=len(proposals)),
        "",
    ]
    if not proposals:
        lines.append(tr("None this month: not enough answered questions to propose a change."))
    for p in proposals:
        lines += [
            f"- `{p.id}` {term(p.kind)} **{p.subject}** {p.change}: {p.rationale}",
            "  - "
            + tr(
                "Approve: `questionme learning approve {id}` · reject: "
                "`questionme learning reject {id}`",
                id=p.id,
            ),
        ]
    if proposals:
        lines += [
            "",
            tr(
                "Approved changes apply once the exams for their domains have passed on your "
                "model (`questionme learning apply`)."
            ),
            tr(
                "You can also approve or reject them on the QuestionMe page, under Problems "
                "and learning (`questionme open`, or Questions in the Mac app)."
            ),
        ]
    if m["dismiss_reasons"]:
        lines += ["", "## " + tr("Your dismiss reasons (latest)"), ""]
        lines += [f"- {r[:200]}" for r in m["dismiss_reasons"][-10:]]
    _ = end
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------
# Decisions and applying
# --------------------------------------------------------------------------------------


def decide(
    store: Store, proposal_id: str, *, user: Actor, approve: bool, note: str | None = None
) -> ChangeProposal:
    if not user.is_user:
        raise LearningError(tr("only the user approves or rejects a proposal"))
    p = store.proposals.get(proposal_id)
    if p is None:
        raise LearningError(tr("no proposal {id}", id=proposal_id))
    if p.status is not ProposalStatus.PROPOSED:
        raise LearningError(
            tr("{id} is {status}, not proposed", id=proposal_id, status=term(p.status))
        )
    now = utcnow()
    return store.proposals.update(
        p.model_copy(
            update={
                "status": ProposalStatus.APPROVED if approve else ProposalStatus.REJECTED,
                "decided_by": user,
                "decided_at": now,
                "updated_at": now,
                "note": note,
            }
        )
    )


def exam_gate(
    store: Store,
    p: ChangeProposal,
    *,
    provider: str | None = None,
    model: str | None = None,
    models: Sequence[tuple[str, str]] = (),
    now: datetime | None = None,
    exams: Mapping[Domain, Any] | None = None,
    settings: Any = None,
) -> tuple[list[str], list[Domain]]:
    """(exam result ids that switch the proposal's domains on, domains not switched on).

    A domain counts when its exam standing passes (every full run on the current exam
    pooled, :mod:`questionme.exams.standing`), for ``provider``/``model`` and each of
    ``models`` (every model reviews use): the rule reviews use, so a proposal never asks for
    an exam a review would not. A pass does not expire; a changed exam is what makes it stop
    counting. ``exams`` defaults to the installed packs' exams. Published runs that count
    under ``settings`` are pooled in (:mod:`questionme.exams.published`). The ids returned
    may name published runs, which live in the files shipped with that QuestionMe rather
    than in the store. ``now`` is kept for callers and is not used."""
    from questionme.exams.published import exam_rows
    from questionme.exams.standing import builtin_exams, standing

    current = builtin_exams() if exams is None else exams
    first: list[tuple[str, str]] = [(provider, model)] if provider and model else []
    wanted: list[tuple[str, str]] = list(dict.fromkeys([*first, *models]))
    if not wanted:
        raise ValueError("exam_gate needs a model")
    rows = {pv: exam_rows(store, pv, settings) for pv in {pv for pv, _ in wanted}}

    def passed(d: Domain) -> list[str] | None:
        ids: list[str] = []
        for pv, m in wanted:
            s = standing(rows[pv], d, m, exam=current.get(d))
            if not s.passed:
                return None
            ids += s.result_ids
        return ids

    if not p.domains:
        # No domain to examine: some domain must be switched on.
        taken = {r.domain for found in rows.values() for r in found}
        for d in sorted(taken, key=lambda d: d.value):
            ids = passed(d)
            if ids:
                return ids, []
        return [], [Domain.CORE_REASONING]
    out: list[str] = []
    missing: list[Domain] = []
    for d in p.domains:
        ids = passed(d)
        if ids is None:
            missing.append(d)
        else:
            out += ids
    return out, missing


def _apply_one(overrides: Overrides, p: ChangeProposal) -> None:
    if p.kind in (
        ProposalKind.CHECK_WEIGHT,
        ProposalKind.DISABLE_CHECK,
        ProposalKind.ENABLE_CHECK,
    ):
        cur = overrides.checks.get(p.subject, CheckOverride())
        update: dict[str, Any] = {"proposal_id": p.id}
        if "weight" in p.change:
            update["weight"] = float(p.change["weight"])
        if "disabled" in p.change:
            update["disabled"] = bool(p.change["disabled"])
        overrides.checks[p.subject] = cur.model_copy(update=update)
    elif p.kind is ProposalKind.DOMAIN_WEIGHT:
        overrides.domains[p.subject] = DomainOverride(
            weight=float(p.change.get("weight", 1.0)), proposal_id=p.id
        )


def rebuild_overrides(store: Store, *, without: str | None = None) -> Overrides:
    """The overrides that every applied proposal adds up to, in the order applied."""
    overrides = Overrides()
    applied = store.proposals.find(status=ProposalStatus.APPLIED.value)
    for p in sorted(applied, key=lambda x: (x.applied_at or x.created_at, x.id)):
        if p.id != without:
            _apply_one(overrides, p)
    return overrides


def apply_approved(
    store: Store, *, provider: str | None = None, model: str | None = None, base: Path | None = None
) -> list[ChangeProposal]:
    """Apply every approved (or blocked) proposal whose exams have passed, on every model
    reviews use (``provider``/``model`` replaces them, and counts only stored runs)."""
    settings: Any = None
    if provider is not None and model is not None:
        models = [(provider, model)]
    else:
        from questionme.config.settings import load_settings

        settings = load_settings(base)
        if settings.default_model is None:
            raise LearningError(
                tr("no model is configured, so exams cannot gate a change; run `questionme setup`")
            )
        # Exams examine every model a review uses (``step_models``, else the default).
        models = [(c.provider.value, c.model) for c in settings.review_models()]
    from questionme.exams.standing import builtin_exams

    out: list[ChangeProposal] = []
    overrides = load_overrides(base)
    changed = False
    exams = builtin_exams()
    for p in store.proposals.find(
        status=[ProposalStatus.APPROVED.value, ProposalStatus.BLOCKED.value], order_by="created_at"
    ):
        exam_ids, missing = exam_gate(store, p, models=models, exams=exams, settings=settings)
        now = utcnow()
        if missing:
            note = tr(
                "waiting for passing exams on {domains} for {model}: run "
                "`questionme exams run {packs}`",
                domains=list_sep().join(d.value for d in missing),
                model=list_sep().join(m for _, m in models),
                # Pack ids, which `exams run` takes, even for a topic already on.
                packs=" ".join(exams[d].pack_id if d in exams else d.value for d in missing),
            )
            out.append(
                store.proposals.update(
                    p.model_copy(
                        update={"status": ProposalStatus.BLOCKED, "note": note, "updated_at": now}
                    )
                )
            )
            continue
        _apply_one(overrides, p)
        changed = True
        out.append(
            store.proposals.update(
                p.model_copy(
                    update={
                        "status": ProposalStatus.APPLIED,
                        "applied_at": now,
                        "updated_at": now,
                        "exam_result_ids": exam_ids,
                        "note": None,
                    }
                )
            )
        )
    if changed:
        save_overrides(overrides, base)
    return out


def revert(
    store: Store, proposal_id: str, *, user: Actor, base: Path | None = None
) -> ChangeProposal:
    """Undo an applied change: the overrides are rebuilt from every other applied one."""
    if not user.is_user:
        raise LearningError(tr("only the user reverts a change"))
    p = store.proposals.get(proposal_id)
    if p is None or p.status is not ProposalStatus.APPLIED:
        raise LearningError(tr("{id} is not an applied proposal", id=proposal_id))
    save_overrides(rebuild_overrides(store, without=p.id), base)
    return store.proposals.update(
        p.model_copy(
            update={
                "status": ProposalStatus.SUPERSEDED,
                "updated_at": utcnow(),
                "note": "reverted by you",
            }
        )
    )
