"""Which special workspace is open on each monitor, straight from Hyprland.

The host knows it too, but later: it asks Hyprland several things first. What is
drawn over the change (ClawWindow.qml) has to start with it.
"""

from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtNetwork import QLocalSocket

from .crono import hyprctl

_AGAIN_MS = 3000


def events_socket() -> Path | None:
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    return Path(runtime) / "hypr" / signature / ".socket2.sock" if signature and runtime else None


class Especial(QObject):
    """``changed(name, monitor, open)``; closing tells which one was open."""

    changed = pyqtSignal(str, str, bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._open: dict[str, str] = {}
        self._rest = b""
        self._claw = False
        self._socket = QLocalSocket(self)
        self._socket.readyRead.connect(lambda: self.feed(bytes(self._socket.readAll())))
        self._socket.connected.connect(self._tell)
        self._again = QTimer(self)
        self._again.setSingleShot(True)
        self._again.setInterval(_AGAIN_MS)
        self._again.timeout.connect(self.start)
        self._socket.disconnected.connect(self._again.start)
        self._socket.errorOccurred.connect(lambda _error: self._again.start())

    def start(self) -> None:
        path = events_socket()
        if path is not None:
            self._rest = b""
            self._socket.abort()
            self._again.stop()
            self._socket.connectToServer(str(path), QLocalSocket.OpenModeFlag.ReadOnly)

    def claw(self, drawn: bool) -> None:
        """Hyprland holds the scratch workspace back only if something is drawn over it."""
        self._claw = drawn
        self._tell()

    def _tell(self) -> None:
        # Nothing before ``start``: a test must not touch the Hyprland of the user.
        if self._socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
            hyprctl("eval", f"JUGOO_CLAW = {str(self._claw).lower()}")

    def close(self) -> None:
        self.claw(False)
        self._socket.blockSignals(True)
        self._again.stop()
        self._socket.abort()

    def feed(self, data: bytes) -> None:
        *lines, self._rest = (self._rest + data).split(b"\n")
        for line in lines:
            if line.startswith(b"activespecial>>"):
                name, _, monitor = line[15:].decode("utf-8", errors="replace").rpartition(",")
                self._set(monitor, name.removeprefix("special:"))
            elif line.startswith(b"configreloaded"):
                self._tell()  # its variables are gone

    def _set(self, monitor: str, name: str) -> None:
        before = self._open.get(monitor, "")
        self._open[monitor] = name
        if name == before:
            return
        # From one to another there is only what the new one does.
        self.changed.emit(name or before, monitor, bool(name))
