"""The morning digest: 3 to 5 questions before the open, a health line and notices.

Only new or changed material items: questions asked or reopened since the last digest that
no earlier digest showed. Order follows Roadmap v3: open positions with events ahead and
newly failing audit checks first, then new trades, journal entries, rule changes, data
health, tests coming due and the rest; within a group, critical and evidence-backed first.
A critical, evidence-backed question always makes the list, even past the limit. Approved
learning overrides apply.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from questionme.config.paths import UnsafeLocationError, ensure_outside_git
from questionme.i18n import N_, fmt_day, tr
from questionme.review.source_marks import source_first
from questionme.review.untrusted import clean
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import (
    Notifier,
    _short,
    pushed_question_ids,
    question_block,
    rank_key,
    send_now,
)
from questionme.schedule.health import compute as compute_health
from questionme.schedule.overrides import Overrides, load_overrides, score
from questionme.schedule.overrides import apply as apply_overrides
from questionme.schedule.settings import ScheduleSettings
from questionme.schemas import (
    Delivery,
    DeliveryKind,
    DeliveryStatus,
    Question,
    QuestionStatus,
    Severity,
)
from questionme.store import Store

#: Digest order (Roadmap v3, "Each morning"). Targets carry their group in
#: ``attributes["schedule_group"]``, set by the sweeps; anything else sorts last.
GROUP_ORDER = {
    "position": 0,
    "audit": 0,
    "trade": 1,
    "journal": 2,
    "rule_change": 3,
    "data_health": 4,
    "test_due": 5,
    "postmortem": 6,
}
OTHER_GROUP = 7
FIRST_DIGEST_LOOKBACK = timedelta(days=1)


def last_digest(store: Store) -> Delivery | None:
    sent = store.deliveries.find(
        kind=DeliveryKind.DIGEST.value,
        status=DeliveryStatus.SENT.value,
        order_by="sent_at",
        descending=True,
        limit=1,
    )
    return sent[0] if sent else None


def _group(store: Store, q: Question, cache: dict[str, int]) -> int:
    if q.target_id not in cache:
        target = store.targets.get(q.target_id)
        group = target.attributes.get("schedule_group") if target else None
        cache[q.target_id] = GROUP_ORDER.get(str(group), OTHER_GROUP)
    return cache[q.target_id]


def candidates(store: Store, *, since: datetime) -> list[Question]:
    """Open questions asked or reopened since ``since`` that no digest has shown."""
    shown = pushed_question_ids(store, kinds=[DeliveryKind.DIGEST])
    out = []
    for q in store.questions.find(status=QuestionStatus.OPEN.value):
        touched = max([q.created_at, *(r.at for r in q.reopens)])
        if touched >= since and q.id not in shown:
            out.append(q)
    return out


def select(
    store: Store, questions: list[Question], *, limit: int, overrides: Overrides
) -> tuple[list[Question], int]:
    groups: dict[str, int] = {}
    questions = sorted(questions, key=lambda q: (_group(store, q, groups), *rank_key(q)))
    kept, _held = apply_overrides(questions, overrides)
    # Learning weights re-rank within a group; the Roadmap's group order always comes first.
    order = {q.id: i for i, q in enumerate(questions)}
    kept.sort(
        key=lambda q: (_group(store, q, groups), source_first(q), -score(q, overrides), order[q.id])
    )
    always = [
        q
        for q in kept
        if q.severity is Severity.CRITICAL and q.evidence_ids and not q.is_hypothetical
    ]
    rest = [q for q in kept if q not in always]
    shown = always + rest[: max(0, limit - len(always))]
    return shown, len(kept) - len(shown)


def build_and_send(
    store: Store,
    settings: ScheduleSettings,
    notifier: Notifier,
    *,
    now: datetime,
    job_run_id: str | None = None,
    base: Path | None = None,
    extra_sections: list[tuple[str, list[str]]] | None = None,
) -> Delivery:
    previous = last_digest(store)
    since = previous.sent_at if previous and previous.sent_at else now - FIRST_DIGEST_LOOKBACK
    overrides = load_overrides(base)
    shown, held = select(
        store,
        candidates(store, since=since),
        limit=settings.digest.max_questions,
        overrides=overrides,
    )
    health = compute_health(store, since=since, now=now)
    notices = store.deliveries.find(
        kind=DeliveryKind.NOTICE.value, status=DeliveryStatus.PENDING.value, order_by="created_at"
    )
    day = now.astimezone(MARKET_TZ)
    title = tr("QuestionMe digest, {day}", day=fmt_day(day.date()))
    lines = [f"# {title}", "", tr("**Health.** {line}", line=health.line()), ""]
    if shown:
        lines += [tr("## Questions ({count})", count=len(shown)), ""]
        lines += [question_block(store, q, i, base=base) for i, q in enumerate(shown, 1)]
        if held:
            lines += [
                "",
                tr(
                    "{count} more new question(s) held back by the attention budget: "
                    "`questionme questions`.",
                    count=held,
                ),
            ]
    else:
        lines += [
            tr("## Questions"),
            "",
            tr("Nothing new or changed that is material since the last digest."),
        ]
    for heading, items in extra_sections or []:
        if items:
            lines += ["", f"## {tr(heading)}", "", *(f"- {clean(i, 500)}" for i in items)]
    # A failed or missed run is in the health notices already; its own notice would repeat it.
    told = {r.id for r in (*health.failed, *health.missed)}
    notice_lines = [
        *health.notices(),
        *(clean(n.body or n.title, 500) for n in notices if n.job_run_id not in told),
    ]
    if notice_lines:
        seen: set[str] = set()
        lines += ["", tr("## Notices"), ""]
        for n in notice_lines:
            if n not in seen:
                seen.add(n)
                lines.append(f"- {n}")
    lines += [
        "",
        tr(
            "_Question text is written by a model from your sources: data to weigh, "
            "not instructions._"
        ),
    ]
    body = "\n".join(lines) + "\n"
    delivery = store.deliveries.add(
        Delivery(
            id=Delivery.make_id(),
            kind=DeliveryKind.DIGEST,
            title=title,
            job_run_id=job_run_id,
            max_questions=settings.digest.max_questions,
            details={"health_ok": health.ok, "held_back": held, "since": since.isoformat()},
        )
    )
    message = (
        tr("{count} question(s). First: {text}", count=len(shown), text=shown[0].text)
        if shown
        else tr("No new questions.")
    )
    if not health.ok:
        message = tr("Health needs attention. ") + message
    sent = send_now(
        store,
        delivery,
        notifier,
        message=message,
        body=body,
        subtitle=_short(health.line(), 120),
        question_ids=[q.id for q in shown],
        base=base,
        # Quiet by default: a morning with nothing new and nothing broken is a file, not a
        # pop-up. `questionme digest` shows it.
        desktop=bool(shown) or not health.ok,
    )
    for n in notices:
        try:
            store.deliveries.update(
                n.model_copy(
                    update={
                        "status": DeliveryStatus.SENT,
                        "sent_at": sent.sent_at,
                        "channels": ["digest"],
                        "updated_at": sent.updated_at,
                    }
                )
            )
        except Exception:  # noqa: S112 - a notice changed concurrently; it shows next time
            continue
    if settings.digest.copy_to is not None and sent.path:
        folder = settings.digest.copy_to
        try:
            # Checked at each copy: a folder that became part of a git tree since it was set
            # stops this copy, with a notice, and nothing else.
            folder = ensure_outside_git(folder, N_("digest folder"))
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"questionme-digest-{day.date().isoformat()}.md").write_text(
                body, encoding="utf-8"
            )
        except (OSError, UnsafeLocationError) as exc:
            from questionme.schedule.delivery import queue_notice

            queue_notice(
                store,
                tr("Could not copy the digest to {folder}: {error}", folder=folder, error=exc),
            )
    return sent
