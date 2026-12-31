"""What is written to the cat: what it understands by itself (greetings, sums, tasks, reminders, talk, files), or a question to the AI."""

from __future__ import annotations

import threading
from typing import Any, Callable

from gi.repository import GLib

from .. import config


class AiPromptController:
    """Its window is ``QtAskPopup``; the answer arrives as a notification."""

    def __init__(self, shell_window, notifications: Any, *, close_other_overlays: Callable[[], None],
                 reminders: Any = None, files: Any = None, tasks: Any = None,
                 greeting: Any = None, sums: Any = None, talk: Any = None, assistant: Any = None) -> None:
        self._shell_window = shell_window
        self._notifications = notifications
        self._close_other_overlays = close_other_overlays
        self._reminders = reminders
        # In this order: «tarea: pagar la luz mañana» is a task, not a reminder.
        self._skills = tuple(filter(None, (greeting, sums, tasks, reminders, talk, files)))
        self._assistant = assistant
        self._skill_asked = False  # «¿te lo recuerdo…?», in the box itself: that «sí» is for it
        self._busy = False

    def toggle(self) -> None:
        self._skill_asked = False
        qt = self._shell_window.qt_center
        if not qt.showing("ask"):
            self._close_other_overlays()
        qt.toggle(view="ask")

    def close(self) -> None:
        qt = getattr(self._shell_window, "qt_center", None)
        if qt is not None and qt.showing("ask"):
            qt.hide()

    def ask(self, text: str, question: str = "") -> str | None:
        """Why it cannot be asked now, or nothing. ``question``: the one of the cat that the box was showing."""
        cleaned = text.strip()
        if not cleaned:
            return "Escribe algo primero"
        skill_asked, self._skill_asked = self._skill_asked, False
        if question and not skill_asked and self._assistant.answer(cleaned, question):
            return None
        for skill in self._skills:
            handled, problem = skill.pedir(cleaned)
            if handled:
                self._skill_asked = bool(problem)
                return problem
        if self._reminders is not None and not config.TASK_WATCHER_AI_ENABLED:
            if question:
                return "No te entendí. Elige una de las respuestas, o pídeme otra cosa"
            self._reminders.no_entendida(cleaned)
            return "Eso todavía no lo sé hacer. Prueba «recuérdame en 20 comer» o «abre descargas»"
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
