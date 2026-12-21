"""Avisos de batería baja: uno al 20 % y otro al 10 %, por cada descarga."""
from __future__ import annotations

from typing import Callable

from gi.repository import GLib

from ... import config
from ..sistema.battery import CRITICAL_PERCENT, LOW_PERCENT, BatteryStatus, read_battery, remaining_text

_CADA_SEG = 30
_URGENTE = 2


class AvisosBateria:
    def __init__(self, post: Callable, dismiss: Callable[[int], object],
                 read: Callable[[], BatteryStatus | None] = read_battery) -> None:
        self._post, self._dismiss, self._read = post, dismiss, read
        self._nivel = 101  # último nivel avisado en esta descarga
        self._aviso: int | None = None
        self._source = 0

    def start(self) -> None:
        if self._read() is None:  # equipo de mesa: nada que vigilar
            return
        self.revisar()
        self._source = GLib.timeout_add_seconds(_CADA_SEG, self.revisar)

    def close(self) -> None:
        if self._source:
            GLib.source_remove(self._source)
            self._source = 0

    def revisar(self) -> bool:
        battery = self._read()
        if battery is None:
            return True
        if battery.plugged or battery.percent > LOW_PERCENT:
            self._nivel = 101
            self._quitar()
        elif config.BATTERY_ALERTS_ENABLED:
            nivel = CRITICAL_PERCENT if battery.percent <= CRITICAL_PERCENT else LOW_PERCENT
            if nivel < self._nivel:
                self._nivel = nivel
                self._avisar(battery, critica=nivel == CRITICAL_PERCENT)
        return True

    def _quitar(self) -> None:
        if self._aviso is not None:
            self._dismiss(self._aviso)
            self._aviso = None

    def _avisar(self, battery: BatteryStatus, *, critica: bool) -> None:
        self._quitar()
        remaining = remaining_text(battery)
        body = f'{remaining}. ' if remaining else ''
        body += 'Guarda tu trabajo y conecta el cargador.' if critica else 'Conecta el cargador cuando puedas.'
        snapshot = self._post(
            app_name='Jugoo', app_icon='battery-caution-symbolic', body=body, urgency=_URGENTE,
            summary=f"Batería {'muy baja' if critica else 'baja'}: {battery.percent} %",
            # El del 10 % se queda hasta que lo cierres o conectes el cargador.
            expire_timeout_ms=0 if critica else config.NOTIFICATIONS_CRITICAL_TIMEOUT_MS)
        self._aviso = getattr(snapshot, 'id', None)
