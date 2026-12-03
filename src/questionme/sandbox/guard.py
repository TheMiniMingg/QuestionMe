"""In-process guard for the sandbox worker: a Python audit hook that refuses network access,
new processes and file writes outside the scratch folder.

This is the second layer. The first is the operating system (a macOS sandbox profile, Linux
namespaces with read-only mounts, or a Docker container without a network); see
``isolation.py``. Audit hooks cannot be removed once installed, but native code can step
around them, so they are never the only barrier for untrusted code.
"""

from __future__ import annotations

import os
import sys
import threading
from collections.abc import Callable
from typing import Any

#: Events refused outright.
BLOCKED_EVENTS = frozenset(
    {
        "socket.__new__",
        "socket.connect",
        "socket.bind",
        "socket.sendto",
        "socket.sendmsg",
        "socket.getaddrinfo",
        "socket.gethostbyname",
        "socket.gethostbyaddr",
        "socket.getnameinfo",
        "subprocess.Popen",
        "os.system",
        "os.exec",
        "os.posix_spawn",
        "os.spawn",
        "os.fork",
        "os.forkpty",
        "os.startfile",
        "os.kill",
        "os.killpg",
        "pty.spawn",
        "webbrowser.open",
        "urllib.Request",
        "http.client.connect",
        "ftplib.connect",
        "smtplib.connect",
        "imaplib.open",
        "poplib.connect",
        "telnetlib.Telnet.open",
    }
)

#: Events whose first one or two arguments are paths that must lie inside scratch.
PATH_EVENTS: dict[str, tuple[int, ...]] = {
    "os.remove": (0,),
    "os.rmdir": (0,),
    "os.mkdir": (0,),
    "os.rename": (0, 1),
    "os.symlink": (0, 1),
    "os.link": (0, 1),
    "os.chmod": (0,),
    "os.chown": (0,),
    "os.chflags": (0,),
    "os.lchflags": (0,),
    "os.truncate": (0,),
    "os.utime": (0,),
    "os.setxattr": (0,),
    "os.removexattr": (0,),
    "shutil.rmtree": (0,),
    "shutil.move": (0, 1),
    "shutil.copyfile": (1,),
    "shutil.copytree": (1,),
    "shutil.make_archive": (0,),
    "sqlite3.connect": (0,),
}

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
_ALWAYS_WRITABLE = frozenset({os.devnull})


class SandboxViolation(PermissionError):
    """Raised inside the worker when code tries something the sandbox forbids."""


def _is_write(mode: Any, flags: Any) -> bool:
    if isinstance(mode, str) and any(c in mode for c in "wax+"):
        return True
    return isinstance(flags, int) and flags >= 0 and bool(flags & _WRITE_FLAGS)


def make_hook(scratch: str) -> Callable[[str, tuple[Any, ...]], None]:
    """Build the audit hook for a given scratch folder (resolved once, here)."""
    root = os.path.realpath(scratch)
    local = threading.local()

    def inside(path: Any) -> bool:
        if isinstance(path, int):
            return True  # an already-open descriptor; opening it was checked
        if isinstance(path, bytes):
            path = os.fsdecode(path)
        if not isinstance(path, str | os.PathLike):
            return False
        p = os.fspath(path)
        if p in _ALWAYS_WRITABLE:
            return True
        full = os.path.realpath(p)
        return full == root or full.startswith(root + os.sep)

    def hook(event: str, args: tuple[Any, ...]) -> None:
        if getattr(local, "busy", False):
            return
        local.busy = True
        try:
            if event in BLOCKED_EVENTS:
                raise SandboxViolation(f"sandbox: {event} is not allowed")
            if event == "open" and args:
                path = args[0]
                mode = args[1] if len(args) > 1 else None
                flags = args[2] if len(args) > 2 else None
                if path is not None and _is_write(mode, flags) and not inside(path):
                    raise SandboxViolation(f"sandbox: writing {path!r} outside scratch")
                return
            idx = PATH_EVENTS.get(event)
            if idx is not None:
                for k in idx:
                    if k < len(args) and not inside(args[k]):
                        raise SandboxViolation(f"sandbox: {event} on {args[k]!r} outside scratch")
        finally:
            local.busy = False

    return hook


def install(scratch: str) -> None:
    """Install the guard for the rest of this process's life (it cannot be removed)."""
    sys.addaudithook(make_hook(scratch))
