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


def _price_history(bars: int = 25) -> dict[str, object]:
    start = date(2026, 10, 29)
    return {
        "schema_version": "1.0",
        "tool": "get_price_history",
        "as_of": "2026-12-03T21:11:40Z",
        "warnings": [],
        "limitations": ["Saved research from the last scheduled build, not a live feed."],
        "results": {
            "ticker": "FAKEA",
            "bars": [
                {"t": str(start + timedelta(days=i)), "o": 100 + i, "c": 100.5 + i, "v": 1000 + i}
                for i in range(bars)
            ],
        },
    }


def test_a_long_mcp_read_shows_its_latest_rows_not_only_its_envelope_and_oldest() -> None:
    """An MCP answer is pretty-printed JSON; its first 1,500 characters were the envelope
    and the oldest few rows, so the model never saw the latest bars."""
    import json

    from questionme.connectors._common import make_item
    from questionme.review.tools import evidence_excerpt
    from questionme.schemas import SourceKind

    data = _price_history(60)
    item = make_item(
        kind=SourceKind.MCP_TOOL,
        locator="mcp:fake/get_price_history?ticker=FAKEA",
        raw=json.dumps(data, indent=1),
        media_type="application/json",
        data=data,
    )
    assert len(item.text or "") > EXCERPT_CHARS
    excerpt = evidence_excerpt(item, item.text or "")
    assert excerpt is not None
    assert len(excerpt) <= EXCERPT_CHARS
    last = str(date(2026, 10, 29) + timedelta(days=59))
    assert last in excerpt  # the newest bar
    assert "2026-10-29" in excerpt  # and the oldest, with the count left out between
    assert "more ..." in excerpt
    assert '"as_of":"2026-12-03T21:11:40Z"' in excerpt


def test_a_short_read_is_shown_whole_and_a_diff_stays_text() -> None:
    import json

    from questionme.connectors._common import make_item
    from questionme.review.tools import evidence_excerpt
    from questionme.schemas import SourceKind

    data = _price_history(3)
    item = make_item(
        kind=SourceKind.MCP_TOOL,
        locator="mcp:fake/get_price_history?ticker=FAKEA",
        raw=json.dumps(data, indent=1),
        media_type="application/json",
        data=data,
    )
    assert json.loads(evidence_excerpt(item, item.text or "") or "") == data
    diff = "--- modified app.py\n+print('x')\n"
    pr = make_item(
        kind=SourceKind.GITHUB,
        locator="github:fake/repo#1",
        raw=diff,
        media_type="text/x-diff",
        data={"pull": {"title": "x"}},
    )
    assert evidence_excerpt(pr, pr.text or "") == diff


def test_a_key_left_in_a_file_never_reaches_the_model(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """Reviews sent fetched files as they were, keys included (the PR check already
    redacted its diffs)."""
    from questionme.connectors.files import FilesConnector, file_locator
    from questionme.review.tools import REDACTED

    fake_key = "sk-" + "FAKE0" * 6
    path = tmp_path / "settings.py"
    path.write_text(f'MODEL = "fake"\nAPI_KEY = "{fake_key}"\nRATE = 0.25\n')
    box = ToolBox([FilesConnector([tmp_path])])
    outcome = asyncio.run(box.fetch(file_locator(path)))
    assert outcome.ok
    assert outcome.item is not None
    assert fake_key not in (outcome.item.text or "")
    assert REDACTED in (outcome.item.text or "")
    assert "RATE = 0.25" in (outcome.item.text or "")
    assert all(fake_key not in t for t in box.untrusted_texts)
    ev = box.evidence_for(
        outcome, target_id="tgt_0123456789abcdef", purpose="settings", snapshot_id=None
    )
    (src,) = ev.sources
    assert fake_key not in (src.excerpt or "")
    assert fake_key not in evidence_block([ev])
    raw = asyncio.run(FilesConnector([tmp_path]).fetch(file_locator(path)))
    assert src.content_hash == raw.source.content_hash  # still cites the file as it is
