"""Bar indicator for the connected phone (KDE Connect): icon + battery."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gdk, GLib, Gtk

from ...config import BATTERY_ICON_SIZE
from ...eventbus import EventBus
from ...models import PhoneSnapshot
from ...servicios.movil.kdeconnect import (
    PHONE_CHANGED,
    PHONE_PANEL_REQUESTED,
    PhoneService,
    build_phone_tooltip,
    phone_icon_name,
)
from ...ui import ShellModule

_PHONE_BATTERY_LOW = 20


class PhoneWidget(ShellModule):
    """Always-visible entry to the phone panel; shows battery when paired."""

    def __init__(self, event_bus: EventBus, phone_service: PhoneService) -> None:
        super().__init__("phone-widget", spacing=0)
        self._event_bus = event_bus
        self._service = phone_service

        self._button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        self._button.get_style_context().add_class("phone-button")
        self._button.connect("button-press-event", self._on_button_press)

        content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
        self._icon = Gtk.Image.new_from_icon_name("phone-symbolic", Gtk.IconSize.MENU)
        self._icon.get_style_context().add_class("phone-icon")
        self._icon.set_pixel_size(BATTERY_ICON_SIZE)
        content.pack_start(self._icon, False, False, 0)
        self._label = Gtk.Label(label="")
        self._label.get_style_context().add_class("phone-battery")
        content.pack_start(self._label, False, False, 0)
        self._button.add(content)
        self.pack_start(self._button, False, False, 0)

        self._event_bus.subscribe(PHONE_CHANGED, self._on_phone_changed)
        self.connect("destroy", self._on_destroy)
        GLib.idle_add(self._apply_snapshot, phone_service.snapshot)

    def get_anchor_button(self) -> Gtk.Widget:
        return self._button

    def _on_destroy(self, *_args) -> None:
        self._event_bus.unsubscribe(PHONE_CHANGED, self._on_phone_changed)

    def _on_phone_changed(self, snapshot: object) -> None:
        if isinstance(snapshot, PhoneSnapshot):
            self._apply_snapshot(snapshot)

    def _apply_snapshot(self, snapshot: PhoneSnapshot) -> bool:
        device = snapshot.primary
        style = self._button.get_style_context()
        style.remove_class("phone-charging")
        style.remove_class("phone-low")
        if device is None:
            self._icon.set_from_icon_name("phone-symbolic", Gtk.IconSize.MENU)
            self._icon.set_pixel_size(BATTERY_ICON_SIZE)
            self._label.set_text("")
            self._button.set_tooltip_text(
                "AidyC-OS Móvil · Abrir el panel del teléfono"
            )
            self._button.show_all()
            self._label.hide()
            self.show()
            return False
        self._icon.set_from_icon_name(phone_icon_name(device), Gtk.IconSize.MENU)
        self._icon.set_pixel_size(BATTERY_ICON_SIZE)
        self._label.set_text(device.battery_label)
        self._button.set_tooltip_text(build_phone_tooltip(device))
        if device.battery_charging:
            style.add_class("phone-charging")
        elif device.battery_charge is not None and device.battery_charge <= _PHONE_BATTERY_LOW:
            style.add_class("phone-low")

        self._button.show_all()
        self._label.set_visible(bool(device.battery_label))
        self.show()
        return False

    def _on_button_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button == 1:
            self._event_bus.emit(PHONE_PANEL_REQUESTED, None)
            return True
        return False
