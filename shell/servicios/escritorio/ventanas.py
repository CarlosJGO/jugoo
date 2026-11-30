"""Bridge to the ``ventanas`` window manager helper (packaging/hyprland/ventanas.py)."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

from ...identity import project_root

WINDOW_ACTIONS = frozenset(
    {
        "focus",
        "minimize",
        "restore",
        "restore-all",
        "close",
        "max",
        "left",
        "right",
        "top-left",
        "top-right",
        "bottom-left",
        "bottom-right",
        "split2",
        "split4",
        "grid",
        "cascade",
    }
)


def _runtime_dir() -> Path:
    return Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")


def _script_path() -> Path:
    installed = Path.home() / ".config" / "hypr" / "scripts" / "ventanas.py"
    if installed.is_file():
        return installed
    return project_root() / "packaging" / "hyprland" / "ventanas.py"


def _write_to_daemon(line: str) -> bool:
    runtime = _runtime_dir()
    try:
        pid = int((runtime / "jugoo-ventanas.pid").read_text().strip())
        os.kill(pid, 0)
        fd = os.open(runtime / "jugoo-ventanas.fifo", os.O_WRONLY | os.O_NONBLOCK)
    except (OSError, ValueError):
        return False
    try:
        os.write(fd, line.encode())
    except OSError:
        return False
    finally:
        os.close(fd)
    return True


def send_window_action(action: str, address: str | None = None) -> bool:
    """Run a window action without blocking the caller."""
    if action not in WINDOW_ACTIONS:
        return False
    args = [action] + ([address] if address else [])
    if _write_to_daemon(" ".join(args) + "\n"):
        return True
    try:
        subprocess.Popen(
            [sys.executable, str(_script_path()), *args],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        return False
    return True
