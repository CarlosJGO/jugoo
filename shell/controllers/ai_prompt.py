"""Toggle the question to the AI and ask it off the main thread."""

from __future__ import annotations

import threading
from typing import Any, Callable

from gi.repository import GLib


class AiPromptController:
    """Its window is ``QtAskPopup``; the answer arrives as a notification."""

    def __init__(self, shell_window, notifications: Any, *, close_other_overlays: Callable[[], None]) -> None:
        self._shell_window = shell_window
        self._notifications = notifications
        self._close_other_overlays = close_other_overlays
        self._busy = False

    def toggle(self) -> None:
        qt = self._shell_window.qt_center
        if not qt.showing("ask"):
            self._close_other_overlays()
        qt.toggle(view="ask")

    def close(self) -> None:
        qt = getattr(self._shell_window, "qt_center", None)
        if qt is not None and qt.showing("ask"):
            qt.hide()

    def ask(self, text: str) -> str | None:
        """Why it cannot be asked now, or nothing."""
        cleaned = text.strip()
        if not cleaned:
            return "Escribe algo primero"
        if self._busy:
            return "Todavía estoy pensando la respuesta anterior"
        self._busy = True
        threading.Thread(target=self._run_ask, args=(cleaned,), name="jugoo-ai-ask", daemon=True).start()
        return None

    def _run_ask(self, text: str) -> None:
        from ..servicios.tareas.ask import run_user_ask

        try:
            run_user_ask(text, notifications=self._notifications)
        except Exception as error:  # noqa: BLE001
            print(f"shell: ai ask failed: {error}", flush=True)

            def _fallback() -> bool:
                try:
                    self._notifications.post_assistant(
                        body="No pude consultar al modelo ahora.",
                        meta="Error al preguntar",
                        source="fallback",
                        expire_timeout_ms=12_000,
                    )
                except Exception:
                    pass
                return False

            GLib.idle_add(_fallback)
        finally:
            GLib.idle_add(self._clear_busy)

    def _clear_busy(self) -> bool:
        self._busy = False
        return False
