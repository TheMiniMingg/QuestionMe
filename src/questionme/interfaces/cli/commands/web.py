"""``questionme web`` and ``questionme open``: the optional local web page.

``questionme web`` runs the page in the foreground. ``questionme open`` opens the page in
your browser and returns at once: it reuses a page that is already running, or starts one
in the background that stops by itself after 30 minutes without use. A notification click
runs ``questionme open``, so a question is one click away from its tap buttons.
"""

from __future__ import annotations

from typing import Annotated

import typer

#: A page started by ``questionme open`` stops after this long without a request.
OPEN_IDLE_SECONDS = 1800


def register(app: typer.Typer) -> None:
    app.command("web")(web)
    app.command("open")(open_page)


def web(
    port: Annotated[int, typer.Option(min=0, max=65535, help="Port (default: a free one).")] = 0,
    open_browser: Annotated[
        bool, typer.Option("--open/--no-open", help="Open the page in your browser.")
    ] = True,
    idle_exit: Annotated[
        int,
        typer.Option(
            "--idle-exit",
            min=0,
            help="Stop after this many seconds without a request (0: run until Ctrl+C).",
        ),
    ] = 0,
) -> None:
    """Read your questions and respond in a browser, on this computer only."""
    import contextlib
    import webbrowser

    from questionme.interfaces.web import clear_state, make_server, serve_until_idle, write_state

    server, app, url = make_server("127.0.0.1", port)
    typer.echo("QuestionMe web page, on this computer only. Open this link (it holds your")
    typer.echo(f"session, so do not share it):\n\n  {url}\n\nPress Ctrl+C to stop.")
    # If this fails, `questionme open` starts another page instead of reusing this one.
    with contextlib.suppress(OSError):
        write_state(url)
    if open_browser:
        webbrowser.open(url)
    try:
        serve_until_idle(server, app, idle_exit or None)
    except KeyboardInterrupt:
        typer.echo("\nStopped.")
    finally:
        server.server_close()
        clear_state()


def open_page() -> None:
    """Open your questions in the browser (starts the page in the background if needed)."""
    import subprocess
    import webbrowser

    from questionme.interfaces.web import running_url

    url = running_url()
    if url is not None:
        webbrowser.open(url)
        typer.echo("Opened the QuestionMe page.")
        return
    argv = [*questionme_argv(), "web", "--open", "--idle-exit", str(OPEN_IDLE_SECONDS)]
    subprocess.Popen(  # noqa: S603 - our own program, fixed arguments
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,  # outlives this command and the click that ran it
        close_fds=True,
    )
    typer.echo("Opening the QuestionMe page (it stops by itself after 30 minutes unused).")


def questionme_argv() -> list[str]:
    """How to run this same QuestionMe again: its script beside this Python, else -m."""
    import sys
    from pathlib import Path

    script = Path(sys.executable).parent / "questionme"
    if script.is_file():
        return [str(script)]
    return [sys.executable, "-m", "questionme"]
