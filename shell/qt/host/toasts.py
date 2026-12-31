"""Qt presentation adapters for the existing host-owned toast FIFO manager.

Timers and notification actions stay in the main context; QML only renders
serialized cards and forwards interactions.
"""
from __future__ import annotations

from gi.repository import GLib

from ... import config
from ..bridge.serialize import serialize_notification


class QtToast:
    def __init__(self, service, *, on_invoke_action, on_dismiss, on_open_app=None):
        self._service = service
        self._invoke = on_invoke_action
        self._dismiss = on_dismiss
        self._open = on_open_app
        self.snapshot = None
        self._timer = 0
        self._hover = False
        self.layer = None
        self.slot = 0
        self.whisper = False
        self._presented = False
        self.minimum_timeout_ms = 0

    def show_notification(self, snapshot):
        self.snapshot = snapshot
        if self.layer and snapshot.id in self.layer._immediate_close_ids:
            self.layer._immediate_close_ids.remove(snapshot.id)
        self._arm_timer()
        if self.layer and self.layer._anchor is not None:
            self.layer.publish()

    def timeout_ms(self):
        if self.whisper:
            # A sender's 100 ms expiration must not turn a fullscreen message
            # into a flash. Every chip gets its configured reading interval.
            return (config.NOTIFICATIONS_WHISPER_CRITICAL_TIMEOUT_MS
                    if self.snapshot.urgency == 2 else config.NOTIFICATIONS_WHISPER_TIMEOUT_MS)
        base = self._service.resolve_display_timeout_ms(self.snapshot)
        return max(base, self.minimum_timeout_ms) if base > 0 else base

    def _cancel_timer(self):
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0

    def _arm_timer(self):
        self._cancel_timer()
        if self.snapshot and not self._hover and (not self.whisper or self._presented):
            timeout = self.timeout_ms()
            if timeout > 0:
                self._timer = GLib.timeout_add(timeout, self._expire)

    def _expire(self):
        self._timer = 0
        self.dismiss("timeout")
        return False

    def event(self, kind, *, inside=False, action=""):
        if not self.snapshot:
            return
        if kind == "presented":
            if self.whisper:
                self._presented = True
                self._arm_timer()
            return
        if kind == "hover":
            self._hover = inside
            self._arm_timer()
            return
        snapshot = self.snapshot
        if kind == "activate":
            keys = [item.key for item in snapshot.actions]
            selected = "default" if "default" in keys else (keys[0] if keys else "")
            if selected:
                self._invoke(snapshot.id, selected)
            if self._open:
                self._open(snapshot)
        elif kind == "action":
            if action not in {item.key for item in snapshot.actions}:
                return
            self._invoke(snapshot.id, action)
        elif kind != "close":
            return
        # What it did may already be showing something else on this same card.
        if self.snapshot is not None and self.snapshot.id == snapshot.id:
            self.dismiss("click")

    def dismiss(self, reason, *, emit=True):
        self._cancel_timer()
        snapshot, self.snapshot = self.snapshot, None
        if snapshot is None:
            return
        # Otherwise QML flies the card away (qml/stage/Letter.qml).
        if self.layer and (reason == "cancel" or not emit):
            self.layer.mark_immediate_close(snapshot.id)
        if emit:
            self._dismiss(snapshot, reason)

    def destroy(self):
        self._cancel_timer()
        self.layer = None


class QtWhisper(QtToast):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.whisper = True


class QtToastLayer:
    def __init__(self, shell_window):
        self._shell = shell_window
        self._cards = []
        self._anchor = None
        self.placement = "bell"
        self._immediate_close_ids: list[int] = []

    def payload(self):
        from ...identity import qt_toast_title
        from ...window_identity import anchor_button_geometry
        anchor = anchor_button_geometry(self._anchor) if self._anchor else None
        return {
            "items": [dict(self._card_payload(card), timeout_ms=card.timeout_ms(), slot=card.slot, window_title=qt_toast_title(card.slot))
                      for card in self._cards if card.snapshot],
            "immediate_close_ids": list(self._immediate_close_ids),
            "whisper": self.placement == "whisper",
            "width": config.NOTIFICATIONS_WHISPER_WIDTH if self.placement == "whisper" else config.NOTIFICATIONS_TOAST_WIDTH,
            "card_height": config.NOTIFICATIONS_WHISPER_MAX_HEIGHT if self.placement == "whisper" else config.NOTIFICATIONS_TOAST_MAX_HEIGHT,
            "anchor": {"x": anchor.left, "y": anchor.top, "width": anchor.width, "height": anchor.height} if anchor else {},
        }

    @staticmethod
    def _card_payload(card):
        item = serialize_notification(card.snapshot)
        if card.whisper:
            from ...widgets.notificaciones.notification_text import format_whisper_chip_text
            item["whisper_title"], item["whisper_body"] = format_whisper_chip_text(card.snapshot)
        return item

    def mark_immediate_close(self, note_id):
        self._immediate_close_ids = (self._immediate_close_ids + [int(note_id)])[-64:]

    def publish(self):
        host = getattr(self._shell, "qt_center", None)
        if host:
            host.publish_toasts(self.payload())

    def set_placement(self, placement):
        self.placement = placement

    def add_toast(self, toast):
        toast.layer = self
        if toast.snapshot is not None and toast.snapshot.id in self._immediate_close_ids:
            self._immediate_close_ids.remove(toast.snapshot.id)
        self._cards.append(toast)

    def remove_toast(self, toast):
        if toast in self._cards:
            self._cards.remove(toast)
        self.publish()

    def clear_toasts(self):
        self._cards.clear()
        self.publish()

    def show_for(self, anchor):
        self._anchor = anchor
        self.publish()

    def hide_layer(self):
        self._anchor = None
        self.publish()

    def destroy(self):
        self.clear_toasts()
