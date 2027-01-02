"""What is written to the cat: what it understands by itself (sums, its memory, dates, tasks, reminders, talk, files…), or a question to the AI."""

from __future__ import annotations

import re
import threading
from itertools import chain
from typing import Any, Callable, Sequence

from gi.repository import GLib

from .. import config
from ..servicios.hilo.entender import erratas, partir, pide, sin_nombre
from ..servicios.recordatorios.entender import llano

_NEXT_MS, _NEXT_TRIES = 500, 9
# What to try when it did not understand: the one that has to do with what was written, or any.
_EXAMPLES = tuple((re.compile(words), example) for words, example in (
    (r"list|compr|mercad|falta", "agrega leche a la lista"), (r"gast|pag|plata|cost|diner", "gasté 20 mil en almuerzo"),
    (r"tarea|pendient|hacer", "tarea: pagar la luz mañana"), (r"bater|pc|compu|lent|disco|memori", "cómo está el PC"),
    (r"habit|dias|cuenta|ejercic", "lleva la cuenta de ejercicio"), (r"abr|archiv|carpet|foto|document", "abre descargas"),
    (r"ayer|semana|hice", "qué hice ayer"), (r"clima|lluv|sol|frio", "va a llover mañana"),
    (r"", "recuérdame en 20 comer"),
))


def ejemplo(frase: str) -> str:
    plano = llano(frase)
    return next(example for words, example in _EXAMPLES if words.search(plano))


class AiPromptController:
    """Its window is ``QtAskPopup``; the answer arrives as a notification."""

    def __init__(self, shell_window, notifications: Any, *, close_other_overlays: Callable[[], None],
                 reminders: Any = None, files: Any = None, tasks: Any = None,
                 greeting: Any = None, sums: Any = None, talk: Any = None, assistant: Any = None,
                 thread: Any = None, memory: Any = None, agenda: Any = None, relay: Any = None, lessons: Any = None, know: Any = None, machine: Any = None, notebook: Any = None, history: Any = None,
                 names: Callable[[], Sequence[str]] = tuple) -> None:
        self._shell_window = shell_window
        self._notifications = notifications
        self._close_other_overlays = close_other_overlays
        self._reminders = reminders
        # In this order: «tarea: pagar la luz mañana» is a task, not a reminder.
        # And «recuerda que la placa es…» is for its memory: a reminder needs a moment.
        # «Cuando te diga X, abre Y» has other orders inside, and an answer to its question can look like anything: first.
        self._skills = tuple(filter(None, (lessons, thread, know, greeting, relay, machine, notebook, sums, history, memory, agenda, tasks, reminders, talk, files)))
        self._lessons = lessons
        self._thread = thread
        self._names = names  # of the cat that is in the bar now
        self._talk = talk
        self._pending: list[str] = []  # the other orders of «abre descargas y recuérdame…»
        self._pending_source = self._waited = 0
        self._files = files
        self._assistant = assistant
        self._skill_asked = False  # «¿te lo recuerdo…?», in the box itself: that «sí» is for it
        self._busy = False

    def toggle(self) -> None:
        self._skill_asked = False
        qt = self._shell_window.qt_center
        if not qt.showing("ask"):
            self._close_other_overlays()
            if self._files is not None:
                self._files.preparar()
        qt.toggle(view="ask")

    def close(self) -> None:
        qt = getattr(self._shell_window, "qt_center", None)
        if qt is not None and qt.showing("ask"):
            qt.hide()

    def ask(self, text: str, question: str = "") -> str | None:
        """Why it cannot be asked now, or nothing. ``question``: the one of the cat that the box was showing."""
        cleaned = sin_nombre(text.strip(), self._names())
        if not cleaned:
            return "Escribe algo primero"
        if self._talk is not None and self._talk.apoyar(cleaned):
            return None
        skill_asked, self._skill_asked = self._skill_asked, False
        if question and not skill_asked and self._assistant.answer(cleaned, question):
            return None
        if self._lessons is not None:
            cleaned = self._lessons.traducir(cleaned)
        whole = self._thread is None or self._lessons is not None and self._lessons.es_leccion(cleaned)
        first, *self._pending = [cleaned] if whole else partir(cleaned)
        handled, problem = self._understand(first)
        if handled and not problem and self._pending:
            self._wait_for_next()
        elif self._pending:  # the first one was not clear: nothing was done, and the whole text stays in the box
            self._pending = []
            if not handled:
                handled, problem = self._understand(cleaned)
        if handled:
            self._skill_asked = bool(problem)
            return problem
        if self._reminders is not None and not config.TASK_WATCHER_AI_ENABLED:
            if question:
                return "No te entendí. Elige una de las respuestas, o pídeme otra cosa"
            self._reminders.no_entendida(cleaned)
            return f"Eso todavía no lo sé hacer. Prueba «{ejemplo(cleaned)}», o «ayuda»"
        if self._busy:
            return "Todavía estoy pensando la respuesta anterior"
        self._busy = True
        threading.Thread(target=self._run_ask, args=(cleaned,), name="jugoo-ai-ask", daemon=True).start()
        return None

    def _understand(self, text: str) -> tuple[bool, str | None]:
        """Whoever it is for does it: as written, following the previous one, or without its typos."""
        doubt: str | None = None
        for phrase in (text,) if self._thread is None else chain(
                (text,), filter(None, (self._thread.sigue(text),)), {sin_nombre(text, self._names(), dudoso=True)} - {text}, erratas(text)):
            if doubt and (pide(text) or not pide(phrase)):
                continue  # «recuerdme en 20 comer» is clearer without its typo; anything else, let it answer the doubt
            for skill in self._skills:
                handled, problem = skill.pedir(phrase)
                if handled and not problem:
                    if self._thread is not None and skill is not self._thread:
                        self._thread.entendida(phrase)
                    return True, None
                if handled:
                    doubt = doubt or problem
                    break
        return bool(doubt), doubt

    def _wait_for_next(self) -> None:
        self._waited = 0
        if not self._pending_source:
            self._pending_source = GLib.timeout_add(_NEXT_MS, self._next)

    def _next(self) -> bool:
        """The next order, when the balloon of the one before has been read: there is only one balloon."""
        self._waited += 1
        if self._assistant.speaking and self._waited < _NEXT_TRIES:
            return True
        self._waited = 0
        text = self._pending.pop(0) if self._pending else ""
        if text:
            handled, problem = self._understand(text)
            if problem or not handled:
                self._notifications.post_assistant(body=f"Lo otro no lo hice, «{text}». {problem or 'No lo entendí.'}")
        if self._pending:
            return True
        self._pending_source = 0
        return False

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
