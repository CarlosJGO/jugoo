"""¿Hay una IA trabajando? Para que el gato piense con ella. Dos pistas:

- Claude Code y Codex escriben su conversación en archivos ``.jsonl``
  (``~/.claude/projects/*/`` y ``~/.codex/sessions/AAAA/MM/DD/``) con cada
  mensaje, herramienta o resultado. Se vigilan con monitores de Gio (inotify),
  sin sondeo, y solo se mira que el archivo cambió, nunca lo que dice. Su CPU
  no sirve: mientras el modelo piensa en el servidor, el proceso apenas se mueve.
- Los modelos locales (Ollama, llama.cpp, LM Studio…) sí usan la CPU al
  generar: se mira el ``stat`` de esos procesos cada 3 s, y la lista de
  ``/proc`` cada 15 s (si no hay ninguno, solo eso).
"""

from __future__ import annotations

import datetime
import os
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

# Nombre del proceso (``/proc/PID/comm``, 15 caracteres como mucho), por
# prefijo: «ollama» cubre ``ollama`` y ``ollama_llama_se``.
MOTORES_LOCALES = (
    "ollama", "llama-", "llama_", "koboldcpp", "localai", "lms",
)
# % de un núcleo, sumando esos procesos, para contar como generando. En
# reposo un servidor de modelos no llega al 1 %; generando pasa del 50 %.
UMBRAL_CPU = 20.0
INTERVALO_S = 3
_RELISTAR_S = 15
# Tras la última pista sigue «pensando» este tiempo: entre un mensaje y el
# siguiente (el modelo pensando en el servidor) no vuelve al reposo.
MANTENER_S = 15

_PROC = Path("/proc")


def carpetas_de_conversaciones(home: Path | None = None, hoy: datetime.date | None = None) -> tuple[Path, ...]:
    """Carpetas donde las IA de terminal escriben mientras trabajan."""
    home = home or Path.home()
    hoy = hoy or datetime.date.today()
    carpetas: list[Path] = []
    proyectos = home / ".claude" / "projects"
    try:
        carpetas.extend(sorted(p for p in proyectos.iterdir() if p.is_dir()))
    except OSError:
        pass
    codex = home / ".codex" / "sessions" / f"{hoy:%Y}" / f"{hoy:%m}" / f"{hoy:%d}"
    if codex.is_dir():
        carpetas.append(codex)
    return tuple(carpetas)


def es_motor_local(comm: str) -> bool:
    return comm.strip().casefold().startswith(MOTORES_LOCALES)


def _tics(stat: str) -> int:
    """utime + stime de una línea de ``/proc/PID/stat``."""
    campos = stat[stat.rindex(")") + 2:].split()
    return int(campos[11]) + int(campos[12])


class VigiaIA:
    """Llama a ``al_cambiar(bool)`` cuando una IA empieza o deja de trabajar."""

    def __init__(
        self,
        al_cambiar: Callable[[bool], None],
        *,
        proc: Path = _PROC,
        home: Path | None = None,
    ) -> None:
        self._al_cambiar = al_cambiar
        self._proc = proc
        self._home = home
        self._activo = False
        self._monitores: dict[Path, Gio.FileMonitor] = {}
        self._raiz: Gio.FileMonitor | None = None
        self._cpu_id = 0
        self._fin_id = 0
        self._carpetas_id = 0
        self._pids: set[int] = set()
        self._antes: dict[int, int] = {}
        self._listado_en = -1e9
        self._ultimo_trabajo = -1e9
        self._ocupada = False
        self._hz = os.sysconf("SC_CLK_TCK")

    @property
    def ocupada(self) -> bool:
        return self._ocupada

    @staticmethod
    def _ahora() -> float:
        return GLib.get_monotonic_time() / 1e6

    def activar(self) -> None:
        if self._activo:
            return
        self._activo = True
        self._vigilar_carpetas()
        raiz = (self._home or Path.home()) / ".claude" / "projects"
        try:
            self._raiz = Gio.File.new_for_path(str(raiz)).monitor_directory(Gio.FileMonitorFlags.NONE, None)
            self._raiz.connect("changed", self._on_raiz)
        except GLib.Error:
            self._raiz = None
        # Proyecto nuevo de Claude o día nuevo de Codex: cada 10 min basta.
        self._carpetas_id = GLib.timeout_add_seconds(600, self._refrescar_carpetas)
        self._medir_cpu()

    def cerrar(self) -> None:
        self._activo = False
        for fuente in ("_cpu_id", "_fin_id", "_carpetas_id"):
            if getattr(self, fuente):
                GLib.source_remove(getattr(self, fuente))
                setattr(self, fuente, 0)
        for monitor in self._monitores.values():
            monitor.cancel()
        self._monitores.clear()
        if self._raiz is not None:
            self._raiz.cancel()
            self._raiz = None
        self._antes.clear()
        self._pids.clear()
        self._listado_en = -1e9
        if self._ocupada:
            self._ocupada = False
            self._al_cambiar(False)

    # -- conversaciones (Claude Code, Codex) --------------------------------

    def _vigilar_carpetas(self) -> None:
        deseadas = set(carpetas_de_conversaciones(self._home))
        for carpeta in set(self._monitores) - deseadas:
            self._monitores.pop(carpeta).cancel()
        for carpeta in deseadas - set(self._monitores):
            try:
                monitor = Gio.File.new_for_path(str(carpeta)).monitor_directory(Gio.FileMonitorFlags.NONE, None)
            except GLib.Error:
                continue
            monitor.connect("changed", self._on_conversacion)
            self._monitores[carpeta] = monitor

    def _refrescar_carpetas(self) -> bool:
        self._vigilar_carpetas()
        return True

    def _on_raiz(self, _monitor, archivo, _otro, evento) -> None:
        if evento == Gio.FileMonitorEvent.CREATED:
            self._vigilar_carpetas()

    def _on_conversacion(self, _monitor, archivo, _otro, evento) -> None:
        if evento not in (Gio.FileMonitorEvent.CHANGED, Gio.FileMonitorEvent.CREATED):
            return
        nombre = archivo.get_basename() or ""
        if nombre.endswith(".jsonl"):
            self.pista(self._ahora())

    # -- modelos locales (CPU) ----------------------------------------------

    def _listar(self) -> None:
        pids: set[int] = set()
        try:
            nombres = os.listdir(self._proc)
        except OSError:
            return
        for nombre in nombres:
            if not nombre.isdigit():
                continue
            try:
                comm = (self._proc / nombre / "comm").read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if es_motor_local(comm):
                pids.add(int(nombre))
        self._pids = pids

    def _medir_cpu(self) -> bool:
        self._cpu_id = 0
        if not self._activo:
            return False
        ahora = self._ahora()
        if ahora - self._listado_en >= _RELISTAR_S:
            self._listado_en = ahora
            self._listar()
        if self.medir_cpu(ahora):
            self.pista(ahora)
        espera = INTERVALO_S if self._pids else _RELISTAR_S
        self._cpu_id = GLib.timeout_add_seconds(espera, self._medir_cpu)
        return False

    def medir_cpu(self, _ahora: float) -> bool:
        """Una medición de los motores locales: ¿están generando?"""
        actuales: dict[int, int] = {}
        for pid in self._pids:
            try:
                actuales[pid] = _tics((self._proc / str(pid) / "stat").read_text())
            except (OSError, ValueError, IndexError):
                continue
        uso = sum(t - self._antes[pid] for pid, t in actuales.items() if pid in self._antes)
        hubo_antes = bool(self._antes)
        self._antes = actuales
        if not hubo_antes:
            return False
        return uso * 100 / (self._hz * INTERVALO_S) >= UMBRAL_CPU

    # -- estado ---------------------------------------------------------------

    def pista(self, ahora: float) -> None:
        """Algo indica que una IA trabaja ahora mismo."""
        self._ultimo_trabajo = ahora
        if not self._ocupada:
            self._ocupada = True
            self._al_cambiar(True)
        if not self._fin_id and self._activo:
            self._fin_id = GLib.timeout_add(int(MANTENER_S * 1000), self._quizas_termino)

    def _quizas_termino(self) -> bool:
        self._fin_id = 0
        resto = MANTENER_S - (self._ahora() - self._ultimo_trabajo)
        if resto > 0.05:
            self._fin_id = GLib.timeout_add(int(resto * 1000) + 1, self._quizas_termino)
            return False
        if self._ocupada:
            self._ocupada = False
            self._al_cambiar(False)
        return False
