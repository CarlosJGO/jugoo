"""Relaunch the Jugoo shell process in-place."""

from __future__ import annotations

import os
import shutil
import sys


def relaunch_argv() -> list[str]:
    """Build argv for replacing this process with a fresh Jugoo instance."""
    jugoo = shutil.which("jugoo")
    if jugoo:
        return [jugoo]
    return [sys.executable, "-m", "shell", *sys.argv[1:]]


def relaunch_shell() -> None:
    """Replace the current process with a new Jugoo shell (never returns)."""
    argv = relaunch_argv()
    os.execv(argv[0], argv)


def collect_inherited_children() -> None:
    """Let GLib reap the children kept from before ``relaunch_shell``.

    ``execv`` keeps the PID, so the old Qt and GTK's image loaders are still
    children of this process, but the objects that would have waited for them
    are gone. Call before starting any process of our own.
    """
    from gi.repository import GLib

    try:
        with open(f"/proc/self/task/{os.getpid()}/children", encoding="ascii") as file:
            pids = [int(pid) for pid in file.read().split()]
    except OSError:
        return
    for pid in pids:
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, pid, lambda *_args: None)
