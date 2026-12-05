"""Round 3 of the audit of whether QuestionMe understands what it questions: fresh data, not
stale.

* A step was shown when each reading's data is from (``data_as_of``) but never how old
  that was: a model cannot tell the present date, so research saved nine days earlier read
  like today's. No prompt said that old data describes its own moment, not the present.
* A replayed review dated every read on the day the replay ran, so the age of a past read
  could not be worked out at all.
* A source's own warnings (Mingstreet's ``STALE_SOURCE: saved 220 hours ago``) could be
  folded into ``[1 items]`` when a wide record had to be folded to its top level.
"""

from __future__ import annotations

import asyncio
import json
from datetime import timedelta

from questionme.review import prompts
from questionme.review.steps import age_text, evidence_block
from questionme.review.tools import data_view
from questionme.schemas import Evidence, EvidenceStatus, SourceKind, SourceRef
from replay.test_pointintime import fetch, pit
from replay_fakes import MOMENT, call
from review.test_understanding_audit_r1 import TRADE

import factories


def test_an_age_reads_in_plain_units() -> None:
    assert age_text(timedelta(minutes=40)) == "40 min"
    assert age_text(timedelta(hours=5, minutes=59)) == "5 h"
    assert age_text(timedelta(hours=47)) == "47 h"
    assert age_text(timedelta(hours=220)) == "9 days 4 h"
    assert age_text(timedelta(days=3)) == "3 days"


def test_evidence_says_how_old_its_data_was_when_read() -> None:
    t = factories.target()
    saved = MOMENT - timedelta(hours=220)
    ev = Evidence(
        id=Evidence.make_id(),
        target_id=t.id,
        summary="Read fear and greed history.",
        status=EvidenceStatus.UNCHECKED,
        sources=[
            SourceRef(
                kind=SourceKind.MCP_TOOL,
                locator="mcp:fake/history",
                excerpt='{"score": 16}',
                as_of=saved,
                retrieved_at=MOMENT,
            )
        ],
    )
    text = evidence_block([ev])
    assert '"age_when_read": {"mcp:fake/history": "9 days 4 h"}' in text
    assert saved.isoformat() in text


def test_a_series_cited_as_of_the_read_is_aged_by_its_newest_row() -> None:
    """Keyless FRED, BLS and FINRA short interest serve today's values with no publish
    time, so they are cited as of the read: an age from that would always say 0 min, and a
    series that stopped updating would read as fresh. Its newest row dates it instead."""
    t = factories.target()
    ev = Evidence(
        id=Evidence.make_id(),
        target_id=t.id,
        summary="Read a fake series.",
        status=EvidenceStatus.UNCHECKED,
        sources=[
            SourceRef(
                kind=SourceKind.FREE_DATA,
                locator="fred:QMTEST",
                excerpt="2024-01-01=1.5",
                as_of=MOMENT,
                newest_observation=(MOMENT - timedelta(days=400)).date(),
                retrieved_at=MOMENT,
            )
        ],
    )
    text = evidence_block([ev])
    assert '"age_when_read"' not in text.replace('"newest_row_age_when_read"', "")
    assert '"newest_row": {"fred:QMTEST": "' in text
    assert '"newest_row_age_when_read": {"fred:QMTEST": "400 days' in text
    for system in (prompts.HYPOTHESIZE, prompts.EVALUATE, prompts.ASK):
        assert "newest_row" in system


def test_every_step_that_weighs_evidence_is_told_old_data_is_not_the_present() -> None:
    for system in (prompts.HYPOTHESIZE, prompts.INVESTIGATE, prompts.EVALUATE, prompts.ASK):
        assert "age_when_read" in system
        assert "not the present" in system
        assert "STALE_SOURCE" in system


def test_a_source_warning_is_never_folded_away() -> None:
    envelope = {
        "schema_version": "1.0",
        "as_of": "2026-11-15T04:00:00Z",
        "warnings": ["STALE_SOURCE: saved 220 hours ago."],
        "limitations": ["Saved site research, not live."],
        **{f"block_{i}": TRADE["results"] for i in range(12)},
    }
    view = data_view(envelope, 1500)
    shown = json.loads(view)
    assert shown["warnings"] == ["STALE_SOURCE: saved 220 hours ago."]
    assert shown["as_of"] == "2026-11-15T04:00:00Z"
    assert shown["limitations"] == ["Saved site research, not live."]


def test_a_replayed_read_is_dated_at_the_replay_moment() -> None:
    conn, _ = pit()
    older = fetch(conn, call("get_feature", feature_id="picks", dataset="runs", date="2026-01-14"))
    assert older.source.retrieved_at == MOMENT
    assert older.source.as_of is not None
    assert older.source.as_of < MOMENT
    item = asyncio.run(conn.fetch(call("get_glossary")))
    assert item.source.retrieved_at == MOMENT
