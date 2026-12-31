"""Decide cuándo y de qué habla la mascota durante el día.

Un solo reloj, de un minuto, y los eventos que Jugoo ya emite. Lo que pasó
(una descarga, el internet) se dice en cuanto se puede; lo demás, solo si hace
rato que no habla. Cada tema descansa después de salir. Lo que dice sale de
``frases.py`` y lo que recuerda está en ``diario.py``.
"""
from __future__ import annotations

import random
import re
import time
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from gi.repository import GLib

from ...eventbus import EventBus
from ...models import ActiveWindow, HyprlandSnapshot
from ...runtime_paths import chat_diary_path
from ..bluetooth.bluetooth import BLUETOOTH_CHANGED
from ..clima import presentacion
from ..descargas.servicio import EVENTO as DESCARGAS_CHANGED
from ..escritorio.hyprland import ACTIVE_WINDOW_CHANGED
from ..multimedia.media import MEDIA_CHANGED
from ..recordatorios.entender import llano
from ..recordatorios.repetir import DIAS
from ..red.network import NETWORK_CHANGED
from ..saludo.servicio import franja
from ..sistema.battery import read_battery
from ..tareas.vigilancia.contexto import BROWSER_CLASSES, DISTRACTION_CLASSES, is_distraction_window
from ..teclado.actividad import KEY_PRESS, KEYBOARD_ACTIVITY
from .diario import Diario, duracion, mayor, miles
from .frases import GRUPOS
from .gramatica import Gramatica

DESCANSO_MIN = {"poco": 75, "normal": 35, "mucho": 15}  # entre charla y charla
_CADA_SEC = 60
_GUARDAR_CADA = 5  # vueltas
_CADUCA = timedelta(minutes=15)  # un aviso que no se pudo decir a tiempo ya no interesa
_PAUSA, _PAUSA_SIN_TECLAS = timedelta(minutes=5), timedelta(minutes=25)
_AUSENCIA = timedelta(minutes=20)
_OTRO_DIA = timedelta(hours=4)
_DESCARGA_LARGA = 20

# tema: (minutos que descansa, peso). Más peso, antes sale.
_TEMAS = {
    "pausa": (70, 9), "madrugada": (60, 8), "tarde_noche": (240, 7), "almuerzo": (1200, 8), "cena": (1200, 6),
    "lluvia_pronto": (300, 9), "calor": (120, 7), "memoria": (120, 7), "saltos": (120, 6), "ventanas": (360, 4), "tecleo": (240, 4),
    "repetida": (240, 6), "artista": (240, 5), "suena": (300, 2), "artista_semana": (4000, 3),
    "teclas": (1, 5), "record": (1200, 5), "racha": (2800, 3), "ayer_menos": (1200, 3), "app_hoy": (400, 3), "app_semana": (4000, 4),
    "novedad": (400, 5), "momento": (300, 2), "curioso": (150, 2), "ocurrencia": (150, 2), "chiste": (240, 1), "consejo": (700, 1),
    "agua_sola": (180, 2),
}
_HACIENDO = (180, 5)  # los de cada clase de app
_METAS = (2_000, 5_000, 10_000, 15_000, 20_000, 30_000, 40_000, 50_000, 75_000, 100_000)

_CLASES = {
    "terminal": {"kitty", "alacritty", "foot", "footclient", "ghostty", "wezterm", "konsole", "xterm", "gnome-terminal", "ptyxis"},
    "codigo": {"code", "code-oss", "codium", "vscodium", "cursor", "zed", "sublime_text", "neovide", "emacs", "pycharm", "idea",
               "webstorm", "android-studio", "geany", "kate"},
    "chat": {"discord", "vesktop", "telegram", "telegramdesktop", "telegram-desktop", "signal", "slack", "whatsapp", "element",
             "teams", "zapzap", "thunderbird"},
    "oficina": {"libreoffice", "soffice", "onlyoffice", "desktopeditors", "wps", "wpp", "et", "okular", "evince", "papers", "zathura"},
    "notas": {"obsidian", "logseq", "joplin", "notion", "notesnook", "xournalpp"},
    "diseno": {"gimp", "inkscape", "krita", "blender", "figma", "kdenlive", "obs", "darktable", "penpot", "resolve", "shotcut"},
    "archivos": {"thunar", "nautilus", "dolphin", "nemo", "pcmanfm", "pcmanfm-qt"},
    "musica": {"spotify", "strawberry", "rhythmbox", "amberol", "elisa", "youtube-music", "lollypop", "tidal-hifi"},
    "video": {"mpv", "vlc", "celluloid", "smplayer", "stremio", "freetube", "totem", "showtime"},
}

_HOY = r"(?: (?P<cuando>hoy|esta semana))?"
_PEDIDOS = tuple((re.compile(rf"\W*(?:oye\W+)?(?:{patron})\W*"), tema) for patron, tema in (
    (r"(?:cuenta(?:me)?|di(?:me)?|echa(?:te)?|tira)(?: (?:un|otro))? chiste|(?:un|otro) chiste|hazme reir", "chiste"),
    (r"(?:cuenta|di)me (?:algo|un dato(?: curioso)?|una curiosidad)|(?:un )?dato curioso|sorprendeme|otro dato|estoy aburrid[oa]|que cuentas", "curioso"),
    (r"como (?:voy|vamos)(?: hoy)?|(?:que|cuanto) he hecho(?: hoy)?|resumen(?: (?:del dia|de hoy|de mi dia))?|como va mi dia|cuanto llevo(?: hoy)?", "resumen"),
    (r"que (?:cancion |musica )?(?:suena|esta sonando)|que cancion es(?: esta)?|quien canta", "que_suena"),
    (r"(?:muchas |mil )?gracias.{0,20}", "de_nada"),
    (r"te (?:quiero|amo|adoro)(?: mucho)?|eres (?:muy |la mas |el mas )?(?:lind|bonit|tiern|bacan|genial|la mejor|el mejor).{0,12}|que lind[oa](?: eres)?", "carino"),
    (r"chao|adios|hasta (?:luego|manana)|nos vemos|me voy(?: a dormir)?|bye", "chao"),
    (r"silencio|callate|calla|shh+|no (?:me )?hables(?: mas)?(?: hoy| por hoy)?|dejame trabajar", "silencio"),
    (r"(?:ya )?(?:puedes|vuelve a) hablar(?:me)?|hablame|di algo", "habla"),
    (r"ayuda|que (?:puedes|sabes) hacer|que haces|quien eres|para que sirves|comandos", "ayuda"),
))
_CUANTO_EN = re.compile(rf"\W*cuanto (?:tiempo )?(?:llevo|he (?:usado|estado|pasado|jugado)|use|pase|jugue|van?){_HOY}(?: (?:en|con|a|de))? (?P<app>.+?)(?: (?P<cuando2>hoy|esta semana))?\W*")


def clase_de(ventana: ActiveWindow | None) -> str:
    if ventana is None or not ventana.app_class:
        return ""
    clase = ventana.app_class.casefold().strip()
    nombres = {clase, *re.split(r"[-_. ]", clase)}
    for tipo, suyas in _CLASES.items():
        if nombres & suyas:
            return tipo
    if nombres & BROWSER_CLASSES:
        return "video" if is_distraction_window(ventana) else "navegador"
    return "juego" if clase.startswith("steam_app") or nombres & (DISTRACTION_CLASSES - _CLASES["video"]) else "otra"


class Charla:
    def __init__(self, event_bus: EventBus, notifications: Any, *, nivel: Callable[[], str], hablando: Callable[[], bool],
                 bloqueada: Callable[[], bool], escritorio: Callable[[], HyprlandSnapshot | None], clima: Any, saludar: Callable[[], None],
                 equipo: Callable[[], Any], bateria: Callable[[], Any] = read_battery, path: Path | None = None,
                 reloj: Callable[[], datetime] = datetime.now) -> None:
        self._bus, self._avisos, self._nivel, self._hablando, self._bloqueada = event_bus, notifications, nivel, hablando, bloqueada
        self._escritorio, self._clima, self._saludar, self._equipo = escritorio, clima, saludar, equipo
        self._bateria, self._reloj = bateria, reloj
        self._diario = Diario(path or chat_diary_path())
        self._gramatica = Gramatica(GRUPOS)
        self._source = self._vueltas = 0
        ahora = reloj()
        self._ultima_vez = self._ultima_vuelta = self._senal = ahora  # cuándo habló, miró y te sintió
        self._seguido: datetime | None = ahora  # desde cuándo no paras
        self._ido = ahora  # la última vez que estabas
        self._nueva = ""  # una app que nunca te había visto
        self._recientes: deque[str] = deque(maxlen=4)  # temas
        self._cola: list[tuple[str, dict[str, Any], datetime]] = []
        self._ventana: ActiveWindow | None = None
        self._cambios: deque[datetime] = deque(maxlen=80)
        self._tipo, self._en_tipo = "", 0.0
        self._juego, self._en_juego = "", 0.0
        # Las escribe el hilo del teclado: solo cuántas, nunca cuáles.
        self._teclas, self._tecla_en = 0, 0.0
        self._rafaga: deque[int] = deque(maxlen=3)
        self._medio: Any = None
        self._canciones: deque[tuple[str, str]] = deque(maxlen=12)
        self._descargas: dict[str, float] = {}
        self._red: bool | None = None
        self._sin_red: datetime | None = None
        self._red_dicha = False
        self._aparatos: set[str] | None = None
        self._bajos: set[str] = set()
        self._cargando = False
        self._suscrito = ((ACTIVE_WINDOW_CHANGED, self._ventana_cambio), (MEDIA_CHANGED, self._musica_cambio),
                          (DESCARGAS_CHANGED, self._descarga_cambio), (NETWORK_CHANGED, self._red_cambio),
                          (BLUETOOTH_CHANGED, self._aparato_cambio))

    # ── ciclo de vida ──
    def start(self) -> None:
        self.ajustar()

    def ajustar(self, *_cambio: object) -> None:
        encendida = self._nivel() in DESCANSO_MIN
        if encendida and not self._source:
            for evento, funcion in self._suscrito:
                self._bus.subscribe(evento, funcion)
            self._bus.subscribe(KEYBOARD_ACTIVITY, self._tecla, on_main=False)
            self._ultima_vuelta = self._senal = self._seguido = self._reloj()
            self._source = GLib.timeout_add_seconds(_CADA_SEC, self.revisar)
        elif not encendida:
            self.close()

    def close(self) -> None:
        if not self._source:
            return
        for evento, funcion in self._suscrito:
            self._bus.unsubscribe(evento, funcion)
        self._bus.unsubscribe(KEYBOARD_ACTIVITY, self._tecla)
        GLib.source_remove(self._source)
        self._source = 0
        self._diario.guardar()

    # ── lo que va pasando ──
    def _tecla(self, datos: object) -> None:
        if isinstance(datos, dict) and datos.get("kind") == KEY_PRESS:
            self._teclas += 1
            self._tecla_en = time.time()

    def _ventana_cambio(self, ventana: object) -> None:
        if not isinstance(ventana, ActiveWindow):
            return
        antes, self._ventana = self._ventana, ventana
        if ventana.address and (antes is None or antes.address != ventana.address):
            self._senal = self._reloj()
            self._cambios.append(self._senal)

    def _musica_cambio(self, medios: Any) -> None:
        activo = medios.active
        self._medio = activo if activo is not None and activo.is_playing and activo.title else None
        if self._medio is not None:
            cancion = (activo.title, activo.artist)
            if not self._canciones or self._canciones[-1] != cancion:
                self._canciones.append(cancion)

    def _descarga_cambio(self, payload: dict[str, Any]) -> None:
        ahora = self._reloj().timestamp()
        listas = {titulo for titulo in payload.get("done", ()) if titulo in self._descargas}
        largas = [(titulo, ahora - self._descargas[titulo]) for titulo in listas]
        for titulo in listas:
            del self._descargas[titulo]
        if not payload.get("active"):
            self._descargas.clear()
        for titulo in payload.get("doing", ()):
            self._descargas.setdefault(titulo, ahora)
        for titulo, segundos in largas:
            nombre, _, parte = titulo.rpartition(": ")
            if segundos < _DESCARGA_LARGA or parte in {"descarga", "preparando"}:
                continue
            tiempo = duracion(segundos) if segundos >= 60 else ""
            self._anotar(*(("actualizado", {"que": nombre, "tiempo": tiempo}) if parte == "instalación" else
                           ("descarga", {"que": titulo, "tiempo": tiempo})))

    def _red_cambio(self, red: Any) -> None:
        if red.connectivity.level == "unknown":
            return
        hay = red.connectivity.has_internet
        if self._red and not hay:
            self._sin_red, self._red_dicha = self._reloj(), False
        elif hay and self._sin_red is not None:
            fuera = self._reloj() - self._sin_red
            self._sin_red = None
            self._quitar("sin_internet")
            if self._red_dicha:
                self._anotar("internet", {"tiempo": duracion(fuera.total_seconds()) if fuera >= timedelta(minutes=1) else ""})
        self._red = hay

    def _aparato_cambio(self, bluetooth: Any) -> None:
        if not bluetooth.available:  # aún arrancando: los que ya estaban no son novedad
            self._aparatos = None
            return
        conectados = {a.address: a for a in bluetooth.devices if a.connected}
        for direccion, aparato in conectados.items():
            datos = {"aparato": aparato.name, "nivel": aparato.battery_percent}
            if self._aparatos is not None and direccion not in self._aparatos and aparato.name:
                self._anotar("aparato", datos)
            if aparato.battery_percent is not None and aparato.battery_percent <= 15 and direccion not in self._bajos and aparato.name:
                self._bajos.add(direccion)
                self._anotar("aparato_bajo", datos)
        self._aparatos = set(conectados)
        self._bajos &= self._aparatos

    def _anotar(self, tema: str, datos: dict[str, Any] | None = None) -> None:
        self._cola.append((tema, datos or {}, self._reloj() + _CADUCA))

    def _quitar(self, tema: str) -> None:
        self._cola = [aviso for aviso in self._cola if aviso[0] != tema]

    # ── cada minuto ──
    def revisar(self) -> bool:
        ahora = self._reloj()
        # Tras suspender el salto es enorme: no se cuenta como tiempo de uso.
        paso = min((ahora - self._ultima_vuelta).total_seconds(), 1.5 * _CADA_SEC)
        self._ultima_vuelta = ahora
        self._vueltas += 1
        self._sentir(ahora, max(0.0, paso))
        self._mirar_equipo()
        if self._vueltas % _GUARDAR_CADA == 0:
            self._diario.guardar()
        self._cola = [aviso for aviso in self._cola if aviso[2] > ahora]
        if self._diario.callada_hasta > ahora.isoformat():
            self._cola.clear()
            return True
        if self._avisos.paused or self._hablando() or self._ventana is not None and self._ventana.is_fullscreen:
            return True
        if self._cola:
            if not self._bloqueada():
                self._decir_aviso()
        elif self._seguido is not None and ahora - self._ultima_vez >= timedelta(minutes=DESCANSO_MIN[self._nivel()]):
            if (tema := self._escoger(ahora)) and not self._bloqueada():
                self._decir(*tema)
        return True

    def _sentir(self, ahora: datetime, paso: float) -> None:
        """Si estás, qué haces y desde cuándo."""
        teclas, self._teclas = self._teclas, 0
        self._rafaga.append(teclas)
        if self._tecla_en:
            self._senal = max(self._senal, datetime.fromtimestamp(self._tecla_en))
        tipo = clase_de(self._ventana)
        if tipo == "video" and self._medio is not None:
            self._senal = ahora  # viendo algo no se toca nada
        pausa = _PAUSA if self._tecla_en else _PAUSA_SIN_TECLAS
        if ahora - self._senal >= pausa:
            self._seguido = None
            return
        if self._senal - self._ido >= pausa:  # suspendido no hubo vueltas en las que notar que te habías ido
            self._seguido = None
        if self._seguido is None:
            fuera = ahora - self._ido
            self._seguido = self._senal
            self._tipo = ""
            if fuera >= _OTRO_DIA:
                self._anotar("saludo")
            elif fuera >= _AUSENCIA:
                self._anotar("volviste", {"tiempo": duracion(fuera.total_seconds())})
        self._ido = self._senal
        app = self._app()
        if app and len(self._diario.dias) > 3 and not any(app in dia["apps"] for dia in self._diario.dias.values()):
            self._nueva = app
        self._diario.sumar(ahora, paso, app, self._medio.artist if self._medio is not None else "", teclas)
        # Un salto corto a otra app no borra lo que llevabas en la de antes.
        if tipo == self._tipo:
            self._en_tipo += paso
        else:
            self._en_tipo -= 2 * paso
            if self._en_tipo <= 0 or not self._tipo:
                self._tipo, self._en_tipo = tipo, paso
        self._mirar_juego(paso)

    def _app(self) -> str:
        return (self._ventana.application_name or self._ventana.app_class)[:40] if self._ventana is not None and self._ventana.address else ""

    def _ventanas(self) -> list[Any]:
        escritorio = self._escritorio()
        return [v for w in escritorio.workspaces for v in w.windows] if escritorio is not None else []

    def _mirar_juego(self, paso: float) -> None:
        juego = next((v.application_name or v.title for v in self._ventanas() if v.is_game), "")
        if juego:
            if juego != self._juego:
                self._juego, self._en_juego = juego, 0.0
            self._en_juego += paso
        elif self._juego:
            if self._en_juego >= 1200:
                self._anotar("fin_juego", {"juego": self._juego, "tiempo": duracion(self._en_juego)})
            self._juego, self._en_juego = "", 0.0

    def _mirar_equipo(self) -> None:
        bateria = self._bateria()
        if bateria is not None:
            if self._cargando and bateria.plugged and bateria.percent >= 99:
                self._anotar("cargada", {"nivel": bateria.percent})
                self._cargando = False
            elif bateria.percent < 90:
                self._cargando = bateria.plugged
        if self._sin_red is not None and not self._red_dicha and self._reloj() - self._sin_red >= timedelta(minutes=1):
            self._red_dicha = True
            self._anotar("sin_internet")

    # ── de qué hablar ──
    def _base(self, ahora: datetime) -> dict[str, Any]:
        parte = franja(ahora.hour)
        dia = DIAS[ahora.weekday()]
        seguido = (ahora - self._seguido).total_seconds() if self._seguido is not None else 0
        return {"hora": f"{ahora.hour}:{ahora.minute:02d}", "dia": dia, llano(dia): True, "finde": ahora.weekday() >= 5,
                "manana" if parte == "temprano" else parte: True, "largo": seguido >= 2.5 * 3600}

    def _escoger(self, ahora: datetime) -> tuple[str, dict[str, Any]] | None:
        def descansado(tema: str) -> bool:
            antes = self._diario.dicho.get(tema)
            return not antes or ahora - datetime.fromisoformat(antes) >= timedelta(minutes=_TEMAS.get(tema, _HACIENDO)[0])
        base = self._base(ahora)
        temas = {tema: datos for tema, datos in self._posibles(ahora).items()
                 if descansado(tema) and any(self._gramatica.sirve(opcion, {**base, **datos}) for opcion in GRUPOS[tema])}
        # De lo último que habló, solo si no hay otra cosa.
        temas = {tema: datos for tema, datos in temas.items() if tema not in self._recientes} or temas
        if not temas:
            return None
        tema = random.choices(list(temas), [_TEMAS.get(t, _HACIENDO)[1] for t in temas])[0]
        return tema, temas[tema]

    def _posibles(self, ahora: datetime) -> dict[str, dict[str, Any]]:
        diario, hoy = self._diario, self._diario.dia(ahora)
        seguido = (ahora - self._seguido).total_seconds() if self._seguido is not None else 0
        minuto = ahora.hour * 60 + ahora.minute
        app = self._app()
        tiempo = duracion(seguido)
        temas: dict[str, dict[str, Any]] = {"curioso": {}, "ocurrencia": {}, "momento": {}, "chiste": {}, "consejo": {}}
        # cuidarte
        if seguido >= 75 * 60:
            temas["pausa"] = {"tiempo": tiempo, "app": app}
        if seguido >= 40 * 60:
            temas["agua_sola"] = {}
            if 12 * 60 + 15 <= minuto < 14 * 60 + 30:
                temas["almuerzo"] = {"tiempo": tiempo}
            if 19 * 60 + 30 <= minuto < 21 * 60 + 30:
                temas["cena"] = {"tiempo": tiempo}
        if minuto >= 22 * 60 + 30:
            temas["tarde_noche"] = {"tiempo": tiempo}
        if minuto < 5 * 60:
            temas["madrugada"] = {"tiempo": tiempo}
        # lo que haces
        if self._tipo and self._en_tipo >= 25 * 60 and self._tipo == clase_de(self._ventana):
            temas[self._tipo] = {"app": app, "tiempo": duracion(self._en_tipo), "total": duracion(hoy["apps"].get(app, 0))}
        saltos = sum(ahora - cambio <= timedelta(minutes=5) for cambio in self._cambios)
        if saltos >= 25:
            temas["saltos"] = {"n": saltos}
        if (abiertas := len(self._ventanas())) >= 12:
            temas["ventanas"] = {"n": abiertas}
        if sum(self._rafaga) >= 900:
            temas["tecleo"] = {}
        if self._nueva:
            temas["novedad"] = {"app": self._nueva}
        # música
        if self._medio is not None:
            cancion, artista = self._canciones[-1]
            temas["suena"] = {"cancion": cancion, "artista": artista}
            veces = self._canciones.count(self._canciones[-1])
            if veces >= 3:
                temas["repetida"] = {"cancion": cancion, "n": veces}
            seguidas = next((n for n, c in enumerate(reversed(self._canciones)) if c[1] != artista), len(self._canciones))
            if artista and seguidas >= 4:
                temas["artista"] = {"artista": artista, "n": seguidas}
        # el equipo y el cielo
        equipo = self._equipo()
        memoria = equipo.memory
        if memoria.total_bytes and memoria.available_bytes is not None:
            nivel = round(100 * (1 - memoria.available_bytes / memoria.total_bytes))
            if nivel >= 88:
                temas["memoria"] = {"nivel": nivel}
        if (equipo.cpu.temperature_c or 0) >= 85:
            temas["calor"] = {"nivel": round(equipo.cpu.temperature_c)}
        if lluvia := self._lluvia(ahora):
            temas["lluvia_pronto"] = {"que": lluvia}
        # lo que recuerda
        metas = [m for m in _METAS if hoy["meta"] < m <= hoy["teclas"]]
        if metas:
            temas["teclas"] = {"n": miles(metas[-1])}
        antes = diario.anteriores(ahora, 6)
        if hoy["total"] >= 2 * 3600 and len(antes) >= 3 and hoy["total"] > max(d["total"] for d in antes):
            temas["record"] = {"tiempo": duracion(hoy["total"])}
        ayer = diario.anteriores(ahora, 1)
        if ayer and ayer[0]["total"] >= 3600 and ayer[0]["total"] < hoy["total"] < ayer[0]["total"] * 1.5:
            temas["ayer_menos"] = {"ayer": duracion(ayer[0]["total"]), "tiempo": duracion(hoy["total"])}
        if (racha := diario.racha(ahora)) >= 4:
            temas["racha"] = {"n": racha}
        favorita, segundos = mayor(hoy["apps"])
        if segundos >= 3600:
            temas["app_hoy"] = {"app": favorita, "tiempo": duracion(segundos), "porcentaje": round(100 * segundos / hoy["total"])}
        if len(antes) >= 3:
            for tema, cual, campo, minimo in (("app_semana", "apps", "app", 4 * 3600), ("artista_semana", "musica", "artista", 3600)):
                nombre, segundos = mayor(diario.semana(ahora, cual))
                if segundos >= minimo:
                    temas[tema] = {campo: nombre, "tiempo": duracion(segundos)}
        return temas

    def _lluvia(self, ahora: datetime) -> str:
        """A qué hora empieza a llover, si es dentro de poco y ahora no llueve."""
        estado, epoch = self._clima.estado(), ahora.timestamp()
        if not self._clima.ajustes()["mostrar"] or epoch - (estado.get("obtenido") or 0) > presentacion.VIEJO:
            return ""
        tramos = [t for t in estado.get("serie") or [] if t.get("p1") is not None and epoch - 3600 < t["t"] <= epoch + 3 * 3600]
        if not tramos or tramos[0]["p1"] >= 0.2:
            return ""
        moja = next((t for t in tramos if t["p1"] >= 0.5), None)
        return f"{datetime.fromtimestamp(moja['t']).hour}:00" if moja else ""

    # ── decirlo ──
    def _decir_aviso(self) -> None:
        tema, datos, _caduca = self._cola.pop(0)
        if tema == "saludo":
            self._saludar()
            self._ultima_vez = self._reloj()
            return
        if tema == "descarga":
            otras = [aviso for aviso in self._cola if aviso[0] == "descarga"]
            if otras:
                self._quitar("descarga")
                tema, datos = "descargas", {"n": len(otras) + 1}
        self._decir(tema, datos)

    def _decir(self, tema: str, datos: dict[str, Any], **mas: Any) -> Any:
        ahora = self._reloj()
        if tema == "teclas":
            self._diario.dia(ahora)["meta"] = self._diario.dia(ahora)["teclas"]
        if tema == "novedad":
            self._nueva = ""
        texto = self._frase(tema, datos)
        self._recientes.append(tema)
        self._ultima_vez = ahora
        self._diario.dicho[tema] = ahora.isoformat(timespec="seconds")
        # Charla: ni suena ni se queda en el historial.
        return self._avisos.post_assistant(body=texto, **{"urgency": 0, "expire_timeout_ms": 8_000 + 70 * len(texto), **mas})

    def _frase(self, tema: str, datos: dict[str, Any]) -> str:
        return self._gramatica.armar(tema, {**self._base(self._reloj()), **datos}, self._diario.usadas)

    def avisar(self, tema: str, datos: dict[str, Any], **mas: Any) -> Any:
        """Batería, alarmas y temporizador. None si ahora no puede decirlo: que salga el aviso de siempre."""
        if self._nivel() not in DESCANSO_MIN or self._avisos.paused or self._hablando():
            return None
        return self._decir(tema, datos, urgency=1, **mas)

    # ── lo que se le escribe ──
    def pedir(self, frase: str) -> tuple[bool, str | None]:
        plano = llano(" ".join(frase.split()))
        tema = next((tema for patron, tema in _PEDIDOS if patron.fullmatch(plano)), "")
        if not tema:
            en = _CUANTO_EN.fullmatch(plano)
            if en is None:
                return False, None
            self._contestar(self._en_app(en["app"], en["cuando"] or en["cuando2"] or "hoy"))
            return True, None
        if tema in {"silencio", "habla"}:
            manana = (self._reloj() - timedelta(hours=5)).replace(hour=5, minute=0, second=0, microsecond=0) + timedelta(days=1)
            self._diario.callada_hasta = manana.isoformat() if tema == "silencio" else ""
            self._diario.guardar()
        datos: dict[str, Any] = {}
        if tema == "que_suena":
            if self._medio is None:
                tema = "nada_suena"
            else:
                datos = {"cancion": self._medio.title, "artista": self._medio.artist}
        self._contestar(self._resumen() if tema == "resumen" else self._frase(tema, datos))
        return True, None

    def _contestar(self, texto: str) -> None:
        self._ultima_vez = self._reloj()
        self._avisos.post_assistant(body=texto, urgency=0, expire_timeout_ms=12_000 + 70 * len(texto))

    def _resumen(self) -> str:
        ahora = self._reloj()
        hoy = self._diario.dia(ahora)
        lineas = [self._frase("resumen", {"tiempo": duracion(hoy["total"])})]
        apps = sorted(hoy["apps"].items(), key=lambda par: -par[1])[:3]
        if apps := [f"{app} ({duracion(s)})" for app, s in apps if s >= 60]:
            lineas.append(self._frase("resumen_apps", {"que": ", ".join(apps)}))
        artista, segundos = mayor(hoy["musica"])
        if segundos >= 600:
            lineas.append(self._frase("resumen_musica", {"artista": artista}))
        if hoy["teclas"] >= 100:
            lineas.append(self._frase("resumen_teclas", {"n": miles(hoy["teclas"])}))
        if ayer := self._diario.anteriores(ahora, 1):
            lineas.append(self._frase("resumen_ayer", {"ayer": duracion(ayer[0]["total"])}))
        return "\n".join(lineas)

    def _en_app(self, pedida: str, cuando: str) -> str:
        ahora = self._reloj()
        apps = self._diario.dia(ahora)["apps"] if cuando == "hoy" else self._diario.semana(ahora)
        cuales = {app: s for app, s in apps.items() if pedida in llano(app)}
        if not cuales:
            return self._frase("en_app_nada", {"app": pedida, "cuando": cuando})
        app, _segundos = mayor(cuales)
        return self._frase("en_app", {"app": app, "tiempo": duracion(sum(cuales.values())), "cuando": cuando})
