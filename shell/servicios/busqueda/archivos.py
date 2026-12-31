"""«Abre la carpeta proyectos», «busca el pdf de la factura»: lo que se le pide a la mascota.

Se recorre el home con ``find`` en el momento, en un hilo (~1,5 s), y no queda
nada en memoria. Si hay un parecido claro lo abre; si no, los botones del globo
dan a elegir. Una app con ese nombre exacto va primero («abre steam»).
"""
from __future__ import annotations

import os
import re
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from gi.repository import GLib

from ...eventbus import EventBus
from ..aplicaciones.applications import APP_ACTIVATE_REQUESTED
from ..notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from .carpetas import _SIN_ENTRAR
from .gestor_archivos import abrir_carpeta
from .texto import fold_search_text

_CUANTOS = 5
_ELEGIR_MS = 10 * 60_000  # lo que espera la respuesta; el globo se va antes
_VER_CARPETA = "carpeta"

_PEDIDO = re.compile(
    r"\W*(?:(?:oye|hey|ey|hola|porfa|por favor|me|puedes|podrias|quiero que|quiero|necesito que|necesito)\b\W*)*"
    r"(?:(?P<abre>abre(?:me|s|lo)?|abras|abrir(?:me)?)|"
    r"(?:busc(?:a|ar)(?:me)?|buscas|busques|encuentra(?:me)?|encontrar|muestra(?:me)?|ensena(?:me)?|"
    r"donde (?:esta|estan|tengo|quedo|quedaron|deje|guarde|puse)))\b(?P<que>.*)")
_NO_ES_AQUI = re.compile(r"\b(?:internet|google|youtube|la web|pagina|navegador)\b")
_CARPETA = re.compile(r"\b(?:carpetas?|directorios?)\b")
_ARCHIVO = re.compile(r"\b(?:archivos?|ficheros?)\b")
_TIPOS = tuple((re.compile(rf"\b(?:{palabras})\b"), frozenset(extensiones.split())) for palabras, extensiones in (
    ("pdfs?", "pdf"),
    ("fotos?|imagen|imagenes|capturas?", "png jpg jpeg webp gif svg heic avif bmp"),
    ("videos?|peliculas?", "mp4 mkv webm avi mov m4v"),
    ("cancion|canciones|audios?|musica", "mp3 flac ogg opus m4a wav aac"),
    ("documentos?|word", "pdf doc docx odt rtf txt md"),
    ("excel|hojas? de calculo", "xls xlsx ods csv"),
    ("presentacion|presentaciones|diapositivas|powerpoint", "ppt pptx odp"),
    ("zips?|comprimidos?", "zip rar 7z tar gz xz zst"),
))
_SOBRA = frozenset("el la los las lo un una unos unas de del en mi mis tu que se llama llaman llamado llamada llamados llamadas "
                   "con nombre porfa por favor a al y donde este esta ese esa sobre para".split())
# Abrir esto podría ejecutarlo, y el nombre es solo un parecido: se enseña dónde está.
_EJECUTABLES = frozenset("desktop sh bash run appimage exe bat msi jar".split())


@dataclass(frozen=True)
class Pedido:
    palabras: tuple[str, ...]
    dicho: str
    abrir: bool
    clase: str = ""  # "d" carpeta, "f" archivo, "" lo que sea
    extensiones: frozenset[str] = frozenset()
    ocultos: bool = False


@dataclass(frozen=True)
class Hallado:
    ruta: str  # desde el home
    carpeta: bool
    exacto: bool

    @property
    def nombre(self) -> str:
        return os.path.basename(self.ruta)

    @property
    def lugar(self) -> str:
        return os.path.join("~", os.path.dirname(self.ruta)).rstrip("/")


def _palabras(texto: str) -> tuple[str, ...]:
    """Las que importan, sin la ese del plural: «facturas» encuentra «factura»."""
    sueltas = re.findall(r"[^\W_]+", texto)
    return tuple(p[:-1] if len(p) > 4 and p.endswith("s") else p for p in sueltas if p not in _SOBRA)


def entender(frase: str) -> Pedido | None:
    plano = fold_search_text(frase)
    pedido = _PEDIDO.match(plano)
    if pedido is None or _NO_ES_AQUI.search(plano):
        return None
    que = pedido["que"]
    clase = "d" if _CARPETA.search(que) else "f" if _ARCHIVO.search(que) else ""
    limpio = _ARCHIVO.sub(" ", _CARPETA.sub(" ", que))
    extensiones: frozenset[str] = frozenset()
    if clase != "d":
        for patron, suyas in _TIPOS:
            # «abre música» es la carpeta; «abre la música de Ana», un tipo.
            if patron.search(limpio) and _palabras(patron.sub(" ", limpio)):
                limpio, extensiones = patron.sub(" ", limpio), suyas
                break
    return Pedido(_palabras(limpio), " ".join(p for p in limpio.split() if p not in _SOBRA).lstrip(" ,;:¿¡\"'«").rstrip(" .,;:?!\"'»"),
                  bool(pedido["abre"]), clase, extensiones, bool(re.search(r"(?:^|\s)\.\w", que)))


def buscar(pedido: Pedido, home: Path) -> list[Hallado]:
    """Los que tienen todas las palabras en su ruta y alguna en el nombre, el más parecido primero."""
    podar = [*_SIN_ENTRAR, *(() if pedido.ocultos else (".*",))]
    nombres = [parte for nombre in podar for parte in ("-o", "-name", nombre)][1:]
    # %Y: lo que hay detrás de un enlace.
    orden = ["nice", "-n", "10", "find", ".", "-xdev", "-mindepth", "1", "(", *nombres, ")", "-prune",
             "-o", "-printf", r"%Y %T@ %P\0"]
    salida = subprocess.run(orden, cwd=home, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=60).stdout
    hallados = []
    for linea in salida.split(b"\0"):
        if not linea:
            continue
        tipo, fecha, ruta = os.fsdecode(linea).split(" ", 2)
        plano = ruta.lower() if ruta.isascii() else fold_search_text(ruta)
        if not all(palabra in plano for palabra in pedido.palabras) or pedido.clase and tipo != pedido.clase:
            continue
        nombre = plano.rpartition("/")[2]
        aciertos = sum(palabra in nombre for palabra in pedido.palabras)
        raiz, _, extension = nombre.rpartition(".")
        if not aciertos or pedido.extensiones and (tipo == "d" or extension not in pedido.extensiones):
            continue
        exacto = pedido.palabras in {_palabras(nombre), _palabras(raiz) if tipo != "d" else None}
        hallados.append(((-aciertos, nombre != pedido.dicho, not exacto, not nombre.startswith(pedido.palabras[0]), tipo != "d", plano.count("/"),
                          -float(fecha)), Hallado(ruta, tipo == "d", exacto)))
    hallados.sort(key=lambda par: par[0])
    return [hallado for _nota, hallado in hallados]


def claro(hallados: list[Hallado]) -> bool:
    """Que no hay que preguntar cuál: es el único, o se llama justo así y está más a mano que los demás."""
    if len(hallados) < 2:
        return bool(hallados)
    uno, otro = hallados[:2]
    return uno.exacto and not (otro.exacto and (otro.carpeta, otro.ruta.count("/")) == (uno.carpeta, uno.ruta.count("/")))


def abrir(ruta: Path, *, run=subprocess.Popen) -> str:
    """Devuelve el error para mostrar, o ''. Espera un poco por si no hay con qué abrirlo."""
    if ruta.is_dir():
        return abrir_carpeta(str(ruta))
    if not ruta.exists():
        return "Ese archivo ya no existe."
    try:
        proceso = run(["xdg-open", str(ruta)], cwd=Path.home(), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL, start_new_session=True)
        fallo = proceso.wait(timeout=4) != 0
    except subprocess.TimeoutExpired:
        fallo = False  # sigue vivo: es el propio programa
    except OSError:
        fallo = True
    return f"No pude abrir «{ruta.name}»: puede que no tengas un programa para ese tipo de archivo." if fallo else ""


def _corto(texto: str, largo: int) -> str:
    """Se recorta por el medio, que la extensión importa."""
    return texto if len(texto) <= largo else f"{texto[:largo - 9]}…{texto[-8:]}"


class Archivos:
    def __init__(self, event_bus: EventBus, notifications: Any, applications: Any, *, home: Path | None = None) -> None:
        self._bus, self._avisos, self._apps = event_bus, notifications, applications
        self._home = home or Path.home()
        self._ocupado = False
        self._ofrecido: tuple[int, dict[str, Hallado]] = (0, {})  # (aviso, botón → qué abre)

    def start(self) -> None:
        self._bus.subscribe(NOTIFICATION_ACTION_INVOKED, self._elegido)

    def close(self) -> None:
        self._bus.unsubscribe(NOTIFICATION_ACTION_INVOKED, self._elegido)

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        pedido = entender(frase)
        if pedido is None:
            return False, None
        if not pedido.palabras:
            return True, "¿Cuál? Añade su nombre, o una parte"
        if pedido.abrir and not pedido.clase and not pedido.extensiones and (app := self._app(pedido.palabras)):
            self._bus.emit(APP_ACTIVATE_REQUESTED, app)
            return True, None
        if self._ocupado:
            return True, "Todavía estoy con lo anterior"
        self._en_hilo(lambda: self._buscar(pedido))
        return True, None

    def _app(self, palabras: tuple[str, ...]) -> str:
        for app in self._apps.snapshot.applications:
            if palabras in {_palabras(fold_search_text(app.name)), _palabras(app.id.lower().rpartition(".")[2])}:
                return app.id
        return ""

    # ── en el hilo ──
    def _en_hilo(self, tarea: Callable[[], None]) -> None:
        def correr() -> None:
            try:
                tarea()
            except Exception as error:  # noqa: BLE001 — que se sepa, y que no se quede ocupada
                print(f"shell: archivos: {error!r}", flush=True)
                self._decir("Algo falló buscando en tus carpetas.")
            finally:
                self._ocupado = False
        self._ocupado = True
        threading.Thread(target=correr, name="jugoo-archivos", daemon=True).start()

    def _buscar(self, pedido: Pedido) -> None:
        hallados = buscar(pedido, self._home)
        if not hallados:
            self._decir(f"No encontré nada {'de ese tipo ' if pedido.extensiones else ''}que se llame «{pedido.dicho}» en tu carpeta personal.")
        elif not claro(hallados):
            cuantos = f"Encontré {len(hallados)}; estos son los más parecidos:" if len(hallados) > _CUANTOS else "¿Cuál de estos?"
            self._decir(cuantos, {str(n): (f"{_corto(h.nombre, 32)} · {_corto(os.path.basename(h.lugar), 18)}", h)
                                  for n, h in enumerate(hallados[:_CUANTOS])})
        elif pedido.abrir:
            self._abrir(hallados[0])
        else:
            uno = hallados[0]
            botones = {"0": ("Abrir", uno)}
            if not uno.carpeta:
                botones[_VER_CARPETA] = ("Ver en su carpeta", uno)
            self._decir(f"Aquí está: {uno.nombre}, en {uno.lugar}.", botones)

    def _abrir(self, hallado: Hallado) -> None:
        ruta = self._home / hallado.ruta
        if not hallado.carpeta and ruta.suffix[1:].lower() in _EJECUTABLES:
            self._decir(abrir(ruta.parent) or f"«{hallado.nombre}» es un programa: te abro su carpeta y decides tú.")
        elif error := abrir(ruta):
            self._decir(error)
        elif hallado.carpeta:
            self._decir(f"Abriendo ~/{hallado.ruta}.")
        else:
            self._decir(f"Abriendo {hallado.nombre}, de {hallado.lugar}.", {_VER_CARPETA: ("Ver en su carpeta", hallado)})

    # ── el globo ──
    def _decir(self, texto: str, botones: dict[str, tuple[str, Hallado]] | None = None) -> None:
        botones = botones or {}

        def poner() -> bool:
            aviso = self._avisos.post_assistant(
                body=texto, expire_timeout_ms=_ELEGIR_MS if len(botones) > 1 else 9_000,
                actions=tuple((clave, etiqueta) for clave, (etiqueta, _h) in botones.items()))
            if aviso is not None:
                if self._ofrecido[0]:
                    self._avisos.expire(self._ofrecido[0])  # a la de antes ya no se le puede contestar
                self._ofrecido = (aviso.id, {clave: hallado for clave, (_e, hallado) in botones.items()})
            return False
        GLib.idle_add(poner)

    def _elegido(self, payload: tuple[int, str]) -> None:
        numero, clave = payload
        aviso, opciones = self._ofrecido
        if numero != aviso or clave not in opciones:
            return
        hallado = opciones[clave]
        if clave == _VER_CARPETA:
            hallado = Hallado(os.path.dirname(hallado.ruta) or ".", True, True)
        self._en_hilo(lambda: self._abrir(hallado))
