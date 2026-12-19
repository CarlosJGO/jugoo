"""Progreso de una compilación a partir de lo que deja en disco.

* ninja (cmake, meson): total = ``ninja -t commands`` (órdenes del objetivo
  por defecto); hecho = órdenes distintas (hash) de ``.ninja_log`` cuya salida
  es posterior al arranque de este ninja. Es lo mismo que el [N/M] que pinta en
  la terminal, pero leído desde fuera.
* cargo: aproximado. Total = paquetes de ``Cargo.lock``; hecho = carpetas de
  ``target/<perfil>/.fingerprint`` tocadas desde que arrancó.
* make y el resto: sin progreso (None).
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from .procesos import Lector, Proc

HERRAMIENTAS = {"ninja", "samu", "cargo", "make", "gmake"}
_TOPE = 0.99  # el último paso lo marca el proceso al terminar


def _ninja_total(carpeta: Path, cache: dict) -> int:
    clave = ("ninja", str(carpeta))
    if clave not in cache:
        try:
            salida = subprocess.run(["ninja", "-C", str(carpeta), "-t", "commands"], capture_output=True,
                                    text=True, timeout=10, stdin=subprocess.DEVNULL).stdout
        except (OSError, subprocess.SubprocessError):
            salida = ""
        cache[clave] = len(set(salida.splitlines()))
    return cache[clave]


def progreso_ninja(carpeta: Path, desde: float, cache: dict) -> float | None:
    total = _ninja_total(carpeta, cache)
    if not total:
        return None
    try:
        lineas = (carpeta / ".ninja_log").read_text(errors="replace").splitlines()
    except OSError:
        return None
    hechos = set()
    for linea in lineas:
        if linea.startswith("#"):
            continue
        campos = linea.split("\t")
        if len(campos) < 5 or not campos[2].isdigit():
            continue
        mtime = int(campos[2])
        # Según la versión: ns, µs o s desde 1970.
        segundos = mtime / 1e9 if mtime > 1e17 else mtime / 1e6 if mtime > 1e14 else mtime
        if segundos >= desde - 1:
            hechos.add(campos[4])
    return min(_TOPE, len(hechos) / total)


def _cargo_lock(carpeta: Path) -> Path | None:
    for d in (carpeta, *carpeta.parents):
        if (d / "Cargo.lock").is_file():
            return d / "Cargo.lock"
    return None


def progreso_cargo(argv: list[str], carpeta: Path, destino: str | None, desde: float) -> float | None:
    manifiesto = next((a.split("=", 1)[1] for a in argv if a.startswith("--manifest-path=")), None)
    if manifiesto is None and "--manifest-path" in argv[:-1]:
        manifiesto = argv[argv.index("--manifest-path") + 1]
    if manifiesto:
        carpeta = (carpeta / manifiesto).parent
    lock = _cargo_lock(carpeta)
    if lock is None:
        return None
    try:
        total = lock.read_text(errors="replace").count("[[package]]")
    except OSError:
        return None
    perfil = "release" if ("--release" in argv or "-r" in argv) else "debug"
    for a in argv:
        if a.startswith("--profile="):
            perfil = a.split("=", 1)[1]
    objetivo = Path(destino) if destino else lock.parent / "target"
    huellas = objetivo / perfil / ".fingerprint"
    try:
        hechos = sum(1 for e in os.scandir(huellas) if e.stat().st_mtime >= desde - 1)
    except OSError:
        return 0.0 if total else None
    return min(_TOPE, hechos / total) if total else None


def compilacion(procs: list[Proc], lector: Lector, cache: dict) -> tuple[str, float | None] | None:
    """(herramienta, progreso) de la compilación que corre entre ``procs``."""
    candidatos = [p for p in procs if p.comm in HERRAMIENTAS]
    if not candidatos:
        return None
    ahora = time.time()
    # ninja primero: da el mejor número. Si hay varios, el más antiguo (el de
    # fuera; los de dentro son subproyectos).
    for nombre in ("ninja", "samu", "cargo"):
        elegidos = sorted((p for p in candidatos if p.comm == nombre), key=lambda p: -p.edad)
        if not elegidos:
            continue
        p = elegidos[0]
        argv = lector.argv(p.pid)
        cwd = lector.cwd(p.pid)
        if cwd is None:
            return nombre, None
        desde = ahora - p.edad if p.edad != float("inf") else 0.0
        if nombre in ("ninja", "samu"):
            carpeta = cwd
            if "-C" in argv[:-1]:
                carpeta = cwd / argv[argv.index("-C") + 1]
            return "ninja", progreso_ninja(carpeta, desde, cache)
        return "cargo", progreso_cargo(argv, cwd, lector.entorno(p.pid, "CARGO_TARGET_DIR"), desde)
    return candidatos[0].comm, None
