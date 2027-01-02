"""El índice de todo el sistema: buscar al instante sin nada siempre encendido.

Es un archivo de la caché con cada carpeta, su fecha y los nombres que tiene.
Crear, borrar o renombrar algo cambia la fecha de su carpeta, así que ponerse al
día es mirar las fechas y releer solo las que cambiaron. Lo hace un proceso
aparte que arranca al abrir la caja de preguntar: mientras se escribe deja todo
listo, contesta una vez y se cierra, y con él se va la memoria.
"""
from __future__ import annotations

import fcntl
import gc
import heapq
import json
import marshal
import os
import re
import select
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from ..hilo.entender import dedazos
from .carpetas import _SIN_ENTRAR
from .texto import fold_search_text

_VERSION = 1
_CUANTOS = 20
_ESPERA_SEG = 60  # lo que aguarda la pregunta con la caja abierta
_RECIENTE_SEG = 20
_CALENTAR_SEG = 30
_GUARDAR_DESDE = 200  # con menos carpetas cambiadas no compensa reescribir ~25 MB: se releen la próxima vez
_DISCOS = frozenset("ext2 ext3 ext4 btrfs xfs f2fs bcachefs zfs jfs reiserfs vfat exfat ntfs ntfs3 fuseblk hfsplus".split())
_COPIAS = frozenset((".snapshots", "timeshift"))  # el sistema entero repetido
_RUIDO = frozenset((*_SIN_ENTRAR, "Trash"))
_A_MEDIAS = frozenset(("part", "crdownload", "download", "tmp"))  # descargas sin acabar
DESCARGADO, MODIFICADO, RECIENTE = "descargado", "modificado", "reciente"
SOBRA = frozenset("el la los las lo un una unos unas de del en mi mis tu que se llama llaman llamado llamada llamados llamadas "
                   "con nombre porfa por favor a al y donde este esta ese esa sobre para".split())

Carpetas = dict[str, tuple[int, str]]  # ruta → (fecha, nombres separados por \0; las carpetas acaban en /)


@dataclass(frozen=True)
class Pedido:
    palabras: tuple[str, ...]
    dicho: str
    abrir: bool
    clase: str = ""  # "d" carpeta, "f" archivo, "" lo que sea
    extensiones: frozenset[str] = frozenset()
    ocultos: bool = False
    lugar: str = ""  # la carpeta donde mirar
    dentro: tuple[str, ...] = ()  # «en la carpeta X» sin saber cuál es: palabras que lleva su ruta
    ultimo: str = ""  # DESCARGADO, MODIFICADO o RECIENTE: por fecha, no por parecido
    varios: bool = False  # «los últimos…»
    copiar: str = ""  # RUTA o ARCHIVO de copiar.py


@dataclass(frozen=True)
class Hallado:
    ruta: str
    carpeta: bool
    exacto: bool
    capa: int = 0  # 0 lo del usuario, 1 lo oculto, 2 el sistema, 3 cachés y dependencias

    @property
    def nombre(self) -> str:
        return os.path.basename(self.ruta)


def palabras_de(texto: str) -> tuple[str, ...]:
    """Las que importan, sin la ese del plural: «facturas» encuentra «factura»."""
    sueltas = re.findall(r"[^\W_]+", texto)
    return tuple(p[:-1] if len(p) > 4 and p.endswith("s") else p for p in sueltas if p not in SOBRA)


def _plano(texto: str) -> str:
    return texto.lower() if texto.isascii() else fold_search_text(texto)


# ── el índice ──
def _montajes(tabla: str) -> tuple[set[str], set[str]]:
    """(discos de verdad, lo que no se mira: red, /proc, /run…)."""
    discos, fuera = {"/"}, set()
    for linea in tabla.splitlines():
        _origen, punto, tipo = linea.split(" ")[:3]
        punto = re.sub(r"\\(\d{3})", lambda m: chr(int(m[1], 8)), punto)
        if punto == "/":
            continue
        bueno = tipo in _DISCOS and (not punto.startswith("/run/") or punto.startswith("/run/media/")) or punto == "/tmp"
        (discos if bueno else fuera).add(punto)
    return discos, fuera


def _fecha(ruta: str) -> int:
    datos = os.stat(ruta, follow_symlinks=False)
    return max(datos.st_mtime_ns, datos.st_ctime_ns)  # la primera se puede falsear (tar, rsync)


def _leer(ruta: str) -> tuple[int, str]:
    fecha, nombres = _fecha(ruta), []
    if time.time_ns() - fecha < 1_000_000_000:
        fecha = 0  # recién tocada: otro cambio podría llevar la misma fecha
    try:
        with os.scandir(ruta) as entradas:
            for entrada in entradas:
                if entrada.name not in _COPIAS:
                    nombres.append(entrada.name + "/" * (entrada.is_dir()))
    except PermissionError:
        pass
    return fecha, "\0".join(nombres)


def poner_al_dia(indice: Carpetas, discos: set[str], fuera: set[str]) -> int:
    """Cuántas carpetas cambiaron. Con el índice vacío las lee todas."""
    for punto in fuera & indice.keys():  # se montó algo donde había una carpeta
        for ruta in [r for r in indice if r == punto or r.startswith(punto + "/")]:
            del indice[ruta]
    cambios, pendientes = 0, [disco for disco in discos if disco not in indice]
    for ruta, (fecha, _nombres) in indice.items():
        try:
            if _fecha(ruta) != fecha:
                pendientes.append(ruta)
        except OSError:
            pendientes.append(ruta)
    while pendientes:
        ruta = pendientes.pop()
        cambios += 1
        try:
            indice[ruta] = leida = _leer(ruta)
        except OSError:
            indice.pop(ruta, None)
            continue
        for nombre in leida[1].split("\0"):
            if nombre.endswith("/"):
                hija = os.path.join(ruta, nombre[:-1])
                if hija not in indice and hija not in fuera and not os.path.islink(hija):
                    pendientes.append(hija)
    return cambios


def cargar(fichero: Path, montajes: tuple[set[str], set[str]]) -> Carpetas:
    """El índice al día, y guardado si cambió bastante. Si otro lo está haciendo, lo espera."""
    fichero.parent.mkdir(parents=True, exist_ok=True)
    with open(fichero.with_suffix(".lock"), "w", encoding="utf-8") as cerrojo:
        fcntl.flock(cerrojo, fcntl.LOCK_EX)
        try:
            version, indice = marshal.loads(fichero.read_bytes())
            if version != _VERSION:
                indice = {}
        except (OSError, ValueError, EOFError, TypeError):
            indice = {}  # no lo hay, o no sirve: se hace de nuevo
        vacio = not indice
        if poner_al_dia(indice, *montajes) >= _GUARDAR_DESDE or vacio:
            nuevo = fichero.with_suffix(".nuevo")
            with open(os.open(nuevo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as salida:
                salida.write(marshal.dumps((_VERSION, indice)))
            nuevo.replace(fichero)
    return indice


# ── buscar en él ──
def _capa(ruta: str, home: str) -> int:
    del_home = ruta == home or ruta.startswith(home + "/")
    relativa = ruta[len(home):] if del_home else ruta
    if not _RUIDO.isdisjoint(relativa.split("/")) or "/pkg/mod/" in relativa:
        return 3
    if not del_home and not ruta.startswith(("/run/media/", "/media/", "/mnt/")):
        return 2
    return int("/." in relativa)


def allanar(indice: Carpetas, home: str) -> list[tuple[str, str, str, str]]:
    """(ruta, su comparable, nombres, los suyos). El home no cuenta: con un usuario «luz», todo llevaría esa palabra."""
    return [(ruta, _plano(ruta[len(home):] if ruta.startswith(home + "/") or ruta == home else ruta), nombres, _plano(nombres))
            for ruta, (_fecha_, nombres) in indice.items() if nombres]


def _generadas(carpetas: list[tuple[str, str, str, str]]) -> tuple[str, ...]:
    """Las que llevan la marca estándar de lo que se hace solo: «target» de Rust, por ejemplo."""
    return tuple(ruta + "/" for ruta, _camino, nombres, _plano_ in carpetas if "CACHEDIR.TAG" in nombres)


def buscar(pedido: Pedido, carpetas: list[tuple[str, str, str, str]], home: str) -> tuple[list[Hallado], int]:
    """(los más parecidos, cuántos hay): con todas las palabras en la ruta y alguna en el nombre."""
    palabras, base = pedido.palabras, pedido.lugar.rstrip("/")
    completo = "." in pedido.dicho[1:]  # un nombre con su extensión es ese, esté donde esté
    notas, generadas = [], _generadas(carpetas)
    for ruta, camino, nombres, contenido in carpetas:
        if base:
            if ruta != base and not ruta.startswith(base + "/"):
                continue
            camino = _plano(ruta[len(base):])
        faltan = [p for p in palabras if p not in camino]
        if [p for p in faltan if p not in contenido] or [p for p in pedido.dentro if p not in camino]:
            continue
        if palabras and not faltan and not [p for p in palabras if p in contenido]:
            continue
        capa, hondo = -1, ruta.count("/")
        for nombre, plano in zip(nombres.split("\0"), contenido.split("\0")):
            if [p for p in faltan if p not in plano]:
                continue
            aciertos = len(palabras) if len(faltan) == len(palabras) else len([p for p in palabras if p in plano])
            if palabras and not aciertos:
                continue
            carpeta = nombre[-1] == "/"
            if pedido.clase and (pedido.clase == "d") != carpeta:
                continue
            if carpeta:
                plano = plano[:-1]
            raiz, _, extension = plano.rpartition(".")
            if pedido.extensiones and (carpeta or extension not in pedido.extensiones):
                continue
            if capa < 0:
                capa = 3 if f"{ruta}/".startswith(generadas) else _capa(ruta, home)
                oculta = "/." in camino
            clavado = plano == pedido.dicho
            # Mirar si es exacto es lo caro: solo si el nombre no es mucho más largo que lo dicho.
            exacto = len(plano) < 3 * len(pedido.dicho) + 16 and (
                palabras_de(plano) == palabras or not carpeta and palabras_de(raiz) == palabras)
            suya = capa or int(nombre[0] == ".")
            if suya == 1 and (pedido.ocultos or clavado and completo or exacto and carpeta):
                suya = 0
            notas.append((not (clavado and completo), suya, -aciertos, not clavado, not exacto,
                          not plano.startswith(palabras[:1]), not carpeta, oculta, hondo, ruta, nombre))
    # shortcut: la fecha desempata solo entre los 2000 primeros, que mirarla en todos es lento
    vivos = []
    for *nota, ruta, nombre in heapq.nsmallest(2000, notas):
        entera = os.path.join(ruta, nombre.rstrip("/"))
        try:
            vivos.append((nota, -os.lstat(entera).st_mtime, Hallado(entera, not nota[6], not nota[4], nota[1])))
        except OSError:
            continue  # ya no existe
    vivos.sort(key=lambda vivo: vivo[:2])
    if not vivos:
        return _parecidos(pedido, carpetas, home), 0
    return [hallado for *_nota, hallado in vivos[:_CUANTOS]], len(notas)


def ultimos(pedido: Pedido, carpetas: list[tuple[str, str, str, str]], home: str) -> tuple[list[Hallado], int]:
    """Lo más reciente primero, sin contar lo oculto ni lo que cambia solo (cachés, dependencias)."""
    palabras, bases = pedido.palabras, [pedido.lugar.rstrip("/")] if pedido.lugar else []
    if pedido.dentro:
        hay, _n = buscar(Pedido(pedido.dentro, " ".join(pedido.dentro), False, "d"), carpetas, home)
        bases = [h.ruta for h in hay if h.exacto and h.capa == hay[0].capa]
        if not bases:
            palabras += pedido.dentro  # no era una carpeta: «el último pdf de la factura»
    bases, fechas, generadas = bases or [home], [], _generadas(carpetas)
    for ruta, _camino, nombres, contenido in carpetas:
        base = next((b for b in bases if ruta == b or ruta.startswith(b + "/")), None)
        if base is None or f"{ruta}/".startswith(generadas):
            continue
        relativa = ruta[len(base):].strip("/")
        # Lo descargado queda en la propia carpeta; más adentro hay proyectos y cosas descomprimidas.
        if pedido.ultimo == DESCARGADO and relativa or "/." in f"/{relativa}" or not _RUIDO.isdisjoint(relativa.split("/")):
            continue
        camino = _plano(relativa)
        for nombre, plano in zip(nombres.split("\0"), contenido.split("\0")):
            carpeta = nombre[-1] == "/"
            if nombre[0] == "." or carpeta != (pedido.clase == "d") or [p for p in palabras if p not in plano and p not in camino]:
                continue
            extension = plano.rpartition(".")[2]
            if not carpeta and (extension in _A_MEDIAS or pedido.extensiones and extension not in pedido.extensiones):
                continue
            entera = os.path.join(ruta, nombre.rstrip("/"))
            try:
                datos = os.lstat(entera)
            except OSError:
                continue
            # Al descargar o mover algo su fecha puede ser vieja; la del cambio en el disco, no.
            fechas.append((datos.st_mtime if pedido.ultimo == MODIFICADO else datos.st_ctime, entera, carpeta))
    return [Hallado(ruta, carpeta, False) for _fecha_, ruta, carpeta in heapq.nlargest(_CUANTOS if pedido.varios else 1, fechas)], len(fechas)


def _parecidos(pedido: Pedido, carpetas: list[tuple[str, str, str, str]], home: str) -> list[Hallado]:
    """Lo del usuario que se llama casi igual: «descragas» → Descargas. Se ofrece, no se abre."""
    dicho = " ".join(pedido.palabras)
    if len(dicho) < 4:
        return []
    caben, base, notas = 1 if len(dicho) < 7 else 2, pedido.lugar.rstrip("/"), []
    for ruta, _camino, nombres, contenido in carpetas:
        if base and ruta != base and not ruta.startswith(base + "/") or not base and _capa(ruta, home):
            continue
        for nombre, plano in zip(nombres.split("\0"), contenido.split("\0")):
            carpeta = plano[-1:] == "/"
            if nombre[0] == "." or pedido.clase and (pedido.clase == "d") != carpeta:
                continue
            raiz, punto, extension = plano.rstrip("/").rpartition(".")
            raiz = raiz if punto and not carpeta else plano.rstrip("/")
            if pedido.extensiones and (carpeta or extension not in pedido.extensiones):
                continue
            # Lo barato primero: casi igual de largo y con casi las mismas letras.
            for entero in {raiz, plano.rstrip("/")}:
                if abs(len(entero) - len(dicho)) <= caben + 1 and len(set(entero) ^ set(dicho)) <= 2 * caben + 1:
                    lejos = dedazos(" ".join(palabras_de(entero)), dicho)
                    if lejos <= caben:
                        notas.append((lejos, not carpeta, ruta.count("/"), os.path.join(ruta, nombre.rstrip("/")), carpeta))
    return [Hallado(ruta, carpeta, False) for *_nota, ruta, carpeta in heapq.nsmallest(3, notas) if os.path.lexists(ruta)]


# ── el proceso, y quien le pregunta ──
class Buscador:
    def __init__(self, fichero: Path, home: Path) -> None:
        self._orden = [sys.executable, "-m", __name__, str(fichero), str(home)]
        self._proceso: subprocess.Popen | None = None
        self._desde = 0.0
        self._calentar = threading.Timer(_CALENTAR_SEG, self._poner_al_dia)
        self._calentar.daemon = True

    def start(self) -> None:
        """Al rato de encender lo deja al día, para que la primera búsqueda no espere al disco."""
        self._calentar.start()

    def close(self) -> None:
        self._calentar.cancel()
        self._soltar()

    def _lanzar(self, *antes: str, **opciones) -> subprocess.Popen:
        return subprocess.Popen([*antes, *self._orden], cwd=Path(__file__).parents[3], stdout=subprocess.PIPE, **opciones)

    def _poner_al_dia(self) -> None:
        try:
            self._lanzar("nice", "-n", "19", stdin=subprocess.DEVNULL).communicate()
        except OSError as error:
            print(f"shell: indice: {error!r}", flush=True)

    def _soltar(self) -> None:
        proceso, self._proceso = self._proceso, None
        if proceso is not None:
            proceso.kill()
            proceso.communicate()

    def preparar(self) -> None:
        """Se abrió la caja: que se vaya poniendo al día mientras se escribe."""
        if self._proceso is not None and self._proceso.poll() is None and time.monotonic() - self._desde < _RECIENTE_SEG:
            return
        self._soltar()
        self._proceso, self._desde = self._lanzar(stdin=subprocess.PIPE), time.monotonic()

    def buscar(self, pedido: Pedido) -> tuple[list[Hallado], int]:
        pregunta = json.dumps(vars(pedido) | {"extensiones": list(pedido.extensiones)}).encode() + b"\n"
        preparado, self._proceso = self._proceso, None
        if preparado is not None:
            salida = preparado.communicate(pregunta)[0]
            if salida and (respuesta := _entendida(salida))[1]:
                return respuesta
        # No había, se cansó de esperar, o no lo encontró y puede ser de hace un momento.
        proceso = self._lanzar(stdin=subprocess.PIPE)
        salida = proceso.communicate(pregunta)[0]
        if proceso.returncode or not salida:
            raise RuntimeError(f"el índice acabó con {proceso.returncode}")
        return _entendida(salida)


def _entendida(salida: bytes) -> tuple[list[Hallado], int]:
    hallados, cuantos = json.loads(salida)
    return [Hallado(*hallado) for hallado in hallados], cuantos


def main(fichero: str, home: str) -> None:
    gc.disable()  # vive un momento, y repasar un millón de nombres sale caro
    montajes = _montajes(Path("/proc/self/mounts").read_text(encoding="utf-8", errors="surrogateescape"))
    indice = cargar(Path(fichero), montajes)
    carpetas = allanar(indice, home)
    if not select.select([sys.stdin], [], [], _ESPERA_SEG)[0] or not (linea := sys.stdin.readline()):
        return
    datos = json.loads(linea)
    pedido = Pedido(**datos | {"palabras": tuple(datos["palabras"]), "dentro": tuple(datos["dentro"]),
                               "extensiones": frozenset(datos["extensiones"])})
    if pedido.ultimo:
        # Lo que llegó mientras se escribía es justo lo que se pide.
        base = (pedido.lugar or home).rstrip("/")
        parte = {ruta: datos for ruta, datos in indice.items() if ruta == base or ruta.startswith(base + "/")}
        poner_al_dia(parte, set(), montajes[1])
        hallados, cuantos = ultimos(pedido, allanar(indice | parte, home), home)
    else:
        hallados, cuantos = buscar(pedido, carpetas, home)
    print(json.dumps([[(h.ruta, h.carpeta, h.exacto, h.capa) for h in hallados], cuantos]), flush=True)
    os._exit(0)  # sin desmontar el índice pieza a pieza


if __name__ == "__main__":
    main(*sys.argv[1:])
