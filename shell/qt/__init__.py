"""Qt/QML central menu process and GTK host bridge (Task 12).

Toolkit-agnostic protocol lives in ``shell.qt.bridge``. The GTK shell hosts the
socket server; the Qt process is a separate UI that never owns services.
"""

from __future__ import annotations

__all__ = ("qml_dir",)


def qml_dir():
    from pathlib import Path

    return Path(__file__).resolve().parent / "qml"
