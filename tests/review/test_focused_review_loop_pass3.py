"""Regressions from pass 3 of the focused audit of the review loop (real calculations)."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any

from questionme.calc import registry
from questionme.models.mock import MockProvider
from questionme.review.base import ReviewContext
from questionme.review.budget import BudgetMeter
from questionme.review.llm import ModelClient
from questionme.review.steps import ModelSelfAnswerCheck, ToolInvestigator
from questionme.review.tools import ToolBox
from questionme.schemas import Domain, Hypothesis, HypothesisKind, ReviewBudget, Severity

import factories

#: An investigation prompt carried every input schema (about 270,000 characters, some 65,000
#: tokens) on every call; a review spent most of its budget re-sending it.
PROMPT_CEILING = 60_000


class Recorder:
    def __init__(self, plans: list[dict[str, Any]] | None = None) -> None:
        self.prompts: dict[str, list[str]] = {}
        self.plans = plans or []

    def __call__(self, request: Any) -> dict[str, Any]:
        self.prompts.setdefault(request.purpose, []).append(request.messages[-1].content)
        if request.purpose == "investigate":
            return self.plans.pop(0) if self.plans else {"calls": []}
        return {"tools_can_answer": False, "plan": ""}


def setup(plans: list[dict[str, Any]] | None = None) -> tuple[Recorder, ToolBox, ModelClient]:
    rec = Recorder(plans)
    meter = BudgetMeter(ReviewBudget())
    toolbox = ToolBox([], calc=registry(), meter=meter)
    client = ModelClient(MockProvider(responder=rec), "mock-1", meter=meter)
    return rec, toolbox, client


def context() -> ReviewContext:
    t = factories.target()
    return ReviewContext(review=factories.review(t), target=t)


def hypothesis(statement: str, stake: str = "Returns would be overstated") -> Hypothesis:
    return Hypothesis(
        id=Hypothesis.make_id(),
        target_id=factories.target().id,
        kind=HypothesisKind.FAILURE_MODE,
        statement=statement,
        stake=stake,
        stake_severity=Severity.HIGH,
        domains=[Domain.QUANT_BACKTESTING],
    )


def schemas_in(prompt: str) -> set[str]:
    start = prompt.index("[", prompt.index("Tools ("))
    listing, _ = json.JSONDecoder().raw_decode(prompt[start:])
    return {t["name"] for t in listing if t.get("input_schema")}


def test_planning_shows_a_shortlist_of_schemas_and_names_the_rest() -> None:
    rec, toolbox, client = setup()
    steps = ["tested calculations for this check: backtest.cost_sensitivity"]
    inv = ToolInvestigator(client, toolbox, guidance=lambda h: steps)
    h = hypothesis("Trading costs may be left out of the backtest", "Net returns are overstated")
    asyncio.run(inv.investigate(context(), h))
    (prompt,) = rec.prompts["investigate"]
    assert len(prompt) < PROMPT_CEILING
    shown = schemas_in(prompt)
    assert "backtest.cost_sensitivity" in shown  # named by the pack check
    assert len(shown) <= 1 + 12
    assert "options.black_scholes" not in shown
    # Still listed: unrelated ones by name only, grouped by module (understanding audit r2).
    assert re.search(r"^- options: .*\bblack_scholes\b", prompt, re.MULTILINE)


def test_a_calculation_tried_once_shows_its_schema_the_next_time() -> None:
    plan = {"calls": [{"tool": "calc", "function": "options.black_scholes", "inputs": {"x": 1}}]}
    rec, toolbox, client = setup([plan])
    inv = ToolInvestigator(client, toolbox)
    h = hypothesis("Fills may be assumed at the close")
    asyncio.run(inv.investigate(context(), h))
    assert "options.black_scholes" not in schemas_in(rec.prompts["investigate"][0])
    asyncio.run(inv.investigate(context(), h))
    assert "options.black_scholes" in schemas_in(rec.prompts["investigate"][1])


def test_the_self_answer_check_lists_tools_without_schemas() -> None:
    rec, toolbox, client = setup()
    check = ModelSelfAnswerCheck(client, toolbox)
    q = factories.question(factories.target())
    asyncio.run(check.plan(context(), hypothesis("x"), q))
    (prompt,) = rec.prompts["self_answer"]
    assert len(prompt) < PROMPT_CEILING
    assert "input_schema" not in prompt
    # Listed: by name and summary when it relates to the question, else by name in its module.
    assert "- backtest.cost_sensitivity:" in prompt or re.search(
        r"^- backtest: .*\bcost_sensitivity\b", prompt, re.MULTILINE
    )


def test_the_full_catalog_is_still_available() -> None:
    _, toolbox, _ = setup()
    full = toolbox.catalog()
    assert all(s.input_schema for s in full if s.kind.value == "calc")
    some = toolbox.catalog(schemas_for={"backtest.cost_sensitivity"})
    assert [s.name for s in some if s.input_schema] == ["backtest.cost_sensitivity"]
