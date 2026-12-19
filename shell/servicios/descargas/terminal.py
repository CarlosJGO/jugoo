"""Trabajos largos lanzados desde una terminal: búsquedas, archivos, compilaciones.

Solo procesos con terminal (``tty``) y que llevan al menos ``EDAD_MINIMA``
segundos: así ni los ``grep`` de una tubería ni lo que lanzan IDEs y demonios
(rust-analyzer, cargo check…) asoman en el círculo.

* Búsquedas y recorridos (find, grep -r, rg, fd, du, cp -r, rsync -r…): el
  progreso se estima por dónde va el recorrido. Se miran los directorios y
  archivos que tiene abiertos (/proc/<pid>/fd) y se sitúan en el orden en que
  ``readdir`` da las carpetas, que es el que siguen find/grep/du: si va por la
  carpeta 7 de 20 de la raíz, y dentro por la 3 de 10, va por (6 + 2/10)/20.
* Archivos grandes (cp, dd, tar, xz, sha256sum…): posición de lectura del
  archivo grande que tiene abierto frente a su tamaño (como la herramienta
  ``progress``).
* ninja/cargo/make sueltos: como en el AUR (``compilacion``).
* git clone/fetch/pull, wget/curl a archivo: sin progreso (late).

Lo que corre dentro de makepkg/yay/paru/pacman/apt ya lo cuentan sus fuentes.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from .compilacion import HERRAMIENTAS as COMPILADORES, compilacion
from .modelo import Proceso
from .procesos import Lector, Proc, ancestros, descendientes, hijos_de, tabla

EDAD_MINIMA = 2.0
ARCHIVO_MINIMO = 8 * 1024 * 1024
_PROFUNDIDAD = 5

_BUSCADORES = {"find", "rg", "fd", "fdfind", "du", "ag", "ugrep"}
_GREP = {"grep", "egrep", "fgrep"}
_RECORRIDOS_CON_R = {"cp", "mv", "rsync", "chmod", "chown", "scp"}
_LECTORES = {"cp", "mv", "dd", "tar", "bsdtar", "gzip", "gunzip", "zcat", "pigz", "xz", "unxz", "xzcat",
             "zstd", "unzstd", "zstdcat", "bzip2", "bunzip2", "lz4", "7z", "7za", "7zz", "unzip", "zip",
             "rsync", "sha1sum", "sha224sum", "sha256sum", "sha384sum", "sha512sum", "md5sum", "b2sum",
             "cksum", "pv", "ffmpeg", "split", "grep", "egrep", "fgrep", "wc", "sort", "gpg", "openssl",
             "mksquashfs", "unsquashfs", "cmp", "scp"}
_RED = {"git", "wget", "curl", "aria2c"}
_GIT_RED = {"clone", "fetch", "pull", "push", "lfs"}
# Lo que ya miran otras fuentes.
_DUEÑOS = {"makepkg", "yay", "paru", "pacman", "apt", "apt-get", "dpkg", "pamac", "aidycos-update"}
_VERBOS = {"find": "buscando", "rg": "buscando", "fd": "buscando", "fdfind": "buscando", "ag": "buscando",
           "ugrep": "buscando", "grep": "buscando", "egrep": "buscando", "fgrep": "buscando",
           "du": "midiendo", "cp": "copiando", "mv": "moviendo", "rsync": "copiando", "scp": "copiando",
           "chmod": "permisos", "chown": "permisos"}


def _opciones(argv: list[str]) -> tuple[set[str], list[str]]:
    """(banderas, argumentos sueltos) de una orden estilo GNU."""
    banderas, sueltos, solo = set(), [], False
    for a in argv[1:]:
        if solo or a == "-" or not a.startswith("-"):
            sueltos.append(a)
        elif a == "--":
            solo = True
        elif a.startswith("--"):
            banderas.add(a.split("=", 1)[0])
        else:
            banderas.update("-" + letra for letra in a[1:])
    return banderas, sueltos


def raices_busqueda(comm: str, argv: list[str], cwd: Path) -> list[Path] | None:
    """Carpetas que recorre la orden, o None si no es un recorrido."""
    comm = "grep" if comm in _GREP else comm

    def existentes(rutas: list[str]) -> list[Path]:
        salida = []
        for r in rutas:
            ruta = (cwd / r) if not r.startswith("/") else Path(r)
            if ruta.exists():
                salida.append(Path(os.path.normpath(ruta)))
        return salida

    if comm == "find":
        rutas, i = [], 1
        while i < len(argv) and argv[i] in {"-H", "-L", "-P"} | {f"-O{n}" for n in range(4)}:
            i += 1
        if i < len(argv) and argv[i] == "-D":
            i += 2
        while i < len(argv) and not argv[i].startswith(("-", "(", "!", ")")):
            rutas.append(argv[i])
            i += 1
        return existentes(rutas) or ([cwd] if not rutas else [])
    banderas, sueltos = _opciones(argv)
    if comm in {"grep", "rg", "ag", "ugrep"}:
        if comm == "grep" and not banderas & {"-r", "-R", "--recursive", "--dereference-recursive"}:
            return None
        con_patron = not banderas & {"-e", "-f", "--regexp", "--file"}
        rutas = sueltos[1:] if con_patron else sueltos
        return existentes(rutas) or ([cwd] if not rutas else [])
    if comm in {"fd", "fdfind"}:
        return existentes(sueltos[1:]) or [cwd]
    if comm == "du":
        return existentes(sueltos) or [cwd]
    if comm in _RECORRIDOS_CON_R:
        if not banderas & {"-r", "-R", "-a", "--recursive", "--archive"} and comm != "mv":
            return None
        origen = sueltos[:-1] if comm in {"cp", "mv", "rsync", "scp"} else sueltos[1:]
        carpetas = [r for r in existentes(origen) if r.is_dir()]
        return carpetas or None
    return None


@dataclass
class _Recorrido:
    """Carpetas leídas (en orden de readdir) de un recorrido en marcha."""

    carpetas: dict[str, list[str]] = field(default_factory=dict)

    def subcarpetas(self, ruta: str) -> list[str]:
        if ruta not in self.carpetas:
            nombres = []
            try:
                with os.scandir(ruta) as it:
                    for e in it:
                        try:
                            if e.is_dir(follow_symlinks=False):
                                nombres.append(e.name)
                        except OSError:
                            continue
            except OSError:
                pass
            if len(self.carpetas) > 4000:
                self.carpetas.clear()
            self.carpetas[ruta] = nombres
        return self.carpetas[ruta]

    def fraccion(self, raiz: Path, ruta: str) -> float:
        partes = Path(os.path.relpath(ruta, raiz)).parts
        actual, fraccion, peso = str(raiz), 0.0, 1.0
        for nombre in partes[:_PROFUNDIDAD]:
            hermanas = self.subcarpetas(actual)
            if nombre not in hermanas:
                break  # un archivo, o algo que ya no está
            fraccion += peso * hermanas.index(nombre) / len(hermanas)
            peso /= len(hermanas)
            actual = os.path.join(actual, nombre)
        return min(0.999, fraccion)


def _dentro(ruta: str, raiz: Path) -> bool:
    r = str(raiz)
    return ruta == r or ruta.startswith(r.rstrip("/") + "/")


@dataclass
class Terminal:
    proc: Path = Path("/proc")
    edad_minima: float = EDAD_MINIMA
    _recorridos: dict[int, tuple[list[Path], _Recorrido]] = field(default_factory=dict)
    _cache: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._lector = Lector(self.proc)

    # ------------------------------------------------------------ piezas

    def _progreso_recorrido(self, p: Proc, raices: list[Path], recorrido: _Recorrido) -> float | None:
        rutas = [d for d, _, _ in self._lector.descriptores(p.pid)]
        cwd = self._lector.enlace(p.pid, "cwd")
        if cwd is None and not rutas:
            return None  # de otro usuario (sudo): no se ve
        if cwd:
            rutas.append(cwd)
        mejores: list[float] = []
        for i, raiz in enumerate(raices):
            dentro = [r for r in rutas if _dentro(r, raiz)]
            # Sin las que son antepasadas de otras (find tiene abiertas todas
            # las carpetas del camino): basta la más honda de cada rama.
            hojas = [r for r in dentro if not any(o != r and o.startswith(r.rstrip("/") + "/") for o in dentro)]
            if hojas:
                # Varios hilos (rg, fd): el más atrasado.
                mejores.append((i + min(recorrido.fraccion(raiz, r) for r in hojas)) / len(raices))
        return max(mejores) if mejores else (0.0 if raices else None)

    def _archivo_grande(self, pid: int) -> tuple[str, float] | None:
        elegido = None
        for destino, pos, flags in self._lector.descriptores(pid):
            if flags & 3 != 0 or destino.startswith(("/dev/", "/proc/", "/sys/")) or destino.endswith(" (deleted)"):
                continue  # solo lo que se lee
            try:
                tam = os.stat(destino).st_size
            except OSError:
                continue
            if tam >= ARCHIVO_MINIMO and (elegido is None or tam > elegido[1]):
                elegido = (destino, tam, pos)
        if elegido is None:
            return None
        return os.path.basename(elegido[0]), min(0.999, elegido[2] / elegido[1])

    # ------------------------------------------------------------ sondeo

    def sondear(self) -> list[Proceso]:
        procesos = tabla(self.proc)
        hijos = hijos_de(procesos)
        salida: list[Proceso] = []
        vistos: set[int] = set()
        cubiertos: set[int] = set()  # hijos de una compilación ya contada
        candidatos = sorted((p for p in procesos.values() if p.tty and p.edad >= self.edad_minima),
                            key=lambda p: -p.edad)
        for p in candidatos:
            comm = p.comm
            if p.pid in cubiertos or not (comm in _BUSCADORES or comm in _GREP or comm in _LECTORES
                                          or comm in _RECORRIDOS_CON_R or comm in COMPILADORES or comm in _RED):
                continue
            arriba = ancestros(p.pid, procesos)
            if any(a.comm in _DUEÑOS for a in arriba):
                continue
            # Un xz debajo de tar, un cc debajo de make…: cuenta el de arriba.
            if any(a.comm == comm or (a.comm in COMPILADORES and comm in COMPILADORES) for a in arriba):
                continue
            argv = self._lector.argv(p.pid)
            base = f"terminal:{p.pid}"
            if comm in COMPILADORES:
                debajo = descendientes(p.pid, procesos, hijos)
                cubiertos.update(d.pid for d in debajo)
                hecho = compilacion([p, *debajo], self._lector, self._cache)
                if hecho:
                    salida.append(Proceso(f"{base}:compilar", f"compilando ({hecho[0]})", hecho[1]))
                    vistos.add(p.pid)
                continue
            if comm in _RED:
                if comm == "git" and not (set(argv[1:3]) & _GIT_RED):
                    continue
                if comm == "curl" and not {"-o", "-O", "--output", "--remote-name"} & set(argv):
                    continue
                accion = argv[1] if comm == "git" and len(argv) > 1 else "descargando"
                salida.append(Proceso(f"{base}:red", f"{comm}: {accion}", None))
                vistos.add(p.pid)
                continue
            cwd = self._lector.cwd(p.pid)
            recorrido = self._recorridos.get(p.pid)
            if recorrido is None and cwd is not None:
                raices = raices_busqueda(comm, argv, cwd)
                if raices is not None:
                    recorrido = (raices, _Recorrido())
                    self._recorridos[p.pid] = recorrido
            verbo = _VERBOS.get("grep" if comm in _GREP else comm, "trabajando")
            if recorrido is not None:
                raices, estado = recorrido
                donde = (raices[0].name or str(raices[0])) if raices else ""
                if raices and raices[0] == Path.home():
                    donde = "~"
                salida.append(Proceso(f"{base}:recorrido", f"{comm}: {verbo} en {donde}",
                                      self._progreso_recorrido(p, raices, estado)))
                vistos.add(p.pid)
                continue
            if cwd is None and raices_busqueda(comm, argv, Path("/")) is not None:
                # De root (sudo find…): se ve que existe, no por dónde va.
                salida.append(Proceso(f"{base}:recorrido", f"{comm}: {verbo}", None))
                vistos.add(p.pid)
                continue
            if comm in _LECTORES:
                archivo = self._archivo_grande(p.pid)
                if archivo:
                    salida.append(Proceso(f"{base}:archivo", f"{comm}: {archivo[0]}", archivo[1]))
                    vistos.add(p.pid)
        for pid in list(self._recorridos):
            if pid not in vistos:
                del self._recorridos[pid]
        return salida
