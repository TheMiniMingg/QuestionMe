"""CLI review commands, with the scripted mock provider installed as the engine factory."""

from __future__ import annotations

import json
import re

import pytest
from typer.testing import CliRunner

from questionme.interfaces.cli.app import build_app
from questionme.review import service
from questionme.schemas import Actor, ActorKind, QuestionStatus, ResponseKind
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_factory, tracker_handlers

runner = CliRunner()


@pytest.fixture
def factory():
    f = tracker_factory(ScriptedProvider(tracker_handlers()))
    service.set_engine_factory(f)
    yield f
    service.set_engine_factory(None)


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


def test_review_prints_findings_questions_and_coverage(factory) -> None:
    with Store.open() as store:
        ready_store(store)
    result = cli("review", TRACKER, "--kind", "engine", "--tag", "backtest", "--tag", "engine")
    assert result.exit_code == 0, result.output
    assert "Findings (1)" in result.output
    assert "Questions (3)" in result.output
    assert "Questioned or found:" in result.output
    assert "Not inspected or not finished:" in result.output


def test_a_review_names_the_topics_it_skipped_for_want_of_an_exam(factory) -> None:
    """With no exam passed (a new setup whose exams are still running), a review asks
    nothing; it must say why and what to run, not leave an empty list."""
    result = cli("review", TRACKER, "--kind", "engine", "--tag", "backtest", "--tag", "engine")
    assert result.exit_code == 0, result.output
    assert "Skipped until this model passes their exam:" in result.output
    assert "questionme exams run" in result.output
    as_json = cli("reviews", "--json")
    assert as_json.exit_code == 0, as_json.output


def test_questions_show_their_labels_and_what_they_are_about(factory) -> None:
    with Store.open() as store:
        ready_store(store)
    cli("review", TRACKER, "--kind", "engine", "--tag", "backtest", "--tag", "engine")
    listed = cli("questions")
    assert listed.exit_code == 0, listed.output
    first = listed.output.split("\n  1. ", 1)[1].split("\n  2. ", 1)[0]
    labels = first.splitlines()[1]
    assert labels.startswith("    labels: "), labels
    assert " · about " in labels
    assert labels.rstrip().endswith("about mcp:fakestreet/bottom_tracker"), labels


def test_review_json_then_questions_and_user_respond(factory) -> None:
    with Store.open() as store:
        ready_store(store)
    result = cli("review", TRACKER, "--kind", "engine", "--tag", "engine", "--json")
    assert result.exit_code == 0, result.output
    view = json.loads(result.output[result.output.index("{") :])
    qid = view["questions"][0]["id"]

    listed = cli("questions", "--json")
    assert qid in listed.output

    out = cli("respond", qid, "down", "--note", "will fix")
    assert out.exit_code == 0, out.output
    with Store.open() as store:
        assert store.questions.require(qid).status is QuestionStatus.ADDRESSED_NEEDS_WORK
        (resp,) = store.responses.find(question_id=qid)
        assert resp.responder.kind is ActorKind.USER


def test_accepting_an_assistant_proposal(factory) -> None:
    with Store.open() as store:
        ready_store(store)
    result = cli("review", TRACKER, "--kind", "engine", "--json")
    view = json.loads(result.output[result.output.index("{") :])
    qid = view["questions"][0]["id"]
    with Store.open() as store:
        proposal = service.respond(
            store,
            qid,
            ResponseKind.GOOD_QUESTION,
            responder=Actor(kind=ActorKind.ASSISTANT, name="claude"),
        )
    listed = cli("questions")
    assert proposal.response.id in listed.output
    out = cli("respond", "--accept", proposal.response.id)
    assert out.exit_code == 0, out.output
    with Store.open() as store:
        assert store.questions.require(qid).quality.value == "good"


def test_review_without_provider_exits_with_guidance(monkeypatch) -> None:
    service.set_engine_factory(None)
    monkeypatch.delenv(service.ENGINE_FACTORY_ENV, raising=False)
    result = cli("review", TRACKER)
    assert result.exit_code == 2
    assert "questionme setup" in result.output


def test_bad_inputs_are_rejected(factory) -> None:
    assert cli("review", TRACKER, "--depth", "huge").exit_code != 0
    assert cli("respond", "qst_0123456789abcdef", "maybe").exit_code != 0
    assert cli("respond").exit_code != 0


def test_reviews_lists_and_shows(factory) -> None:
    with Store.open() as store:
        ready_store(store)
    cli("review", TRACKER, "--kind", "engine")
    listed = cli("reviews")
    assert "done" in listed.output
    review_id = listed.output.split()[0]
    shown = cli("reviews", review_id)
    assert "Questions (" in shown.output


def test_respond_by_the_number_in_the_last_list(factory) -> None:
    with Store.open() as store:
        ready_store(store)
    cli("review", TRACKER, "--kind", "engine", "--tag", "engine")
    listed = cli("questions")
    assert listed.exit_code == 0, listed.output
    assert "\n  1. qst_" in listed.output
    assert "questionme respond 1 up" in listed.output
    with Store.open() as store:
        first, second = (
            q.id for q in service.list_questions(store, status=QuestionStatus.OPEN)[:2]
        )
    out = cli("respond", "2", "up")
    assert out.exit_code == 0, out.output
    with Store.open() as store:
        assert store.questions.require(second).status is QuestionStatus.ADDRESSED_NO_ACTION
        assert store.questions.require(first).status is QuestionStatus.OPEN
    # Numbers keep meaning the list you saw, and a number past it is refused.
    assert cli("respond", "9", "up").exit_code != 0
    # A unique part of an id works too.
    out = cli("respond", first[-8:], "good")
    assert out.exit_code == 0, out.output
    with Store.open() as store:
        assert store.questions.require(first).quality.value == "good"


def test_a_number_says_why_it_names_no_question(factory) -> None:
    with Store.open() as store:
        ready_store(store)

    def error(*args: str) -> str:
        result = cli(*args)
        assert result.exit_code != 0
        plain = re.sub(r"\x1b\[[0-9;]*m", "", result.output)  # colour, as on GitHub Actions
        return " ".join(plain.replace("│", " ").split())  # unwrap the error box

    assert "run `questionme questions` first" in error("respond", "1", "up")
    assert "No questions." in cli("questions").output
    assert "list was empty" in error("respond", "1", "up")


def test_accept_all_proposals_at_once(factory) -> None:
    with Store.open() as store:
        ready_store(store)
    result = cli("review", TRACKER, "--kind", "engine", "--json")
    view = json.loads(result.output[result.output.index("{") :])
    ids = [q["id"] for q in view["questions"]]
    with Store.open() as store:
        for qid in ids:
            service.respond(
                store,
                qid,
                ResponseKind.THUMBS_UP,
                responder=Actor(kind=ActorKind.ASSISTANT, name="claude"),
            )
    out = cli("respond", "--accept", "all")
    assert out.exit_code == 0, out.output
    assert out.output.count("Accepted thumbs up") == len(ids)
    with Store.open() as store:
        assert not service.pending_proposals(store)
    assert "No proposed responses" in cli("respond", "--accept", "all").output


def test_accept_all_never_overrides_the_users_own_later_answer(factory) -> None:
    with Store.open() as store:
        ready_store(store)
    result = cli("review", TRACKER, "--kind", "engine", "--json")
    view = json.loads(result.output[result.output.index("{") :])
    first, second = (q["id"] for q in view["questions"][:2])
    claude = Actor(kind=ActorKind.ASSISTANT, name="claude")
    with Store.open() as store:
        # A stale proposal: the user answered the question themselves afterwards.
        service.respond(store, first, ResponseKind.THUMBS_UP, responder=claude)
        service.respond(store, first, ResponseKind.THUMBS_DOWN, responder=Actor.user("me"))
        # Two proposals on one question: only the newest counts.
        service.respond(store, second, ResponseKind.THUMBS_UP, responder=claude)
        service.respond(store, second, ResponseKind.GOOD_QUESTION, responder=claude)
        pending = service.pending_proposals(store)
        assert [(p.question_id, p.kind) for p in pending] == [(second, ResponseKind.GOOD_QUESTION)]
    out = cli("respond", "--accept", "all")
    assert out.exit_code == 0, out.output
    assert out.output.count("Accepted") == 1
    with Store.open() as store:
        assert store.questions.require(first).status is QuestionStatus.ADDRESSED_NEEDS_WORK
        mine = [
            r for r in store.responses.find(question_id=first) if r.responder.kind is ActorKind.USER
        ]
        assert [r.kind for r in mine] == [ResponseKind.THUMBS_DOWN]


def test_an_id_part_made_only_of_digits_is_not_taken_for_a_list_number() -> None:
    from questionme.interfaces.cli.commands.review import resolve_question_ref

    qid = "qst_01KFAKE00000000005259598"

    class Questions:
        def get(self, ref: str):
            return object() if ref == qid else None

    class FakeStore:
        questions = Questions()

        def fetchall(self, sql: str, params: tuple[str, ...]):
            frag = params[0].strip("%")
            return [(qid,)] if frag in qid else []

    assert resolve_question_ref(FakeStore(), "05259598") == qid


def test_review_says_when_its_target_is_not_allowed(factory, tmp_path) -> None:
    from questionme.config.settings import load_settings
    from questionme.interfaces.cli.commands.review import unreadable_note

    folder = tmp_path / "project"
    folder.mkdir()
    # A new user reviews their own folder. No setting allows reading it, so the review
    # would see only what was typed: the CLI says so, and the one command that allows it
    # (check finding M5: it used to name a setting to edit by hand).
    result = cli("review", str(folder))
    assert "is not allowed to read" in result.output
    assert f"`questionme allow {folder}`" in result.output
    assert "`questionme allow example.com`" in (unreadable_note("https://example.com/a") or "")
    assert "`questionme allow owner/repo`" in (
        unreadable_note("github:owner/repo@main:src/x.py") or ""
    )
    assert unreadable_note("mingstreet:stock/FAKEA") is None

    allowed = cli("allow", str(folder))
    assert allowed.exit_code == 0, allowed.output
    assert "may now read" in allowed.output
    assert f"questionme review {folder}" in allowed.output  # as typed, not as file:...
    assert str(folder) in load_settings().connectors["files_roots"][0]
    assert unreadable_note(f"file:{folder}") is None
    # The CLI's own note is gone (this test's fake engine still has no file reader, so its
    # source check stops the review and says why).
    assert "Note: QuestionMe is not allowed" not in cli("review", str(folder)).output
