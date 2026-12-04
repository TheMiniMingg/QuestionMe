"""``questionme web`` and ``questionme open``: the optional local web page.

``questionme web`` runs the page in the foreground. ``questionme open`` opens the page in
your browser and returns at once: it reuses a page that is already running, or starts one
in the background that stops by itself after 30 minutes without use. A notification click
runs ``questionme open``, so a question is one click away from its tap buttons.
"""

from __future__ import annotations

from typing import Annotated

import typer

from questionme.i18n import tr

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

    try:
        server, app, url = make_server("127.0.0.1", port)
    except OSError as exc:  # the port is taken (often by another `questionme web`)
        typer.echo(
            tr(
                "Cannot listen on port {port} ({error}). Pick another with --port, leave "
                "--port out for a free one, or reuse a running page with `questionme open`.",
                port=port,
                error=exc.strerror or type(exc).__name__,
            ),
            err=True,
        )
        raise typer.Exit(code=2) from exc
    typer.echo(
        tr(
            "QuestionMe web page, on this computer only. Open this link (it holds your "
            "session, so do not share it):"
        )
    )
    typer.echo(f"\n  {url}\n\n" + tr("Press Ctrl+C to stop."))
    # If this fails, `questionme open` starts another page instead of reusing this one.
    with contextlib.suppress(OSError):
        write_state(url)
    if open_browser:
        webbrowser.open(url)
    try:
        serve_until_idle(server, app, idle_exit or None)
    except KeyboardInterrupt:
        typer.echo("\n" + tr("Stopped."))
    finally:
        server.server_close()
        clear_state()


#: How long ``questionme open`` waits for a background page's link when it must print it.
LINK_WAIT_SECONDS = 10.0


def _has_browser() -> bool:
    import webbrowser

    try:
        webbrowser.get()
    except webbrowser.Error:
        return False
    return True


def _print_link(url: str) -> None:
    typer.echo(
        tr(
            "No browser was found here. Open this link in one on this computer (it holds your "
            "session, so do not share it):"
        )
        + f"\n\n  {url}"
    )


def open_page() -> None:
    """Open your questions in the browser (starts the page in the background if needed)."""
    import subprocess
    import time
    import webbrowser

    from questionme.interfaces.web import running_url

    url = running_url()
    if url is not None:
        if webbrowser.open(url):
            typer.echo(tr("Opened the QuestionMe page."))
        else:
            _print_link(url)
        return
    from questionme.onboarding.install import questionme_argv

    argv = [*questionme_argv(), "web", "--open", "--idle-exit", str(OPEN_IDLE_SECONDS)]
    subprocess.Popen(  # noqa: S603 - our own program, fixed arguments
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,  # outlives this command and the click that ran it
        close_fds=True,
    )
    typer.echo(tr("Opening the QuestionMe page (it stops by itself after 30 minutes unused)."))
    if _has_browser():
        return
    # No browser (a server, an SSH session): nothing would open, so print the link.
    deadline = time.monotonic() + LINK_WAIT_SECONDS
    while time.monotonic() < deadline:
        url = running_url()
        if url is not None:
            _print_link(url)
            return
        time.sleep(0.2)
    typer.echo(tr("The page did not start in time; run `questionme web` to start it here."))
