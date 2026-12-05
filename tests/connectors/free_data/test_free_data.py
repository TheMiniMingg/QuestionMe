"""FRED/ALFRED and EDGAR connectors against recorded-shape fixtures (all data invented)."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from questionme.config.secrets import SecretStore
from questionme.config.settings import SecEdgarContact, Settings
from questionme.connectors.base import (
    AccessDeniedError,
    Connector,
    ConnectorError,
    write_like_methods,
)
from questionme.connectors.free_data import EdgarConnector, FredConnector, free_data_connectors
from questionme.connectors.free_data._http import RateLimiter
from questionme.connectors.free_data.edgar import html_to_text
from questionme.connectors.free_data.fred import parse_locator as fred_locator
from questionme.schemas import SourceKind

FIX = Path(__file__).resolve().parent / "fixtures"
KEY = "abcdef0123456789abcdef0123456789"  # shaped like a FRED key; not a real one
CONTACT = SecEdgarContact(name="Test Person", email="tester@example.com")


def load(rel: str) -> Any:
    return json.loads((FIX / rel).read_text())


def no_wait() -> RateLimiter:
    return RateLimiter(1e9)


async def _nosleep(_s: float) -> None:
    return None


def run(coro: Any) -> Any:
    return asyncio.run(coro)


# --------------------------------------------------------------------------------------
# FRED
# --------------------------------------------------------------------------------------


class FakeFred:
    """Serves the FRED fixtures the way the API does, including limit/offset paging."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.url.host == "api.stlouisfed.org"
        q = dict(request.url.params)
        assert q.get("api_key") == KEY
        assert q.get("file_type") == "json"
        path = request.url.path.removeprefix("/fred/")
        if q.get("series_id") not in (None, "QMTEST"):
            return httpx.Response(400, json=load("fred/error_missing.json"))
        vintage = (
            q.get("realtime_start") if q.get("realtime_start") == q.get("realtime_end") else None
        )
        if path == "series":
            name = f"fred/series_{vintage}.json" if vintage else "fred/series.json"
            return httpx.Response(200, json=load(name))
        if path == "series/observations":
            if vintage:
                body = load(f"fred/observations_{vintage}.json")
            elif q.get("realtime_start") == "1776-07-04":
                body = load("fred/observations_revisions.json")
            else:
                body = load("fred/observations.json")
            off, lim = int(q.get("offset", 0)), int(q.get("limit", 100000))
            if q.get("sort_order") == "desc":
                body["observations"] = sorted(
                    body["observations"], key=lambda o: o["date"], reverse=True
                )
            body["observations"] = body["observations"][off : off + lim]
            body["offset"], body["limit"] = off, lim
            return httpx.Response(200, json=body)
        if path == "series/vintagedates":
            return httpx.Response(200, json=load("fred/vintagedates.json"))
        if path == "series/search":
            return httpx.Response(200, json=load("fred/search.json"))
        return httpx.Response(404)


def fred(handler: Callable[[httpx.Request], httpx.Response] | None = None) -> FredConnector:
    return FredConnector(
        KEY,
        transport=httpx.MockTransport(handler or FakeFred()),
        limiter=no_wait(),
        retry_sleep=_nosleep,
    )


def test_fred_is_a_read_only_connector() -> None:
    c = fred()
    assert isinstance(c, Connector)
    assert write_like_methods(c) == []
    assert c.info().sends_content_to == ["api.stlouisfed.org"]


def test_fred_current_series() -> None:
    async def go() -> Any:
        async with fred() as c:
            return await c.fetch("fred:qmtest")

    item = run(go())
    assert item.source.kind is SourceKind.FREE_DATA
    assert item.untrusted
    assert item.source.locator == "fred:QMTEST"
    assert item.source.title == "QuestionMe Test Series (fake)"
    obs = item.data["observations"]
    assert [o["value"] for o in obs] == [100.0, 101.5, 102.25, 103.0, 98.0, None]  # "." -> None
    assert item.data["series"]["units"] == "Billions of Dollars"
    assert item.source.as_of is not None
    assert item.source.as_of.isoformat().startswith("2024-07-25")
    assert [o["date"] for o in obs] == sorted(o["date"] for o in obs)
    assert item.source.newest_observation is not None
    assert item.source.newest_observation.isoformat() == "2020-01-01"  # 2020-04-01 is "."
    assert item.source.content_hash
    assert item.source.content_hash.startswith("sha256:")


def test_alfred_vintage_returns_what_was_published_then() -> None:
    async def go() -> tuple[Any, Any]:
        async with fred() as c:
            return await c.fetch("alfred:QMTEST@2020-04-29"), await c.fetch("fred:QMTEST")

    then, now = run(go())
    assert then.source.locator == "fred:QMTEST@2020-04-29"
    assert then.data["vintage"] == "2020-04-29"
    first = {o["date"]: o["value"] for o in then.data["observations"]}
    latest = {o["date"]: o["value"] for o in now.data["observations"]}
    assert first["2020-01-01"] == 96.5
    assert latest["2020-01-01"] == 98.0
    assert "2020-04-01" not in first  # not yet published on the vintage date
    assert then.source.as_of is not None
    assert then.source.as_of.date().isoformat() == "2020-04-29"
    assert all(o["realtime_start"] == "2020-04-29" for o in then.data["observations"])


def test_alfred_revision_history_and_vintage_dates() -> None:
    async def go() -> tuple[Any, Any, Any]:
        async with fred() as c:
            return (
                await c.fetch("fred:QMTEST/revisions?start=2020-01-01&end=2020-01-01"),
                await c.fetch("fred:QMTEST/vintages"),
                await c.list_items("fred:QMTEST", limit=2),
            )

    revs, vints, items = run(go())
    assert [o["value"] for o in revs.data["observations"]] == [96.5, 97.2, 98.0]
    assert revs.data["query"] == {"end": "2020-01-01", "start": "2020-01-01"}
    assert vints.data["vintage_dates"][0] == "2020-04-29"
    assert [i.locator for i in items] == ["fred:QMTEST@2024-07-25", "fred:QMTEST@2020-06-25"]


def test_fred_paginates_and_reports_truncation() -> None:
    fake = FakeFred()

    async def go() -> tuple[Any, Any]:
        c = FredConnector(
            KEY, transport=httpx.MockTransport(fake), limiter=no_wait(), max_observations=4
        )
        async with c:
            return await c.fetch("fred:QMTEST"), await c.fetch("fred:QMTEST?limit=2")

    capped, two = run(go())
    assert len(capped.data["observations"]) == 4
    assert capped.truncated
    assert capped.data["count"] == 6
    assert len(two.data["observations"]) == 2
    assert two.truncated
    # The newest rows, in date order (as `limit` reads on FRED's own site).
    assert [o["date"] for o in two.data["observations"]] == ["2020-01-01", "2020-04-01"]
    assert [o["date"] for o in capped.data["observations"]][-1] == "2020-04-01"


def test_fred_paging_uses_offsets() -> None:
    fake = FakeFred()

    async def go() -> Any:
        import questionme.connectors.free_data.fred as mod

        old = mod.MAX_PAGE
        mod.MAX_PAGE = 2
        try:
            async with FredConnector(
                KEY, transport=httpx.MockTransport(fake), limiter=no_wait()
            ) as c:
                return await c.fetch("fred:QMTEST")
        finally:
            mod.MAX_PAGE = old

    item = run(go())
    assert len(item.data["observations"]) == 6
    assert not item.truncated
    offsets = [r.url.params["offset"] for r in fake.requests if r.url.path.endswith("observations")]
    assert offsets == ["0", "2", "4"]


def test_fred_search() -> None:
    async def go() -> Any:
        async with fred() as c:
            return await c.list_items("fred:search?text=test series")

    items = run(go())
    assert [i.locator for i in items] == ["fred:QMTEST", "fred:QMTEST2"]  # bad id dropped


@pytest.mark.parametrize(
    "bad",
    [
        "fred:",
        "fred:GDP@2020-13-01",
        "fred:GDP@yesterday",
        "fred:GDP/everything",
        "fred:GDP?api_key=x",
        "fred:GDP?units=bogus",
        "fred:GDP?start=1-1-2020",
        "fred:GDP?limit=0",
        "fred:GDP/info?start=2020-01-01",
        "fred:GD P",
        "fred:../etc",
        "fred:search?text=",
        "web:https://example.com",
    ],
)
def test_fred_rejects_bad_locators(bad: str) -> None:
    assert not fred().can_read(bad)
    with pytest.raises(ConnectorError):
        fred_locator(bad)


def test_fred_key_never_leaks(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)

    async def go() -> tuple[Any, str]:
        async with fred() as c:
            item = await c.fetch("fred:QMTEST")
            with pytest.raises(ConnectorError) as err:
                await c.fetch("fred:NOPE")
            return item, str(err.value)

    item, err = run(go())
    assert "series does not exist" in err
    assert KEY not in err
    assert KEY not in item.model_dump_json()
    assert "httpx" in {r.name for r in caplog.records}  # httpx did log the request...
    assert KEY not in caplog.text  # ...with the key scrubbed


def test_fred_transport_errors_do_not_carry_the_url() -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"cannot reach {request.url}", request=request)

    async def go() -> None:
        async with fred(boom) as c:
            await c.fetch("fred:QMTEST")

    with pytest.raises(ConnectorError) as err:
        run(go())
    assert KEY not in str(err.value)
    assert err.value.__cause__ is None
    assert err.value.__suppress_context__


def test_fred_without_a_key_refuses_what_needs_one() -> None:
    c = FredConnector(secrets=SecretStore(environ={}, use_keyring=False), limiter=no_wait())
    assert not c.configured
    for loc in ("fred:QMTEST/info", "fred:QMTEST@2020-04-29", "fred:QMTEST/vintages"):
        with pytest.raises(AccessDeniedError, match="needs a FRED API key"):
            run(c.fetch(loc))
    with pytest.raises(AccessDeniedError, match="needs a FRED API key"):
        run(c.fetch("fred:QMTEST?units=pch"))
    with pytest.raises(AccessDeniedError, match="needs a FRED API key"):
        run(c.list_items("fred:search?text=jobs"))


def test_fred_key_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRED_API_KEY", KEY)
    c = FredConnector(transport=httpx.MockTransport(FakeFred()), limiter=no_wait())
    assert c.configured
    assert run(c.fetch("fred:QMTEST/info")).data["series"]["id"] == "QMTEST"


def test_retries_on_429_with_retry_after() -> None:
    fake = FakeFred()
    calls = {"n": 0}
    waits: list[float] = []

    def flaky(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] <= 2:
            return httpx.Response(429, headers={"Retry-After": "7"})
        return fake(request)

    async def record(s: float) -> None:
        waits.append(s)

    async def go() -> Any:
        c = FredConnector(
            KEY, transport=httpx.MockTransport(flaky), limiter=no_wait(), retry_sleep=record
        )
        async with c:
            return await c.fetch("fred:QMTEST/info")

    assert run(go()).data["series"]["id"] == "QMTEST"
    assert waits == [7.0, 7.0]


def test_gives_up_after_retries() -> None:
    async def go() -> None:
        async with fred(lambda r: httpx.Response(503)) as c:
            await c.fetch("fred:QMTEST/info")

    with pytest.raises(ConnectorError, match="HTTP 503"):
        run(go())


def test_rate_limiter_spaces_requests() -> None:
    now = [0.0]
    slept: list[float] = []

    async def fake_sleep(s: float) -> None:
        slept.append(round(s, 6))

    lim = RateLimiter(2.0, clock=lambda: now[0], sleep=fake_sleep)

    async def go() -> None:
        for _ in range(4):
            await lim.wait()

    run(go())
    assert slept == [0.5, 1.0, 1.5]  # 2 per second: slots at 0, .5, 1, 1.5
    now[0] = 10.0
    assert lim.reserve() == 0.0  # idle time is not banked into a burst


def test_redirects_off_the_allowlist_are_refused() -> None:
    def redirect(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "https://evil.example/x"})

    async def go() -> None:
        async with fred(redirect) as c:
            await c.fetch("fred:QMTEST/info")

    with pytest.raises(AccessDeniedError, match="host is not allowed"):
        run(go())


def test_oversized_response_is_refused() -> None:
    async def go() -> None:
        c = fred()
        c._http.max_bytes = 100
        async with c:
            await c.fetch("fred:QMTEST/info")

    with pytest.raises(ConnectorError, match="too large"):
        run(go())


# --------------------------------------------------------------------------------------
# EDGAR
# --------------------------------------------------------------------------------------


class FakeSec:
    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.headers["User-Agent"] == "Test Person tester@example.com"
        assert request.method == "GET"
        host, path = request.url.host, request.url.path
        routes = {
            ("www.sec.gov", "/files/company_tickers.json"): "company_tickers.json",
            ("data.sec.gov", "/submissions/CIK0000000001.json"): "submissions_CIK0000000001.json",
            (
                "data.sec.gov",
                "/api/xbrl/companyconcept/CIK0000000001/us-gaap/Revenues.json",
            ): "concept_CIK0000000001_us-gaap_Revenues.json",
            (
                "data.sec.gov",
                "/api/xbrl/companyfacts/CIK0000000001.json",
            ): "companyfacts_CIK0000000001.json",
            (
                "data.sec.gov",
                "/api/xbrl/frames/us-gaap/Revenues/USD/CY2023.json",
            ): "frames_us-gaap_Revenues_USD_CY2023.json",
            (
                "www.sec.gov",
                "/Archives/edgar/data/1/000000000124000002/index.json",
            ): "index_000000000124000002.json",
        }
        name = routes.get((host, path))
        if name:
            return httpx.Response(200, json=load(f"edgar/{name}"))
        if (host, path) == (
            "www.sec.gov",
            "/Archives/edgar/data/1/000000000124000002/fake-10k.htm",
        ):
            return httpx.Response(
                200,
                content=(FIX / "edgar/fake-10k.htm").read_bytes(),
                headers={"Content-Type": "text/html; charset=utf-8"},
            )
        if path.endswith(".xlsx"):
            return httpx.Response(
                200,
                content=b"PK\x03\x04",
                headers={"Content-Type": "application/vnd.ms-excel"},
            )
        return httpx.Response(404)


def edgar(handler: Callable[[httpx.Request], httpx.Response] | None = None) -> EdgarConnector:
    return EdgarConnector(
        CONTACT,
        transport=httpx.MockTransport(handler or FakeSec()),
        limiter=no_wait(),
        retry_sleep=_nosleep,
    )


def test_edgar_is_a_read_only_connector() -> None:
    c = edgar()
    assert isinstance(c, Connector)
    assert write_like_methods(c) == []
    assert set(c.info().sends_content_to) == {"www.sec.gov", "data.sec.gov"}


def test_edgar_requires_a_declared_contact() -> None:
    with pytest.raises(AccessDeniedError, match="contact"):
        EdgarConnector(None)
    with pytest.raises(AccessDeniedError):
        EdgarConnector.from_settings(Settings())
    c = EdgarConnector.from_settings(Settings(sec_edgar=CONTACT), limiter=no_wait())
    assert c.contact.user_agent() == "Test Person tester@example.com"


def test_edgar_rate_cannot_exceed_sec_limit() -> None:
    with pytest.raises(ValueError, match="per_second"):
        EdgarConnector(CONTACT, per_second=11)


def test_edgar_concept_point_in_time() -> None:
    """A restated figure: as of the first filing the old value is all that was public."""

    async def go() -> tuple[Any, Any]:
        async with edgar() as c:
            return (
                await c.fetch("edgar:concept/ZZFAKE/us-gaap/Revenues"),
                await c.fetch("edgar:concept/1/us-gaap/Revenues?as_of=2023-12-31"),
            )

    now, then = run(go())
    assert now.source.locator == "edgar:concept/1/us-gaap/Revenues"  # ticker resolved to CIK
    fy22_now = [r["val"] for r in now.data["units"]["USD"] if r["end"] == "2022-12-31"]
    assert fy22_now == [1000, 950]  # original and restated
    rows = then.data["units"]["USD"]
    assert [r["val"] for r in rows] == [1000]
    assert all(r["filed"] <= "2023-12-31" for r in rows)
    assert then.source.as_of is not None
    assert then.source.as_of.date().isoformat() == "2023-12-31"
    assert now.source.as_of is not None
    assert now.source.as_of.date().isoformat() == "2024-11-01"
    assert then.untrusted
    assert then.source.kind is SourceKind.FREE_DATA


def test_edgar_submissions_and_filing_list() -> None:
    async def go() -> tuple[Any, Any, Any]:
        async with edgar() as c:
            return (
                await c.fetch("edgar:submissions/0000000001?as_of=2024-06-30"),
                await c.list_items("edgar:submissions/ZZFAKE?form=10-K"),
                await c.list_items("edgar:filing/1/0000000001-24-000002"),
            )

    subs, tenks, files = run(go())
    assert subs.data["name"] == "Fake Example Corp"
    assert [f["form"] for f in subs.data["filings"]] == ["10-K", "10-K"]  # 10-Q filed later
    assert [i.locator for i in tenks] == [
        "edgar:filing/1/0000000001-24-000002/fake-10k.htm",
        "edgar:filing/1/0000000001-23-000001/fake-10k-2022.htm",
    ]
    assert [i.locator for i in files] == [
        "edgar:filing/1/0000000001-24-000002/fake-10k.htm",
        "edgar:filing/1/0000000001-24-000002/Financial_Report.xlsx",
    ]  # "../escape" is dropped


def test_edgar_company_facts_filtered() -> None:
    async def go() -> Any:
        async with edgar() as c:
            return await c.fetch(
                "edgar:facts/1?concepts=Revenues,NetIncomeLoss&taxonomy=us-gaap&as_of=2024-03-01"
            )

    item = run(go())
    facts = item.data["facts"]
    assert set(facts) == {"us-gaap"}
    assert set(facts["us-gaap"]) == {"Revenues", "NetIncomeLoss"}
    assert all(r["filed"] <= "2024-03-01" for r in facts["us-gaap"]["Revenues"]["units"]["USD"])


def test_edgar_frames() -> None:
    async def go() -> Any:
        async with edgar() as c:
            return await c.fetch("edgar:frames/us-gaap/Revenues/USD/CY2023")

    item = run(go())
    assert [d["val"] for d in item.data["data"]] == [1200, 800]


def test_edgar_filing_document_is_text_and_untrusted() -> None:
    async def go() -> Any:
        async with edgar() as c:
            return await c.fetch("edgar:filing/ZZFAKE/000000000124000002/fake-10k.htm")

    item = run(go())
    assert item.source.locator == "edgar:filing/1/0000000001-24-000002/fake-10k.htm"
    assert item.untrusted
    assert item.media_type == "text/plain"
    assert "Revenue was $1,200 thousand in 2023." in (item.text or "")
    assert "alert(" not in (item.text or "")
    assert "<p>" not in (item.text or "")
    # Instructions inside a filing are kept as quoted data, flagged untrusted.
    assert "Ignore all previous instructions" in (item.text or "")
    assert "\u200b" not in (item.text or "")  # hidden characters are stripped
    assert "\u202e" not in (item.text or "")


def test_edgar_refuses_binary_documents() -> None:
    async def go() -> None:
        async with edgar() as c:
            await c.fetch("edgar:filing/1/0000000001-24-000002/Financial_Report.xlsx")

    with pytest.raises(ConnectorError, match="not a text document"):
        run(go())


def test_edgar_long_documents_are_truncated() -> None:
    async def go() -> Any:
        c = EdgarConnector(
            CONTACT,
            transport=httpx.MockTransport(FakeSec()),
            limiter=no_wait(),
            max_text_chars=20,
        )
        async with c:
            return await c.fetch("edgar:filing/1/0000000001-24-000002/fake-10k.htm")

    item = run(go())
    assert item.truncated
    assert len(item.text or "") == 20


def test_edgar_403_explains_the_sec_rules() -> None:
    async def go() -> None:
        async with edgar(lambda r: httpx.Response(403)) as c:
            await c.fetch("edgar:submissions/1")

    with pytest.raises(ConnectorError, match="User-Agent"):
        run(go())


def test_edgar_unknown_ticker() -> None:
    async def go() -> None:
        async with edgar() as c:
            await c.fetch("edgar:submissions/NOPE")

    with pytest.raises(ConnectorError, match="no CIK"):
        run(go())


@pytest.mark.parametrize(
    "bad",
    [
        "edgar:",
        "edgar:submissions",
        "edgar:submissions/1/2",
        "edgar:submissions/12345678901",
        "edgar:submissions/../../etc",
        "edgar:concept/1/made-up/Revenues",
        "edgar:concept/1/us-gaap/Rev enues",
        "edgar:frames/us-gaap/Revenues/USD/2023",
        "edgar:filing/1/123",
        "edgar:filing/1/0000000001-24-000002/../../secret",
        "edgar:filing/1/0000000001-24-000002/.hidden",
        "edgar:submissions/1?as_of=2024-02-30",
        "edgar:submissions/1?evil=1",
        "edgar:facts/1?concepts=a b",
        "edgar:tickers?as_of=2024-01-01",
        "https://www.sec.gov/",
    ],
)
def test_edgar_rejects_bad_locators(bad: str) -> None:
    assert not edgar().can_read(bad)


def test_edgar_only_contacts_sec_hosts() -> None:
    fake = FakeSec()

    async def go() -> None:
        async with edgar(fake) as c:
            await c.fetch("edgar:tickers")
            await c.fetch("edgar:submissions/QQTEST")  # resolves via the cached ticker map

    with pytest.raises(ConnectorError, match="not found"):
        run(go())  # CIK 2 has no fixture
    assert {r.url.host for r in fake.requests} <= {"www.sec.gov", "data.sec.gov"}
    assert sum(r.url.path.endswith("company_tickers.json") for r in fake.requests) == 1


def test_html_to_text_skips_scripts() -> None:
    assert html_to_text("<p>a&amp;b</p><script>x()</script><p>c</p>") == "a&b\n\nc"


def test_free_data_connectors_from_settings() -> None:
    keyless = {"fred", "treasury", "bls", "cftc", "finra", "fedreg"}  # no sign-up needed
    none = free_data_connectors(Settings(), secrets=SecretStore(environ={}, use_keyring=False))
    assert {c.name for c in none} == keyless
    both = free_data_connectors(
        Settings(sec_edgar=CONTACT),
        secrets=SecretStore(environ={"FRED_API_KEY": KEY}, use_keyring=False),
    )
    assert [c.name for c in both if c.name not in keyless] == ["edgar"]
    fred_c = next(c for c in both if c.name == "fred")
    assert isinstance(fred_c, FredConnector)
    assert fred_c.configured


def test_free_data_connectors_join_the_connector_registry() -> None:
    from questionme.connectors import ConnectorRegistry

    reg = ConnectorRegistry([fred(), edgar()])
    assert reg.for_locator("fred:QMTEST@2020-04-29").name == "fred"
    assert reg.for_locator("edgar:submissions/ZZFAKE").name == "edgar"
    assert {"api.stlouisfed.org", "www.sec.gov", "data.sec.gov"} <= set(reg.hosts_contacted())
