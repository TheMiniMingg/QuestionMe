"""Read-only, in code: refused tools, methods, hosts and paths; the API readers on fakes."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any

import httpx
import pytest
from mcp import ClientSession
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session

from broker_fakes import FIXTURES, et
from questionme.brokers.adapters import build_adapter
from questionme.brokers.adapters.alpaca import AdapterError, AlpacaAdapter
from questionme.brokers.adapters.ibkr_flex import IbkrFlexAdapter
from questionme.brokers.adapters.webull_mcp import (
    NO_ORDER_LIMITS,
    WebullMcpAdapter,
    server_config,
    signin_command,
    token_dir,
)
from questionme.brokers.importers.base import ImportOptions
from questionme.brokers.readonly import (
    WEBULL_READ_TOOLS,
    ReadOnlyHttp,
    ReadOnlyViolation,
    check_webull_tool,
    tool_is_write_like,
)
from questionme.brokers.schema import Effect
from questionme.brokers.settings import TradeSourceConfig
from questionme.connectors.mcp_client import McpConnector
from questionme.schemas import utcnow

SINCE, UNTIL = et(1, 0, 0), et(4, 0, 0)

# -- tool names -------------------------------------------------------------------------

WEBULL_WRITE_TOOLS = [
    "place_stock_order",
    "place_option_order",
    "place_option_strategy_order",
    "cancel_order",
    "replace_stock_order",
    "replace_option_order",
    "preview_stock_order",
    "place_algo_order",
    "place_combo_order",
]


@pytest.mark.parametrize("tool", sorted(WEBULL_READ_TOOLS))
def test_the_webull_read_tools_are_reads(tool: str) -> None:
    assert not tool_is_write_like(tool)
    check_webull_tool(tool)


@pytest.mark.parametrize(
    "tool", [*WEBULL_WRITE_TOOLS, "get_order_and_place", "getAndCancelOrder", "set_alert", ""]
)
def test_order_tools_are_refused(tool: str) -> None:
    with pytest.raises(ReadOnlyViolation):
        check_webull_tool(tool)


@pytest.mark.parametrize("tool", WEBULL_WRITE_TOOLS)
def test_order_tools_read_as_writes_even_outside_the_allowlist(tool: str) -> None:
    assert tool_is_write_like(tool)


# -- HTTP -------------------------------------------------------------------------------


def _http(handler: Any, paths: tuple[str, ...] = (r"/v2/account/activities",)) -> ReadOnlyHttp:
    return ReadOnlyHttp(
        "https://api.fake-broker.test", paths, transport=httpx.MockTransport(handler)
    )


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE", "post"])
def test_only_get_is_ever_sent(method: str) -> None:
    sent: list[httpx.Request] = []
    with (
        _http(lambda r: sent.append(r) or httpx.Response(200)) as http,
        pytest.raises(ReadOnlyViolation),
    ):
        http.request(method, "/v2/account/activities")
    assert sent == []


@pytest.mark.parametrize(
    "url",
    [
        "/v2/orders",
        "/v2/account/activities/../../orders",
        "https://evil.test/v2/account/activities",
        "http://api.fake-broker.test/v2/account/activities",
    ],
)
def test_other_paths_hosts_and_plain_http_are_refused(url: str) -> None:
    sent: list[httpx.Request] = []
    with (
        _http(lambda r: sent.append(r) or httpx.Response(200)) as http,
        pytest.raises(ReadOnlyViolation),
    ):
        http.get(url)
    assert sent == []


def test_redirects_are_not_followed() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(302, headers={"Location": "https://api.fake-broker.test/v2/orders"})

    with _http(handler) as http:
        assert http.get("/v2/account/activities").status_code == 302
    assert len(calls) == 1


def test_a_plain_http_base_is_refused() -> None:
    with pytest.raises(ReadOnlyViolation):
        ReadOnlyHttp("http://api.fake-broker.test", ("/x",))


# -- Alpaca ------------------------------------------------------------------------------


def _alpaca_items() -> list[dict[str, Any]]:
    return json.loads((FIXTURES / "alpaca.json").read_text(encoding="utf-8"))


def test_alpaca_reads_activities_page_by_page(monkeypatch: pytest.MonkeyPatch) -> None:
    import questionme.brokers.adapters.alpaca as alpaca

    monkeypatch.setattr(alpaca, "PAGE_SIZE", 2)
    items = _alpaca_items()
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        token = request.url.params.get("page_token")
        page = items[:2] if token is None else items[2:]
        return httpx.Response(200, json=page)

    key = "k" * 20
    adapter = AlpacaAdapter(
        key_id=key,
        secret_key="s" * 40,
        paper=True,
        options=ImportOptions(),
        transport=httpx.MockTransport(handler),
    )
    result = asyncio.run(adapter.fetch(SINCE, UNTIL))
    assert len(result.fills) == 3
    assert {f.source.kind for f in result.fills} == {"api"}
    assert [r.method for r in requests] == ["GET", "GET"]
    assert {r.url.host for r in requests} == {"paper-api.alpaca.markets"}
    first = requests[0].url.params
    assert first["activity_types"] == "FILL,OPEXP,OPASN,OPEXC"
    assert first["direction"] == "asc"
    assert requests[1].url.params["page_token"] == str(items[1]["id"])
    assert requests[0].headers["APCA-API-KEY-ID"] == key


def test_alpaca_live_uses_the_live_host() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        return httpx.Response(200, json=[])

    adapter = AlpacaAdapter(
        key_id="k" * 20,
        secret_key="s" * 40,
        paper=False,
        options=ImportOptions(),
        transport=httpx.MockTransport(handler),
    )
    asyncio.run(adapter.fetch(SINCE, UNTIL))
    assert hosts == ["api.alpaca.markets"]


@pytest.mark.parametrize(
    ("status", "body", "message"),
    [(401, [], "refused the key"), (500, [], "HTTP 500"), (200, {"x": 1}, "not a list")],
)
def test_alpaca_errors_are_named(status: int, body: Any, message: str) -> None:
    adapter = AlpacaAdapter(
        key_id="k" * 20,
        secret_key="s" * 40,
        paper=True,
        options=ImportOptions(),
        transport=httpx.MockTransport(lambda r: httpx.Response(status, json=body)),
    )
    with pytest.raises(AdapterError, match=message):
        asyncio.run(adapter.fetch(SINCE, UNTIL))


# -- IBKR Flex ---------------------------------------------------------------------------

TOKEN = "9" * 24


def _flex(status: str, **fields: str) -> str:
    inner = "".join(f"<{k}>{v}</{k}>" for k, v in fields.items())
    body = f"<Status>{status}</Status>{inner}"
    return f'<FlexStatementResponse timestamp="x">{body}</FlexStatementResponse>'


def test_ibkr_flex_waits_for_the_statement_and_reads_it() -> None:
    statement = (FIXTURES / "ibkr_flex.xml").read_text(encoding="utf-8")
    get_url = "https://gdcdyn.interactivebrokers.com/AccountManagement/FlexWebService/GetStatement"
    answers = [
        _flex("Success", ReferenceCode="1234567890", Url=get_url),
        _flex("Warn", ErrorCode="1019", ErrorMessage="Statement generation in progress."),
        statement,
    ]
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, text=answers[len(seen) - 1])

    sleeps: list[float] = []
    adapter = IbkrFlexAdapter(
        token=TOKEN,
        query_id="123456",
        options=ImportOptions(),
        transport=httpx.MockTransport(handler),
        sleep=sleeps.append,
    )
    result = asyncio.run(adapter.fetch(SINCE, UNTIL))
    assert len(result.fills) == 2
    assert {f.source.name for f in result.fills} == {"ibkr_flex"}
    assert sleeps == [2.0]
    assert [r.url.path.rsplit("/", 1)[1] for r in seen] == [
        "SendRequest",
        "GetStatement",
        "GetStatement",
    ]
    assert seen[0].url.params["q"] == "123456"
    assert seen[1].url.params["q"] == "1234567890"
    assert all(r.method == "GET" and r.headers["User-Agent"] for r in seen)


def test_ibkr_flex_errors_and_logs_never_show_the_token(
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging

    answer = _flex("Fail", ErrorCode="1012", ErrorMessage=f"Token {TOKEN} has expired.")
    adapter = IbkrFlexAdapter(
        token=TOKEN,
        query_id="123456",
        options=ImportOptions(),
        transport=httpx.MockTransport(lambda r: httpx.Response(200, text=answer)),
    )
    caplog.set_level(logging.INFO)
    with pytest.raises(AdapterError) as info:
        asyncio.run(adapter.fetch(SINCE, UNTIL))
    assert "1012" in str(info.value)
    assert TOKEN not in str(info.value)
    requests = [r.getMessage() for r in caplog.records if r.name == "httpx"]
    assert requests, "httpx logs each request URL; the test must see that line"
    assert not [m for m in requests if TOKEN in m]


def test_ibkr_flex_refuses_a_statement_url_outside_ibkr() -> None:
    answers = [_flex("Success", ReferenceCode="1234567890", Url="https://evil.test/GetStatement")]
    adapter = IbkrFlexAdapter(
        token=TOKEN,
        query_id="123456",
        options=ImportOptions(),
        transport=httpx.MockTransport(lambda r: httpx.Response(200, text=answers[0])),
    )
    with pytest.raises(AdapterError, match=r"outside interactivebrokers\.com"):
        asyncio.run(adapter.fetch(SINCE, UNTIL))


# -- Webull MCP --------------------------------------------------------------------------


class FakeWebull:
    """Webull's MCP tools, answering in its text format; order tools are there too."""

    def __init__(self, history: str, *, pages: list[str] | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.server = FastMCP("fake-webull")
        accounts = (FIXTURES / "webull_mcp_accounts.txt").read_text(encoding="utf-8")
        #: Extra pages of the window holding 2026-12-01, each behind the cursor "pN".
        self.pages = list(pages or [])

        @self.server.tool(structured_output=False)
        def get_account_list() -> str:
            """Accounts."""
            self.calls.append(("get_account_list", {}))
            return accounts

        # The signature and checks of webull-openapi-mcp 1.2.9's get_order_history: UTC
        # times ending in Z and an opaque page cursor (no start, end or limit).
        @self.server.tool(structured_output=False)
        def get_order_history(
            account_id: str,
            start_time: str | None = None,
            end_time: str | None = None,
            pagination_key: str | None = None,
        ) -> str:
            """Order history."""
            self.calls.append(
                (
                    "get_order_history",
                    {
                        "account_id": account_id,
                        "start_time": start_time,
                        "end_time": end_time,
                        "pagination_key": pagination_key,
                    },
                )
            )
            for value in (start_time, end_time):
                if value is not None and ("T" not in value or not value.endswith("Z")):
                    return "Validation error: start_time must be an ISO 8601 UTC timestamp"
            if not (start_time or "") <= "2026-12-01T14:45:03Z" <= (end_time or "~"):
                return "⚠️ Disclaimer: for reference only.\n\nNo data available."
            if pagination_key is None:
                page = history
                nxt = "p1" if self.pages else None
            else:
                n = int(pagination_key[1:])
                page = self.pages[n - 1]
                nxt = f"p{n + 1}" if n < len(self.pages) else None
            return page + (f"\n\nNext pagination_key: {nxt}" if nxt else "")

        @self.server.tool(structured_output=False)
        def place_stock_order(symbol: str, quantity: int) -> str:
            """Places an order (must never be called)."""
            self.calls.append(("place_stock_order", {}))
            return "placed"

    @asynccontextmanager
    async def session(self) -> AsyncIterator[ClientSession]:
        async with create_connected_server_and_client_session(self.server) as session:
            yield session


def _webull(fake: FakeWebull, tmp_path) -> WebullMcpAdapter:  # type: ignore[no-untyped-def]
    cfg = server_config(
        key_secret="WB_KEY", secret_secret="WB_SECRET", region="us", token_dir=tmp_path
    )
    return WebullMcpAdapter(
        McpConnector(cfg, session_factory=fake.session), options=ImportOptions()
    )


def test_webull_reads_filled_orders_only_through_read_tools(tmp_path) -> None:  # type: ignore[no-untyped-def]
    fake = FakeWebull((FIXTURES / "webull_mcp_orders.txt").read_text(encoding="utf-8"))
    result = asyncio.run(_webull(fake, tmp_path).fetch(SINCE, UNTIL))
    assert {name for name, _ in fake.calls} == {"get_account_list", "get_order_history"}
    assert [f.describe() for f in result.fills] == [
        "bought 2 FAKE 2027-01-15 $35.00 put at $1.62",
        "bought 30 ZZTP shares at $11.98",
        "bought 1 FAKE 2027-01-15 $40.00 put",
        "sold 1 FAKE 2027-01-15 $35.00 put",
    ]
    assert result.ignored == 1  # the cancelled order
    assert result.fills[0].effect is Effect.OPEN
    assert result.fills[2].effect is Effect.OPEN  # the order's intent, for each of its legs
    assert result.fills[0].executed_at == et(1, 9, 45).replace(second=3)
    assert all("per-leg" in " ".join(f.warnings) or f.price is not None for f in result.fills)


def test_webull_asks_for_order_history_the_way_its_current_server_takes_it(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """The live trial (2026-12-08): QuestionMe sent start, end and limit, which Webull's
    server no longer takes. It now sends UTC start_time and end_time and follows the page
    cursor."""
    history = (FIXTURES / "webull_mcp_orders.txt").read_text(encoding="utf-8")
    page2 = history.replace("FAKEORD1", "FAKEORD9").replace("fakeclient1", "fakeclient9")
    fake = FakeWebull(history, pages=[page2])
    result = asyncio.run(_webull(fake, tmp_path).fetch(SINCE, UNTIL))
    asks = [args for name, args in fake.calls if name == "get_order_history"]
    assert asks[0]["start_time"] == "2026-12-01T05:00:00Z"  # midnight Eastern, in UTC
    assert asks[0]["end_time"] == "2026-12-04T05:00:00Z"
    assert all(set(a) == {"account_id", "start_time", "end_time", "pagination_key"} for a in asks)
    assert [a["pagination_key"] for a in asks] == [None, "p1"]  # followed the cursor once
    order_ids = {f.order_id for f in result.fills}
    assert {"FAKEORD1", "FAKEORD9"} <= order_ids


def test_webull_text_errors_are_reported_not_read_as_no_orders(tmp_path) -> None:  # type: ignore[no-untyped-def]
    fake = FakeWebull("Validation error: start_time must not be later than end_time")
    with pytest.raises(AdapterError, match="Validation error"):
        asyncio.run(_webull(fake, tmp_path).fetch(SINCE, UNTIL))


def test_webull_times_are_utc_with_a_z() -> None:
    from questionme.brokers.adapters.webull_mcp import next_page_key, utc_stamp

    assert utc_stamp(et(1, 9, 30)) == "2026-12-01T14:30:00Z"
    assert utc_stamp(datetime(2026, 12, 1, 9, 30)) == "2026-12-01T09:30:00Z"  # no zone: UTC
    assert next_page_key("x\n\nNext pagination_key: abc_123=") == "abc_123="
    assert next_page_key("No data available.") is None


def test_webull_adapter_refuses_a_config_that_allows_order_tools(tmp_path) -> None:  # type: ignore[no-untyped-def]
    cfg = server_config(
        key_secret="WB_KEY", secret_secret="WB_SECRET", region="us", token_dir=tmp_path
    )
    loose = cfg.model_copy(update={"allowed_tools": [*cfg.allowed_tools, "get_quotes"]})
    with pytest.raises(AdapterError):
        WebullMcpAdapter(McpConnector(loose), options=ImportOptions())


def test_webull_server_is_started_with_no_order_limits_and_keys_by_name(tmp_path) -> None:  # type: ignore[no-untyped-def]
    cfg = server_config(
        key_secret="WB_KEY", secret_secret="WB_SECRET", region="us", token_dir=tmp_path
    )
    assert set(cfg.allowed_tools) == WEBULL_READ_TOOLS
    assert cfg.env_secrets == {"WEBULL_APP_KEY": "WB_KEY", "WEBULL_APP_SECRET": "WB_SECRET"}
    assert NO_ORDER_LIMITS.items() <= cfg.env.items()
    assert cfg.env["WEBULL_MAX_ORDER_QUANTITY"] == "0"
    assert cfg.env["WEBULL_TOKEN_DIR"] == str(tmp_path)
    assert cfg.cwd == tmp_path  # no .env file from another folder is read
    assert cfg.args == ["webull-openapi-mcp@1.2.9", "serve"]  # a checked version, pinned


def test_webull_signin_runs_auth_with_the_same_limits(tmp_path) -> None:  # type: ignore[no-untyped-def]
    argv, env = signin_command(key="k" * 10, secret="s" * 10, region="us", token_dir=tmp_path)
    assert argv == ["uvx", "webull-openapi-mcp@1.2.9", "auth"]
    assert NO_ORDER_LIMITS.items() <= env.items()
    pinned, _ = signin_command(
        key="k",
        secret="s",
        region="us",
        token_dir=tmp_path,
        args=["--from", "webull-openapi-mcp==1.1.2", "webull-openapi-mcp", "serve"],
    )
    assert pinned[-1] == "auth"
    assert pinned[2] == "webull-openapi-mcp==1.1.2"


def test_token_folders_are_per_source_and_names_are_checked(tmp_path) -> None:  # type: ignore[no-untyped-def]
    folder = token_dir(tmp_path, "webull", create=True)
    assert folder == tmp_path / "webull-token" / "webull"
    assert folder.stat().st_mode & 0o777 == 0o700
    with pytest.raises(ValueError, match="not a source name"):
        token_dir(tmp_path, "../..")


# -- building adapters -------------------------------------------------------------------


def _source(kind: str, **kw: Any) -> TradeSourceConfig:
    return TradeSourceConfig(name="s1", kind=kind, consented_at=utcnow(), **kw)  # type: ignore[arg-type]


def test_a_missing_key_stops_before_anything_is_contacted(tmp_path) -> None:  # type: ignore[no-untyped-def]
    sent: list[httpx.Request] = []
    cfg = _source("alpaca_api", key_secret="A_KEY", secret_secret="A_SECRET")
    with pytest.raises(AdapterError, match="A_KEY"):
        build_adapter(
            cfg,
            secrets=lambda n: None,
            trades_folder=tmp_path,
            transport=httpx.MockTransport(lambda r: sent.append(r) or httpx.Response(200)),
        )
    assert sent == []


def test_file_sources_have_no_adapter(tmp_path) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(AdapterError):
        build_adapter(_source("file", path=tmp_path), secrets=lambda n: "x", trades_folder=tmp_path)


def test_since_until_bound_the_flex_fills() -> None:
    statement = (FIXTURES / "ibkr_flex.xml").read_text(encoding="utf-8")
    url = "https://gdcdyn.interactivebrokers.com/AccountManagement/FlexWebService/GetStatement"
    answers = iter([_flex("Success", ReferenceCode="1234567890", Url=url), statement])
    adapter = IbkrFlexAdapter(
        token=TOKEN,
        query_id="123456",
        options=ImportOptions(),
        transport=httpx.MockTransport(lambda r: httpx.Response(200, text=next(answers))),
    )
    result = asyncio.run(adapter.fetch(et(2, 0, 0), et(2, 0, 0) + timedelta(days=1)))
    assert [f.instrument.key for f in result.fills] == ["ZZTP"]
    assert isinstance(result.fills[0].executed_at, datetime)


def test_a_partly_filled_webull_order_read_again_is_replaced_not_added() -> None:
    from questionme.brokers.adapters.webull_mcp import WebullMcpAdapter, add_orders
    from questionme.brokers.importers.base import FillBuilder
    from questionme.brokers.store import TradeStore

    def read(filled: int) -> list:  # type: ignore[type-arg]
        order = {
            "order id": "FAKEORD9",
            "symbol": "ZZTP",
            "side": "BUY",
            "status": "FILLED" if filled == 100 else "PARTIALLY_FILLED",
            "filled quantity": str(filled),
            "filled price": "12.00",
            "filled time": "2026-12-01T09:45:03.000-05:00",
        }
        out = FillBuilder(
            WebullMcpAdapter.importer, name="webull", data=b"fake", options=ImportOptions()
        )
        add_orders(out, [order], ImportOptions(), "fake")
        return out.done().fills

    store = TradeStore.open()
    assert store.add("webull", read(40), importer="webull_mcp") == (1, 0)
    assert store.add("webull", read(100), importer="webull_mcp") == (1, 0)  # changed
    assert store.add("webull", read(100), importer="webull_mcp") == (0, 1)
    (fill,) = store.fills()
    assert fill.quantity == 100


def test_a_key_pasted_where_its_name_goes_is_refused() -> None:
    from pydantic import ValidationError

    pasted = "PK" + "Q" * 18  # shaped like an Alpaca key id, built at run time
    with pytest.raises(ValidationError, match="not the key itself"):
        _source("alpaca_api", key_secret=pasted, secret_secret="A_SECRET")
    assert _source("alpaca_api", key_secret="MY_ALPACA_KEY", secret_secret="A_SECRET")
