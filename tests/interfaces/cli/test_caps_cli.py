"""`questionme caps`: every spend limit in one place, changed without running setup again."""

from __future__ import annotations

from decimal import Decimal

import pytest
from typer.testing import CliRunner

from questionme.config.settings import ModelChoice, ProviderKind, Settings, load_settings
from questionme.config.settings import save_settings as save
from questionme.interfaces.cli.app import build_app
from questionme.schedule.install import installed
from questionme.schedule.settings import load_schedule_settings

runner = CliRunner()


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


@pytest.fixture(autouse=True)
def _configured() -> None:
    save(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))


def test_caps_shows_every_limit_with_its_default() -> None:
    out = cli("caps")
    assert out.exit_code == 0, out.output
    for line in (
        "monthly           $50.00",
        "review            $2.00",
        "call              $2.00",
        "scheduled-review  $1.00",
        "reviews-per-day   20",
        "$0.00 spent so far",
        "questionme caps set monthly 20",
    ):
        assert line in out.output, out.output


def test_caps_set_changes_one_limit_in_its_own_file_and_nothing_else() -> None:
    scheduler_before = installed()
    assert cli("caps", "set", "monthly", "20").exit_code == 0
    assert cli("caps", "set", "review", "$1").exit_code == 0
    assert cli("caps", "set", "call", "none").exit_code == 0
    done = cli("caps", "set", "scheduled-review", "0.50")
    assert done.exit_code == 0, done.output
    assert "Saved: scheduled-review is now $0.50 (each scheduled review)." in done.output
    assert cli("caps", "set", "reviews-per-day", "5").exit_code == 0

    spend = load_settings().spend
    assert spend.monthly_usd == Decimal(20)
    assert spend.per_review_usd == Decimal(1)
    assert spend.per_call_usd is None
    schedule = load_schedule_settings()
    assert schedule.review_cost_usd == Decimal("0.50")
    assert schedule.max_reviews_per_day == 5
    assert load_settings().default_model == ModelChoice(provider=ProviderKind.MOCK, model="mock")
    assert installed() == scheduler_before  # unlike `setup --yes`, the scheduler is untouched

    assert cli("caps", "set", "monthly", "off").exit_code == 0
    assert load_settings().spend.monthly_usd is None
    assert "none" in cli("caps").output


@pytest.mark.parametrize(
    ("name", "value", "says"),
    [
        ("weekly", "5", "unknown limit"),
        ("review", "none", "cannot be turned off"),
        ("scheduled-review", "off", "cannot be turned off"),
        ("monthly", "-1", "dollar amount"),
        ("monthly", "nan", "dollar amount"),
        ("monthly", "1e999", "dollar amount"),
        ("monthly", "twenty", "dollar amount"),
        ("reviews-per-day", "2.5", "whole number"),
        ("reviews-per-day", "501", "0 to 500"),
    ],
)
def test_caps_set_refuses_what_it_cannot_save(name: str, value: str, says: str) -> None:
    before = load_settings().spend
    out = cli("caps", "set", name, "--", value)
    assert out.exit_code == 2
    assert says in out.output
    assert load_settings().spend == before
