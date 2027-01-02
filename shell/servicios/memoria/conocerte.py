"""De vez en cuando pregunta algo para conocerte; la respuesta queda en la memoria y, otro día, se nota que la sabe."""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Callable

from ...eventbus import EventBus
from ..charla.repertorio import SERIO, limpiar, tema_de
from ..hilo.entender import _EMPIEZA
from ..notificaciones.notifications import NOTIFICATION_RECEIVED
from ..recordatorios.entender import llano

_ESPERA = timedelta(minutes=10)
# (lo que se busca en la memoria, la pregunta, cómo se guarda)
PREGUNTAS = (
    ("me llamo", "¿cómo te llamas?", "me llamo {}"),
    ("mi comida favorita", "¿cuál es tu comida favorita?", "mi comida favorita es {}"),
    ("mi cumpleaños", "¿qué día cumples años?", "mi cumpleaños es {}"),
    ("mi música favorita", "¿qué música es la que nunca te cansa?", "mi música favorita es {}"),
    ("mi bebida favorita", "¿qué te gusta tomar mientras trabajas?", "mi bebida favorita es {}"),
    ("mi color favorito", "¿cuál es tu color favorito?", "mi color favorito es {}"),
    ("mi película favorita", "¿qué película verías otra vez hoy mismo?", "mi película favorita es {}"),
    ("mi juego favorito", "¿cuál es tu juego favorito?", "mi juego favorito es {}"),
    ("mi lugar favorito", "¿en qué lugar del mundo estarías ahora mismo?", "mi lugar favorito es {}"),
)
_PASO = re.compile(r"(?:no(?: (?:se|quiero|te (?:digo|importa)|gracias|tengo(?: \w+)?))?|nada|ningun[oa]|paso|luego|despues|otro dia|prefiero no(?: \w+)?|secreto|ni idea)")
_NO_RESPONDE = {"ok", "risa", "por_que", "insulto", "llamada"}
_SOBRA = re.compile(r"(?:pues|bueno|creo que|yo diria que|seria|es|son|me llamo|soy|(?:mi|el|la) \w+ (?:favorit[oa] )?es|la de|el de|cumplo(?: anos)?|nací|me gustan?|en)\s+", re.IGNORECASE)


class Conocerte:
    def __init__(self, event_bus: EventBus, memoria: Any, *, decir: Callable[..., None], reloj: Callable[[], datetime] = datetime.now) -> None:
        self._bus, self._memoria, self._decir, self._reloj = event_bus, memoria, decir, reloj
        self._pendiente: tuple[str, datetime] | None = None  # (cómo se guarda, cuándo lo preguntó)
        self._paso: set[str] = set()  # las que no quiso contestar: hasta reiniciar no insiste

    def start(self) -> None:
        self._bus.subscribe(NOTIFICATION_RECEIVED, self._dijo)

    def close(self) -> None:
        self._bus.unsubscribe(NOTIFICATION_RECEIVED, self._dijo)

    def _dijo(self, aviso: Any) -> None:
        """Si lo que acaba de salir es una de sus preguntas, lo próximo que se escriba puede ser la respuesta."""
        dicho = aviso.body.lower()
        self._pendiente = next(((guarda, self._reloj()) for _que, pregunta, guarda in PREGUNTAS if pregunta in dicho), None)

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        pendiente = self._pendiente
        if pendiente is None or self._reloj() - pendiente[1] > _ESPERA:
            return False, None
        texto = " ".join(frase.split()).strip(" .!¡")
        limpio = limpiar(llano(texto))
        if _PASO.fullmatch(limpio):
            self._pendiente = None
            self._paso.add(pendiente[0])
            self._decir("conocerte_paso")
            return True, None
        respuesta = _SOBRA.sub("", texto, count=1) if _SOBRA.match(texto) else texto
        if ("?" in frase or "¿" in frase or not 0 < len(respuesta.split()) <= 7 or _EMPIEZA.match(llano(texto)) or SERIO.search(llano(texto))
                or tema_de(limpio) in _NO_RESPONDE):
            return False, None  # está hablando de otra cosa
        self._pendiente = None
        if pendiente[0].startswith("me llamo"):
            respuesta = respuesta[:1].upper() + respuesta[1:]
        elif "cumpleaños" in pendiente[0] and re.match(r"\d", respuesta):
            respuesta = f"el {respuesta}"
        return self._memoria.pedir(pendiente[0].format(respuesta))

    def temas(self, ahora: datetime) -> dict[str, dict[str, Any]]:
        """Qué preguntar hoy, y lo que ya sabe y viene a cuento."""
        temas: dict[str, dict[str, Any]] = {}
        sabe = {que: self._memoria.dato(que) for que, _p, _g in PREGUNTAS}
        if falta := next((pregunta for que, pregunta, guarda in PREGUNTAS if not sabe[que] and guarda not in self._paso), ""):
            temas["conocerte"] = {"eso": falta}
        if (comida := sabe["mi comida favorita"]) and ahora.hour in {11, 12, 18, 19}:
            temas["sabe_comida"] = {"que": comida}
        if (bebida := sabe["mi bebida favorita"]) and ahora.hour in {9, 10, 15, 16}:
            temas["sabe_bebida"] = {"que": bebida}
        if (pelicula := sabe["mi película favorita"]) and ahora.weekday() >= 4 and ahora.hour >= 18:
            temas["sabe_pelicula"] = {"que": pelicula}
        if lugar := sabe["mi lugar favorito"]:
            temas["sabe_lugar"] = {"que": lugar}
        if nombre := sabe["me llamo"]:
            temas["sabe_nombre"] = {"que": nombre}
        return temas
