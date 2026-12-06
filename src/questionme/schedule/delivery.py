"""Getting questions in front of the user: desktop notifications, files and notices.

* Notifications go to the desktop: ``terminal-notifier`` when it is installed (a click opens
  the full text), otherwise AppleScript's ``display notification`` on macOS and
  ``notify-send`` on Linux. Text is passed as program arguments, never spliced into a
  script, so question text cannot run anything.
* Every delivery is also written as a Markdown file in the data folder
  (``deliveries/<date>/``), so the full text is always there.
* A delivery that waits for reviews is sent once they finish, or at ``due_by`` with a note
  saying which are still running.
* A critical, evidence-backed question from any review is pushed at once, even in quiet
  hours, and never twice.
* A high or critical, evidence-backed **data problem** (data and systems integrity, or a
  data-integrity question) is pushed as soon as a review finds it rather than left for the
  digest: bad data feeds every decision made on it. Outside quiet hours only; one found in
  quiet hours goes out at the first tick after them. Never twice.
* Notices (a failed or missed run) go into the next digest; urgent ones also to the desktop.

Question text is written by a model from fetched sources: it is shown as quoted data.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Protocol

from questionme.config.paths import data_dir
from questionme.i18n import item_sep, list_sep, term, tr
from questionme.present.where import Place
from questionme.review.adhoc import without_figure_suffix
from questionme.review.untrusted import clean
from questionme.schedule.overrides import Overrides, load_overrides
from questionme.schedule.overrides import apply as apply_overrides
from questionme.schedule.settings import NotificationSettings, ScheduleSettings
from questionme.schemas import (
    SEVERITY_RANK,
    Delivery,
    DeliveryKind,
    DeliveryStatus,
    Domain,
    Question,
    QuestionCategory,
    QuestionStatus,
    Review,
    ReviewStatus,
    Severity,
    utcnow,
)
from questionme.store import Store, VersionConflictError

log = logging.getLogger(__name__)

DELIVERIES_DIRNAME = "deliveries"
FINISHED_REVIEW = frozenset({ReviewStatus.DONE, ReviewStatus.FAILED, ReviewStatus.CANCELLED})
#: How far back "already pushed" is checked.
PUSHED_LOOKBACK = timedelta(days=60)
#: The most questions one critical push carries (``Delivery.max_questions`` allows 30).
MAX_PUSHED = 30
#: How old a data problem may be and still be pushed (one found in quiet hours waits).
DATA_PUSH_WINDOW = timedelta(hours=24)


class NotifyError(RuntimeError):
    pass


# --------------------------------------------------------------------------------------
# Notifiers
# --------------------------------------------------------------------------------------


class Notifier(Protocol):
    name: str

    def send(
        self,
        title: str,
        message: str,
        *,
        subtitle: str | None = None,
        open_path: Path | None = None,
    ) -> None: ...


def _run(argv: list[str], *, timeout: float = 15) -> None:
    try:
        result = subprocess.run(  # noqa: S603 - fixed program, text passed as arguments
            argv, capture_output=True, text=True, timeout=timeout, check=False
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise NotifyError(f"{argv[0]} failed: {exc}") from exc
    if result.returncode != 0:
        raise NotifyError(f"{argv[0]} exited {result.returncode}: {result.stderr.strip()[:300]}")


def _short(text: str, limit: int) -> str:
    text = " ".join(clean(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _figure_label(label: str, limit: int) -> str:
    """A figure's label cut to ``limit``, keeping its "computed ad hoc" ending whole."""
    base = without_figure_suffix(label)
    suffix = label[len(base) :]
    return _short(base, max(limit - len(suffix), 20)) + suffix


def open_page_command() -> str:
    """The shell command a notification click runs: ``questionme open`` from this install."""
    import shlex

    from questionme.onboarding.install import questionme_argv

    return shlex.join([*questionme_argv(), "open"])


class MacNotifier:
    """macOS Notification Center."""

    name = "desktop"
    opens_page = True
    """``send`` takes ``open_page``: a click on a notice about questions opens their page."""

    def __init__(self, terminal_notifier: str | None = None) -> None:
        self.terminal_notifier = (
            terminal_notifier
            if terminal_notifier is not None
            else shutil.which("terminal-notifier")
        )  # "" turns it off
        self.last_via: str | None = None
        """How the last notice went out: ``terminal-notifier`` or ``osascript``."""

    def send(
        self,
        title: str,
        message: str,
        *,
        subtitle: str | None = None,
        open_path: Path | None = None,
        open_page: bool = False,
    ) -> None:
        title, message = _short(title, 120), _short(message, 400)
        sub = _short(subtitle, 120) if subtitle else ""
        if self.terminal_notifier:
            argv = [
                self.terminal_notifier,
                "-title",
                title,
                "-message",
                message or " ",
                "-group",
                "questionme",
            ]
            if sub:
                argv += ["-subtitle", sub]
            if open_page:
                # Questions: a click opens the local page with the tap buttons.
                argv += ["-execute", open_page_command()]
            elif open_path is not None:
                # A report or notice: a click opens that file.
                argv += ["-open", open_path.resolve().as_uri()]
            try:
                # It answers at once when it works; one that hangs is not waited on long.
                _run(argv, timeout=5)
            except NotifyError as exc:
                # A terminal-notifier that hangs or fails (an old copy, not allowed to
                # notify): macOS's own notifications still work, so the notice is not lost.
                # It is not tried again by this notifier.
                log.warning("terminal-notifier failed, using osascript: %s", exc)
                self.terminal_notifier = ""
            else:
                self.last_via = "terminal-notifier"
                return
        script = (
            "on run argv\n"
            "display notification (item 2 of argv) with title (item 1 of argv) "
            "subtitle (item 3 of argv)\n"
            "end run"
        )
        _run(["/usr/bin/osascript", "-e", script, title, message or " ", sub])
        self.last_via = "osascript"


class LinuxNotifier:
    name = "desktop"

    def send(
        self,
        title: str,
        message: str,
        *,
        subtitle: str | None = None,
        open_path: Path | None = None,
    ) -> None:
        exe = shutil.which("notify-send")
        if exe is None:
            raise NotifyError(tr("notify-send is not installed"))
        body = _short(message, 400)
        if subtitle:
            body = _short(subtitle, 120) + "\n" + body
        if open_path is not None:
            body += f"\n{open_path}"
        # Many notification servers read the body as markup (links, images), others show it
        # as plain text: swap the angle brackets for look-alikes, so question text cannot
        # plant a clickable link and nothing shows as an escaped entity.
        body = body.replace("<", "\u2039").replace(">", "\u203a")
        _run([exe, "--app-name=QuestionMe", "--", _short(title, 120), body])


class NullNotifier:
    """No desktop: deliveries are only written to files (and kept for tests)."""

    name = "none"

    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str | None]] = []

    def send(
        self,
        title: str,
        message: str,
        *,
        subtitle: str | None = None,
        open_path: Path | None = None,
    ) -> None:
        self.sent.append((title, message, subtitle))


def default_notifier(settings: NotificationSettings) -> Notifier:
    if not settings.desktop or os.environ.get("QUESTIONME_NO_DESKTOP"):
        return NullNotifier()
    if sys.platform == "darwin":
        return MacNotifier()
    if sys.platform.startswith("linux") and shutil.which("notify-send"):
        return LinuxNotifier()
    return NullNotifier()


def in_quiet_hours(settings: NotificationSettings, now: datetime) -> bool:
    if not settings.quiet_start or not settings.quiet_end:
        return False
    local = now.astimezone().time()
    start = time.fromisoformat(settings.quiet_start)
    end = time.fromisoformat(settings.quiet_end)
    if start <= end:
        return start <= local < end
    return local >= start or local < end


# --------------------------------------------------------------------------------------
# Files
# --------------------------------------------------------------------------------------


def deliveries_dir(base: Path | None = None) -> Path:
    folder = (base or data_dir()) / DELIVERIES_DIRNAME
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


def write_file(
    delivery: Delivery, body: str, *, base: Path | None = None, name: str | None = None
) -> Path:
    day = (delivery.sent_at or utcnow()).astimezone().date().isoformat()
    folder = deliveries_dir(base) / day
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / (name or f"{delivery.kind.value}-{delivery.id}.md")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(body, encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)
    return path


# --------------------------------------------------------------------------------------
# Rendering questions
# --------------------------------------------------------------------------------------


#: Lines of a presentation's text version shown in a digest or notification file.
VISUAL_TEXT_LINES = 14
_BACKTICKS = re.compile(r"`+")


def _fence(text: str) -> str:
    """A code fence longer than any run of backticks in ``text``, so quoted data (a code
    line, a cell) can never close it and turn into Markdown."""
    longest = max((len(run) for run in _BACKTICKS.findall(text)), default=0)
    return "`" * max(3, longest + 1)


def visual_lines(q: Question, base: Path | None = None, places: Sequence[Place] = ()) -> list[str]:
    """A question's chart, table or other format in a Markdown delivery: what it is, its
    text version (quoted), and a link to the page with the picture."""
    p = q.presentation
    if p is None:
        return []
    from questionme.config.paths import UnsafeLocationError
    from questionme.present import files
    from questionme.present.build import data_text
    from questionme.present.render import format_name

    lines = [
        "   - "
        + tr(
            "Shown as a {format}: {title}",
            format=format_name(p.format),
            title=_short(p.title, 160),
        )
    ]
    text = clean(data_text(p), 6000).splitlines()
    if p.mark_note:
        text.append(tr("Marked: {note}", note=_short(p.mark_note, 300)))
    if len(text) > VISUAL_TEXT_LINES:
        more = len(text) - VISUAL_TEXT_LINES + 1
        text = [
            *text[: VISUAL_TEXT_LINES - 1],
            tr("… {count} more line(s) on the page", count=more),
        ]
    body = "\n".join(text)
    fence = _fence(body)
    lines += [f"     {fence}", *(f"     {t}" for t in text), f"     {fence}"]
    try:
        written = files.write_visuals(q, base, places)
    except (OSError, UnsafeLocationError) as exc:
        log.warning("could not write the picture for %s: %s", q.id, exc)
        written = None
    show = f"`questionme show {q.id} --open`"
    if written is not None:
        lines.append(
            "   - "
            + tr(
                "Picture: [open the page]({url}) or {command}",
                # In <>, so a ")" or space in the data folder's path cannot end the link.
                url=f"<{written.html_url}>",
                command=show,
            )
        )
    else:
        lines.append("   - " + tr("Picture: {command}", command=show))
    return lines


#: Places shown under a question in a Markdown delivery (the most precise first).
WHERE_IN_DELIVERY = 3
_MD_SPECIAL = re.compile(r"([\\`*_\[\]()<>#|])")


def _md_text(text: str) -> str:
    """Text safe inside Markdown link text: its special characters escaped."""
    return _MD_SPECIAL.sub(r"\\\1", text)


def where_line(places: Sequence[Place]) -> str | None:
    """ "Where to look" for a Markdown delivery: each place as a link (``https`` or
    ``file://``), with the local path and line to copy."""
    parts = []
    for p in places[:WHERE_IN_DELIVERY]:
        label = _md_text(_short(p.label, 120))
        part = f"[{label}](<{p.url}>)" if p.url else label
        if p.path_line:
            part += tr(" ({detail})", detail=f"`{p.path_line.replace('`', '')}`")
        parts.append(part)
    if not parts:
        return None
    return "   - " + tr("Where to look: {places}", places=" · ".join(parts))


def question_block(store: Store, q: Question, number: int, *, base: Path | None = None) -> str:
    from questionme.present.where import question_places
    from questionme.review.source_marks import issue_label, source_issue

    places = question_places(store, q)
    target = store.targets.get(q.target_id)
    issue = source_issue(q)
    labels = " · ".join(
        [
            *([issue_label(issue)] if issue is not None else []),
            term(q.severity),
            *(term(c) for c in q.categories[:2]),
            *(term(d) for d in q.domains[:1]),
        ]
    )
    if target:
        labels = tr("{labels} · on {target}", labels=labels, target=_short(target.short_name, 120))
    lines = [f"{number}. **{_short(q.text, 600)}**", f"   - {labels}"]
    where = where_line(places)
    if where:
        lines.append(where)
    if q.priorities:
        lines.append(
            "   - "
            + tr(
                "Touches your priorities: {priorities}",
                priorities=_short(list_sep().join(q.priorities), 200),
            )
        )
    lines += [
        "   - " + tr("Why it matters: {text}", text=_short(q.why_it_matters, 600)),
        "   - " + tr("What would settle it: {text}", text=_short(q.what_would_resolve, 600)),
    ]
    if q.hypothetical_premise:
        lines.append(
            "   - "
            + tr(
                "Hypothetical, premise not verified: {premise}",
                premise=_short(q.hypothetical_premise, 300),
            )
        )
    if q.figures:
        figs = item_sep().join(f"{_figure_label(f.label, 80)} {f.value}" for f in q.figures[:4])
        lines.append("   - " + tr("Figures (computed): {figures}", figures=figs))
    if q.reopens:
        lines.append("   - " + tr("Reopened: {reason}", reason=_short(q.reopens[-1].reason, 200)))
    lines += visual_lines(q, base, places)
    lines.append(
        "   - "
        + tr(
            "Respond: `questionme respond {id} up|down|good|dismiss` (or tap it in Claude)",
            id=q.id,
        )
    )
    return "\n".join(lines)


def rank_key(q: Question) -> tuple[int, int, int, float]:
    """Order to show questions in: a source a review could not use first (it says what
    the others could not check), then most serious, backed by evidence, newest."""
    from questionme.review.source_marks import source_first

    backed = 0 if q.evidence_ids and not q.is_hypothetical else 1
    return (source_first(q), SEVERITY_RANK[q.severity], backed, -q.created_at.timestamp())


def pushed_question_ids(
    store: Store, *, now: datetime | None = None, kinds: Iterable[DeliveryKind] | None = None
) -> set[str]:
    """Questions already put in front of the user (sent notifications and digests)."""
    since = (now or utcnow()) - PUSHED_LOOKBACK
    wanted = set(kinds) if kinds is not None else {DeliveryKind.NOTIFICATION, DeliveryKind.DIGEST}
    out: set[str] = set()
    for d in store.deliveries.find(status=DeliveryStatus.SENT.value):
        if d.kind in wanted and (d.sent_at is None or d.sent_at >= since):
            out.update(d.question_ids)
    return out


def review_questions(store: Store, reviews: Sequence[Review]) -> list[Question]:
    seen: set[str] = set()
    out: list[Question] = []
    for review in reviews:
        ids = [*review.question_ids, *review.reopened_question_ids]
        for qid in ids:
            if qid in seen:
                continue
            q = store.questions.get(qid)
            if q is not None and q.status is QuestionStatus.OPEN:
                seen.add(qid)
                out.append(q)
    return out


# --------------------------------------------------------------------------------------
# Notices
# --------------------------------------------------------------------------------------


def queue_notice(
    store: Store, text: str, *, job_run_id: str | None = None, urgent: bool = False
) -> Delivery:
    delivery = Delivery(
        id=Delivery.make_id(),
        kind=DeliveryKind.NOTICE,
        title=_short(text, 300) or tr("Notice"),
        body=clean(text, 4000),
        job_run_id=job_run_id,
        details={"urgent": urgent},
    )
    return store.deliveries.add(delivery)


# --------------------------------------------------------------------------------------
# Sending
# --------------------------------------------------------------------------------------


@dataclass
class FlushReport:
    sent: list[str] = field(default_factory=list)
    suppressed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)


def _save(store: Store, delivery: Delivery, **update: object) -> Delivery:
    for _ in range(3):
        try:
            return store.deliveries.update(
                delivery.model_copy(update={**update, "updated_at": utcnow()})
            )
        except VersionConflictError:
            latest = store.deliveries.get(delivery.id)
            if latest is None or latest.status is not DeliveryStatus.PENDING:
                return latest or delivery
            delivery = latest
    raise VersionConflictError(f"delivery {delivery.id} kept changing")


def send_now(
    store: Store,
    delivery: Delivery,
    notifier: Notifier,
    *,
    message: str,
    body: str,
    subtitle: str | None = None,
    question_ids: Sequence[str] = (),
    base: Path | None = None,
    desktop: bool = True,
) -> Delivery:
    """Write the delivery's file, show it on the desktop and mark it sent (or failed)."""
    now = utcnow()
    path = write_file(delivery.model_copy(update={"sent_at": now}), body, base=base)
    channels = ["file"]
    error = None
    if desktop:
        try:
            extra = (
                {"open_page": True}
                if question_ids and getattr(notifier, "opens_page", False)
                else {}
            )
            notifier.send(delivery.title, message, subtitle=subtitle, open_path=path, **extra)
            if notifier.name != "none":
                channels.append(notifier.name)
        except NotifyError as exc:
            error = str(exc)
            log.warning("desktop notification failed: %s", exc)
    return _save(
        store,
        delivery,
        status=DeliveryStatus.SENT,
        sent_at=now,
        body=body[:20_000],
        path=str(path),
        channels=channels,
        question_ids=list(question_ids),
        error=error,
    )


def flush_pending(
    store: Store,
    notifier: Notifier,
    settings: ScheduleSettings,
    *,
    now: datetime | None = None,
    base: Path | None = None,
    overrides: Overrides | None = None,
) -> FlushReport:
    """Send pending notifications and reports whose reviews have finished or are due."""
    now = now or utcnow()
    if overrides is None:
        overrides = load_overrides(base)
    report = FlushReport()
    pending = store.deliveries.find(status=DeliveryStatus.PENDING.value, order_by="created_at")
    urgent = [
        d
        for d in pending
        if d.kind is DeliveryKind.NOTICE
        and d.details.get("urgent")
        and not d.details.get("desktop_sent")
    ]
    # Urgent notices (a failed or missed run) wait out quiet hours, and several go as one.
    if urgent and not in_quiet_hours(settings.notifications, now):
        first = urgent[0]
        title = tr(
            "QuestionMe: {name}",
            name=first.title
            if len(urgent) == 1
            else tr("{count} scheduler problems", count=len(urgent)),
        )
        body = first.body or first.title
        if len(urgent) > 1:
            body += tr(" And {count} more: `questionme schedule status`.", count=len(urgent) - 1)
        try:
            notifier.send(title, body)
        except NotifyError as exc:
            log.warning("notice notification failed: %s", exc)
        for d in urgent:
            _save(store, d, details={**d.details, "desktop_sent": True})
    for delivery in pending:
        if delivery.kind is DeliveryKind.DIGEST:
            continue  # the digest job renders its own
        if delivery.kind is DeliveryKind.NOTICE:
            continue  # notices stay pending until a digest shows them
        reviews = [r for rid in delivery.review_ids if (r := store.reviews.get(rid)) is not None]
        unfinished = [r for r in reviews if r.status not in FINISHED_REVIEW]
        due = delivery.due_by is not None and now >= delivery.due_by
        if unfinished and not due:
            report.waiting.append(delivery.id)
            continue
        already = pushed_question_ids(store, now=now)
        questions = [q for q in review_questions(store, reviews) if q.id not in already]
        questions.sort(key=rank_key)
        questions, _held = apply_overrides(questions, overrides)
        limit = delivery.max_questions or 3
        shown = questions[:limit]
        failed_reviews = [r for r in reviews if r.status is ReviewStatus.FAILED]
        # Finished, but a step failed: what it shows may not be all there is.
        incomplete = [r for r in reviews if r.status is ReviewStatus.DONE and r.error]
        notes: list[str] = []
        if unfinished:
            notes.append(
                tr(
                    "{count} review(s) still running; their questions go in the next digest.",
                    count=len(unfinished),
                )
            )
        if failed_reviews:
            notes.append(
                tr(
                    "{count} review(s) failed: {errors}",
                    count=len(failed_reviews),
                    errors=item_sep().join(
                        _short(r.error or tr("unknown error"), 160) for r in failed_reviews[:3]
                    ),
                )
            )
        if incomplete:
            notes.append(
                tr(
                    "{count} review(s) finished with a failed step, so they may have missed "
                    "something: {errors}",
                    count=len(incomplete),
                    errors=item_sep().join(_short(r.error or "", 160) for r in incomplete[:3]),
                )
            )
        if not shown and not failed_reviews and not incomplete:
            _save(
                store,
                delivery,
                status=DeliveryStatus.SUPPRESSED,
                details={**delivery.details, "why": "no new open questions", "notes": notes},
            )
            report.suppressed.append(delivery.id)
            continue
        quiet = in_quiet_hours(settings.notifications, now) and not any(
            q.severity is Severity.CRITICAL for q in shown
        )
        body_lines = [f"# {delivery.title}", ""]
        body_lines += [question_block(store, q, i, base=base) for i, q in enumerate(shown, 1)]
        if len(questions) > len(shown):
            body_lines += [
                "",
                tr("{count} more in the next digest.", count=len(questions) - len(shown)),
            ]
        body_lines += ["", *(f"_{n}_" for n in notes)]
        message = _short(shown[0].text, 220) if shown else (notes[0] if notes else delivery.title)
        if len(shown) > 1:
            message += tr(" (+{count} more)", count=len(shown) - 1)
        sent = send_now(
            store,
            delivery,
            notifier,
            message=message,
            body="\n".join(body_lines) + "\n",
            subtitle=tr("{count} question(s)", count=len(shown)) if shown else tr("review problem"),
            question_ids=[q.id for q in shown],
            base=base,
            desktop=not quiet,
        )
        (report.sent if sent.status is DeliveryStatus.SENT else report.failed).append(sent.id)
    return report


def push_critical(
    store: Store,
    notifier: Notifier,
    settings: ScheduleSettings,
    *,
    since: datetime,
    now: datetime | None = None,
    base: Path | None = None,
) -> Delivery | None:
    """Push critical, evidence-backed open questions created or reopened since ``since``."""
    from questionme.memory.feedback import is_critical_and_backed

    if not settings.notifications.critical_at_once:
        return None
    now = now or utcnow()
    already = pushed_question_ids(store, now=now)
    fresh: list[Question] = []
    for q in store.questions.find(
        status=QuestionStatus.OPEN.value, severity=Severity.CRITICAL.value
    ):
        touched = max([q.created_at, *(r.at for r in q.reopens)])
        if touched < since or q.id in already:
            continue
        if is_critical_and_backed(store, q):
            fresh.append(q)
    if not fresh:
        return None
    fresh.sort(key=rank_key)
    # A delivery holds at most MAX_PUSHED questions; the rest are named in the body and
    # stay open for the digest. Without the cap the record is refused and every later tick
    # fails at this step (its `since` never moves on), so nothing else gets delivered.
    more = len(fresh) - MAX_PUSHED
    fresh = fresh[:MAX_PUSHED]
    delivery = store.deliveries.add(
        Delivery(
            id=Delivery.make_id(),
            kind=DeliveryKind.NOTIFICATION,
            title=(
                tr("QuestionMe: critical ({count})", count=len(fresh))
                if len(fresh) > 1
                else tr("QuestionMe: critical")
            ),
            max_questions=len(fresh),
            details={"critical": True},
        )
    )
    lines = [
        f"# {delivery.title}",
        "",
        *(question_block(store, q, i, base=base) for i, q in enumerate(fresh, 1)),
    ]
    if more > 0:
        lines += [
            "",
            tr("{count} more critical question(s): `questionme questions`.", count=more),
        ]
    body = "\n".join(lines)
    target = store.targets.get(fresh[0].target_id)
    return send_now(
        store,
        delivery,
        notifier,
        message=_short(fresh[0].text, 220),
        body=body + "\n",
        subtitle=_short(target.short_name, 100) if target else None,
        question_ids=[q.id for q in fresh],
        base=base,
    )


def is_data_problem(q: Question) -> bool:
    """About the data or the systems that produce it."""
    return (
        Domain.DATA_SYSTEMS_INTEGRITY in q.domains
        or QuestionCategory.DATA_INTEGRITY in q.categories
    )


def _backed(store: Store, q: Question) -> bool:
    """Its premise is established: not hypothetical, and a tool verified evidence it cites."""
    if q.is_hypothetical:
        return False
    for eid in q.evidence_ids:
        ev = store.evidence.get(eid)
        if ev is not None and ev.verification is not None:
            return True
    return False


def push_data_problems(
    store: Store,
    notifier: Notifier,
    settings: ScheduleSettings,
    *,
    now: datetime | None = None,
    base: Path | None = None,
) -> Delivery | None:
    """Push high or critical, evidence-backed data problems found in the last day that have
    not been put in front of the user yet. Run after :func:`push_critical`, which takes the
    critical ones at once, even in quiet hours."""
    if not settings.notifications.data_problems_at_once:
        return None
    now = now or utcnow()
    if in_quiet_hours(settings.notifications, now):
        return None  # held, not dropped: the window reaches back past the quiet hours
    already = pushed_question_ids(store, now=now)
    fresh: list[Question] = []
    for severity in (Severity.CRITICAL, Severity.HIGH):
        for q in store.questions.find(status=QuestionStatus.OPEN.value, severity=severity.value):
            touched = max([q.created_at, *(r.at for r in q.reopens)])
            if touched < now - DATA_PUSH_WINDOW or q.id in already:
                continue
            if is_data_problem(q) and _backed(store, q):
                fresh.append(q)
    # A check the user switched off in the learning report stays off here too.
    fresh, _held = apply_overrides(fresh, load_overrides(base))
    if not fresh:
        return None
    fresh.sort(key=rank_key)
    more = len(fresh) - MAX_PUSHED
    fresh = fresh[:MAX_PUSHED]
    delivery = store.deliveries.add(
        Delivery(
            id=Delivery.make_id(),
            kind=DeliveryKind.NOTIFICATION,
            title=(
                tr("QuestionMe: data problems ({count})", count=len(fresh))
                if len(fresh) > 1
                else tr("QuestionMe: data problem")
            ),
            max_questions=len(fresh),
            details={"data_problem": True},
        )
    )
    lines = [
        f"# {delivery.title}",
        "",
        tr(
            "Bad data feeds every decision made on it, so these are sent as soon as they are found."
        ),
        "",
        *(question_block(store, q, i, base=base) for i, q in enumerate(fresh, 1)),
    ]
    if more > 0:
        lines += [
            "",
            tr("{count} more data problem(s): `questionme questions`.", count=more),
        ]
    target = store.targets.get(fresh[0].target_id)
    return send_now(
        store,
        delivery,
        notifier,
        message=_short(fresh[0].text, 220),
        body="\n".join(lines) + "\n",
        subtitle=_short(target.short_name, 100) if target else None,
        question_ids=[q.id for q in fresh],
        base=base,
    )
