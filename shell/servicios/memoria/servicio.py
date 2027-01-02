"""La memoria de la mascota: «la placa del carro es ABC123» y, otro día, «¿cuál es la placa?».

Todo se queda en este equipo, en un archivo que solo puede leer su dueño. Lo que
lleva fecha lo avisa la víspera y ese día; sin nada con fecha no hay ningún reloj.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from gi.repository import GLib

from ...eventbus import EventBus
from ...runtime_paths import memory_path
from ..charla.gramatica import Gramatica
from ..notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from ..recordatorios.entender import _DENTRO, _HORA, llano
from ..recordatorios.servicio import DESHACER, escribir
from .entender import DATO, SECRETO, a_quien_lo_conto, apuntar, buscar, claves, fechar, proxima, sujeto
from .frases import GRUPOS

_REVISAR_SEG = 5 * 60
_MAX = 1000
_EN_LISTA = 12
_TARDE = 17  # desde esta hora se avisa de lo de mañana
_TEMPRANO = 6
_DEVUELVE_MS = 20_000

_TODO = re.compile(r"\W*(?:que (?:sabes|recuerdas|te acuerdas)(?: (?:de|sobre) mi(?: vida)?)?|que te (?:he (?:dicho|contado)|dije|conte)|"
                   r"que (?:tienes|tengo) (?:anotado|apuntado|guardado)|(?:mis|tus) (?:recuerdos|notas|anotaciones|apuntes)|(?:tu|mi) (?:memoria|libreta))\W*")
_DE_ESO = re.compile(r"\W*(?:oye\W+)?(?:que (?:sabes|recuerdas|te (?:he )?(?:dicho|dije|conte|contado)) (?:de|del|sobre)|(?:te acuerdas|recuerdas) (?:de|del|que|cual|cuando|donde|como))\b")
_PREGUNTA = re.compile(r"\W*(?:oye\W+)?(?:cual(?:es)?|cuando|donde|(?:a |de |con )?quien(?:es)?|como (?:se llaman?|me llamo)|que \w+|(?:a )?cuanto (?:mido|peso|calzo|\w+ deb\w+)|"
                       r"(?:dime|dame|me dices|muestrame|recuerdame|sabes)(?: cual es| cuando es| donde)?)\b")
_FIESTA = re.compile(r"\bdia del? (?:l[ao]s? )?(?:madre|padre|mama|papa)s?\b")
_MIA = re.compile(r"\b(?:mi|mis|me llamo|mido|peso|calzo)\b")
_OLVIDA = re.compile(r"\W*(?:oye\W+)?(?:olvida(?:te)?|borra lo que te (?:dije|conte)|ya no recuerdes)(?: (?:lo que te (?:dije|conte)|eso|lo))?(?: (?:de|del|que|sobre))?\b")


class Memoria:
    def __init__(self, event_bus: EventBus, notifications: Any, *, recordar: Callable[[str], tuple[bool, str | None]],
                 hablando: Callable[[], bool], bloqueada: Callable[[], bool], path: Path | None = None,
                 reloj: Callable[[], datetime] = datetime.now) -> None:
        self._bus, self._avisos, self._recordar, self._reloj = event_bus, notifications, recordar, reloj
        self._hablando, self._bloqueada = hablando, bloqueada
        self._path = path or memory_path()
        self._items: list[dict[str, str]] = []  # {"id", "texto", "fecha", "creado", "avisado"}
        self._gramatica, self._usadas = Gramatica(GRUPOS), []
        self._deshacer: dict[int, list[dict[str, str]]] = {}  # aviso → cómo estaba todo antes
        self._por_confirmar = False
        self._source = 0

    def start(self) -> None:
        self._items = self._leer()
        self._bus.subscribe(NOTIFICATION_ACTION_INVOKED, self._contestado)
        self._programar()

    def close(self) -> None:
        self._bus.unsubscribe(NOTIFICATION_ACTION_INVOKED, self._contestado)
        self._parar()

    # ── lo que se le escribe ──
    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        plano = llano(" ".join(frase.split()))
        confirma, self._por_confirmar = self._por_confirmar, False
        if _TODO.fullmatch(plano):
            self._decir(self._lista("todo", self._items) if self._items else self._frase("nada"), _DEVUELVE_MS)
            return True, None
        if olvida := _OLVIDA.match(plano):
            return self._olvidar(plano[olvida.end():], confirma)
        if contado := apuntar(frase):
            return self._guardar_dato(*contado)
        return self._contestar(plano)

    def _guardar_dato(self, texto: str, pedido: bool) -> tuple[bool, str | None]:
        plano = llano(texto)
        if _HORA.search(plano) or _DENTRO.search(plano):  # con hora es una cita: que avise a esa hora
            return self._recordar(f"recuérdame {texto}") if pedido else (False, None)
        hoy = self._reloj().date()
        texto, fecha = fechar(texto, hoy)
        antes = list(self._items)
        if any(llano(item["texto"]) == llano(texto) for item in antes):
            self._decir(self._frase("ya_lo_sabia", texto))
            return True, None
        de_que = claves(sujeto(texto))
        viejo = next((item for item in antes if de_que and claves(sujeto(item["texto"])) == de_que), None)
        nuevo = {"id": uuid.uuid4().hex[:8], "texto": texto, "fecha": fecha, "creado": hoy.isoformat(), "avisado": ""}
        if len(antes) >= _MAX:
            return True, "Ya no me cabe nada más: dime «olvida…» y algo que sobre"
        if not self._guardar([*(item for item in antes if item is not viejo), nuevo]):
            return True, "No pude guardarlo en el disco, así que no cuentes con ello"
        dicho = (self._frase("cambiado", texto, antes=a_quien_lo_conto(viejo["texto"])) if viejo else
                 self._frase("guardado_fecha" if (proxima(fecha, hoy) or date.min) > hoy else "guardado", texto))
        if SECRETO.search(llano(texto)):
            dicho += " Ojo: lo guardo sin cifrar, aunque solo en este equipo."
        self._con_deshacer(dicho, antes)
        return True, None

    def _contestar(self, plano: str) -> tuple[bool, str | None]:
        if _FIESTA.search(plano):
            return False, None  # no es su madre: es la fecha
        directa = _DE_ESO.match(plano)
        pregunta = directa or _PREGUNTA.match(plano)
        buscadas = claves(plano[pregunta.end():] if directa else plano)
        # Sin forma de pregunta («clave del wifi») también vale, si todo lo dicho está en un recuerdo.
        hallados = self._buscar(buscadas, self._items) if pregunta or len(plano.split()) > 1 else []
        if hallados:
            self._decir(self._recuerdo(hallados[0]) if len(hallados) == 1 else self._lista("varios", hallados), _DEVUELVE_MS)
            return True, None
        if directa and buscadas or pregunta and plano.strip(" ¿").startswith(("cual", "cuando", "como", "cuanto")) and (_MIA.search(plano) or DATO.search(plano)):
            return True, "Eso no me lo has contado. Dímelo aquí («mi talla es M») y lo recuerdo"
        return False, None

    def _buscar(self, buscadas: list[str], items: list[dict[str, str]]) -> list[dict[str, str]]:
        """Si «mi novia se llama Ana», el cumpleaños de mi novia es el de Ana."""
        textos = [item["texto"] for item in items]
        hallados = buscar(buscadas, textos)
        for item in self._items if not hallados else ():
            quien, llama, nombre = item["texto"].partition(" se llama ")
            quien = claves(quien)
            if llama and quien and set(quien) < set(buscadas):
                hallados = hallados or buscar([*(p for p in buscadas if p not in quien), *claves(nombre)], textos)
        return [items[n] for n in hallados]

    def _olvidar(self, cual: str, confirma: bool) -> tuple[bool, str | None]:
        if re.fullmatch(r"\W*(?:todo|todo lo que (?:sabes|te (?:he )?\w+))(?: de mi)?\W*", cual):
            if not self._items:
                return True, "No tengo nada guardado"
            if not confirma:
                self._por_confirmar = True
                return True, f"¿Seguro? Son {len(self._items)}. Enter otra vez para olvidarlo todo"
            fuera = list(self._items)
        else:
            buscadas = claves(cual)
            if not buscadas:
                return False, None
            fuera = self._buscar(buscadas, self._items)
            if not fuera:
                return True, "De eso no tengo nada guardado"
            if len(fuera) > 1:
                return True, f"Tengo {len(fuera)} cosas de eso. Dime cuál con más palabras"
        antes = list(self._items)
        if not self._guardar([item for item in antes if item not in fuera]):
            return True, "No pude guardar el cambio en el disco"
        self._con_deshacer(self._frase("olvidado", fuera[0]["texto"]) if len(fuera) == 1 else "Listo: no recuerdo nada.", antes)
        return True, None

    # ── decirlo ──
    def _frase(self, tema: str, texto: str = "", **mas: str) -> str:
        que = a_quien_lo_conto(texto)
        del self._usadas[:-200]
        return self._gramatica.armar(tema, {"que": que, "Que": que[:1].upper() + que[1:], **mas}, self._usadas)

    def _recuerdo(self, item: dict[str, str]) -> str:
        hoy = self._reloj().date()
        vez = proxima(item["fecha"], hoy)
        return self._frase("recuerdo", item["texto"]) + (f" {faltan(vez, hoy)}" if vez else "")

    def _lista(self, tema: str, items: list[dict[str, str]]) -> str:
        lineas = [f"• {a_quien_lo_conto(item['texto'])}" for item in items[-_EN_LISTA:]]
        if len(items) > _EN_LISTA:
            lineas.append(f"y {len(items) - _EN_LISTA} más: pregúntame por ellas")
        return "\n".join([self._frase(tema), *lineas])

    def _decir(self, texto: str, ms: int = -1, **mas: Any) -> Any:
        # Como charla: puede llevar una clave, y así no se queda en el historial.
        return self._avisos.post_assistant(body=texto, **{"urgency": 0, "expire_timeout_ms": ms if ms > 0 else 8_000 + 70 * len(texto), **mas})

    def _con_deshacer(self, texto: str, antes: list[dict[str, str]]) -> None:
        aviso = self._decir(texto, actions=((DESHACER, "Deshacer"),))
        if aviso is not None:
            self._deshacer = {aviso.id: antes}  # solo lo último: deshacer algo de antes se llevaría lo nuevo

    def _contestado(self, payload: tuple[int, str]) -> None:
        numero, accion = payload
        if accion == DESHACER and numero in self._deshacer:
            self._guardar(self._deshacer.pop(numero))

    # ── las fechas ──
    def del_dia(self, dia: date) -> list[str]:
        """Lo que me contaron que pasa ese día, para la agenda."""
        return [a_quien_lo_conto(item["texto"]) for item in self._items if proxima(item["fecha"], dia) == dia]

    def fecha_de(self, texto: str) -> tuple[str, date] | None:
        """«mi cumpleaños» → (lo que se contó, cuándo es la próxima vez)."""
        con_fecha = [item for item in self._items if item["fecha"]]
        for item in self._buscar(claves(texto), con_fecha):
            if vez := proxima(item["fecha"], self._reloj().date()):
                return a_quien_lo_conto(item["texto"]), vez
        return None

    def dato(self, de_que: str) -> str:
        """Lo que se contó de algo: «mi comida favorita» → «la pizza»; "" si no se sabe."""
        buscadas = claves(de_que)
        for item in reversed(self._items):
            texto = item["texto"]
            if de_que == "me llamo" and llano(texto).startswith("me llamo "):
                return texto[len("me llamo "):]
            if (suyo := sujeto(texto)) and claves(suyo) == buscadas:
                return texto[len(suyo):].strip().partition(" ")[2]
        return ""

    def _programar(self) -> None:
        hoy = self._reloj().date()
        hace_falta = any((proxima(item["fecha"], hoy) or date.min) >= hoy for item in self._items)
        if not hace_falta:
            self._parar()
        elif not self._source:
            self._source = GLib.timeout_add_seconds(_REVISAR_SEG, self.revisar)

    def _parar(self) -> None:
        if self._source:
            GLib.source_remove(self._source)
            self._source = 0

    def revisar(self) -> bool:
        ahora = self._reloj()
        if ahora.hour < _TEMPRANO or self._avisos.paused or self._hablando() or self._bloqueada():
            return True
        hoy = ahora.date()
        for item in self._items:
            vez = proxima(item["fecha"], hoy)
            tema = "es_hoy" if vez == hoy else "es_manana" if vez == hoy + timedelta(days=1) and ahora.hour >= _TARDE else ""
            marca = f"{vez}:{tema}"
            if not tema or item["avisado"] == marca or item["creado"] == hoy.isoformat() and tema == "es_hoy":
                continue
            if self._avisos.post_assistant(body=self._frase(tema, item["texto"]), meta="Me lo contaste", expire_timeout_ms=45_000) is not None:
                self._guardar([dict(otro, avisado=marca) if otro is item else otro for otro in self._items])
            break  # de uno en uno: el siguiente, en la próxima vuelta
        return True

    # ── archivo ──
    def _leer(self) -> list[dict[str, str]]:
        try:
            datos = json.loads(self._path.read_text(encoding="utf-8"))["recuerdos"]
            items = [{campo: str(d.get(campo) or "") for campo in ("id", "texto", "fecha", "creado", "avisado")} for d in datos]
            for item in items:
                proxima(item["fecha"], date.today())  # una fecha rota se nota aquí
            return items
        except FileNotFoundError:
            return []
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"shell: memoria: no se pudo leer {self._path}: {error}", flush=True)
            try:  # que el siguiente no lo pise
                self._path.replace(self._path.with_suffix(".roto"))
            except OSError:
                pass
            return []

    def _guardar(self, items: list[dict[str, str]]) -> bool:
        try:
            escribir(self._path, json.dumps({"recuerdos": items}, indent=2, ensure_ascii=False) + "\n")
        except OSError as error:
            print(f"shell: memoria: no se pudo guardar: {error}", flush=True)
            return False
        self._items = items
        self._programar()
        return True


def faltan(vez: date, hoy: date) -> str:
    dias = (vez - hoy).days
    if dias < 0:
        return "Fue ayer." if dias == -1 else f"Ya pasaron {-dias} días."
    return ("¡Es hoy!", "¡Es mañana!")[dias] if dias < 2 else f"Faltan {dias} días."
