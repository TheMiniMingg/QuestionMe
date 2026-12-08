"""The ``questionme`` command: a Typer app plus a command registry.

Commands are not listed here. Each module in ``questionme.interfaces.cli.commands`` that
defines ``register(app: typer.Typer) -> None`` is found and registered automatically, so
workstreams add commands by adding a module (``setup.py``, ``data.py``, ``review.py``...)
without editing this file. Other installed packages, such as the private
``questionme-mingstreet`` repo, can add commands through the ``questionme.cli`` entry-point
group, whose entries point at a ``register(app)`` function.

A command module must import quickly: keep heavy imports inside the command functions.
"""

from __future__ import annotations

import importlib
import pkgutil
import sys
from collections.abc import Callable, Iterable
from importlib.metadata import entry_points
from typing import cast

import typer

from questionme import __version__
from questionme.i18n import tr
from questionme.interfaces.cli import commands as _commands_pkg

ENTRY_POINT_GROUP = "questionme.cli"

Register = Callable[[typer.Typer], None]


def _version_callback(value: bool) -> None:
    if value:
        from questionme.onboarding.install import installed_from

        source = installed_from()
        # the source is a branch, tag or commit, or one of the phrases installed_from marks
        where = tr(" (installed from {source})", source=tr(source)) if source else ""
        typer.echo(f"questionme {__version__}{where}")
        raise typer.Exit()


def builtin_registrars() -> list[tuple[str, Register]]:
    """``(module name, register)`` for every module in the commands package, sorted."""
    found: list[tuple[str, Register]] = []
    for info in sorted(pkgutil.iter_modules(_commands_pkg.__path__), key=lambda i: i.name):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{_commands_pkg.__name__}.{info.name}")
        register = getattr(module, "register", None)
        if callable(register):
            found.append((module.__name__, cast(Register, register)))
    return found


def plugin_registrars() -> list[tuple[str, Register]]:
    """Registrars from the ``questionme.cli`` entry-point group of installed packages."""
    found: list[tuple[str, Register]] = []
    for ep in entry_points(group=ENTRY_POINT_GROUP):
        try:
            register = ep.load()
        except Exception as exc:  # a broken plugin must not break the CLI
            typer.echo(
                tr(
                    "warning: could not load CLI plugin {name}: {error}",
                    name=repr(ep.name),
                    error=exc,
                ),
                err=True,
            )
            continue
        if not callable(register):
            typer.echo(
                tr("warning: CLI plugin {name} is not callable; skipped", name=repr(ep.name)),
                err=True,
            )
            continue
        found.append((f"plugin:{ep.name}", cast(Register, register)))
    return found


#: How ``questionme --help`` groups its commands, the everyday ones first (check finding
#: L3: modules register alphabetically, which put export, import and bundle at the top).
#: A command not named here (an add-on's) goes under "More".
HELP_PANELS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "Start here",
        ("setup", "review", "questions", "respond", "open", "watch", "unwatch", "allow"),
    ),
    (
        "Check and change how it runs",
        (
            "doctor", "pause", "resume", "caps", "costs", "models", "exams", "planted", "settings",
            "packs", "thresholds", "schedule", "hook", "trades",
        ),
    ),
    (
        "What it found and learned",
        (
            "reviews", "show", "export-questions", "digest", "problem", "stats", "learning",
            "replay",
        ),
    ),
    (
        "Your data",
        ("backup", "export", "import", "bundle", "delete", "info", "uninstall"),
    ),
    ("More", ("web", "mcp", "examples", "pr-check")),
)  # fmt: skip


def _arrange_help(app: typer.Typer) -> None:
    """Order the commands and give each its panel in ``--help`` (see ``HELP_PANELS``)."""
    order = {name: i for i, (_, names) in enumerate(HELP_PANELS) for name in names}
    rank = {name: n for n, name in enumerate(n for _, names in HELP_PANELS for n in names)}
    panel = {name: title for title, names in HELP_PANELS for name in names}
    last = len(HELP_PANELS)

    def key(name: str | None) -> tuple[int, int]:
        return (order.get(name or "", last), rank.get(name or "", len(rank)))

    def command_name(info: typer.models.CommandInfo) -> str | None:
        if info.name:
            return info.name
        callback = info.callback
        return callback.__name__.replace("_", "-") if callback else None

    app.registered_commands.sort(key=lambda info: key(command_name(info)))
    app.registered_groups.sort(key=lambda info: key(info.name))
    for info in app.registered_commands:
        info.rich_help_panel = panel.get(command_name(info) or "", "More")
    for group in app.registered_groups:
        group.rich_help_panel = panel.get(group.name or "", "More")


def build_app(extra: Iterable[tuple[str, Register]] = (), *, plugins: bool = True) -> typer.Typer:
    """Create the CLI app with every registered command."""
    app = typer.Typer(
        name="questionme",
        help="Asks the questions you have not considered. Read-only; never trades or edits.",
        no_args_is_help=True,
        add_completion=False,
        pretty_exceptions_show_locals=False,  # locals could hold private data
    )

    @app.callback()
    def _root(  # pyright: ignore[reportUnusedFunction]
        version: bool = typer.Option(
            False,
            "--version",
            callback=_version_callback,
            is_eager=True,
            help="Show the version and exit.",
        ),
    ) -> None:
        """QuestionMe command line."""
        from questionme.i18n import set_language

        set_language(None)  # QUESTIONME_LANG, else the saved language, for this command

    for _name, register in builtin_registrars():
        register(app)
    for name, register in [*(plugin_registrars() if plugins else []), *extra]:
        try:
            register(app)
        except Exception as exc:  # a broken plugin must not break the CLI
            typer.echo(
                tr(
                    "warning: could not register CLI commands from {name}: {error}",
                    name=name,
                    error=exc,
                ),
                err=True,
            )
    _arrange_help(app)
    return app


def main(argv: list[str] | None = None) -> None:
    """Console-script entry point.

    A data folder that cannot be used is a setup problem with its own clear message, so it
    is printed as that message, not as a traceback, from whichever command met it.
    """
    from questionme.config.paths import DataFolderError, UnsafeLocationError

    app = build_app()
    try:
        app(args=argv if argv is not None else sys.argv[1:], prog_name="questionme")
    except (UnsafeLocationError, DataFolderError) as exc:
        typer.echo(tr("error: {error}", error=exc), err=True)
        raise SystemExit(2) from None


if __name__ == "__main__":  # pragma: no cover
    main()
