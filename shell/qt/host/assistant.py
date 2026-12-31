"""The cat speaking (briefing, answers of the AI): one thing at a time, a new one replaces it.

Anything can make it speak: ``NotificationService.post_assistant(body=...)``.
"""
from __future__ import annotations

from typing import Any

from ... import config
from ..bridge.serialize import serialize_notification
from .toasts import QtToast


def _speech_ms(text: str) -> int:
    """How long the cat moves its mouth: at the pace of somebody talking, and never too long."""
    return max(1500, min(8000, 600 + 60 * len(text)))


class QtAssistant:
    def __init__(self, shell_window, service) -> None:
        self._shell = shell_window
        self._service = service
        self._card: QtToast | None = None

    def present(self, snapshot) -> None:
        previous = self._card.snapshot if self._card is not None else None
        if previous is None:
            self._card = QtToast(self._service, on_invoke_action=self._service.invoke_action, on_dismiss=self._dismissed)
        # The same card otherwise: it knows whether the pointer is over it.
        self._card.show_notification(snapshot)
        if previous is not None and previous.id != snapshot.id:
            current = self._service.get(previous.id)
            if current is not None and not current.expired and not current.dismissed:
                self._forget(previous, self._service.expire)
        self._publish()
        self._talk(_speech_ms(self.payload()["text"]))

    @property
    def speaking(self) -> bool:
        return self._card is not None

    def showing(self, note_id: int) -> bool:
        return self._card is not None and self._card.snapshot.id == note_id

    def clear(self) -> None:
        """Hide it; in the history it stays as it was."""
        if self._card is not None:
            self._card.dismiss("cancel", emit=False)
            self._card = None
            self._publish()
            self._talk(0)

    def handle_event(self, payload: dict[str, Any]) -> bool:
        if self._card is None or self._card.snapshot.id != payload["id"]:
            return False
        if payload["kind"] in {"hover", "close", "activate", "action"}:
            self._card.event(payload["kind"], inside=bool(payload.get("inside")), action=payload.get("action", ""))
        return True

    def _forget(self, snapshot, otherwise) -> None:
        """Small talk (urgency 0) does not stay in the history."""
        (self._service.dismiss if snapshot.urgency <= 0 else otherwise)(snapshot.id)

    def _dismissed(self, snapshot, reason: str) -> None:
        self._card = None
        self._publish()
        self._talk(0)
        if reason == "timeout":
            self._forget(snapshot, self._service.expire)
        else:
            current = self._service.get(snapshot.id)
            if current is not None and not current.read:
                self._service.mark_read(snapshot.id)
            elif current is not None:
                self._forget(snapshot, lambda _id: None)

    def payload(self) -> dict[str, Any]:
        if self._card is None:
            return {"visible": False}
        snapshot = self._card.snapshot
        meta = (snapshot.meta or "").strip()
        return dict(serialize_notification(snapshot), visible=True,
                    text=(snapshot.body or snapshot.summary or "").strip(),
                    subtitle=meta if meta.casefold() != "te responde" else "",
                    width=config.ASSISTANT_CARD_WIDTH,
                    max_height=config.ASSISTANT_CARD_MAX_HEIGHT, message_max=config.ASSISTANT_CARD_MESSAGE_MAX_HEIGHT)

    def _talk(self, ms: int) -> None:
        cat = getattr(self._shell, "keyboard_cat", None)
        if cat is not None:
            cat.hablar(ms)

    def _publish(self) -> None:
        host = getattr(self._shell, "qt_center", None)
        if host is not None:
            host.publish_assistant(self.payload())
