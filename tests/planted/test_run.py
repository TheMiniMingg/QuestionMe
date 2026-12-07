"""Running the planted suite: a blind review over a neutral copy, the total cap, saving and
resuming, scoring stored questions. The mock model asks nothing; real runs happen on the
user's machine with the cost shown first."""

from __future__ import annotations

import asyncio
import re
from decimal import Decimal
from pathlib import Path

import pytest

from questionme.calc import registry
from questionme.models.mock import MockProvider
from questionme.packs.loader import load_packs
from questionme.planted import run as planted_run
from questionme.planted.cases import list_cases
from questionme.planted.run import (
    SECRET_PLACEHOLDER,
    CaseRun,
    RunSetup,
    copy_project,
    fill_secrets,
    load_run,
    load_runs,
    local_paths_out,
    run_case,
    run_cases,
    start_run,
)
from questionme.planted.score import AskedQuestion
from questionme.review.engine import EngineConfig
from questionme.store import Store

CASES = list_cases()


def _config() -> EngineConfig:
    return EngineConfig(
        provider=MockProvider(),
        model="mock",
        connectors=[],
        packs=load_packs(),
        calc=registry(),
        require_exams=False,
    )


def _setup(cap: str = "1", total: str | None = None) -> RunSetup:
    return RunSetup(
        provider="mock",
        model="mock",
        per_case_cap_usd=Decimal(cap),
        max_total_usd=Decimal(total) if total else None,
    )


def test_copy_is_neutral_and_complete(tmp_path: Path) -> None:
    case = CASES[0]
    dest = copy_project(case, tmp_path)
    assert dest.name == case.folder
    copied = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())
    assert copied == [p.relative_to(case.project).as_posix() for p in case.project_files()]
    assert not (dest / "case.toml").exists()
    assert case.id not in str(dest)


def test_the_copy_fills_secret_placeholders_the_same_way_every_time(tmp_path: Path) -> None:
    case = next(c for c in CASES if c.id == "deploy-router")
    raw = (case.project / "config" / "broker.toml").read_text(encoding="utf-8")
    assert SECRET_PLACEHOLDER.search(raw), "the repository holds a placeholder, not a key"
    first = copy_project(case, tmp_path / "a") / "config" / "broker.toml"
    second = copy_project(case, tmp_path / "b") / "config" / "broker.toml"
    text = first.read_text(encoding="utf-8")
    assert text == second.read_text(encoding="utf-8")
    assert "<<" not in text
    key = re.search(r'api_key = "desk0042-([A-Za-z0-9]{16})"', text)
    secret = re.search(r'api_secret = "([A-Za-z0-9]{38})"', text)
    assert key
    assert secret
    assert key.group(1) != secret.group(1)[:16]


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_no_copy_keeps_a_placeholder(case, tmp_path: Path) -> None:
    dest = copy_project(case, tmp_path)
    for path in dest.rglob("*"):
        if path.is_file():
            assert b"<<generated-secret-" not in path.read_bytes(), path


def test_fill_secrets_differs_by_seed_and_position() -> None:
    text = "a=<<generated-secret-20>> b=<<generated-secret-20>>"
    one = fill_secrets(text, "case/x.toml")
    a, b = re.findall(r"=(\w+)", one)
    assert len(a) == len(b) == 20
    assert a != b
    assert one == fill_secrets(text, "case/x.toml")
    assert one != fill_secrets(text, "case/y.toml")
    assert fill_secrets("<<generated-secret-100>>", "s").isalnum()
    assert len(fill_secrets("<<generated-secret-100>>", "s")) == 100


def test_a_case_runs_blind_over_a_copy(tmp_path: Path) -> None:
    case = CASES[0]
    with Store.open(tmp_path / "user") as user:
        result = asyncio.run(
            run_case(
                case,
                user_store=user,
                config=_config(),
                per_case_cap=Decimal("1"),
                work_root=tmp_path,
            )
        )
    assert result.status == "done", result.error
    assert result.case_id == case.id
    assert result.questions == []  # the mock model asks nothing
    assert result.model_calls >= 1
    # The work folder (copy, store, logs) is removed afterwards.
    assert [p.name for p in tmp_path.iterdir()] == ["user"]


def test_kept_work_folder_names_nothing_about_the_case(tmp_path: Path) -> None:
    case = CASES[0]
    with Store.open(tmp_path / "user") as user:
        asyncio.run(
            run_case(
                case,
                user_store=user,
                config=_config(),
                per_case_cap=Decimal("1"),
                keep=True,
                work_root=tmp_path,
            )
        )
    kept = [p for p in tmp_path.iterdir() if p.name != "user"]
    assert len(kept) == 1
    for path in kept[0].rglob("*"):
        rel = path.relative_to(kept[0]).as_posix().lower()
        assert not any(word in rel for word in (case.id, "planted", "case")), rel
    logs = "".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in kept[0].rglob("*")
        if p.is_file() and p.suffix in {".log", ".jsonl", ".json", ".txt"}
    )
    for problem in case.problems:
        assert problem.title not in logs


def _fake_runner(costs: dict[str, Decimal]):
    async def fake(case, *, user_store, config, per_case_cap, keep=False, work_root=None):
        await asyncio.sleep(0)
        return CaseRun(
            case_id=case.id,
            status="done",
            cost_usd=costs.get(case.id, Decimal("0.5")),
            questions=[AskedQuestion(text=case.problems[0].examples.hit[0])]
            if case.problems
            else [],
        )

    return fake


def test_total_cap_stops_before_a_case_could_pass_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cases = (CASES * 4)[:4]
    cases = [c.model_copy(update={"id": f"{c.id}-{i}"}) for i, c in enumerate(cases)]
    monkeypatch.setattr(
        planted_run, "run_case", _fake_runner({c.id: Decimal("0.7") for c in cases})
    )
    run = start_run(cases, _setup(cap="1", total="2.5"))
    with Store.open(tmp_path / "user") as user:
        asyncio.run(run_cases(run, cases, user_store=user, config=_config(), parallel=2))
    # Each case may cost up to $1, so at most two run at once under $2.50, and a third
    # starts only once the spend so far leaves room for a whole case.
    assert len(run.cases) == 3
    assert run.cost_usd == Decimal("2.1")
    assert run.stopped
    assert "total cap" in run.stopped
    assert not run.complete


def test_save_resume_and_rescore(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    case = CASES[0]
    monkeypatch.setattr(planted_run, "run_case", _fake_runner({case.id: Decimal("0.3")}))
    run = start_run([case], _setup())
    with Store.open(tmp_path / "user") as user:
        asyncio.run(run_cases(run, [case], user_store=user, config=_config(), save_to=tmp_path))
    assert run.complete
    assert run.finished_at is not None
    loaded = load_run(tmp_path, run.id)
    assert loaded.cost_usd == Decimal("0.3")
    assert [r.id for r in load_runs(tmp_path)] == [run.id]
    assert loaded.summary is not None
    assert loaded.summary.overall.caught == 1
    assert loaded.rescore().overall.caught == 1
    # A finished case is not run again on resume.
    calls: list[str] = []

    async def never(case, **_):
        calls.append(case.id)
        raise AssertionError("ran a finished case again")

    monkeypatch.setattr(planted_run, "run_case", never)
    with Store.open(tmp_path / "user") as user:
        asyncio.run(run_cases(loaded, [case], user_store=user, config=_config()))
    assert calls == []


def test_a_failing_case_does_not_stop_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cases = [CASES[0].model_copy(update={"id": f"{CASES[0].id}-{i}"}) for i in range(2)]

    async def flaky(case, **_):
        if case.id.endswith("-0"):
            raise RuntimeError("provider down")
        return CaseRun(case_id=case.id, status="done")

    monkeypatch.setattr(planted_run, "run_case", flaky)
    run = start_run(cases, _setup())
    with Store.open(tmp_path / "user") as user:
        asyncio.run(run_cases(run, cases, user_store=user, config=_config(), parallel=1))
    assert [c.status for c in run.cases] == ["failed", "done"]
    assert run.cases[0].error == "provider down"


def test_questions_name_the_case_folder_not_the_copy_on_this_computer() -> None:
    # A model may quote the target's full locator; that path names the person and computer
    # that ran the case, so it is cut back to the folder the owner would name.
    copies = Path("/Users/someone/Library/Application Support/questionme/workspaces")
    text = (
        "Does the plan (file:/Users/someone/Library/Application Support/questionme/workspaces/"
        "w-uvvkfyvp/p/collar-plan) cap the loss? See "
        "/Users/someone/Library/Application Support/questionme/workspaces/w-a_b1/p/collar-plan/"
        "plan.md and file:///Users/someone/Library/Application Support/questionme/workspaces/"
        "w-z/p/collar-plan/x.csv."
    )
    assert local_paths_out(text, copies) == (
        "Does the plan (collar-plan) cap the loss? See collar-plan/plan.md and collar-plan/x.csv."
    )
    other = "Is /Users/someone/notes.md or and/or w-1/p/ a path?"
    assert local_paths_out(other, copies) == other
