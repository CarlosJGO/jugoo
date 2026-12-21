"""Volume and brightness OSD: one window, hide delay after the last change of either."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GLib", "2.0")

from gi.repository import GLib, Gtk

from ..config import VOLUME_OSD_HIDE_DELAY_MS
from ..eventbus import EventBus
from ..models import AudioSnapshot, SystemVolumeState
from ..servicios.audio.audio import AUDIO_CHANGED, AudioService


class VolumeOsdController:
    """One non-interactive OSD: volume (from AudioService) or brightness, the last to change."""

    def __init__(
        self,
        event_bus: EventBus,
        audio_service: AudioService,
        shell_window: Gtk.Window,
        *,
        hide_delay_ms: int = VOLUME_OSD_HIDE_DELAY_MS,
    ) -> None:
        self._event_bus = event_bus
        self._audio_service = audio_service
        self._shell_window = shell_window
        self._hide_delay_ms = hide_delay_ms
        self._last_volume: SystemVolumeState | None = None
        self._started = False
        self._hide_source_id = 0
        self._visible = False
        self._closed = False
        self._brightness: int | None = None  # percent while the OSD is about brightness

        self._event_bus.subscribe(AUDIO_CHANGED, self._on_audio_changed)

    @property
    def hide_delay_ms(self) -> int:
        return self._hide_delay_ms

    def set_hide_delay_ms(self, delay_ms: int) -> None:
        self._hide_delay_ms = max(100, int(delay_ms))

    def start(self) -> None:
        """Baseline current volume without showing the OSD."""
        snapshot = self._audio_service.snapshot
        self._last_volume = snapshot.system_volume
        self._started = True

    def close(self) -> None:
        self._closed = True
        self._event_bus.unsubscribe(AUDIO_CHANGED, self._on_audio_changed)
        self._cancel_hide()
        self._visible = False
        self._publish()

    def _on_audio_changed(self, snapshot: AudioSnapshot) -> None:
        GLib.idle_add(self._handle_audio_changed, snapshot)

    def _handle_audio_changed(self, snapshot: AudioSnapshot) -> bool:
        if self._closed:
            return False
        state = snapshot.system_volume
        if state is None:
            return False
        if not self._started:
            self._last_volume = state
            self._started = True
            return False
        if state == self._last_volume:
            return False
        self._last_volume = state
        self._brightness = None
        self._show_or_update()
        return False

    def show_brightness(self, percent: int) -> None:
        if self._closed:
            return
        self._brightness = percent
        self._show_or_update()

    def _show_or_update(self) -> None:
        self._visible = True
        self._publish()
        self._restart_hide_timer()

    def _publish(self) -> None:
        host = getattr(self._shell_window, "qt_center", None)
        if host is None:
            return
        if self._brightness is not None:
            host.publish_volume_osd({
                "visible": self._visible, "kind": "brightness", "percent": self._brightness,
                "muted": False, "device": "Brillo",
            })
        else:
            state = self._last_volume
            host.publish_volume_osd({
                "visible": self._visible and state is not None,
                "percent": state.percent if state else 0,
                "muted": state.is_muted if state else False,
                "device": state.sink_description if state else "",
            })

    def _restart_hide_timer(self) -> None:
        self._cancel_hide()
        self._hide_source_id = GLib.timeout_add(
            self._hide_delay_ms,
            self._hide_idle,
        )

    def _hide_idle(self) -> bool:
        self._hide_source_id = 0
        self._visible = False
        self._publish()
        return False

    def _cancel_hide(self) -> None:
        if self._hide_source_id:
            GLib.source_remove(self._hide_source_id)
            self._hide_source_id = 0
