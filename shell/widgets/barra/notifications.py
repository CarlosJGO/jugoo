"""Notifications button with unread badge; history popup lives in Qt."""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import GLib, Gtk

from ...config import (
    NOTIFICATION_ICON_SIZE,
)
from ... import config as shell_config
from ...eventbus import EventBus
from ...identity import APPLICATION_ID
from ...models import (
    NOTIFICATION_KIND_ASSISTANT,
    ActiveWindow,
    ApplicationsSnapshot,
    AudioSnapshot,
    HyprlandSnapshot,
    NotificationSnapshot,
    normalize_desktop_id,
)
from ...servicios.aplicaciones.applications import APP_ACTIVATE_REQUESTED
from ...servicios.audio.audio import AUDIO_CHANGED, AudioService, audio_output_icon_name
from ...servicios.escritorio.hyprland import (
    ACTIVE_WINDOW_CHANGED,
    FULLSCREEN_CHANGED,
    WINDOW_FOCUS_REQUESTED,
)
from ...servicios.audio.sonidos import NOTIFICATION_SOUND_KEY, sound_file
from ...servicios.notificaciones.notification_sound import play_notification_sound
from ...servicios.notificaciones.notifications import (
    NOTIFICATIONS_CHANGED,
    NOTIFICATION_RECEIVED,
    NOTIFICATIONS_PAUSED_CHANGED,
    NOTIFICATIONS_SOUND_MUTE_CHANGED,
    NOTIFICATIONS_BLOCKED_CHANGED,
    NotificationService,
)
from ...settings.manager import SETTINGS_CHANGED
from ...ui import ShellModule
from ...window_identity import anchor_button_geometry
from ..notificaciones.assistant_presenter import AssistantPresenter
from ..notificaciones.notification_activate import (
    activate_notification_sender,
    sender_on_active_workspace,
)
from ..notificaciones.notification_toast_manager import NotificationToastManager


_GROUPING_SETTING_KEYS = frozenset(
    {
        "notificaciones.grouping_mode",
        "notificaciones.grouping_exceptions",
    }
)
_REFRESH_COALESCE_MS = 40
_URGENCY_CRITICAL = 2


class NotificationsWidget(ShellModule):
    """Bar button that opens the Qt notifications popup and shows unread count."""

    def __init__(
        self,
        event_bus: EventBus,
        notification_service: NotificationService,
        shell_window: Gtk.Window,
        audio_service: AudioService,
    ) -> None:
        super().__init__("notifications-widget", spacing=0)

        self._event_bus = event_bus
        self._service = notification_service
        self._shell_window = shell_window

        self._overlay = Gtk.Overlay()
        self._button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        self._button.get_style_context().add_class("notifications-button")
        self._icon = Gtk.Image.new_from_icon_name(
            audio_output_icon_name(audio_service.snapshot.system_volume),
            Gtk.IconSize.MENU,
        )
        self._icon.set_pixel_size(NOTIFICATION_ICON_SIZE)
        self._button.add(self._icon)
        self._button.connect("clicked", self._on_button_clicked)

        self._badge = Gtk.Label(label="0")
        self._badge.get_style_context().add_class("notifications-badge")
        self._badge.set_halign(Gtk.Align.END)
        self._badge.set_valign(Gtk.Align.START)
        self._badge.set_margin_top(0)
        self._badge.set_margin_end(2)
        self._badge.set_no_show_all(True)
        self._badge.hide()

        self._overlay.add(self._button)
        self._overlay.add_overlay(self._badge)
        self.pack_start(self._overlay, False, False, 0)

        self._toast_manager = NotificationToastManager(
            shell_window,
            notification_service,
            self._button,
            on_invoke_action=self._invoke_action,
            on_mark_read=self._mark_read,
            on_open_app=self._open_app,
        )
        self._assistant = AssistantPresenter(
            shell_window,
            notification_service,
            on_mark_read=self._mark_read,
        )
        self._refresh_source_id = 0

        self._event_bus.subscribe(NOTIFICATIONS_CHANGED, self._on_notifications_changed)
        self._event_bus.subscribe(NOTIFICATION_RECEIVED, self._on_notification_received)
        self._event_bus.subscribe(NOTIFICATIONS_PAUSED_CHANGED, self._on_paused_changed)
        self._event_bus.subscribe(NOTIFICATIONS_SOUND_MUTE_CHANGED, self._on_sound_mute_changed)
        self._event_bus.subscribe(NOTIFICATIONS_BLOCKED_CHANGED, self._on_blocked_changed)
        self._event_bus.subscribe(AUDIO_CHANGED, self._on_audio_changed)
        self._event_bus.subscribe(SETTINGS_CHANGED, self._on_settings_changed)
        self._event_bus.subscribe(FULLSCREEN_CHANGED, self._on_fullscreen_changed)
        self._event_bus.subscribe(ACTIVE_WINDOW_CHANGED, self._on_active_window_changed)
        self.connect("destroy", self._on_destroy)
        GLib.idle_add(self._sync_badge)
        GLib.idle_add(self._apply_audio_snapshot, audio_service.snapshot)
        GLib.idle_add(self._sync_fullscreen_from_hyprland)

    def _qt_center(self):
        return getattr(self._shell_window, "qt_center", None)

    def _notifications_open(self) -> bool:
        qt = self._qt_center()
        if qt is None or not qt.enabled:
            return False
        return bool(qt.is_visible and qt.current_view == "notifications")

    def _anchor_payload(self) -> dict[str, int | str]:
        geometry = anchor_button_geometry(self._button)
        if geometry is None:
            allocation = self._button.get_allocation()
            return {
                "x": int(allocation.x),
                "y": int(allocation.y),
                "width": int(allocation.width),
                "height": int(allocation.height),
                "monitor": "",
            }
        return {
            "x": int(geometry.left),
            "y": int(geometry.top),
            "width": int(geometry.width),
            "height": int(geometry.height),
            "monitor": "",
        }

    def _on_destroy(self, *_args) -> None:
        if self._refresh_source_id:
            GLib.source_remove(self._refresh_source_id)
            self._refresh_source_id = 0
        self._event_bus.unsubscribe(NOTIFICATIONS_CHANGED, self._on_notifications_changed)
        self._event_bus.unsubscribe(NOTIFICATION_RECEIVED, self._on_notification_received)
        self._event_bus.unsubscribe(NOTIFICATIONS_PAUSED_CHANGED, self._on_paused_changed)
        self._event_bus.unsubscribe(NOTIFICATIONS_SOUND_MUTE_CHANGED, self._on_sound_mute_changed)
        self._event_bus.unsubscribe(NOTIFICATIONS_BLOCKED_CHANGED, self._on_blocked_changed)
        self._event_bus.unsubscribe(AUDIO_CHANGED, self._on_audio_changed)
        self._event_bus.unsubscribe(SETTINGS_CHANGED, self._on_settings_changed)
        self._event_bus.unsubscribe(FULLSCREEN_CHANGED, self._on_fullscreen_changed)
        self._event_bus.unsubscribe(ACTIVE_WINDOW_CHANGED, self._on_active_window_changed)
        self.close_popup()
        self._toast_manager.destroy()
        self._assistant.destroy()

    def _on_audio_changed(self, snapshot: AudioSnapshot) -> None:
        if isinstance(snapshot, AudioSnapshot):
            GLib.idle_add(self._apply_audio_snapshot, snapshot)

    def _apply_audio_snapshot(self, snapshot: AudioSnapshot) -> bool:
        state = snapshot.system_volume
        icon_name = audio_output_icon_name(state)
        self._icon.set_from_icon_name(icon_name, Gtk.IconSize.MENU)
        self._icon.set_pixel_size(NOTIFICATION_ICON_SIZE)
        output_label = state.sink_description if state is not None else "sin detectar"
        self._button.set_tooltip_text(f"Notificaciones · salida: {output_label}")
        return False

    def _on_notifications_changed(self, _snapshots: object) -> None:
        if self._refresh_source_id:
            return
        self._refresh_source_id = GLib.timeout_add(
            _REFRESH_COALESCE_MS,
            self._handle_notifications_changed,
        )

    def _on_notification_received(self, snapshot: NotificationSnapshot) -> None:
        GLib.idle_add(self._handle_notification_received, snapshot)

    def _on_paused_changed(self, _paused: object) -> None:
        GLib.idle_add(self._handle_paused_changed)

    def _on_sound_mute_changed(self, _apps: object) -> None:
        return

    def _on_blocked_changed(self, _apps: object) -> None:
        GLib.idle_add(self._sync_badge)

    def _on_settings_changed(self, payload: object) -> None:
        if not isinstance(payload, dict):
            return
        key = payload.get("key")
        if key == "notificaciones.sound_enabled":
            return
        if key in _GROUPING_SETTING_KEYS:
            return

    def _on_fullscreen_changed(self, snapshot: object) -> None:
        if not isinstance(snapshot, HyprlandSnapshot):
            return
        GLib.idle_add(self._apply_fullscreen, snapshot.active_window.is_fullscreen)

    def _on_active_window_changed(self, active_window: object) -> None:
        if not isinstance(active_window, ActiveWindow):
            return
        GLib.idle_add(self._apply_fullscreen, active_window.is_fullscreen)

    def _sync_fullscreen_from_hyprland(self) -> bool:
        hyprland = getattr(self._shell_window, "hyprland", None)
        if hyprland is None:
            return False
        snapshot = getattr(hyprland, "snapshot", None)
        if not isinstance(snapshot, HyprlandSnapshot):
            return False
        self._apply_fullscreen(snapshot.active_window.is_fullscreen)
        return False

    def _apply_fullscreen(self, active: bool) -> bool:
        self._toast_manager.set_fullscreen(active)
        return False

    def _handle_notifications_changed(self) -> bool:
        self._refresh_source_id = 0
        self._sync_badge()
        return False

    @property
    def _sound_path(self) -> Path:
        return sound_file(NOTIFICATION_SOUND_KEY, shell_config.NOTIFICATIONS_SOUND_CUSTOM_PATH)

    def _handle_notification_received(self, snapshot: NotificationSnapshot) -> bool:
        self._sync_badge()
        if not self._service.paused and not self._sender_in_view(snapshot):
            if shell_config.NOTIFICATIONS_SOUND_ENABLED and self._service.should_play_sound(snapshot):
                play_notification_sound(self._sound_path, enabled=True)
            if snapshot.kind == NOTIFICATION_KIND_ASSISTANT:
                try:
                    self._assistant.present(snapshot)
                except Exception as error:
                    print(f"shell: assistant toast failed: {error}", flush=True)
            elif shell_config.NOTIFICATIONS_TOAST_ENABLED:
                self._toast_manager.enqueue(snapshot)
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
        applications = getattr(self._shell_window, "applications", None)
        hyprland = getattr(self._shell_window, "hyprland", None)
        return sender_on_active_workspace(
            snapshot,
            applications=(
                applications.snapshot if applications is not None else ApplicationsSnapshot()
            ),
            hyprland=hyprland.snapshot if hyprland is not None else None,
        )

    def _handle_paused_changed(self) -> bool:
        self._sync_button_paused_style()
        if self._service.paused:
            self._toast_manager.clear_presentations()
            self._assistant.clear()
        return False

    def _sync_badge(self) -> bool:
        unread = self._service.unread_count
        if unread <= 0:
            self._badge.hide()
        else:
            self._badge.set_text(str(unread) if unread <= 99 else "99+")
            self._badge.show()
        self._sync_button_paused_style()
        return False

    def _sync_button_paused_style(self) -> None:
        style = self._button.get_style_context()
        if self._service.paused:
            style.add_class("notifications-button-paused")
        else:
            style.remove_class("notifications-button-paused")

    def _on_button_clicked(self, *_args) -> None:
        qt = self._qt_center()
        if qt is None or not qt.enabled:
            return
        if self._notifications_open():
            self.close_popup()
            return

        self._toast_manager.clear_presentations()
        self._assistant.clear()
        qt.toggle(view="notifications", anchor=self._anchor_payload())

    def toggle_popup(self) -> None:
        """External/CLI entry: same behavior as clicking the bell."""
        self._on_button_clicked()

    def close_popup(self) -> None:
        qt = self._qt_center()
        if qt is not None and self._notifications_open():
            qt.hide()

    def _mark_read(self, notification_id: int) -> None:
        self._service.mark_read(notification_id)

    def _invoke_action(self, notification_id: int, action_key: str) -> None:
        self._service.invoke_action(notification_id, action_key)

    def activate_notification(self, snapshot: NotificationSnapshot) -> None:
        """Qt row activate callback after invoke/mark-read: focus the sender."""
        self._open_app(snapshot)

    def _open_app(self, snapshot: NotificationSnapshot) -> None:
        shell = self._shell_window
        applications = getattr(shell, "applications", None)
        hyprland = getattr(shell, "hyprland", None)
        apps_snapshot = (
            applications.snapshot if applications is not None else ApplicationsSnapshot()
        )
        hypr_snapshot = hyprland.snapshot if hyprland is not None else None
        activate_notification_sender(
            snapshot,
            applications=apps_snapshot,
            hyprland=hypr_snapshot,
            focus_window=lambda address: self._event_bus.emit(
                WINDOW_FOCUS_REQUESTED, address
            ),
            activate_app=lambda app_id: self._event_bus.emit(
                APP_ACTIVATE_REQUESTED, app_id
            ),
        )

    def clear_toasts_for_app(self, app_key: str) -> None:
        """Drop live toasts when an app is blocked from the Qt popup."""
        self._toast_manager.clear_for_app(app_key)
