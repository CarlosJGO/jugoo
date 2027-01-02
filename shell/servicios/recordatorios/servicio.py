"""Guarda los recordatorios y, a su hora, hace que la mascota los diga.

Un recordatorio sale del archivo solo cuando se contesta. El globo se quita solo,
así que mientras tanto insiste, cada vez con más espacio; con «no molestar» o la
pantalla bloqueada espera, y tras un reinicio vuelve a salir.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Callable

from gi.repository import GLib

from ...eventbus import EventBus
from ...runtime_paths import reminders_path, unknown_phrases_path
from ..notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from . import decir
from .decir import dia_y_hora
from .entender import CONFIRMAR, FALTA, NADA, entender, llano, otro_momento
from .repetir import REGLA, en_palabras, siguiente

HECHO, MAS_TARDE, DESHACER, TERMINAR = "default", "mas-tarde", "deshacer", "terminar"
APLAZAR_MIN = 15
_REVISAR_MS = 60_000  # también tras suspender: el reloj de GLib se para, el de pared no
_INSISTIR_MIN = (5, 10, 15)  # hasta decirlo otra vez, si nadie contesta; luego, siempre el último
_MAX_FRASES = 200
_TEMPORIZADOR = re.compile(r"\b(?:(?:pon|ponme|inicia|crea|activa|quiero|necesito)\s+)?(?:(?:un|el)\s+)?(?:temporizador|timer|cronometro|cuenta regresiva)\s+(?:de|por|para|en|a)\s+(?=\d|\w+ (?:minut|hora|segund)|media)", re.IGNORECASE)
_A_MEDIAS = timedelta(minutes=5)
_SI = {"si", "dale", "ok", "claro", "vale", "si por favor"}
_VACIAS = set("ya me te se lo la le les el los las que de del mi a al por fin un una ha han he si oye listo".split())
_LISTA = re.compile(r"\W*(?:(?:que|cuales|cuantos|mis|ver|muestra(?:me)?|lista|dime|tengo)\b.*\b)?recordatorios\b(?: tengo| hay)?\W*$")
_BORRAR = re.compile(r"\W*(?:borra|quita|cancela|elimina)(?:me)?\b.*?\b(?:recordatorios?|lo)\b(?: de(?:l)?\b)?")


def escribir(path: Path, texto: str) -> None:
    """De una vez y solo para su dueño: son cosas suyas."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporal = path.with_suffix(".tmp")
    with open(os.open(temporal, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as archivo:
        archivo.write(texto)
    temporal.replace(path)


def _raices(texto: str) -> set[str]:
    """Sin conjugar: «me pague» y «me pagó» son lo mismo."""
    return {palabra[:3] for palabra in re.findall(r"\w+", llano(texto)) if palabra not in _VACIAS}


class Recordatorios:
    def __init__(self, event_bus: EventBus, notifications: Any, *, a_la_vista: Callable[[int], bool],
                 bloqueada: Callable[[], bool] = lambda: False,
                 path: Path | None = None, frases: Path | None = None, reloj: Callable[[], datetime] = datetime.now) -> None:
        self._bus, self._avisos, self._reloj = event_bus, notifications, reloj
        self._bloqueada = bloqueada
        self._a_la_vista = a_la_vista  # ¿sigue en pantalla el globo de ese aviso?
        self._path = path or reminders_path()
        self._frases = frases or unknown_phrases_path()
        self._items: list[dict[str, Any]] = []  # {"id", "que", "cuando": datetime, "repite", "tipo", "hasta", "otra"}
        self._source = 0
        self._sonando: dict[str, tuple[int, datetime, int]] = {}  # recordatorio sin contestar → (aviso, cuándo insistir, veces)
        self._deshacer: dict[int, tuple[str, dict[str, Any] | None]] = {}  # aviso → (cuál, cómo era antes)
        self._ultimo, self.creado = "", datetime.min  # el que corrige «mejor a las 6»
        self._a_medias = ("", datetime.min)  # la frase a la que le faltaba algo, y cuándo
        self._por_confirmar = ""

    def start(self) -> None:
        self._items = self._leer()
        self._bus.subscribe(NOTIFICATION_ACTION_INVOKED, self._contestado)
        self._programar()

    def close(self) -> None:
        self._bus.unsubscribe(NOTIFICATION_ACTION_INVOKED, self._contestado)
        self._parar()

    # ── lo que se le escribe ──
    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta). Con algo por aclarar no se guarda nada."""
        plano = llano(frase)
        if _LISTA.match(plano):
            self._decir(self._lista())
            return True, None
        if borrar := _BORRAR.match(plano):
            return True, self._borrar(plano[borrar.end():])
        if cumplidos := self._cumplidos(plano):
            if len({item["que"] for item in cumplidos}) > 1:
                return True, "¿Cuál de ellos? Dilo con su nombre: «ya me pagó Ana»"
            return True, self._terminar(cumplidos[0])
        frase = _TEMPORIZADOR.sub("ponme una alarma en ", frase)
        ahora = self._reloj()
        if self._por_confirmar and plano.strip(" .,!") in _SI:
            frase = self._por_confirmar
        pedido = entender(frase, ahora)
        antes, desde = self._a_medias
        if antes and ahora - desde < _A_MEDIAS and (pedido.clase in {NADA, CONFIRMAR} or pedido.clase == FALTA and not pedido.que):
            # «en 10» contesta a la frase de antes, si con ella queda completa.
            for resto in (frase, f"en {frase}"):
                junto = entender(f"{antes} {resto}", ahora)
                if junto.clase not in {NADA, FALTA}:
                    frase, pedido = f"{antes} {resto}", junto
                    break
        if pedido.clase == NADA:
            return False, None
        if pedido.clase == FALTA:
            self._a_medias = (frase, ahora)
            return True, pedido.pregunta
        if pedido.clase == CONFIRMAR and self._por_confirmar != frase:
            self._por_confirmar = frase
            momento = dia_y_hora(pedido.cuando, ahora)
            if pedido.repite:
                momento = f"{en_palabras(pedido.repite)}, desde {momento}{decir.hasta(pedido.hasta)}"
            return True, f"¿Te lo recuerdo {momento}? Enter otra vez para decir que sí"
        self._a_medias, self._por_confirmar = ("", ahora), ""
        nuevo = {"id": uuid.uuid4().hex[:8], "que": pedido.que, "cuando": pedido.cuando,
                 "repite": pedido.repite, "tipo": pedido.tipo, "hasta": pedido.hasta, "otra": False}
        return self._poner(nuevo, ahora)

    def _poner(self, nuevo: dict[str, Any], ahora: datetime, antes: dict[str, Any] | None = None) -> tuple[bool, str | None]:
        if not self._guardar([*(item for item in self._items if item is not antes), nuevo]):
            return True, "No pude guardarlo en el disco, así que no cuentes con él"
        self._ultimo, self.creado = nuevo["id"], ahora
        aviso = self._decir(decir.confirmar(nuevo["que"], nuevo["tipo"], nuevo["cuando"], ahora, nuevo["repite"], nuevo["hasta"]),
                            actions=((DESHACER, "Deshacer"),))
        if aviso is not None:
            self._deshacer[aviso.id] = (nuevo["id"], antes)
        return True, None

    def corregir(self, resto: str) -> tuple[bool, str | None]:
        """«mejor a las 6»: cambia la hora del último que se pidió."""
        antes = next((item for item in self._items if item["id"] == self._ultimo), None)
        if antes is None:
            return False, None
        ahora = self._reloj()
        cuando = otro_momento(resto, antes["cuando"], ahora)
        if cuando is None:
            return True, "¿Para cuándo lo cambio? Por ejemplo, «mejor a las 6 pm»"
        if antes["repite"] and not antes["repite"].startswith("cada:"):
            cuando = siguiente(cuando, antes["repite"], ahora)  # cambia la hora, no los días
        return self._poner(dict(antes, cuando=cuando), ahora, antes)

    def no_entendida(self, frase: str) -> None:
        """La apunta, solo en este equipo, para enseñarle después esa forma de hablar."""
        try:
            antes = self._frases.read_text(encoding="utf-8").splitlines() if self._frases.exists() else []
            escribir(self._frases, "\n".join([*antes, " ".join(frase.split())][-_MAX_FRASES:]) + "\n")
        except (OSError, UnicodeError) as error:
            print(f"shell: recordatorios: no se apuntó la frase: {error}", flush=True)

    def proximo(self) -> dict[str, Any] | None:
        """El siguiente de hoy, si lo hay."""
        ahora = self._reloj()
        return next((item for item in self._items if item["cuando"] > ahora and item["cuando"].date() == ahora.date()), None)

    def del_dia(self, dia: date) -> list[tuple[str, dict[str, Any]]]:
        """(hora, recordatorio) de ese día, también los que se repiten."""
        vistos = []
        for item in self._items:
            cuando = item["cuando"]
            if item["repite"] and not item["repite"].startswith("vez:") and cuando.date() < dia:  # el de vez en cuando no se sabe
                cuando = siguiente(cuando, item["repite"], datetime.combine(dia, time()) - timedelta(seconds=1))
            if cuando.date() == dia:
                cada = f" ({en_palabras(item['repite'])})" if item["repite"].startswith("cada:") else ""
                vistos.append((cuando, f"{cuando.hour}:{cuando.minute:02d}{cada}", item))
        return [(hora, item) for _cuando, hora, item in sorted(vistos, key=lambda v: v[0])]

    def _lista(self) -> str:
        if not self._items:
            return "No tienes recordatorios."
        ahora = self._reloj()
        return "\n".join(f"• {self._momento(item, ahora)}: {decir.en_lista(item['que'], item['tipo'])}" for item in self._items)

    @staticmethod
    def _momento(item: dict[str, Any], ahora: datetime) -> str:
        proxima = dia_y_hora(item["cuando"], ahora)
        return f"{en_palabras(item['repite'])}{decir.hasta(item['hasta'])} (próxima, {proxima})" if item["repite"] else proxima

    def _borrar(self, cual: str) -> str | None:
        palabras = {p for p in re.findall(r"\w+", cual) if p not in {"el", "la", "los", "las", "de", "que", "mi", "tu", "a"}}
        fuera = [item for item in self._items if palabras and palabras <= set(re.findall(r"\w+", llano(decir.en_lista(item["que"], item["tipo"]))))]
        if len({item["que"] for item in fuera}) != 1:  # el repetido y su «15 min más» van juntos
            return ("¿Cuál? Dilo con sus palabras: «borra el recordatorio de la ropa»" if self._items
                    else "No tienes recordatorios")
        if not self._guardar([item for item in self._items if item not in fuera]):
            return "No pude guardar el cambio en el disco"
        self._decir(f"Borrado: {decir.en_lista(fuera[0]['que'], fuera[0]['tipo'])}")
        return None

    def _cumplidos(self, plano: str) -> list[dict[str, Any]]:
        """«ya me pagó»: los que eran hasta que pasara eso. Si dice algo más, tiene que ser de ese recordatorio."""
        if not re.search(r"\bya\b", plano):
            return []
        dicho = _raices(plano)
        return [item for item in self._items if (pase := _raices(item["hasta"])) and pase <= dicho <= pase | _raices(item["que"])]

    def _terminar(self, item: dict[str, Any]) -> str | None:
        fuera = [otro for otro in self._items if (otro["que"], otro["hasta"]) == (item["que"], item["hasta"])]  # y su «15 min más»
        if not self._guardar([otro for otro in self._items if otro not in fuera]):
            return "No pude guardar el cambio en el disco"
        aviso = self._decir(f"Listo, ya no te lo recuerdo más: {decir.en_lista(item['que'], item['tipo'])}.", actions=((DESHACER, "Deshacer"),))
        if aviso is not None:
            self._deshacer[aviso.id] = ("", max(fuera, key=lambda otro: bool(otro["repite"])))
        return None

    # ── a su hora ──
    def _toca(self, item: dict[str, Any]) -> datetime:
        return self._sonando[item["id"]][1] if item["id"] in self._sonando else item["cuando"]

    def _programar(self, minimo: int = 50) -> None:
        self._parar()
        if self._items:
            falta = (min(map(self._toca, self._items)) - self._reloj()).total_seconds() * 1000
            self._source = GLib.timeout_add(int(max(minimo, min(_REVISAR_MS, falta + 50))), self.revisar)

    def _parar(self) -> None:
        if self._source:
            GLib.source_remove(self._source)
            self._source = 0

    def revisar(self) -> bool:
        self._source = 0
        ahora = self._reloj()
        for cual, (numero, _cuando, _veces) in list(self._sonando.items()):
            aviso = self._avisos.get(numero)
            if aviso is not None and aviso.dismissed:  # lo quitó del historial: ya lo vio
                del self._sonando[cual]
                self._visto(cual)
        tocan = sorted((item for item in self._items if self._toca(item) <= ahora), key=self._toca)
        if (tocan and not self._avisos.paused and not self._bloqueada()
                and not any(self._a_la_vista(numero) for numero, _cuando, _veces in self._sonando.values())):
            self._sonar(tocan[0], ahora)
        self._programar(_REVISAR_MS if tocan else 50)  # si toca otro, o ahora no se puede, dentro de un rato
        return False

    def _sonar(self, item: dict[str, Any], ahora: datetime) -> None:
        antes, _cuando, veces = self._sonando.get(item["id"], (0, ahora, 0))
        if antes:
            self._avisos.dismiss(antes)  # que no se repita en el historial
        tarde = ahora - item["cuando"]
        meta = [f"Era {dia_y_hora(item['cuando'], ahora)}"] if tarde > timedelta(minutes=5) else []
        if item["repite"]:
            meta.append(en_palabras(item["repite"]).capitalize() + decir.hasta(item["hasta"]))
        acciones = ((HECHO, "Hecho"), (MAS_TARDE, f"{APLAZAR_MIN} min más"))
        if item["hasta"]:
            acciones += ((TERMINAR, "Deja de avisarme"),)
        aviso = self._decir(decir.recordar(item["que"], item["tipo"], ahora, otra=item["otra"] or veces > 0), urgency=2, expire_timeout_ms=0,
                            meta=" · ".join(meta) or "Me lo pediste",
                            actions=acciones)
        if aviso is not None:
            espera = _INSISTIR_MIN[min(veces, len(_INSISTIR_MIN) - 1)]
            self._sonando[item["id"]] = (aviso.id, ahora + timedelta(minutes=espera), veces + 1)

    def _contestado(self, payload: tuple[int, str]) -> None:
        numero, accion = payload
        if accion == DESHACER and numero in self._deshacer:
            cual, antes = self._deshacer.pop(numero)
            self._guardar([*(item for item in self._items if item["id"] != cual), *([antes] if antes else [])])
        elif cual := next((cual for cual, (aviso, *_resto) in self._sonando.items() if aviso == numero), ""):
            del self._sonando[cual]
            if accion == TERMINAR:
                if problema := self._terminar(next(item for item in self._items if item["id"] == cual)):
                    self._decir(problema)
            else:
                self._visto(cual, aplazar=accion == MAS_TARDE)

    def _visto(self, cual: str, *, aplazar: bool = False) -> None:
        """Contestado: se va, o pasa a su próxima vez. Aplazar uno repetido no le cambia la hora: deja aparte otro suelto."""
        ahora, quedan = self._reloj(), []
        for item in self._items:
            if item["id"] != cual:
                quedan.append(item)
                continue
            if item["repite"]:
                quedan.append(dict(item, cuando=siguiente(item["cuando"], item["repite"], ahora)))
            if aplazar:
                quedan.append(dict(item, id=uuid.uuid4().hex[:8], cuando=ahora + timedelta(minutes=APLAZAR_MIN),
                                   repite="", otra=True))
        self._guardar(quedan)

    def _decir(self, texto: str, **mas: Any):
        return self._avisos.post_assistant(body=texto, **mas)

    # ── archivo ──
    def _leer(self) -> list[dict[str, Any]]:
        try:
            datos = json.loads(self._path.read_text(encoding="utf-8"))["recordatorios"]
            return sorted(({"id": str(d["id"]), "que": str(d["que"]), "cuando": datetime.fromisoformat(d["cuando"]),
                            "repite": d["repite"] if REGLA.fullmatch(d.get("repite") or "") else "",
                            "tipo": str(d.get("tipo") or ""), "hasta": str(d.get("hasta") or ""), "otra": bool(d.get("otra"))}
                           for d in datos), key=lambda item: item["cuando"])
        except FileNotFoundError:
            return []
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"shell: recordatorios: no se pudo leer {self._path}: {error}", flush=True)
            try:  # que el siguiente no lo pise
                self._path.replace(self._path.with_suffix(".roto"))
            except OSError:
                pass
            return []

    def _guardar(self, items: list[dict[str, Any]]) -> bool:
        """Lo de la memoria vale aunque falle el disco; el resultado dice si quedó escrito."""
        self._items = sorted(items, key=lambda item: item["cuando"])
        for cual in self._sonando.keys() - {item["id"] for item in items}:
            self._avisos.dismiss(self._sonando.pop(cual)[0])  # borrado sin contestarlo
        self._programar()
        datos = [dict(item, cuando=item["cuando"].isoformat(timespec="seconds")) for item in self._items]
        try:
            escribir(self._path, json.dumps({"recordatorios": datos}, indent=2, ensure_ascii=False) + "\n")
        except OSError as error:
            print(f"shell: recordatorios: no se pudo guardar: {error}", flush=True)
            return False
        return True
