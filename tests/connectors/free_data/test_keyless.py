"""The keyless routes: FRED's public graph CSV and FINRA's public short-volume and
short-interest files. Every symbol and number is invented."""

from __future__ import annotations

import asyncio
from datetime import date
from typing import Any

import httpx
import pytest

from questionme.config.secrets import SecretStore
from questionme.connectors.base import AccessDeniedError, ConnectorError
from questionme.connectors.free_data import FinraConnector, FredConnector
from questionme.connectors.free_data._http import RateLimiter
from questionme.connectors.free_data.finra import parse_locator as finra_locator
from questionme.connectors.free_data.fred import parse_graph_csv


def no_secrets() -> SecretStore:
    return SecretStore(environ={}, use_keyring=False)


async def _nosleep(_s: float) -> None:
    return None


def run(coro: Any) -> Any:
    return asyncio.run(coro)


def kw(handler: Any) -> dict[str, Any]:
    return {
        "secrets": no_secrets(),
        "transport": httpx.MockTransport(handler),
        "limiter": RateLimiter(1e9),
        "retry_sleep": _nosleep,
    }


# --------------------------------------------------------------------------------------
# FRED graph CSV
# --------------------------------------------------------------------------------------

FRED_CSV = (
    "observation_date,QMTEST\n"
    "2020-01-01,100.5\n"
    "2020-04-01,.\n"
    "2020-07-01,\n"
    "2020-10-01,103.25\n"
    "2021-01-01,104\n"
)


class FakeGraph:
    def __init__(self, body: str = FRED_CSV, status: int = 200) -> None:
        self.body = body
        self.status = status
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.url.host == "fred.stlouisfed.org"
        assert request.url.path == "/graph/fredgraph.csv"
        assert "api_key" not in request.url.params
        if request.url.params.get("id") != "QMTEST":
            return httpx.Response(200, text="<!DOCTYPE html><html>Series not found</html>")
        return httpx.Response(self.status, text=self.body)


def test_fred_reads_current_values_without_a_key() -> None:
    fake = FakeGraph()

    async def go() -> Any:
        async with FredConnector(**kw(fake)) as c:
            return c.info(), await c.fetch("fred:qmtest?start=2020-04-01&limit=3")

    info, item = run(go())
    assert info.sends_content_to == ["fred.stlouisfed.org"]
    q = fake.requests[0].url.params
    assert (q["id"], q["cosd"]) == ("QMTEST", "2020-04-01")
    obs = item.data["observations"]
    # `limit` keeps the newest rows, as FRED's API reads it (fred:DGS10?limit=30 is the
    # last 30 days, not 1962).
    assert [o["date"] for o in obs] == ["2020-07-01", "2020-10-01", "2021-01-01"]
    assert [o["value"] for o in obs] == [None, 103.25, 104.0]
    assert item.data["count"] == 4
    assert item.truncated
    assert item.source.locator == "fred:QMTEST?limit=3&start=2020-04-01"
    assert item.source.as_of is not None
    # Cited as of the read (no publish time); the newest row shows how current it is.
    assert item.source.newest_observation == date(2021, 1, 1)
    assert item.source.untrusted


def test_fred_without_a_key_dates_the_newest_value_not_a_blank() -> None:
    fake = FakeGraph(FRED_CSV.replace("2021-01-01,104\n", "2021-01-01,.\n"))

    async def go() -> Any:
        async with FredConnector(**kw(fake)) as c:
            return await c.fetch("fred:QMTEST")

    item = run(go())
    assert item.source.newest_observation == date(2020, 10, 1)


def test_fred_graph_csv_accepts_the_older_date_header() -> None:
    rows = parse_graph_csv(b"DATE,QMTEST\n2019-01-01,1.5\n", "QMTEST", "fred:QMTEST")
    assert rows == [{"date": "2019-01-01", "value": 1.5}]


def test_fred_unknown_series_without_a_key_is_a_clear_error() -> None:
    async def go() -> None:
        async with FredConnector(**kw(FakeGraph())) as c:
            await c.fetch("fred:NOPE")

    with pytest.raises(ConnectorError, match="series not found"):
        run(go())


def test_fred_with_a_key_never_uses_the_csv() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        assert request.url.host != "fred.stlouisfed.org"
        return httpx.Response(500)

    c = FredConnector("k" * 32, transport=httpx.MockTransport(refuse), limiter=RateLimiter(1e9))
    c._http.retries = 0
    with pytest.raises(ConnectorError):
        run(c.fetch("fred:QMTEST"))


# --------------------------------------------------------------------------------------
# FINRA public files
# --------------------------------------------------------------------------------------

REGSHO = {
    "20240102": (
        "Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market\n"
        "20240102|DEMO|214302|2595|425742|B,Q,N\n"
        "20240102|ZZQM|1000|0|5000|Q\n"
        "2\n"
    ),
    "20240104": (
        "Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market\n20240104|DEMO|100|0|400|Q\n"
    ),
}
SHORT_INTEREST = (
    "accountingYearMonthNumber,symbolCode,issueName,currentShortPositionQuantity,"
    "previousShortPositionQuantity,averageDailyVolumeQuantity,daysToCoverQuantity,"
    "changePercent,settlementDate\n"
    "20240112,DEMO,Demo Corp,1500000,1400000,300000,5.0,7.14,2024-01-12\n"
    "20240112,ZZQM,ZZ Fake Inc,2000,2500,100,20.0,-20.0,2024-01-12\n"
)


class FakeCdn:
    def __init__(self) -> None:
        self.paths: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        assert request.url.host == "cdn.finra.org"
        assert "Authorization" not in request.headers
        assert request.method == "GET"
        path = request.url.path
        self.paths.append(path)
        if path.startswith("/equity/regsho/daily/CNMSshvol"):
            day = path.removeprefix("/equity/regsho/daily/CNMSshvol").removesuffix(".txt")
            if day in REGSHO:
                return httpx.Response(200, text=REGSHO[day])
            return httpx.Response(403, text="<Error>AccessDenied</Error>")
        if path == "/equity/otcmarket/biweekly/shrt20240112.csv":
            return httpx.Response(200, text=SHORT_INTEREST)
        return httpx.Response(404)


def test_finra_regsho_daily_file_without_a_credential() -> None:
    async def go() -> Any:
        async with FinraConnector(**kw(FakeCdn())) as f:
            return (
                f.info(),
                await f.fetch("finra:regsho/daily/2024-01-02"),
                await f.fetch("finra:regsho/daily/2024-01-02?symbol=demo"),
            )

    info, whole, one = run(go())
    assert info.sends_content_to == ["cdn.finra.org"]
    assert whole.data["count"] == 2  # the trailer line is skipped
    assert one.data["rows"] == [
        {
            "date": "2024-01-02",
            "symbol": "DEMO",
            "short_volume": 214302.0,
            "short_exempt_volume": 2595.0,
            "total_volume": 425742.0,
            "market": "B,Q,N",
        }
    ]
    assert one.source.locator == "finra:regsho/daily/2024-01-02?symbol=DEMO"
    assert one.source.as_of is not None
    assert one.source.as_of.date().isoformat() == "2024-01-02"


def test_finra_regsho_range_skips_weekends_and_missing_days() -> None:
    fake = FakeCdn()

    async def go() -> Any:
        async with FinraConnector(**kw(fake)) as f:
            return await f.fetch("finra:regsho/daily?symbol=DEMO&start=2024-01-01&end=2024-01-07")

    item = run(go())
    assert [r["date"] for r in item.data["rows"]] == ["2024-01-02", "2024-01-04"]
    assert len(fake.paths) == 5  # Monday to Friday only
    assert "2024-01-01" in item.data["note"]  # a weekday with no file is named
    assert item.source.as_of is not None
    assert item.source.as_of.date().isoformat() == "2024-01-04"
    assert item.source.newest_observation == date(2024, 1, 4)


def test_finra_regsho_range_limit_keeps_the_newest_days() -> None:
    async def go() -> Any:
        async with FinraConnector(**kw(FakeCdn())) as f:
            return await f.fetch(
                "finra:regsho/daily?symbol=DEMO&start=2024-01-01&end=2024-01-07&limit=1"
            )

    item = run(go())
    assert [r["date"] for r in item.data["rows"]] == ["2024-01-04"]
    assert item.truncated


def test_finra_regsho_missing_single_day_is_an_error() -> None:
    async def go() -> None:
        async with FinraConnector(**kw(FakeCdn())) as f:
            await f.fetch("finra:regsho/daily/2024-01-06")

    with pytest.raises(ConnectorError, match="no CNMS short-volume file"):
        run(go())


def test_finra_short_interest_file_columns_come_from_its_header() -> None:
    async def go() -> Any:
        async with FinraConnector(**kw(FakeCdn())) as f:
            return await f.fetch("finra:shortinterest/2024-01-12?symbol=DEMO")

    item = run(go())
    (row,) = item.data["rows"]
    assert row["symbolCode"] == "DEMO"
    assert row["currentShortPositionQuantity"] == 1500000.0
    assert row["changePercent"] == 7.14
    assert row["settlementDate"] == "2024-01-12"  # dates stay text
    assert row["accountingYearMonthNumber"] == "20240112"


def test_finra_short_interest_pipe_delimited() -> None:
    piped = SHORT_INTEREST.replace(",", "|").replace("|Demo Corp", "|Demo, Corp")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=piped)

    async def go() -> Any:
        async with FinraConnector(**kw(handler)) as f:
            return await f.fetch("finra:shortinterest/2024-01-12?symbol=ZZQM")

    (row,) = run(go()).data["rows"]
    assert row["currentShortPositionQuantity"] == 2000.0


def test_finra_api_datasets_still_need_a_credential() -> None:
    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover - never called
        raise AssertionError("no request without a credential")

    with pytest.raises(AccessDeniedError, match="regsho/daily"):
        run(FinraConnector(**kw(handler)).fetch("finra:otcMarket/weeklySummary?symbol=DEMO"))


@pytest.mark.parametrize(
    "bad",
    [
        "finra:regsho/daily",
        "finra:regsho/daily?symbol=DEMO&start=2024-01-01",
        "finra:regsho/daily?symbol=DEMO&start=2024-01-01&end=2024-06-01",
        "finra:regsho/daily?symbol=DEMO&start=2024-02-01&end=2024-01-01",
        "finra:regsho/daily/2024-13-01",
        "finra:regsho/daily/2024-01-02?market=XXXX",
        "finra:regsho/daily/2024-01-02?start=2024-01-01",
        "finra:regsho/daily/2024-01-02?symbol=DE MO",
        "finra:regsho/dailyx",
        "finra:shortinterest",
        "finra:shortinterest/2024-01-12?market=CNMS",
    ],
)
def test_finra_file_locators_are_strict(bad: str) -> None:
    with pytest.raises(ConnectorError):
        finra_locator(bad)


def test_finra_short_interest_tolerates_spaced_column_names() -> None:
    spaced = "Symbol Code|Issue Name|Current Short Position Quantity\nZZQM|ZZ Fake|2000\n"

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=spaced)

    async def go() -> Any:
        async with FinraConnector(**kw(handler)) as f:
            return await f.fetch("finra:shortinterest/2024-01-12?symbol=zzqm")

    (row,) = run(go()).data["rows"]
    assert row == {
        "Symbol Code": "ZZQM",
        "Issue Name": "ZZ Fake",
        "Current Short Position Quantity": 2000.0,
    }


def test_finra_short_interest_html_is_refused() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html><body>maintenance</body></html>")

    async def go() -> None:
        async with FinraConnector(**kw(handler)) as f:
            await f.fetch("finra:shortinterest/2024-01-12")

    with pytest.raises(ConnectorError, match="not a short-interest file"):
        run(go())


def test_fred_refusing_a_keyless_download_says_a_free_key_fixes_it() -> None:
    """Since about mid-2026 FRED answers some keyless CSV downloads with 403."""

    async def go() -> None:
        async with FredConnector(**kw(FakeGraph(status=403))) as c:
            await c.fetch("fred:QMTEST")

    with pytest.raises(ConnectorError, match=r"without a key \(HTTP 403\).*setup --more-keys"):
        run(go())


def test_fred_maintenance_page_with_200_is_not_read_as_data() -> None:
    page = "<!DOCTYPE html><html><title>Site Maintenance</title></html>"

    async def go() -> None:
        async with FredConnector(**kw(FakeGraph(body=page))) as c:
            await c.fetch("fred:QMTEST")

    with pytest.raises(ConnectorError, match=r"maintenance.*web page"):
        run(go())
