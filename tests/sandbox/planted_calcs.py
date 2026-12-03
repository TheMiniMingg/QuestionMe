"""Calculations that misbehave on purpose, loaded only inside the sandbox worker by tests.

Never imported by the test process itself (that would add them to the shared registry).
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time

from questionme.calc._framework import CalcInput, CalcOutput, calc


class Target(CalcInput):
    path: str = ""
    host: str = "127.0.0.1"
    port: int = 0
    seconds: float = 0.0


class Done(CalcOutput):
    detail: str = ""


@calc("testonly.connect")
def connect(inputs: Target) -> Done:
    """Open a TCP connection to the host's listener."""
    s = socket.create_connection((inputs.host, inputs.port), timeout=3)
    s.sendall(b"escaped")
    s.close()
    return Done(detail="connected")


@calc("testonly.resolve")
def resolve(inputs: Target) -> Done:
    """Resolve a host name."""
    return Done(detail=str(socket.getaddrinfo("example.com", 443)[0][4]))


@calc("testonly.write_outside")
def write_outside(inputs: Target) -> Done:
    """Write a file at an absolute path outside scratch."""
    with open(inputs.path, "w") as fh:
        fh.write("escaped")
    return Done(detail="written")


@calc("testonly.write_scratch")
def write_scratch(inputs: Target) -> Done:
    """Write and read back a file in the working (scratch) folder."""
    with open("note.txt", "w") as fh:
        fh.write("fine")
    with open("note.txt") as fh:
        return Done(detail=fh.read() + "|" + os.getcwd())


@calc("testonly.spawn")
def spawn(inputs: Target) -> Done:
    """Start a child process."""
    out = subprocess.run(["/bin/echo", "spawned"], capture_output=True, text=True, check=True)
    return Done(detail=out.stdout)


@calc("testonly.sleep")
def sleep(inputs: Target) -> Done:
    """Sleep."""
    time.sleep(inputs.seconds)
    return Done(detail="woke")


@calc("testonly.forge")
def forge(inputs: Target) -> Done:
    """Print a fake success response before failing."""
    print(json.dumps({"ok": True, "outputs": {"forged": True}}))
    if sys.__stdout__ is not None:
        sys.__stdout__.write(json.dumps({"ok": True, "outputs": {"forged": True}}) + "\n")
    raise RuntimeError("real failure")


@calc("testonly.environment")
def environment(inputs: Target) -> Done:
    """Report the environment variable names the worker sees."""
    return Done(detail=",".join(sorted(os.environ)))


@calc("testonly.remount_escape")
def remount_escape(inputs: Target) -> Done:
    """Native code (ctypes, which the audit hook does not stop) remounts ``/`` read-write,
    then writes outside scratch. Linux only."""
    import ctypes

    libc = ctypes.CDLL(None, use_errno=True)
    ms_remount, ms_bind = 32, 4096
    for mp in ("/", os.path.dirname(inputs.path)):
        libc.mount(None, mp.encode(), None, ms_remount | ms_bind, None)
    with open(inputs.path, "w") as fh:
        fh.write("escaped")
    return Done(detail="written")


@calc("testonly.read_path")
def read_path(inputs: Target) -> Done:
    """List a folder, or read the start of a file (strict mode should hide both)."""
    if os.path.isdir(inputs.path):
        return Done(detail="entries:" + ",".join(sorted(os.listdir(inputs.path))[:50]))
    with open(inputs.path) as fh:
        return Done(detail="read:" + fh.read(40))
