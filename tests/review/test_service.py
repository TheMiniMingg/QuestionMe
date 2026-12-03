"""Targets, decisions and responses: only the user's own taps change a question."""

from __future__ import annotations

import pytest

from questionme.review import service
from questionme.schemas import (
    Actor,
    ActorKind,
    QualitySignal,
    QuestionStatus,
    ResponseKind,
    TargetKind,
)
from questionme.store import Store

from factories import hypothesis, question, target

CLAUDE = Actor(kind=ActorKind.ASSISTANT, name="claude-code")


def stored_question(store: Store):
    t = store.targets.add(target())
    h = store.hypotheses.add(hypothesis(t))
    return store.questions.add(question(t, hypothesis_id=h.id))


def test_assistant_responses_are_proposals_that_change_nothing() -> None:
    with Store.open() as store:
        q = stored_question(store)
        result = service.respond(store, q.id, ResponseKind.THUMBS_UP, responder=CLAUDE)
        assert not result.applied
        assert result.response.is_proposal
        assert store.questions.require(q.id).status is QuestionStatus.OPEN
        assert [p.id for p in service.pending_proposals(store)] == [result.response.id]


def test_user_taps_change_status_and_quality() -> None:
    with Store.open() as store:
        q = stored_question(store)
        assert service.respond(
            store, q.id, ResponseKind.GOOD_QUESTION, responder=Actor.user()
        ).applied
        result = service.respond(
            store, q.id, ResponseKind.DISMISS, responder=Actor.user(), reason="off target"
        )
        stored = store.questions.require(q.id)
        assert stored.status is QuestionStatus.DISMISSED
        assert stored.quality is QualitySignal.GOOD
        assert result.response.reason == "off target"
        assert store.responses.count(question_id=q.id) == 2


def test_user_can_accept_a_proposal_and_only_the_user() -> None:
    with Store.open() as store:
        q = stored_question(store)
        proposal = service.respond(
            store, q.id, ResponseKind.THUMBS_DOWN, responder=CLAUDE, note="needs a fix"
        )
        with pytest.raises(PermissionError):
            service.accept_proposal(store, proposal.response.id, user=CLAUDE)
        accepted = service.accept_proposal(store, proposal.response.id, user=Actor.user())
        assert accepted.applied
        assert accepted.response.revision_of == proposal.response.id
        assert store.questions.require(q.id).status is QuestionStatus.ADDRESSED_NEEDS_WORK
        assert service.pending_proposals(store) == []


def test_unknown_question() -> None:
    with Store.open() as store, pytest.raises(service.NotFoundError):
        service.respond(
            store, "qst_0123456789abcdef", ResponseKind.THUMBS_UP, responder=Actor.user()
        )


def test_targets_are_stable_and_updated_in_place() -> None:
    with Store.open() as store:
        a = service.resolve_target(store, "mcp:fakestreet/x/", kind=TargetKind.ENGINE)
        b = service.resolve_target(
            store,
            "mcp:fakestreet/x",
            kind=TargetKind.ENGINE,
            declared_intent="find lows",
            tags=["engine"],
        )
        assert a.id == b.id
        assert b.declared_intent == "find lows"
        assert b.attributes["tags"] == ["engine"]
        assert store.targets.count() == 1


def test_infer_kind(tmp_path) -> None:
    (tmp_path / "repo" / ".git").mkdir(parents=True)
    (tmp_path / "notes.md").write_text("x")
    assert service.infer_kind(str(tmp_path / "repo")) is TargetKind.REPO
    assert service.infer_kind(str(tmp_path / "notes.md")) is TargetKind.DOCUMENT
    assert service.infer_kind("mingstreet:top_pick/FAKE") is TargetKind.MCP_RESOURCE
    assert service.infer_kind("someone/some-repo") is TargetKind.REPO


def test_locators_are_stored_in_the_form_connectors_read(tmp_path) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    notes = tmp_path / "notes.md"
    notes.write_text("x")
    norm = service.normalize_locator
    assert norm(str(repo)) == f"git:{repo.resolve()}"
    assert norm(str(notes)) == f"file:{notes.resolve()}"
    assert norm("https://github.com/someone/some-repo.git") == "github:someone/some-repo"
    assert norm("someone/some-repo") == "github:someone/some-repo"
    assert (
        norm("https://github.com/someone/some-repo/pull/12") == "github:someone/some-repo/pull/12"
    )
    for unchanged in ("mcp:fakestreet/x", "github:a/b@main:README.md", "https://example.com/a"):
        assert norm(unchanged) == unchanged
    assert service.infer_kind(norm("someone/some-repo/pull/12")) is TargetKind.CODE_CHANGE
    with Store.open() as store:
        t = service.resolve_target(store, str(notes))
        assert t.locator == f"file:{notes.resolve()}"
        assert t.kind is TargetKind.DOCUMENT


def test_decisions_become_targets_the_framer_can_read() -> None:
    with Store.open() as store:
        decision, t = service.record_decision(
            store, "Buy FAKE calls before earnings", decided_by=Actor.user(), instrument="FAKE"
        )
        assert t.kind is TargetKind.DECISION
        assert t.attributes["decision_id"] == decision.id
        assert store.decisions.require(decision.id).target_id == t.id


def test_engine_factory_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    service.set_engine_factory(None)
    monkeypatch.delenv(service.ENGINE_FACTORY_ENV, raising=False)
    with pytest.raises(service.EngineUnavailableError):
        service.get_engine_factory()
    monkeypatch.setenv(service.ENGINE_FACTORY_ENV, "review_fakes:tracker_factory")
    assert service.get_engine_factory() is not None
    monkeypatch.setenv(service.ENGINE_FACTORY_ENV, "no_such_module_xyz:f")
    with pytest.raises(service.EngineUnavailableError):
        service.get_engine_factory()
