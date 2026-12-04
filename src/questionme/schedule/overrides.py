"""Ranking overrides that approved learning proposals apply.

The monthly learning report only proposes. Once the user approves a proposal and the exams
for its domains pass, it is written here (``learning/overrides.json`` in the data folder).
Two places read it:

* the attention budget of every review (``review.attention.select``): a disabled check's
  questions are held back, and weights reorder what is shown;
* scheduled deliveries (digest and notifications), the same way.

A critical, evidence-backed question is never held back or pushed down by an override.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Sequence
from pathlib import Path

from pydantic import Field, ValidationError

from questionme.config.paths import data_dir, ensure_outside_git
from questionme.i18n import N_
from questionme.schemas import QMModel, Question, Severity

OVERRIDES_PATH = Path("learning") / "overrides.json"

_SEVERITY_SCORE = {
    Severity.CRITICAL: 5.0,
    Severity.HIGH: 4.0,
    Severity.MEDIUM: 3.0,
    Severity.LOW: 2.0,
    Severity.INFO: 1.0,
}


class CheckOverride(QMModel):
    weight: float = Field(default=1.0, ge=0.1, le=3.0)
    disabled: bool = False
    proposal_id: str | None = None


class DomainOverride(QMModel):
    weight: float = Field(default=1.0, ge=0.1, le=3.0)
    proposal_id: str | None = None


class Overrides(QMModel):
    checks: dict[str, CheckOverride] = Field(default_factory=dict)
    domains: dict[str, DomainOverride] = Field(default_factory=dict)

    @property
    def empty(self) -> bool:
        return not self.checks and not self.domains

    def check(self, q: Question) -> CheckOverride | None:
        check_id = q.provenance.check_id
        return self.checks.get(check_id) if check_id else None

    def weight(self, q: Question) -> float:
        w = 1.0
        override = self.check(q)
        if override is not None:
            w *= override.weight
        for d in q.domains[:1]:
            dom = self.domains.get(d.value)
            if dom is not None:
                w *= dom.weight
        return w

    def disabled(self, q: Question) -> bool:
        override = self.check(q)
        return bool(override and override.disabled)


def overrides_path(base: Path | None = None) -> Path:
    return (base if base is not None else data_dir(create=False)) / OVERRIDES_PATH


def load_overrides(base: Path | None = None) -> Overrides:
    """The applied overrides, or none. A damaged file is ignored rather than breaking reviews."""
    try:
        raw = overrides_path(base).read_text(encoding="utf-8")
    except (FileNotFoundError, OSError):
        return Overrides()
    try:
        return Overrides.model_validate_json(raw)
    except ValidationError:
        return Overrides()


def save_overrides(overrides: Overrides, base: Path | None = None) -> Path:
    path = overrides_path(base)
    folder = ensure_outside_git(path.parent, N_("learning folder"))
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".overrides-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(json.loads(overrides.model_dump_json()), indent=2) + "\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return path


def _always(q: Question) -> bool:
    return q.severity is Severity.CRITICAL and bool(q.evidence_ids) and not q.is_hypothetical


def score(q: Question, overrides: Overrides) -> float:
    base = _SEVERITY_SCORE[q.severity] + (0.5 if q.evidence_ids and not q.is_hypothetical else 0)
    if _always(q):
        return 100.0 + base  # never pushed down
    return base * overrides.weight(q)


def apply(
    questions: Sequence[Question], overrides: Overrides | None
) -> tuple[list[Question], list[Question]]:
    """(kept in priority order, held back because their check is disabled)."""
    ov = overrides if overrides is not None else Overrides()
    kept = [q for q in questions if _always(q) or not ov.disabled(q)]
    held = [q for q in questions if q not in kept]
    if not ov.empty:
        order = {q.id: i for i, q in enumerate(questions)}
        kept.sort(key=lambda q: (-score(q, ov), order[q.id]))
    return kept, held
