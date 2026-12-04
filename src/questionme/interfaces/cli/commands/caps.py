"""``questionme caps``: every spend limit in one place, and changing one.

The limits live in two files: the spend caps in ``settings.json`` (``spend``) and the
scheduled-review budget and daily count in ``schedule.json``. This command shows and changes
both without running setup again (``questionme setup --yes`` would also reinstall the
scheduler). docs/costs.md explains each one.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Annotated, Any

import typer

from questionme.i18n import N_, list_sep, tr

app = typer.Typer(
    help="Spend limits: per month, per review, per call, per scheduled review.",
    invoke_without_command=True,
    no_args_is_help=False,
)


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="caps")


#: No limit is set above this: a typo such as ``1e9`` would otherwise switch a cap off.
MAX_USD = Decimal(100_000)


@dataclass(frozen=True)
class Limit:
    file: str
    """``settings`` (settings.json ``spend``) or ``schedule`` (schedule.json)."""
    field: str
    what: str
    can_be_off: bool = False
    count: bool = False
    """A number of reviews, not dollars."""


LIMITS: dict[str, Limit] = {
    "monthly": Limit(
        "settings",
        "monthly_usd",
        N_("everything together, per calendar month (UTC)"),
        can_be_off=True,
    ),
    "review": Limit("settings", "per_review_usd", N_("each review you start")),
    "call": Limit(
        "settings", "per_call_usd", N_("each model call, at its worst case"), can_be_off=True
    ),
    "scheduled-review": Limit("schedule", "review_cost_usd", N_("each scheduled review")),
    "reviews-per-day": Limit(
        "schedule", "max_reviews_per_day", N_("scheduled reviews queued per day"), count=True
    ),
}


def _load() -> tuple[Any, Any, Any]:
    from questionme.config.paths import UnsafeLocationError, data_dir
    from questionme.config.settings import SettingsError, load_settings
    from questionme.schedule.settings import ScheduleSettingsError, load_schedule_settings

    try:
        base = data_dir()
        return base, load_settings(base), load_schedule_settings(base)
    except (SettingsError, ScheduleSettingsError, UnsafeLocationError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc


def _value(limit: Limit, settings: Any, schedule: Any) -> Any:
    source = settings.spend if limit.file == "settings" else schedule
    return getattr(source, limit.field)


def _shown(limit: Limit, value: Any) -> str:
    if value is None:
        return tr("none")
    return str(value) if limit.count else f"${Decimal(value):.2f}"


@app.callback()
def show(ctx: typer.Context) -> None:
    """Show every spend limit, and what was spent this month."""
    if ctx.invoked_subcommand is not None:
        return
    from questionme.i18n import pad
    from questionme.models.client import month_start
    from questionme.models.costs import spend_by_model, total
    from questionme.schemas import utcnow
    from questionme.store import Store

    base, settings, schedule = _load()
    with Store.open(base) as store:
        spent = total(spend_by_model(store, since=month_start(utcnow())))
    typer.echo(tr("Spend limits, each checked before a model call:"))
    width = max(len(name) for name in LIMITS)
    for name, limit in LIMITS.items():
        value = _value(limit, settings, schedule)
        line = f"  {name:<{width}}  {pad(_shown(limit, value), 9)} {tr(limit.what)}"
        if name == "monthly":
            shown = f"${spent:.4f}" if 0 < spent < Decimal("0.01") else f"${spent:.2f}"
            line += tr("; {spent} spent so far", spent=shown)
        typer.echo(line)
    typer.echo("")
    typer.echo(tr("Change one: `questionme caps set monthly 20`"))
    typer.echo(tr("`none` turns the monthly or per-call cap off. docs/costs.md explains each."))


@app.command("set")
def set_cap(
    name: Annotated[
        str,
        typer.Argument(help="monthly, review, call, scheduled-review or reviews-per-day."),
    ],
    value: Annotated[str, typer.Argument(help="Dollars (such as 20 or 0.50), or a count.")],
) -> None:
    """Change one spend limit."""
    from pydantic import ValidationError

    from questionme.config.settings import SettingsError, save_settings
    from questionme.schedule.settings import ScheduleSettingsError, save_schedule_settings

    limit = LIMITS.get(name.strip().lower())
    if limit is None:
        raise typer.BadParameter(
            tr(
                "unknown limit {name}; choose one of: {names}",
                name=repr(name),
                names=list_sep().join(LIMITS),
            )
        )
    new = _parse(name, limit, value)
    base, settings, schedule = _load()
    try:
        if limit.file == "settings":
            spend = settings.spend.model_validate({**settings.spend.model_dump(), limit.field: new})
            save_settings(settings.model_copy(update={"spend": spend}), base)
        else:
            updated = schedule.model_validate({**schedule.model_dump(), limit.field: new})
            save_schedule_settings(updated, base)
    except (ValidationError, SettingsError, ScheduleSettingsError) as exc:
        typer.echo(tr("Not saved: {error}", error=exc), err=True)
        raise typer.Exit(2) from exc
    typer.echo(
        tr(
            "Saved: {name} is now {value} ({what}).",
            name=name.strip().lower(),
            value=_shown(limit, new),
            what=tr(limit.what),
        )
    )


def _parse(name: str, limit: Limit, value: str) -> Any:
    text = value.strip().lower().removeprefix("$")
    if text in ("none", "off"):
        if not limit.can_be_off:
            raise typer.BadParameter(tr("{name} cannot be turned off; give an amount", name=name))
        return None
    if limit.count:
        try:
            count = int(text)
        except ValueError:
            raise typer.BadParameter(tr("{name} takes a whole number", name=name)) from None
        if not 0 <= count <= 500:
            raise typer.BadParameter(tr("{name} takes 0 to 500", name=name))
        return count
    try:
        amount = Decimal(text)
    except InvalidOperation:
        amount = Decimal("NaN")
    if not amount.is_finite() or not 0 <= amount <= MAX_USD:
        raise typer.BadParameter(tr("{name} takes a dollar amount such as 2.50", name=name))
    return amount
