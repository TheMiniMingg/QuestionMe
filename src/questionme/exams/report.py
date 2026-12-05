"""A readable report of exam runs: what each question asked, the key, how close an answer
had to be, what the model answered, and why it was graded right or wrong.

Nothing here is stored twice: a run keeps its seed and the model's answers, and the items
are rebuilt from the seed with the same code (``questionme exams verify`` does the same),
so the report shows exactly the questions the model saw. A run on an earlier version of an
exam cannot be rebuilt and is listed without its questions.

The report is English, like the exam questions themselves.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from questionme.schemas import ExamResult

__all__ = ["field_verdicts", "render_index", "render_run", "write_report"]


def _cut_off(stop_reason: str | None) -> bool:
    from questionme.models.base import TRUNCATED

    return stop_reason in TRUNCATED


def _declined(stop_reason: str | None) -> bool:
    from questionme.models.base import DECLINED

    return stop_reason in DECLINED


@dataclass(frozen=True)
class FieldVerdict:
    name: str
    kind: str
    expected: Any
    band: str
    got: Any
    ok: bool


def _band(spec: Mapping[str, Any]) -> str:
    if spec.get("kind") != "number":
        return "exact" if spec.get("kind") != "pick" else "exact set"
    parts = []
    rel, ab = float(spec.get("rel_tol") or 0), float(spec.get("abs_tol") or 0)
    if rel:
        parts.append(f"±{rel * 100:g}%")
    if ab:
        parts.append(f"±{ab:g}")
    return " or ".join(parts) + (" (wider)" if len(parts) > 1 else "")


def field_verdicts(expected: Mapping[str, Any], answer: object) -> list[FieldVerdict]:
    """Each answer key: the key, the band it was graded with, what came back, and whether it
    was right (the grader's own rule, :func:`questionme.exams.framework.grade_answer`)."""
    from questionme.exams.framework import _field_ok

    got_all = answer if isinstance(answer, Mapping) else {}
    out = []
    for name, spec in expected.items():
        got = got_all.get(name)
        out.append(
            FieldVerdict(
                name=name,
                kind=str(spec.get("kind")),
                expected=spec.get("value"),
                band=_band(spec),
                got=got,
                ok=isinstance(answer, Mapping) and _field_ok(spec, got),
            )
        )
    return out


def _fmt(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:.6g}"
    if v is None:
        return "(none)"
    return json.dumps(v, ensure_ascii=False)


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _status(run: ExamResult) -> str:
    if not run.full_length:
        return "try-out (too short to count)"
    return "passed" if run.passed else "not passed"


def _title(run: ExamResult, pack: Any) -> str:
    return f"{pack.name} (`{pack.id}`)" if pack is not None else run.domain.value


_HOW = (
    "Every question below was rebuilt from the run's seed with the code that graded it. A "
    "number is right when it is within the band shown (the question told the model that "
    "band); a choice or yes/no must match; a list must hold exactly the right options. A "
    "question is right only when every key is."
)


def render_run(run: ExamResult, exam: Any, pack: Any) -> str:
    """Markdown for one run: its score by question type, then every question with the key,
    the band, the model's answer and the verdict on each key."""
    from questionme.exams.standing import exam_version

    lines = [
        f"# {_title(run, pack)}: {run.items_correct} of {run.items_total} right, {_status(run)}",
        "",
        f"Pass mark {run.pass_threshold:.0%} of {run.items_required or run.items_total} "
        f"questions. Model `{run.model}` ({run.provider}), seed {run.seed}, taken "
        f"{run.created_at:%Y-%m-%d %H:%M} UTC, exam version `{run.exam_version}`, run "
        f"`{run.id}`.",
        "",
        _HOW,
        "",
    ]
    if exam is None or run.exam_version is None or exam_version(exam) != run.exam_version:
        lines.append(
            "This run was taken on an earlier version of the exam, so its questions cannot be "
            "rebuilt here; it no longer counts."
        )
        return "\n".join(lines) + "\n"
    if not run.answers:
        lines.append("No answers were recorded for this run (QuestionMe 0.2.0 or earlier).")
        return "\n".join(lines) + "\n"
    if run.held_out:
        lines.append("This run used private held-out items, which are not shown.")
        return "\n".join(lines) + "\n"
    items = exam.generate(run.seed, run.items_total)
    families = {f.id: f for f in exam.pack.exam_spec.families}
    asked: Counter[str] = Counter()
    right: Counter[str] = Counter()
    cut = unreadable = 0
    for item, ans in zip(items, run.answers, strict=False):
        if item.id != ans.item_id:
            continue  # shown below as a mismatch, never counted for the wrong type
        asked[item.family] += 1
        right[item.family] += ans.correct
        cut += _cut_off(ans.stop_reason)
        unreadable += ans.answer is None
    lines += [
        "| Question type | What it tests | Right |",
        "|---|---|---|",
        *[
            f"| `{fid}` | {_cell(getattr(families.get(fid), 'judgement', '') or '')} | "
            f"{right[fid]} of {n} |"
            for fid, n in sorted(asked.items())
        ],
        "",
    ]
    if cut or unreadable:
        lines += [
            f"{unreadable} answer(s) could not be read and {cut} reply(ies) were cut off at the "
            "output limit; both count as wrong.",
            "",
        ]
    for n, (item, ans) in enumerate(zip(items, run.answers, strict=False), start=1):
        if item.id != ans.item_id:
            lines += [f"## Question {n}: the recorded answer is for another item", ""]
            continue
        lines += [f"## Question {n} (`{item.family}`): {'right' if ans.correct else 'wrong'}", ""]
        judgement = getattr(families.get(item.family), "judgement", "")
        if judgement:
            lines += [f"Tests: {judgement}", ""]
        lines += ["<details><summary>The question as asked</summary>", "", "```text"]
        lines += [item.prompt.replace("```", "'''"), "```", "", "</details>", ""]
        lines += [
            "| Answer key | Expected | Graded within | Model answered | |",
            "|---|---|---|---|---|",
        ]
        for v in field_verdicts(item.expected, ans.answer):
            lines.append(
                f"| `{v.name}` | {_cell(_fmt(v.expected))} | {v.band} | "
                f"{_cell(_fmt(v.got))} | {'right' if v.ok else 'wrong'} |"
            )
        lines.append("")
        if ans.answer is None:
            start = (ans.text or "").strip()[:300]
            lines += [f"No answer could be read from the reply. It began: `{_cell(start)}`", ""]
        if _cut_off(ans.stop_reason):
            lines += [f"The reply was cut off at the output limit (`{ans.stop_reason}`).", ""]
        elif _declined(ans.stop_reason):
            lines += [f"The model declined to answer (`{ans.stop_reason}`).", ""]
    return "\n".join(lines).rstrip() + "\n"


def render_index(
    runs: Sequence[ExamResult], packs: Iterable[Any], links: Sequence[str], *, title: str
) -> str:
    """The summary page: one row per run, linking to its page."""
    by_domain = {p.domain: p for p in packs}
    lines = [
        f"# {title}",
        "",
        _HOW,
        "",
        "| Topic | Right | Pass mark | Result | Taken |",
        "|---|---|---|---|---|",
    ]
    for run, link in zip(runs, links, strict=True):
        pack = by_domain.get(run.domain)
        name = _cell(pack.name if pack else run.domain.value)
        lines.append(
            f"| [{name}]({link}) | {run.items_correct}/{run.items_total} | "
            f"{run.pass_threshold:.0%} | {_status(run)} | {run.created_at:%Y-%m-%d} |"
        )
    return "\n".join(lines) + "\n"


def write_report(
    folder: Path,
    runs: Sequence[ExamResult],
    exams: Mapping[Any, Any],
    packs: Iterable[Any],
    *,
    title: str,
) -> Path:
    """Write ``index.md`` and one page per run into ``folder``; returns the index's path.
    ``exams`` maps a domain to its current :class:`~questionme.exams.framework.PackExam`."""
    packs = list(packs)
    by_domain = {p.domain: p for p in packs}
    folder.mkdir(parents=True, exist_ok=True)
    links: list[str] = []
    used: Counter[str] = Counter()
    for run in runs:
        pack = by_domain.get(run.domain)
        stem = pack.id if pack is not None else run.domain.value
        used[stem] += 1
        name = f"{stem}.md" if used[stem] == 1 else f"{stem}-{used[stem]}.md"
        (folder / name).write_text(render_run(run, exams.get(run.domain), pack), encoding="utf-8")
        links.append(name)
    index = folder / "index.md"
    index.write_text(render_index(runs, packs, links, title=title), encoding="utf-8")
    return index
