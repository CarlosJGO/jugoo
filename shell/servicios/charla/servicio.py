"""Decide cuándo y de qué habla la mascota durante el día.

Un solo reloj, de un minuto, y los eventos que Jugoo ya emite. Lo que pasa
(una descarga, el internet, el calor) se dice en cuanto se puede; lo demás, solo
si hace rato que no habla. Cada tema descansa después de salir. Lo que dice sale de
``frases.py`` y lo que recuerda está en ``diario.py``.
"""
from __future__ import annotations

import random
import re
import time
from collections import Counter, deque
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Sequence

from gi.repository import GLib

from ... import config
from ...eventbus import EventBus
from ...models import NOTIFICATION_KIND_ASSISTANT, ActiveWindow, HyprlandSnapshot
from ...runtime_paths import chat_diary_path
from ..bluetooth.bluetooth import BLUETOOTH_CHANGED
from ..clima import presentacion
from ..descargas.servicio import EVENTO as DESCARGAS_CHANGED
from ..escritorio.hyprland import ACTIVE_WINDOW_CHANGED
from ..multimedia.media import MEDIA_CHANGED
from ..notificaciones.notifications import NOTIFICATIONS_FOUND_EMPTY
from ..recordatorios.decir import a_ti
from ..recordatorios.entender import llano
from ..recordatorios.repetir import DIAS
from ..red.network import NETWORK_CHANGED
from ..saludo.servicio import franja
from ..sistema.battery import read_battery
from ..tareas.vigilancia.contexto import BROWSER_CLASSES, DISTRACTION_CLASSES, is_distraction_window
from ..teclado.actividad import KEY_PRESS, KEYBOARD_ACTIVITY
from ..teclado.gatos import available_cats, nombres as nombres_de
from .diario import Diario, dia_de, duracion, mayor, miles
from .equipo import Equipo
from .frases import GRUPOS
from .gramatica import Gramatica
from .historia import Historia, costumbre
from .ingenio import Ingenio
from .repertorio import APOYO, GRAVE, eco_de, limpiar, tema_de
from .sorpresas import LOGROS, PALABRAS, dia_raro, logro_nuevo, redondo

DESCANSO_MIN = {"poco": 75, "normal": 35, "mucho": 15}  # entre charla y charla
_CADA_SEC = 60
_GUARDAR_CADA = 5  # vueltas
_CADUCA = timedelta(minutes=15)  # un aviso que no se pudo decir a tiempo ya no interesa
_PAUSA, _PAUSA_SIN_TECLAS = timedelta(minutes=5), timedelta(minutes=25)
_AUSENCIA = timedelta(minutes=20)
_OTRO_DIA = timedelta(hours=4)
_DESCARGA_LARGA = 20
_PARPADEO = timedelta(seconds=15)  # un corte más breve no es noticia
_ENTRE_CAIDAS = 10  # minutos; una red que va y viene no da para hablar cada vez
_BURLAS, _BURLAS_EN, _ENTRE_BURLAS = 3, timedelta(minutes=30), 3  # por no tener notificaciones: tres cada media hora, a 3 minutos o más

# tema: (minutos que descansa, peso). Más peso, antes sale.
_TEMAS = {
    "pausa": (70, 9), "madrugada": (60, 8), "tarde_noche": (240, 7), "almuerzo": (1200, 8), "cena": (1200, 6),
    "lluvia_pronto": (300, 9), "saltos": (120, 6), "ventanas": (360, 4), "tecleo": (240, 4),
    "repetida": (240, 6), "artista": (240, 5), "suena": (300, 2), "artista_semana": (4000, 3),
    "teclas": (1, 5), "record": (1200, 5), "racha": (2800, 3), "ayer_menos": (1200, 3), "app_hoy": (400, 3), "app_semana": (4000, 4),
    "novedad": (400, 5), "momento": (300, 2), "curioso": (150, 2), "refran_hoy": (400, 1), "ocurrencia": (150, 2), "chiste": (240, 1), "consejo": (700, 1),
    "agua_sola": (180, 2),
    "costumbre": (2800, 5), "costumbre_si": (2800, 3), "semana_va": (4000, 4), "lista_llena": (2000, 4), "gasto_semana": (4000, 4), "habito_flojo": (1400, 5), "sin_meta": (1400, 9),
    "conocerte": (1440, 4), "sabe_comida": (4000, 4), "sabe_bebida": (4000, 3), "sabe_pelicula": (9000, 4), "sabe_lugar": (9000, 1), "sabe_nombre": (2000, 2),
    "hito": (1400, 20), "dia_raro": (1400, 20),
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
    (r"(?:cuenta(?:me)?|di(?:me)?|echa(?:te)?|tira)(?: (?:un|otro))? chistes?(?: (?:de|sobre|mas) .{1,20})?|(?:un|otro) chiste(?: de .{1,20})?|hazme reir|(?:di|dime|cuentame) algo (?:gracioso|chistoso|divertido)", "chiste"),
    (r"(?:cuenta|di)me (?:algo|un dato(?: curioso)?|una curiosidad)|(?:un )?dato curioso|sorprendeme|otro dato|que cuentas", "curioso"),
    (r"como (?:voy|vamos)(?: hoy)?|(?:que|cuanto) (?:he hecho|hice)(?: hoy)?|resumen(?: (?:del dia|de hoy|de mi dia))?|como va mi dia|cuanto (?:tiempo )?llevo(?: hoy)?", "resumen"),
    (r"que (?:cancion |musica )?(?:suena|esta sonando)|que cancion es(?: esta)?|quien canta", "que_suena"),
    (r"(?:muchas |mil )?gracias.{0,20}", "de_nada"),
    (r"te (?:quiero|amo|adoro)(?: mucho)?|eres (?:muy |la mas |el mas )?(?:lind|bonit|tiern|bacan|genial|la mejor|el mejor).{0,12}|que lind[oa](?: eres)?", "carino"),
    (r"fel[ií]z (?:ano|navidad|nochebuena|dia|finde|fin de semana|noche|ano nuevo)(?: nuevo)?.{0,20}|felices fiestas.{0,20}", "felices"),
    (r"chao|adios|hasta (?:luego|manana)|nos vemos|me voy(?: a dormir)?|bye", "chao"),
    (r"silencio|callate|calla|shh+|no (?:me )?hables(?: mas)?(?: hoy| por hoy)?|dejame trabajar", "silencio"),
    (r"(?:ya )?(?:puedes|vuelve a) hablar(?:me)?|hablame|habla|di(?:me)? algo|hablemos ya", "habla"),
    (r"que me perdi|que (?:paso|hubo|llego) (?:mientras no estaba|mientras no estuve|en mi ausencia|cuando no estaba)|llego algo|(?:alguien )?me (?:escribieron|escribio(?: alguien)?|llamaron)", "perdiste"),
    (r"ayuda|que (?:puedes|sabes) hacer|para que sirves|comandos", "ayuda"),
))
_ERES = re.compile(r"(?:y )?(?:tu )?(?:eres|te llamas|tu nombre es)(?: (?:el|la))? (.+)|(.+) (?:te llamas|eres(?: tu)?)")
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
                 equipo: Callable[[], Any], red: Callable[[], Any], nombres: Callable[[], Sequence[str]], bateria: Callable[[], Any] = read_battery, path: Path | None = None,
                 saberes: Callable[[datetime], dict[str, dict[str, Any]]] = lambda _ahora: {}, reloj: Callable[[], datetime] = datetime.now) -> None:
        self._bus, self._avisos, self._nivel, self._hablando, self._bloqueada = event_bus, notifications, nivel, hablando, bloqueada
        self._escritorio, self._clima, self._saludar, self._leer_red = escritorio, clima, saludar, red
        self._bateria, self._reloj, self._nombres, self._saberes = bateria, reloj, nombres, saberes
        self._diario = Diario(path or chat_diary_path())
        self._gramatica = Gramatica(GRUPOS)
        self._ingenio = Ingenio(lambda tema, **datos: self._frase(tema, datos), reloj)
        self.historia = Historia(self._diario, lambda tema, **datos: self._frase(tema, datos), self._contestar, reloj)
        self._equipo = Equipo(equipo, self.apps)
        self._source = self._vueltas = 0
        ahora = reloj()
        self._ultima_vez = self._ultima_vuelta = self._senal = ahora  # cuándo habló, miró y te sintió
        self._seguido: datetime | None = ahora  # desde cuándo no paras
        self._ido = ahora  # la última vez que estabas
        self._fuera = (ahora, ahora)  # la última ausencia, de cuándo a cuándo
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
        self._red_dicha: bool | None = None  # None: aún no se sabe si es un parpadeo
        self._conexion: Any = None  # por dónde venía el internet
        self._red_ahora: Any = None
        self._caidas: deque[datetime] = deque(maxlen=20)
        self._vacias: deque[datetime] = deque(maxlen=99)  # cuándo abriste las notificaciones para nada
        self._burlas: deque[datetime] = deque(maxlen=_BURLAS)
        self._aparatos: set[str] | None = None
        self._bajos: set[str] = set()
        self._cargando = False
        self._suscrito = ((ACTIVE_WINDOW_CHANGED, self._ventana_cambio), (MEDIA_CHANGED, self._musica_cambio),
                          (DESCARGAS_CHANGED, self._descarga_cambio), (NETWORK_CHANGED, self._red_cambio),
                          (BLUETOOTH_CHANGED, self._aparato_cambio), (NOTIFICATIONS_FOUND_EMPTY, self._sin_notificaciones))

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
            # La red ya estaba leída antes de suscribirse: sin esto, la primera caída pasaría sin que se note.
            self._red = self._sin_red = None
            self._red_cambio(self._leer_red())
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
        hay, self._red_ahora = red.connectivity.has_internet, red
        if self._red and not hay:
            self._sin_red, self._red_dicha = self._reloj(), None
            GLib.timeout_add_seconds(int(_PARPADEO.total_seconds()) + 1, self._mirar_caida)
        elif hay and self._sin_red is not None:
            fuera = self._reloj() - self._sin_red
            self._sin_red = None
            self._quitar("sin_internet")
            self._quitar("wifi_apagado")
            if self._red_dicha:
                self._anotar("internet", {"tiempo": duracion(fuera.total_seconds()) if fuera >= timedelta(minutes=1) else ""})
                self._ya()
        self._red = hay
        if hay:
            self._conexion = red.primary

    def _mirar_caida(self) -> bool:
        ahora = self._reloj()
        if self._sin_red is not None and self._red_dicha is None and ahora - self._sin_red >= _PARPADEO:
            self._caidas.append(ahora)
            tema, datos = self._por_que_cayo()
            self._red_dicha = self._descansado(tema, _ENTRE_CAIDAS)
            if self._red_dicha:
                veces = sum(ahora - caida <= timedelta(hours=1) for caida in self._caidas)
                self._anotar(tema, {**datos, "n": veces if veces >= 3 else None})
                self._ya()
        return False

    def _por_que_cayo(self) -> tuple[str, dict[str, Any]]:
        """Si se soltó el wifi o el cable, o si siguen bien y lo que falla es de ahí para afuera."""
        antes, red = self._conexion, self._red_ahora
        if antes is None:
            return "sin_internet", {}
        wifi = antes.device_type == "wifi"
        interfaz = red.wifi if wifi else red.ethernet
        if interfaz is not None and interfaz.connected:
            return "sin_internet", {"router": True}
        if not wifi:
            return "sin_internet", {"cable": True}
        return ("sin_internet", {"wifi": True, "red": antes.connection_name}) if red.wireless_enabled else ("wifi_apagado", {})

    def _sin_notificaciones(self, _nada: object = None) -> None:
        ahora = self._reloj()
        self._vacias.append(ahora)
        gastadas = len(self._burlas) == _BURLAS and ahora - self._burlas[0] < _BURLAS_EN
        if gastadas or self._callada() or self._estorba() or not self._descansado("vacio", _ENTRE_BURLAS) or self._bloqueada():
            return
        self._burlas.append(ahora)
        veces = sum(ahora - vez < _BURLAS_EN for vez in self._vacias)
        self._decir("vacio", {"n": veces if veces >= 3 else None})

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

    def _callada(self) -> bool:
        return self._diario.callada_hasta > self._reloj().isoformat()

    def _estorba(self) -> bool:
        return self._avisos.paused or self._hablando() or self._ventana is not None and self._ventana.is_fullscreen

    def _ya(self) -> None:
        """Lo que acaba de pasar, sin esperar a la próxima vuelta. Si ahora no puede, queda en la cola."""
        if self._source and self._cola and not self._callada() and not self._estorba() and not self._bloqueada():
            self._decir_aviso()

    # ── cada minuto ──
    def revisar(self) -> bool:
        ahora = self._reloj()
        # Tras suspender el salto es enorme: no se cuenta como tiempo de uso.
        paso = min((ahora - self._ultima_vuelta).total_seconds(), 1.5 * _CADA_SEC)
        self._ultima_vuelta = ahora
        self._vueltas += 1
        self._sentir(ahora, max(0.0, paso))
        self._mirar_bateria()
        self._mirar_caida()
        self._mirar_sorpresas(ahora)
        self._equipo.mirar(ahora)
        if self._vueltas % _GUARDAR_CADA == 0:
            self._diario.guardar()
        self._cola = [aviso for aviso in self._cola if aviso[2] > ahora]
        if self._callada():
            self._cola.clear()
            return True
        if self._estorba():
            return True
        if self._cola:
            if not self._bloqueada():
                self._decir_aviso()
        elif self._seguido is not None:
            tema = self._equipo.noticia(self._descansado)  # se dice cuando pasa, no cuando toca charla
            if not tema and ahora - self._ultima_vez >= timedelta(minutes=DESCANSO_MIN[self._nivel()]):
                tema = self._escoger(ahora)
            if tema and not self._bloqueada():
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
            if fuera >= _AUSENCIA:
                self._fuera = (self._ido, ahora)
            if fuera >= _OTRO_DIA:
                self._anotar("saludo")
            elif fuera >= _AUSENCIA:
                llego = self._recados()
                self._anotar("volviste", {"tiempo": duracion(fuera.total_seconds()), "que": llego, "llego": bool(llego)})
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

    def apps(self) -> list[tuple[str, int, bool]]:
        """Las ventanas abiertas: nombre, proceso y si es una terminal."""
        return [(v.application_name or v.app_class, v.pid, clase_de(v) == "terminal") for v in self._ventanas() if v.pid]

    def _recados(self) -> str:
        """«3 de Discord y 1 de Telegram»: lo que llegó en la última ausencia."""
        desde, hasta = (cuando.timestamp() for cuando in self._fuera)
        cuantos = Counter(a.app_name for a in self._avisos.snapshots if a.kind != NOTIFICATION_KIND_ASSISTANT and not a.dismissed and desde <= a.timestamp <= hasta)
        partes = [f"{n} de {app}" for app, n in cuantos.most_common(3)]
        return " y ".join(filter(None, (", ".join(partes[:-1]), *partes[-1:])))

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

    def _mirar_bateria(self) -> None:
        bateria = self._bateria()
        if bateria is not None:
            if self._cargando and bateria.plugged and bateria.percent >= 99:
                self._anotar("cargada", {"nivel": bateria.percent})
                self._cargando = False
            elif bateria.percent < 90:
                self._cargando = bateria.plugged

    def _mirar_sorpresas(self, ahora: datetime) -> None:
        if self._seguido is None:
            return
        callada = ahora - self._ultima_vez >= timedelta(minutes=10)
        hora = f"{ahora.hour}{ahora.minute:02d}"
        if hora == "1111" and callada and self._descansado("once_once", 4000):
            self._anotar("once_once")
        elif ahora.hour >= 12 and hora == hora[::-1] and callada and self._descansado("capicua", 9000):
            self._anotar("capicua")
        # Uno al día: el primer día se ganan varios de golpe.
        if self._vueltas % _GUARDAR_CADA == 0 and self._descansado("logro", 600) and (logro := logro_nuevo(self._diario, ahora)):
            self._anotar("logro", logro)

    # ── de qué hablar ──
    def _base(self, ahora: datetime) -> dict[str, Any]:
        parte = franja(ahora.hour)
        dia = DIAS[ahora.weekday()]
        seguido = (ahora - self._seguido).total_seconds() if self._seguido is not None else 0
        return {"nombre": next(iter(self._nombres()), ""), "hora": f"{ahora.hour}:{ahora.minute:02d}", "dia": dia, llano(dia): True, "finde": ahora.weekday() >= 5,
                "manana" if parte == "temprano" else parte: True, "largo": seguido >= 2.5 * 3600, "sin_red": self._red is False}

    def _descansado(self, tema: str, minutos: int) -> bool:
        antes = self._diario.dicho.get(tema)
        return not antes or self._reloj() - datetime.fromisoformat(antes) >= timedelta(minutes=minutos)

    def _escoger(self, ahora: datetime) -> tuple[str, dict[str, Any]] | None:
        base = self._base(ahora)
        temas = {tema: datos for tema, datos in self._posibles(ahora).items()
                 if self._descansado(tema, _TEMAS.get(tema, _HACIENDO)[0]) and any(self._gramatica.sirve(opcion, {**base, **datos}) for opcion in GRUPOS[tema])}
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
        temas: dict[str, dict[str, Any]] = {"curioso": {}, "ocurrencia": {}, "momento": {}, "chiste": {}, "refran_hoy": {}, "consejo": {}}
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
        # lo que sabe de ti
        if suele := costumbre(diario, ahora):
            if suele[0] == app:
                temas["costumbre_si"] = {"app": app, "n": suele[1]}
            elif ahora.minute >= 20 and not hoy["horas"].get(str(ahora.hour), {}).get(suele[0]):
                temas["costumbre"] = {"app": suele[0]}
        if ahora.weekday() == 6 and ahora.hour >= 15 and len(diario.anteriores(ahora, 6)) >= 3:
            temas["semana_va"] = {"tiempo": duracion(sum(diario.semana(ahora).values()))}
        if diario.desde and (cumplen := redondo(date.fromisoformat(diario.desde), ahora.date())):
            temas["hito"] = {"que": cumplen}
        if raro := dia_raro(ahora):
            temas["dia_raro"] = {"eso": raro}
        temas |= self._saberes(ahora)
        # el cielo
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
            if en := _CUANTO_EN.fullmatch(plano):
                texto = self._en_app(en["app"], en["cuando"] or en["cuando2"] or "hoy")
            else:
                texto = self._ingenio.contestar(frase) or self._repertorio(frase, plano)
            if texto:
                self._contestar(texto)
            return bool(texto), None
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
        if tema == "perdiste":
            tema, datos = ("perdiste", {"que": llego}) if (llego := self._recados()) else ("perdiste_nada", {})
        self._contestar(self._resumen() if tema == "resumen" else self._frase(tema, datos))
        return True, None

    def _por_su_nombre(self, limpio: str) -> str:
        """«¿Kira?» y «¿eres Kira?»."""
        suyos = {llano(n) for n in self._nombres()}
        if limpio in suyos:
            return "llamada"
        quien = _ERES.fullmatch(limpio)
        if not quien:
            return ""
        dicho = quien[1] or quien[2]
        return "si_soy" if dicho in suyos else "no_soy" if any(dicho in map(llano, nombres_de(c)) for c in available_cats()) else ""

    def _repertorio(self, frase: str, plano: str) -> str:
        suyo, que = self._por_su_nombre(limpiar(plano)) or tema_de(limpiar(plano)), ""
        if not suyo and (elegido := self._ingenio.entre_dos(frase)):
            return elegido
        if suyo in {"", "no_puedo", "que_opinas"} and config.TASK_WATCHER_AI_ENABLED:
            return ""  # la IA local lo contesta mejor
        if not suyo:
            suyo, que = eco_de(frase)
        if suyo in PALABRAS:
            if "secreto" not in self._diario.logros:
                self._diario.logros["secreto"] = dia_de(self._reloj())
                self._anotar("logro", next({"que": nombre, "eso": por} for clave, nombre, por, _cumple in LOGROS if clave == "secreto"))
        return self._frase(suyo, {"eso": a_ti(que[:1].lower() + que[1:])}) if suyo else ""

    def apoyar(self, frase: str) -> bool:
        """Si suena a que alguien se quiere hacer daño: con quién hablar, antes que cualquier otra cosa."""
        if not GRAVE.fullmatch(limpiar(llano(frase))):
            return False
        self._ultima_vez = self._reloj()
        self._avisos.post_assistant(body=APOYO, urgency=0, expire_timeout_ms=60_000)
        return True

    def responder(self, tema: str, **datos: Any) -> None:
        self._contestar(self._frase(tema, datos))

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
