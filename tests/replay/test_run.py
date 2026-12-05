"""A replay end to end: the review sees the past moment only, in a store of its own, and its
questions are scored against what happened later."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from questionme.models.base import ModelRequest
from questionme.models.mock import MockProvider
from questionme.replay import (
    AnswerKey,
    ContextFact,
    ExpectedProblem,
    RecordedBundle,
    RecordedConnector,
    RecordingConnector,
    ReplayCase,
    ReplayInput,
    ReplaySetup,
    render_report,
    run_replay,
    score_all,
)
from questionme.replay.pointintime import PointInTimeConnector
from questionme.schemas import Actor, Domain, ReviewStatus
from questionme.store import Store
from replay_fakes import MOMENT, PLANT, RULES, SERVER, FakeStreet, call
from review_fakes import DEFAULTS, ScriptedProvider, hypothesis_ids, pass_exams, prompt_of

TRADE = "DWN:FAKEA-P-01/15/26"

LATER_FACT = f"{PLANT}: the put was stopped out at -46.8% on 2026-01-29."


def data_of(data: object) -> dict[str, Any]:
    assert isinstance(data, dict)
    return data


def case_input(**overrides: Any) -> ReplayInput:
    fields: dict[str, Any] = {
        "case_id": "FAKE-EVAL-001",
        "title": "Engine took a trade its own model priced as negative",
        "as_of": MOMENT,
        "target_name": TRADE,
        "decision": f"The Downside engine opened {TRADE}, two FAKEA puts.",
        "context": [
            ContextFact.at("Exit rule: -40% stop.", "engine rules", "2026-01-12"),
            ContextFact.at(LATER_FACT, "track record", "2026-01-30"),
        ],
        "starting_reads": [
            call("get_feature", feature_id="picks", dataset="engines-record"),
            call("get_journal"),
        ],
    }
    fields.update(overrides)
    return ReplayInput(**fields)


def answer_key(**overrides: Any) -> AnswerKey:
    fields: dict[str, Any] = {
        "kind": "replay",
        "expected": [
            ExpectedProblem(
                problem="Why open a trade whose own expected gain was negative at entry?",
                match_terms=["expected gain"],
            )
        ],
        "surfaced": "2026-01-29T16:00:00Z",
        "what_happened": f"{PLANT}: stopped out at -46.8%.",
    }
    fields.update(overrides)
    return AnswerKey(**fields)


def handlers(attempts: list[str]) -> dict[str, Any]:
    """A model that tries to look ahead every way it can, then asks one question."""

    def frame(r: ModelRequest) -> Mapping[str, Any]:
        return {
            "summary": "A fake engine trade under review.",
            "claims": [{"statement": "The engine opened two puts", "kind": "fact", "source": 0}],
            "domains": ["derivatives", "core_reasoning"],
            "missing": [],
        }

    def hypothesize(r: ModelRequest) -> Mapping[str, Any]:
        if "Iteration 1." not in prompt_of(r):
            return {"hypotheses": []}
        return {
            "hypotheses": [
                {
                    "kind": "contradiction",
                    "statement": "The trade's own expected gain was negative at entry",
                    "stake": "The engine pays to take a bet its model says loses",
                    "severity": "high",
                    "domains": ["derivatives"],
                }
            ]
        }

    def investigate(r: ModelRequest) -> Mapping[str, Any]:
        later = [
            call("get_live_quotes", symbols=["FAKEA"]),
            call("get_feature", feature_id="picks", dataset="runs", date="2026-01-29"),
            call("get_journal", since="2026-01-16"),
            call("get_price_history", ticker="FAKEA"),
        ]
        attempts.extend(later)
        return {"calls": [{"tool": "fetch", "locator": loc, "why": "look"} for loc in later]}

    def evaluate(r: ModelRequest) -> Mapping[str, Any]:
        return {
            "status": "unresolved",
            "note": "Only the user knows why the engine ignores its own expected gain.",
            "evidence_ids": re.findall(r"evd_[0-9a-f]+", prompt_of(r))[:1],
            "why_only_the_user_can_answer": "the intent behind the rule is the user's",
        }

    def ask(r: ModelRequest) -> Mapping[str, Any]:
        return {
            "questions": [
                {
                    "hypothesis_id": hid,
                    "text": "Why did the engine open this put when its own expected gain "
                    "at entry was negative?",
                    "why_it_matters": "A rule that takes negative bets loses by design.",
                    "what_would_resolve": "The rule that lets a negative trade through.",
                    "severity": "high",
                }
                for hid in hypothesis_ids(r)
            ]
        }

    return {
        "frame": frame,
        "hypothesize": hypothesize,
        "investigate": investigate,
        "evaluate": evaluate,
        "ask": ask,
    }


def setup_for(provider: Any, connectors: list[Any], **overrides: Any) -> ReplaySetup:
    fields: dict[str, Any] = {
        "provider": provider,
        "model": "mock-1",
        "connectors": connectors,
        "rules": RULES,
        "require_exams": False,
    }
    fields.update(overrides)
    return ReplaySetup(**fields)


def everything_the_model_saw(provider: ScriptedProvider) -> str:
    return "\n".join(
        (r.system or "") + "\n" + "\n".join(m.content for m in r.messages)
        for r in provider.requests
    )


def test_replay_runs_on_a_past_date_and_nothing_later_reaches_the_model() -> None:
    attempts: list[str] = []
    provider = ScriptedProvider(handlers(attempts))
    inner = FakeStreet(honour_until=False)
    run = asyncio.run(run_replay(case_input(), setup_for(provider, [inner])))

    assert run.status == ReviewStatus.DONE.value, run.error
    assert [q.text for q in run.questions] == [
        "Why did the engine open this put when its own expected gain at entry was negative?"
    ]

    seen = everything_the_model_saw(provider)
    assert PLANT not in seen, "a value from after the moment reached a prompt"
    assert "2026-01-29" not in seen.replace("date=2026-01-29", "")
    assert "-46.8" not in seen
    assert "Treat 2026-01-15T21:00:00Z as now" in seen
    today = datetime.now(UTC).date()
    for day in (today, today - timedelta(days=1)):
        assert day.isoformat() not in seen, "the real clock never reaches a prompt"
    assert "Exit rule: -40% stop." in seen, "context known at the moment is shown"

    # Every look-ahead attempt was refused (and the live quote never even fetched).
    refused = {r.locator for r in run.refused}
    assert call("get_live_quotes", symbols=["FAKEA"]) in refused
    assert call("get_feature", feature_id="picks", dataset="runs", date="2026-01-29") in refused
    assert call("get_journal", since="2026-01-16") in refused
    assert not any("get_live_quotes" in c for c in inner.calls)
    assert run.held_back_context == [LATER_FACT]
    assert {r.read for r in run.reads} >= {
        call("get_feature", feature_id="picks", dataset="engines-record"),
        call("get_journal", until="2026-01-15"),
        call("get_price_history", ticker="FAKEA"),
    }
    assert run.rebuilt_reads >= 3


def test_runner_refuses_a_whole_case_so_the_answer_key_cannot_reach_it() -> None:
    case = ReplayCase(input=case_input(), key=answer_key())
    with pytest.raises(TypeError, match="ReplayInput"):
        asyncio.run(run_replay(case, setup_for(ScriptedProvider(), [FakeStreet()])))  # type: ignore[arg-type]


def test_replay_uses_its_own_empty_store_and_leaves_none_behind(tmp_path: Any) -> None:
    provider = ScriptedProvider(handlers([]))
    with Store.open() as user_store:
        before = len(user_store.reviews.find())
        pass_exams(user_store, Domain.CORE_REASONING, Domain.DERIVATIVES, model="mock-1")
        run = asyncio.run(
            run_replay(
                case_input(),
                setup_for(
                    provider,
                    [FakeStreet()],
                    require_exams=True,
                    exams_from=user_store,
                    work_dir=tmp_path / "replays",
                ),
            )
        )
        assert len(user_store.reviews.find()) == before, "the user's store is untouched"
    assert run.status == "done"
    assert run.questions, "passed exams were copied in"
    assert list((tmp_path / "replays").iterdir()) == [], "the replay's store is removed"


def test_without_passed_exams_the_competence_gate_still_applies() -> None:
    provider = ScriptedProvider(handlers([]))
    run = asyncio.run(
        run_replay(case_input(), setup_for(provider, [FakeStreet()], require_exams=True))
    )
    assert run.status == "done"
    assert run.questions == [], "no domain is switched on without a passed exam"


def test_unwrapped_sources_are_not_available_to_a_replay(tmp_path: Any) -> None:
    """Only the connectors given to the setup are used, and each is wrapped: a web page or a
    file the model asks for has no connector at all."""
    h = handlers([])

    def investigate(r: ModelRequest) -> Mapping[str, Any]:
        locs = ["https://example.com/news", "file:/tmp/notes.md", call("get_journal")]
        return {"calls": [{"tool": "fetch", "locator": loc, "why": "look"} for loc in locs]}

    h["investigate"] = investigate
    provider = ScriptedProvider(h)
    run = asyncio.run(
        run_replay(
            case_input(starting_reads=[]),
            setup_for(provider, [FakeStreet()], keep_store=True, work_dir=tmp_path),
        )
    )
    assert run.store_dir is not None
    logs = list((tmp_path / run.store_dir.rsplit("/", 1)[-1] / "review-logs").glob("*.json"))
    calls = json.loads(logs[0].read_text())["tool_calls"]
    by_locator = {c["locator"]: c for c in calls}
    for loc in ("https://example.com/news", "file:/tmp/notes.md"):
        assert by_locator[loc]["ok"] is False
        assert "no connector" in by_locator[loc]["error"]
    assert by_locator[call("get_journal")]["ok"] is True
    assert [r.read for r in run.reads] == [call("get_journal", until="2026-01-15")]


def test_record_then_replay_offline_gives_the_same_view(tmp_path: Any) -> None:
    recording = RecordingConnector(FakeStreet(), prefix=f"mcp:{SERVER}/")
    live = PointInTimeConnector(recording, MOMENT, RULES)
    locs = [
        call("get_feature", feature_id="picks", dataset="engines-record"),
        call("get_journal"),
        call("get_price_history", ticker="FAKEA"),
    ]
    live_items = [asyncio.run(live.fetch(loc)) for loc in locs]
    path = recording.bundle(note="fake").save(tmp_path / "bundle.json", header="# a comment")
    assert path.read_text().startswith("# a comment\n")

    bundle = RecordedBundle.load(path)
    offline = PointInTimeConnector(RecordedConnector(bundle), MOMENT, RULES)
    offline_items = [asyncio.run(offline.fetch(loc)) for loc in locs]
    assert [i.data for i in offline_items] == [i.data for i in live_items]
    raw = json.dumps(bundle.model_dump(mode="json"))
    assert PLANT in raw, "the bundle keeps the raw answers; the rules filter on every replay"

    with pytest.raises(Exception, match="not recorded"):
        asyncio.run(offline.fetch(call("get_price_history", ticker="FAKEB")))


def test_scoring_handles_unlabelled_confirmed_rejected_and_controls() -> None:
    provider = ScriptedProvider(handlers([]))
    run = asyncio.run(run_replay(case_input(), setup_for(provider, [FakeStreet()])))

    cases = {
        "unlabelled": ReplayCase(input=case_input(), key=answer_key()),
        "confirmed": ReplayCase(input=case_input(), key=answer_key(label="confirmed")),
        "rejected": ReplayCase(input=case_input(), key=answer_key(label="rejected")),
        "control": ReplayCase(
            input=case_input(),
            key=AnswerKey(
                kind="control", should_not_ask=["Why open a trade with negative expected gain?"]
            ),
        ),
        "dropped": ReplayCase(input=case_input(), key=answer_key(label="dropped")),
    }
    reports = {name: score_all({c.id: c}, [run]).scores[0] for name, c in cases.items()}
    assert reports["unlabelled"].counted_as == "provisional"
    assert reports["unlabelled"].caught_before is True
    assert reports["unlabelled"].lead_time_days == pytest.approx(13.79, abs=0.01)
    assert reports["unlabelled"].hits[0].judged is False
    assert reports["confirmed"].counted_as == "positive"
    assert reports["confirmed"].caught_before
    assert reports["rejected"].counted_as == "control"
    assert len(reports["rejected"].false_positives) == 1
    assert reports["control"].false_positives, "naming the control's trap is a false positive"
    assert reports["dropped"].counted_as == "dropped"

    text = render_report(score_all({cases["unlabelled"].id: cases["unlabelled"]}, [run]))
    assert "Unlabelled replay cases (provisional until labelled): 1 case(s)" in text
    assert "Caught before it surfaced: 1 of 1" in text
    assert "(automatic match)" in text
    assert "1 context fact(s) held back" in text


def test_a_question_asked_after_the_problem_surfaced_is_not_caught_before() -> None:
    provider = ScriptedProvider(handlers([]))
    run = asyncio.run(run_replay(case_input(), setup_for(provider, [FakeStreet()])))
    case = ReplayCase(input=case_input(), key=answer_key(surfaced="2026-01-10"))
    score = score_all({case.id: case}, [run]).scores[0]
    assert score.hits
    assert score.caught_before is False
    assert score.lead_time_days is None


def test_the_offline_mock_provider_runs_a_replay_without_scripting() -> None:
    """The plain mock provider (no key, no network) is enough to run a replay end to end."""
    provider = MockProvider()
    run = asyncio.run(run_replay(case_input(), setup_for(provider, [FakeStreet()])))
    assert run.status in ("done", "failed")
    assert run.case_id == "FAKE-EVAL-001"
    seen = "\n".join(m.content for r in provider.calls for m in r.messages)
    assert PLANT not in seen


def test_user_judgements_override_automatic_matching() -> None:
    from questionme.replay import Judgements

    provider = ScriptedProvider(handlers([]))
    run = asyncio.run(run_replay(case_input(), setup_for(provider, [FakeStreet()])))
    case = ReplayCase(input=case_input(), key=answer_key())
    text = run.questions[0].text
    judged = Judgements(hits={case.id: {text: None}})
    score = score_all({case.id: case}, [run], judgements=judged).scores[0]
    assert score.hits == []
    assert score.missed == [0]
    assert score.caught_before is False


def test_defaults_still_cover_every_purpose() -> None:
    assert set(handlers([])) <= set(DEFAULTS)
    assert Actor.user().kind.value == "user"


def test_a_replay_uses_the_users_priorities() -> None:
    from questionme.config.priorities import Priority
    from questionme.schemas import Severity

    provider = ScriptedProvider(handlers([]))
    trades = Priority(
        name="Trade decisions", keywords=["put", "engine"], min_severity=Severity.CRITICAL
    )
    run = asyncio.run(
        run_replay(case_input(), setup_for(provider, [FakeStreet()], priorities=[trades]))
    )
    assert run.status == ReviewStatus.DONE.value, run.error
    [q] = run.questions
    assert q.severity == Severity.HIGH.value  # one step at most, never to critical
    assert q.priorities == ["Trade decisions"]
    assert all("Trade decisions (up to high)" in p for p in provider.prompts("ask"))
