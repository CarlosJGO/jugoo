"""Jugoo speaking (briefing, answers of the AI): one card at a time, a new one replaces it."""
from __future__ import annotations

from typing import Any

from ... import config
from ...models import assistant_source_label
from ..bridge.serialize import serialize_notification
from .toasts import QtToast

_USUAL = "te está hablando"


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
                self._service.expire(previous.id)
        self._publish()

    def clear(self) -> None:
        """Hide it; in the history it stays as it was."""
        if self._card is not None:
            self._card.dismiss("cancel", emit=False)
            self._card = None
            self._publish()

    def handle_event(self, payload: dict[str, Any]) -> bool:
        if self._card is None or self._card.snapshot.id != payload["id"]:
            return False
        if payload["kind"] in {"hover", "close"}:
            self._card.event(payload["kind"], inside=bool(payload.get("inside")))
        return True

    def _dismissed(self, snapshot, reason: str) -> None:
        self._card = None
        self._publish()
        if reason == "timeout":
            self._service.expire(snapshot.id)
        else:
            current = self._service.get(snapshot.id)
            if current is not None and not current.read:
                self._service.mark_read(snapshot.id)

    def payload(self) -> dict[str, Any]:
        if self._card is None:
            return {"visible": False}
        snapshot = self._card.snapshot
        meta = (snapshot.meta or "").strip()
        return dict(serialize_notification(snapshot), visible=True,
                    text=(snapshot.body or snapshot.summary or "").strip(),
                    subtitle=meta if meta.casefold() not in {"", "te responde"} else _USUAL,
                    origin=assistant_source_label(snapshot.source),
                    top=config.ASSISTANT_TOP_MARGIN, width=config.ASSISTANT_CARD_WIDTH,
                    max_height=config.ASSISTANT_CARD_MAX_HEIGHT, message_max=config.ASSISTANT_CARD_MESSAGE_MAX_HEIGHT)

    def _publish(self) -> None:
        host = getattr(self._shell, "qt_center", None)
        if host is not None:
            host.publish_assistant(self.payload())
