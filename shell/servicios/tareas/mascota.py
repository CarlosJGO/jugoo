"""Las tareas, por la mascota: recuerda las de hoy, las apunta y las enseña.

Cuándo recordar lo deciden las reglas del vigilante (``vigilancia/politica.py``):
al caer la tarde, o antes si llevas un buen rato distraído, y cada vez con más
espacio entre avisos. Aquí no hay otro proceso: es un reloj de este, y solo
mientras quede algo pendiente para hoy.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Callable

from gi.repository import GLib

from ... import config
from ...eventbus import EventBus
from ...models import (
    TASK_REPEAT_DAILY,
    TASK_REPEAT_MONTHLY,
    TASK_REPEAT_NONE,
    TASK_STATUS_OVERDUE,
    TASK_STATUS_PENDING,
    TaskSnapshot,
)
from ..notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from ..recordatorios import decir
from ..recordatorios.entender import entender_dia, llano
from .aidyc_service import AIDYC_TASKS_CHANGED
from .panel import is_aidyc_id, is_mine
from .tasks import TASKS_CHANGED
from .vigilancia.config import WatcherConfig
from .vigilancia.contexto import ContextDetector
from .vigilancia.estado import ReminderState, default_reminder_state
from .vigilancia.politica import choose_reminder, cooldown_seconds

HECHA, LUEGO, DESHACER = "hecha", "luego", "deshacer"
_VISIBLE_MS = 45_000
_ESPERA_MS = 60 * 60_000  # la respuesta; el globo se va antes
_EN_LISTA = 8
_NUEVA = re.compile(r"\W*(?:(?:oye|porfa|por favor)\W+)?(?:(?:anota|apunta|agrega|anade|crea|pon|guarda)(?:me|r)?\s+)?"
                    r"(?:(?:una|como)\s+)?(?:nueva\s+)?tarea(?:\s+nueva)?\b\s*[:,]?")
_RECORDATORIO = re.compile(r"\b(?:recuerd|recordar|avisa)")
_CUALES = re.compile(r"\W*(?:(?:que|cuales|cuantas|mis|ver|muestra(?:me)?|lista|dime|tengo)\b.*\btareas|tareas|"
                     r"que (?:tengo|me (?:falta|queda)|falta|queda) ?(?:pendiente|para hoy|(?:que|por) hacer))(?: (?:tengo|hay|pendientes?|para|de|hoy|son|mis))*\W*$")


class TareasMascota:
    def __init__(self, event_bus: EventBus, tareas: Any, aidyc: Any, notifications: Any, *,
                 hablando: Callable[[], bool], bloqueada: Callable[[], bool],
                 reloj: Callable[[], datetime] = datetime.now, memoria: ReminderState | None = None) -> None:
        self._bus, self._tareas, self._aidyc, self._avisos = event_bus, tareas, aidyc, notifications
        self._hablando, self._bloqueada, self._reloj = hablando, bloqueada, reloj
        self._memoria = memoria if memoria is not None else default_reminder_state()
        self._contexto = ContextDetector(event_bus)
        self._source = 0
        self._dichas: dict[int, str] = {}  # aviso → tarea
        self._nuevas: dict[int, str] = {}
        self._ultima, self.creado = "", datetime.min  # la que corrige «mejor para mañana»
        self._suscrito = ((NOTIFICATION_ACTION_INVOKED, self._contestado), (TASKS_CHANGED, self.ajustar),
                          (AIDYC_TASKS_CHANGED, self.ajustar))

    def start(self) -> None:
        for evento, funcion in self._suscrito:
            self._bus.subscribe(evento, funcion)
        self.ajustar()

    def close(self) -> None:
        for evento, funcion in self._suscrito:
            self._bus.unsubscribe(evento, funcion)
        self._parar()

    def ajustar(self, *_cambio: object) -> None:
        """El reloj corre solo si está encendido en Configuración y queda algo para hoy."""
        pendientes = {t.id for t in self.de_hoy() if t.status == TASK_STATUS_PENDING}
        for numero in [numero for numero, tarea in self._dichas.items() if tarea not in pendientes]:
            del self._dichas[numero]
            self._avisos.expire(numero)  # hecha en el panel: ya no hay nada que contestar
        hace_falta = config.TASK_WATCHER_ENABLED and bool(pendientes)
        if not hace_falta:
            self._parar()
        elif not self._source:
            self._source = GLib.timeout_add_seconds(config.TASK_WATCHER_POLL_INTERVAL_SEC, self.revisar)

    def _parar(self) -> None:
        if self._source:
            GLib.source_remove(self._source)
            self._source = 0

    def de_hoy(self) -> tuple[TaskSnapshot, ...]:
        """Las de hoy y las vencidas; de AidyC, las mías con fecha."""
        locales = self._tareas.snapshot.tasks
        aidyc = self._aidyc.provider
        if aidyc is None or aidyc.needs_login:
            return locales
        hoy = self._reloj().date()
        usuario = aidyc.identity.usuario
        mias = {link.local_id for link in aidyc.links() if is_mine(link.snapshot, usuario)}
        return (*locales, *(t for t in aidyc.board(hoy) if t.id in mias and t.due_date and t.due_date <= hoy.isoformat()))

    def de_dia(self, dia: date) -> tuple[TaskSnapshot, ...]:
        """Las que quedan por hacer ese día, para la agenda."""
        if dia == self._reloj().date():
            tareas = self.de_hoy()
        else:
            tareas = self._tareas.tasks_for_date(dia)
            aidyc = self._aidyc.provider
            if aidyc is not None and not aidyc.needs_login:
                usuario = aidyc.identity.usuario
                mias = {link.local_id for link in aidyc.links() if is_mine(link.snapshot, usuario)}
                tareas = (*tareas, *(t for t in aidyc.board(dia) if t.id in mias and t.due_date == dia.isoformat()))
        return tuple(t for t in tareas if t.status in {TASK_STATUS_PENDING, TASK_STATUS_OVERDUE})

    # ── recordar ──
    def revisar(self) -> bool:
        # Si habla de otra cosa, está en «no molestar» o no hay nadie delante, ya habrá otro momento.
        if self._avisos.paused or self._hablando() or self._bloqueada():
            return True
        ahora = self._reloj()
        ajustes = WatcherConfig.from_shell()
        actividad = self._contexto.snapshot(now=ahora.timestamp())
        tareas = self.de_hoy()
        decision = choose_reminder(tareas, self._memoria, actividad, now=ahora, config=ajustes)
        tarea = decision.snapshot
        if not decision.should_notify or tarea is None:
            return True
        minutos = int(actividad.distracted_for_sec // 60) if decision.reason == "distracted" else 0
        texto = decir.tarea(tarea.title, minutos)
        mas = sum(t.status == TASK_STATUS_PENDING for t in tareas) - 1
        aviso = self._avisos.post_assistant(
            body=texto, meta="Vence hoy" + (f" · y {mas} más" if mas else ""), expire_timeout_ms=_ESPERA_MS,
            actions=((HECHA, "Ya la hice"), (LUEGO, "En una hora")))
        if aviso is not None:
            self._dichas[aviso.id] = tarea.id
            veces = self._memoria.memory(tarea.id).reminder_count + 1
            self._memoria.mark_notified(tarea.id, tarea.period_key, ahora.timestamp(), message=texto,
                                        cooldown_sec=cooldown_seconds(veces, ajustes.reminder_cooldown_sec))
        return True

    def _contestado(self, payload: tuple[int, str]) -> None:
        numero, accion = payload
        if accion == DESHACER and numero in self._nuevas:
            self._tareas.delete(self._nuevas.pop(numero))
        elif numero in self._dichas:
            tarea = self._dichas.pop(numero)
            if accion == LUEGO:
                self._memoria.snooze(tarea, self._reloj().timestamp() + config.TASK_WATCHER_SNOOZE_LONG_SEC)
            elif accion == HECHA:
                self._hecha(tarea)

    def _hecha(self, cual: str) -> None:
        pendientes = {t.id for t in self.de_hoy() if t.status == TASK_STATUS_PENDING}
        if cual not in pendientes:  # ya la marcó en el panel: otro toque la reabriría
            return
        (self._aidyc if is_aidyc_id(cual) else self._tareas).toggle(cual)
        quedan = len(pendientes) - 1
        self._avisos.post_assistant(body="¡Listo! No te queda nada para hoy." if not quedan else
                                    f"¡Una menos! {'Te queda una' if quedan == 1 else f'Te quedan {quedan}'} para hoy.")

    # ── lo que se le escribe ──
    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        plano = llano(frase)
        if _CUALES.match(plano):
            self._avisos.post_assistant(body=self._lista(), expire_timeout_ms=_VISIBLE_MS)
            return True, None
        nueva = _NUEVA.match(plano)
        if not nueva or _RECORDATORIO.search(plano):
            return False, None
        ahora = self._reloj()
        que, fecha, regla, falta = entender_dia(frase[nueva.end():], ahora)
        if falta:
            return True, falta
        if not que:
            return True, "¿Qué tarea? Añádela y pulsa Enter"
        clase, _, valor = regla.partition(":")
        repite = {"": TASK_REPEAT_NONE, "mes": TASK_REPEAT_MONTHLY}.get(clase, TASK_REPEAT_DAILY if valor == "0123456" else "")
        if not repite:
            return True, "Las tareas solo se repiten cada día o cada mes. Para eso, pídeme un recordatorio"
        titulo = que[:1].upper() + que[1:]
        tarea = self._tareas.add_task(titulo, repeat=repite, due_date=fecha.isoformat(),
                                      month_day=int(valor) if repite == TASK_REPEAT_MONTHLY else 1)
        self._ultima, self.creado = tarea.id, ahora
        cuando = decir.en_palabras(regla) if regla else decir.dia(fecha, ahora.date())
        aviso = self._avisos.post_assistant(body=f"Apuntada para {cuando}: {titulo}.", actions=((DESHACER, "Deshacer"),))
        if aviso is not None:
            self._nuevas[aviso.id] = tarea.id
        return True, None

    def corregir(self, resto: str) -> tuple[bool, str | None]:
        """«mejor para el viernes»: cambia el día de la última que se apuntó."""
        tarea = next((t for t in self._tareas.records() if t.id == self._ultima), None)
        if tarea is None or tarea.repeat != TASK_REPEAT_NONE:
            return False, None
        ahora = self._reloj()
        que, fecha, regla, falta = entender_dia(resto, ahora)
        if que or regla or falta:
            return True, falta or "¿Para qué día la cambio? Por ejemplo, «mejor el viernes»"
        self._tareas.update_task(tarea.id, tarea.title, notes=tarea.notes, due_date=fecha.isoformat(),
                                 category_id=tarea.category_id, priority_id=tarea.priority_id)
        self.creado = ahora
        aviso = self._avisos.post_assistant(body=f"Cambiada para {decir.dia(fecha, ahora.date())}: {tarea.title}.", actions=((DESHACER, "Quitarla"),))
        if aviso is not None:
            self._nuevas[aviso.id] = tarea.id
        return True, None

    def _lista(self) -> str:
        abiertas = [t for t in self.de_hoy() if t.status in {TASK_STATUS_PENDING, TASK_STATUS_OVERDUE}]
        if not abiertas:
            return "No tienes tareas para hoy."
        lineas = [f"• {t.title}{' (vencida)' if t.status == TASK_STATUS_OVERDUE else ''}" for t in abiertas[:_EN_LISTA]]
        if len(abiertas) > _EN_LISTA:
            lineas.append(f"y {len(abiertas) - _EN_LISTA} más")
        return "\n".join(lineas)
