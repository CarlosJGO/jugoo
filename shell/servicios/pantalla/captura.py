"""Capturas de pantalla: tomar el cuadro con grim, recortarlo, guardarlo y copiarlo.

Sin interfaz: la ventana para elegir la zona es ``qt/qml/CapturaWindow.qml`` y
quien lo coordina, ``qt/host/captura.py``.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from ...hypr_socket import hypr_query
from ...runtime_paths import xdg_runtime_dir
from ..color.screen import focused_output

CARPETA = "Capturas"  # dentro de la carpeta de imágenes del usuario
_PREFIJO = "captura-"
_CABECERA = re.compile(rb"P6\s+(\d+)\s+(\d+)\s+(\d+)\s")


class CapturaError(RuntimeError):
    """No se pudo tomar o guardar; el texto se le enseña al usuario."""


@dataclass(frozen=True, slots=True)
class Cuadro:
    """La pantalla tal como estaba en un instante, en píxeles reales."""

    pantalla: str
    ruta: Path  # el PPM que muestra la ventana de selección
    ancho: int
    alto: int
    rgb: bytes

    def soltar(self) -> None:
        self.ruta.unlink(missing_ok=True)


def leer_ppm(datos: bytes) -> tuple[int, int, bytes]:
    cabecera = _CABECERA.match(datos)
    if cabecera is None:
        raise CapturaError("grim devolvió una imagen que no se entiende")
    ancho, alto, tope = map(int, cabecera.groups())
    rgb = datos[cabecera.end():]
    if tope != 255 or not rgb or len(rgb) != ancho * alto * 3:
        raise CapturaError("grim devolvió una imagen incompleta")
    return ancho, alto, rgb


def pantalla_enfocada() -> str:
    try:
        salida = focused_output(json.loads(hypr_query("j/monitors", 1.0)))
    except (OSError, ValueError) as error:
        raise CapturaError("Hyprland no responde") from error
    if salida is None:
        raise CapturaError("No hay ninguna pantalla activa")
    return salida.name


def limpiar() -> None:
    """Cuadros que dejó una sesión anterior que no terminó bien."""
    for ruta in xdg_runtime_dir().glob(f"{_PREFIJO}*.ppm"):
        ruta.unlink(missing_ok=True)


def tomar(numero: int, *, correr=subprocess.run, prefijo: str = _PREFIJO) -> Cuadro:
    pantalla = pantalla_enfocada()
    carpeta = xdg_runtime_dir()
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{prefijo}{numero}.ppm"
    try:
        hecho = correr(["grim", "-t", "ppm", "-o", pantalla, str(ruta)],
                       capture_output=True, timeout=5.0, check=False)
        if hecho.returncode != 0:
            raise CapturaError("grim no pudo capturar la pantalla")
        ancho, alto, rgb = leer_ppm(ruta.read_bytes())
    except FileNotFoundError as error:
        raise CapturaError("Falta grim: instálalo para hacer capturas") from error
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CapturaError("grim no pudo capturar la pantalla") from error
    return Cuadro(pantalla, ruta, ancho, alto, rgb)


def ajustar(cuadro: Cuadro, zona) -> tuple[int, int, int, int]:
    """La zona pedida, sin salirse del cuadro. ``None``: entero."""
    if zona is None:
        return 0, 0, cuadro.ancho, cuadro.alto
    x, y, ancho, alto = zona
    izquierda, arriba = max(0, x), max(0, y)
    derecha, abajo = min(cuadro.ancho, x + ancho), min(cuadro.alto, y + alto)
    if derecha <= izquierda or abajo <= arriba:
        raise CapturaError("La zona elegida está vacía")
    return izquierda, arriba, derecha - izquierda, abajo - arriba


def png(cuadro: Cuadro, zona=None, *, rapido: bool = False) -> bytes:
    """``rapido``: para el portapapeles, donde importa más el tiempo que el tamaño."""
    import gi

    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf, GLib

    x, y, ancho, alto = ajustar(cuadro, zona)
    entero = GdkPixbuf.Pixbuf.new_from_bytes(
        GLib.Bytes.new(cuadro.rgb), GdkPixbuf.Colorspace.RGB, False, 8,
        cuadro.ancho, cuadro.alto, cuadro.ancho * 3)
    opciones = (["compression"], ["1"]) if rapido else ([], [])
    try:
        bien, datos = entero.new_subpixbuf(x, y, ancho, alto).save_to_bufferv("png", *opciones)
    except GLib.Error as error:
        raise CapturaError("No se pudo crear la imagen") from error
    if not bien:
        raise CapturaError("No se pudo crear la imagen")
    return bytes(datos)


def carpeta_capturas() -> Path:
    from gi.repository import GLib

    imagenes = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
    return Path(imagenes or Path.home()) / CARPETA


def guardar(datos: bytes, carpeta: Path | None = None, *, ahora: float | None = None) -> Path:
    destino = carpeta if carpeta is not None else carpeta_capturas()
    nombre = time.strftime("captura_%Y-%m-%d_%H-%M-%S", time.localtime(ahora))
    try:
        destino.mkdir(parents=True, exist_ok=True)
        for intento in range(1, 100):
            ruta = destino / (f"{nombre}.png" if intento == 1 else f"{nombre}_{intento}.png")
            try:
                with ruta.open("xb") as archivo:
                    archivo.write(datos)
            except FileExistsError:
                continue
            return ruta
    except OSError as error:
        raise CapturaError(f"No se pudo guardar en {destino}: {error.strerror}") from error
    raise CapturaError(f"No se pudo guardar en {destino}")
