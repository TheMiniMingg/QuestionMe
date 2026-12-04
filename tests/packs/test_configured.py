"""Roadmap v3 operator controls, Packs: "turn on or off; edit knowledge and checks
(versioned, re-examined)" (roadmap coverage audit, round 1).

Reviews use the built-in packs, the user's own pack folders and the packs and checks the
user turned off; a pack of the user's with a built-in id replaces it and its topic waits
for a new exam run after every edit.
"""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from questionme.config.settings import PackSettings, Settings, load_settings, save_settings
from questionme.exams.standing import builtin_exams, current_exams, exam_version
from questionme.interfaces.cli.app import build_app
from questionme.onboarding.doctor import Check, Context, run_checks
from questionme.packs.configured import (
    exam_packs,
    inspect_installed,
    load_installed,
    review_packs,
    turned_off,
)
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.schemas import Domain

runner = CliRunner()
app = build_app()
CORE = next(p for p in builtin_pack_dirs() if p.name == "core_reasoning")


def edited_core(root: Path, version: str = "0.4.1") -> Path:
    """A copy of the built-in core pack, as a user would edit it."""
    dest = root / "core_reasoning"
    shutil.copytree(CORE, dest)
    manifest = dest / "pack.toml"
    manifest.write_text(
        manifest.read_text().replace('version = "0.4.0"', f'version = "{version}"'),
        encoding="utf-8",
    )
    return dest


def new_pack(root: Path, pack_id: str = "my_reasoning", prefix: str = "FIN-MY") -> Path:
    """A pack of the user's own with a new id and its own check ids (topic: core reasoning)."""
    dest = root / pack_id
    shutil.copytree(CORE, dest)
    for path in sorted(dest.rglob("*")):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            text = text.replace('id = "core_reasoning"', f'id = "{pack_id}"')
            path.write_text(text.replace("FIN-CR", prefix), encoding="utf-8")
            if "FIN-CR" in path.name:
                path.rename(path.with_name(path.name.replace("FIN-CR", prefix)))
    return dest


def broken_pack(root: Path) -> Path:
    """A pack with a new id that reuses the built-in core pack's check ids."""
    dest = root / "clash"
    shutil.copytree(CORE, dest)
    manifest = dest / "pack.toml"
    manifest.write_text(
        manifest.read_text().replace('id = "core_reasoning"', 'id = "clash"'), encoding="utf-8"
    )
    return dest


def checks_of(packs: list, pack_id: str) -> set[str]:
    return {c.id for p in packs if p.id == pack_id for c in p.checks()}


# --------------------------------------------------------------------------------------
# On and off
# --------------------------------------------------------------------------------------


def test_turning_off_leaves_out_whole_packs_and_single_checks() -> None:
    packs = load_packs()
    out, unknown = turned_off(packs, ["backtesting", "fin-cr-001", " ", "nope"])
    assert "backtesting" not in {p.id for p in out}
    assert "FIN-CR-001" not in checks_of(out, "core_reasoning")
    assert "FIN-CR-002" in checks_of(out, "core_reasoning")
    assert unknown == ["nope"]
    # The installed packs themselves are untouched.
    assert "FIN-CR-001" in checks_of(packs, "core_reasoning")
    core = next(p for p in out if p.id == "core_reasoning")
    with pytest.raises(KeyError):
        core.check("FIN-CR-001")


def test_reviews_leave_out_what_is_off_and_keep_the_users_thresholds(
    caplog: pytest.LogCaptureFixture,
) -> None:
    from questionme.review.engine import _review_packs

    settings = Settings(
        packs=PackSettings(off=["backtesting", "FIN-CR-001", "gone"]),
        thresholds={"FIN-FA-002": {"buyback_share_of_fcf": 0.45}},
    )
    with caplog.at_level(logging.WARNING):
        packs = _review_packs(settings)
    ids = {p.id for p in packs}
    assert "backtesting" not in ids
    assert "fundamentals" in ids
    assert "FIN-CR-001" not in checks_of(packs, "core_reasoning")
    fa = next(c for p in packs for c in p.checks() if c.id == "FIN-FA-002")
    assert "0.45" in fa.trigger.source  # pyright: ignore[reportAttributeAccessIssue]
    assert "no pack or check named gone" in caplog.text
    # Nothing off: every built-in pack and check.
    assert {p.id for p in review_packs(Settings())} == {p.id for p in load_packs()}


def test_exams_still_see_packs_that_are_off(tmp_path: Path) -> None:
    save_settings(Settings(packs=PackSettings(off=["backtesting"])))
    assert "backtesting" in {p.id for p in load_installed()}
    assert Domain.QUANT_BACKTESTING in builtin_exams()


def test_settings_refuse_a_name_with_spaces_and_drop_repeats() -> None:
    with pytest.raises(ValidationError):
        PackSettings(off=["two words"])
    assert PackSettings(off=["a", " a ", ""], dirs=[" /x ", "/x"]).model_dump() == {
        "off": ["a"],
        "dirs": ["/x"],
    }


# --------------------------------------------------------------------------------------
# The user's own packs
# --------------------------------------------------------------------------------------


def test_a_pack_with_a_built_in_id_replaces_the_built_in_one(tmp_path: Path) -> None:
    edited_core(tmp_path / "mine")
    found = inspect_installed([str(tmp_path / "mine")])
    cores = [p for p in found.packs if p.id == "core_reasoning"]
    assert [p.version for p in cores] == ["0.4.1"]
    assert found.replaced == {"core_reasoning"}
    assert found.problems == []
    assert len(found.packs) == len(load_packs())


def test_a_pack_with_a_new_id_adds_to_its_topic_and_keeps_the_built_in_exam(
    tmp_path: Path,
) -> None:
    new_pack(tmp_path)
    found = inspect_installed([str(tmp_path / "my_reasoning")])
    assert found.replaced == set()
    assert set(found.own) == {"my_reasoning"}
    ids = {p.id for p in found.packs}
    assert {"core_reasoning", "my_reasoning"} <= ids
    assert "FIN-MY-001" in checks_of(found.packs, "my_reasoning")
    # Whatever order the packs come in, the topic's exam stays the built-in one.
    for order in (found.packs, list(reversed(found.packs))):
        assert current_exams(order)[Domain.CORE_REASONING].pack_id == "core_reasoning"
    assert [p.id for p in exam_packs(found.packs) if p.domain is Domain.CORE_REASONING] == [
        "core_reasoning"
    ]


def test_a_broken_pack_is_left_out_and_the_rest_still_load(tmp_path: Path) -> None:
    folder = tmp_path / "packs"
    new_pack(folder)
    broken_pack(folder)
    found = inspect_installed([str(folder), str(tmp_path / "missing")])
    ids = {p.id for p in found.packs}
    assert "my_reasoning" in ids
    assert "clash" not in ids
    assert {p.id for p in load_packs()} <= ids
    why = dict(found.problems)
    assert "FIN-CR-001" in why[str(folder / "clash")]
    assert why[str(tmp_path / "missing")] == "not found"


def test_the_same_pack_id_in_two_folders_uses_the_first(tmp_path: Path) -> None:
    new_pack(tmp_path / "a")
    new_pack(tmp_path / "b")
    found = inspect_installed([str(tmp_path / "a"), str(tmp_path / "b")])
    assert found.own == {"my_reasoning": tmp_path / "a" / "my_reasoning"}
    assert [f for f, _ in found.problems] == [str(tmp_path / "b" / "my_reasoning")]


def test_editing_your_pack_asks_for_a_new_exam_run(tmp_path: Path) -> None:
    builtin = next(p for p in load_packs() if p.id == "core_reasoning")
    folder = edited_core(tmp_path / "mine")
    mine = next(p for p in inspect_installed([str(folder)]).packs if p.id == "core_reasoning")
    first = exam_version(mine.exam())
    assert first is not None
    assert first != exam_version(builtin.exam())
    note = next((folder / "knowledge").glob("*.md"))
    note.write_text(note.read_text(encoding="utf-8") + "\nA line the user added.\n")
    again = next(p for p in inspect_installed([str(folder)]).packs if p.id == "core_reasoning")
    assert exam_version(again.exam()) not in (first, exam_version(builtin.exam()))
    # The built-in pack's fingerprint does not depend on the user's folders.
    assert exam_version(builtin.exam()) == exam_version(
        next(p for p in load_packs() if p.id == "core_reasoning").exam()
    )


def test_exams_and_reviews_use_your_folders_from_settings(tmp_path: Path) -> None:
    folder = edited_core(tmp_path / "mine")
    save_settings(Settings(packs=PackSettings(dirs=[str(folder)])))
    assert builtin_exams()[Domain.CORE_REASONING].version == exam_version(
        next(p for p in load_installed() if p.id == "core_reasoning").exam()
    )
    from questionme.interfaces.cli.commands.exams import _exam_packs

    core = next(p for p in _exam_packs(["core_reasoning"]))
    assert core.version == "0.4.1"
    assert next(p for p in review_packs() if p.id == "core_reasoning").version == "0.4.1"


# --------------------------------------------------------------------------------------
# `questionme packs`
# --------------------------------------------------------------------------------------


def test_packs_list_shows_every_pack_and_what_is_off() -> None:
    save_settings(Settings(packs=PackSettings(off=["backtesting", "FIN-CR-001", "gone"])))
    result = runner.invoke(app, ["packs", "list"])
    assert result.exit_code == 0, result.output
    lines = {line.split()[0]: line for line in result.output.splitlines() if line.strip()}
    assert "off" in lines["backtesting"].split()
    assert "6 of 7 checks" in lines["core_reasoning"]
    assert "built-in" in lines["valuation"]
    assert "30 of 31 pack(s) on" in result.output
    assert "Turned off but not installed (reviews skip these): gone" in result.output
    data = json.loads(runner.invoke(app, ["packs", "list", "--json"]).output)
    rows = {r["id"]: r for r in data["packs"]}
    assert rows["backtesting"]["on"] is False
    assert (rows["core_reasoning"]["checks_on"], rows["core_reasoning"]["checks"]) == (6, 7)
    assert data["not_found"] == ["gone"]


def test_packs_off_and_on_store_canonical_names() -> None:
    result = runner.invoke(app, ["packs", "off", "Backtesting", "fin-cr-001"])
    assert result.exit_code == 0, result.output
    assert load_settings().packs.off == ["backtesting", "FIN-CR-001"]
    assert "open reasoning" in result.output
    assert runner.invoke(app, ["packs", "off", "backtesting"]).output.startswith("Already off")
    bad = runner.invoke(app, ["packs", "off", "nope"])
    assert bad.exit_code == 2
    assert "No pack or check named nope" in bad.output
    assert load_settings().packs.off == ["backtesting", "FIN-CR-001"]
    result = runner.invoke(app, ["packs", "on", "fin-cr-001", "valuation"])
    assert result.exit_code == 0, result.output
    assert "Turned back on: FIN-CR-001" in result.output
    assert "Not turned off, nothing to do: valuation" in result.output
    assert load_settings().packs.off == ["backtesting"]


def test_a_check_stays_off_while_its_pack_is_off() -> None:
    save_settings(Settings(packs=PackSettings(off=["core_reasoning", "FIN-CR-001"])))
    result = runner.invoke(app, ["packs", "on", "FIN-CR-001"])
    assert "stay off while their pack is off (`questionme packs on core_reasoning`)" in (
        result.output
    )


def test_add_and_remove_a_pack_folder(tmp_path: Path) -> None:
    folder = tmp_path / "mine"
    edited_core(folder)
    new_pack(folder)
    result = runner.invoke(app, ["packs", "add-folder", str(folder)])
    assert result.exit_code == 0, result.output
    assert "Added your pack(s): my_reasoning." in result.output
    assert "`questionme exams run core_reasoning`" in result.output
    assert load_settings().packs.dirs == [str(folder.resolve())]
    listed = runner.invoke(app, ["packs", "list"]).output
    assert "replaces the built-in pack" in listed
    again = runner.invoke(app, ["packs", "add-folder", str(folder)])
    assert "already one of your pack folders" in again.output
    result = runner.invoke(app, ["packs", "remove-folder", str(folder)])
    assert result.exit_code == 0, result.output
    assert load_settings().packs.dirs == []
    assert folder.is_dir()


def test_a_folder_that_breaks_loading_is_not_added(tmp_path: Path) -> None:
    broken_pack(tmp_path)
    result = runner.invoke(app, ["packs", "add-folder", str(tmp_path / "clash")])
    assert result.exit_code == 2
    assert "Not added" in result.output
    assert "FIN-CR-001" in result.output
    assert load_settings().packs.dirs == []
    empty = runner.invoke(app, ["packs", "add-folder", str(tmp_path / "nothing")])
    assert empty.exit_code == 2
    assert "has no pack.toml" in empty.output


def test_packs_list_in_chinese(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUESTIONME_LANG", "zh-CN")
    save_settings(Settings(packs=PackSettings(off=["backtesting"])))
    result = runner.invoke(app, ["packs", "list"])
    assert result.exit_code == 0, result.output
    assert "31 个知识包中开启了 30 个" in result.output
    assert "内置" in result.output


# --------------------------------------------------------------------------------------
# Doctor
# --------------------------------------------------------------------------------------


def _packs_check(settings: Settings) -> Check:
    found = [c for c in run_checks(Context(settings=settings)) if c.name == "Packs"]
    assert len(found) == 1
    return found[0]


def test_doctor_says_nothing_about_packs_until_you_change_them() -> None:
    assert all(c.name != "Packs" for c in run_checks(Context(settings=Settings())))


def test_doctor_reports_packs_you_changed(tmp_path: Path) -> None:
    ok = _packs_check(Settings(packs=PackSettings(off=["backtesting", "FIN-CR-001"])))
    assert ok.state == "ok"
    assert "30 of 31 packs on, 0 of your own, 1 check(s) off" in ok.detail
    unknown = _packs_check(Settings(packs=PackSettings(off=["gone"])))
    assert unknown.state == "warn"
    assert unknown.fix == "questionme packs on gone"
    broken_pack(tmp_path)
    left_out = _packs_check(Settings(packs=PackSettings(dirs=[str(tmp_path / "clash")])))
    assert left_out.state == "warn"
    assert "FIN-CR-001" in left_out.detail


# --------------------------------------------------------------------------------------
# The review engine
# --------------------------------------------------------------------------------------


def test_the_review_engine_leaves_out_what_is_off_but_keeps_its_exam() -> None:
    """A pack that is off adds no checks, but its topic's exam gate is unchanged (a gate
    without the exam would count runs of any version)."""
    from questionme.config.settings import ModelChoice, ProviderKind
    from questionme.review.engine import default_engine_factory
    from questionme.review.service import create_review, resolve_target
    from questionme.schemas import Actor, TargetKind
    from questionme.store import Store
    from review_fakes import TRACKER

    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
            packs=PackSettings(off=["backtesting", "FIN-CR-001"]),
        )
    )
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        review = create_review(store, target, requested_by=Actor.user())
        engine = default_engine_factory(store, review, None)
    from questionme.review.packs import PackCheckGenerator

    index = next(g.index for g in engine.generators if isinstance(g, PackCheckGenerator))
    found = index.check("FIN-CR-002")
    assert found is not None
    assert found[0].id == "core_reasoning"
    assert index.check("FIN-CR-001") is None
    assert index.check("FIN-BT-001") is None
    assert engine.exam_policy is not None
    exams = current_exams(engine.exam_policy._packs)  # pyright: ignore[reportPrivateUsage]
    assert Domain.QUANT_BACKTESTING in exams


def test_a_pack_of_yours_names_its_topic_in_a_review_scope(tmp_path: Path) -> None:
    from questionme.review.scope import resolve_domain

    save_settings(Settings(packs=PackSettings(dirs=[str(new_pack(tmp_path))])))
    assert resolve_domain("my_reasoning") is Domain.CORE_REASONING
