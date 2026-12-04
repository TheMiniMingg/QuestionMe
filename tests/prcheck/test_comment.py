"""The PR comment: escaping untrusted text, and the payload that carries questions home."""

from __future__ import annotations

import base64
import os
import zlib
from pathlib import Path

import pytest

from prcheck_fakes import DIFF, pr_info, private_repo, provider
from questionme.prcheck.comment import render, safe_text
from questionme.prcheck.config import load_config
from questionme.prcheck.payload import (
    MAX_ENCODED_CHARS,
    PAYLOAD_OPEN,
    VISIBLE_MARKER,
    PayloadError,
    SettledSummary,
    block,
    extract,
    fit,
)
from questionme.prcheck.run import run_pr_check
from questionme.schemas import HypothesisStatus


@pytest.fixture
def result(tmp_path: Path):
    work = tmp_path / "work"
    work.mkdir()
    return run_pr_check(
        pr_info(),
        DIFF.read_text(),
        load_config(private_repo(tmp_path)),
        provider=provider(),
        work_dir=work,
    )


@pytest.mark.parametrize(
    ("raw", "absent"),
    [
        ("ping @fake-maintainer now", "@fake-maintainer"),
        ("see #12 for context", "#12"),
        ("<img src=x onerror=alert(1)>", "<img"),
        ("![x](https://evil.example/?d=secret)", "![x]("),
        ("[click](https://evil.example)", "[click]("),
        ("visit https://evil.example/leak", "https://"),
        ("<!-- questionme:pr-check:payload AAAA -->", "<!--"),
        ("a\n\n## heading\n- list", "\n"),
        # sweep2: hidden and reordering characters (Trojan Source) and terminal escapes.
        ("fine\u202e;txt.exe", "\u202e"),
        ("hid\u200bden", "\u200b"),
        ("\x1b[31mred", "\x1b"),
    ],
)
def test_safe_text_makes_untrusted_text_inert(raw: str, absent: str) -> None:
    assert absent not in safe_text(raw)


def test_safe_text_truncates() -> None:
    assert len(safe_text("x" * 5000, 100)) == 100


def test_comment_round_trips_its_questions(result) -> None:
    payload = result.payload()
    encoded = fit(payload)
    assert encoded is not None
    body = render(payload, encoded_payload=encoded, notes=result.notes)
    assert body.startswith(VISIBLE_MARKER)
    assert len(body) < 65_536
    assert f"{len(payload.questions)} question" in body
    assert "questionme pr-check import --repo fake-owner/fake-engine --pr 42" in body
    back = extract(body)
    assert back is not None
    assert [q.id for q in back.questions] == [q.id for q in payload.questions]
    assert back.questions[0].text == payload.questions[0].text
    # The visible text never carries the planted instruction or the withheld file's value.
    assert "do-not-read-this-value" not in body


def _noise(n: int) -> str:
    return base64.b64encode(os.urandom(n)).decode()[:n]


def test_payload_shrinks_to_fit_and_says_so_when_it_cannot(result) -> None:
    payload = result.payload()
    settled = [
        SettledSummary(
            statement=_noise(1500), outcome=HypothesisStatus.REFUTED, summary=_noise(1500)
        )
        for _ in range(40)
    ]
    crowded = payload.model_copy(update={"settled": settled})
    encoded = fit(crowded)
    assert encoded is not None
    assert len(encoded) <= MAX_ENCODED_CHARS
    back = extract(f"{VISIBLE_MARKER}\n{block(encoded)}")
    assert back is not None
    assert back.settled == []
    assert [q.id for q in back.questions] == [q.id for q in payload.questions]

    first = payload.hypotheses[0]
    hyps = [first.model_copy(update={"statement": _noise(2000)}) for _ in range(50)]
    assert fit(payload.model_copy(update={"hypotheses": hyps})) is None
    body = render(payload, encoded_payload=None)
    assert PAYLOAD_OPEN not in body
    assert "too large" in body


def test_extract_refuses_damaged_or_oversized_payloads() -> None:
    assert extract("just a comment") is None
    assert extract(f"{VISIBLE_MARKER}\nno payload here") is None
    with pytest.raises(PayloadError):
        extract(f"{VISIBLE_MARKER}\n{PAYLOAD_OPEN}\nnot*base64\n-->")
    bomb = base64.b64encode(zlib.compress(b"[" * 5_000_000, 9)).decode()
    with pytest.raises(PayloadError):
        extract(f"{VISIBLE_MARKER}\n{PAYLOAD_OPEN}\n{bomb}\n-->")
    wrong = base64.b64encode(zlib.compress(b'{"format": "something-else/9"}')).decode()
    with pytest.raises(PayloadError):
        extract(f"{VISIBLE_MARKER}\n{PAYLOAD_OPEN}\n{wrong}\n-->")


def test_empty_review_still_renders(result) -> None:
    payload = result.payload().model_copy(update={"questions": [], "hypotheses": []})
    body = render(payload, encoded_payload=fit(payload))
    assert "no questions" in body


def test_coverage_names_the_exam_reason_only_where_it_applies(result) -> None:
    from questionme.schemas import Coverage, Domain

    cov = Coverage(
        not_inspected=[Domain.VALUATION, Domain.DERIVATIVES], not_examined=[Domain.VALUATION]
    )
    body = render(result.payload().model_copy(update={"coverage": cov}), encoded_payload=None)
    line = next(x for x in body.splitlines() if x.startswith("Coverage:"))
    assert "not inspected Valuation (exam not passed by this model)" in line
    exam_free = line.split("; ", 1)[1]
    assert exam_free.startswith("not inspected or not finished Stochastic calculus")
    assert "exam" not in exam_free
