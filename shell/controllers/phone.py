"""Shows the pairing card when a phone asks to pair and hides it once answered."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import Gtk

from ..eventbus import EventBus
from ..models import PhoneDevice, PhoneSnapshot
from ..popup_handle import PopupHandle
from ..servicios.movil.kdeconnect import PHONE_CHANGED, PHONE_PAIR_REQUEST, PhoneService
from ..widgets.movil.pair_popup import PhonePairPopup


class PhonePairController:
    def __init__(
        self,
        event_bus: EventBus,
        phone_service: PhoneService,
        shell_window: Gtk.Window,
    ) -> None:
        self._event_bus = event_bus
        self._popup = PopupHandle(
            lambda: PhonePairPopup(
                shell_window,
                on_accept=phone_service.accept_pairing,
                on_reject=phone_service.reject_pairing,
            ),
        )
        event_bus.subscribe(PHONE_PAIR_REQUEST, self._on_pair_request)
        event_bus.subscribe(PHONE_CHANGED, self._on_phone_changed)

    def close(self) -> None:
        self._event_bus.unsubscribe(PHONE_PAIR_REQUEST, self._on_pair_request)
        self._event_bus.unsubscribe(PHONE_CHANGED, self._on_phone_changed)
        popup = self._popup.maybe
        if popup is not None:
            popup.close_request()

    def _on_pair_request(self, device: object) -> None:
        if isinstance(device, PhoneDevice):
            self._popup.get().show_request(device)

    def _on_phone_changed(self, snapshot: object) -> None:
        popup = self._popup.maybe
        if popup is None or not popup.device_id or not isinstance(snapshot, PhoneSnapshot):
            return
        device = snapshot.get(popup.device_id)
        if device is None or not device.pair_requested_by_peer:
            popup.close_request()
