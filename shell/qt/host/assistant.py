"""The cat speaking (briefing, answers of the AI): one thing at a time, a new one replaces it.

Anything can make it speak: ``NotificationService.post_assistant(body=...)``.
The balloon always goes away by itself. With two buttons or more it is a question,
which stays waiting until it is answered (also by writing, ``QtAskPopup``) or expires.
"""
from __future__ import annotations

from typing import Any

from ... import config
from ..bridge.serialize import serialize_notification
from ...servicios.notificaciones.respuestas import elegir
from .toasts import QtToast

_INSISTENT_MS = 15_000  # alarms and reminders


def _speech_ms(text: str) -> int:
    """How long the cat moves its mouth: at the pace of somebody talking, and never too long."""
    return max(1500, min(8000, 600 + 60 * len(text)))


class _Balloon(QtToast):
    """Visible for as long as it takes to read it. How long its answer is awaited is the notification's own timeout."""

    def timeout_ms(self) -> int:
        if self.snapshot.expire_timeout_ms == 0:
            return _INSISTENT_MS
        written = self.snapshot.body + "".join(action.label for action in self.snapshot.actions)
        return max(6000, min(60_000, 4000 + 60 * len(written)))


class QtAssistant:
    def __init__(self, shell_window, service) -> None:
        self._shell = shell_window
        self._service = service
        self._card: QtToast | None = None
        self._waiting: list[int] = []  # questions without an answer, the last one at the end

    def present(self, snapshot) -> None:
        previous = self._card.snapshot if self._card is not None else None
        if previous is None:
            self._card = _Balloon(self._service, on_invoke_action=self._service.invoke_action, on_dismiss=self._dismissed)
        # The same card otherwise: it knows whether the pointer is over it.
        self._card.show_notification(snapshot)
        if len(snapshot.actions) > 1:
            self._waiting.append(snapshot.id)
        if previous is not None and previous.id != snapshot.id:
            current = self._service.get(previous.id)
            if current is not None and not current.expired and not current.dismissed:
                self._forget(previous, self._service.expire)
        self._publish()
        self._talk(_speech_ms(self.payload()["text"]))

    def question(self) -> dict[str, Any] | None:
        """What it asked and nobody has answered yet."""
        self._waiting = [note_id for note_id in self._waiting
                         if (current := self._service.get(note_id)) is not None and not current.dismissed and not current.expired]
        if not self._waiting:
            return None
        snapshot = self._service.get(self._waiting[-1])
        return {"id": str(snapshot.id), "text": snapshot.body, "options": [action.label for action in snapshot.actions]}

    def answer(self, text: str, question: str) -> bool:
        """Press the button that was written. False: it was not an answer to that question."""
        self.question()
        note_id = next((n for n in self._waiting if str(n) == question), None)
        key = elegir(text, self._service.get(note_id).actions) if note_id is not None else ""
        return bool(key) and self._service.invoke_action(note_id, key)

    def answered(self, payload: tuple[int, str]) -> None:
        """A button was pressed, here, in the history or by writing it."""
        note_id = payload[0]
        if note_id in self._waiting:
            self._waiting.remove(note_id)
        if self.showing(note_id):
            self._card.dismiss("click")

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
        """Small talk (urgency 0) does not stay in the history, and a question goes on waiting."""
        if snapshot.id in self._waiting:
            return
        (self._service.dismiss if snapshot.urgency <= 0 else otherwise)(snapshot.id)

    def _dismissed(self, snapshot, reason: str) -> None:
        self._card = None
        self._publish()
        self._talk(0)
        if reason == "timeout":
            self._forget(snapshot, self._service.expire)
        else:
            if snapshot.id in self._waiting:
                self._waiting.remove(snapshot.id)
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
