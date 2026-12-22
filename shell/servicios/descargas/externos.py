"""Progreso que avisan otros programas.

* Señal D-Bus estándar ``com.canonical.Unity.LauncherEntry.Update`` (la usan
  varias apps y se puede emitir con ``gdbus``): ``progress`` 0–1 y
  ``progress-visible``. Los reproductores (Strawberry…) la usan para la posición
  de la canción: no es una descarga y se ignora.
* Carpeta ``$XDG_RUNTIME_DIR/jugoo/progreso/``: un script deja un ``.json``
  por tarea y lo borra al terminar. Pensada para bash (p. ej. aidycos-update)::

      d="$XDG_RUNTIME_DIR/jugoo/progreso"; mkdir -p "$d"
      printf '{"titulo":"AidyCOS","progreso":0.4}' >"$d/aidycos.json"
      ...
      rm -f "$d/aidycos.json"

  ``progreso`` puede faltar o ser null (no se sabe cuánto falta). Un archivo
  con ``"cancelado": true`` lo quita del círculo sin contarlo como hecho.
  Si no cambia en 2 horas se ignora (el script murió sin borrarlo).
"""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .modelo import Proceso

CADUCA_SEGUNDOS = 2 * 60 * 60
# Una app que dejó de avisar sin ocultar su progreso se olvida.
LAUNCHER_CADUCA_SEGUNDOS = 120.0


def carpeta_progreso() -> Path:
    base = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return Path(base) / "jugoo" / "progreso"


@dataclass
class CarpetaProgreso:
    carpeta: Path = field(default_factory=carpeta_progreso)

    def sondear(self, ahora: float | None = None) -> list[Proceso]:
        ahora = time.time() if ahora is None else ahora
        procesos = []
        try:
            archivos = sorted(self.carpeta.glob("*.json"))
        except OSError:
            return procesos
        for archivo in archivos:
            try:
                if ahora - archivo.stat().st_mtime > CADUCA_SEGUNDOS:
                    continue
                datos = json.loads(archivo.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(datos, dict):
                continue
            progreso = datos.get("progreso")
            if not isinstance(progreso, (int, float)) or isinstance(progreso, bool):
                progreso = None
            titulo = str(datos.get("titulo") or archivo.stem)[:60]
            procesos.append(Proceso(f"archivo:{archivo.name}", titulo, progreso,
                                    cancelado=bool(datos.get("cancelado"))))
        return procesos


def _datos_de_app(uri: str) -> tuple[str, bool]:
    """(nombre, es un reproductor) según el ``.desktop`` de la app."""
    desktop = uri.removeprefix("application://")
    try:
        try:
            import gi

            gi.require_version("GioUnix", "2.0")
            from gi.repository import GioUnix as Escritorio
        except (ImportError, ValueError):
            from gi.repository import Gio as Escritorio
        info = Escritorio.DesktopAppInfo.new(desktop)
        if info is not None:
            return info.get_name(), "Player" in (info.get_categories() or "").split(";")
    except (ImportError, ValueError, TypeError):
        pass
    return desktop.removesuffix(".desktop") or uri, False


@dataclass
class _Entrada:
    titulo: str
    progreso: float
    visto: float


class LauncherEntry:
    """Escucha la señal en el bus de sesión (en el hilo principal de GLib)."""

    def __init__(self) -> None:
        self._entradas: dict[str, _Entrada] = {}
        self._apps: dict[str, tuple[str, bool]] = {}  # avisan cada segundo: se mira una vez
        self._lock = threading.Lock()
        self._bus = None
        self._suscripcion = 0
        self.al_cambiar = None  # callable sin argumentos, opcional

    def iniciar(self) -> None:
        try:
            from gi.repository import Gio

            self._bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self._suscripcion = self._bus.signal_subscribe(
                None, "com.canonical.Unity.LauncherEntry", "Update", None, None,
                Gio.DBusSignalFlags.NONE, self._senal,
            )
        except Exception:  # sin bus de sesión: simplemente no hay esta fuente
            self._bus = None

    def detener(self) -> None:
        if self._bus is not None and self._suscripcion:
            self._bus.signal_unsubscribe(self._suscripcion)
        self._bus, self._suscripcion = None, 0

    def _senal(self, _bus, _remitente, _ruta, _interfaz, _senal, parametros) -> None:
        try:
            uri, propiedades = parametros.unpack()
        except (TypeError, ValueError):
            return
        self.recibir(str(uri), dict(propiedades))

    def recibir(self, uri: str, propiedades: dict, ahora: float | None = None) -> None:
        ahora = time.time() if ahora is None else ahora
        if uri not in self._apps:
            self._apps[uri] = _datos_de_app(uri)
        nombre, reproductor = self._apps[uri]
        if reproductor:
            return
        with self._lock:
            entrada = self._entradas.get(uri)
            visible = propiedades.get("progress-visible")
            if visible is False:
                self._entradas.pop(uri, None)
            elif "progress" in propiedades and (visible or entrada is not None):
                progreso = float(propiedades["progress"])
                self._entradas[uri] = _Entrada(nombre, progreso, ahora)
            else:
                return
        if self.al_cambiar is not None:
            self.al_cambiar()

    def sondear(self, ahora: float | None = None) -> list[Proceso]:
        ahora = time.time() if ahora is None else ahora
        with self._lock:
            for uri in [u for u, e in self._entradas.items() if ahora - e.visto > LAUNCHER_CADUCA_SEGUNDOS]:
                del self._entradas[uri]
            return [Proceso(f"launcher:{uri}", e.titulo, e.progreso) for uri, e in self._entradas.items()]
