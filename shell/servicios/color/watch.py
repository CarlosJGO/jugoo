"""waywallen tells the wallpaper mode that the scene changed. It does not deliver pixels."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

WAYWALLEN_BUS = "org.waywallen.waywallen.Daemon"
WAYWALLEN_PATH = "/org/waywallen/waywallen/Daemon"
WAYWALLEN_INTERFACE = "org.waywallen.waywallen.Daemon1"


def wallpaper_id_from_changed(changed: dict[str, Any]) -> str | None:
    value = _as_text(changed.get("CurrentWallpaperId"))
    return value or None


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    unpack = getattr(value, "unpack", None)
    if callable(unpack):
        inner = unpack()
        if isinstance(inner, str):
            return inner.strip()
    get_string = getattr(value, "get_string", None)
    if callable(get_string):
        return str(get_string()).strip()
    return ""


class WaywallenWatch:
    """Session-bus listener. Failures leave the timer as the only trigger."""

    def __init__(self, on_change: Callable[[str], None]) -> None:
        self._on_change = on_change
        self._bus: Any = None
        self._signal_id = 0

    def start(self) -> None:
        import gi

        gi.require_version("Gio", "2.0")
        from gi.repository import Gio, GLib

        try:
            self._bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self._signal_id = self._bus.signal_subscribe(
                WAYWALLEN_BUS,
                "org.freedesktop.DBus.Properties",
                "PropertiesChanged",
                WAYWALLEN_PATH,
                None,
                Gio.DBusSignalFlags.NONE,
                self._on_signal,
                None,
            )
        except GLib.Error as error:
            print(f"Jugoo color: waywallen watch skipped: {error}")
            self._bus = None
            self._signal_id = 0

    def close(self) -> None:
        if self._bus is not None and self._signal_id:
            self._bus.signal_unsubscribe(self._signal_id)
        self._signal_id = 0
        self._bus = None

    def _on_signal(self, *_args: Any) -> None:
        parameters = _args[5] if len(_args) > 5 else None
        unpack = getattr(parameters, "unpack", None)
        if not callable(unpack):
            return
        try:
            _interface, changed, _invalidated = unpack()
        except (TypeError, ValueError):
            return
        if not isinstance(changed, dict):
            return
        wallpaper_id = wallpaper_id_from_changed(changed)
        if wallpaper_id:
            self._on_change(wallpaper_id)
