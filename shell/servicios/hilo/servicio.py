"""Recuerda lo último que se dijeron, para entender «mejor a las 6», «deshazlo», «repite» o «¿y el viernes?»."""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Callable, Sequence

from ...eventbus import EventBus
from ...models import NOTIFICATION_KIND_ASSISTANT
from ..notificaciones.notifications import NOTIFICATION_ACTION_INVOKED, NOTIFICATION_RECEIVED
from ..recordatorios.entender import llano, solo_momento
from ..recordatorios.servicio import DESHACER
from .entender import continuar

_DURA = timedelta(minutes=10)  # después, «mejor a las 6» ya no se sabe de qué va
_REPITE = re.compile(r"\W*(?:repite(?:lo|me(?:lo)?)?|(?:que|como) (?:dijiste|decias|fue)|no te (?:oi|escuche|lei|entendi)|otra vez|dilo otra vez|que era eso)\W*")
_OTRO = re.compile(r"\W*(?:y |dame |dime |cuentame )?(?:otr[oa]|uno mas|una mas)(?: mas)?\W*")
_DESHAZ = re.compile(r"\W*(?:(?:no|uy|ay|ups)\W+)?(?:deshaz(?:lo)?|deshacer|deshace(?:lo)?|cancela(?:lo)?(?: eso)?|(?:quita|borra|olvida)(?:lo|la| eso)|eso no|no era eso|me equivoque|ctrl ?z)\W*")
_MEJOR = re.compile(r"\W*(?:(?:no|uy|ay|ups|perdon|digo)\W+)?(?:(?:mejor|perdon|digo|era|que sea|corrige(?:lo)?|cambial[oa]|pasal[oa]|muevel[oa]|ponl[oa]|aplazal[oa])\b\W*(?:que sea |ponl[oa] |pasal[oa] |era )?)(?:(?:para|a) (?=(?:el|manana|pasado|hoy)\b))?"
                    r"|\W*no\W+(?=(?:a las?|manana|pasado manana|el|en \d+)\b)")


class Hilo:
    def __init__(self, event_bus: EventBus, notifications: Any, *, corregibles: Sequence[Any] = (),
                 reloj: Callable[[], datetime] = datetime.now) -> None:
        self._bus, self._avisos, self._corregibles, self._reloj = event_bus, notifications, corregibles, reloj
        self._dicho = ("", datetime.min)
        self._deshacible = (0, datetime.min)
        self._frase = ("", datetime.min)

    def start(self) -> None:
        self._bus.subscribe(NOTIFICATION_RECEIVED, self._dijo)
        self._bus.subscribe(NOTIFICATION_ACTION_INVOKED, self._pulsado)

    def close(self) -> None:
        self._bus.unsubscribe(NOTIFICATION_RECEIVED, self._dijo)
        self._bus.unsubscribe(NOTIFICATION_ACTION_INVOKED, self._pulsado)

    def _dijo(self, aviso: Any) -> None:
        if aviso.kind != NOTIFICATION_KIND_ASSISTANT:
            return
        self._dicho = (aviso.body, self._reloj())
        if any(accion.key == DESHACER for accion in aviso.actions):
            self._deshacible = (aviso.id, self._reloj())

    def _pulsado(self, payload: tuple[int, str]) -> None:
        if payload == (self._deshacible[0], DESHACER):
            self._deshacible = (0, datetime.min)

    def _hace_poco(self, cuando: datetime) -> bool:
        return self._reloj() - cuando < _DURA if cuando != datetime.min else False

    def entendida(self, frase: str) -> None:
        self._frase = (frase, self._reloj())

    def sigue(self, frase: str) -> str:
        """La frase entera que quiso decir, si se apoya en la anterior."""
        if not self._hace_poco(self._frase[1]):
            return ""
        return self._frase[0] if _OTRO.fullmatch(llano(frase)) else continuar(frase, self._frase[0])

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        plano = llano(" ".join(frase.split()))
        if _REPITE.fullmatch(plano):
            if not self._dicho[0]:
                return True, "Todavía no te he dicho nada"
            self._decir(self._dicho[0])
            return True, None
        if _DESHAZ.fullmatch(plano):
            numero, cuando = self._deshacible
            if not numero or not self._hace_poco(cuando):
                return True, "No tengo nada reciente que deshacer"
            # El botón, aunque su globo ya no esté.
            self._bus.emit(NOTIFICATION_ACTION_INVOKED, (numero, DESHACER))
            self._decir("Listo, como si no hubiera pasado.")
            return True, None
        mejor = _MEJOR.match(plano)
        if mejor and solo_momento(plano[mejor.end():], self._reloj()):
            recientes = sorted((c for c in self._corregibles if self._hace_poco(c.creado)), key=lambda c: c.creado, reverse=True)
            if recientes:
                return recientes[0].corregir(" ".join(frase.split())[mejor.end():])
            return True, "Ya no sé de qué hablábamos: pídemelo entero"
        return False, None

    def _decir(self, texto: str) -> None:
        self._avisos.post_assistant(body=texto, urgency=0, expire_timeout_ms=10_000 + 70 * len(texto))
