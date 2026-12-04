"""One exam run at a time.

Exams make a few hundred model calls. Two runs at once (one started by setup or the Mac
app, another by hand) would take every exam twice and pay twice, so ``questionme exams
run`` holds a lock in the data folder while it works, and ``app-state`` reads it to show
that exams are running.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
from collections.abc import Iterator
from pathlib import Path

LOCK_FILENAME = "exams.lock"


@contextlib.contextmanager
def exams_lock(base: Path) -> Iterator[bool]:
    """Holds the lock while the block runs; yields False when another run holds it."""
    base.mkdir(parents=True, exist_ok=True)
    fd = os.open(base / LOCK_FILENAME, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def exams_running(base: Path) -> bool:
    """Whether an exam run holds the lock now."""
    if not (base / LOCK_FILENAME).exists():
        return False
    with exams_lock(base) as free:
        return not free
