"""Answers already paid for, kept while an exam runs, so a stopped run resumes.

``questionme exams run`` writes a model's answers to one exam here after every question.
When the run stops part-way (a spend cap, the network, the run quit or paused), the next
run of that exam on the same model picks up where it stopped: it regenerates the same
items from the same seed, re-grades the kept answers and asks only the rest. The file is
removed once the exam finishes, and ignored (and removed) when the exam has changed since,
because its answers were to different questions.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
from pathlib import Path

from pydantic import ConfigDict, Field

from questionme.schemas import ExamAnswer
from questionme.schemas.common import QMModel

__all__ = ["PartialRun", "clear_partial", "load_partial", "partial_path", "save_partial"]

PARTIAL_DIR = ("exams", "partial")


class PartialRun(QMModel):
    """One exam, part-taken by one configured model."""

    model_config = ConfigDict(frozen=True)

    pack_ref: str
    exam_version: str
    provider: str
    model: str
    """The model as configured (an alias or a name), which the answers came through."""
    seed: int
    items: int | None
    """``--items`` of the stopped run (``None`` for the exam's full length)."""
    versions: list[str] = Field(default_factory=list)
    """Exact model versions that answered; a resumed run must keep to one."""
    answers: list[ExamAnswer] = Field(default_factory=list)
    cost_record_ids: list[str] = Field(default_factory=list)


def partial_path(base: Path, pack_id: str, provider: str, model: str) -> Path:
    # A model name may hold characters a file name cannot; the hash keeps names apart.
    tag = hashlib.sha256(f"{provider}\0{model}".encode()).hexdigest()[:12]
    return base.joinpath(*PARTIAL_DIR, f"{pack_id}--{provider}--{tag}.json")


def load_partial(path: Path) -> PartialRun | None:
    """The kept answers, or ``None`` when there are none or the file cannot be read."""
    try:
        return PartialRun.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save_partial(path: Path, run: PartialRun) -> None:
    """Write ``run`` whole or not at all (a run killed mid-write keeps the previous file)."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(run.model_dump_json())
    os.replace(tmp, path)


def clear_partial(path: Path) -> None:
    with contextlib.suppress(FileNotFoundError):
        path.unlink()
