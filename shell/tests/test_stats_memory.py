from __future__ import annotations

import types

from shell.servicios.sistema.system import MemoryStats, SystemStats


def test_memory_usage_is_the_whole_system_not_apps_only() -> None:
    memory = MemoryStats(total_bytes=10_000, available_bytes=4_000)
    assert memory.used_bytes == 6_000
    assert memory.usage_percent == 60


def test_thermal_bar_fill_is_clamped_and_never_invisible() -> None:
    from shell.config import STATS_CPU_BAR_TEMP_MAX_C, STATS_CPU_BAR_TEMP_MIN_C
    from shell.controllers.stats import temperature_fill

    assert temperature_fill(None) == 0
    assert 0 < temperature_fill(STATS_CPU_BAR_TEMP_MIN_C - 20) < 0.5
    assert temperature_fill(STATS_CPU_BAR_TEMP_MAX_C + 20) == 1


def test_thermal_colors_follow_editable_thresholds() -> None:
    import shell.config as shell_config
    from shell.servicios.sistema.system import CpuStats, GpuStats

    saved = (
        shell_config.STATS_CPU_COLD_C,
        shell_config.STATS_CPU_NORMAL_C,
        shell_config.STATS_CPU_WARM_C,
        shell_config.STATS_GPU_COLD_C,
        shell_config.STATS_GPU_NORMAL_C,
        shell_config.STATS_GPU_FAN_START_C,
    )
    try:
        shell_config.STATS_CPU_COLD_C = 40
        shell_config.STATS_CPU_NORMAL_C = 60
        shell_config.STATS_CPU_WARM_C = 70
        assert CpuStats(temperature_c=40).temperature_level == "cold"
        assert CpuStats(temperature_c=41).temperature_level == "normal"
        assert CpuStats(temperature_c=70).temperature_level == "warm"
        assert CpuStats(temperature_c=71).temperature_level == "hot"

        shell_config.STATS_CPU_COLD_C = 90
        shell_config.STATS_CPU_NORMAL_C = 50
        shell_config.STATS_CPU_WARM_C = 60
        assert CpuStats(temperature_c=90).temperature_level == "cold"
        assert CpuStats(temperature_c=91).temperature_level == "hot"

        shell_config.STATS_GPU_COLD_C = 45
        shell_config.STATS_GPU_NORMAL_C = 70
        shell_config.STATS_GPU_FAN_START_C = 55
        assert GpuStats(temperature_c=45).temperature_level == "cold"
        assert GpuStats(temperature_c=71).temperature_level == "hot"
        assert GpuStats(temperature_c=54).fan_spinning is False
        assert GpuStats(temperature_c=55).fan_spinning is True
    finally:
        (
            shell_config.STATS_CPU_COLD_C,
            shell_config.STATS_CPU_NORMAL_C,
            shell_config.STATS_CPU_WARM_C,
            shell_config.STATS_GPU_COLD_C,
            shell_config.STATS_GPU_NORMAL_C,
            shell_config.STATS_GPU_FAN_START_C,
        ) = saved


def test_periodic_read_never_scans_processes(monkeypatch) -> None:
    from shell.servicios.sistema import system

    scans = []
    monkeypatch.setattr(system, "read_applications_bytes", lambda: scans.append(1))
    service = system.SystemStatsService()
    service.read()
    assert service.read().memory.total_bytes
    assert not scans


def test_applications_are_counted_off_thread_and_only_while_the_popup_is_open(monkeypatch) -> None:
    import threading
    from shell.controllers import stats as module

    class Popup:
        visible, shown = False, None
        def get_visible(self): return self.visible
        def get_title(self): return ""
        def open_for(self, _anchor, _stats): self.visible = True
        def close_popup(self): self.visible = False
        def set_applications(self, value): self.shown = value

    popup, threads, pending, clock = Popup(), [], [], [100.0]
    scanned = threading.Event()

    def scan():
        threads.append(threading.current_thread())
        return 3 * 1024**3

    def idle_add(callback, *args):
        pending.append((callback, args))
        scanned.set()

    monkeypatch.setattr(module, "read_applications_bytes", scan)
    monkeypatch.setattr(module, "GLib", types.SimpleNamespace(
        idle_add=idle_add, timeout_add_seconds=lambda *_a: 1, source_remove=lambda _i: None, SOURCE_CONTINUE=True))
    monkeypatch.setattr(module, "time", types.SimpleNamespace(monotonic=lambda: clock[0]))
    stats = module.StatsController(types.SimpleNamespace(read=SystemStats), object(), object())
    stats._popup = types.SimpleNamespace(maybe=popup, get=lambda: popup, is_visible=lambda: popup.visible)

    def finish_scan():
        assert scanned.wait(3)
        scanned.clear()
        callback, args = pending.pop()
        callback(*args)

    stats._refresh()
    assert not threads  # closed popup: no scan

    stats.toggle_popup()
    stats._refresh()  # still running: not started twice
    finish_scan()
    assert len(threads) == 1 and threads[0] is not threading.current_thread()
    assert popup.shown == 3 * 1024**3

    clock[0] += 4
    stats._refresh()
    assert len(threads) == 1
    clock[0] += 1
    stats._refresh()
    finish_scan()
    assert len(threads) == 2

    stats.toggle_popup()
    assert not popup.visible
    clock[0] += 60
    stats._refresh()
    assert len(threads) == 2
    stats.close()
