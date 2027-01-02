"""Saluda una vez por encendido, según la hora, el día y lo que haya pendiente.

Se arma con hasta tres piezas de ``frases.py``: el saludo, un comentario y lo
que conviene saber. Recuerda lo último que dijo para no repetirse.
"""
from __future__ import annotations

import json
import random
import re
from calendar import monthrange
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Sequence

from gi.repository import GLib

from ...models import TASK_STATUS_OVERDUE, TASK_STATUS_PENDING
from ...runtime_paths import greeting_path
from ..charla.gramatica import elegir as una
from ..clima import presentacion
from ..recordatorios import decir
from ..recordatorios.entender import llano
from ..recordatorios.repetir import DIAS
from ..sesion import claim_session
from ..sistema.battery import read_battery
from .frases import COMENTARIOS, DATOS, FECHAS, SALUDOS

_ESPERA_SEC = 6  # que ya estén la barra y las tareas de AidyC
_REINTENTO_SEC = 10
_VISIBLE_MS = 20_000
_PIEZAS = 3
_AUSENTE_DIAS = 3
_NO_REPETIR = 60
_BATERIA_BAJA = 25
_LLUVIA_MM, _CALOR, _FRIO = 1.0, 32, 12
_HOLA = re.compile(r"\W*(?:hola+|holi+s?|hey|ey|buenas|buen dia|buenos dias|buenas (?:tardes|noches)|quiubo|que hubo|que mas|que tal|"
                   r"como (?:estas|vas|andas))(?:\W+(?:hola|buenas|buenos dias|buenas (?:tardes|noches)|que mas|que tal|todo bien|"
                   r"como (?:estas|vas|andas)|otra vez|de nuevo|que haces|amig[oa]|gatit[oa]|gat[oa]|michi))*\W*")


def franja(hora: int) -> str:
    return ("madrugada" if hora < 5 else "temprano" if hora < 7 else "manana" if hora < 12
            else "tarde" if hora < 19 else "noche")


class Saludo:
    def __init__(self, notifications: Any, *, tareas: Callable[[], Sequence[Any]], recordatorio: Callable[[], dict[str, Any] | None],
                 clima: Any, hablando: Callable[[], bool], bloqueada: Callable[[], bool], bateria: Callable[[], Any] = read_battery,
                 path: Path | None = None, reloj: Callable[[], datetime] = datetime.now) -> None:
        self._avisos, self._tareas, self._recordatorio, self._clima = notifications, tareas, recordatorio, clima
        self._hablando, self._bloqueada, self._bateria, self._reloj = hablando, bloqueada, bateria, reloj
        self._path = path or greeting_path()
        self._source = 0

    def start(self, encendido: bool) -> None:
        # Se apunta aunque esté apagado: encenderlo y reiniciar Jugoo no debe saludar a media sesión.
        if claim_session("saludo") and encendido:
            self._source = GLib.timeout_add_seconds(_ESPERA_SEC, self._al_prender)

    def close(self) -> None:
        if self._source:
            GLib.source_remove(self._source)
            self._source = 0

    def _al_prender(self) -> bool:
        self._source = 0
        if self._avisos.paused:
            return False
        if self._bloqueada() or self._hablando():  # el recado que ya está diciendo importa más
            self._source = GLib.timeout_add_seconds(_REINTENTO_SEC, self._al_prender)
            return False
        self.saludar()
        return False

    def saludar(self) -> None:
        self._decir(self.componer())

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """Contesta si solo le están saludando."""
        if not _HOLA.fullmatch(llano(frase)):
            return False, None
        self._decir(self.componer(escrito=True))
        return True, None

    def _decir(self, texto: str) -> None:
        self._avisos.post_assistant(body=texto, expire_timeout_ms=_VISIBLE_MS)

    # ── armarlo ──
    def componer(self, *, escrito: bool = False) -> str:
        ahora = self._reloj()
        ultima, usadas = self._leer()
        # Lo de antes de las 5 aún es la noche anterior: no cuenta como otro día.
        dias = ((ahora - timedelta(hours=5)).date() - (ultima - timedelta(hours=5)).date()).days if ultima else 1
        grupo = "hola" if escrito else "ausente" if dias >= _AUSENTE_DIAS else "vuelve" if dias == 0 else franja(ahora.hour)

        def elegir(frases: Sequence[str], **valores: Any) -> str:
            return una(frases, usadas).format(**{"hora": f"{ahora.hour}:{ahora.minute:02d}", "dia": DIAS[ahora.weekday()], "dias": dias, **valores})

        piezas = [elegir(SALUDOS[grupo])]
        datos = self._datos(ahora)
        fecha = FECHAS.get((ahora.month, ahora.day))
        if not escrito and fecha:
            piezas.append(elegir(fecha))
        piezas += [elegir(DATOS[clave], **valores) for clave, valores in datos[:_PIEZAS - len(piezas)]]
        if not escrito and len(piezas) < _PIEZAS and not fecha:
            piezas.insert(1, elegir(self._comentarios(ahora)))
        self._guardar(ultima if escrito else ahora, usadas)
        return " ".join(piezas)

    @staticmethod
    def _comentarios(ahora: datetime) -> tuple[str, ...]:
        grupos = [llano(DIAS[ahora.weekday()]), "siempre"]
        if ahora.day in {15, monthrange(ahora.year, ahora.month)[1]}:
            grupos.append("quincena")
        if ahora.day == 1:
            grupos.append("mes_nuevo")
        # Primero el grupo y luego la frase: si no, los generales taparían a los del día.
        return COMENTARIOS[random.choice(grupos)]

    def _datos(self, ahora: datetime) -> list[tuple[str, dict[str, Any]]]:
        """Lo que conviene saber, lo más importante primero."""
        datos: list[tuple[str, dict[str, Any]]] = []
        bateria = self._bateria()
        if bateria is not None and not bateria.plugged and bateria.percent <= _BATERIA_BAJA:
            datos.append(("bateria", {"bateria": bateria.percent}))
        if recado := self._recordatorio():
            hora = decir.dia_y_hora(recado["cuando"], ahora)
            datos.append(("recordatorio", {"hora": hora[:1].upper() + hora[1:], "hora_min": hora.removeprefix("a "),
                                           "que": decir.en_lista(recado["que"], recado["tipo"])}))
        tareas = self._tareas()
        pendientes = [t.title for t in tareas if t.status == TASK_STATUS_PENDING]
        vencidas = [t.title for t in tareas if t.status == TASK_STATUS_OVERDUE]
        if pendientes:
            datos.append(("una_tarea" if len(pendientes) == 1 else "tareas", {"n": len(pendientes), "que": decir.en_frase(pendientes[0])}))
        elif vencidas:
            datos.append(("vencidas", {"que": decir.en_frase(vencidas[0])}))
        datos += self._tiempo(ahora)
        if not tareas and not datos and ahora.weekday() < 5:
            datos.append(("sin_tareas", {}))
        return datos

    def _tiempo(self, ahora: datetime) -> list[tuple[str, dict[str, Any]]]:
        ajustes, estado = self._clima.ajustes(), self._clima.estado()
        epoch = ahora.timestamp()
        if not ajustes["mostrar"] or epoch - (estado.get("obtenido") or 0) > 24 * 3600:
            return []
        # Solo lo que queda del día: la lluvia de esta mañana ya no importa.
        dias = presentacion.dias([t for t in estado.get("serie") or [] if t["t"] > epoch - 3600], ahora.astimezone())
        if not dias or dias[0]["dia"] != ahora.date():
            return []
        hoy = dias[0]
        if hoy["lluvia"] >= _LLUVIA_MM:
            return [("lluvia", {})]
        for clave, grados, toca in (("calor", hoy["max"], hoy["max"] >= _CALOR), ("frio", hoy["min"], hoy["max"] <= _FRIO)):
            if toca:
                return [(clave, {"temp": presentacion.grados(grados, ajustes["unidad"])})]
        return []

    # ── memoria ──
    def _leer(self) -> tuple[datetime | None, list[str]]:
        try:
            datos = json.loads(self._path.read_text(encoding="utf-8"))
            ultima = datetime.fromisoformat(datos["ultima"]) if datos["ultima"] else None
            return ultima, [str(f) for f in datos["usadas"]]
        except (OSError, ValueError, KeyError, TypeError):
            return None, []  # se pierde solo el no repetirse

    def _guardar(self, ultima: datetime | None, usadas: list[str]) -> None:
        datos = {"ultima": ultima.isoformat(timespec="seconds") if ultima else "", "usadas": usadas[-_NO_REPETIR:]}
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(datos, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError as error:
            print(f"shell: saludo: no se pudo guardar: {error}", flush=True)
