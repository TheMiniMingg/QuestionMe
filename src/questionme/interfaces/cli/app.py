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
from questionme.interfaces.cli import commands as _commands_pkg

ENTRY_POINT_GROUP = "questionme.cli"

Register = Callable[[typer.Typer], None]


def _version_callback(value: bool) -> None:
    if value:
        from questionme.onboarding.install import installed_from

        source = installed_from()
        typer.echo(f"questionme {__version__}" + (f" (installed from {source})" if source else ""))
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
            typer.echo(f"warning: could not load CLI plugin {ep.name!r}: {exc}", err=True)
            continue
        if not callable(register):
            typer.echo(f"warning: CLI plugin {ep.name!r} is not callable; skipped", err=True)
            continue
        found.append((f"plugin:{ep.name}", cast(Register, register)))
    return found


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

    for _name, register in builtin_registrars():
        register(app)
    for name, register in [*(plugin_registrars() if plugins else []), *extra]:
        try:
            register(app)
        except Exception as exc:  # a broken plugin must not break the CLI
            typer.echo(f"warning: could not register CLI commands from {name}: {exc}", err=True)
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
        typer.echo(f"error: {exc}", err=True)
        raise SystemExit(2) from None


if __name__ == "__main__":  # pragma: no cover
    main()
