"""Descargas de navegadores.

Familia Firefox (Firefox, Zen, LibreWolf, Floorp, Waterfox): mientras una
descarga está en curso, Firefox la guarda en ``<perfil>/downloads.json`` con su
``totalBytes`` y la ruta del ``.part``; lo descargado es el tamaño del ``.part``.
Al terminar la quita del archivo. Una pausada también queda guardada: se
distingue porque su ``.part`` deja de crecer.

Familia Chrome (Chrome, Chromium, Brave, Edge, Vivaldi): en Hyprland no
publica el progreso por D-Bus (solo lo hace en Unity/KDE). Cuando aparece un
``.crdownload`` en la carpeta de descargas se lee su tamaño total de la tabla
``downloads`` del historial (copiado, porque Chrome lo tiene bloqueado).
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from .modelo import Proceso

# Un .part sin cambios en este tiempo se considera pausado.
PAUSA_SEGUNDOS = 20.0
# Releer el historial de Chrome como mucho cada tanto.
CHROME_RELECTURA_SEGUNDOS = 3.0

_RAICES_FIREFOX = (
    ".mozilla/firefox", ".config/mozilla/firefox", ".zen", ".config/zen",
    ".librewolf", ".config/librewolf", ".floorp", ".waterfox",
)
_RAICES_CHROME = (
    ".config/google-chrome", ".config/google-chrome-beta", ".config/google-chrome-unstable",
    ".config/chromium", ".config/BraveSoftware/Brave-Browser", ".config/microsoft-edge",
    ".config/vivaldi",
)


def _nombre(ruta: str) -> str:
    return Path(ruta).name or ruta


def _tamano(ruta: str | Path) -> tuple[int, float] | None:
    try:
        info = os.stat(ruta)
    except OSError:
        return None
    return info.st_size, info.st_mtime


def _ruta_de(target) -> tuple[str, str | None]:
    if isinstance(target, str):
        return target, None
    if isinstance(target, dict):
        return str(target.get("path") or ""), target.get("partFilePath")
    return "", None


@dataclass
class _Visto:
    titulo: str
    destino: str
    total: int


@dataclass
class Firefox:
    home: Path
    # id → datos de la última vez que estuvo en curso, para saber al
    # desaparecer si terminó (existe el destino) o se canceló.
    _vistos: dict[str, _Visto] = field(default_factory=dict)

    def _archivos(self) -> list[Path]:
        encontrados = []
        for raiz in _RAICES_FIREFOX:
            base = self.home / raiz
            if base.is_dir():
                encontrados.extend(base.glob("*/downloads.json"))
        return encontrados

    def sondear(self, ahora: float | None = None) -> list[Proceso]:
        ahora = time.time() if ahora is None else ahora
        procesos: list[Proceso] = []
        activos: set[str] = set()
        for archivo in self._archivos():
            try:
                lista = json.loads(archivo.read_text(encoding="utf-8")).get("list") or []
            except (OSError, ValueError, AttributeError):
                continue
            for entrada in lista:
                if not isinstance(entrada, dict) or entrada.get("succeeded") or entrada.get("canceled"):
                    continue
                destino, parcial = _ruta_de(entrada.get("target"))
                if not destino:
                    continue
                medido = _tamano(parcial) if parcial else _tamano(destino)
                if medido is None:
                    continue
                actual, mtime = medido
                if ahora - mtime > PAUSA_SEGUNDOS:
                    continue  # pausada o atascada: no ocupa el círculo
                id_ = f"firefox:{archivo.parent.name}:{destino}"
                total = int(entrada.get("totalBytes") or 0)
                titulo = _nombre(destino)
                activos.add(id_)
                self._vistos[id_] = _Visto(titulo, destino, total)
                procesos.append(Proceso(id_, titulo, actual / total if total > 0 else None))
        for id_ in list(self._vistos):
            if id_ in activos:
                continue
            visto = self._vistos.pop(id_)
            medido = _tamano(visto.destino)
            terminado = medido is not None and (visto.total <= 0 or medido[0] >= visto.total)
            if not terminado:
                procesos.append(Proceso(id_, visto.titulo, cancelado=True))
        return procesos


def _leer_historial_chrome(historial: Path) -> dict[str, int]:
    """``ruta .crdownload`` y ``ruta final`` → bytes totales de las descargas en curso."""
    totales: dict[str, int] = {}
    with tempfile.TemporaryDirectory(prefix="jugoo-chrome-") as tmp:
        copia = Path(tmp) / "History"
        try:
            shutil.copyfile(historial, copia)
            wal = historial.with_name("History-wal")
            if wal.exists():
                shutil.copyfile(wal, copia.with_name("History-wal"))
        except OSError:
            return totales
        try:
            conexion = sqlite3.connect(copia)
            try:
                filas = conexion.execute(
                    "SELECT current_path, target_path, total_bytes FROM downloads WHERE state = 0"
                ).fetchall()
            finally:
                conexion.close()
        except sqlite3.Error:
            return totales
    for actual, final, total in filas:
        for ruta in (actual, final):
            if ruta:
                totales[str(ruta)] = int(total or 0)
    return totales


@dataclass
class Chrome:
    home: Path
    carpetas: list[Path]
    _totales: dict[str, int] = field(default_factory=dict)
    _leido: float = 0.0
    _vistos: dict[str, _Visto] = field(default_factory=dict)

    def _historiales(self) -> list[Path]:
        encontrados = []
        for raiz in _RAICES_CHROME:
            base = self.home / raiz
            if base.is_dir():
                encontrados.extend(base.glob("*/History"))
        return encontrados

    def _parciales(self) -> list[Path]:
        parciales = []
        for carpeta in self.carpetas:
            try:
                parciales.extend(p for p in carpeta.iterdir() if p.name.endswith(".crdownload"))
            except OSError:
                continue
        return parciales

    def _total(self, parcial: Path) -> int:
        texto = str(parcial)
        return self._totales.get(texto) or self._totales.get(texto.removesuffix(".crdownload"), 0)

    def sondear(self, ahora: float | None = None) -> list[Proceso]:
        ahora = time.time() if ahora is None else ahora
        parciales = self._parciales()
        if not parciales:
            self._totales.clear()
        elif any(not self._total(p) for p in parciales) and ahora - self._leido >= CHROME_RELECTURA_SEGUNDOS:
            self._leido = ahora
            self._totales = {}
            for historial in self._historiales():
                self._totales.update(_leer_historial_chrome(historial))
        procesos = []
        activos = set()
        for parcial in parciales:
            medido = _tamano(parcial)
            if medido is None or ahora - medido[1] > PAUSA_SEGUNDOS:
                continue
            total = self._total(parcial)
            destino = str(parcial).removesuffix(".crdownload")
            # «Unconfirmed 123.crdownload» se renombra al nombre real al poco.
            titulo = _nombre(destino)
            id_ = f"chrome:{destino}"
            activos.add(id_)
            self._vistos[id_] = _Visto(titulo, destino, total)
            procesos.append(Proceso(id_, titulo, medido[0] / total if total > 0 else None))
        for id_ in list(self._vistos):
            if id_ in activos:
                continue
            visto = self._vistos.pop(id_)
            if _tamano(visto.destino) is None:
                procesos.append(Proceso(id_, visto.titulo, cancelado=True))
        return procesos
