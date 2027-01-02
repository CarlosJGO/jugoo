"""Lo que se le enseña: «cuando te diga modo trabajo, abre descargas y abre Firefox» o «si te digo marco, responde polo».

Una lección es una frase y por cuál se cambia; lo demás lo hacen los de siempre.
Se cambia una sola vez, así que una lección no puede llamar a otra ni a sí misma.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ...eventbus import EventBus
from ...runtime_paths import lessons_path
from ..charla.repertorio import limpiar
from ..notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from ..recordatorios.entender import llano
from ..recordatorios.servicio import DESHACER, escribir
from .entender import _ORDEN

_MAX = 200
_CONTESTA = r"(?:(?:me )?(?:responde|contesta|respondes|contestas|responder|contestar|respondas|contestes|dices|digas)(?:me)?|di(?:me)?)"
_ENSENA = re.compile(r"\W*(?:oye\W+|mira\W+)?(?:(?:cuando|si|cada vez que)(?: yo)? te (?:diga|digo|escriba|escribo|pida|pido))\s+(?:que\s+)?")
_TU = re.compile(r"\W*(?:(?:tu|quiero que|entonces|haz|hazme|ejecuta|es)\b\W*)*(?:que\b\W*)?")
_CIERRA = {"«": "»", "\"": "\"", "“": "”", "'": "'"}
_HASTA = re.compile(rf"\s*[,:;]\s*|\s+(?=(?:(?:tu|quiero que|entonces|haz) )?(?:{_CONTESTA}\b|{_ORDEN}))|\s*(?:=|->|→)\s*")
_DICE = re.compile(rf"{_CONTESTA}(?:\s+(?:que|con))?\b\s*:?\s*")
_CUALES = re.compile(r"(?:que te (?:he )?ensen(?:e|ado)|que (?:has aprendido|aprendiste)(?: de mi)?|(?:mis|tus) (?:lecciones|atajos|trucos|frases)|que trucos (?:sabes|tienes))")
_OLVIDA = re.compile(r"\W*(?:olvida|borra|quita|ya no hagas|desaprende)\s+(?:(?:lo de|la leccion(?: de)?|el truco(?: de)?|lo que te ensene(?: (?:de|sobre))?)\s+)?(?:cuando te (?:diga|digo)\s+)?(?P<que>.+?)\W*")


def _contado(hace: str) -> str:
    return f"te digo «{hace[4:]}»" if hace.startswith("di: ") else hace


class Lecciones:
    def __init__(self, event_bus: EventBus, notifications: Any, *, path: Path | None = None) -> None:
        self._bus, self._avisos = event_bus, notifications
        self._path = path or lessons_path()
        self._sabe: dict[str, dict[str, str]] = {}  # lo que le dicen, limpio → {"dicho", "hace"}
        self._deshacer: dict[int, dict[str, dict[str, str]]] = {}

    def start(self) -> None:
        self._sabe = self._leer()
        self._bus.subscribe(NOTIFICATION_ACTION_INVOKED, self._contestado)

    def close(self) -> None:
        self._bus.unsubscribe(NOTIFICATION_ACTION_INVOKED, self._contestado)

    def traducir(self, frase: str) -> str:
        """Lo que quiere decir, si es una que le enseñaron; si no, igual."""
        leccion = self._sabe.get(limpiar(llano(frase)))
        return leccion["hace"] if leccion else frase

    @staticmethod
    def es_leccion(frase: str) -> bool:
        """Entera, aunque lleve dentro varias órdenes: son de la lección."""
        plano = llano(" ".join(frase.split()))
        return bool(_ENSENA.match(plano)) or plano.startswith("di: ")

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        texto = " ".join(frase.split())
        plano = llano(texto)
        if _CUALES.fullmatch(limpiar(plano)):
            lineas = [f"• «{una['dicho']}»: {_contado(una['hace'])}" for una in self._sabe.values()]
            self._decir("\n".join(["Esto me has enseñado:", *lineas]) if lineas else
                        "Todavía nada. Prueba «cuando te diga modo trabajo, abre descargas».")
            return True, None
        if (olvida := _OLVIDA.fullmatch(plano)) and (cual := limpiar(olvida["que"])) in self._sabe:
            return self._cambiar({k: v for k, v in self._sabe.items() if k != cual}, f"Olvidado: «{self._sabe[cual]['dicho']}» ya no significa nada especial.")
        ensena = _ENSENA.match(plano)
        # Una respuesta tal cual: «di hola» es lo que queda guardado, y aquí se dice.
        if not ensena:
            return self._responder(texto, plano)
        if re.search(r"\b(?:digo|escribo|pido)\s", ensena[0] + " ") and not re.search(r"[,:;=«\"“→]", texto[ensena.end():]):
            return False, None  # «si te digo la verdad estoy cansado» no enseña nada
        return self._aprender(texto[ensena.end():], plano[ensena.end():])

    def _aprender(self, texto: str, plano: str) -> tuple[bool, str | None]:
        ejemplo = "Dímelo así: «cuando te diga modo trabajo, abre descargas»"
        if cierra := _CIERRA.get(texto[:1]):
            fin = texto.find(cierra, 1)
            if fin < 0:
                return True, ejemplo
            dicho, desde = texto[1:fin], fin + 1
        else:
            hasta = _HASTA.search(plano)
            if hasta is None or not hasta.start():
                return True, ejemplo
            dicho, desde = texto[:hasta.start()], hasta.end()
        desde += _TU.match(plano, desde).end() - desde
        hace = texto[desde:].strip(" ,")
        clave = limpiar(llano(dicho))
        if len(clave) < 2 or not hace:
            return True, ejemplo
        if len(self._sabe) >= _MAX and clave not in self._sabe:
            return True, "Ya no me caben más: dime «olvida…» y una que sobre"
        if contesta := _DICE.match(llano(hace)):
            hace = f"di: {hace[contesta.end():].strip(' «»\"“”')}"
            if hace == "di: ":
                return True, "¿Qué te contesto? Añádelo al final"
        nueva = {"dicho": dicho.strip(), "hace": hace}
        return self._cambiar({**self._sabe, clave: nueva}, f"Aprendido. Cuando me digas «{nueva['dicho']}»: {_contado(hace)}.")

    def _responder(self, texto: str, plano: str) -> tuple[bool, str | None]:
        if not plano.startswith("di: "):
            return False, None
        self._decir(texto[4:])
        return True, None

    def _cambiar(self, sabe: dict[str, dict[str, str]], dicho: str) -> tuple[bool, str | None]:
        antes = self._sabe
        if not self._guardar(sabe):
            return True, "No pude guardarlo en el disco, así que no cuentes con ello"
        aviso = self._decir(dicho, actions=((DESHACER, "Deshacer"),))
        if aviso is not None:
            self._deshacer = {aviso.id: antes}  # solo lo último
        return True, None

    def _contestado(self, payload: tuple[int, str]) -> None:
        numero, accion = payload
        if accion == DESHACER and numero in self._deshacer:
            self._guardar(self._deshacer.pop(numero))

    def _decir(self, texto: str, **mas: Any) -> Any:
        return self._avisos.post_assistant(body=texto, urgency=0, expire_timeout_ms=9_000 + 70 * len(texto), **mas)

    def _leer(self) -> dict[str, dict[str, str]]:
        try:
            datos = json.loads(self._path.read_text(encoding="utf-8"))["lecciones"]
            return {str(clave): {"dicho": str(una["dicho"]), "hace": str(una["hace"])} for clave, una in datos.items()}
        except FileNotFoundError:
            return {}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"shell: lecciones: no se pudo leer {self._path}: {error}", flush=True)
            try:  # que el siguiente no lo pise
                self._path.replace(self._path.with_suffix(".roto"))
            except OSError:
                pass
            return {}

    def _guardar(self, sabe: dict[str, dict[str, str]]) -> bool:
        try:
            escribir(self._path, json.dumps({"lecciones": sabe}, indent=2, ensure_ascii=False) + "\n")
        except OSError as error:
            print(f"shell: lecciones: no se pudo guardar: {error}", flush=True)
            return False
        self._sabe = sabe
        return True
