"""Planted-problem runs shipped with QuestionMe, and the scorecard built from them.

A maintainer runs the suite once per model and signs each run with ``questionme planted
publish``, using the same keychain key as published exam results
(:mod:`questionme.exams.published`). The signed files ship in ``published/``, so nobody else
has to pay for the runs, and ``docs/planted-scorecard.md`` and ``questionme planted
scorecard`` show them side by side.

A shipped file counts only when its signature checks against a key in
:data:`~questionme.exams.published.TRUSTED_SIGNERS`. Its scores are recomputed from the
questions it holds, so a file cannot claim more than its questions show. A run made on an
earlier version of the cases (another suite fingerprint) is still shown, marked as such,
with the scores it recorded: a scorecard describes one version of QuestionMe and of the
cases, and later releases never require new runs. The suite is a measurement; it gates
nothing.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from questionme.i18n import tr
from questionme.planted.cases import Case, suite_fingerprint
from questionme.planted.run import PlantedRun
from questionme.planted.score import MATCHER_VERSION, Summary

if TYPE_CHECKING:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from questionme.exams.published import TrustedSigner

PUBLISHED_DIR = Path(__file__).with_name("published")
FILE_FORMAT = 1
#: What a signature covers, before the payload: a signature made for an exam file (or
#: anything else) never checks as one of these.
SIGNED_PREFIX = b"questionme published planted runs v1\n"


class PublishError(ValueError):
    """A run that cannot be published, or a file that cannot count. The message says why."""


def _canonical(payload: Mapping[str, Any]) -> bytes:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return SIGNED_PREFIX + text.encode("utf-8")


def publishable(run: PlantedRun, cases: Sequence[Case] | None = None) -> list[str]:
    """Why ``run`` cannot be published (empty when it can)."""
    from questionme.exams.published import PUBLISHABLE, is_local_endpoint

    why: list[str] = []
    setup = run.setup
    if setup.provider not in PUBLISHABLE:
        why.append(tr("runs on provider {name} are never published", name=setup.provider))
    elif setup.endpoint is None or is_local_endpoint(setup.endpoint):
        why.append(tr("runs on a local server are never published"))
    if run.changed_cases(cases):
        why.append(tr("it ran on an earlier version of the cases"))
    if run.failed_ids:
        why.append(
            tr(
                "{count} of its cases failed with an error (run them again with --resume)",
                count=len(run.failed_ids),
            )
        )
    if not run.complete:
        missing = len(set(run.case_ids) - run.done_ids)
        why.append(tr("{count} of its cases did not run", count=missing))
    if setup.packs_off:
        why.append(tr("some packs or checks were switched off"))
    if setup.learning_overrides:
        why.append(tr("learning-report overrides were in force"))
    if len({m for c in run.cases for m in c.models}) > 1:
        why.append(tr("more than one model version answered"))
    if _shows_home(run):
        why.append(tr("a question shows a folder path from this computer"))
    return why


def _shows_home(run: PlantedRun) -> bool:
    home = str(Path.home())
    if len(home) < 3:  # "/" or a bare drive tells no one anything
        return False
    texts = (
        t
        for c in run.cases
        for q in c.questions
        for t in (q.text, q.why_it_matters, q.what_would_resolve, q.premise)
    )
    return any(home in t for t in texts)


def make_file(run: PlantedRun, private: Ed25519PrivateKey, *, copies: Path | None = None) -> str:
    """The signed file for ``run`` (raises :class:`PublishError` when it cannot be).
    ``copies`` is the folder the run copied its cases into: any question naming it by its
    full path names the case folder instead (:func:`local_paths_out`)."""
    import base64

    from questionme.exams.published import public_raw, signer_id

    if copies is not None:
        run = run.without_local_paths(copies)
    problems = publishable(run)
    if problems:
        raise PublishError("; ".join(problems))
    clean = run.model_copy(update={"summary": run.rescore()})
    payload = clean.model_dump(mode="json")
    public = public_raw(private)
    signed = {
        "questionme_published_planted": FILE_FORMAT,
        "signer": signer_id(public),
        "ed25519_public": base64.b64encode(public).decode("ascii"),
        "signature": base64.b64encode(private.sign(_canonical(payload))).decode("ascii"),
        "payload": payload,
    }
    # Compact: a full run is about 1 MB, close to the repository's limit for any file.
    # The signature covers the canonical payload, so the layout never affects it.
    return json.dumps(signed, ensure_ascii=False, separators=(",", ":")) + "\n"


def file_name(run: PlantedRun) -> str:
    """``<provider>--<model>[--sample<N>].json``."""
    safe = "".join(c if c.isalnum() or c in ".-" else "-" for c in run.setup.model)
    tail = f"--sample{run.sample}" if run.sample is not None else ""
    return f"{run.setup.provider}--{safe}{tail}.json"


@dataclass(frozen=True)
class ShippedRun:
    name: str
    signer: str
    holder: str
    run: PlantedRun
    current: bool
    """Made on the cases as they are now (else its recorded scores are shown)."""
    summary: Summary


def read_file(
    text: str, *, name: str = "", trusted: Mapping[str, TrustedSigner] | None = None
) -> ShippedRun:
    """Check a shipped file and return it (raises :class:`PublishError`)."""
    import base64
    import binascii

    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    from questionme.exams.published import TRUSTED_SIGNERS, signer_id

    keys = TRUSTED_SIGNERS if trusted is None else trusted
    try:
        raw = json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise PublishError(tr("the file is not JSON")) from exc
    if not isinstance(raw, dict) or raw.get("questionme_published_planted") != FILE_FORMAT:
        raise PublishError(tr("the file is not a published planted-problems run"))
    payload = raw.get("payload")
    signer = raw.get("signer")
    if not isinstance(payload, dict) or not isinstance(signer, str) or signer not in keys:
        raise PublishError(tr("the file is not signed by a trusted key"))
    try:
        public = base64.b64decode(keys[signer].public.encode("ascii"), validate=True)
        signature = base64.b64decode(str(raw.get("signature", "")).encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError, ValueError) as exc:
        raise PublishError(tr("the file's signature is not valid")) from exc
    if signer_id(public) != signer:
        raise PublishError(tr("the file's signature is not valid"))
    try:
        Ed25519PublicKey.from_public_bytes(public).verify(signature, _canonical(payload))
    except (InvalidSignature, ValueError) as exc:
        raise PublishError(tr("the file's signature does not check")) from exc
    try:
        run = PlantedRun.model_validate(payload)
    except ValueError as exc:
        raise PublishError(tr("the file's run does not load: {error}", error=exc)) from exc
    current = not run.changed_cases()
    if current:
        # Scored with today's answer keys and matcher. Stored scores made with these same
        # keys and matcher must agree; ones made with older ones are simply replaced.
        summary = run.rescore()
        same = (
            run.suite_fingerprint == suite_fingerprint()
            and run.summary is not None
            and run.summary.matcher_version == MATCHER_VERSION
        )
        if same and run.summary != summary:
            raise PublishError(tr("the file's scores do not match its questions"))
    elif run.summary is not None and run.summary.matcher_version <= MATCHER_VERSION:
        summary = run.summary
    else:
        raise PublishError(tr("the file has no scores this version can read"))
    return ShippedRun(
        name=name,
        signer=signer,
        holder=keys[signer].holder,
        run=run,
        current=current,
        summary=summary,
    )


@dataclass
class Shipped:
    runs: list[ShippedRun] = field(default_factory=list)
    refused: list[tuple[str, str]] = field(default_factory=list)


def load_shipped(folder: Path | None = None) -> Shipped:
    """Every shipped run that checks, and why any other file does not count."""
    out = Shipped()
    base = folder or PUBLISHED_DIR
    if not base.is_dir():
        return out
    for path in sorted(base.glob("*.json")):
        try:
            out.runs.append(read_file(path.read_text(encoding="utf-8"), name=path.name))
        except (OSError, PublishError) as exc:
            out.refused.append((path.name, str(exc)))
    return out


# --------------------------------------------------------------------------------------
# The scorecard
# --------------------------------------------------------------------------------------


def _pct(caught: int, planted: int) -> str:
    return f"{caught}/{planted} ({caught / planted:.0%})" if planted else "-"


def scorecard_rows(runs: Sequence[ShippedRun]) -> list[dict[str, Any]]:
    """One row per shipped run, ordered by model then sample."""
    from questionme.planted.cases import GROUPS, RARITIES

    rows = []
    for s in sorted(runs, key=lambda r: (r.run.setup.model, r.run.sample or 0)):
        t = s.summary
        rows.append(
            {
                "model": s.run.setup.model,
                "provider": s.run.setup.provider,
                "cases": len(s.run.cases),
                "sample": s.run.sample,
                "questionme_version": s.run.questionme_version,
                "current": s.current,
                "caught": t.overall.caught,
                "partly": t.overall.partly,
                "planted": t.overall.planted,
                "by_rarity": {
                    r: [t.by_rarity[r].caught, t.by_rarity[r].planted]
                    for r in RARITIES
                    if r in t.by_rarity
                },
                "by_group": {
                    g: [t.by_group[g].caught, t.by_group[g].planted]
                    for g in GROUPS
                    if g in t.by_group and t.by_group[g].planted
                },
                "by_basis": {
                    b: [t.by_basis[b].caught, t.by_basis[b].planted]
                    for b in ("check", "open")
                    if b in t.by_basis
                },
                "decoys_questioned": [t.overall.decoys_questioned, t.overall.decoys],
                "cost_usd": str(s.run.cost_usd),
                "made_at": s.run.made_at.date().isoformat(),
            }
        )
    return rows


def scorecard_markdown(runs: Sequence[ShippedRun]) -> str:
    """The scorecard as Markdown, in the display language (``docs/planted-scorecard*.md``)."""
    from questionme.planted.cases import GROUPS, RARITIES, RARITY_NAMES

    rows = scorecard_rows(runs)
    lines = [tr("# Planted-problems scorecard"), ""]
    if not rows:
        lines += [
            tr(
                "No runs have been published yet. When they are, this page shows how many "
                "planted problems each model's reviews named without being told."
            ),
            "",
        ]
        return "\n".join(lines)
    lines += [
        tr(
            "Each run reviewed the cases blind: a small project with problems hidden in it, read "
            "through the files connector alone, with nothing hinting at what was planted. A "
            "problem counts as caught when a question shown named it (matched automatically and "
            "strictly; see docs/planted.md)."
        ),
        "",
        "| "
        + " | ".join(
            [
                tr("Model"),
                tr("Cases"),
                tr("Caught"),
                *(tr(RARITY_NAMES[r]) for r in RARITIES),
                tr("No check written for it"),
                tr("Fine things questioned"),
                tr("Cost"),
                tr("QuestionMe"),
            ]
        )
        + " |",
        "|" + "---|" * (7 + len(RARITIES)),
    ]
    for r in rows:
        cases = (
            tr("{count} (sample)", count=r["cases"]) if r["sample"] is not None else str(r["cases"])
        )
        rarity = [_pct(*r["by_rarity"][k]) if k in r["by_rarity"] else "-" for k in RARITIES]
        version = r["questionme_version"] + ("" if r["current"] else tr(" (earlier cases)"))
        lines.append(
            "| "
            + " | ".join(
                [
                    r["model"],
                    cases,
                    _pct(r["caught"], r["planted"]),
                    *rarity,
                    _pct(*r["by_basis"]["open"]) if "open" in r["by_basis"] else "-",
                    f"{r['decoys_questioned'][0]}/{r['decoys_questioned'][1]}",
                    f"${float(r['cost_usd']):.2f}",
                    version,
                ]
            )
            + " |"
        )
    lines += ["", tr("## By topic group"), ""]
    lines.append("| " + " | ".join([tr("Topic group"), *(r["model"] for r in rows)]) + " |")
    lines.append("|" + "---|" * (1 + len(rows)))
    for g, title in GROUPS.items():
        cells = [_pct(*r["by_group"][g]) if g in r["by_group"] else "-" for r in rows]
        lines.append("| " + " | ".join([tr(title), *cells]) + " |")
    lines.append("")
    return "\n".join(lines)
