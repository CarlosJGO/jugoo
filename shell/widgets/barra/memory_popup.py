"""Memory breakdown popup of the RAM block."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import Gtk

from ...popup_handle import hide_popup, present_popup
from ...popup_spawn import publish_popup_spawn
from ...servicios.sistema.system import SystemStats
from ...ui import shell_label
from ...ui.starfield import install_starfield, resolve_event_bus
from ...window_identity import (
    TITLE_MEMORY_POPUP,
    BarAnchor,
    configure_passive_popup,
    configure_toplevel,
    position_popup_below_anchor,
    register_shell_popup,
    schedule_popup_position,
)

BYTES_PER_GIB = 1024**3
UNKNOWN_VALUE = "--"


def _format_bytes(value: int | None) -> str:
    if value is None:
        return UNKNOWN_VALUE
    if value < 1024**2:
        return f"{value / 1024:.0f} KB"
    if value < BYTES_PER_GIB:
        return f"{value / 1024**2:.0f} MB"
    return f"{value / BYTES_PER_GIB:.1f} GB"


class MemoryPopup(Gtk.Window):
    """Read-only memory breakdown anchored to the compact RAM indicator."""

    def __init__(self, shell_window: object) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self._anchor: BarAnchor | None = None
        self.set_name("shell-memory-popup")
        register_shell_popup(self, shell_window)
        configure_toplevel(self, title=TITLE_MEMORY_POPUP)
        configure_passive_popup(self)

        self._rows: dict[str, Gtk.Label] = {}
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        content.get_style_context().add_class("memory-popup-content")
        title = shell_label("RAM", role="title", css_classes=("memory-popup-title",))
        content.pack_start(title, False, False, 0)
        self._zram_rows: list[Gtk.Box] = []
        for key, label in (
            ("applications", "Apps"),
            ("cache", "Caché"),
            ("free", "Libre"),
            ("available", "Disponible"),
            ("total", "Total"),
            ("zram_data", "ZRAM datos"),
            ("zram_compressed", "Comprimida"),
            ("zram_physical", "Física"),
        ):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
            row.get_style_context().add_class("memory-popup-row")
            row.pack_start(shell_label(label, role="muted"), False, False, 0)
            value = shell_label(UNKNOWN_VALUE, role="body", xalign=1.0)
            value.set_hexpand(True)
            row.pack_start(value, True, True, 0)
            content.pack_start(row, False, False, 0)
            self._rows[key] = value
            if key.startswith("zram_"):
                self._zram_rows.append(row)
        install_starfield(
            self,
            content,
            resolve_event_bus(shell_window),
        )

    def open_for(self, anchor: BarAnchor, stats: SystemStats) -> None:
        self._anchor = anchor
        memory = stats.memory
        values = {
            "cache": memory.cache_bytes,
            "free": memory.free_bytes,
            "available": memory.available_bytes,
            "total": memory.total_bytes,
            "zram_data": memory.zram_data_bytes,
            "zram_compressed": memory.zram_compressed_bytes,
            "zram_physical": memory.zram_physical_bytes,
        }
        for key, value in values.items():
            self._rows[key].set_text(_format_bytes(value))
        has_zram = memory.zram_data_bytes is not None
        for row in self._zram_rows:
            row.set_visible(has_zram)
        publish_popup_spawn(self, anchor, title=TITLE_MEMORY_POPUP, offset=6)
        present_popup(self)
        schedule_popup_position(self._position)

    def set_applications(self, value: int | None) -> None:
        self._rows["applications"].set_text(_format_bytes(value))

    def close_popup(self) -> None:
        self._anchor = None
        hide_popup(self)

    def _position(self) -> bool:
        if self._anchor is not None:
            position_popup_below_anchor(
                self, self._anchor, title=TITLE_MEMORY_POPUP, offset=6
            )
        return False
