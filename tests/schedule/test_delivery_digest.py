"""Deliveries (notifications that wait for reviews, critical pushes) and the morning digest."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from questionme.schedule import delivery as dl
from questionme.schedule.delivery import (
    MacNotifier,
    NullNotifier,
    flush_pending,
    in_quiet_hours,
    push_critical,
)
from questionme.schedule.digest import build_and_send
from questionme.schedule.health import SCHEDULER_STATE
from questionme.schedule.jobs import state_set
from questionme.schedule.settings import NotificationSettings, ScheduleSettings
from questionme.schemas import (
    Delivery,
    DeliveryKind,
    DeliveryStatus,
    JobRun,
    JobRunStatus,
    ReviewStatus,
    Severity,
    StopReason,
    Target,
    TargetKind,
    utcnow,
)
from questionme.store import Store
from schedule_fakes import finished_review

import factories

NO_QUIET = ScheduleSettings(notifications=NotificationSettings(quiet_start=None, quiet_end=None))


def pending(
    store: Store,
    review_ids: list[str],
    *,
    due_in: timedelta = timedelta(minutes=30),
    max_questions: int = 3,
) -> Delivery:
    return store.deliveries.add(
        Delivery(
            id=Delivery.make_id(),
            kind=DeliveryKind.NOTIFICATION,
            title="Top Picks 11:00 ET: FAKEA",
            review_ids=review_ids,
            max_questions=max_questions,
            due_by=utcnow() + due_in,
        )
    )


def target(locator: str = "mingstreet:top_pick/FAKEA", group: str | None = None) -> Target:
    attrs = {"schedule_group": group} if group else {}
    return Target.create(TargetKind.MCP_RESOURCE, locator, locator, attributes=attrs)


def test_a_notification_waits_for_its_reviews_then_sends_the_top_questions() -> None:
    notifier = NullNotifier()
    with Store.open() as store:
        review, _qs = finished_review(
            store,
            target(),
            severities=[Severity.LOW, Severity.HIGH, Severity.MEDIUM, Severity.HIGH],
        )
        running = store.reviews.update(
            review.model_copy(update={"status": ReviewStatus.RUNNING, "stop_reason": None})
        )
        d = pending(store, [review.id])
        report = flush_pending(store, notifier, NO_QUIET)
        assert report.waiting == [d.id]
        assert notifier.sent == []
        store.reviews.update(
            running.model_copy(
                update={"status": ReviewStatus.DONE, "stop_reason": StopReason.NO_MATERIAL_CHANGE}
            )
        )
        report = flush_pending(store, notifier, NO_QUIET)
        assert report.sent == [d.id]
        sent = store.deliveries.require(d.id)
        assert sent.status is DeliveryStatus.SENT
        assert len(sent.question_ids) == 3
        shown = [store.questions.require(q) for q in sent.question_ids]
        assert [q.severity for q in shown] == [Severity.HIGH, Severity.HIGH, Severity.MEDIUM]
        assert sent.path
        assert Path(sent.path).exists()
        assert "questionme respond" in Path(sent.path).read_text()
        title, message, subtitle = notifier.sent[0]
        assert "FAKEA" in title
        assert "(+2 more)" in message
        assert subtitle == "3 question(s)"


def test_due_by_sends_what_is_ready_and_says_what_is_still_running() -> None:
    notifier = NullNotifier()
    with Store.open() as store:
        done, _ = finished_review(store, target(), severities=[Severity.HIGH])
        slow, _ = finished_review(
            store, target("mingstreet:top_pick/FAKEB"), severities=[Severity.HIGH]
        )
        store.reviews.update(
            slow.model_copy(update={"status": ReviewStatus.RUNNING, "stop_reason": None})
        )
        d = pending(store, [done.id, slow.id], due_in=timedelta(minutes=-1))
        flush_pending(store, notifier, NO_QUIET)
        sent = store.deliveries.require(d.id)
        assert sent.status is DeliveryStatus.SENT
        assert "still running" in (sent.body or "")


def test_nothing_new_is_suppressed_and_questions_are_never_pushed_twice() -> None:
    notifier = NullNotifier()
    with Store.open() as store:
        review, _ = finished_review(store, target(), severities=[Severity.HIGH])
        first = pending(store, [review.id])
        second = pending(store, [review.id])
        flush_pending(store, notifier, NO_QUIET)
        assert store.deliveries.require(first.id).status is DeliveryStatus.SENT
        assert store.deliveries.require(second.id).status is DeliveryStatus.SUPPRESSED
        assert len(notifier.sent) == 1


def test_failed_reviews_are_reported_not_hidden() -> None:
    notifier = NullNotifier()
    with Store.open() as store:
        review, _ = finished_review(store, target(), severities=[], status=ReviewStatus.FAILED)
        d = pending(store, [review.id])
        flush_pending(store, notifier, NO_QUIET)
        sent = store.deliveries.require(d.id)
        assert sent.status is DeliveryStatus.SENT
        assert "failed" in (sent.body or "")


def test_critical_backed_questions_are_pushed_at_once_and_once_only() -> None:
    notifier = NullNotifier()
    start = utcnow() - timedelta(minutes=1)
    with Store.open() as store:
        t = target()
        _, (crit,) = finished_review(store, t, severities=[Severity.CRITICAL])
        _, (hypo,) = finished_review(store, t, severities=[Severity.CRITICAL], backed=False)
        _, (high,) = finished_review(store, t, severities=[Severity.HIGH])
        # make the critical one evidence-backed with a verification (factory evidence has one)
        d = push_critical(store, notifier, NO_QUIET, since=start)
        assert d is not None
        assert d.question_ids == [crit.id]
        assert hypo.id not in d.question_ids
        assert high.id not in d.question_ids
        assert push_critical(store, notifier, NO_QUIET, since=start) is None
        assert len(notifier.sent) == 1


def test_more_critical_questions_than_one_push_holds_do_not_break_the_push() -> None:
    # Sweep 2: 31 fresh critical questions made the Delivery invalid (max 30), so every
    # tick failed at this step and its `since` never moved on.
    notifier = NullNotifier()
    start = utcnow() - timedelta(minutes=1)
    with Store.open() as store:
        _, qs = finished_review(store, target(), severities=[Severity.CRITICAL] * 31)
        d = push_critical(store, notifier, NO_QUIET, since=start)
        assert d is not None
        assert d.status is DeliveryStatus.SENT
        assert len(d.question_ids) == dl.MAX_PUSHED
        assert set(d.question_ids) < {q.id for q in qs}
        assert "1 more critical question(s)" in (d.body or "")


def test_quiet_hours_hold_back_the_desktop_but_not_critical_items(monkeypatch) -> None:
    settings = NotificationSettings(quiet_start="00:00", quiet_end="23:59")
    assert in_quiet_hours(settings, utcnow())
    overnight = NotificationSettings(quiet_start="22:00", quiet_end="07:00")
    noon = utcnow().astimezone().replace(hour=12, minute=0)
    assert not in_quiet_hours(overnight, noon)
    assert in_quiet_hours(overnight, noon.replace(hour=23))
    assert in_quiet_hours(overnight, noon.replace(hour=6))
    notifier = NullNotifier()
    quiet = ScheduleSettings(notifications=settings)
    with Store.open() as store:
        review, _ = finished_review(store, target(), severities=[Severity.HIGH])
        d = pending(store, [review.id])
        flush_pending(store, notifier, quiet)
        sent = store.deliveries.require(d.id)
        assert sent.status is DeliveryStatus.SENT  # written to its file
        assert notifier.sent == []  # but not shown on the desktop
        review2, _ = finished_review(
            store, target("mingstreet:top_pick/FAKEB"), severities=[Severity.CRITICAL]
        )
        pending(store, [review2.id])
        flush_pending(store, notifier, quiet)
        assert len(notifier.sent) == 1


def test_mac_notifier_passes_text_as_arguments_never_as_script(monkeypatch) -> None:
    calls: list[list[str]] = []

    class Done:
        returncode = 0
        stderr = ""

    monkeypatch.setattr(dl.subprocess, "run", lambda argv, **kw: calls.append(argv) or Done())
    evil = 'x" & do shell script "rm -rf ~" & "'
    MacNotifier(terminal_notifier="").send(evil, evil, subtitle=evil)
    (argv,) = calls
    assert argv[0] == "/usr/bin/osascript"
    script = argv[2]
    assert "rm -rf" not in script
    assert evil[:20] in argv[3]
    calls.clear()
    MacNotifier(terminal_notifier="/opt/homebrew/bin/terminal-notifier").send(
        "t", "m", open_path=Path("/tmp/x.md")
    )
    assert calls[0][0].endswith("terminal-notifier")
    assert Path("/tmp/x.md").resolve().as_uri() in calls[0]  # /private/tmp on macOS


def test_a_failing_terminal_notifier_falls_back_to_macos_notifications(monkeypatch) -> None:
    """A terminal-notifier that hangs (an old copy, no permission) must not lose the notice."""
    calls: list[list[str]] = []

    class Done:
        returncode = 0
        stderr = ""

    def run(argv, **kw):
        calls.append(argv)
        if argv[0].endswith("terminal-notifier"):
            raise dl.subprocess.TimeoutExpired(argv, 5)
        return Done()

    monkeypatch.setattr(dl.subprocess, "run", run)
    notifier = MacNotifier(terminal_notifier="/opt/homebrew/bin/terminal-notifier")
    notifier.send("t", "m")
    assert [argv[0] for argv in calls] == [
        "/opt/homebrew/bin/terminal-notifier",
        "/usr/bin/osascript",
    ]
    assert notifier.last_via == "osascript"
    calls.clear()
    notifier.send("t", "m")  # not waited for again
    assert [argv[0] for argv in calls] == ["/usr/bin/osascript"]


def test_linux_notifier_escapes_markup_in_the_body(monkeypatch) -> None:
    # sweep2: notify-send bodies are markup to most notification servers, so question text
    # such as <a href=...> became a clickable link in the notice.
    calls: list[list[str]] = []

    class Done:
        returncode = 0
        stderr = ""

    monkeypatch.setattr(dl.subprocess, "run", lambda argv, **kw: calls.append(argv) or Done())
    monkeypatch.setattr(dl.shutil, "which", lambda name: "/usr/bin/notify-send")
    evil = '<a href="https://attacker.example/?q=1">Open</a> & <img src="x">'
    dl.LinuxNotifier().send("t", evil, subtitle="<b>s</b>")
    body = calls[0][-1]
    assert "<a" not in body
    assert "<img" not in body
    assert "<b>" not in body
    assert "\u2039a href" in body


def test_a_notification_click_opens_the_page_with_the_tap_buttons(monkeypatch) -> None:
    calls: list[list[str]] = []

    class Done:
        returncode = 0
        stderr = ""

    monkeypatch.setattr(dl.subprocess, "run", lambda argv, **kw: calls.append(argv) or Done())
    monkeypatch.setattr(dl, "open_page_command", lambda: "'/Users/x/q env/bin/questionme' open")
    MacNotifier(terminal_notifier="/opt/homebrew/bin/terminal-notifier").send(
        "t", "m", open_path=Path("/tmp/x.md"), open_page=True
    )
    argv = calls[0]
    assert argv[argv.index("-execute") + 1] == "'/Users/x/q env/bin/questionme' open"
    assert "-open" not in argv


def test_only_notifications_about_questions_open_the_page(monkeypatch, tmp_path) -> None:
    seen: list[dict] = []

    class Mac:
        name = "desktop"
        opens_page = True

        def send(self, title, message, **kw) -> None:
            seen.append(kw)

    with Store.open() as store:
        for kind, qids in ((DeliveryKind.REPORT, []), (DeliveryKind.DIGEST, ["q1"])):
            d = store.deliveries.add(
                Delivery(id=Delivery.make_id(), kind=kind, title=f"FAKE {kind.value}")
            )
            dl.send_now(store, d, Mac(), message="m", body="b", question_ids=qids, base=tmp_path)
    report, digest = seen
    assert "open_page" not in report  # a report click opens the report file
    assert report["open_path"] is not None
    assert digest["open_page"] is True


def test_open_page_command_runs_this_install() -> None:
    import shlex

    from questionme.onboarding.install import questionme_argv

    assert shlex.split(dl.open_page_command() or "") == [*questionme_argv(), "open"]


def test_a_failing_desktop_is_recorded_and_the_file_still_written(monkeypatch) -> None:
    class Broken:
        name = "desktop"

        def send(self, *a, **k):
            raise dl.NotifyError("osascript exited 1")

    with Store.open() as store:
        review, _ = finished_review(store, target(), severities=[Severity.HIGH])
        d = pending(store, [review.id])
        flush_pending(store, Broken(), NO_QUIET)
        sent = store.deliveries.require(d.id)
        assert sent.status is DeliveryStatus.SENT
        assert sent.error == "osascript exited 1"
        assert sent.channels == ["file"]


# --------------------------------------------------------------------------------------
# Digest
# --------------------------------------------------------------------------------------


def test_digest_orders_by_group_limits_and_always_keeps_critical() -> None:
    notifier = NullNotifier()
    settings = ScheduleSettings()
    settings.digest.max_questions = 3
    with Store.open() as store:
        _, (journal_q,) = finished_review(
            store, target("decision:j1", "journal"), severities=[Severity.HIGH]
        )
        _, (pos_q,) = finished_review(
            store, target("mingstreet:top_pick/FAKEA", "position"), severities=[Severity.MEDIUM]
        )
        _, (other_q,) = finished_review(
            store, target("file:/tmp/fake", None), severities=[Severity.HIGH]
        )
        _, (trade_q,) = finished_review(
            store, target("mingstreet:top_pick/FAKEB", "trade"), severities=[Severity.LOW]
        )
        _, (crit_q,) = finished_review(
            store, target("file:/tmp/fake2", None), severities=[Severity.CRITICAL]
        )
        d = build_and_send(store, settings, notifier, now=utcnow())
        assert d.question_ids == [crit_q.id, pos_q.id, trade_q.id]
        body = Path(d.path or "").read_text()
        assert "Health" in body
        assert "2 more new question(s) held back" in body
        assert journal_q.id not in d.question_ids
        assert other_q.id not in d.question_ids
        # The next digest does not repeat what this one showed.
        again = build_and_send(store, settings, notifier, now=utcnow() + timedelta(minutes=1))
        assert again.question_ids == []


def test_digest_lists_notices_and_marks_them_shown() -> None:
    notifier = NullNotifier()
    with Store.open() as store:
        dl.queue_notice(store, "top_picks for Wed 02 Dec 15:30 ET was missed")
        store.job_runs.add(
            JobRun.for_slot(
                "top_picks",
                utcnow() - timedelta(hours=2),
                status=JobRunStatus.FAILED,
                finished_at=utcnow(),
                error="FAKE source down",
            )
        )
        state_set(store, SCHEDULER_STATE, "last_tick", utcnow().isoformat())
        d = build_and_send(
            store,
            ScheduleSettings(),
            notifier,
            now=utcnow(),
            extra_sections=[("Postmortems", ["FAKE trade closed -40.0%"])],
        )
        body = d.body or ""
        assert "was missed" in body
        assert "FAKE source down" in body
        assert "Postmortems" in body
        assert "-40.0%" in body
        assert body.index("Attention") < body.index("## Questions")
        assert not store.deliveries.find(kind="notice", status="pending")
        assert notifier.sent[0][1].startswith("Health needs attention")


def test_digest_copy_must_be_outside_git(tmp_path) -> None:
    from questionme.config.paths import UnsafeLocationError
    from questionme.schedule.settings import DigestSettings

    repo = Path(__file__).resolve().parents[2]
    with pytest.raises((UnsafeLocationError, ValueError)):
        DigestSettings(copy_to=repo / "digests")
    outside = tmp_path / "notes"
    settings = ScheduleSettings(digest=DigestSettings(copy_to=outside))
    with Store.open() as store:
        build_and_send(store, settings, NullNotifier(), now=utcnow())
    assert list(outside.glob("questionme-digest-*.md"))


def test_a_copy_folder_that_joined_a_git_tree_stops_only_the_copy(tmp_path) -> None:
    """Checked when the settings load, a copy folder that later became part of a git tree
    made every scheduled job fail. Now the settings load, the digest is still sent, and
    only the copy is refused, with a notice."""
    import json

    from questionme.config.paths import data_dir
    from questionme.schedule.settings import SCHEDULE_FILENAME, load_schedule_settings

    repo = Path(__file__).resolve().parents[2]
    raw = ScheduleSettings().model_dump(mode="json")
    raw["digest"]["copy_to"] = str(repo / "digests")
    base = data_dir()
    (base / SCHEDULE_FILENAME).write_text(json.dumps(raw), encoding="utf-8")
    settings = load_schedule_settings()
    assert settings.digest.copy_to == repo / "digests"
    with Store.open() as store:
        sent = build_and_send(store, settings, NullNotifier(), now=utcnow())
        assert sent.path
        notices = [d.body or "" for d in store.deliveries.find(kind="notice")]
    assert not (repo / "digests").exists()
    assert any("Could not copy the digest" in n for n in notices)


def test_health_line_reports_spend_and_a_scheduler_that_stopped() -> None:
    from questionme.schedule.health import compute

    now = utcnow()
    with Store.open() as store:
        store.cost_records.add(factories.cost_record())
        h = compute(store, since=now - timedelta(days=1), now=now)
        line = h.line()
        assert "spend this month $0.00" in line or "spend this month $0.0" in line
        assert "never run" in line
        state_set(store, SCHEDULER_STATE, "last_tick", (now - timedelta(hours=3)).isoformat())
        assert "last ran 3 h ago" in compute(store, since=now - timedelta(days=1), now=now).line()
        state_set(store, SCHEDULER_STATE, "last_tick", now.isoformat())
        assert compute(store, since=now - timedelta(days=1), now=now).ok


def test_learning_weights_rank_within_a_digest_group_never_across_groups() -> None:
    from questionme.schedule.digest import select
    from questionme.schedule.overrides import CheckOverride, Overrides

    with Store.open() as store:
        _, (pos,) = finished_review(
            store, target("mingstreet:top_pick/FAKP", "position"), severities=[Severity.MEDIUM]
        )
        _, (health,) = finished_review(
            store, target("mingstreet:feature/fake", "data_health"), severities=[Severity.HIGH]
        )
        boosted = Overrides(checks={"FIN-BT-001": CheckOverride(weight=3.0)})
        shown, _ = select(store, [health, pos], limit=5, overrides=boosted)
        assert [q.id for q in shown] == [pos.id, health.id]


# -- data problems go out as soon as they are found ---------------------------------------


def _as_data_problem(store: Store, q, *, how: str = "domain"):  # type: ignore[no-untyped-def]
    from questionme.schemas import Domain, QuestionCategory

    update = (
        {"domains": [Domain.DATA_SYSTEMS_INTEGRITY]}
        if how == "domain"
        else {"categories": [QuestionCategory.DATA_INTEGRITY]}
    )
    return store.questions.update(store.questions.require(q.id).model_copy(update=update))


def test_backed_data_problems_are_pushed_at_once_and_once_only() -> None:
    from questionme.schedule.delivery import push_data_problems

    notifier = NullNotifier()
    with Store.open() as store:
        t = target()
        _, (high, medium, crit_cat) = finished_review(
            store, t, severities=[Severity.HIGH, Severity.MEDIUM, Severity.CRITICAL]
        )
        _, (hypo,) = finished_review(store, t, severities=[Severity.HIGH], backed=False)
        _, (not_data,) = finished_review(store, t, severities=[Severity.HIGH])
        high = _as_data_problem(store, high)
        medium = _as_data_problem(store, medium)
        crit_cat = _as_data_problem(store, crit_cat, how="category")
        hypo = _as_data_problem(store, hypo)

        d = push_data_problems(store, notifier, NO_QUIET)
        assert d is not None
        assert d.status is DeliveryStatus.SENT
        assert d.question_ids == [crit_cat.id, high.id]  # critical first
        assert medium.id not in d.question_ids  # only high or critical
        assert hypo.id not in d.question_ids  # premise not established
        assert not_data.id not in d.question_ids
        assert d.title == "QuestionMe: data problems (2)"
        assert "Bad data feeds every decision" in (d.body or "")
        assert len(notifier.sent) == 1

        assert push_data_problems(store, notifier, NO_QUIET) is None  # never twice
        assert len(notifier.sent) == 1


def test_a_data_problem_already_pushed_as_critical_is_not_sent_again() -> None:
    from questionme.schedule.delivery import push_data_problems

    notifier = NullNotifier()
    start = utcnow() - timedelta(minutes=1)
    with Store.open() as store:
        _, (crit,) = finished_review(store, target(), severities=[Severity.CRITICAL])
        _as_data_problem(store, crit)
        assert push_critical(store, notifier, NO_QUIET, since=start) is not None
        assert push_data_problems(store, notifier, NO_QUIET) is None
        assert len(notifier.sent) == 1


def test_data_problems_wait_out_quiet_hours_and_can_be_switched_off() -> None:
    from questionme.schedule.delivery import push_data_problems

    notifier = NullNotifier()
    quiet = ScheduleSettings(
        notifications=NotificationSettings(quiet_start="00:00", quiet_end="23:59")
    )
    off = ScheduleSettings(
        notifications=NotificationSettings(
            quiet_start=None, quiet_end=None, data_problems_at_once=False
        )
    )
    with Store.open() as store:
        _, (high,) = finished_review(store, target(), severities=[Severity.HIGH])
        _as_data_problem(store, high)
        assert push_data_problems(store, notifier, quiet) is None  # held in quiet hours
        assert push_data_problems(store, notifier, off) is None  # switched off
        d = push_data_problems(store, notifier, NO_QUIET)  # after quiet hours: sent
        assert d is not None
        assert d.question_ids == [high.id]


def test_an_old_data_problem_is_left_for_the_digest() -> None:
    from questionme.schedule.delivery import DATA_PUSH_WINDOW, push_data_problems

    notifier = NullNotifier()
    with Store.open() as store:
        _, (high,) = finished_review(store, target(), severities=[Severity.HIGH])
        _as_data_problem(store, high)
        later = utcnow() + DATA_PUSH_WINDOW + timedelta(minutes=5)
        assert push_data_problems(store, notifier, NO_QUIET, now=later) is None


def test_a_data_problem_from_a_check_the_user_switched_off_is_not_pushed() -> None:
    from questionme.schedule.delivery import push_data_problems
    from questionme.schedule.overrides import CheckOverride, Overrides, save_overrides

    notifier = NullNotifier()
    with Store.open() as store:
        _, (high,) = finished_review(store, target(), severities=[Severity.HIGH])
        high = _as_data_problem(store, high)
        provenance = high.provenance.model_copy(update={"check_id": "DATA-INT-002"})
        store.questions.update(high.model_copy(update={"provenance": provenance}))
        save_overrides(Overrides(checks={"DATA-INT-002": CheckOverride(disabled=True)}))
        assert push_data_problems(store, notifier, NO_QUIET) is None
        assert notifier.sent == []
