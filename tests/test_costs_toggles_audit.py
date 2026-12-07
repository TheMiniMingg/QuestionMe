"""Costs and settings audit (2026-12-04): every spend limit and toggle takes effect, not only
gets saved. Round 1: the spend caps."""

from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import anyio
import pytest
from mcp.shared.memory import create_connected_server_and_client_session
from typer.testing import CliRunner

from prcheck_fakes import DIFF, pr_info, private_repo, provider
from questionme.config.settings import (
    ModelChoice,
    ProviderKind,
    Settings,
    SpendCaps,
    load_settings,
    save_settings,
)
from questionme.interfaces.cli.app import build_app
from questionme.interfaces.mcp_server import create_server
from questionme.jobs.runner import JobRunner, recover_interrupted
from questionme.memory.resume import queue_resume
from questionme.prcheck.config import PRCheckConfigError, load_config
from questionme.prcheck.run import run_pr_check
from questionme.review import service
from questionme.schemas import (
    Actor,
    ActorKind,
    BudgetUsage,
    CostRecord,
    Review,
    ReviewBudget,
    ReviewStatus,
    StopReason,
    TargetKind,
    utcnow,
)
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_factory, tracker_handlers

runner = CliRunner()


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


@pytest.fixture
def factory():
    f = tracker_factory(ScriptedProvider(tracker_handlers()))
    service.set_engine_factory(f)
    yield f
    service.set_engine_factory(None)


def _settings(**spend: Any) -> None:
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
            spend=SpendCaps(**spend),
        )
    )


# -- the per-review cap applies to the reviews the user starts ---------------------------


def test_caps_set_review_is_the_budget_of_a_review_started_in_the_terminal(factory) -> None:
    _settings()
    assert cli("caps", "set", "review", "0.40").exit_code == 0
    with Store.open() as store:
        ready_store(store)
    done = cli("review", TRACKER, "--kind", "engine", "--json")
    assert done.exit_code == 0, done.output
    with Store.open() as store:
        (review,) = store.reviews.find()
    assert review.budget.max_cost_usd == Decimal("0.40")


def test_a_review_claude_starts_gets_the_per_review_cap_too(factory) -> None:
    _settings(per_review_usd=Decimal("0.30"))

    def payload(result: Any) -> dict[str, Any]:
        assert not result.isError, result.content
        data = result.structuredContent
        if data is not None:
            return data.get("result", data)
        return json.loads(result.content[0].text)

    with Store.open() as store:
        ready_store(store)
        server = create_server(store, JobRunner(store, factory), assistant_name="claude-code")

        async def flow() -> list[str]:
            async with create_connected_server_and_client_session(server) as client:
                a = payload(await client.call_tool("review_target", {"target": TRACKER}))
                b = payload(
                    await client.call_tool("question_decision", {"decision": "Buy FAKE calls"})
                )
                return [a["review_id"], b["review_id"]]

        ids = anyio.run(flow)
        for review_id in ids:
            assert store.reviews.require(review_id).budget.max_cost_usd == Decimal("0.30")


def test_unreadable_settings_fall_back_to_the_default_budget() -> None:
    with Store.open() as store:
        (store.path.parent / "settings.json").write_text("{not json")
        assert service.user_review_budget(store) == ReviewBudget()


# -- a scheduled job can lower its review's budget, never raise it -----------------------


def test_a_job_cannot_give_a_scheduled_review_more_than_the_scheduled_cap(factory) -> None:
    from questionme.schedule.calendar import MarketCalendar
    from questionme.schedule.jobs import Job, JobContext
    from questionme.schedule.settings import ScheduleSettings
    from questionme.schemas import JobRun

    settings = ScheduleSettings(review_cost_usd=Decimal("0.50"))
    with Store.open() as store:
        target = service.resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        job = Job(name="plugin", description="", cadence=None, run=None)  # type: ignore[arg-type]
        run = store.job_runs.add(JobRun.for_slot("plugin", utcnow()))
        ctx = JobContext(
            store=store,
            job=job,
            run=run,
            now=utcnow(),
            settings=settings,
            calendar=MarketCalendar(),
        )
        more = ctx.queue_review(target, max_cost_usd=Decimal("5"))
        less = ctx.queue_review(target, max_cost_usd=Decimal("0.10"))
        free = ctx.queue_review(target, max_cost_usd=Decimal(0))
        default = ctx.queue_review(target)
    assert more is not None
    assert more.budget.max_cost_usd == Decimal("0.50")
    assert less is not None
    assert less.budget.max_cost_usd == Decimal("0.10")
    assert free is not None
    assert free.budget.max_cost_usd == Decimal(0)
    assert default is not None
    assert default.budget.max_cost_usd == Decimal("0.50")


# -- a resumed review gets what is left of the budget, not a new one --------------------


def _interrupted(store: Store, spent: str, budget: str = "1.00") -> Review:
    target = service.resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
    review = service.create_review(
        store,
        target,
        requested_by=Actor.user(),
        budget=ReviewBudget(max_cost_usd=Decimal(budget), max_seconds=60),
    )
    store.cost_records.add(
        CostRecord(
            id=CostRecord.make_id(),
            provider="mock",
            model="mock-1",
            purpose="investigate",
            review_id=review.id,
            input_tokens=1,
            output_tokens=1,
            cost_usd=Decimal(spent),
        )
    )
    long_ago = utcnow() - timedelta(hours=2)
    return store.reviews.update(
        review.model_copy(update={"status": ReviewStatus.RUNNING, "started_at": long_ago})
    )


def test_a_resumed_review_gets_only_what_is_left_of_its_budget() -> None:
    with Store.open() as store:
        stopped = _interrupted(store, spent="0.70")
        recover_interrupted(store)
        failed = store.reviews.require(stopped.id)
        assert failed.status is ReviewStatus.FAILED
        assert "a new review picks up its work" in (failed.error or "")
        (resumed,) = [r for r in store.reviews.find() if r.resumed_from == stopped.id]
        assert resumed.budget.max_cost_usd == Decimal("0.30")
        assert resumed.budget.max_seconds == 60


def test_a_review_that_spent_its_budget_is_not_resumed() -> None:
    with Store.open() as store:
        stopped = _interrupted(store, spent="1.00")
        recover_interrupted(store)
        failed = store.reviews.require(stopped.id)
        assert failed.status is ReviewStatus.FAILED
        assert "its budget is spent" in (failed.error or "")
        assert not [r for r in store.reviews.find() if r.resumed_from == stopped.id]
        assert queue_resume(store, failed) is None


# -- the PR check's cap is checked before every call ------------------------------------


def _config(tmp: Path, *, cap: str = "1.00", model_extra: str = "") -> Path:
    cfg = private_repo(tmp)
    text = cfg.read_text().replace('max_cost_usd = "1.00"', f'max_cost_usd = "{cap}"')
    text = text.replace('model = "mock-1.0.0"', 'model = "mock-1.0.0"\n' + model_extra)
    cfg.write_text(text)
    return cfg


def test_the_pr_check_sends_no_call_whose_worst_case_is_over_its_cap(tmp_path: Path) -> None:
    work = tmp_path / "work"
    work.mkdir()
    p = provider()
    result = run_pr_check(
        pr_info(),
        DIFF.read_text(),
        load_config(_config(tmp_path, cap="0.001")),
        provider=p,
        work_dir=work,
    )
    # Even the first call could cost more than $0.001, so none is sent.
    assert p.requests == []
    assert result.questions == []


def test_the_pr_check_records_and_caps_spend_at_the_models_price(tmp_path: Path) -> None:
    work = tmp_path / "work"
    work.mkdir()
    result = run_pr_check(
        pr_info(),
        DIFF.read_text(),
        load_config(_config(tmp_path)),
        provider=provider(),
        work_dir=work,
        keep_data=True,
    )
    data = next(work.iterdir())
    with Store.open(data) as store:
        costs = store.cost_records.find(review_id=result.review.id)
    assert costs
    assert all(c.cost_usd > 0 for c in costs)
    assert sum((c.cost_usd for c in costs), Decimal(0)) <= Decimal("1.00")


def test_an_unpriced_pr_check_model_is_costed_high_and_says_how_to_price_it(
    tmp_path: Path,
) -> None:
    from questionme.prcheck.run import check_settings, unpriced_note

    cfg = load_config(_config(tmp_path))
    unpriced = cfg.model_copy(
        update={
            "model": cfg.model.model_copy(
                update={
                    "provider": ProviderKind.OPENAI_COMPATIBLE,
                    "model": "some-new-model",
                    "base_url": "https://llm.example.com/v1",
                }
            )
        }
    )
    note = unpriced_note(unpriced)
    assert note is not None
    assert "price_in" in note
    priced = unpriced.model_copy(
        update={
            "model": unpriced.model.model_copy(
                update={"price_in": Decimal("0.30"), "price_out": Decimal("1.20")}
            )
        }
    )
    assert unpriced_note(priced) is None
    (override,) = check_settings(priced).prices
    assert override.input_per_mtok == Decimal("0.30")
    assert check_settings(priced).spend.monthly_usd is None


def test_pr_check_prices_come_in_pairs(tmp_path: Path) -> None:
    with pytest.raises(PRCheckConfigError, match="price_in and price_out together"):
        load_config(_config(tmp_path, model_extra='price_in = "0.30"'))
    cfg = load_config(_config(tmp_path / "b", model_extra='price_in = "0.3"\nprice_out = "1.2"'))
    assert cfg.model.price_out == Decimal("1.2")


def test_settings_file_is_untouched_by_reading_the_budget() -> None:
    _settings(per_review_usd=Decimal("0.25"))
    before = load_settings()
    with Store.open() as store:
        assert service.user_review_budget(store).max_cost_usd == Decimal("0.25")
    assert load_settings() == before


# -- calls in flight in another process count against the caps --------------------------


def _client(store: Store, s: Settings):
    from questionme.models import MockProvider, ModelClient

    return ModelClient(store, s, {ProviderKind.MOCK: MockProvider()})


def test_a_call_in_flight_in_another_process_counts_against_the_monthly_cap() -> None:
    from questionme.models.client import SpendCapError

    s = Settings(
        default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
        spend=SpendCaps(monthly_usd=Decimal("1.00"), per_call_usd=None),
    )
    # Two connections to one data folder, as the MCP server and the scheduler have.
    with Store.open() as a, Store.open() as b:
        mcp_server, scheduler = _client(a, s), _client(b, s)
        token = mcp_server.ledger.reserve(None, Decimal("0.90"))
        assert scheduler.ledger.reserved() == Decimal("0.90")
        with pytest.raises(SpendCapError, match="this month's"):
            scheduler._check_and_reserve(None, Decimal("0.20"))  # pyright: ignore[reportPrivateUsage]
        mcp_server.ledger.release(token)
        assert scheduler.ledger.reserved() == 0
        held = scheduler._check_and_reserve(None, Decimal("0.20"))  # pyright: ignore[reportPrivateUsage]
        assert mcp_server.ledger.reserved() == Decimal("0.20")
        scheduler.ledger.release(held)


def test_a_reservation_left_by_a_dead_process_lapses() -> None:
    from questionme.models.client import reservation_ttl

    s = Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    with Store.open() as store:
        c = _client(store, s)
        c.ledger.reserve(None, Decimal("5"), ttl=timedelta(seconds=-1))  # already lapsed
        assert c.ledger.reserved() == 0
        c.ledger.reserve(None, Decimal("0.5"))
        assert c.ledger.reserved() == Decimal("0.5")
    assert reservation_ttl(600, 2) == timedelta(minutes=40)


def test_a_finished_call_leaves_no_reservation_behind() -> None:
    import asyncio

    s = Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    with Store.open() as store:
        c = _client(store, s)
        asyncio.run(c.ask("map", "hi"))
        left = store.fetchall("SELECT * FROM job_state WHERE job = '_spend_in_flight'")
        assert left == []


# --------------------------------------------------------------------------------------
# Round 4: a refusal says how to raise the cap that refused it
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("scope", "command"),
    [
        ("per-call", "questionme caps set call"),
        ("this month's", "questionme caps set monthly"),
        ("this review's", "questionme caps set review"),
    ],
)
def test_a_spend_cap_refusal_names_the_command_that_raises_it(scope: str, command: str) -> None:
    from questionme.models.client import SpendCapError

    message = str(SpendCapError(scope, Decimal("1"), Decimal("0.9"), Decimal("0.2")))
    assert command in message
    assert "max_tokens" not in message


# --------------------------------------------------------------------------------------
# Round 5: `questionme caps` says how often a limit cut reviews short, and why
# --------------------------------------------------------------------------------------


def _finished(
    store: Store,
    target_id: str,
    kind: ActorKind,
    *,
    stop: StopReason,
    used: BudgetUsage | None = None,
    days_ago: int = 1,
) -> None:
    when = utcnow() - timedelta(days=days_ago)
    store.reviews.add(
        Review(
            id=Review.make_id(),
            target_id=target_id,
            requested_by=Actor(kind=kind),
            status=ReviewStatus.DONE,
            started_at=when - timedelta(minutes=5),
            finished_at=when,
            stop_reason=stop,
            budget=ReviewBudget(max_cost_usd=Decimal("1")),
            budget_used=used or BudgetUsage(cost_usd=Decimal("0.70")),
        )
    )


def test_caps_counts_reviews_a_limit_stopped_and_names_the_fix() -> None:
    import factories

    _settings()
    with Store.open() as store:
        t = store.targets.add(factories.target())
        sched = ActorKind.SCHEDULER
        _finished(store, t.id, sched, stop=StopReason.BUDGET)  # spend
        _finished(store, t.id, sched, stop=StopReason.BUDGET, used=BudgetUsage(seconds=1600))
        _finished(store, t.id, sched, stop=StopReason.BUDGET, used=BudgetUsage(tool_calls=200))
        _finished(store, t.id, sched, stop=StopReason.NO_MATERIAL_CHANGE)
        _finished(store, t.id, sched, stop=StopReason.BUDGET, days_ago=40)  # too old
        _finished(store, t.id, ActorKind.USER, stop=StopReason.NO_MATERIAL_CHANGE)
        _finished(store, t.id, ActorKind.CI, stop=StopReason.BUDGET)  # the PR check's own
    out = cli("caps")
    assert out.exit_code == 0, out.output
    text = " ".join(out.output.split())
    assert "3 of 4 scheduled reviews stopped at a limit" in text
    assert "spend 1, time 1, tool calls 1" in text, out.output
    assert "questionme caps set scheduled-review <dollars>" in text
    assert "30 minutes and 200 tool calls" in text
    assert "reviews you started" not in text  # none of those stopped early


def test_caps_says_nothing_about_early_stops_when_none_happened() -> None:
    import factories

    _settings()
    with Store.open() as store:
        t = store.targets.add(factories.target())
        _finished(store, t.id, ActorKind.ASSISTANT, stop=StopReason.NO_MATERIAL_CHANGE)
    out = cli("caps")
    assert out.exit_code == 0, out.output
    assert "stopped at a limit" not in out.output


def test_caps_points_your_own_reviews_at_the_review_cap() -> None:
    import factories

    _settings()
    with Store.open() as store:
        t = store.targets.add(factories.target())
        _finished(store, t.id, ActorKind.ASSISTANT, stop=StopReason.BUDGET)
    text = " ".join(cli("caps").output.split())
    assert "1 of 1 reviews you started stopped at a limit before checking everything (spend 1)" in (
        text
    )
    assert "questionme caps set review <dollars>" in text
    assert "fixed" not in text  # time and tool calls were not the reason


def test_caps_does_not_blame_spend_for_a_review_that_ran_out_of_rounds() -> None:
    # A blind run of the planted suite (Haiku 5.5) ended every review at the loop's last
    # round with a tenth of its budget spent; that is recorded as a budget stop. Pointing at
    # a larger spend cap would only invite paying for nothing.
    from questionme.review.loop import LoopSettings
    from questionme.schemas import ReviewIteration

    import factories

    _settings()
    with Store.open() as store:
        t = store.targets.add(factories.target())
        _finished(
            store,
            t.id,
            ActorKind.USER,
            stop=StopReason.BUDGET,
            used=BudgetUsage(cost_usd=Decimal("0.09"), seconds=900),
        )
        review = store.reviews.find()[0]
        assert review.finished_at is not None
        for n in range(1, LoopSettings().max_iterations + 1):
            store.review_iterations.add(
                ReviewIteration(
                    id=ReviewIteration.make_id(),
                    review_id=review.id,
                    number=n,
                    started_at=review.finished_at,
                    finished_at=review.finished_at,
                    budget_used=BudgetUsage(),
                    material_change=True,
                )
            )
    text = " ".join(cli("caps").output.split())
    said = "1 of 1 reviews you started stopped at a limit before checking everything"
    assert f"{said} (rounds 1)" in text
    assert f"at most {LoopSettings().max_iterations} rounds of looking" in text
    assert "questionme caps set review <dollars>" not in text
