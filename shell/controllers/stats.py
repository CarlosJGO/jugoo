"""Periodic system reading for the bar and its memory popup (``QtMemoryPopup``)."""

from __future__ import annotations

import threading
import time

import gi

gi.require_version("GLib", "2.0")

from gi.repository import GLib

from ..config import (
    STATS_CPU_BAR_TEMP_MAX_C,
    STATS_CPU_BAR_TEMP_MIN_C,
    STATS_CPU_BAR_WIDTH,
    SYSTEM_STATS_UPDATE_INTERVAL,
)
from ..servicios.sistema.system import SystemStats, SystemStatsService, read_applications_bytes

BYTES_PER_GIB = 1024**3
# How often the memory popup recounts "Apps" while it is open.
APPLICATIONS_REFRESH_SEC = 5.0
# Keeps the thermal color perceivable when the reading sits at the bar's floor.
MIN_VISIBLE_FILL_PX = 6


class StatsController:
    """Owns the sampling timer; ``last`` is what the bar shows."""

    def __init__(
        self,
        stats_service: SystemStatsService,
        shell_window: object,
    ) -> None:
        self._service = stats_service
        self._shell_window = shell_window
        self.popup = None  # QtMemoryPopup, bound by the shell (needs the Qt host)
        self._paused = False
        self._applications_running = False
        self._applications_read_at = float("-inf")
        self.last: SystemStats = stats_service.read()
        self._timer_id = GLib.timeout_add_seconds(SYSTEM_STATS_UPDATE_INTERVAL, self._refresh)

    def close(self) -> None:
        if self._timer_id:
            GLib.source_remove(self._timer_id)
            self._timer_id = 0

    def pause(self, paused: bool) -> None:
        """Nobody sees the bar: no readings, except for the open popup."""
        if paused == self._paused:
            return
        self._paused = paused
        if not paused:
            self._refresh()

    def _refresh(self) -> bool:
        opened = self.popup is not None and self.popup.open
        if self._paused and not opened:
            return GLib.SOURCE_CONTINUE
        self.last = self._service.read()
        if opened:
            self.popup.memory = self.last.memory
            self.popup.changed()
            self._refresh_applications()
        return GLib.SOURCE_CONTINUE

    def toggle_popup(self) -> None:
        self.popup.memory = self._service.read().memory
        self._shell_window.control_center_controller.toggle_bar_popup("memory")
        if self.popup.open:
            self._refresh_applications()

    def _refresh_applications(self) -> None:
        """Recount "Apps" off the main thread; only the open popup needs it."""
        if (
            self._applications_running
            or time.monotonic() - self._applications_read_at < APPLICATIONS_REFRESH_SEC
        ):
            return
        self._applications_running = True

        def worker() -> None:
            value = None
            try:
                value = read_applications_bytes()
            finally:
                GLib.idle_add(self._apply_applications, value)

        threading.Thread(target=worker, name="stats-applications", daemon=True).start()

    def _apply_applications(self, value: int | None) -> bool:
        self._applications_running = False
        self._applications_read_at = time.monotonic()
        self.popup.applications = value
        self.popup.changed()
        return False


def gpu_tooltip(stats: SystemStats) -> str:
    gpu = stats.gpu
    name = gpu.name or "GPU"
    if not gpu.available:
        return f"{name}: sin datos"
    details = [name, f"Temperatura: {gpu.temperature_c:.0f} °C"]
    if gpu.hotspot_temperature_c is not None:
        details.append(f"Hot spot: {gpu.hotspot_temperature_c:.0f} °C")
    if gpu.vram_used_bytes is not None:
        used_gb = gpu.vram_used_bytes / BYTES_PER_GIB
        if gpu.vram_total_bytes is not None:
            details.append(f"VRAM: {used_gb:.1f} / {gpu.vram_total_bytes / BYTES_PER_GIB:.1f} GB")
        else:
            details.append(f"VRAM: {used_gb:.1f} GB")
    return "\n".join(details)


def temperature_fill(temperature_c: float | None) -> float:
    """How much of the CPU thermal bar is filled, 0 to 1."""
    if temperature_c is None:
        return 0.0
    span = STATS_CPU_BAR_TEMP_MAX_C - STATS_CPU_BAR_TEMP_MIN_C
    ratio = max(0.0, min(1.0, (temperature_c - STATS_CPU_BAR_TEMP_MIN_C) / span))
    # Whole pixels, so that invisible changes do not repaint the bar.
    return max(MIN_VISIBLE_FILL_PX, round(STATS_CPU_BAR_WIDTH * ratio)) / STATS_CPU_BAR_WIDTH
