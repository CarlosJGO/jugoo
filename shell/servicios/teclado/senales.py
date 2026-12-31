"""Lo que el gato escucha fuera del teclado. Cada pieza avisa con una función.

- ``AvisoSesion``: logind avisa antes de apagar o reiniciar y al volver de la
  suspensión. Para que dé tiempo a despedirse se toma un bloqueo «delay»: el
  apagado espera a que se suelte (como mucho ``InhibitDelayMaxSec``, 5 s).
- ``AvisoDesbloqueo``: Hyprland no avisa del desbloqueo. Al bloquear se queda
  sin ventana activa, igual que un escritorio vacío: solo entonces se le
  pregunta cada poco si está bloqueado.
- ``CargaPagina``: los navegadores no publican si están cargando. Se estima: el
  título del navegador activo cambia y a la vez baja un buen chorro de datos.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

from ...browser_identity import is_browser
from ...eventbus import EventBus
from ..escritorio.hyprland import ACTIVE_WINDOW_CHANGED

_LOGIN = "org.freedesktop.login1"
_RUTA = "/org/freedesktop/login1"
_GESTOR = "org.freedesktop.login1.Manager"
# Por debajo de los 5 s que logind espera de serie.
_ESPERA_MAXIMA = 4_700


class AvisoSesion:
    """``al_apagar()`` devuelve los ms que necesita; ``al_volver()`` tras suspender."""

    def __init__(self, al_apagar: Callable[[], int], al_volver: Callable[[], None]) -> None:
        self._al_apagar, self._al_volver = al_apagar, al_volver
        self._bus: Gio.DBusConnection | None = None
        self._suscripciones: list[int] = []
        self._fd = -1
        self._soltar_id = 0
        self._retener = False

    def activar(self, *, retener: bool) -> None:
        """``retener``: el gato sabe despedirse, así que el apagado le espera."""
        if self._bus is None:
            try:
                self._bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            except GLib.Error:
                return
            self._suscripciones = [
                self._bus.signal_subscribe(_LOGIN, _GESTOR, senal, _RUTA, None,
                                           Gio.DBusSignalFlags.NONE, funcion)
                for senal, funcion in (("PrepareForShutdown", self._on_apagado),
                                       ("PrepareForSleep", self._on_suspension))
            ]
        self._retener = retener
        if retener:
            self._bloquear()
        elif not self._soltar_id:
            self._soltar()

    def cerrar(self) -> None:
        if self._bus is not None:
            for suscripcion in self._suscripciones:
                self._bus.signal_unsubscribe(suscripcion)
        self._suscripciones, self._bus, self._retener = [], None, False
        if self._soltar_id:
            GLib.source_remove(self._soltar_id)
        self._soltar()

    def _bloquear(self) -> None:
        if self._fd >= 0 or self._bus is None:
            return
        try:
            _respuesta, fds = self._bus.call_with_unix_fd_list_sync(
                _LOGIN, _RUTA, _GESTOR, "Inhibit",
                GLib.Variant("(ssss)", ("shutdown", "Jugoo", "El gato se despide", "delay")),
                GLib.VariantType("(h)"), Gio.DBusCallFlags.NONE, 2_000, None, None)
            self._fd = fds.get(0) if fds is not None and fds.get_length() else -1
        except GLib.Error:
            self._fd = -1

    def _soltar(self) -> bool:
        self._soltar_id = 0
        if self._fd >= 0:
            os.close(self._fd)
            self._fd = -1
        return False

    def _on_apagado(self, _bus, _emisor, _ruta, _interfaz, _senal, datos) -> None:
        if not datos.unpack()[0]:  # apagado cancelado
            if self._retener:
                self._bloquear()
            return
        espera = 0
        try:
            espera = self._al_apagar()
        finally:
            if not self._soltar_id:
                self._soltar_id = GLib.timeout_add(max(1, min(_ESPERA_MAXIMA, espera)), self._soltar)

    def _on_suspension(self, _bus, _emisor, _ruta, _interfaz, _senal, datos) -> None:
        if not datos.unpack()[0]:
            self._al_volver()


class AvisoDesbloqueo:
    INTERVALO_S = 2

    def __init__(self, bus: EventBus, bloqueada: Callable[[], bool], al_desbloquear: Callable[[], None]) -> None:
        self._bus, self._bloqueada, self._al_desbloquear = bus, bloqueada, al_desbloquear
        self._activo = False
        self._con_ventana = True
        self._estaba = False
        self._fuente = 0

    def activar(self) -> None:
        if not self._activo:
            self._activo = True
            self._bus.subscribe(ACTIVE_WINDOW_CHANGED, self._on_ventana)

    def cerrar(self) -> None:
        if self._activo:
            self._activo = False
            self._bus.unsubscribe(ACTIVE_WINDOW_CHANGED, self._on_ventana)
        if self._fuente:
            GLib.source_remove(self._fuente)
            self._fuente = 0
        self._estaba = False

    def _on_ventana(self, ventana: object) -> None:
        self._con_ventana = bool(getattr(ventana, "address", ""))
        if not self._con_ventana and not self._fuente and self._activo:
            self._fuente = GLib.timeout_add_seconds(self.INTERVALO_S, self.mirar)

    def mirar(self) -> bool:
        bloqueada = self._bloqueada()
        if self._estaba and not bloqueada:
            self._al_desbloquear()
        self._estaba = bloqueada
        if bloqueada or not self._con_ventana:
            return True
        self._fuente = 0
        return False


def bytes_recibidos(ruta: Path = Path("/proc/net/dev")) -> int:
    total = 0
    try:
        lineas = ruta.read_text().splitlines()[2:]
    except OSError:
        return 0
    for linea in lineas:
        nombre, _, datos = linea.partition(":")
        if nombre.strip() != "lo" and datos:
            total += int(datos.split()[0])
    return total


class CargaPagina:
    INTERVALO_MS = 400
    UMBRAL = 20_000  # bytes por muestra; en reposo se ven unos 1.000
    CALMA = 2  # muestras seguidas sin datos para darla por cargada
    MAXIMO = 20  # muestras: un vídeo o una descarga no son una página

    def __init__(self, bus: EventBus, al_cambiar: Callable[[bool], None],
                 recibidos: Callable[[], int] = bytes_recibidos) -> None:
        self._bus, self._al_cambiar, self._recibidos = bus, al_cambiar, recibidos
        self._activo = False
        self._titulos: tuple[str, str] = ("", "")
        self._fuente = 0
        self._antes = self._muestras = self._calma = 0
        self._cargando = False

    def activar(self) -> None:
        if not self._activo:
            self._activo = True
            self._bus.subscribe(ACTIVE_WINDOW_CHANGED, self._on_ventana)

    def cerrar(self) -> None:
        if self._activo:
            self._activo = False
            self._bus.unsubscribe(ACTIVE_WINDOW_CHANGED, self._on_ventana)
        if self._fuente:
            GLib.source_remove(self._fuente)
        self._terminar()

    def _on_ventana(self, ventana: object) -> None:
        antes, self._titulos = self._titulos, (getattr(ventana, "address", ""), getattr(ventana, "title", ""))
        # Pasar a otra ventana no es navegar: solo cuenta el título de la misma.
        if not self._activo or antes[0] != self._titulos[0] or antes[1] == self._titulos[1]:
            return
        if not is_browser(getattr(ventana, "app_class", "")) or self._fuente:
            return
        self._antes, self._muestras, self._calma = self._recibidos(), 0, 0
        self._fuente = GLib.timeout_add(self.INTERVALO_MS, self.medir)

    def medir(self) -> bool:
        ahora = self._recibidos()
        llegando, self._antes = ahora - self._antes >= self.UMBRAL, ahora
        self._muestras += 1
        self._calma = 0 if llegando else self._calma + 1
        if self._calma >= self.CALMA or self._muestras >= self.MAXIMO:
            self._terminar()
            return False
        if llegando and not self._cargando:
            self._cargando = True
            self._al_cambiar(True)
        return True

    def _terminar(self) -> None:
        self._fuente = 0
        if self._cargando:
            self._cargando = False
            self._al_cambiar(False)
