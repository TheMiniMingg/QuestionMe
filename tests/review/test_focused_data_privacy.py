"""Regressions from the focused audit of connectors, data and privacy (2026-12-04).

What the model is shown of fetched data: the latest values a free-data source puts in its
own excerpt, and how old each source says its data is.
"""

from __future__ import annotations

import asyncio
from datetime import date, timedelta

import httpx

from questionme.connectors.free_data.fred import FredConnector
from questionme.review.steps import evidence_block
from questionme.review.tools import EXCERPT_CHARS, ToolBox


def _fred_csv(days: int = 400) -> bytes:
    start = date(2025, 1, 1)
    rows = ["observation_date,DGS10"]
    rows += [f"{start + timedelta(days=i)},{4 + i / 1000:.3f}" for i in range(days)]
    return ("\n".join(rows) + "\n").encode()


def _keyless_fred() -> FredConnector:
    def answer(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "fred.stlouisfed.org"
        return httpx.Response(200, content=_fred_csv(), headers={"content-type": "text/csv"})

    return FredConnector(api_key="", transport=httpx.MockTransport(answer))


def test_a_long_series_shows_its_latest_values_not_only_its_oldest() -> None:
    box = ToolBox([_keyless_fred()])
    outcome = asyncio.run(box.fetch("fred:DGS10"))
    assert outcome.ok
    assert outcome.item is not None
    latest = str(date(2025, 1, 1) + timedelta(days=399))
    assert latest in (outcome.item.source.excerpt or "")  # the connector's own excerpt
    ev = box.evidence_for(
        outcome, target_id="tgt_0123456789abcdef", purpose="current 10-year yield", snapshot_id=None
    )
    (src,) = ev.sources
    assert src.excerpt is not None
    assert len(src.excerpt) <= EXCERPT_CHARS
    assert latest in src.excerpt  # the review used to keep only the oldest rows
    assert "2025-01-01" in src.excerpt  # and still the start of the content
    shown = evidence_block([ev])
    assert latest in shown
    assert '"data_as_of"' in shown
    assert "fred:DGS10" in shown


def test_content_that_starts_with_its_excerpt_is_not_repeated() -> None:
    from questionme.connectors._common import make_item
    from questionme.review.tools import evidence_excerpt
    from questionme.schemas import SourceKind

    text = "line one\n" + "x" * 3000
    item = make_item(kind=SourceKind.FILE, locator="file:/x", raw=text)
    assert evidence_excerpt(item, item.text or "") == (item.text or "")[:EXCERPT_CHARS]
