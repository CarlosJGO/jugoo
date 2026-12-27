"""Vigila descargas y actualizaciones del sistema para el círculo de la barra.

Sondea en un hilo propio (cada 2 s en reposo, cada segundo con algo en
marcha) y emite ``downloads_changed`` con el ``payload`` del ``Ciclo`` cuando
cambia. Todas las fuentes leen archivos o /proc: no hace falta root.
"""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

from .aur import Aur
from .externos import CarpetaProgreso, LauncherEntry
from .modelo import Ciclo
from .navegadores import Chrome, Firefox
from .paquetes import gestores_del_sistema
from .terminal import Terminal

REPOSO_SEGUNDOS = 2.0
ACTIVO_SEGUNDOS = 1.0
EVENTO = "downloads_changed"


def _carpeta_descargas() -> Path | None:
    try:
        from gi.repository import GLib

        ruta = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
    except (ImportError, ValueError, AttributeError):
        ruta = None
    return Path(ruta) if ruta else None


class DescargasService:
    def __init__(self, event_bus, *, fuentes=None, launcher: LauncherEntry | None = None) -> None:
        self._bus = event_bus
        self._fuentes = fuentes
        self._launcher = launcher
        self._ciclo = Ciclo()
        self._payload = self._ciclo.payload()
        self._lock = threading.Lock()
        self._parar = threading.Event()
        self._despertar = threading.Event()
        self._pausado = False
        self._hilo: threading.Thread | None = None

    @property
    def payload(self) -> dict:
        with self._lock:
            return self._payload

    def start(self) -> None:
        if self._hilo is not None:
            return
        if self._fuentes is None:
            home = Path.home()
            carpetas = [c for c in (_carpeta_descargas(), home) if c is not None]
            self._fuentes = [Firefox(home), Chrome(home, list(dict.fromkeys(carpetas))),
                             *gestores_del_sistema(), *([Aur()] if Path("/etc/pacman.conf").exists() else []),
                             Terminal(), CarpetaProgreso()]
        if self._launcher is None:
            self._launcher = LauncherEntry()
        self._launcher.al_cambiar = self._despertar.set
        self._launcher.iniciar()
        self._parar.clear()
        self._hilo = threading.Thread(target=self._bucle, name="jugoo-descargas", daemon=True)
        self._hilo.start()

    def close(self) -> None:
        self._parar.set()
        self._despertar.set()
        if self._launcher is not None:
            self._launcher.detener()
        hilo, self._hilo = self._hilo, None
        if hilo is not None and hilo is not threading.current_thread():
            hilo.join(timeout=3)
        with self._lock:
            self._ciclo = Ciclo()
            self._payload = self._ciclo.payload()
        self._bus.emit(EVENTO, self._payload)

    def pause(self, pausado: bool) -> None:
        """Nadie ve el círculo: no se sondea. Al volver, una pasada enseguida."""
        if pausado != self._pausado:
            self._pausado = pausado
            self._despertar.set()

    def sondear(self, ahora: float | None = None) -> dict:
        """Una pasada por todas las fuentes. Devuelve el payload nuevo."""
        ahora = time.time() if ahora is None else ahora
        procesos = []
        for fuente in [*(self._fuentes or ()), *([self._launcher] if self._launcher else [])]:
            try:
                procesos.extend(fuente.sondear())
            except Exception as error:  # una fuente rota no apaga las demás
                print(f"jugoo descargas: {type(fuente).__name__}: {error}", file=sys.stderr)
        with self._lock:
            self._ciclo.actualizar(procesos, ahora)
            payload = self._ciclo.payload()
            cambio = payload != self._payload
            self._payload = payload
        if cambio:
            self._bus.emit(EVENTO, payload)
        return payload

    def _bucle(self) -> None:
        while not self._parar.is_set():
            if self._pausado:
                self._despertar.wait()
                self._despertar.clear()
                continue
            payload = self.sondear()
            espera = ACTIVO_SEGUNDOS if payload["active"] else REPOSO_SEGUNDOS
            self._despertar.wait(espera)
            self._despertar.clear()
