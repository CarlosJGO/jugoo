"""Paquetes del AUR con yay/paru: descarga de fuentes y compilación.

Lo que yay/paru instala de los repositorios pasa por ``pacman`` y lo sigue la
fuente de pacman. Lo del AUR no: ``makepkg`` baja las fuentes (git, curl…) y
compila, todo como el usuario. Aquí se mira el árbol de procesos de cada
yay/paru:

* ``makepkg`` con un descargador debajo (git, curl…) o con ``--verifysource``
  → «fuentes»: cuántas de las fuentes del ``.SRCINFO`` ya están en la carpeta
  (las que se están bajando ahora no cuentan).
* ``makepkg`` sin descargador → «compilando» (sin progreso conocido).
* Un descargador sin makepkg (clonando el PKGBUILD) → «preparando».
* Un ``pacman`` debajo → nada: lo cuenta la fuente de pacman.

yay esperando una respuesta (¿instalar?, ¿ver diffs?) no tiene hijos, así que
no aparece en el círculo.
"""

from __future__ import annotations

import platform
import re
from dataclasses import dataclass, field
from pathlib import Path

from .compilacion import compilacion
from .modelo import Proceso
from .procesos import Lector, Proc, descendientes, tabla

FRONTENDS = {"yay", "paru"}
_DESCARGADORES = {"git", "git-remote-http", "git-remote-https", "curl", "wget", "aria2c",
                  "rsync", "hg", "svn", "bzr", "fossil", "scp"}
# Llamadas cortas de yay a makepkg que no son trabajo visible.
_MAKEPKG_RAPIDO = {"--packagelist", "--printsrcinfo", "--geninteg", "-g"}
_FUENTE = re.compile(r"^\s*source(?:_([A-Za-z0-9_]+))?\s*=\s*(.+?)\s*$")
_VCS = ("git", "hg", "svn", "bzr", "fossil")


def arbol(proc: Path = Path("/proc")) -> dict[int, Proc]:
    return tabla(proc)


def _descendientes(raiz: int, procesos: dict[int, Proc]) -> list[Proc]:
    return descendientes(raiz, procesos)


def nombre_fuente(entrada: str) -> tuple[str, bool] | None:
    """(nombre en la carpeta, es VCS) de una línea ``source``; None si es local."""
    nombre, sep, url = entrada.partition("::")
    if not sep:
        nombre, url = "", entrada
    if "://" not in url:
        return None  # archivo que viene con el PKGBUILD
    protocolo = url.split("://", 1)[0]
    vcs = protocolo.split("+", 1)[0] in _VCS
    if not nombre:
        limpio = url.split("#", 1)[0].split("?", 1)[0].rstrip("/")
        nombre = limpio.rsplit("/", 1)[-1]
        if vcs and nombre.endswith(".git"):
            nombre = nombre[:-4]
    return nombre, vcs


def fuentes_srcinfo(srcinfo: Path, arch: str | None = None) -> list[tuple[str, bool]]:
    arch = arch or platform.machine()
    try:
        lineas = srcinfo.read_text(errors="replace").splitlines()
    except OSError:
        return []
    fuentes = []
    for linea in lineas:
        encontrado = _FUENTE.match(linea)
        if not encontrado or encontrado.group(1) not in (None, arch):
            continue
        fuente = nombre_fuente(encontrado.group(2))
        if fuente and fuente not in fuentes:
            fuentes.append(fuente)
    return fuentes


@dataclass
class Aur:
    proc: Path = Path("/proc")
    arch: str | None = None
    _cache: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._lector = Lector(self.proc)

    def _argv(self, pid: int) -> list[str]:
        return self._lector.argv(pid)

    def _cwd(self, pid: int) -> Path | None:
        return self._lector.cwd(pid)

    def _srcdest(self, pid: int, carpeta: Path) -> Path:
        valor = self._lector.entorno(pid, "SRCDEST")
        return Path(valor) if valor else carpeta

    def _progreso_fuentes(self, carpeta: Path, destino: Path, ocupados: list[str]) -> float | None:
        fuentes = fuentes_srcinfo(carpeta / ".SRCINFO", self.arch)
        if not fuentes:
            return None
        hechas = 0
        for nombre, vcs in fuentes:
            ruta = destino / nombre
            if not ruta.exists():
                continue
            if vcs:
                # La carpeta existe desde que empieza el clon: solo cuenta si
                # ningún descargador está trabajando en ella.
                r = str(ruta)
                if any(t == r or t.startswith(r + "/") for t in ocupados):
                    continue
            elif (destino / f"{nombre}.part").exists():
                continue
            hechas += 1
        return hechas / len(fuentes)

    def sondear(self) -> list[Proceso]:
        procesos = arbol(self.proc)
        frontends = [p for p in procesos.values() if p.comm in FRONTENDS]
        salida: list[Proceso] = []
        for fe in frontends:
            # Un yay lanzado por otro yay (no pasa, pero por si acaso) no se repite.
            if procesos.get(fe.ppid) and procesos[fe.ppid].comm in FRONTENDS:
                continue
            debajo = _descendientes(fe.pid, procesos)
            if any(p.comm == "pacman" for p in debajo):
                continue  # repositorios o pacman -U: lo cuenta la fuente de pacman
            makepkgs = [p for p in debajo if p.comm == "makepkg"
                        or (p.comm == "bash" and any(a.endswith("/makepkg") for a in self._argv(p.pid)[:2]))]
            # El makepkg de más arriba (los demás son subshells suyos).
            pids = {p.pid for p in makepkgs}
            makepkgs = [p for p in makepkgs if p.ppid not in pids]
            base = f"aur:{fe.pid}"
            if not makepkgs:
                if any(p.comm in _DESCARGADORES for p in debajo):
                    salida.append(Proceso(f"{base}:preparar", f"{fe.comm}: preparando", None))
                continue
            for mk in makepkgs:
                argv = self._argv(mk.pid)
                if any(a in _MAKEPKG_RAPIDO for a in argv):
                    continue
                carpeta = self._cwd(mk.pid)
                if carpeta is None:
                    continue
                # Al compilar makepkg entra en src/…: la carpeta del paquete es
                # la que tiene el PKGBUILD.
                carpeta = next((d for d in (carpeta, *carpeta.parents)
                                if (d / "PKGBUILD").is_file()), carpeta)
                paquete = carpeta.name
                bajo_mk = _descendientes(mk.pid, procesos)
                descargando = [p for p in bajo_mk if p.comm in _DESCARGADORES]
                if descargando or "--verifysource" in argv or "--nobuild" in argv:
                    ocupados = []
                    for p in descargando:
                        ocupados.extend(a.rstrip("/") for a in self._argv(p.pid))
                        cwd = self._cwd(p.pid)
                        if cwd is not None:
                            ocupados.append(str(cwd))
                    progreso = self._progreso_fuentes(carpeta, self._srcdest(mk.pid, carpeta), ocupados)
                    salida.append(Proceso(f"{base}:{paquete}:fuentes",
                                          f"{fe.comm} · {paquete}: descargando fuentes", progreso))
                else:
                    hecho = compilacion(bajo_mk, self._lector, self._cache)
                    herramienta = f" ({hecho[0]})" if hecho else ""
                    salida.append(Proceso(f"{base}:{paquete}:compilar",
                                          f"{fe.comm} · {paquete}: compilando{herramienta}",
                                          hecho[1] if hecho else None))
        return salida
