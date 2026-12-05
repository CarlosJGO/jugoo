"""Clipboard + emoji paste helpers for the Qt pickers (UI lives in QtCenterHost)."""

from __future__ import annotations

from collections.abc import Callable
import threading

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import GLib, Gtk

from ..eventbus import EventBus
from ..servicios.emojis.catalogo import load_emojis
from ..servicios.emojis.recientes import EmojiRecentStore
from ..servicios.escritorio.hyprland import HyprlandService
from ..servicios.portapapeles.servicio import (
    ClipboardService,
    copy_image_bytes,
    copy_text,
    paste_text_to_window,
)
from ..runtime_paths import emoji_recents_path


class PickersController:
    """Owns paste targets + emoji catalog/recents; Qt owns the picker windows."""

    def __init__(
        self,
        event_bus: EventBus,
        clipboard: ClipboardService,
        shell_window: Gtk.Window,
        *,
        close_launcher: Callable[[], None],
        hyprland: HyprlandService,
        close_qt_center: Callable[[], None] | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._clipboard = clipboard
        self._hyprland = hyprland
        self._close_launcher = close_launcher
        self._close_qt_center = close_qt_center or (lambda: None)
        self._emojis = None
        self._emoji_recents = EmojiRecentStore(emoji_recents_path())
        self._paste_target = ""

    def close_pickers(self) -> None:
        self._close_qt_center()

    def close(self) -> None:
        self.close_pickers()

    def prepare_clipboard_open(self) -> None:
        """Remember paste target and dismiss competing overlays before Qt show."""
        self._close_launcher()
        self._remember_paste_target()

    def prepare_emoji_open(self) -> None:
        self._close_launcher()
        self._remember_paste_target()

    def select_clipboard_entry(self, entry_id: str) -> None:
        entry = self._clipboard.entry_by_id(entry_id)
        if entry is None:
            return
        if entry.is_image:
            self._copy_and_paste_image(entry)
            return
        self._copy_and_paste(entry.text, lambda: self._clipboard.remember_text(entry.text))

    def select_emoji(self, glyph: str) -> None:
        if not glyph:
            return
        self._emoji_recents.remember(glyph)
        self._copy_and_paste(glyph)

    def emoji_catalog(self):
        if self._emojis is None:
            self._emojis = load_emojis()
        return self._emojis

    def emoji_recent(self):
        return self._emoji_recents.recent(self.emoji_catalog())

    def toggle_clipboard(self) -> None:
        """Legacy no-op — clipboard UI is owned by QtCenterHost."""
        return

    def toggle_emoji(self) -> None:
        """Legacy no-op — emoji UI is owned by QtCenterHost."""
        return

    def warm(self) -> bool:
        """Prefetch emoji catalog so the first Qt open is not cold."""
        self.emoji_catalog()
        return False

    def _remember_paste_target(self) -> None:
        snapshot = self._hyprland.snapshot
        self._paste_target = snapshot.active_window.address if snapshot is not None else ""

    def _copy_and_paste(self, text: str, after_copy: Callable[[], object] | None = None) -> None:
        target = self._paste_target

        def worker() -> None:
            if not copy_text(text):
                return
            if after_copy is not None:
                after_copy()
            paste_text_to_window(target)

        self._start_paste_worker(worker)

    def _copy_and_paste_image(self, entry) -> None:
        target = self._paste_target
        absolute = self._clipboard.image_absolute_path(entry)
        if absolute is None or not absolute.is_file():
            return
        mime = entry.mime or "image/png"

        def worker() -> None:
            try:
                payload = absolute.read_bytes()
            except OSError:
                return
            if not copy_image_bytes(payload, mime=mime):
                return
            self._clipboard.remember_image(payload, mime=mime)
            paste_text_to_window(target)

        self._start_paste_worker(worker)

    def _start_paste_worker(self, worker: Callable[[], None]) -> None:
        """Hide competing UI before Ctrl+V so the shortcut reaches the previous entry."""
        self._dismiss_for_paste()

        def launch() -> bool:
            threading.Thread(target=worker, name="picker-copy-paste", daemon=True).start()
            return False

        GLib.timeout_add(50, launch)

    def _dismiss_for_paste(self) -> None:
        self._close_qt_center()
