"""«Abre la carpeta proyectos», «busca el pdf de la factura»: lo que se le pide a la mascota.

Aquí se entiende la frase y se contesta; buscar lo hace ``indice.py``, en todo el
sistema o solo en la carpeta que se diga («en descargas»). Si hay un parecido
claro lo abre; si no, los botones del globo dan a elegir. Una app con ese nombre
exacto va primero («abre steam»). Con «cópiame…» o «dame la ruta…» va al
portapapeles (``copiar.py``), y «lo último que se descargó» se elige por fecha.
"""
from __future__ import annotations

import os
import re
import subprocess
import threading
import time
from itertools import islice
from pathlib import Path
from typing import Any, Callable

from gi.repository import Gio, GLib

from ...eventbus import EventBus
from ...runtime_paths import xdg_cache_dir
from ..aplicaciones.applications import APP_ACTIVATE_REQUESTED
from ..notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from ..hilo.entender import dedazos
from ..pantalla.captura import carpeta_capturas
from .copiar import ARCHIVO, CORTESIA, RUTA, copiar, para_copiar
from .gestor_archivos import abrir_carpeta
from .indice import DESCARGADO, MODIFICADO, RECIENTE, SOBRA, Buscador, Hallado, Pedido, palabras_de
from .texto import fold_search_text

_CUANTOS = 5
_ELEGIR_MS = 10 * 60_000  # lo que espera la respuesta; el globo se va antes
_VER_CARPETA, _ES_APP, _NADA, _MEJOR = "carpeta", "app", "nada", "mejor"

_PEDIDO = re.compile(
    CORTESIA +
    r"(?:(?P<abre>abre(?:me|s|lo)?|abras|abrir(?:me)?)|"
    r"(?:busc(?:a|ar)(?:me)?|buscas|busques|encuentra(?:me)?|encontrar|muestra(?:me)?|ensena(?:me)?|"
    r"donde (?:esta|estan|tengo|quedo|quedaron|deje|guarde|puse)))\b(?P<que>.*)")
_NO_ES_AQUI = re.compile(r"\b(?:internet|google|youtube|la web|pagina|navegador)\b")
# «Abre el navegador»: la app que el sistema usa para eso.
_LA_DE = re.compile(CORTESIA + r"(?:abre(?:me)?|abrir|lanza|inicia)\s+(?:(?:el|la|mi|un|una)\s+)?(?P<cual>navegador|internet|correo|email|explorador(?: de archivos)?|gestor de archivos|reproductor(?: de video)?|editor(?: de texto)?|terminal|consola|calculadora)\W*")
_PARA = {"navegador": "x-scheme-handler/http", "internet": "x-scheme-handler/http", "correo": "x-scheme-handler/mailto", "email": "x-scheme-handler/mailto",
         "explorador": "inode/directory", "gestor": "inode/directory", "reproductor": "video/mp4", "editor": "text/plain"}
_CATEGORIA = {"terminal": "TerminalEmulator", "consola": "TerminalEmulator", "calculadora": "Calculator"}
_QUE_HAY = re.compile(CORTESIA + r"(?:que (?:hay|tengo)|cuant[oa]s? (?:archivos|cosas) (?:hay|tengo)) en (?P<donde>.+?)\W*")
_CARPETA = re.compile(r"\b(?:carpetas?|directorios?)\b")
_EN = re.compile(r"\b(?:en|dentro de)\s+(?:(?:el|la|los|las|mi|mis|tu|tus|carpetas?|directorios?|de|del)\s+)*")
_EN_CARPETA = re.compile(r"\b(?:en|dentro de)\s+(?:(?:el|la|mi|tu|una)\s+)?(?:carpeta|directorio)\s+(?:(?:de|del)\s+)?(\S+)")
_EN_TODO = re.compile(r"\b(?:en|por)\s+(?:tod[oa]\s+)?(?:el|la|mi|tu)\s+(?:sistema|pc|compu|computador|computadora|ordenador|equipo|disco)\b")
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
_QUE = r"carpetas?|directorios?|descargas?"
_N = r"(?:\d+|dos|tres|cuatro|cinco)"
_TERMINA = r"(?:o|e|ue|aron|ad[oa]s?|aste|amos|ar)"
_ULTIMO = re.compile(
    rf"(?:\b(?P<antes>{_QUE})\s+)?(?:\bdel?\s+)?(?:\b(?:lo|el|la|los|las|mi|mis)\s+)?(?:\b{_N}\s+)?\b(?:"
    rf"(?:ultim[oa]|mas\s+nuev[oa]|(?:mas\s+)?reciente)(?P<varios>s)?|(?:lo\s+que\s+)?(?:me\s+)?acab(?:o|a|e|amos)\s+de(?=\s+\w+r(?:me)?\b)|recien(?=\s+\w+ad[oa]s?\b))"
    rf"\b(?!\.\w)(?:\s+{_N}\b)?(?:\s+(?P<tras>{_QUE})\b)?")
_DESCARGA = re.compile(rf"\b(?:descarg|baj){_TERMINA}(?:me)?\b")
_MODIFICA = re.compile(rf"\b(?:(?:modific|cambi|edit|toc|actualiz){_TERMINA}|modifique|toque|actualice)\b")
_RELLENO = re.compile(rf"\b(?:(?:guard|cre|sac|tom|grab|lleg|agreg){_TERMINA}|saque|hice|hizo|hecho|puse|puso|meti|metio|hay|haya|tengo|yo|me|he|ha|han|"
                      r"fue|fueron|es|son|era|sea|cosas?|cual|cuales|abr(?:e|ir)(?:me)?l[oa]s?|(?:muestra|ensena)(?:me)?l[oa]s?)\b")
_PREGUNTA = re.compile(CORTESIA + r"(?:(?:que|cual|cuales)\s+(?:\w+\s+)?(?:es|fue|son|fueron|era)\s+)?(?:\w+\s+){0,2}")
_IMAGENES = _TIPOS[1][1]
_DE_QUE = ("PDF", "imágenes", "vídeos", "canciones", "documentos", "hojas de cálculo", "presentaciones", "comprimidos")
_PROYECTOS = (("Cargo.toml", "proyecto en Rust"), ("package.json", "proyecto en JavaScript"), ("go.mod", "proyecto en Go"),
              ("pyproject.toml", "proyecto en Python"), ("requirements.txt", "proyecto en Python"))
_MUCHAS = 1000
# Abrir esto podría ejecutarlo, y el nombre es solo un parecido: se enseña dónde está.
_EJECUTABLES = frozenset("desktop sh bash run appimage exe bat msi jar".split())


def _carpeta(escrito: str, home: Path) -> str:
    """«descargas», «~/documentos/facturas» o «/etc», como se llama de verdad; "" si no existe."""
    ruta, del_home = str(home), fold_search_text(str(home))
    completa = escrito.startswith(("/", "~"))
    if escrito.startswith("~"):
        escrito = escrito[1:]
    elif escrito == del_home or escrito.startswith(del_home + "/"):
        escrito = escrito[len(del_home):]
    elif completa:
        ruta = "/"
    partes = [parte for parte in escrito.split("/") if parte]
    for parte in partes:
        buscada = palabras_de(parte)
        try:
            with os.scandir(ruta) as entradas:
                iguales = [e.name for e in entradas if buscada and palabras_de(fold_search_text(e.name)) == buscada and e.is_dir()]
        except OSError:
            return ""
        if not iguales:
            return str(home) if escrito in ("personal", "home") else ""
        ruta = os.path.join(ruta, min(iguales, key=lambda nombre: (fold_search_text(nombre) != parte, nombre)))
    return ruta if partes or completa else ""


def _conocida(que: str, home: Path) -> tuple[str, str]:
    """(la carpeta que dice «en …», si se sabe cuál es, y lo demás)."""
    que = _EN_TODO.sub(" ", que)
    for en in _EN.finditer(que):
        dichas = que[en.end():].split()
        for cuantas in range(min(len(dichas), 6), 0, -1):
            if lugar := _carpeta(" ".join(dichas[:cuantas]).lstrip("\"'«").rstrip(".,;:?!\"'»"), home):
                return lugar, f"{que[:en.start()]} {' '.join(dichas[cuantas:])}"
    return "", que


def _lugar(que: str, home: Path) -> tuple[str, tuple[str, ...], str]:
    """(la carpeta que dice «en …», o palabras de su ruta si no se sabe cuál es, y lo demás)."""
    lugar, que = _conocida(que, home)
    if not lugar and (en := _EN_CARPETA.search(que)):
        return "", palabras_de(en[1]), que[:en.start()] + que[en.end():]
    return lugar, (), que


def _dicho(limpio: str) -> str:
    return " ".join(p for p in limpio.split() if p not in SOBRA).lstrip(" ,;:¿¡\"'«/").rstrip(" .,;:?!\"'»/")


def _lo_ultimo(frase: str, pedido: re.Match | None, modo: str, home: Path) -> Pedido | None:
    """«Lo último que se descargó», «el pdf más reciente de documentos»."""
    que = pedido["que"] if pedido else frase
    ultimo = _ULTIMO.search(que)
    if ultimo is None:
        return None
    cosa = ultimo["antes"] or ultimo["tras"] or ""
    cuando = MODIFICADO if _MODIFICA.search(que) else DESCARGADO if cosa.startswith("descarga") or _DESCARGA.search(que) else RECIENTE
    limpio = _ULTIMO.sub(" ", que)
    for patron in (_MODIFICA, _DESCARGA, _RELLENO):
        limpio = patron.sub(" ", limpio)
    # «El último de descargas» es en descargas; «la carpeta de Ana» se queda como está.
    lugar, limpio = _conocida(re.sub(r"(?<!carpeta )(?<!directorio )\bdel?\b", "en", limpio), home)
    descargas = _carpeta("descargas", home) or _carpeta("downloads", home)
    sabido = cuando != RECIENTE or bool(lugar or cosa or _ARCHIVO.search(limpio))
    limpio, extensiones = _ARCHIVO.sub(" ", limpio), frozenset()
    for patron, suyas in _TIPOS:
        if tipo := patron.search(limpio):
            if not lugar and tipo[0].startswith("captura") and (capturas := carpeta_capturas()).is_dir():
                lugar, sabido = str(capturas), True
            limpio, extensiones = patron.sub(" ", limpio), suyas
            break
    dentro: tuple[str, ...] = ()
    if not lugar and (en := (_EN_CARPETA if cuando == DESCARGADO else _EN).search(limpio)):
        desde = en.start(1) if en.re is _EN_CARPETA else en.end()
        dentro, limpio = palabras_de(limpio[desde:]), limpio[:en.start()]
    limpio = _CARPETA.sub(" ", limpio)
    if cuando == DESCARGADO and not dentro:
        lugar = lugar or descargas
    elif cuando == RECIENTE and lugar and lugar == descargas:
        cuando = DESCARGADO
    palabras = palabras_de(limpio)
    if pedido or modo:
        if not (sabido or palabras or extensiones or dentro):
            return Pedido((), "", False, copiar=modo)  # «abre lo último»: ¿de dónde?
    elif not (sabido or extensiones and not palabras and not dentro) or _PREGUNTA.match(que).end() < ultimo.start():
        return None  # «la última vez que…»
    abrir = bool(pedido and pedido["abre"]) or bool(re.search(r"\babr(?:e|ir)(?:me)?l[oa]s?\b", que))
    return Pedido(palabras, _dicho(" ".join((limpio, *dentro))), abrir, "d" if cosa and not cosa.startswith("descarga") else "", extensiones,
                  lugar=lugar, dentro=dentro, ultimo=cuando, varios=bool(ultimo["varios"]), copiar=modo)


def entender(frase: str, home: Path) -> Pedido | None:
    plano = fold_search_text(frase)
    if _NO_ES_AQUI.search(plano):
        return None
    modo, resto = para_copiar(plano)
    pedido = _PEDIDO.match(resto)
    if ultimo := _lo_ultimo(resto, pedido, modo, home):
        return ultimo
    if pedido is None and not modo:
        return None
    lugar, dentro, que = _lugar(pedido["que"] if pedido else re.sub(rf"^{CORTESIA}", "", resto), home)
    clase = "d" if _CARPETA.search(que) else "f" if _ARCHIVO.search(que) else ""
    limpio = _ARCHIVO.sub(" ", _CARPETA.sub(" ", que))
    extensiones: frozenset[str] = frozenset()
    if clase != "d":
        for patron, suyas in _TIPOS:
            # «abre música» es la carpeta; «abre la música de Ana» o «la música en descargas», un tipo.
            if patron.search(limpio) and (lugar or dentro or palabras_de(patron.sub(" ", limpio))):
                limpio, extensiones = patron.sub(" ", limpio), suyas
                break
    return Pedido(palabras_de(limpio), _dicho(limpio), bool(pedido and pedido["abre"]), clase, extensiones,
                  bool(re.search(r"(?:^|\s)\.\w", que)), lugar, dentro, copiar=modo)


def _sin_lo_de_dentro(hallados: list[Hallado]) -> list[Hallado]:
    """Sin lo que está dentro de una carpeta que ya sale y se llama justo así: «web/web» es parte de «web»."""
    fuera: list[Hallado] = []
    for hallado in hallados:
        if not any(otro.carpeta and otro.exacto and hallado.ruta.startswith(otro.ruta + "/") for otro in fuera):
            fuera.append(hallado)
    return fuera


def claro(hallados: list[Hallado], base: str = "") -> bool:
    """Que no hay que preguntar cuál: es el único que se llama justo así, o es una carpeta a la vista en ``base``."""
    if len(hallados) < 2:
        return bool(hallados)
    uno = hallados[0]
    iguales = [otro for otro in hallados[1:] if otro.capa == uno.capa]
    if not uno.exacto:
        return not iguales and not any(otro.exacto for otro in hallados)
    return uno.carpeta and os.path.dirname(uno.ruta) == base or not any(otro.exacto for otro in iguales)


def que_hay(ruta: str) -> str:
    """Lo que hay en una carpeta, en muy pocas palabras: «proyecto en Rust», «12 imágenes», «fotos, notas.txt y 3 más»."""
    try:
        with os.scandir(ruta) as entradas:
            todo = [(not e.is_dir(), e.name) for e in islice(entradas, _MUCHAS)]
    except OSError:
        return ""
    if not todo:
        return "vacía"
    nombres = [nombre for _archivo, nombre in sorted(todo) if nombre[0] != "." and nombre != "__pycache__"]
    if not nombres:
        return "solo cosas ocultas"
    for marca, que in _PROYECTOS:
        if marca in nombres:
            return que
    extensiones = [nombre.lower().rpartition(".")[2] for archivo, nombre in todo if archivo and nombre[0] != "."]
    cuantos, de_que = max(((sum(e in suyas for e in extensiones), que) for (_patron, suyas), que in zip(_TIPOS, _DE_QUE)), key=lambda par: par[0])
    if cuantos > 2 and cuantos >= 0.6 * len(nombres):
        return f"{cuantos} {de_que}"
    if len(nombres) < 3:
        return " y ".join(_corto(nombre, 18) for nombre in nombres)
    resto = "muchas más" if len(todo) == _MUCHAS else f"{len(nombres) - 2} más"
    return f"{_corto(nombres[0], 14)}, {_corto(nombres[1], 14)} y {resto}"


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


def _su_carpeta(hallado: Hallado) -> Hallado:
    return Hallado(os.path.dirname(hallado.ruta), True, True)


def _imagen(hallado: Hallado) -> str:
    return hallado.ruta if not hallado.carpeta and hallado.ruta.lower().rpartition(".")[2] in _IMAGENES else ""


def _entre_parentesis(hallado: Hallado) -> str:
    return f" ({que})" if hallado.carpeta and (que := que_hay(hallado.ruta)) else ""


class Archivos:
    def __init__(self, event_bus: EventBus, notifications: Any, applications: Any, *, home: Path | None = None,
                 buscador: Any = None) -> None:
        self._bus, self._avisos, self._apps = event_bus, notifications, applications
        self._home = home or Path.home()
        self._buscador = buscador or Buscador(xdg_cache_dir() / "indice-archivos.bin", self._home)
        self._ocupado = False
        self._ofrecido: tuple[int, dict[str, Callable[[], None]]] = (0, {})  # (aviso, botón → qué hace)
        self._visto: tuple[float, Hallado] | None = None  # lo último que se encontró: «cópiame la ruta»

    def start(self) -> None:
        self._buscador.start()
        self._bus.subscribe(NOTIFICATION_ACTION_INVOKED, self._elegido)

    def close(self) -> None:
        self._bus.unsubscribe(NOTIFICATION_ACTION_INVOKED, self._elegido)
        self._buscador.close()

    def preparar(self) -> None:
        """Se abrió la caja de preguntar."""
        self._buscador.preparar()

    def pedir(self, frase: str) -> tuple[bool, str | None]:
        """(si era para aquí, qué falta)."""
        if (la_de := _LA_DE.fullmatch(fold_search_text(frase))) and (app := self._app_para(la_de["cual"].split()[0])):
            self._bus.emit(APP_ACTIVATE_REQUESTED, app)
            return True, None
        if (hay := _QUE_HAY.fullmatch(fold_search_text(frase))) and (suya := _conocida(f"en {hay['donde']}", self._home))[0] and not suya[1].strip():
            carpeta = Hallado(suya[0], True, True)
            self._vio(carpeta)
            self._decir(f"En {carpeta.nombre}: {que_hay(carpeta.ruta) or 'no me dejan mirar'}.", {"0": ("Abrir", lambda: self._en_hilo(lambda: self._abrir(carpeta)))})
            return True, None
        pedido = entender(frase, self._home)
        if pedido is None:
            return False, None
        if not pedido.palabras and not pedido.extensiones and not pedido.ultimo:
            if not pedido.copiar or pedido.lugar or pedido.dentro:
                return True, "¿Cuál? Añade su nombre, o una parte"
            if self._visto is None or time.monotonic() - self._visto[0] > _ELEGIR_MS / 1000:
                return True, "¿De qué? Añade su nombre, o una parte"
            hallado = self._visto[1]
            if pedido.clase == "d" and not hallado.carpeta:
                hallado = _su_carpeta(hallado)
            self._en_hilo(lambda: self._copiar(hallado, pedido.copiar))
            return True, None
        if pedido.abrir and not pedido.copiar and not pedido.ultimo and not (pedido.lugar or pedido.dentro or pedido.clase) and not pedido.extensiones and (app := self._app(pedido.palabras)):
            self._bus.emit(APP_ACTIVATE_REQUESTED, app)
            return True, None
        if self._ocupado:
            return True, "Todavía estoy con lo anterior"
        self._en_hilo(lambda: self._buscar(pedido))
        return True, None

    def _app_para(self, cosa: str) -> str:
        if categoria := _CATEGORIA.get(cosa):
            return next((app.id for app in self._apps.snapshot.applications if categoria in app.categories), "")
        suya = Gio.AppInfo.get_default_for_type(_PARA[cosa], False)
        cual = suya.get_id().removesuffix(".desktop") if suya is not None and suya.get_id() else ""
        return next((app.id for app in self._apps.snapshot.applications if app.id.removesuffix(".desktop") == cual), "")

    def _app(self, palabras: tuple[str, ...]) -> str:
        for app in self._apps.snapshot.applications:
            if palabras in {palabras_de(fold_search_text(app.name)), palabras_de(app.id.lower().rpartition(".")[2])}:
                return app.id
        return ""

    def _app_parecida(self, pedido: Pedido) -> tuple[str, str] | None:
        """(id, nombre) de la que se llama casi así: «abre frefox»."""
        dicho = " ".join(pedido.palabras)
        if not pedido.abrir or len(dicho) < 4 or pedido.lugar or pedido.clase or pedido.extensiones or pedido.ultimo or pedido.copiar:
            return None
        cerca = min(((dedazos(" ".join(palabras_de(fold_search_text(app.name))), dicho), app.name, app.id)
                     for app in self._apps.snapshot.applications), default=(9, "", ""))
        return (cerca[2], cerca[1]) if cerca[0] <= (1 if len(dicho) < 7 else 2) else None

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
        self._visto = None
        hallados, cuantos = self._buscador.buscar(pedido)
        hallados = _sin_lo_de_dentro(hallados)
        app = self._app_parecida(pedido) if not cuantos else None
        if not cuantos and (hallados or app):
            botones = self._para_elegir(pedido, hallados)
            if app:
                botones = {_ES_APP: (app[1], lambda: self._bus.emit(APP_ACTIVATE_REQUESTED, app[0])), **botones}
            cual = app[1] if app else hallados[0].nombre
            # Con un solo botón no sería una pregunta, y no se podría contestar «sí» en la caja.
            self._decir(f"No encontré «{pedido.dicho}». ¿Querías decir {'«' + cual + '»' if len(botones) == 1 else 'alguno de estos'}?",
                        {**botones, **({_NADA: ("No", lambda: None)} if len(botones) == 1 else {})})
        elif not hallados:
            donde = self._dicha(pedido.lugar) if pedido.lugar else "tus carpetas" if pedido.ultimo else "todo el sistema"
            self._decir(f"No encontré nada{' de ese tipo' if pedido.extensiones else ''}"
                        f"{f' que se llame «{pedido.dicho}»' if pedido.dicho else ''} en {donde}.")
        elif not claro(hallados, pedido.lugar or str(self._home)):
            iguales = [h for h in hallados if h.exacto and h.capa == hallados[0].capa]
            if 1 < len(iguales) <= _CUANTOS:
                hallados, cuantos = iguales, len(iguales)
            cabeza = ("Los más recientes:" if pedido.ultimo else f"Encontré {cuantos}; estos son los más parecidos:" if cuantos > _CUANTOS
                      else f"Hay {len(iguales)} que se llaman así. ¿Cuál?" if hallados is iguales else "¿Cuál de estos?")
            self._decir(cabeza, self._para_elegir(pedido, hallados[:_CUANTOS]))
        elif pedido.abrir or pedido.copiar:
            self._hacer(pedido, hallados[0])
        else:
            uno = hallados[0]
            self._vio(uno)
            botones = {"0": ("Abrir", lambda: self._en_hilo(lambda: self._abrir(uno)))}
            if not uno.carpeta:
                botones[_VER_CARPETA] = self._ver_carpeta(uno)
            self._decir(f"Aquí está: {uno.nombre}, en {self._dicha(os.path.dirname(uno.ruta))}{_entre_parentesis(uno)}.", botones, _imagen(uno))

    def _para_elegir(self, pedido: Pedido, hallados: list[Hallado]) -> dict[str, tuple[str, Callable[[], None]]]:
        mismas = len(hallados) > 1 and all(h.carpeta for h in hallados) and len({h.nombre for h in hallados}) == 1
        sitios = [self._en_donde(h) for h in hallados]
        if len({(h.nombre, sitio) for h, sitio in zip(hallados, sitios)}) < len(hallados):
            sitios = [_corto(self._dicha(os.path.dirname(h.ruta)), 40) for h in hallados]
        return {str(n): (" · ".join(filter(None, ("" if mismas else _corto(h.nombre, 32), sitio, que_hay(h.ruta) if mismas else ""))),
                         lambda h=h: self._en_hilo(lambda: self._hacer(pedido, h)), _imagen(h))
                for n, (h, sitio) in enumerate(zip(hallados, sitios))}

    def _ver_carpeta(self, hallado: Hallado) -> tuple[str, Callable[[], None]]:
        return "Ver en su carpeta", lambda: self._en_hilo(lambda: self._abrir(_su_carpeta(hallado)))

    def _vio(self, hallado: Hallado) -> None:
        self._visto = (time.monotonic(), hallado)

    def _hacer(self, pedido: Pedido, hallado: Hallado) -> None:
        if pedido.abrir or not pedido.copiar:
            self._abrir(hallado)
        if pedido.copiar:
            self._copiar(hallado, pedido.copiar)

    def _copiar(self, hallado: Hallado, modo: str) -> None:
        self._vio(hallado)
        if not os.path.lexists(hallado.ruta):
            self._decir(f"«{hallado.nombre}» ya no existe.")
        elif not copiar(hallado.ruta, modo):
            self._decir("No pude usar el portapapeles.")
        elif modo == RUTA:
            self._decir(f"Copié la ruta: {hallado.ruta}{_entre_parentesis(hallado)}",
                        {_MEJOR: (f"Mejor {'la carpeta' if hallado.carpeta else 'el archivo'}", lambda: self._en_hilo(lambda: self._copiar(hallado, ARCHIVO)))}, _imagen(hallado))
        else:
            self._decir(f"Copié {hallado.nombre}, de {self._dicha(os.path.dirname(hallado.ruta))}{_entre_parentesis(hallado)}. Pégalo donde quieras.",
                        {_MEJOR: ("Mejor la ruta", lambda: self._en_hilo(lambda: self._copiar(hallado, RUTA)))}, _imagen(hallado))

    def _abrir(self, hallado: Hallado) -> None:
        self._vio(hallado)
        ruta = Path(hallado.ruta)
        extension = ruta.suffix[1:].lower()
        if not hallado.carpeta and (extension in _EJECUTABLES or not extension and os.access(ruta, os.X_OK)):
            self._decir(abrir(ruta.parent) or f"«{hallado.nombre}» es un programa: te abro su carpeta y decides tú.")
        elif error := abrir(ruta):
            self._decir(error)
        elif hallado.carpeta:
            self._decir(f"Abriendo {self._dicha(hallado.ruta)}.")
        else:
            self._decir(f"Abriendo {hallado.nombre}, de {self._dicha(os.path.dirname(hallado.ruta))}.", {_VER_CARPETA: self._ver_carpeta(hallado)})

    def _en_donde(self, hallado: Hallado) -> str:
        partes = os.path.dirname(self._dicha(hallado.ruta)).strip("/").split("/")
        # De una carpeta se dicen dos pasos: «Documentos/Trabajo» se reconoce mejor que «Trabajo».
        return _corto("/".join(partes[partes[0] == "~" and len(partes) > 1:][-2 if hallado.carpeta else -1:]) or "/", 30 if hallado.carpeta else 18)

    def _dicha(self, ruta: str) -> str:
        return "~" + ruta[len(str(self._home)):] if Path(ruta).is_relative_to(self._home) else ruta

    # ── el globo ──
    def _decir(self, texto: str, botones: dict[str, tuple] | None = None, imagen: str = "") -> None:
        """``botones``: clave → (etiqueta, qué hace y, si la hay, su imagen)."""
        botones = botones or {}

        def poner() -> bool:
            aviso = self._avisos.post_assistant(
                body=texto, image_path=imagen, expire_timeout_ms=_ELEGIR_MS if len(botones) > 1 else 9_000,
                actions=tuple((clave, etiqueta, *de_imagen) for clave, (etiqueta, _hace, *de_imagen) in botones.items()))
            if aviso is not None:
                if self._ofrecido[0]:
                    self._avisos.expire(self._ofrecido[0])  # a la de antes ya no se le puede contestar
                self._ofrecido = (aviso.id, {clave: hace for clave, (_e, hace, *_i) in botones.items()})
            return False
        GLib.idle_add(poner)

    def _elegido(self, payload: tuple[int, str]) -> None:
        numero, clave = payload
        aviso, opciones = self._ofrecido
        if numero == aviso and clave in opciones:
            opciones[clave]()
