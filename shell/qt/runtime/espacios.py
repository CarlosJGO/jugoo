"""The workspaces that open in their own way, straight from Hyprland.

The host knows about them too, but later: it asks Hyprland several things first.
What is drawn over the change (SpaceWindow.qml) has to start with it.
"""

from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtNetwork import QLocalSocket

# The normal ones that open in their own way; jugoo_windowrules.lua has them too.
OWN = ("gaming", "Musica")
_AGAIN_MS = 3000


def hyprland_dir() -> Path | None:
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    return Path(runtime) / "hypr" / signature if signature and runtime else None


class Espacios(QObject):
    """``changed(name, monitor, open)``: a special workspace (without its
    ``special:``) or one of ``OWN``; closing tells which one was open."""

    changed = pyqtSignal(str, str, bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._special: dict[str, str] = {}
        self._normal: dict[str, str] = {}
        self._monitor = ""  # the focused one: ``workspace`` does not say it
        self._rest = b""
        self._drawn = False
        self._events = QLocalSocket(self)
        self._events.readyRead.connect(lambda: self.feed(bytes(self._events.readAll())))
        self._events.connected.connect(self._tell)
        self._again = QTimer(self)
        self._again.setSingleShot(True)
        self._again.setInterval(_AGAIN_MS)
        self._again.timeout.connect(self.start)
        self._events.disconnected.connect(self._again.start)
        self._events.errorOccurred.connect(lambda _error: self._again.start())

    def start(self) -> None:
        folder = hyprland_dir()
        if folder is not None:
            self._rest = b""
            self._events.abort()
            self._again.stop()
            self._events.connectToServer(str(folder / ".socket2.sock"), QLocalSocket.OpenModeFlag.ReadOnly)

    def drawn(self, on: bool) -> None:
        """Hyprland holds those changes back only if something is drawn over them."""
        self._drawn = on
        self._tell()

    def change_now(self) -> None:
        self._eval("if JUGOO_SPACE_NOW then JUGOO_SPACE_NOW() end")

    def _tell(self) -> None:
        self._eval(f"JUGOO_SPACES = {str(self._drawn).lower()}")

    def _eval(self, lua: str) -> None:
        # Nothing before ``start``: a test must not touch the Hyprland of the user.
        if self._events.state() == QLocalSocket.LocalSocketState.ConnectedState:
            self._send(b"/eval " + lua.encode())

    def _send(self, command: bytes) -> None:
        # Not through ``hyprctl``: starting a process takes a whole frame.
        order = QLocalSocket(self)
        order.connected.connect(lambda: order.write(command))
        order.disconnected.connect(order.deleteLater)
        order.errorOccurred.connect(lambda _error: order.deleteLater())
        order.connectToServer(str(hyprland_dir() / ".socket.sock"))

    def close(self) -> None:
        self.drawn(False)
        self._events.blockSignals(True)
        self._again.stop()
        self._events.abort()

    def feed(self, data: bytes) -> None:
        *lines, self._rest = (self._rest + data).split(b"\n")
        for line in lines:
            event, _, payload = line.partition(b">>")
            if event not in (b"activespecial", b"workspace", b"focusedmon", b"configreloaded"):
                continue
            text = payload.decode("utf-8", errors="replace")
            if event == b"activespecial":
                name, _, monitor = text.rpartition(",")
                self._set_special(monitor, name.removeprefix("special:"))
            elif event == b"workspace":
                self._set_normal(text)
            elif event == b"focusedmon":
                self._monitor, _, name = text.partition(",")
                self._normal[self._monitor] = name  # it was already there
            else:
                self._tell()  # its variables are gone

    def _set_special(self, monitor: str, name: str) -> None:
        before = self._special.get(monitor, "")
        self._special[monitor] = name
        if name != before:
            # From one to another there is only what the new one does.
            self.changed.emit(name or before, monitor, bool(name))

    def _set_normal(self, name: str) -> None:
        before = self._normal.get(self._monitor, "")
        self._normal[self._monitor] = name
        if name == before:
            return
        # From one to another there is only what the new one does.
        if name in OWN:
            self.changed.emit(name, self._monitor, True)
        elif before in OWN:
            self.changed.emit(before, self._monitor, False)
