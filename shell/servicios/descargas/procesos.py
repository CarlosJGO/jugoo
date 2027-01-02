"""Lectura de /proc compartida por las fuentes que miran procesos (pacman/apt, AUR, terminal).

Todo es del propio usuario o de lectura pública: sin root. Los procesos de
root (``sudo find``) se ven, pero sus descriptores no: su progreso queda como
desconocido.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

_TICKS = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100


@dataclass(frozen=True)
class Proc:
    pid: int
    ppid: int
    comm: str
    tty: int = 0
    # Segundos desde que arrancó (inf si no se sabe).
    edad: float = float("inf")
    # Segundos de procesador que lleva gastados.
    cpu: float = 0.0


def _uptime(proc: Path) -> float | None:
    try:
        return float((proc / "uptime").read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return None


_ULTIMA: dict[str, tuple[float, dict[int, "Proc"]]] = {}
_VIGENCIA = 0.5  # las fuentes del mismo sondeo comparten una lectura


def tabla(proc: Path = Path("/proc")) -> dict[int, Proc]:
    if proc != Path("/proc"):
        return _leer_tabla(proc)  # pruebas con un /proc falso: siempre fresco
    ahora = time.monotonic()
    guardada = _ULTIMA.get(str(proc))
    if guardada and ahora - guardada[0] < _VIGENCIA:
        return guardada[1]
    procesos = _leer_tabla(proc)
    _ULTIMA[str(proc)] = (ahora, procesos)
    return procesos


def _leer_tabla(proc: Path) -> dict[int, Proc]:
    # Se recorre entera cada 2 s: con os.* cuesta menos de la mitad que con pathlib.
    procesos: dict[int, Proc] = {}
    base = os.fspath(proc)
    try:
        nombres = os.listdir(base)
    except OSError:
        return procesos
    uptime = _uptime(proc)
    for nombre in nombres:
        if not nombre.isdigit():
            continue
        try:
            fd = os.open(f"{base}/{nombre}/stat", os.O_RDONLY | os.O_CLOEXEC)
            try:
                crudo = os.read(fd, 4096)  # una línea: cabe de sobra
            finally:
                os.close(fd)
        except OSError:
            continue
        # El kernel corta el nombre a 15 bytes y puede partir un carácter.
        cabeza, _, cola = crudo.decode(errors="replace").rpartition(")")
        campos = cola.split()
        try:
            ppid = int(campos[1])
        except (IndexError, ValueError):
            continue
        tty = int(campos[4]) if len(campos) > 4 and campos[4].lstrip("-").isdigit() else 0
        edad = float("inf")
        if uptime is not None and len(campos) > 19 and campos[19].isdigit():
            edad = max(0.0, uptime - int(campos[19]) / _TICKS)
        cpu = sum(int(c) for c in campos[11:13] if c.isdigit()) / _TICKS
        pid = int(nombre)
        procesos[pid] = Proc(pid, ppid, cabeza.partition("(")[2], tty, edad, cpu)
    return procesos


def hijos_de(procesos: dict[int, Proc]) -> dict[int, list[Proc]]:
    hijos: dict[int, list[Proc]] = {}
    for p in procesos.values():
        hijos.setdefault(p.ppid, []).append(p)
    return hijos


def descendientes(raiz: int, procesos: dict[int, Proc], hijos: dict[int, list[Proc]] | None = None) -> list[Proc]:
    hijos = hijos if hijos is not None else hijos_de(procesos)
    salida, pila = [], [raiz]
    while pila:
        for hijo in hijos.get(pila.pop(), ()):
            salida.append(hijo)
            pila.append(hijo.pid)
    return salida


def ancestros(pid: int, procesos: dict[int, Proc], niveles: int = 12) -> list[Proc]:
    salida = []
    actual = procesos.get(pid)
    while actual is not None and niveles > 0 and actual.ppid > 1:
        actual = procesos.get(actual.ppid)
        if actual is None:
            break
        salida.append(actual)
        niveles -= 1
    return salida


@dataclass
class Lector:
    """Lecturas sueltas de /proc/<pid>/…"""

    proc: Path = Path("/proc")

    def bytes(self, pid: int, que: str) -> bytes:
        try:
            return (self.proc / str(pid) / que).read_bytes()
        except OSError:
            return b""

    def argv(self, pid: int) -> list[str]:
        return [a.decode(errors="replace") for a in self.bytes(pid, "cmdline").split(b"\0") if a]

    def enlace(self, pid: int, que: str) -> str | None:
        try:
            return os.readlink(self.proc / str(pid) / que)
        except OSError:
            return None

    def cwd(self, pid: int) -> Path | None:
        destino = self.enlace(pid, "cwd")
        return Path(destino) if destino else None

    def entorno(self, pid: int, nombre: str) -> str | None:
        prefijo = nombre.encode() + b"="
        for var in self.bytes(pid, "environ").split(b"\0"):
            if var.startswith(prefijo):
                return var[len(prefijo):].decode(errors="replace")
        return None

    def descriptores(self, pid: int) -> list[tuple[str, int, int]]:
        """(destino, posición, flags) de cada descriptor abierto; [] si no se puede."""
        carpeta = self.proc / str(pid) / "fd"
        try:
            nombres = os.listdir(carpeta)
        except OSError:
            return []
        salida = []
        for nombre in nombres:
            try:
                destino = os.readlink(carpeta / nombre)
            except OSError:
                continue
            if not destino.startswith("/"):
                continue  # pipe:, socket:, anon_inode:
            pos = flags = 0
            try:
                for linea in (self.proc / str(pid) / "fdinfo" / nombre).read_text().splitlines():
                    clave, _, valor = linea.partition(":")
                    if clave == "pos":
                        pos = int(valor)
                    elif clave == "flags":
                        flags = int(valor.strip(), 8)
            except (OSError, ValueError):
                pass
            salida.append((destino, pos, flags))
        return salida
