"""Compact Wi-Fi indicator that opens the existing network panel."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gdk, GLib, Gtk

from ...config import NETWORK_ICON_SIZE
from ...eventbus import EventBus
from ...models import NetworkSnapshot
from ...servicios.red.network import (
    NETWORK_CHANGED,
    NETWORK_ETHERNET_CLICKED,
    NetworkService,
    build_wifi_tooltip,
    wifi_icon_name,
    wifi_visual_state,
)
from ...ui import ShellModule


class WifiWidget(ShellModule):
    """Bar indicator for Wi-Fi; left click opens the existing network panel."""

    def __init__(self, event_bus: EventBus, network_service: NetworkService) -> None:
        super().__init__("wifi-widget", spacing=0)
        self._event_bus = event_bus
        self._service = network_service
        self._snapshot = network_service.snapshot
        self._button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        self._button.get_style_context().add_class("wifi-button")
        self._button.connect("button-press-event", self._on_button_press)
        self._icon = Gtk.Image.new_from_icon_name("network-wireless-signal-none-symbolic", Gtk.IconSize.MENU)
        self._icon.get_style_context().add_class("wifi-icon")
        self._icon.set_pixel_size(NETWORK_ICON_SIZE)
        self._button.add(self._icon)
        self.pack_start(self._button, False, False, 0)
        self._event_bus.subscribe(NETWORK_CHANGED, self._on_network_changed)
        self.connect("destroy", self._on_destroy)
        GLib.idle_add(self._apply_snapshot, self._snapshot)

    def get_anchor_button(self) -> Gtk.Widget:
        return self._button

    def _on_destroy(self, *_args) -> None:
        self._event_bus.unsubscribe(NETWORK_CHANGED, self._on_network_changed)

    def _on_network_changed(self, snapshot: NetworkSnapshot) -> None:
        GLib.idle_add(self._apply_snapshot, snapshot)

    def _apply_snapshot(self, snapshot: NetworkSnapshot) -> bool:
        self._snapshot = snapshot
        self._icon.set_from_icon_name(wifi_icon_name(snapshot), Gtk.IconSize.MENU)
        self._icon.set_pixel_size(NETWORK_ICON_SIZE)
        self._button.set_tooltip_text(build_wifi_tooltip(snapshot))
        state = wifi_visual_state(snapshot)
        style = self._button.get_style_context()
        for old in ("connected", "no-internet", "disconnected", "unavailable"):
            style.remove_class(f"wifi-state-{old}")
        style.add_class(f"wifi-state-{state}")
        self.show_all()
        return False

    def _on_button_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button == 1:
            self._event_bus.emit(NETWORK_ETHERNET_CLICKED, self._snapshot.ethernet)
            return True
        if event.button == 3:
            self._service.set_wireless_enabled(not self._snapshot.wireless_enabled)
            return True
        return False
