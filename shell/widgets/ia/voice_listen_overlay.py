"""Under-bar overlay shown while Jugoo is listening for a voice command."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")

from gi.repository import Gdk, GLib, Gtk, GtkLayerShell

from ...config import AI_PROMPT_TOP_MARGIN, AI_PROMPT_WIDTH
from ...identity import TITLE_VOICE_LISTEN
from ...popup_handle import hide_popup, present_popup
from ...ui.starfield import install_starfield, resolve_event_bus
from ...window_identity import (
    configure_interactive_popup,
    configure_toplevel,
    register_shell_popup,
)


class VoiceListenOverlay(Gtk.Window):
    """Status chip: Escuchando… / Procesando… — Escape cancels."""

    def __init__(
        self,
        shell_window: Gtk.Window,
        *,
        on_cancel: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self._on_cancel = on_cancel
        self._closing = False

        self.set_name("shell-voice-listen")
        register_shell_popup(self, shell_window)
        configure_toplevel(self, title=TITLE_VOICE_LISTEN)
        configure_interactive_popup(self)
        self.set_default_size(AI_PROMPT_WIDTH, -1)
        self._configure_layer_shell()

        aligner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        aligner.set_halign(Gtk.Align.CENTER)
        aligner.set_valign(Gtk.Align.START)
        self.add(aligner)

        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        card.get_style_context().add_class("voice-listen-card")
        card.get_style_context().add_class("ai-prompt-card")
        card.set_size_request(min(AI_PROMPT_WIDTH, 360), -1)
        install_starfield(
            aligner,
            card,
            resolve_event_bus(shell_window),
            corner_radius=14.0,
        )

        self._icon = Gtk.Image.new_from_icon_name(
            "audio-input-microphone-symbolic",
            Gtk.IconSize.MENU,
        )
        self._icon.set_pixel_size(16)
        self._icon.get_style_context().add_class("voice-listen-icon")
        card.pack_start(self._icon, False, False, 0)

        self._label = Gtk.Label(label="Escuchando…", xalign=0)
        self._label.get_style_context().add_class("voice-listen-label")
        self._label.set_hexpand(True)
        card.pack_start(self._label, True, True, 0)

        hint = Gtk.Label(label="Esc cancela", xalign=1)
        hint.get_style_context().add_class("voice-listen-hint")
        card.pack_start(hint, False, False, 0)

        self.add_events(Gdk.EventMask.KEY_PRESS_MASK)
        self.connect("key-press-event", self._on_key_press)

    def _configure_layer_shell(self) -> None:
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "shell-voice-listen")
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        GtkLayerShell.set_exclusive_zone(self, -1)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, AI_PROMPT_TOP_MARGIN)

    def is_open(self) -> bool:
        return bool(self.get_mapped() and self.get_visible() and not self._closing)

    def open_listening(self) -> None:
        self._closing = False
        self.set_status("listening")
        present_popup(self)
        self.show_all()
        GLib.idle_add(self._focus_self)

    def set_status(self, status: str) -> None:
        if status == "processing":
            self._label.set_text("Procesando…")
            self._icon.set_from_icon_name("emblem-synchronizing-symbolic", Gtk.IconSize.MENU)
        elif status == "listening":
            self._label.set_text("Escuchando…")
            self._icon.set_from_icon_name(
                "audio-input-microphone-symbolic",
                Gtk.IconSize.MENU,
            )
        else:
            self._label.set_text(str(status))

    def close_overlay(self) -> None:
        if self._closing or not self.get_visible():
            return
        self._closing = True
        hide_popup(self)
        self._closing = False

    def _focus_self(self) -> bool:
        self.present_with_time(Gtk.get_current_event_time())
        return False

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        key = Gdk.keyval_name(event.keyval) or ""
        if key in {"Escape", "ISO_Left_Tab"} and (event.state & Gdk.ModifierType.SHIFT_MASK) == 0:
            self.close_overlay()
            if self._on_cancel is not None:
                self._on_cancel()
            return True
        return False
