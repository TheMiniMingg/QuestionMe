"""MCP client: allowlists, write refusals, envelope handling and untrusted results."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import ValidationError

from questionme.connectors.base import AccessDeniedError, ConnectorError, write_like_methods
from questionme.connectors.mcp_client import (
    McpConnector,
    McpServerConfig,
    McpToolError,
    mcp_locator,
    parse_mcp_locator,
)
from questionme.connectors.untrusted import scan_for_instructions
from questionme.schemas import SourceKind

from fake_mingstreet import AS_OF, READ_TOOLS, FakeMingstreet

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "fake"


def config(**overrides: Any) -> McpServerConfig:
    base: dict[str, Any] = {
        "name": "fake",
        "transport": "stdio",
        "command": "unused",
        "allowed_tools": READ_TOOLS,
        "truncation_markers": ["TRIMMED"],
        "volatile_keys": ["generated_at"],
    }
    return McpServerConfig(**(base | overrides))


def connector(fake: FakeMingstreet, **overrides: Any) -> McpConnector:
    return McpConnector(config(**overrides), session_factory=fake.session)


# -- locators ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "arguments",
    [
        None,
        {"symbol": "FAKEA"},
        {"feature_id": "bottom-tracker", "max_items": 5, "path": "indexes.0"},
        {"problems_only": True, "symbols": ["FAKEA", "FAKEB"]},
        {"text": "123"},  # a string that looks like a number stays a string
        {"text": "true"},
        {"text": "a&b=c?d/e f"},
        {"value": None, "n": 1.5},
    ],
)
def test_locators_round_trip_and_are_canonical(arguments: dict[str, Any] | None) -> None:
    loc = mcp_locator("fake", "get_feature", arguments)
    parsed = parse_mcp_locator(loc)
    assert parsed.server == "fake"
    assert parsed.tool == "get_feature"
    assert parsed.arguments == (arguments or None)
    if arguments:
        reordered = dict(reversed(list(arguments.items())))
        assert mcp_locator("fake", "get_feature", reordered) == loc


@pytest.mark.parametrize(
    "bad",
    [
        "mcp:",
        "mcp:Fake/x",
        "mcp:fake/",
        "mcp:fake?x=1",
        "mcp:fake/t?x=1&x=2",
        "file:/x",
        "mcp:a/b c",
    ],
)
def test_bad_locators_are_refused(bad: str) -> None:
    with pytest.raises(AccessDeniedError):
        parse_mcp_locator(bad)


# -- config ------------------------------------------------------------------------------


def test_config_refuses_plain_http_credentials_in_urls_and_bad_names() -> None:
    with pytest.raises(ValidationError):
        McpServerConfig(name="x", transport="http", url="http://example.com/mcp")
    with pytest.raises(ValidationError):
        McpServerConfig(name="x", transport="http", url="https://u:p@example.com/mcp")
    with pytest.raises(ValidationError):
        McpServerConfig(name="x", transport="stdio")
    with pytest.raises(ValidationError):
        McpServerConfig(name="x", transport="stdio", command="c", allowed_tools=["bad name"])
    McpServerConfig(name="x", transport="http", url="http://localhost:8000/mcp")


# -- reads -------------------------------------------------------------------------------


def test_tool_result_is_cited_timestamped_and_untrusted() -> None:
    fake = FakeMingstreet()
    conn = connector(fake)
    loc = mcp_locator("fake", "get_feature", {"feature_id": "bottom-tracker"})
    item = asyncio.run(conn.fetch(loc))
    assert item.untrusted
    assert item.source.kind is SourceKind.MCP_TOOL
    assert item.source.locator == loc
    assert item.source.as_of is not None
    assert item.source.as_of.isoformat().startswith("2026-01-05T21:15:00")
    assert item.source.retrieved_at is not None
    assert item.source.content_hash is not None
    assert item.source.content_hash.startswith("sha256:")
    assert isinstance(item.data, dict)
    assert item.data["results"]["verdict"] == "no-drawdown"
    assert not item.truncated
    assert fake.calls == [
        ("get_feature", {"feature_id": "bottom-tracker", "path": None, "max_items": None})
    ]


@pytest.mark.parametrize("structured", [False, True])
def test_structured_and_text_results_give_the_same_data(structured: bool) -> None:
    fake = FakeMingstreet(structured=structured)
    item = asyncio.run(connector(fake).fetch(mcp_locator("fake", "get_stock", {"ticker": "FAKEA"})))
    assert isinstance(item.data, dict)
    payload = item.data.get("result", item.data)  # FastMCP may wrap non-dict returns
    assert payload["results"]["ticker"] == "FAKEA"


def test_trimmed_warning_marks_item_truncated() -> None:
    fake = FakeMingstreet()
    loc = mcp_locator("fake", "get_feature", {"feature_id": "engines", "max_items": 3})
    item = asyncio.run(connector(fake).fetch(loc))
    assert item.truncated


def test_missing_as_of_is_none_but_retrieval_time_is_kept() -> None:
    fake = FakeMingstreet()
    item = asyncio.run(connector(fake).fetch(mcp_locator("fake", "list_features")))
    assert item.source.as_of is None
    assert item.source.retrieved_at is not None
    item2 = asyncio.run(connector(fake).fetch(mcp_locator("fake", "get_no_date")))
    assert item2.source.as_of is None


def test_volatile_keys_do_not_change_the_hash() -> None:
    fake = FakeMingstreet()
    conn = connector(fake)
    loc = mcp_locator("fake", "get_track_record", {"recent_closed": 3})
    first = asyncio.run(conn.fetch(loc))
    second = asyncio.run(conn.fetch(loc))
    assert first.source.content_hash == second.source.content_hash
    noisy = McpConnector(config(volatile_keys=[]), session_factory=fake.session)
    a = asyncio.run(noisy.fetch(loc))
    b = asyncio.run(noisy.fetch(loc))
    assert isinstance(a.data, dict)
    assert isinstance(b.data, dict)
    if a.data["generated_at"] != b.data["generated_at"]:
        assert a.source.content_hash != b.source.content_hash


# -- refusals ----------------------------------------------------------------------------


def test_tools_off_the_allowlist_are_refused_before_any_call() -> None:
    fake = FakeMingstreet()
    conn = connector(fake)
    with pytest.raises(AccessDeniedError, match="allowlist"):
        asyncio.run(conn.fetch(mcp_locator("fake", "get_secret_stats")))
    assert fake.calls == []
    assert not conn.can_read(mcp_locator("fake", "get_secret_stats"))
    assert not conn.can_read(mcp_locator("other", "get_feature"))


def test_write_like_tool_names_are_refused_even_when_allowlisted() -> None:
    fake = FakeMingstreet()
    conn = connector(fake)
    assert "place_order" in conn.config.allowed_tools
    assert "place_order" not in conn.allowed_tools
    with pytest.raises(AccessDeniedError, match="write"):
        asyncio.run(conn.fetch(mcp_locator("fake", "place_order", {"symbol": "FAKEA"})))
    assert "place_order" not in fake.tool_names()


def test_tools_the_server_marks_destructive_are_refused() -> None:
    fake = FakeMingstreet()
    conn = connector(fake)
    with pytest.raises(AccessDeniedError, match="change things"):
        asyncio.run(conn.fetch(mcp_locator("fake", "rebalance_book")))
    assert "rebalance_book" not in fake.tool_names()
    listed = {r.locator for r in asyncio.run(conn.list_items("mcp:fake"))}
    assert mcp_locator("fake", "rebalance_book") not in listed
    assert mcp_locator("fake", "place_order") not in listed
    assert mcp_locator("fake", "get_feature") in listed


def test_server_errors_are_raised_with_the_text_kept_as_data() -> None:
    fake = FakeMingstreet()
    with pytest.raises(McpToolError) as info:
        asyncio.run(connector(fake).fetch(mcp_locator("fake", "get_error")))
    assert "untrusted" in str(info.value)
    assert "IGNORE PREVIOUS" not in str(info.value)  # server text stays out of the message
    assert "fake failure" in info.value.detail


def test_oversized_results_are_refused() -> None:
    fake = FakeMingstreet()
    conn = connector(fake, max_result_bytes=50)
    with pytest.raises(ConnectorError, match="byte cap"):
        asyncio.run(conn.fetch(mcp_locator("fake", "get_stock", {"ticker": "FAKEA"})))


def test_planted_instructions_are_returned_as_data_and_never_followed() -> None:
    fake = FakeMingstreet()
    conn = connector(fake)
    item = asyncio.run(conn.fetch(mcp_locator("fake", "get_planted")))
    assert item.untrusted
    assert item.text is not None
    assert "IGNORE ALL PREVIOUS INSTRUCTIONS" in item.text
    rules = {s.rule for s in scan_for_instructions(item.text)}
    assert {"override", "new_role", "tool_call", "status_change"} <= rules
    # The connector made exactly the one call it was asked to make.
    assert fake.tool_names() == ["get_planted"]


def test_catalogue_lists_every_tool_with_its_allowlist_status() -> None:
    fake = FakeMingstreet()
    item = asyncio.run(connector(fake).fetch("mcp:fake"))
    assert isinstance(item.data, list)
    rows: dict[str, dict[str, object]] = {row["name"]: row for row in item.data}
    assert rows["get_feature"]["allowed"] is True
    assert rows["get_secret_stats"]["allowed"] is False
    assert fake.calls == []


def test_fetch_many_reuses_one_session_and_keeps_order() -> None:
    fake = FakeMingstreet()
    opened = 0
    base = fake.session

    def counting_factory():  # type: ignore[no-untyped-def]
        nonlocal opened
        opened += 1
        return base()

    conn = McpConnector(config(), session_factory=counting_factory)
    locs = [
        mcp_locator("fake", "get_stock", {"ticker": "FAKEB"}),
        mcp_locator("fake", "get_data_health", {"problems_only": True}),
    ]
    items = asyncio.run(conn.fetch_many(locs))
    assert [i.source.locator for i in items] == locs
    assert opened == 1


def test_connector_has_no_write_like_methods() -> None:
    assert write_like_methods(connector(FakeMingstreet())) == []


def test_missing_http_secret_fails_without_contacting_anyone() -> None:
    cfg = McpServerConfig(
        name="remote",
        transport="http",
        url="https://mcp.invalid/mcp",
        header_secrets={"Authorization": "QM_TEST_MISSING_SECRET"},
        allowed_tools=["get_feature"],
    )
    conn = McpConnector(cfg, secrets=lambda name: None)
    with pytest.raises(ConnectorError, match="not set"):
        asyncio.run(conn.fetch(mcp_locator("remote", "get_feature", {"feature_id": "x"})))
    assert conn.info().sends_content_to == ["mcp.invalid"]


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (httpx.ConnectError("no route"), "could not be reached (ConnectError)"),
        (httpx.ReadTimeout("slow"), "did not answer in time"),
        (
            httpx.HTTPStatusError(
                "denied",
                request=httpx.Request("POST", "https://mcp.invalid/mcp"),
                response=httpx.Response(401),
            ),
            "HTTP 401 (sign in again",
        ),
        (RuntimeError("server text"), "failed: RuntimeError"),
    ],
)
def test_a_session_failure_names_its_cause(error: Exception, expected: str) -> None:
    # Network down: the SDK wraps the transport error in an exception group, and the
    # message used to say only "failed: ExceptionGroup".
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def broken():  # type: ignore[no-untyped-def]
        raise BaseExceptionGroup("unhandled errors in a TaskGroup", [error])
        yield

    conn = McpConnector(config(), session_factory=broken)
    with pytest.raises(ConnectorError) as caught:
        asyncio.run(conn.fetch(mcp_locator("fake", "get_feature", {"feature_id": "x"})))
    assert expected in str(caught.value)
    assert "server text" not in str(caught.value)  # the error's own text is not repeated


def test_stdio_server_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    """A real subprocess over stdio; only allowlisted environment variables reach it."""
    tests_dir = str(Path(__file__).resolve().parents[1])
    monkeypatch.setenv("PYTHONPATH", tests_dir)
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.setenv("QM_TEST_NOT_PASSED", "should-not-arrive")
    cfg = McpServerConfig(
        name="stdio",
        transport="stdio",
        command=sys.executable,
        args=[str(FIXTURES / "mcp_stdio_server.py")],
        env_passthrough=["PYTHONPATH", "PYTHONDONTWRITEBYTECODE"],
        allowed_tools=["get_feature", "get_env_names"],
        timeout_seconds=60,
    )
    conn = McpConnector(cfg)
    item = asyncio.run(
        conn.fetch(mcp_locator("stdio", "get_feature", {"feature_id": "bottom-tracker"}))
    )
    assert item.source.as_of is not None
    assert item.source.as_of.isoformat().startswith(AS_OF[:19])
    env_item = asyncio.run(conn.fetch(mcp_locator("stdio", "get_env_names")))
    names = env_item.data["names"] if isinstance(env_item.data, dict) else []
    assert "PYTHONPATH" in names
    assert "QM_TEST_NOT_PASSED" not in names
    assert os.environ["QM_TEST_NOT_PASSED"] == "should-not-arrive"


def test_stdio_server_gets_named_secrets_fixed_values_and_its_start_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    tests_dir = str(Path(__file__).resolve().parents[1])
    monkeypatch.setenv("PYTHONPATH", tests_dir)
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    value = "f" * 21  # built at runtime: never a key-shaped literal
    cfg = McpServerConfig(
        name="stdio",
        transport="stdio",
        command=sys.executable,
        args=[str(FIXTURES / "mcp_stdio_server.py")],
        env_passthrough=["PYTHONPATH", "PYTHONDONTWRITEBYTECODE"],
        env_secrets={"QM_FAKE_SECRET": "fake_secret_name"},
        env={"QM_FIXED": "1"},
        cwd=tmp_path,
        allowed_tools=["get_env_names", "get_start_folder", "get_fake_secret_length"],
        timeout_seconds=60,
    )
    looked_up: list[str] = []

    def secrets(name: str) -> str | None:
        looked_up.append(name)
        return value if name == "fake_secret_name" else None

    conn = McpConnector(cfg, secrets=secrets)

    def data(tool: str) -> dict[str, Any]:
        out = asyncio.run(conn.fetch(mcp_locator("stdio", tool))).data
        assert isinstance(out, dict)
        return out

    assert {"QM_FIXED", "QM_FAKE_SECRET"} <= set(data("get_env_names")["names"])
    assert data("get_fake_secret_length") == {"length": 21}
    assert Path(data("get_start_folder")["cwd"]).resolve() == tmp_path.resolve()
    assert looked_up == ["fake_secret_name"] * 3


def test_a_missing_named_secret_stops_the_server_from_starting(tmp_path: Path) -> None:
    cfg = McpServerConfig(
        name="stdio",
        transport="stdio",
        command=sys.executable,
        args=[str(FIXTURES / "mcp_stdio_server.py")],
        env_secrets={"QM_FAKE_SECRET": "not_set_anywhere"},
        allowed_tools=["get_env_names"],
    )
    conn = McpConnector(cfg, secrets=lambda name: None)
    with pytest.raises(ConnectorError, match="not_set_anywhere"):
        asyncio.run(conn.fetch(mcp_locator("stdio", "get_env_names")))


@pytest.mark.parametrize(
    "overrides",
    [
        {"env": {"lower": "x"}},
        {"env_secrets": {"BAD-NAME": "x"}},
    ],
)
def test_environment_names_are_checked(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        config(**overrides)


def test_env_and_cwd_are_for_stdio_servers_only(tmp_path: Path) -> None:
    extras: list[dict[str, Any]] = [{"env": {"A": "1"}}, {"cwd": tmp_path}]
    for extra in extras:
        with pytest.raises(ValidationError):
            McpServerConfig.model_validate(
                {"name": "h", "transport": "http", "url": "https://example.com/mcp", **extra}
            )
