"""Shipping planted-suite runs: signing, checking, refusing, the scorecard and the generated
pages. Nothing here calls a model; runs are built by hand from the cases' own examples."""

from __future__ import annotations

import base64
import json
import re
from decimal import Decimal
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from questionme.exams.published import TrustedSigner, public_raw, signer_id
from questionme.planted import publish
from questionme.planted.cases import (
    GROUPS,
    legacy_review_fingerprints,
    list_cases,
    review_fingerprints,
    sample_cases,
)
from questionme.planted.docs import DOC_COMMAND, PAGES, render
from questionme.planted.publish import (
    PublishError,
    file_name,
    load_shipped,
    make_file,
    publishable,
    read_file,
    scorecard_markdown,
    scorecard_rows,
)
from questionme.planted.run import CaseRun, PlantedRun, RunSetup, start_run
from questionme.planted.score import AskedQuestion

ROOT = Path(__file__).resolve().parents[2]
CASES = list_cases()


def _key() -> tuple[Ed25519PrivateKey, dict[str, TrustedSigner]]:
    private = Ed25519PrivateKey.generate()
    raw = public_raw(private)
    return private, {
        signer_id(raw): TrustedSigner(public=base64.b64encode(raw).decode("ascii"), holder="T")
    }


def _run(
    cases=None,
    *,
    provider: str = "anthropic",
    endpoint: str | None = None,
    sample: int | None = None,
) -> PlantedRun:
    """A finished run that caught the first problem of each case and nothing else."""
    cases = cases or CASES[:3]
    run = start_run(
        cases,
        RunSetup(
            provider=provider,
            model="claude-haiku-5-5",
            endpoint=endpoint if endpoint is not None else "https://api.anthropic.com",
            per_case_cap_usd=Decimal("5"),
        ),
        sample=sample,
    )
    for c in cases:
        questions = [AskedQuestion(text=c.problems[0].examples.hit[0])] if c.problems else []
        run.cases.append(
            CaseRun(
                case_id=c.id,
                status="done",
                questions=questions,
                cost_usd=Decimal("0.04"),
                models=["claude-haiku-5-5-20261001"],
            )
        )
    return run


def test_a_signed_run_reads_back_with_its_scores() -> None:
    private, trusted = _key()
    run = _run()
    shipped = read_file(make_file(run, private), name="x.json", trusted=trusted)
    assert shipped.current
    assert shipped.holder == "T"
    assert shipped.summary == run.rescore()
    assert shipped.summary.overall.caught == 3
    assert shipped.summary.by_basis  # with-check and open-reasoning counts are kept


def test_an_untrusted_or_altered_file_does_not_count() -> None:
    private, trusted = _key()
    text = make_file(_run(), private)
    _, other = _key()
    with pytest.raises(PublishError, match="trusted"):
        read_file(text, trusted=other)
    raw = json.loads(text)
    raw["payload"]["cases"][0]["questions"].append({"text": "added later"})
    with pytest.raises(PublishError, match="does not check"):
        read_file(json.dumps(raw), trusted=trusted)
    with pytest.raises(PublishError, match="JSON"):
        read_file("{not json", trusted=trusted)
    with pytest.raises(PublishError, match="not a published"):
        read_file(json.dumps({"questionme_published_planted": 99}), trusted=trusted)


def test_a_file_cannot_claim_more_than_its_questions_show() -> None:
    private, trusted = _key()
    run = _run()
    payload = run.model_copy(update={"summary": run.rescore()}).model_dump(mode="json")
    payload["summary"]["overall"]["caught"] = 99
    signed = {
        "questionme_published_planted": publish.FILE_FORMAT,
        "signer": next(iter(trusted)),
        "signature": base64.b64encode(private.sign(publish._canonical(payload))).decode(),
        "payload": payload,
    }
    with pytest.raises(PublishError, match="do not match"):
        read_file(json.dumps(signed), trusted=trusted)


def test_a_run_on_earlier_cases_keeps_its_recorded_scores() -> None:
    private, trusted = _key()
    run = _run()
    payload = run.model_copy(update={"summary": run.rescore()}).model_dump(mode="json")
    payload["suite_fingerprint"] = "0" * 16
    payload["case_fingerprints"] = {i: "0" * 16 for i in payload["case_ids"]}
    signed = {
        "questionme_published_planted": publish.FILE_FORMAT,
        "signer": next(iter(trusted)),
        "signature": base64.b64encode(private.sign(publish._canonical(payload))).decode(),
        "payload": payload,
    }
    shipped = read_file(json.dumps(signed), trusted=trusted)
    assert not shipped.current
    assert shipped.summary.overall.caught == 3
    assert "(earlier cases)" in scorecard_markdown([shipped])


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"provider": "mock"}, "never published"),
        ({"endpoint": "http://127.0.0.1:11434"}, "local server"),
        ({"packs_off": ["derivatives"]}, "switched off"),
        ({"learning_overrides": 2}, "overrides"),
    ],
)
def test_runs_that_do_not_compare_are_never_published(change: dict, why: str) -> None:
    run = _run()
    run.setup = run.setup.model_copy(update=change)
    assert any(why in w for w in publishable(run))
    private, _ = _key()
    with pytest.raises(PublishError, match=why):
        make_file(run, private)


def test_an_unfinished_run_or_two_model_versions_are_refused() -> None:
    run = _run()
    run.cases.pop()
    assert any("did not run" in w for w in publishable(run))
    run = _run()
    run.cases[0].models = ["claude-haiku-5-5-20261101"]
    assert any("more than one model version" in w for w in publishable(run))
    run = _run()
    run.cases[0] = run.cases[0].model_copy(update={"status": "failed", "questions": []})
    assert any("failed with an error" in w for w in publishable(run))


def test_file_names_say_model_and_sample() -> None:
    assert file_name(_run()) == "anthropic--claude-haiku-5-5.json"
    assert file_name(_run(sample=10)) == "anthropic--claude-haiku-5-5--sample10.json"


def test_scorecard_compares_full_and_sample_runs(tmp_path: Path) -> None:
    private, trusted = _key()
    full = read_file(make_file(_run(), private), trusted=trusted)
    sample = read_file(make_file(_run(sample_cases(10), sample=10), private), trusted=trusted)
    rows = scorecard_rows([sample, full])
    assert [r["sample"] for r in rows] == [None, 10]
    assert rows[1]["cases"] == 10
    assert set(rows[1]["by_basis"]) <= {"check", "open"}
    page = scorecard_markdown([full, sample])
    assert "10 (sample)" in page
    assert "No check written for it" in page
    assert "## By topic group" in page


def test_shipped_folder_lists_what_counts_and_why_the_rest_does_not(tmp_path: Path) -> None:
    assert load_shipped(tmp_path / "none").runs == []
    (tmp_path / "junk.json").write_text("{}", encoding="utf-8")
    shipped = load_shipped(tmp_path)
    assert shipped.runs == []
    assert shipped.refused
    assert shipped.refused[0][0] == "junk.json"


def test_nothing_ships_yet_that_does_not_count() -> None:
    """Files in published/ must all check against TRUSTED_SIGNERS."""
    assert load_shipped().refused == []


@pytest.mark.parametrize("name", sorted(PAGES))
def test_generated_pages_match_the_cases_and_shipped_runs(name: str) -> None:
    doc = (ROOT / "docs" / name).read_text(encoding="utf-8")
    assert doc == render(name), (
        f"docs/{name} is out of date. Regenerate the pages with `{DOC_COMMAND}` and commit them."
    )


@pytest.mark.parametrize("name", sorted(PAGES))
def test_every_table_has_as_many_columns_as_its_header(name: str) -> None:
    """GitHub shows a Markdown table only when its separator row has one cell per header."""
    lines = render(name).splitlines()
    for i, line in enumerate(lines[1:], start=1):
        if set(line) <= set("|-") and line.startswith("|---"):
            header = lines[i - 1]
            assert line.count("---") == header.count(" | ") + 1, (name, header, line)


def test_the_catalogue_names_every_problem_and_its_sources() -> None:
    en = render("planted-catalogue.md")
    zh = render("planted-catalogue.zh-CN.md")
    for c in CASES:
        assert f"`{c.id}`" in en
        assert f"`{c.id}`" in zh
        for p in c.problems:
            assert p.what in en
            assert p.shown("title") in en
        for d in c.decoys:
            assert d.what in en
    assert "埋入问题目录" in zh


def test_the_guide_counts_match_the_suite() -> None:
    """docs/planted.md is written by hand, so its numbers are checked against the cases."""
    problems = [p for c in CASES for p in c.problems]
    total = len(problems)
    rarities = ("common", "uncommon", "rare")
    by_rarity = {r: sum(1 for p in problems if p.rarity == r) for r in rarities}
    no_check = sum(1 for p in problems if not p.check)
    with_problems = sum(1 for c in CASES if c.problems)
    controls = len(CASES) - with_problems
    en = (ROOT / "docs" / "planted.md").read_text(encoding="utf-8")
    zh = (ROOT / "docs" / "planted.zh-CN.md").read_text(encoding="utf-8")
    assert f"{total} in all" in en
    assert f"{no_check} of the {total} problems" in en
    for label, rarity in (("Common", "common"), ("Uncommon", "uncommon"), ("Rare", "rare")):
        assert re.search(rf"^\| {label} \|.*\| {by_rarity[rarity]} \|$", en, re.MULTILINE), label
    assert f"共 {total} 个" in zh
    assert f"{total} 个问题中有 {no_check} 个" in zh
    for label, rarity in (("常见", "common"), ("不常见", "uncommon"), ("罕见", "rare")):
        assert re.search(rf"^\| {label} \|.*\| {by_rarity[rarity]} \|$", zh, re.MULTILINE), label
    assert (len(CASES), with_problems, controls) == (50, 47, 3), "update the guide's wording"
    for group, title in GROUPS.items():
        n = sum(len(c.problems) for c in CASES if c.group == group)
        assert f"### {title} ({n} problems)" in en, title
        # Full-width brackets, as the Chinese guide writes them.
        assert re.search(rf"^### .*\uff08{n} 个问题\uff09$", zh, re.MULTILINE), title


def _signed(private: Ed25519PrivateKey, trusted: dict[str, TrustedSigner], payload: dict) -> str:
    return json.dumps(
        {
            "questionme_published_planted": publish.FILE_FORMAT,
            "signer": next(iter(trusted)),
            "signature": base64.b64encode(private.sign(publish._canonical(payload))).decode(),
            "payload": payload,
        }
    )


def test_a_run_whose_answer_keys_changed_is_rescored_not_refused() -> None:
    # The reviews saw the same files, so the stored questions are scored with today's keys;
    # the scores stored under the older keys are replaced, not trusted or refused.
    private, trusted = _key()
    run = _run()
    payload = run.model_copy(update={"summary": run.rescore()}).model_dump(mode="json")
    payload["suite_fingerprint"] = "1" * 16
    payload["summary"]["overall"]["caught"] = 99
    shipped = read_file(_signed(private, trusted, payload), trusted=trusted)
    assert shipped.current
    assert shipped.summary.overall.caught == 3
    assert publishable(PlantedRun.model_validate(payload)) == []


def test_a_0_4_2_run_is_known_by_its_suite_fingerprint() -> None:
    # 0.4.2 recorded only the suite fingerprint; what each case's review saw then is kept.
    legacy = legacy_review_fingerprints()["5057b512c821b06f"]
    assert set(legacy) == {c.id for c in CASES}
    run = _run(CASES[:3])
    old = run.model_copy(update={"case_fingerprints": {}, "suite_fingerprint": "5057b512c821b06f"})
    assert old.saw == legacy
    assert old.changed_cases() == []
    unknown = run.model_copy(update={"case_fingerprints": {}, "suite_fingerprint": "2" * 16})
    assert unknown.saw is None
    assert unknown.changed_cases() == sorted(c.id for c in CASES[:3])


#: Cases whose files a review sees differently now than in 0.4.2, and why. A 0.4.2 run that
#: finished one of these cannot be carried on or published; a run that has not reached one
#: reviews today's files. Add a case here only with the reason, and say so in the PR.
CHANGED_SINCE_0_4_2 = {
    "price-ingest": "its log file was git-ignored, so 0.4.2 shipped the case without it",
}


def test_cases_changed_since_0_4_2_are_listed() -> None:
    legacy = legacy_review_fingerprints()["5057b512c821b06f"]
    now = review_fingerprints()
    assert sorted(i for i in now if now[i] != legacy.get(i)) == sorted(CHANGED_SINCE_0_4_2)


def test_a_changed_case_blocks_only_runs_that_reviewed_it() -> None:
    first, second, third = CASES[:3]
    run = _run([first, second, third])
    run.case_fingerprints[second.id] = "3" * 16
    assert run.changed_cases() == [second.id]
    assert "it ran on an earlier version of the cases" in publishable(run)
    # Not yet reviewed: carrying on reviews today's files and records them.
    run.cases = [c for c in run.cases if c.case_id != second.id]
    assert run.changed_cases() == []
    run.catch_up()
    assert run.case_fingerprints == review_fingerprints([first, second, third])


def test_a_run_showing_a_local_folder_is_cleaned_or_refused() -> None:
    private, trusted = _key()
    copies = Path.home() / "qm-data" / "workspaces"
    run = _run()
    leaked = AskedQuestion(text=f"Is file:{copies}/w-1a2b/p/collar-plan/plan.md right?")
    run.cases[0].questions.append(leaked)
    assert "a question shows a folder path from this computer" in publishable(run)
    shipped = read_file(make_file(run, private, copies=copies), trusted=trusted)
    assert shipped.run.cases[0].questions[-1].text == "Is collar-plan/plan.md right?"
    assert str(Path.home()) not in json.dumps(shipped.run.model_dump(mode="json"))
    elsewhere = _run()
    elsewhere.cases[0].questions.append(AskedQuestion(text=f"Is {Path.home()}/x.md right?"))
    with pytest.raises(PublishError, match="folder path"):
        make_file(elsewhere, private, copies=copies)


def test_a_file_scored_by_an_older_matcher_is_rescored_not_refused() -> None:
    private, trusted = _key()
    run = _run()
    payload = run.model_copy(update={"summary": run.rescore()}).model_dump(mode="json")
    payload["summary"]["matcher_version"] = 1
    payload["summary"]["overall"]["caught"] = 99  # what an older matcher said
    shipped = read_file(_signed(private, trusted, payload), trusted=trusted)
    assert shipped.current
    assert shipped.summary.overall.caught == 3
