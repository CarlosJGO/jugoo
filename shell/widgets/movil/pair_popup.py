"""Under-bar card shown when a phone asks to pair (verification key + accept/reject)."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")

from gi.repository import Gdk, Gtk, GtkLayerShell

from ...config import AI_PROMPT_TOP_MARGIN
from ...identity import TITLE_PHONE_PAIR
from ...models import PhoneDevice
from ...popup_handle import hide_popup, present_popup
from ...servicios.movil.kdeconnect import phone_icon_name
from ...ui.starfield import install_starfield, resolve_event_bus
from ...window_identity import (
    configure_interactive_popup,
    configure_toplevel,
    register_shell_popup,
)

_CARD_WIDTH = 380


class PhonePairPopup(Gtk.Window):
    """Escape only hides the card; the request stays answerable from the phone panel."""

    def __init__(
        self,
        shell_window: Gtk.Window,
        *,
        on_accept: Callable[[str], None],
        on_reject: Callable[[str], None],
    ) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self._on_accept = on_accept
        self._on_reject = on_reject
        self._device_id = ""

        self.set_name("shell-phone-pair")
        register_shell_popup(self, shell_window)
        configure_toplevel(self, title=TITLE_PHONE_PAIR)
        configure_interactive_popup(self)
        self._configure_layer_shell()

        aligner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        aligner.set_halign(Gtk.Align.CENTER)
        aligner.set_valign(Gtk.Align.START)
        self.add(aligner)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.get_style_context().add_class("phone-pair-card")
        card.set_size_request(_CARD_WIDTH, -1)
        install_starfield(
            aligner,
            card,
            resolve_event_bus(shell_window),
            corner_radius=16.0,
        )

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._icon = Gtk.Image.new_from_icon_name("phone-symbolic", Gtk.IconSize.MENU)
        self._icon.set_pixel_size(20)
        self._icon.get_style_context().add_class("phone-pair-icon")
        header.pack_start(self._icon, False, False, 0)
        self._title = Gtk.Label(xalign=0)
        self._title.get_style_context().add_class("phone-pair-title")
        self._title.set_line_wrap(True)
        header.pack_start(self._title, True, True, 0)
        card.pack_start(header, False, False, 0)

        hint = Gtk.Label(
            label="Comprueba que el código coincide con el que muestra tu teléfono.",
            xalign=0,
        )
        hint.get_style_context().add_class("control-center-detail-muted")
        hint.set_line_wrap(True)
        card.pack_start(hint, False, False, 0)

        self._key = Gtk.Label()
        self._key.get_style_context().add_class("phone-verification-key")
        self._key.get_style_context().add_class("phone-pair-key")
        card.pack_start(self._key, False, False, 0)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions.set_halign(Gtk.Align.END)
        reject = Gtk.Button(label="Rechazar", relief=Gtk.ReliefStyle.NONE)
        reject.get_style_context().add_class("control-center-action")
        reject.connect("clicked", self._on_reject_clicked)
        actions.pack_start(reject, False, False, 0)
        accept = Gtk.Button(label="Aceptar", relief=Gtk.ReliefStyle.NONE)
        accept.get_style_context().add_class("control-center-action")
        accept.get_style_context().add_class("phone-pair-accept")
        accept.connect("clicked", self._on_accept_clicked)
        actions.pack_start(accept, False, False, 0)
        card.pack_start(actions, False, False, 0)

        self.add_events(Gdk.EventMask.KEY_PRESS_MASK)
        self.connect("key-press-event", self._on_key_press)

    @property
    def device_id(self) -> str:
        return self._device_id

    def show_request(self, device: PhoneDevice) -> None:
        self._device_id = device.id
        self._icon.set_from_icon_name(phone_icon_name(device), Gtk.IconSize.MENU)
        self._icon.set_pixel_size(20)
        self._title.set_text(f"«{device.name}» quiere emparejarse")
        self._key.set_text(device.verification_key or "—")
        present_popup(self)
        self.show_all()

    def close_request(self) -> None:
        self._device_id = ""
        if self.get_visible():
            hide_popup(self)

    def _configure_layer_shell(self) -> None:
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, "shell-phone-pair")
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)
        GtkLayerShell.set_exclusive_zone(self, -1)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, AI_PROMPT_TOP_MARGIN)

    def _on_accept_clicked(self, *_args) -> None:
        device_id = self._device_id
        self.close_request()
        if device_id:
            self._on_accept(device_id)

    def _on_reject_clicked(self, *_args) -> None:
        device_id = self._device_id
        self.close_request()
        if device_id:
            self._on_reject(device_id)

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if Gdk.keyval_name(event.keyval) == "Escape":
            self.close_request()
            return True
        return False
