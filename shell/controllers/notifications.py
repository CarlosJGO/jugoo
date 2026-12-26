"""Decides what each incoming notification does: sound, toast or assistant card.

The history popup, the badge and the toasts themselves are drawn by Qt.
"""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("GLib", "2.0")

from gi.repository import GLib

from .. import config as shell_config
from ..eventbus import EventBus
from ..identity import APPLICATION_ID
from ..models import (
    NOTIFICATION_KIND_ASSISTANT,
    ActiveWindow,
    ApplicationsSnapshot,
    HyprlandSnapshot,
    NotificationSnapshot,
    normalize_desktop_id,
)
from ..servicios.aplicaciones.applications import APP_ACTIVATE_REQUESTED
from ..servicios.audio.sonidos import NOTIFICATION_SOUND_KEY, sound_file
from ..servicios.escritorio.hyprland import (
    ACTIVE_WINDOW_CHANGED,
    FULLSCREEN_CHANGED,
    WINDOW_FOCUS_REQUESTED,
)
from ..servicios.notificaciones.notification_sound import play_notification_sound
from ..servicios.notificaciones.notifications import (
    NOTIFICATION_RECEIVED,
    NOTIFICATIONS_PAUSED_CHANGED,
    NotificationService,
)
from ..widgets.notificaciones.assistant_presenter import AssistantPresenter
from ..widgets.notificaciones.notification_activate import (
    activate_notification_sender,
    sender_on_active_workspace,
)
from ..widgets.notificaciones.notification_toast_manager import NotificationToastManager
from ..window_identity import BarAnchor, anchor_button_geometry

_URGENCY_CRITICAL = 2


class NotificationsController:
    def __init__(
        self,
        event_bus: EventBus,
        notification_service: NotificationService,
        anchor: BarAnchor,
        shell_window: object,
    ) -> None:
        self._event_bus = event_bus
        self._service = notification_service
        self._anchor = anchor
        self._shell_window = shell_window
        self.toast_manager = NotificationToastManager(
            shell_window,
            notification_service,
            anchor,
            on_invoke_action=notification_service.invoke_action,
            on_mark_read=notification_service.mark_read,
            on_open_app=self.open_app,
        )
        self._assistant = AssistantPresenter(
            shell_window,
            notification_service,
            on_mark_read=notification_service.mark_read,
        )
        self._subscriptions = (
            (NOTIFICATION_RECEIVED, self._on_notification_received),
            (NOTIFICATIONS_PAUSED_CHANGED, self._on_paused_changed),
            (FULLSCREEN_CHANGED, self._on_fullscreen_changed),
            (ACTIVE_WINDOW_CHANGED, self._on_active_window_changed),
        )
        for event, callback in self._subscriptions:
            event_bus.subscribe(event, callback)
        GLib.idle_add(self._sync_fullscreen)

    def close(self) -> None:
        for event, callback in self._subscriptions:
            self._event_bus.unsubscribe(event, callback)
        self.toast_manager.destroy()
        self._assistant.destroy()

    def toggle_popup(self) -> None:
        """Click on the bell, or the ``notifications`` action."""
        qt = getattr(self._shell_window, "qt_center", None)
        if qt is None or not qt.enabled:
            return
        if qt.is_visible and qt.current_view == "notifications":
            qt.hide()
            return
        self._clear_presentations()
        geometry = anchor_button_geometry(self._anchor)
        qt.toggle(view="notifications", anchor={
            "x": geometry.left, "y": geometry.top,
            "width": geometry.width, "height": geometry.height, "monitor": "",
        } if geometry is not None else None)

    def _clear_presentations(self) -> None:
        self.toast_manager.clear_presentations()
        self._assistant.clear()

    def _on_paused_changed(self, _paused: object) -> None:
        GLib.idle_add(self._handle_paused_changed)

    def _handle_paused_changed(self) -> bool:
        if self._service.paused:
            self._clear_presentations()
        return False

    def _on_fullscreen_changed(self, snapshot: object) -> None:
        if isinstance(snapshot, HyprlandSnapshot):
            GLib.idle_add(self._apply_fullscreen, snapshot.active_window.is_fullscreen)

    def _on_active_window_changed(self, active_window: object) -> None:
        if isinstance(active_window, ActiveWindow):
            GLib.idle_add(self._apply_fullscreen, active_window.is_fullscreen)

    def _sync_fullscreen(self) -> bool:
        snapshot = self._hyprland_snapshot()
        if snapshot is not None:
            self._apply_fullscreen(snapshot.active_window.is_fullscreen)
        return False

    def _apply_fullscreen(self, active: bool) -> bool:
        self.toast_manager.set_fullscreen(active)
        return False

    @property
    def _sound_path(self) -> Path:
        return sound_file(NOTIFICATION_SOUND_KEY, shell_config.NOTIFICATIONS_SOUND_CUSTOM_PATH)

    def _on_notification_received(self, snapshot: NotificationSnapshot) -> None:
        GLib.idle_add(self._handle_notification_received, snapshot)

    def _handle_notification_received(self, snapshot: NotificationSnapshot) -> bool:
        if self._service.paused or self._sender_in_view(snapshot):
            return False
        if shell_config.NOTIFICATIONS_SOUND_ENABLED and self._service.should_play_sound(snapshot):
            play_notification_sound(self._sound_path, enabled=True)
        if snapshot.kind == NOTIFICATION_KIND_ASSISTANT:
            try:
                self._assistant.present(snapshot)
            except Exception as error:
                print(f"shell: assistant toast failed: {error}", flush=True)
        elif shell_config.NOTIFICATIONS_TOAST_ENABLED:
            self.toast_manager.enqueue(snapshot)
        return False

    def _sender_in_view(self, snapshot: NotificationSnapshot) -> bool:
        """The sender already has a window on the active workspace: stay quiet."""
        if not shell_config.NOTIFICATIONS_SUPPRESS_ON_ACTIVE_WORKSPACE:
            return False
        if snapshot.kind == NOTIFICATION_KIND_ASSISTANT:
            return False
        if snapshot.urgency >= _URGENCY_CRITICAL:
            return False
        if normalize_desktop_id(snapshot.desktop_entry or "") == APPLICATION_ID:
            return False
        return sender_on_active_workspace(
            snapshot,
            applications=self._applications_snapshot(),
            hyprland=self._hyprland_snapshot(),
        )

    def open_app(self, snapshot: NotificationSnapshot) -> None:
        """Focus the sender of a notification, or start it."""
        activate_notification_sender(
            snapshot,
            applications=self._applications_snapshot(),
            hyprland=self._hyprland_snapshot(),
            focus_window=lambda address: self._event_bus.emit(WINDOW_FOCUS_REQUESTED, address),
            activate_app=lambda app_id: self._event_bus.emit(APP_ACTIVATE_REQUESTED, app_id),
        )

    def _applications_snapshot(self) -> ApplicationsSnapshot:
        service = getattr(self._shell_window, "applications", None)
        return service.snapshot if service is not None else ApplicationsSnapshot()

    def _hyprland_snapshot(self) -> HyprlandSnapshot | None:
        service = getattr(self._shell_window, "hyprland", None)
        return service.snapshot if service is not None else None
