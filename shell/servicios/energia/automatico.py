"""Perfil de energía automático: rendimiento al jugar y según la carga de la CPU.

- Modo juego: rendimiento mientras hay algo en el workspace ``gaming`` y se ve en
  algún monitor. Al salir de él vuelve el perfil normal; al vaciarse, enseguida.
- Automático: rendimiento si la CPU va cargada un rato, equilibrado si está
  tranquila, ahorro con la batería baja.

Elegir un perfil a mano manda: apaga el automático y, si hay un juego abierto, se
respeta hasta que se cierre. Nada de esto se guarda como perfil elegido.
"""
from __future__ import annotations

from pathlib import Path
import time
from typing import Callable

from gi.repository import GLib

from ... import config
from ...settings.manager import SETTINGS_CHANGED
from ..escritorio.hyprland import MONITOR_CHANGED, WINDOW_CLOSED, WINDOW_OPENED, WORKSPACE_CHANGED
from ..sistema.battery import LOW_PERCENT, read_battery
from .perfil import AHORRO, CPUFREQ, EQUILIBRADO, RENDIMIENTO, PerfilesEnergia

AJUSTE_JUEGO, AJUSTE_AUTO = 'energia.modo_juego', 'energia.automatico'
AJUSTE_FUNCIONES_JUEGO = 'juegos.funciones'
WORKSPACE_JUEGO = 'gaming'
_CADA_SEG = 5
# Una ventana que no es un juego pasa un instante por gaming antes de que Hyprland la eche.
_ASENTAR_MS = 800
_SALIR_JUEGO_SEG = 5
# Media móvil de la carga: con 0,3 cada 5 s hacen falta ~20 s a tope para subir y
# ~30 s de calma para bajar. Los umbrales separados evitan ir y venir.
_CARGA_ALTA, _CARGA_BAJA = 70, 50
_PESO = 0.3


class UsoCpu:
    """% de la capacidad máxima usada desde la última lectura.

    Se corrige por la frecuencia: 80 % ocupada a media velocidad es una CPU
    tranquila, no una que necesite más.
    """

    def __init__(self, stat: Path = Path('/proc/stat'), cpufreq: Path = CPUFREQ) -> None:
        self._stat, self._cpufreq = stat, cpufreq
        self._last: tuple[int, int] | None = None

    def __call__(self) -> float | None:
        try:
            values = [int(value) for value in self._stat.read_text().split('\n', 1)[0].split()[1:9]]
        except (OSError, ValueError):
            return None
        sample = sum(values), values[3] + values[4]
        last, self._last = self._last, sample
        if last is None or sample[0] <= last[0]:
            return None
        return max(0.0, 100 * (1 - (sample[1] - last[1]) / (sample[0] - last[0]))) * self._velocidad()

    def _velocidad(self) -> float:
        ratios = []
        for policy in self._cpufreq.glob('policy*'):
            try:
                ratios.append(int((policy / 'scaling_cur_freq').read_text()) / int((policy / 'cpuinfo_max_freq').read_text()))
            except (OSError, ValueError, ZeroDivisionError):
                continue
        return min(1.0, sum(ratios) / len(ratios)) if ratios else 1.0


class PerfilAutomatico:
    """Todo ocurre en el hilo principal salvo el cambio de perfil en sí."""

    def __init__(self, bus, perfiles: PerfilesEnergia, hyprland, ajustar: Callable[[str, bool], object], *,
                 on_change: Callable[[], object] = lambda: None, leer_uso=None, leer_bateria=read_battery,
                 clock=time.monotonic) -> None:
        self._bus, self._perfiles, self._hyprland, self._ajustar = bus, perfiles, hyprland, ajustar
        self._on_change, self._leer_uso, self._leer_bateria, self._clock = on_change, leer_uso or UsoCpu(), leer_bateria, clock
        self.motivo = ''
        self._forzado = False  # el perfil actual lo puso esto, hay que devolverlo
        self._fallo = ''
        self._juego_a_mano = False
        self._juego_visto = float('-inf')
        self._exigente = self._bateria_baja = False
        self._media: float | None = None
        self._timer = self._espera = 0

    @property
    def activado(self) -> bool:
        return bool(config.POWER_AUTO_ENABLED)

    def start(self) -> None:
        for event in (WORKSPACE_CHANGED, WINDOW_OPENED, WINDOW_CLOSED, MONITOR_CHANGED):
            self._bus.subscribe(event, self._escritorio_cambio)
        self._bus.subscribe(SETTINGS_CHANGED, self._ajuste_cambio)
        self._leer_uso()  # punto de partida: la siguiente lectura ya cuenta
        self.revisar()

    def close(self) -> None:
        for event in (WORKSPACE_CHANGED, WINDOW_OPENED, WINDOW_CLOSED, MONITOR_CHANGED):
            self._bus.unsubscribe(event, self._escritorio_cambio)
        self._bus.unsubscribe(SETTINGS_CHANGED, self._ajuste_cambio)
        for source in (self._timer, self._espera):
            if source:
                GLib.source_remove(source)
        self._timer = self._espera = 0

    def activar(self, enabled: bool) -> None:
        self._ajustar(AJUSTE_AUTO, enabled)

    def a_mano(self) -> None:
        """El usuario va a elegir un perfil: dejar de mover el que ponga."""
        self._forzado = False
        self._juego_a_mano = self._juego()[0]
        if self.activado:
            self.activar(False)
        self.revisar()

    # ── Qué perfil toca ──────────────────────────────────────────────────────
    def _juego(self) -> tuple[bool, bool]:
        """(hay algo en gaming, y además se está viendo)."""
        if not config.GAMING_FEATURES_ENABLED:
            return False, False
        snapshot = self._hyprland.snapshot
        abierto = snapshot is not None and any(
            workspace.name == WORKSPACE_JUEGO and workspace.windows for workspace in snapshot.workspaces)
        return abierto, abierto and WORKSPACE_JUEGO in self._hyprland.visible_workspace_names

    def _decidir(self) -> tuple[str, str]:
        abierto, visible = self._juego()
        if not abierto:
            self._juego_a_mano = False
            self._juego_visto = float('-inf')
        elif config.POWER_GAME_MODE_ENABLED and not self._juego_a_mano:
            now = self._clock()
            if visible:
                self._juego_visto = now
            if now - self._juego_visto < _SALIR_JUEGO_SEG:
                return RENDIMIENTO, 'Juego abierto'
        if not self.activado:
            return self._perfiles.elegido or EQUILIBRADO, ''
        if self._bateria_baja:
            return AHORRO, 'Batería baja'
        return (RENDIMIENTO, 'Mucha carga') if self._exigente else (EQUILIBRADO, 'Carga normal')

    def _medir(self) -> None:
        battery = self._leer_bateria()
        self._bateria_baja = battery is not None and not battery.plugged and battery.percent <= LOW_PERCENT
        uso = self._leer_uso()
        if uso is None:
            return
        # Empieza en calma: un arranque cargado no debe disparar nada por sí solo.
        previa = _CARGA_BAJA if self._media is None else self._media
        self._media = previa + _PESO * (uso - previa)
        if self._media >= _CARGA_ALTA:
            self._exigente = True
        elif self._media <= _CARGA_BAJA:
            self._exigente = False

    # ── Aplicarlo ────────────────────────────────────────────────────────────
    def revisar(self) -> bool:
        perfil, motivo = self._decidir()
        if motivo != self.motivo:
            self.motivo = motivo
            self._on_change()
        pendiente = False
        # Sin automatismo solo se devuelve lo que se movió: si otro programa
        # cambia el perfil, no es asunto nuestro.
        if motivo or self._forzado:
            estado = self._perfiles.estado
            if perfil == estado.activo:
                self._forzado, self._fallo = bool(motivo), ''
            elif perfil in estado.disponibles and perfil != self._fallo and not self._perfiles.pide_contrasena:
                self._forzado = pendiente = True
                self._perfiles.forzar(perfil, lambda error: GLib.idle_add(self._terminado, perfil, error))
        if not self._timer and (self.activado or pendiente or self._juego()[0]):
            self._timer = GLib.timeout_add_seconds(_CADA_SEG, self._tick)
        return pendiente

    def _terminado(self, perfil: str, error: str) -> bool:
        if error:  # no insistir cada pocos segundos con algo que el equipo rechaza
            self._fallo = perfil
            print(f'shell: energía: no pude poner el perfil {perfil}: {error}')
        self.revisar()
        return False

    def _tick(self) -> bool:
        if self.activado:
            self._medir()
        pendiente = self.revisar()
        if self.activado or pendiente or self._juego()[0]:
            return True
        self._timer = 0
        return False

    def _escritorio_cambio(self, *_args) -> None:
        if not self._espera:
            self._espera = GLib.timeout_add(_ASENTAR_MS, self._asentado)

    def _asentado(self) -> bool:
        self._espera = 0
        self.revisar()
        return False

    def _ajuste_cambio(self, payload: object) -> None:
        if isinstance(payload, dict) and payload.get('key') in (AJUSTE_JUEGO, AJUSTE_AUTO, AJUSTE_FUNCIONES_JUEGO):
            if payload['key'] == AJUSTE_AUTO:
                self._exigente = False
                self._media = None
            self.revisar()
