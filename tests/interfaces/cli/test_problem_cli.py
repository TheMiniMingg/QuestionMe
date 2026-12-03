"""CLI: questionme problem (log, list, show, link, accept), stats, and respond follow-ups."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from questionme.interfaces.cli.app import build_app
from questionme.memory.problems import log_problem
from questionme.schemas import Actor, ActorKind
from questionme.store import Store

from factories import hypothesis, question, target

runner = CliRunner()


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


def seeded() -> tuple[str, str]:
    with Store.open() as store:
        t = store.targets.add(target())
        h = store.hypotheses.add(hypothesis(t))
        q = store.questions.add(question(t, hypothesis_id=h.id))
        return t.id, q.id


def test_log_link_list_and_stats() -> None:
    t_id, q_id = seeded()
    logged = cli(
        "problem",
        "log",
        "Inputs were not available before the decision",
        "--target",
        t_id,
        "--severity",
        "high",
        "--json",
    )
    assert logged.exit_code == 0, logged.output
    view = json.loads(logged.output)
    assert view["link"] == "not decided yet"
    assert view["maybe_named_by"][0]["id"] == q_id

    linked = cli("problem", "link", view["id"], q_id)
    assert linked.exit_code == 0, linked.output
    assert f"linked to {q_id}" in linked.output

    shown = cli("problem", "show", view["id"])
    assert "named first by" in shown.output

    missed = cli("problem", "log", "Something nobody asked about", "--none")
    assert missed.exit_code == 0, missed.output
    assert "no earlier question named it" in missed.output

    listed = cli("problem", "list")
    assert listed.exit_code == 0
    assert "Something nobody asked about" in listed.output

    stats = cli("stats", "--json")
    assert stats.exit_code == 0, stats.output
    measures = json.loads(stats.output)
    assert measures["problems"]["caught_before"] == 1
    assert measures["problems"]["missed"] == 1
    assert "1 named first by a question" in cli("stats").output

    bad = cli("problem", "log", "x", "--question", q_id, "--none")
    assert bad.exit_code != 0


def test_accept_an_assistants_proposed_link() -> None:
    _t, q_id = seeded()
    with Store.open() as store:
        p = log_problem(
            store,
            "FAKE fills",
            reported_by=Actor(kind=ActorKind.ASSISTANT, name="claude"),
            earlier_question_id=q_id,
        )
    result = cli("problem", "accept", p.id)
    assert result.exit_code == 0, result.output
    with Store.open() as store:
        assert store.problems.require(p.id).link_confirmed


def test_thumbs_down_from_the_cli_opens_a_follow_up() -> None:
    _t, q_id = seeded()
    result = cli("respond", q_id, "down", "--note", "fix the fills", "--tag", "changed_my_decision")
    assert result.exit_code == 0, result.output
    assert "Follow-up qst_" in result.output
    assert "kept as context" in result.output
