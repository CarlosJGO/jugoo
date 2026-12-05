"""Runtime paths for the Qt center bridge (no toolkit imports)."""

from __future__ import annotations

from pathlib import Path

from ...runtime_paths import xdg_runtime_dir

SOCKET_NAME = "qt-center.sock"
PID_NAME = "qt-center.pid"


def qt_center_socket_path() -> Path:
    return xdg_runtime_dir() / SOCKET_NAME


def qt_center_pid_path() -> Path:
    return xdg_runtime_dir() / PID_NAME
