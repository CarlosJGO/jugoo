"""Queued toast presentation with a bounded number of visible windows."""

from __future__ import annotations

from typing import Any, Callable, Literal

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import Gtk

from ...config import (
    NOTIFICATIONS_MAX_VISIBLE_TOASTS,
    NOTIFICATIONS_WHISPER_MAX_VISIBLE,
    NOTIFICATIONS_WHISPER_TIMEOUT_MS,
    NOTIFICATIONS_WHISPER_CRITICAL_TIMEOUT_MS,
)
from ...models import NotificationSnapshot
from ...servicios.notificaciones.notifications import NotificationService
from ...qt.host.toasts import (
    QtToast as NotificationToast,
    QtToastLayer as NotificationToastLayer,
    QtWhisper as NotificationWhisper,
)
from .toast_presentation_queue import ToastPresentationQueue

ToastDismissReason = Literal["timeout", "click", "cancel"]

ToastWidget = NotificationToast | NotificationWhisper


class NotificationToastManager:
    """Owns toast slots, the pending FIFO queue, and promotion logic."""

    def __init__(
        self,
        shell_window: Gtk.Window,
        notification_service: NotificationService,
        anchor_button: Gtk.Widget,
        *,
        on_invoke_action: Callable[[int, str], None],
        on_mark_read: Callable[[int], None],
        on_open_app: Callable[[NotificationSnapshot], None] | None = None,
        max_visible: int = NOTIFICATIONS_MAX_VISIBLE_TOASTS,
    ) -> None:
        self._shell_window = shell_window
        self._service = notification_service
        self._anchor_button = anchor_button
        self._on_invoke_action = on_invoke_action
        self._on_mark_read = on_mark_read
        self._on_open_app = on_open_app
        self._normal_max_visible = max(1, max_visible)
        self._fullscreen = False
        self._queue = ToastPresentationQueue(self._normal_max_visible)
        self._toasts: dict[int, ToastWidget] = {}
        self._snapshots: dict[int, NotificationSnapshot] = {}
        self._minimum_read_ms: dict[int, int] = {}
        self._layer = NotificationToastLayer(shell_window)

    @property
    def pending_count(self) -> int:
        return self._queue.pending_count()

    @property
    def visible_count(self) -> int:
        return self._queue.visible_count()

    @property
    def pending_notification_ids(self) -> tuple[int, ...]:
        return self._queue.pending_ids

    @property
    def visible_notification_ids(self) -> tuple[int, ...]:
        return self._queue.visible_ids

    @property
    def fullscreen(self) -> bool:
        return self._fullscreen

    def set_fullscreen(self, active: bool) -> None:
        """Toggle whisper presentation when the focused window is fullscreen."""
        active = bool(active)
        if active == self._fullscreen:
            return
        snapshots = [self._resolve_snapshot(ident) for ident in
                     self._queue.visible_ids + self._queue.pending_ids]
        minimums = dict(self._minimum_read_ms)
        self._fullscreen = active
        self.clear_presentations()
        self._minimum_read_ms = minimums
        max_visible = (
            NOTIFICATIONS_WHISPER_MAX_VISIBLE if active else self._normal_max_visible
        )
        self._queue = ToastPresentationQueue(max_visible)
        self._layer.set_placement("whisper" if active else "bell")
        for snapshot in snapshots:
            if snapshot is not None:
                self.enqueue(snapshot)

    def enqueue(self, snapshot: NotificationSnapshot) -> None:
        self._snapshots[snapshot.id] = snapshot
        if self._fullscreen:
            self._minimum_read_ms[snapshot.id] = (
                NOTIFICATIONS_WHISPER_CRITICAL_TIMEOUT_MS if snapshot.urgency == 2
                else NOTIFICATIONS_WHISPER_TIMEOUT_MS
            )
        if snapshot.id in self._toasts:
            # If already visible, update existing card in place
            self._toasts[snapshot.id].show_notification(snapshot)
            return
        if self._fullscreen:
            self._enqueue_whisper(snapshot.id)
        else:
            self._queue.enqueue(snapshot.id)
        self._promote()

    def _enqueue_whisper(self, notification_id: int) -> None:
        """Queue every fullscreen notification so each whisper is presented in order."""
        self._queue.enqueue(notification_id)

    def clear_presentations(self) -> None:
        """Hide visible toasts and drop the pending queue without touching history."""
        self._queue.clear()
        self._snapshots.clear()
        self._minimum_read_ms.clear()
        for toast in list(self._toasts.values()):
            toast.dismiss("cancel", emit=False)
            toast.destroy()
        self._toasts.clear()
        self._layer.clear_toasts()
        self._layer.hide_layer()

    def clear_for_app(self, app_key: str) -> None:
        """Drop queued/visible toasts that belong to ``app_key``."""
        normalized = str(app_key).casefold().strip()
        if not normalized:
            return

        def matches(notification_id: int) -> bool:
            snapshot = self._resolve_snapshot(notification_id)
            if snapshot is None:
                return False
            return self._service.app_key_for(snapshot) == normalized

        for notification_id in list(self._queue.pending_ids) + list(
            self._queue.visible_ids
        ):
            if not matches(notification_id):
                continue
            toast = self._toasts.pop(notification_id, None)
            self._queue.drop(notification_id)
            self._snapshots.pop(notification_id, None)
            self._minimum_read_ms.pop(notification_id, None)
            if toast is not None:
                toast.dismiss("cancel", emit=False)
                self._layer.remove_toast(toast)
                toast.destroy()

        self._promote()
        if self._queue.visible_count() == 0:
            self._layer.hide_layer()

    def destroy(self) -> None:
        self.clear_presentations()
        self._layer.destroy()

    def payload(self) -> dict[str, Any]:
        return self._layer.payload()

    def toast_title(self, note_id: int) -> str:
        from ...identity import qt_toast_title
        return qt_toast_title(self._toasts[note_id].slot)

    def handle_event(self, payload: dict[str, Any]) -> None:
        toast = self._toasts.get(int(payload["id"]))
        if toast is not None:
            toast.event(str(payload["kind"]), inside=bool(payload.get("inside")),
                        action=str(payload.get("action") or ""))

    def _create_toast(self) -> ToastWidget:
        if self._fullscreen:
            return NotificationWhisper(
                self._service,
                on_invoke_action=self._on_invoke_action,
                on_dismiss=self._handle_toast_dismiss,
                on_open_app=self._on_open_app,
            )
        return NotificationToast(
            self._service,
            on_invoke_action=self._on_invoke_action,
            on_dismiss=self._handle_toast_dismiss,
            on_open_app=self._on_open_app,
        )

    def _promote(self) -> None:
        for slot, notification_id in self._queue.promote():
            snapshot = self._resolve_snapshot(notification_id)
            if snapshot is None:
                self._queue.release(notification_id)
                continue
            if notification_id in self._toasts:
                toast = self._toasts[notification_id]
            else:
                toast = self._create_toast()
                self._toasts[notification_id] = toast
                toast.slot = slot
                self._layer.add_toast(toast)
            toast.minimum_timeout_ms = self._minimum_read_ms.get(notification_id, 0)
            toast.show_notification(snapshot)
        if self._queue.visible_count():
            self._layer.show_for(self._anchor_button)

    def _resolve_snapshot(self, notification_id: int) -> NotificationSnapshot | None:
        cached = self._snapshots.get(notification_id)
        if cached is not None:
            return cached
        for snapshot in self._service.snapshots:
            if snapshot.id == notification_id:
                return snapshot
        return None

    def _handle_toast_dismiss(
        self,
        snapshot: NotificationSnapshot,
        reason: ToastDismissReason,
    ) -> None:
        toast = self._toasts.pop(snapshot.id, None)
        if toast is not None:
            self._layer.remove_toast(toast)
            toast.destroy()

        if reason == "cancel":
            self._queue.release(snapshot.id)
            self._snapshots.pop(snapshot.id, None)
            self._minimum_read_ms.pop(snapshot.id, None)
            return

        self._queue.release(snapshot.id)
        self._snapshots.pop(snapshot.id, None)
        self._minimum_read_ms.pop(snapshot.id, None)

        if reason == "timeout":
            self._service.expire(snapshot.id)
        elif reason == "click":
            current = self._service.get(snapshot.id)
            if current is not None and not current.read:
                if not current.actions:
                    self._on_mark_read(snapshot.id)

        self._promote()
        if self._queue.visible_count() == 0:
            self._layer.hide_layer()
