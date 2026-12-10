"""What a review did, viewable (Roadmap v3 operator controls: "Transparency: every tool call,
source and reason for a question, viewable", on by default).

Every run writes its log to ``review-logs/<review id>.json`` in the data folder (see
:class:`~questionme.review.loop.LoopReport`); every model call is a cost record. This module
puts the two together for ``questionme reviews <id> --log``, ``get_review`` in Claude
(``include_log``) and the review page of ``questionme open``:

* every tool call: what it read (connector and locator) or computed (a tested calculation,
  or code the review wrote, computed ad hoc), whether it worked, and how long it took;
* which tested calculations were offered in place of code a plan wrote (tested first);
* every model call: the step, the model, tokens and cost;
* the understanding gate's state and reasons, and why each candidate question was kept,
  reworked or dropped, and which ones the attention budget held back;
* what could not be answered, written or presented, and model steps that failed.

Text from the target is untrusted: it is cut and cleaned here, never followed.
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, Any

from questionme.i18n import N_, labelled, list_sep, term, tr
from questionme.review.untrusted import clean

if TYPE_CHECKING:
    from questionme.store import Store

#: Characters of a locator or reason shown in the text view (the JSON keeps more).
SHOWN = 160
#: The run log's name for code the review wrote (its JSON keeps English names).
AD_HOC_SOURCE = "code computed ad hoc"
#: Source names as the text view shows them (logs saved before 0.4.2 said "model-written code").
_SOURCE_NAMES = {
    "calculations": N_("calculations"),
    AD_HOC_SOURCE: N_("code computed ad hoc"),
    "model-written code": N_("code computed ad hoc"),
}


def log_dir_for(store: Store) -> Path:
    """Where a store's reviews write their logs (the engine's default)."""
    return store.path.parent / "review-logs"


def _load_report(store: Store, review_id: str) -> dict[str, Any] | None:
    from questionme.review.loop import LoopReport, review_log_path

    path = review_log_path(log_dir_for(store), review_id)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        return LoopReport.model_validate_json(text).model_dump(mode="json")
    except ValueError:
        return None


def _call_row(call: dict[str, Any]) -> dict[str, Any]:
    what = call.get("function") or call.get("locator") or ""
    return {
        "at": call.get("started_at"),
        "kind": call.get("kind"),
        "connector": call.get("connector"),
        "what": clean(str(what), 1000),
        "ok": bool(call.get("ok")),
        "error": clean(str(call["error"]), 1000) if call.get("error") else None,
        "ms": call.get("duration_ms"),
        "code": clean(str(call["code"]), 4000) if call.get("code") else None,
        "reused": bool(call.get("reused")),
        "failed_before": bool(call.get("failed_before")),
        "asked_as": clean(str(call["asked_as"]), 1000) if call.get("asked_as") else None,
    }


def review_log(store: Store, review_id: str) -> dict[str, Any]:
    """Everything recorded about what review ``review_id`` did (plain data, English keys)."""
    report = _load_report(store, review_id)
    costs = store.cost_records.find(review_id=review_id, order_by="created_at")
    model_calls = [
        {
            "at": c.created_at.isoformat(),
            "step": c.purpose,
            "provider": c.provider,
            "model": c.model,
            "input_tokens": c.input_tokens,
            "output_tokens": c.output_tokens,
            "cost_usd": str(c.cost_usd),
            "estimate": c.cost_is_estimate,
        }
        for c in costs
    ]
    total = sum((c.cost_usd for c in costs), Decimal(0))
    out: dict[str, Any] = {
        "review_id": review_id,
        "log_found": report is not None,
        "model_calls": model_calls,
        "model_cost_usd": str(total),
    }
    if report is None:
        return out
    calls = [_call_row(c) for c in report.get("tool_calls") or []]
    sources = sorted(
        {c["connector"] for c in calls if c["connector"]}
        | {"calculations" for c in calls if c["kind"] == "calc"}
        | {AD_HOC_SOURCE for c in calls if c["kind"] == "code"}
    )
    out.update(
        {
            "gate": {"state": report.get("gate_state"), "reasons": report.get("gate_reasons")},
            "tool_calls": calls,
            "sources": sources,
            "screening": [
                {
                    "gate": s.get("gate"),
                    "action": s.get("action"),
                    "question": clean(str(s.get("question_text") or ""), 1000),
                    "reason": clean(str(s.get("reason") or ""), 2000),
                }
                for s in report.get("screening") or []
            ],
            "held_back": [clean(str(t), 1000) for t in report.get("held_question_texts") or []],
            "unanswerable": report.get("unanswerable") or {},
            "unwritten": report.get("unwritten") or {},
            "plain_written": report.get("plain_written") or {},
            "presentations_dropped": report.get("presentations_dropped") or {},
            "tested_first": report.get("tested_first") or {},
            "step_failures": report.get("step_failures") or [],
            "memory": report.get("memory"),
        }
    )
    return out


def _cut(text: str) -> str:
    return text if len(text) <= SHOWN else text[: SHOWN - 3] + "..."


def log_lines(log: dict[str, Any]) -> list[str]:
    """The log as text, one item per line (in the interface language)."""
    out: list[str] = []
    model_calls = log.get("model_calls") or []
    steps = Counter(c["step"] for c in model_calls)
    out.append(
        tr(
            "Model calls: {count}, ${cost}",
            count=len(model_calls),
            cost=log.get("model_cost_usd", "0"),
        )
        + (
            " (" + list_sep().join(f"{step} {n}" for step, n in sorted(steps.items())) + ")"
            if steps
            else ""
        )
    )
    if not log.get("log_found"):
        out.append(
            tr(
                "No run log for this review: it has not run yet, or it ran before logs were "
                "kept or in another data folder."
            )
        )
        return out
    gate = log.get("gate") or {}
    if gate.get("state"):
        reasons = gate.get("reasons") or []
        out.append(
            labelled(tr("Understanding gate"), term(gate["state"]))
            + (": " + "; ".join(_cut(clean(str(r), 400)) for r in reasons) if reasons else "")
        )
    calls = log.get("tool_calls") or []
    failed = [c for c in calls if not c["ok"]]
    reused = [c for c in calls if c.get("reused")]
    out.append(
        tr(
            "Tool calls: {count} ({failed} failed); sources: {sources}",
            count=len(calls),
            failed=len(failed),
            sources=list_sep().join(
                tr(_SOURCE_NAMES[s]) if s in _SOURCE_NAMES else s for s in log.get("sources") or []
            )
            or tr("none"),
        )
    )
    repeats = [c for c in calls if c.get("failed_before")]
    if repeats:
        out.append(
            tr(
                "{count} of them asked again for a read that had already failed: it was not "
                "tried again, at no cost.",
                count=len(repeats),
            )
        )
    if reused:
        out.append(
            tr(
                "{count} of them asked again for something already read: the copy in hand "
                "was used, at no cost.",
                count=len(reused),
            )
        )
    for c in calls:
        mark = "✓" if c["ok"] else "✗"
        where = f"{c['connector']} " if c.get("connector") else ""
        kind = tr("computed ad hoc") if c["kind"] == "code" else term(c["kind"])
        line = f"  {mark} {kind} {where}{_cut(c['what'])}"
        if c.get("asked_as"):
            line += " " + tr("(asked for {name})", name=_cut(c["asked_as"]))
        if c.get("reused"):
            line += " " + tr("(already read; copy reused)")
        elif c.get("failed_before"):
            line += " " + tr("(failed earlier; not tried again)")
        elif c.get("ms") is not None:
            line += f" ({c['ms']} ms)"
        if c.get("error"):
            line += f": {_cut(c['error'])}"
        out.append(line)
    screening = log.get("screening") or []
    if screening:
        out.append(tr("Why each question was kept, reworked or dropped:"))
        for s in screening:
            out.append(
                f"  [{term(s['gate'])}, {term(s['action'])}] {_cut(s['question'])}"
                f"\n      {_cut(s['reason'])}"
            )
    held = log.get("held_back") or []
    if held:
        out.append(tr("Held back by the attention budget ({count}):", count=len(held)))
        out += [f"  - {_cut(t)}" for t in held]
    for key, heading in (
        (
            "tested_first",
            tr("Tested calculations offered in place of code a plan wrote (tested first):"),
        ),
        ("unanswerable", tr("Could not be answered by any tool:")),
        ("unwritten", tr("No question could be written:")),
        (
            "plain_written",
            tr("Written without a model (the budget ran out before they could be worded):"),
        ),
        ("presentations_dropped", tr("Chart, table or other format refused:")),
    ):
        rows = log.get(key) or {}
        if rows:
            out.append(heading)
            out += [f"  - {hid}: {_cut(clean(str(why), 400))}" for hid, why in rows.items()]
    failures = log.get("step_failures") or []
    if failures:
        out.append(tr("Model steps that failed:"))
        out += [f"  - {_cut(clean(str(f), 400))}" for f in failures]
    return out


__all__ = ["log_dir_for", "log_lines", "review_log"]
