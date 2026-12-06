"""The source check: before a review asks any model anything, the sources it needs are read
(free, no model), and each one that could not be used is the review's first question."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from questionme.connectors.base import AccessDeniedError, ConnectorError, FetchedItem, ItemRef
from questionme.connectors.health import SourceDownError, classify_error
from questionme.connectors.mcp_client import McpToolError
from questionme.connectors.oauth import SignInNeededError
from questionme.i18n import use_language
from questionme.review import service
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.render import question_view, review_view
from questionme.review.service import create_review, list_questions, resolve_target
from questionme.review.source_marks import is_source_question, source_issue
from questionme.review.sources import (
    SourceCheck,
    record,
    record_trade_source,
    sessions_missed,
    trade_source_read,
)
from questionme.review.tools import ToolBox
from questionme.schemas import (
    Actor,
    QuestionStatus,
    ResponseKind,
    ReviewStatus,
    Severity,
    SourceIssue,
    SourceKind,
    SourceRef,
    TargetKind,
)
from questionme.store import Store
from review_fakes import (
    TRACKER,
    FakeConnector,
    ScriptedProvider,
    ready_store,
    tracker_config,
    tracker_connector,
    tracker_handlers,
    tracker_items,
)

ME = Actor.user()


def et(day: int, hour: int, minute: int = 0) -> datetime:
    """A time in December 2026, New York (EST, UTC-5)."""
    return datetime(2026, 12, day, tzinfo=UTC) + timedelta(hours=hour + 5, minutes=minute)


# --------------------------------------------------------------------------------------
# Sorting a failed read
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "issue", "whole"),
    [
        (SignInNeededError("MCP server mingstreet needs you to sign in again"), "key", True),
        (ConnectorError("mcp:x answered HTTP 401"), "key", True),
        (
            ConnectorError("Webull answered: Invalid credentials, check the environment"),
            "key",
            True,
        ),
        (ConnectorError("secret 'X_KEY' for MCP server x is not set"), "key", True),
        (ConnectorError("app key for source webull is not set (secret 'K')"), "key", True),
        (ConnectorError("Alpaca refused the key (check the key id and secret)"), "key", True),
        (ConnectorError("IBKR refused the Flex request (1012: Token has expired.)"), "key", True),
        (httpx.ReadTimeout("slow"), "unreadable", True),
        (httpx.ConnectError("no route"), "unreadable", True),
        (ConnectorError("FRED answered HTTP 503"), "unreadable", True),
        (ConnectorError("FRED answered HTTP 429: rate limit"), "unreadable", True),
        (ConnectorError("BLS refused the download without a key"), "key", False),
    ],
)
def test_a_failure_about_the_source_itself_is_sorted_by_its_words(
    error: BaseException, issue: str, whole: bool
) -> None:
    failure = classify_error(error)
    assert failure is not None
    assert failure.issue.value == issue
    assert failure.whole_source is whole


def test_a_read_the_model_got_wrong_is_not_a_source_problem() -> None:
    # Missing items, bad arguments and safety refusals say nothing about the source.
    for error in (
        FileNotFoundError("file:/x/nope.py"),
        ConnectorError("bad series id 'NOPE'"),
        AccessDeniedError("refused: .env usually holds secrets"),
        SourceDownError("mcp:x", "it could not be reached"),
    ):
        assert classify_error(error) is None, error
    # The same missing item is a problem when it is the target's own read.
    own = classify_error(FileNotFoundError("file:/x/nope.py"), own_read=True)
    assert own is not None
    assert own.issue is SourceIssue.UNREADABLE
    assert not own.whole_source
    # Never a safety refusal, even for the target's own read.
    assert classify_error(AccessDeniedError("never read: secrets"), own_read=True) is None


def test_a_servers_own_error_text_cannot_mark_the_whole_source_down() -> None:
    # A tool's error detail is the server's untrusted text: only the connector's words count.
    error = McpToolError("get_stock answered with an error", detail="HTTP 401 Invalid credentials")
    failure = classify_error(error)
    assert failure is None or not failure.whole_source
    own = classify_error(error, own_read=True)
    assert own is not None
    assert not own.whole_source


# --------------------------------------------------------------------------------------
# Old data
# --------------------------------------------------------------------------------------


def test_sessions_missed_counts_only_full_sessions_with_no_data() -> None:
    friday_build = et(4, 15)  # built during Friday's session: Friday is covered
    assert sessions_missed(friday_build, et(5, 12)) == 0  # Saturday: nothing missed
    assert sessions_missed(friday_build, et(7, 20)) == 0  # Monday's close is too recent
    assert sessions_missed(friday_build, et(7, 23)) == 1  # Monday closed 7 h ago
    assert sessions_missed(friday_build, et(10, 23)) == 4
    # Christmas (Friday 25th) has no session: Wednesday evening's data read on Monday 28th
    # before its close missed only Thursday 24th (an early close, but a session).
    assert sessions_missed(et(23, 17), et(28, 12)) == 1


# --------------------------------------------------------------------------------------
# Reviews
# --------------------------------------------------------------------------------------


@dataclass
class Broken(FakeConnector):
    """Reads fine until ``fail`` says otherwise for a locator."""

    error: BaseException | None = None
    fail_prefix: str = ""

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        if self.error is not None and not self.fail_prefix:
            raise self.error
        return await super().list_items(locator, limit=limit)

    async def fetch(self, locator: str) -> FetchedItem:
        if self.error is not None and locator.startswith(self.fail_prefix or locator):
            raise self.error
        return await super().fetch(locator)


def broken(error: BaseException | None, fail_prefix: str = "") -> Broken:
    return Broken(
        prefix="mcp:fakestreet",
        items=tracker_items(),
        connector_name="mcp:fakestreet",
        error=error,
        fail_prefix=fail_prefix,
    )


def run_review(store: Store, provider: ScriptedProvider, connector: Any) -> Any:
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=ME)
    engine = build_engine(store, review, tracker_config(provider, connectors=[connector]))
    return asyncio.run(ReviewLoop(store, engine).run(review.id))


def test_a_target_nothing_of_which_can_be_read_stops_before_any_model_call() -> None:
    provider = ScriptedProvider(tracker_handlers())
    error = SignInNeededError("MCP server fakestreet needs you to sign in again")
    with Store.open() as store:
        ready_store(store)
        done = run_review(store, provider, broken(error))
        assert provider.requests == []  # nothing paid
        assert store.cost_records.count() == 0
        assert done.status is ReviewStatus.FAILED
        assert "no model was asked anything" in (done.error or "")
        (problem,) = done.source_problems
        assert problem.issue is SourceIssue.KEY
        assert problem.whole_target
        assert problem.reason == "its sign-in expired"
        assert done.question_ids == [problem.question_id]
        q = store.questions.get(problem.question_id)
        assert q is not None
        assert is_source_question(q)
        assert q.severity is Severity.HIGH
        assert q.text.startswith("I couldn't read the fakestreet MCP server (its sign-in expired)")
        assert "went unchecked" in q.text
        assert "`questionme setup`" in q.what_would_resolve
        assert q.provenance.check_id == "QM-SRC-KEY"
        # The read it tried is named, and backed by evidence like any question.
        assert q.checked
        assert q.evidence_ids
        assert q.hypothesis_id


def test_a_source_that_goes_down_halfway_is_asked_about_first_and_not_waited_on_again() -> None:
    provider = ScriptedProvider(tracker_handlers())
    # The listing works, then reading the fills times out: every later read of the same
    # server is skipped instead of waiting for it again.
    connector = broken(httpx.ReadTimeout("slow"), fail_prefix=f"{TRACKER}/fills.json")
    with Store.open() as store:
        ready_store(store)
        done = run_review(store, provider, connector)
        assert done.status is ReviewStatus.DONE, done.error
        assert done.error
        assert done.error.startswith("Incomplete: ")
        problem = next(p for p in done.source_problems if p.issue is SourceIssue.UNREADABLE)
        assert problem.reason == "it did not answer in time"
        assert done.question_ids[0] == problem.question_id  # first, before the model's
        assert len(done.question_ids) > 1
        assert "mcp:fakestreet" in done.sources_read  # other reads worked
        ordered = list_questions(store, limit=50)
        assert ordered[0].id == problem.question_id


def test_a_problem_still_open_is_carried_not_asked_twice_and_asked_again_after_it_recovers() -> (
    None
):
    error = SignInNeededError("MCP server fakestreet needs you to sign in again")
    with Store.open() as store:
        ready_store(store)
        first = run_review(store, ScriptedProvider(tracker_handlers()), broken(error))
        qid = first.question_ids[0]
        # Same failure, question still open: carried, nothing new asked.
        second = run_review(store, ScriptedProvider(tracker_handlers()), broken(error))
        assert second.question_ids == []
        assert second.source_problems[0].question_id == qid
        assert qid in second.carried_question_ids
        # The user says it is handled; it still fails, but it has not read fine since:
        # not asked again (the answer stands).
        service.respond(store, qid, ResponseKind.THUMBS_UP, responder=ME)
        third = run_review(store, ScriptedProvider(tracker_handlers()), broken(error))
        assert third.question_ids == []
        assert third.source_problems[0].question_id is None
        # Its note does not point at a "first question" this review did not ask.
        assert "The first question" not in (third.error or "")
        assert "answered before" in (third.error or "")
        # It reads fine: nothing to ask. Then it breaks again: a new problem, asked again.
        ok = run_review(store, ScriptedProvider(tracker_handlers()), tracker_connector())
        assert ok.status is ReviewStatus.DONE
        assert not ok.source_problems
        again = run_review(store, ScriptedProvider(tracker_handlers()), broken(error))
        assert again.question_ids
        assert again.question_ids[0] != qid


def test_an_open_source_question_is_marked_stale_once_the_source_reads_fine() -> None:
    error = httpx.ConnectError("no route")
    with Store.open() as store:
        ready_store(store)
        first = run_review(store, ScriptedProvider(tracker_handlers()), broken(error))
        qid = first.question_ids[0]
        run_review(store, ScriptedProvider(tracker_handlers()), tracker_connector())
        q = store.questions.get(qid)
        assert q is not None
        assert q.status is QuestionStatus.OPEN
        assert q.stale_since is not None  # it may be settled; only the user closes it


def test_a_review_with_nothing_wrong_raises_nothing() -> None:
    provider = ScriptedProvider(tracker_handlers())
    with Store.open() as store:
        ready_store(store)
        done = run_review(store, provider, tracker_connector())
        assert done.status is ReviewStatus.DONE, done.error
        assert done.source_problems == []
        assert done.sources_read == ["mcp:fakestreet"]
        assert not any(is_source_question(q) for q in store.questions.find())


# --------------------------------------------------------------------------------------
# The check on its own (Mingstreet reads, locators nothing reads)
# --------------------------------------------------------------------------------------


FRIDAY_BUILD = et(4, 15)


@dataclass
class Envelopes(FakeConnector):
    """A Mingstreet-shaped server: every read answers, built at ``as_of``."""

    as_of: datetime = FRIDAY_BUILD
    warnings: tuple[str, ...] = ()

    def can_read(self, locator: str) -> bool:
        return locator.startswith("mcp:mingstreet/")

    async def fetch(self, locator: str) -> FetchedItem:
        source = SourceRef(kind=SourceKind.MCP_TOOL, locator=locator, as_of=self.as_of)
        data = {"as_of": self.as_of.isoformat(), "warnings": list(self.warnings), "results": {}}
        return FetchedItem(source=source, media_type="application/json", data=data)


def mingstreet(**kw: Any) -> Envelopes:
    return Envelopes(prefix="mcp:mingstreet", items={}, connector_name="mcp:mingstreet", **kw)


def check(connector: Any, locator: str, now: datetime) -> tuple[SourceCheck, Any]:
    with Store.open() as store:
        target = resolve_target(store, locator)
    sc = SourceCheck(ToolBox([connector]), [connector], now=now)
    asyncio.run(sc.before(target))
    return sc, target


def test_daily_market_data_that_missed_sessions_is_raised_as_old() -> None:
    sc, _ = check(mingstreet(), "mingstreet:stock/FAKEA", et(7, 23))
    (found,) = sc.found
    assert found.issue is SourceIssue.STALE
    assert found.sessions == 1
    assert found.severity is Severity.MEDIUM
    sc, _ = check(mingstreet(), "mingstreet:stock/FAKEA", et(10, 23))
    assert sc.found[0].severity is Severity.HIGH  # 3 sessions or more
    sc, _ = check(mingstreet(), "mingstreet:stock/FAKEA", et(7, 20))
    assert sc.found == []  # Monday's builds may still be running


def test_a_sources_own_stale_warning_is_raised() -> None:
    sc, _ = check(
        mingstreet(as_of=et(7, 15), warnings=("STALE_SOURCE: options feed is 3 days old",)),
        "mingstreet:stock/FAKEA",
        et(7, 16),
    )
    (found,) = sc.found
    assert found.issue is SourceIssue.STALE
    assert found.reason == "it says its data is stale"
    assert not sc.whole_target  # it was read


def test_a_locator_nothing_can_read_is_explained_from_the_settings() -> None:
    sc, _ = check(mingstreet(), "file:/tmp/fake-project", et(7, 12))
    (found,) = sc.found
    assert found.issue is SourceIssue.BLOCKED
    assert found.source == "files"
    assert found.fix_hint["allow"] == "/tmp/fake-project"
    assert sc.whole_target


def test_the_question_reads_in_chinese_when_questions_are_written_in_chinese() -> None:
    error = SignInNeededError("MCP server fakestreet needs you to sign in again")
    with Store.open() as store:
        ready_store(store)
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        review = create_review(store, target, requested_by=ME)
        sc = SourceCheck(ToolBox([broken(error)]), [broken(error)])
        found = asyncio.run(sc.before(target))
        out = record(store, review, target, found, language="zh-CN")
        q = store.questions.get(out.asked[0])
        assert q is not None
        assert q.text.startswith("我无法读取 MCP 服务器 fakestreet（登录已过期）")  # noqa: RUF001
        assert "`questionme setup`" in q.what_would_resolve
        with use_language("zh-CN"):
            view = question_view(q)
        assert view["source_issue"] == "key"
        assert view["check"]["id"] == "QM-SRC-KEY"


# --------------------------------------------------------------------------------------
# Broker trade sources (the scheduled trade check)
# --------------------------------------------------------------------------------------

WEBULL_401 = "Webull answered: HTTP Status: 401 Invalid credentials, check the environment"


def test_a_trade_source_that_cannot_be_read_is_asked_about_once() -> None:
    fix = "Webull does not know this app key in its live environment ..."
    with Store.open() as store:
        rid, out = record_trade_source(
            store, "webull", WEBULL_401, requested_by=Actor.system(), fix=fix
        )
        assert rid is not None
        assert len(out.asked) == 1
        q = store.questions.get(out.asked[0])
        assert q is not None
        assert source_issue(q) == "key"
        assert q.text.startswith("I couldn't read the trade source webull (it refused the key or")
        assert "its new trades and how they compare with their plans" in q.text
        assert q.what_would_resolve == fix
        review = store.reviews.get(rid)
        assert review is not None
        assert review.status is ReviewStatus.DONE
        assert review.error
        assert review.error.startswith("Incomplete: the trade source webull")
        assert review.question_ids == out.asked
        # Next run, same failure: carried, no new review.
        rid2, out2 = record_trade_source(store, "webull", WEBULL_401, requested_by=Actor.system())
        assert rid2 is None
        assert out2.carried == out.asked
        # Answered, and not read fine since: not asked again.
        service.respond(store, out.asked[0], ResponseKind.THUMBS_UP, responder=ME)
        answered = store.questions.get(out.asked[0])
        assert answered is not None
        before = answered.updated_at - timedelta(minutes=1)
        rid3, _ = record_trade_source(
            store, "webull", WEBULL_401, requested_by=Actor.system(), last_ok=before
        )
        assert rid3 is None
        # It read fine after the answer, then failed again: asked again.
        after = answered.updated_at + timedelta(minutes=1)
        rid4, out4 = record_trade_source(
            store, "webull", WEBULL_401, requested_by=Actor.system(), last_ok=after
        )
        assert rid4 is not None
        assert out4.asked
        assert out4.asked != out.asked


def test_a_trade_source_that_reads_fine_again_settles_its_open_question() -> None:
    with Store.open() as store:
        assert trade_source_read(store, "never-failed") == []  # creates nothing
        _, out = record_trade_source(store, "ibkr", "IBKR answered HTTP 503", requested_by=ME)
        assert trade_source_read(store, "ibkr") == out.asked
        q = store.questions.get(out.asked[0])
        assert q is not None
        assert q.stale_since is not None


def test_the_review_page_and_json_list_the_sources_first() -> None:
    from questionme.interfaces.web import WebApp

    error = SignInNeededError("MCP server fakestreet needs you to sign in again")
    with Store.open() as store:
        ready_store(store)
        done = run_review(store, ScriptedProvider(tracker_handlers()), broken(error))
        view = review_view(store, done)
        (p,) = view["source_problems"]
        assert p["issue"] == "key"
        assert p["whole_target"]
        assert p["question_id"]
        assert view["questions"][0]["source_issue"] == "key"
    page = WebApp().review(done.id) or ""
    assert "Sources it could not use as it should (1)" in page
    assert 'class="chip srcchk"' in page
    assert "From the source check, which asks no model" in page


# --------------------------------------------------------------------------------------
# Audit round 1: websites, single files, network wording, re-asking, optional sources
# --------------------------------------------------------------------------------------


def _site(request: httpx.Request) -> httpx.Response:
    if request.url.host == "down.example":
        raise httpx.ConnectTimeout("slow")
    if request.url.path == "/gone":
        return httpx.Response(404)
    if request.url.path == "/login":
        return httpx.Response(403)
    return httpx.Response(200, text="hello", headers={"content-type": "text/plain"})


def _web() -> Any:
    from questionme.connectors.web import WebConnector

    return WebConnector(["example.com", "down.example"], transport=httpx.MockTransport(_site))


def _probe(locator: str, *connectors: Any) -> SourceCheck:
    with Store.open() as store:
        target = resolve_target(store, locator)
    sc = SourceCheck(ToolBox(list(connectors)), list(connectors))
    asyncio.run(sc.before(target))
    return sc


def test_a_web_page_is_read_before_the_review_since_listing_it_reads_nothing() -> None:
    assert _probe("https://example.com/page", _web()).found == []
    gone = _probe("https://example.com/gone", _web())
    (found,) = gone.found
    assert found.issue is SourceIssue.UNREADABLE
    assert found.source == "web:example.com"
    assert gone.whole_target  # nothing of it was read: no model is paid to say so
    refused = _probe("https://example.com/login", _web())
    (found,) = refused.found
    # A website takes no key from QuestionMe: its 403 is the page refusing, not a key.
    assert found.issue is SourceIssue.BLOCKED
    assert found.reason == "it refused the read"


def test_one_website_that_is_down_does_not_stop_reads_from_the_others() -> None:
    toolbox = ToolBox([_web()])
    asyncio.run(toolbox.fetch("https://down.example/x"))
    assert set(toolbox.down) == {"web:down.example"}
    ok = asyncio.run(toolbox.fetch("https://example.com/page"))
    assert ok.ok
    skipped = asyncio.run(toolbox.fetch("https://down.example/y"))
    assert isinstance(toolbox.failures[skipped.call.ref], SourceDownError)


def test_a_single_file_target_raises_nothing(tmp_path: Any) -> None:
    from questionme.connectors.files import FilesConnector

    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "one").mkdir()
    (tmp_path / "one" / "b.py").write_text("y = 2\n")
    files = FilesConnector([tmp_path])
    assert _probe(f"file:{tmp_path}/a.py", files).found == []
    assert _probe(f"file:{tmp_path}/one", files).found == []
    missing = _probe(f"file:{tmp_path}/gone.py", files)
    assert [f.issue for f in missing.found] == [SourceIssue.UNREADABLE]
    assert missing.whole_target


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("GitHub request failed: ConnectTimeout", "it did not answer in time"),
        ("fred: fred:series/X: request failed (ReadTimeout)", "it did not answer in time"),
        ("request to example.com failed: ConnectError", "it could not be reached"),
        ("git fetch timed out in /repo", "it did not answer in time"),
    ],
)
def test_network_failures_are_recognised_in_every_connectors_words(text: str, reason: str) -> None:
    failure = classify_error(ConnectorError(text))
    assert failure is not None
    assert failure.reason == reason
    assert failure.whole_source


def test_a_question_is_asked_again_only_once_the_same_problem_was_gone() -> None:
    from questionme.review.sources import _read_fine_since
    from questionme.schemas import SourceProblem

    stale = SourceProblem(
        issue=SourceIssue.STALE,
        source="mcp:x",
        label="x",
        detail="old",
        unchecked="all",
        fix="wait",
    )
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        answered = datetime.now(UTC) - timedelta(hours=1)
        later = create_review(store, target, requested_by=ME)
        store.reviews.update(
            later.model_copy(
                update={
                    "finished_at": datetime.now(UTC),
                    "sources_read": ["mcp:x"],
                    "source_problems": [stale],
                }
            )
        )
        # Read, but still stale: not "fine" for a stale question; fine for a key question.
        assert not _read_fine_since(
            store, target.id, SourceIssue.STALE, "mcp:x", answered, "rev_other"
        )
        assert _read_fine_since(store, target.id, SourceIssue.KEY, "mcp:x", answered, "rev_other")


def test_an_optional_source_the_model_wanted_but_the_user_left_off_is_not_asked_about() -> None:
    # The user keeps EDGAR and BEA unset on purpose (keys are optional): a model's read of
    # them is left out, not turned into a question on every target.
    sc = SourceCheck(ToolBox([tracker_connector()]), [tracker_connector()])
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
    asyncio.run(sc.before(target))
    asyncio.run(sc.toolbox.fetch("edgar:company/0000320193/facts"))
    asyncio.run(sc.toolbox.fetch("bea:NIPA/values/TableName"))
    assert sc.after() == []


# --------------------------------------------------------------------------------------
# Audit round 2: honest wording, every read's own outcome, empty and refused folders
# --------------------------------------------------------------------------------------


def _texts_for(sc: SourceCheck, target: Any, language: str | None = None) -> Any:
    with Store.open() as store:
        review = create_review(store, target, requested_by=ME)
        out = record(store, review, target, sc.found, language=language)
        return [store.questions.require(i) for i in out.asked]


def test_a_problem_met_during_the_review_does_not_claim_it_was_found_before() -> None:
    provider = ScriptedProvider(tracker_handlers())
    connector = broken(httpx.ReadTimeout("slow"), fail_prefix=f"{TRACKER}/fills.json")
    with Store.open() as store:
        ready_store(store)
        done = run_review(store, provider, connector)
        q = store.questions.require(done.question_ids[0])
        assert q.why_tools_cannot_answer.startswith(
            "QuestionMe ran into it in the reads this review made."
        )
        # Each read says what happened to it: the read skipped because the source had
        # already failed does not repeat the first read's timeout.
        rows = [c.what for c in q.checked]
        assert rows[0].endswith("ReadTimeout: slow")
        assert all(
            r.endswith("not tried, since the source had already failed in this review")
            for r in rows[1:]
        )
        assert len(rows) > 1
        view = question_view(q)
        assert view["check"]["title"] == "source check (no model)"


def test_a_trade_source_question_speaks_of_the_trade_check_not_a_review() -> None:
    with Store.open() as store:
        _, out = record_trade_source(store, "ibkr", "IBKR answered HTTP 503", requested_by=ME)
        q = store.questions.require(out.asked[0])
    assert q.text.startswith("I couldn't read the trade source ibkr (it answered with a server")
    assert q.why_it_matters.startswith("Until it can be read, its new trades are not compared")
    assert q.why_tools_cannot_answer.startswith("QuestionMe tried it itself when it checked")
    assert "review" not in q.why_it_matters


def test_a_page_that_refuses_the_read_says_so_in_its_fix() -> None:
    sc = _probe("https://example.com/login", _web())
    with Store.open() as store:
        target = resolve_target(store, "https://example.com/login")
    (q,) = _texts_for(sc, target)
    assert "refused to show the page" in q.what_would_resolve
    assert "What QuestionMe may read" not in q.what_would_resolve


def test_an_empty_folder_is_not_called_moved_or_deleted(tmp_path: Any) -> None:
    from questionme.connectors.files import FilesConnector

    (tmp_path / "empty").mkdir()
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets" / ".env").write_text("KEY=1\n")
    files = FilesConnector([tmp_path])
    for name in ("empty", "secrets"):
        sc = _probe(f"file:{tmp_path}/{name}", files)
        (found,) = sc.found
        assert found.reason == "there is nothing in it QuestionMe can read"
        assert sc.whole_target  # nothing to review: no model is paid to say so
        with Store.open() as store:
            target = resolve_target(store, f"file:{tmp_path}/{name}")
        (q,) = _texts_for(sc, target)
        assert "holds nothing QuestionMe reads" in q.what_would_resolve
        assert "moved" not in q.text + q.what_would_resolve


def test_a_folder_this_computer_will_not_open_says_where_to_give_access(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import os as real_os

    from questionme.connectors import files as files_module
    from questionme.connectors.files import FilesConnector

    (tmp_path / "Documents").mkdir()
    (tmp_path / "Documents" / "plan.md").write_text("plan\n")
    locked = str(tmp_path / "Documents")
    real_scandir = real_os.scandir

    def scandir(path: Any = ".") -> Any:
        if str(path) == locked:
            raise PermissionError(1, "Operation not permitted")
        return real_scandir(path)

    monkeypatch.setattr(files_module.os, "scandir", scandir)
    sc = _probe(f"file:{locked}", FilesConnector([tmp_path]))
    (found,) = sc.found
    assert found.issue is SourceIssue.BLOCKED
    assert found.reason == "this computer did not let QuestionMe read it"
    assert sc.whole_target
    with Store.open() as store:
        target = resolve_target(store, f"file:{locked}")
    (q,) = _texts_for(sc, target, "zh-CN")
    assert "完全磁盘访问权限" in q.what_would_resolve
    assert "这台电脑不允许 QuestionMe 读取它" in q.text


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        (
            "Webull's MCP server could not be read: [Errno 61] Connection refused",
            "it could not be reached",
        ),
        ("[Errno 8] nodename nor servname provided, or not known", "it could not be reached"),
        (
            "IBKR refused the Flex request (1018: Too many requests have been made from this "
            "token. Please try again shortly.)",
            "it is limiting requests",
        ),
        (
            "[Errno 13] Permission denied: '/Users/me/trades/a.csv'",
            "this computer did not let QuestionMe read it",
        ),
    ],
)
def test_broker_and_system_errors_are_named(text: str, reason: str) -> None:
    failure = classify_error(text, own_read=True)
    assert failure is not None
    assert failure.reason == reason


def test_what_questionme_says_about_a_read_is_in_the_question_language() -> None:
    with Store.open() as store:
        target = resolve_target(store, "file:/tmp/fake-project")
    sc = SourceCheck(ToolBox([mingstreet()]), [mingstreet()], language="zh-CN")
    asyncio.run(sc.before(target))
    (q,) = _texts_for(sc, target, "zh-CN")
    assert (
        q.checked[0].what == "读取 file:/tmp/fake-project：它不在设置允许 QuestionMe 读取的范围内"  # noqa: RUF001
    )


def test_the_sources_block_reads_as_one_language() -> None:
    from questionme.interfaces.web import _sources_block

    error = SignInNeededError("MCP server fakestreet needs you to sign in again")
    with Store.open() as store:
        ready_store(store)
        done = run_review(store, ScriptedProvider(tracker_handlers()), broken(error))
    with use_language("zh-CN"):
        html = _sources_block(done.source_problems)
    assert "MCP 服务器 fakestreet（登录已过期）。未检查：" in html  # noqa: RUF001
    assert ". " not in html.split("<li>")[1].split("<a")[0]


# --------------------------------------------------------------------------------------
# Audit round 3: one question per source problem across targets, notes that point right
# --------------------------------------------------------------------------------------


def test_a_sign_in_that_expired_is_asked_once_for_every_target_that_needs_it() -> None:
    error = SignInNeededError("MCP server fakestreet needs you to sign in again")
    with Store.open() as store:
        ready_store(store)
        first = run_review(store, ScriptedProvider(tracker_handlers()), broken(error))
        (qid,) = first.question_ids
        other = resolve_target(store, "mcp:fakestreet/other_engine", kind=TargetKind.ENGINE)
        review = create_review(store, other, requested_by=ME)
        cfg = tracker_config(ScriptedProvider(tracker_handlers()), connectors=[broken(error)])
        second = asyncio.run(ReviewLoop(store, build_engine(store, review, cfg)).run(review.id))
        assert second.question_ids == []  # not a second copy of the same question
        assert second.carried_question_ids == [qid]
        assert second.source_problems[0].question_id == qid
        assert "The first question says how to fix it" in (second.error or "")
        open_source = [q for q in store.questions.find() if is_source_question(q)]
        assert len(open_source) == 1


def test_a_problem_with_one_target_is_still_asked_per_target(tmp_path: Any) -> None:
    from questionme.connectors.files import FilesConnector

    files = FilesConnector([tmp_path])
    with Store.open() as store:
        for name in ("gone-a.py", "gone-b.py"):
            sc = _probe(f"file:{tmp_path}/{name}", files)
            assert not sc.found[0].wide
            target = resolve_target(store, f"file:{tmp_path}/{name}")
            review = create_review(store, target, requested_by=ME)
            out = record(store, review, target, sc.found)
            assert len(out.asked) == 1  # a missing file is that target's own problem
