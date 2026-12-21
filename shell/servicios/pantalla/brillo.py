"""Avisar cuando cambia el brillo de la pantalla del portátil, lo cambie quien lo cambie.

El kernel despierta a quien espere sobre ``actual_brightness``: no hay sondeo ni
hace falta que los atajos pasen por Jugoo. Sin luz de fondo (equipos de mesa) no
hace nada.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from gi.repository import GLib

BACKLIGHT = Path('/sys/class/backlight')


class _Pantalla:
    def __init__(self, carpeta: Path) -> None:
        self._valor = carpeta / 'brightness'
        self._maximo = int((carpeta / 'max_brightness').read_text())
        if self._maximo <= 0:
            raise ValueError('max_brightness')
        self.nivel = self._leer()
        self.aviso = (carpeta / 'actual_brightness').open('rb', buffering=0)
        self.aviso.read()  # hasta leerlo, el kernel no avisa del siguiente cambio

    def _leer(self) -> int:
        return int(self._valor.read_text())

    def cambio(self) -> int | None:
        """El porcentaje nuevo, o None si sigue igual (al volver de suspender también avisa)."""
        self.aviso.seek(0)
        self.aviso.read()
        nivel = self._leer()
        if nivel == self.nivel:
            return None
        self.nivel = nivel
        return max(0, min(100, round(nivel * 100 / self._maximo)))


class VigilanteBrillo:
    def __init__(self, on_change: Callable[[int], object], *, carpeta: Path = BACKLIGHT) -> None:
        self._on_change, self._carpeta = on_change, carpeta
        self._vigiladas: dict[int, _Pantalla] = {}

    def start(self) -> None:
        if self._vigiladas:
            return
        for carpeta in sorted(self._carpeta.glob('*')):
            try:
                pantalla = _Pantalla(carpeta)
            except (OSError, ValueError):
                continue
            fuente = GLib.io_add_watch(pantalla.aviso.fileno(), GLib.PRIORITY_DEFAULT, GLib.IOCondition.PRI | GLib.IOCondition.ERR,
                                       lambda _fd, _condicion, pantalla=pantalla: self._avisado(pantalla))
            self._vigiladas[fuente] = pantalla

    def close(self) -> None:
        for fuente, pantalla in self._vigiladas.items():
            GLib.source_remove(fuente)
            pantalla.aviso.close()
        self._vigiladas.clear()

    def _avisado(self, pantalla: _Pantalla) -> bool:
        try:
            porcentaje = pantalla.cambio()
        except (OSError, ValueError):  # la pantalla ya no está: dejar de esperarla
            for fuente in [fuente for fuente, otra in self._vigiladas.items() if otra is pantalla]:
                del self._vigiladas[fuente]
            pantalla.aviso.close()
            return False
        if porcentaje is not None:
            self._on_change(porcentaje)
        return True
