"""``questionme settings``: language, theme, font, text size and spacing, and how reviews
you start run.

The display settings are the web page's Settings (``questionme open``, then Settings), kept
in ``settings.json`` under ``display``; the review ones are under ``review``::

    questionme settings                      # show them
    questionme settings set language zh-CN   # 简体中文
    questionme settings set font-size 17
    questionme settings reset font-size      # one back to its default (or all, with no name)
    questionme settings set preview off      # start reviews without the preview
    questionme settings set published-exams off  # count only exams you took yourself
    questionme settings set skip-files "node_modules/*, *.ipynb"
"""

from __future__ import annotations

import json
from typing import Annotated, Any

import typer

from questionme.i18n import N_
from questionme.interfaces.cli.commands import json_in_english

app = typer.Typer(
    help=(
        "Language, look, the review preview and what reviews leave out.\n\n"
        "Language, theme, font, text size and spacing are also on the web page's Settings."
    ),
    no_args_is_help=False,
    invoke_without_command=True,
)


def register(root: typer.Typer) -> None:
    root.add_typer(app, name="settings")


#: What each setting accepts, for ``show`` and error messages.
CHOICES: dict[str, str] = {
    "language": "en, zh-CN",
    "question-language": "auto, en, zh-CN",
    "theme": "system, light, dark",
    "font": "system, serif, rounded, legible, mono, custom",
    "custom-font": N_(
        "a font name, such as Avenir Next or LXGW WenKai (letters, digits, spaces and "
        ". - + & ' only)"
    ),
    "font-size": N_("12 to 24"),
    "line-height": N_("1.2 to 2.4"),
    "density": "comfortable, compact",
    "width": "narrow, normal, wide, full",
    "high-contrast": "on, off",
    "expand-details": "on, off",
    "editor": "vscode, cursor, none",
}


#: Review settings (``settings.review``) and what each accepts.
REVIEW_CHOICES: dict[str, str] = {
    "preview": "on, off",
    "skip-domains": N_("topics, comma-separated (a slug, number or pack id), or none"),
    "skip-files": N_("file patterns, comma-separated (such as node_modules/*), or none"),
    "published-exams": "on, off",
}
REVIEW_FIELDS = {
    "preview": "preview",
    "skip-domains": "skip_domains",
    "skip-files": "skip_paths",
    "published-exams": "published_exams",
}
#: Review settings that are switches.
REVIEW_SWITCHES = ("preview", "published-exams")


def _review_shown(review: Any, key: str) -> str:
    value = getattr(review, REVIEW_FIELDS[key])
    if isinstance(value, list):
        return ", ".join(str(getattr(v, "value", v)) for v in value) or "-"
    return _shown(value)


def _print_review(review: Any) -> None:
    from questionme.i18n import pad, tr

    for key in REVIEW_CHOICES:
        typer.echo(f"  {key:<18} {pad(_review_shown(review, key), 24)} [{tr(REVIEW_CHOICES[key])}]")


def _parse_review(key: str, value: str) -> object:
    from questionme.i18n import tr
    from questionme.review.scope import ScopeError, resolve_domains

    text = value.strip()
    if key in REVIEW_SWITCHES:
        word = text.lower()
        if word in ("on", "true", "yes", "1"):
            return True
        if word in ("off", "false", "no", "0"):
            return False
        raise typer.BadParameter(tr("{name} takes {choices}.", name=key, choices="on, off"))
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if [p.lower() for p in parts] in ([], ["none"]):
        return []
    if key == "skip-domains":
        try:
            return resolve_domains(parts)
        except ScopeError as exc:
            raise typer.BadParameter(str(exc)) from exc
    return parts


def _save_review(settings: Any, key: str, value: object) -> Any:
    from questionme.config.settings import ReviewDefaults, SettingsError, save_settings

    try:
        new = ReviewDefaults.model_validate(
            {**settings.review.model_dump(), REVIEW_FIELDS[key]: value}
        )
        save_settings(settings.model_copy(update={"review": new}))
    except (SettingsError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    return new


def _load() -> Any:
    from questionme.config.settings import SettingsError, load_settings

    try:
        return load_settings()
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc


def _shown(value: object) -> str:
    if isinstance(value, bool):
        from questionme.i18n import tr

        return tr("on") if value else tr("off")
    if value is None:
        return "-"
    return str(getattr(value, "value", value))


def _print(display: Any) -> None:
    from questionme.config.display import SETTING_KEYS
    from questionme.i18n import LANGUAGES, pad, tr

    for key, field in SETTING_KEYS.items():
        value = getattr(display, field)
        shown = _shown(value)
        if field == "language":
            shown = f"{value} ({LANGUAGES[value]})"
        typer.echo(f"  {key:<18} {pad(shown, 24)} [{tr(CHOICES[key])}]")


@app.callback()
def main(ctx: typer.Context) -> None:
    """Show the display settings (and change them with `set` and `reset`)."""
    if ctx.invoked_subcommand is None:
        show()


@app.command("show")
def show(as_json: Annotated[bool, typer.Option("--json", help="Print JSON.")] = False) -> None:
    """Show the language and display settings."""
    json_in_english(as_json)
    from questionme.config.settings import settings_path
    from questionme.i18n import tr

    settings = _load()
    display = settings.display
    if as_json:
        payload = display.model_dump(mode="json")
        payload["review"] = settings.review.model_dump(mode="json")
        typer.echo(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    typer.echo(tr("Display settings ({path}):", path=settings_path()))
    _print(display)
    typer.echo("\n" + tr("Reviews you start:"))
    _print_review(settings.review)
    typer.echo(
        "\n"
        + tr(
            "Change one with `questionme settings set <name> <value>`, or on the web page "
            "(`questionme open`, then Settings)."
        )
    )


@app.command("set")
def set_(
    name: Annotated[str, typer.Argument(help="Which setting, such as language or font-size.")],
    value: Annotated[str, typer.Argument(help="Its new value.")],
) -> None:
    """Change one display setting."""
    from questionme.config.display import SETTING_KEYS, parse_value, with_changes
    from questionme.config.settings import SettingsError, save_settings
    from questionme.i18n import set_language, tr

    key = name.strip().lower().replace("_", "-")
    if key in REVIEW_CHOICES:
        review = _save_review(_load(), key, _parse_review(key, value))
        typer.echo(tr("Saved: {name} = {value}", name=key, value=_review_shown(review, key)))
        return
    if key not in SETTING_KEYS:
        raise typer.BadParameter(
            tr("unknown setting {name}; choose one of: {names}", name=repr(name),
               names=", ".join([*SETTING_KEYS, *REVIEW_CHOICES]))
        )  # fmt: skip
    field = SETTING_KEYS[key]
    settings = _load()
    try:
        new = with_changes(settings.display, {field: parse_value(field, value)})
    except ValueError:
        raise typer.BadParameter(
            tr("{name} takes {choices}.", name=key, choices=tr(CHOICES[key]))
        ) from None
    if field == "custom_font" and new.custom_font and new.font.value != "custom":
        new = with_changes(new, {"font": "custom"})
    try:
        save_settings(settings.model_copy(update={"display": new}))
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    set_language(None)  # the new language, unless QUESTIONME_LANG overrides it
    typer.echo(tr("Saved: {name} = {value}", name=key, value=_shown(getattr(new, field))))


@app.command("reset")
def reset(
    name: Annotated[
        str | None, typer.Argument(help="One setting to reset (default: all but language).")
    ] = None,
) -> None:
    """Put display settings back to their defaults (your language is kept unless named)."""
    from questionme.config.display import SETTING_KEYS, DisplaySettings
    from questionme.config.settings import SettingsError, save_settings
    from questionme.i18n import set_language, tr

    settings = _load()
    defaults = DisplaySettings()
    if name is None:
        new = DisplaySettings(language=settings.display.language)
    else:
        key = name.strip().lower().replace("_", "-")
        if key in REVIEW_CHOICES:
            from questionme.config.settings import ReviewDefaults

            field = REVIEW_FIELDS[key]
            review = _save_review(settings, key, getattr(ReviewDefaults(), field))
            typer.echo(tr("Saved: {name} = {value}", name=key, value=_review_shown(review, key)))
            return
        if key not in SETTING_KEYS:
            raise typer.BadParameter(
                tr("unknown setting {name}; choose one of: {names}", name=repr(name),
                   names=", ".join([*SETTING_KEYS, *REVIEW_CHOICES]))
            )  # fmt: skip
        field = SETTING_KEYS[key]
        new = settings.display.model_copy(update={field: getattr(defaults, field)})
    try:
        save_settings(settings.model_copy(update={"display": new}))
    except SettingsError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    set_language(None)  # the new language, unless QUESTIONME_LANG overrides it
    typer.echo(tr("Display settings are back to the defaults.") if name is None else tr("Saved."))
    _print(new)
