"""Round 2 of the audit of whether QuestionMe understands what it questions: what each step
is shown about the target and the topic.

* A domain name a model writes a little differently ("probability", "execution") was
  dropped without a word, so a whole domain's checks were never offered.
* Pack checks the model already picked, then cut by the per-iteration cap, were put to it
  again: one more call, and a second answer could drop a check the first said applies.
* The list of known failure modes showed the first 40 checks in load order, so with all
  packs on, later domains (models, regimes, execution) never appeared.
* Each planning call listed every one of 147 calculations with its summary (about 27,000
  characters), most unrelated to the concern.
* The steps that plan, judge and ask about one concern never saw what the map of the
  target says about it, nor the packs' cited knowledge on its topic (the knowledge notes
  were used only by the exams).
"""

from __future__ import annotations

import asyncio
import re
from typing import Any

from questionme.models.mock import MockProvider
from questionme.packs.loader import load_packs
from questionme.review.base import ReviewContext
from questionme.review.budget import BudgetMeter
from questionme.review.llm import ModelClient
from questionme.review.packs import PackCheckGenerator, PackIndex
from questionme.review.steps import (
    ModelAsker,
    ModelEvaluator,
    ModelSelfAnswerCheck,
    ToolInvestigator,
    parse_domain,
    parse_domains,
    relevant_claims,
)
from questionme.schemas import (
    SEVERITY_RANK,
    Claim,
    ClaimKind,
    ClaimProvenance,
    Domain,
    Hypothesis,
    HypothesisKind,
    QuestionProvenance,
    ReviewBudget,
    Severity,
)
from review.test_focused_review_loop_pass3 import Recorder, context, setup
from review_fakes import LOOKAHEAD, STALE_FEED, packs

import factories

_PACKS = list(load_packs())


def _index() -> PackIndex:
    return PackIndex(_PACKS)


def _hyp(statement: str, stake: str, domains: list[Domain], check_id: str | None = None):
    return Hypothesis(
        id=Hypothesis.make_id(),
        target_id=factories.target().id,
        kind=HypothesisKind.HIDDEN_ASSUMPTION,
        statement=statement,
        stake=stake,
        stake_severity=Severity.HIGH,
        domains=domains,
        provenance=QuestionProvenance(provider="questionme", model="pack-check", check_id=check_id)
        if check_id
        else None,
    )


IV_AS_FORECAST = _hyp(
    "The put's chance of profit is computed from implied volatility (a market price) and then "
    "used as a real-world forecast for ranking and sizing.",
    "Risk-neutral probabilities overstate tail odds for puts, so the engine may rank and size "
    "on a biased chance of profit.",
    [Domain.DERIVATIVES, Domain.PROBABILITY_STATISTICS],
)


# -- domain names --------------------------------------------------------------------------


def test_a_domain_name_written_a_little_differently_still_counts() -> None:
    assert parse_domain("probability") is Domain.PROBABILITY_STATISTICS
    assert parse_domain("Probability & statistics") is Domain.PROBABILITY_STATISTICS
    assert parse_domain("execution") is Domain.MICROSTRUCTURE_EXECUTION
    assert parse_domain("options") is Domain.DERIVATIVES
    assert parse_domain("Market regime") is Domain.MARKET_REGIMES
    assert parse_domain("model risk") is Domain.MODELING_MODEL_RISK
    assert parse_domain("quant_backtesting") is Domain.QUANT_BACKTESTING
    # Ambiguous or unknown names are still dropped, never guessed.
    assert parse_domain("data") is None
    assert parse_domain("flows") is None
    assert parse_domain("astrology") is None
    assert parse_domains(["derivatives", "Derivatives", "probability", "nonsense"]) == [
        Domain.DERIVATIVES,
        Domain.PROBABILITY_STATISTICS,
    ]


# -- pack checks the model already picked --------------------------------------------------


class _Picking:
    def __init__(self, pick: list[str]) -> None:
        self.pick = pick
        self.offered: list[list[str]] = []

    async def structured(self, purpose: str, *, system: str, prompt: str, output: Any) -> Any:
        self.offered.append(re.findall(r'"id": "([A-Z]+-[A-Z]+-\d+)"', prompt))
        return output(check_ids=self.pick)


def test_a_picked_check_cut_by_the_cap_is_proposed_later_without_asking_again() -> None:
    client = _Picking([LOOKAHEAD.id, STALE_FEED.id])
    gen = PackCheckGenerator(PackIndex(packs()), client=client, max_checks=1)  # type: ignore[arg-type]
    t = factories.target()
    ctx = ReviewContext(
        review=factories.review(t),
        target=t,
        domains=[Domain.QUANT_BACKTESTING, Domain.DATA_SYSTEMS_INTEGRITY],
    )
    first = asyncio.run(gen.propose(ctx))
    assert len(first) == 1
    ctx.hypotheses = list(first)
    second = asyncio.run(gen.propose(ctx))
    ids = {h.provenance.check_id for h in [*first, *second] if h.provenance}
    assert ids == {LOOKAHEAD.id, STALE_FEED.id}
    assert len(client.offered) == 1  # asked once, kept its answer
    assert gen.declined == set()


# -- known failure modes -------------------------------------------------------------------


def test_known_failure_modes_give_every_domain_a_turn() -> None:
    index = _index()
    domains = [
        Domain.CORE_REASONING,
        Domain.DERIVATIVES,
        Domain.PORTFOLIO_RISK,
        Domain.MICROSTRUCTURE_EXECUTION,
        Domain.MARKET_REGIMES,
        Domain.MODELING_MODEL_RISK,
    ]
    digest = index.knowledge_digest(domains, limit=12)
    prefixes = set(re.findall(r"^- (FIN-[A-Z]+)-\d+", digest, re.MULTILINE))
    assert prefixes >= {"FIN-CR", "FIN-DV", "FIN-PR", "FIN-MR", "FIN-MO"}, digest
    assert re.search(r"^\(\d+ more, less severe, not listed\.\)$", digest, re.MULTILINE)
    # Each domain's most severe checks come first.
    first_dv = re.search(r"^- (FIN-DV-\d+)", digest, re.MULTILINE)
    assert first_dv is not None
    found = index.check(first_dv.group(1))
    assert found is not None
    ranks = [SEVERITY_RANK[c.severity] for _p, c in index.for_domains([Domain.DERIVATIVES])]  # type: ignore[attr-defined]
    assert SEVERITY_RANK[found[1].severity] == min(ranks)  # type: ignore[attr-defined]


def test_known_failure_modes_leave_out_the_ones_already_proposed_or_declined() -> None:
    index = _index()
    digest = index.knowledge_digest([Domain.DERIVATIVES], limit=100)
    assert "FIN-DV-001" in digest
    assert "FIN-DV-001" not in index.knowledge_digest(
        [Domain.DERIVATIVES], limit=100, skip={"FIN-DV-001"}
    )


# -- the calculation list ------------------------------------------------------------------


def test_a_planning_call_lists_unrelated_calculations_by_name_only() -> None:
    rec, toolbox, client = setup()
    inv = ToolInvestigator(client, toolbox)
    h = _hyp(
        "Trading costs may be left out of the backtest",
        "Net returns are overstated",
        [Domain.QUANT_BACKTESTING],
    )
    asyncio.run(inv.investigate(context(), h))
    (prompt,) = rec.prompts["investigate"]
    summaries = re.findall(r"^- [a-z_]+\.[a-z_0-9]+: ", prompt, re.MULTILINE)
    assert 0 < len(summaries) <= 24
    by_module = re.findall(r"^- [a-z_]+: [a-z_0-9]+(?:, [a-z_0-9]+)*$", prompt, re.MULTILINE)
    assert by_module
    # Every calculation is still named once.
    for name in toolbox.calc_names():
        module, _, short = name.rpartition(".")
        assert name in prompt or re.search(rf"^- {module}: .*\b{short}\b", prompt, re.MULTILINE)
    assert len(prompt) < 30_000


def test_the_self_answer_check_lists_the_related_calculations_with_their_summary() -> None:
    rec, toolbox, client = setup()
    q = factories.question(factories.target())
    asyncio.run(ModelSelfAnswerCheck(client, toolbox).plan(context(), IV_AS_FORECAST, q))
    (prompt,) = rec.prompts["self_answer"]
    assert len(prompt) < 20_000
    assert "More tested calculations by name" in prompt


# -- the map of the target and the topic, per concern ---------------------------------------


def _claim(statement: str, locator: str = "engine.py") -> Claim:
    return Claim(
        id=Claim.make_id(),
        target_id=factories.target().id,
        statement=statement,
        kind=ClaimKind.OBSERVED_BEHAVIOUR,
        provenance=ClaimProvenance.SOURCED,
        sources=[factories.source(locator)],
    )


def test_a_concern_is_shown_the_claims_of_the_map_about_it() -> None:
    claims = [
        _claim("The dashboard uses a dark theme", "ui.css"),
        _claim("The engine ranks puts by chance of profit from implied volatility", "rank.py"),
        _claim("The engine sizes each trade by a conviction multiplier", "size.py"),
    ]
    text = relevant_claims(claims, f"{IV_AS_FORECAST.statement} {IV_AS_FORECAST.stake}")
    assert "chance of profit from implied volatility" in text
    assert "rank.py" in text
    assert "dark theme" not in text
    assert relevant_claims(claims, "nothing in common here") == ""


def test_the_topic_background_for_a_concern_comes_from_the_packs_notes() -> None:
    bullets = _index().background(IV_AS_FORECAST)
    assert 1 <= len(bullets) <= 3
    assert any("risk-neutral" in b.lower() and "real-world" in b.lower() for b in bullets)
    assert all("[@" in b for b in bullets)  # cited


def test_a_pack_check_gets_the_notes_it_names() -> None:
    check = _hyp("x", "y", [Domain.DERIVATIVES], check_id="FIN-DV-001")
    bullets = _index().background(check)
    assert bullets
    assert any("ex-dividend" in b or "assign" in b for b in bullets)


def test_a_concern_with_nothing_in_the_notes_gets_no_background() -> None:
    odd = _hyp("Zxq vrb", "Plm wqt", [Domain.DERIVATIVES])
    assert _index().background(odd) == []


def test_a_loose_match_is_not_shown_as_background() -> None:
    # Shares only common words ("size", "rule", "trade") with notes on other topics; the
    # first version showed notes on regression to the mean and error guessing here.
    vague = _hyp(
        "The entry reason says 'half size', but the size block shows a conviction "
        "multiplier on a one-contract flat size; the half-size rule may do nothing.",
        "Risk per trade could be double what the rule intends.",
        [Domain.CORE_REASONING, Domain.PORTFOLIO_RISK],
    )
    assert _index().background(vague) == []
    fills = _hyp(
        "The backtest fills option trades at the mid price, but live orders cross the "
        "bid-ask spread.",
        "Backtest returns overstate live returns by the spread paid on each fill.",
        [Domain.QUANT_BACKTESTING, Domain.MICROSTRUCTURE_EXECUTION],
    )
    assert any("spread" in b for b in _index().background(fills))


class _Rec(Recorder):
    def __call__(self, request: Any) -> dict[str, Any]:
        self.prompts.setdefault(request.purpose, []).append(request.messages[-1].content)
        if request.purpose == "evaluate":
            return {"status": "open", "note": "more needed"}
        return {"questions": []}


def test_judging_and_asking_see_the_map_and_the_background() -> None:
    rec = _Rec()
    client = ModelClient(MockProvider(responder=rec), "mock-1", meter=BudgetMeter(ReviewBudget()))
    index = _index()
    ctx = context()
    ctx.claims = [_claim("The engine ranks puts by chance of profit from implied volatility")]
    asyncio.run(
        ModelEvaluator(client, background=index.background).evaluate(ctx, IV_AS_FORECAST, [])
    )
    (judge,) = rec.prompts["evaluate"]
    assert "Background on the topic" in judge
    assert "What the map of the target says about it" in judge
    twin = IV_AS_FORECAST.model_copy(update={"id": Hypothesis.make_id()})
    asyncio.run(ModelAsker(client, background=index.background).ask(ctx, [IV_AS_FORECAST, twin]))
    ask = rec.prompts["ask"][0]
    # The same notes are shown once in one prompt.
    assert ask.count("Background on the topic") == 1
