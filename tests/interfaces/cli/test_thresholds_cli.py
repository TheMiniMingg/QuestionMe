"""``questionme thresholds``, its line in ``questionme doctor``, and the PR check's
``packs.thresholds``."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from typer.testing import CliRunner

from prcheck_fakes import DIFF, pr_info, private_repo, provider
from questionme.config.settings import Settings, load_settings, save_settings
from questionme.interfaces.cli.app import build_app
from questionme.onboarding.doctor import Context, _thresholds
from questionme.packs.loader import load_packs
from questionme.prcheck.config import PRCheckConfig, PRCheckConfigError, load_config
from questionme.prcheck.run import load_check_packs, run_pr_check

runner = CliRunner()


def invoke(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


def test_list_show_set_and_reset() -> None:
    listed = invoke("thresholds", "list", "fundamentals")
    assert listed.exit_code == 0, listed.output
    assert "FIN-FA-002 buyback_share_of_fcf" in listed.output
    assert "FIN-VA-002" not in listed.output

    shown = invoke("thresholds", "show", "fin-mr-005")
    assert shown.exit_code == 0, shown.output
    assert "recent_to_longrun_vol_above: 1.5 (judgement call)" in shown.output
    assert "Basis: Design choice:" in shown.output
    assert "fires for:" in shown.output

    done = invoke("thresholds", "set", "FIN-FA-002", "buyback_share_of_fcf", "0.3")
    assert done.exit_code == 0, done.output
    assert "now 0.3 (pack: 0.2)" in done.output
    negative = invoke("thresholds", "set", "FIN-FA-008", "m_score", "-2.22")
    assert negative.exit_code == 0, negative.output
    flipped = invoke(
        "thresholds", "set", "FIN-VA-002", "discount_rate_minus_terminal_growth", "-0.01"
    )
    assert "opposite sign" in flipped.output
    assert load_settings().thresholds == {
        "FIN-FA-002": {"buyback_share_of_fcf": 0.3},
        "FIN-FA-008": {"m_score": -2.22},
        "FIN-VA-002": {"discount_rate_minus_terminal_growth": -0.01},
    }

    changed = invoke("thresholds", "list", "--changed", "--json")
    rows = json.loads(changed.output)
    assert {(r["check"], r["yours"], r["default"]) for r in rows} == {
        ("FIN-FA-002", 0.3, 0.2),
        ("FIN-FA-008", -2.22, -1.78),
        ("FIN-VA-002", -0.01, 0.03),
    }

    # Setting the pack's own value removes the setting.
    same = invoke("thresholds", "set", "FIN-FA-008", "m_score", "-1.78")
    assert "pack's own value" in same.output
    assert "FIN-FA-008" not in load_settings().thresholds

    assert invoke("thresholds", "reset", "FIN-FA-002", "buyback_share_of_fcf").exit_code == 0
    assert "nothing to reset" in invoke("thresholds", "reset", "FIN-FA-002").output
    assert "Reset 1 threshold" in invoke("thresholds", "reset", "--all").output
    assert load_settings().thresholds == {}
    assert "have not changed any" in invoke("thresholds", "list", "--changed").output


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("set", "FIN-FA-002", "nope", "0.3"), "has no threshold 'nope'"),
        (("set", "FIN-FA-002", "buyback_share_of_fcf", "30%"), "not a plain number"),
        (("set", "FIN-FA-002", "buyback_share_of_fcf", "nan"), "not a plain number"),
        (("set", "FIN-FA-002", "buyback_share_of_fcf", "0,3"), "not a plain number"),
        (("set", "FIN-FA-002", "buyback_share_of_fcf", "1e999"), "not a plain number"),
        (("set", "FIN-ZZ-001", "x", "1"), "is not a check id"),
        (("show", "FIN-CR-001"), "has no thresholds to change"),
        (("list", "nothing_here"), "No thresholds for nothing_here"),
        (("reset",), "or --all"),
    ],
)
def test_mistakes_get_a_clear_message(args: tuple[str, ...], message: str) -> None:
    out = invoke("thresholds", *args)
    assert out.exit_code == 2
    assert message in out.output
    assert load_settings().thresholds == {}


def test_a_setting_for_a_renamed_check_can_still_be_reset() -> None:
    save_settings(Settings(thresholds={"FIN-OLD-001": {"x": 2.0}}))
    assert "reset 1" in invoke("thresholds", "reset", "FIN-OLD-001").output
    assert load_settings().thresholds == {}


def test_doc_prints_or_writes_the_list(tmp_path: Path) -> None:
    printed = invoke("thresholds", "doc")
    assert printed.output.startswith("# Trigger thresholds")
    out = tmp_path / "t.md"
    assert invoke("thresholds", "doc", "--write", str(out)).exit_code == 0
    assert out.read_text(encoding="utf-8") == printed.output


def test_doctor_shows_changed_and_unknown_thresholds() -> None:
    plain = _thresholds(Context(settings=Settings()))
    assert plain.state == "ok"
    assert "pack defaults" in plain.detail
    mine = _thresholds(
        Context(settings=Settings(thresholds={"FIN-FA-002": {"buyback_share_of_fcf": 0.3}}))
    )
    assert mine.state == "ok"
    assert mine.detail.startswith("1 changed")
    stale = _thresholds(
        Context(
            settings=Settings(
                thresholds={"FIN-FA-002": {"buyback_share_of_fcf": 0.3}, "FIN-OLD-001": {"x": 2.0}}
            )
        )
    )
    assert stale.state == "warn"
    assert "1 of your 2" in stale.detail
    assert "FIN-OLD-001" in stale.detail
    assert stale.fix == "questionme thresholds reset FIN-OLD-001"


def test_pr_check_applies_its_own_thresholds_or_stops(tmp_path: Path) -> None:
    cfg = _with_builtin_packs(
        load_config(
            private_repo(
                tmp_path / "ok",
                extra_toml="[packs.thresholds]\nFIN-FA-002 = { buyback_share_of_fcf = 0.35 }\n",
            )
        )
    )
    packs, notes = load_check_packs(cfg)
    assert "0.35" in sources(packs)["FIN-FA-002"]
    assert any("threshold" in n for n in notes)

    bad = _with_builtin_packs(
        load_config(
            private_repo(
                tmp_path / "bad", extra_toml="[packs.thresholds]\nFIN-FA-002 = { nope = 1 }\n"
            )
        )
    )
    with pytest.raises(PRCheckConfigError, match=r"packs\.thresholds: FIN-FA-002 nope"):
        load_check_packs(bad)
    # Packs handed in directly (tests, other callers) get the same treatment.
    with pytest.raises(PRCheckConfigError, match="FIN-FA-002 nope"):
        run_pr_check(pr_info(), DIFF.read_text(), bad, provider=provider(), packs=load_packs())

    malformed = private_repo(
        tmp_path / "malformed", extra_toml="[packs.thresholds]\nfin = { x = 1 }\n"
    )
    with pytest.raises(PRCheckConfigError, match="not a check id"):
        load_config(malformed)


def _with_builtin_packs(cfg: PRCheckConfig) -> PRCheckConfig:
    """The fake private repo turns the built-in packs off; these tests need them."""
    return cfg.model_copy(update={"packs": cfg.packs.model_copy(update={"builtin": True})})


def sources(packs: Sequence[object]) -> dict[str, str]:
    """Each check's trigger as written (the loader's packs, typed as the review's protocol)."""
    return {
        c.id: c.trigger.source  # pyright: ignore[reportAttributeAccessIssue]
        for p in packs
        for c in p.checks()  # pyright: ignore[reportAttributeAccessIssue]
    }


@pytest.mark.parametrize(
    ("text", "number"),
    [("0.3", 0.3), (".3", 0.3), ("-1.78", -1.78), ("25,000", 25000.0), ("1e3", 1000.0)],
)
def test_plain_numbers_are_read_as_written(text: str, number: float) -> None:
    from questionme.interfaces.cli.commands.thresholds import _plain_number

    assert _plain_number(text) == number
