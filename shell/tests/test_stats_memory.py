from __future__ import annotations

import sys
import types

cairo_module = types.ModuleType("cairo")
cairo_module.Operator = types.SimpleNamespace(CLEAR="CLEAR", OVER="OVER")
cairo_module.Context = object
sys.modules.setdefault("cairo", cairo_module)

gi_module = types.ModuleType("gi")
gi_module.require_version = lambda *args, **kwargs: None
sys.modules.setdefault("gi", gi_module)

repository_module = types.ModuleType("gi.repository")


class _DummyStyleContext:
    def add_class(self, *_args, **_kwargs) -> None:
        return None


class _DummyWidget:
    def __init__(self, *args, **kwargs) -> None:
        self._text = kwargs.get("label", "")

    def get_style_context(self) -> _DummyStyleContext:
        return _DummyStyleContext()

    def set_size_request(self, *_args, **_kwargs) -> None:
        return None

    def pack_start(self, *_args, **_kwargs) -> None:
        return None

    def add(self, *_args, **_kwargs) -> None:
        return None

    def connect(self, *_args, **_kwargs) -> None:
        return None

    def add_events(self, *_args, **_kwargs) -> None:
        return None

    def set_visible_window(self, *_args, **_kwargs) -> None:
        return None

    def set_hexpand(self, *_args, **_kwargs) -> None:
        return None

    def set_halign(self, *_args, **_kwargs) -> None:
        return None

    def set_valign(self, *_args, **_kwargs) -> None:
        return None

    def get_allocation(self):
        return types.SimpleNamespace(width=0, height=0)

    def set_name(self, *_args, **_kwargs) -> None:
        return None

    def set_text(self, value: str) -> None:
        self._text = value

    def get_text(self) -> str:
        return self._text

    @staticmethod
    def get_default():
        return None


class _DummyLabel(_DummyWidget):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.text = kwargs.get("label", args[0] if args else "")

    def set_text(self, text: str) -> None:
        self.text = text


class _DummyBox(_DummyWidget):
    pass


class _DummyWindow(_DummyWidget):
    pass


class _DummyEventBox(_DummyWidget):
    pass


class _DummyOverlay(_DummyWidget):
    def add_overlay(self, *_args, **_kwargs) -> None:
        return None


class _DummyDrawingArea(_DummyWidget):
    pass


repository_module.Gdk = types.SimpleNamespace(
    EventMask=types.SimpleNamespace(BUTTON_PRESS_MASK=1),
    WindowTypeHint=types.SimpleNamespace(UTILITY=1, NOTIFICATION=2),
)
repository_module.GLib = types.SimpleNamespace(
    SOURCE_CONTINUE=True,
    timeout_add_seconds=lambda *args, **kwargs: None,
    idle_add=lambda *args, **kwargs: 0,
    source_remove=lambda *args, **kwargs: None,
)
repository_module.Gio = types.SimpleNamespace()
repository_module.Gtk = types.SimpleNamespace(
    Window=_DummyWindow,
    Widget=_DummyWidget,
    Box=_DummyBox,
    Label=_DummyLabel,
    EventBox=_DummyEventBox,
    Overlay=_DummyOverlay,
    DrawingArea=_DummyDrawingArea,
    Orientation=types.SimpleNamespace(VERTICAL="vertical", HORIZONTAL="horizontal"),
    Align=types.SimpleNamespace(CENTER="center"),
    WindowType=types.SimpleNamespace(TOPLEVEL=1),
    Application=types.SimpleNamespace(get_default=lambda: None),
)
repository_module.__getattr__ = lambda name: types.SimpleNamespace()
sys.modules.setdefault("gi.repository", repository_module)

from shell.servicios.sistema.system import MemoryStats, SystemStats
from shell.widgets.barra.stats import StatsWidget


class _TestLabel:
    def __init__(self) -> None:
        self.text = None

    def set_text(self, text: str) -> None:
        self.text = text


def test_stats_widget_uses_total_system_ram_usage_not_app_only() -> None:
    widget = object.__new__(StatsWidget)
    widget._memory_percent_label = _TestLabel()
    widget._memory_value_label = _TestLabel()
    widget._popup = type("Popup", (), {"maybe": None})()

    stats = SystemStats(
        memory=MemoryStats(
            total_bytes=10_000,
            available_bytes=4_000,
        )
    )

    widget._update_memory(stats)

    assert widget._memory_percent_label.text == "RAM 60%"
    assert widget._memory_value_label.text == "6 KB"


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
    from shell.widgets.barra import stats as module

    class Popup:
        visible, shown = False, None
        def get_visible(self): return self.visible
        def open_for(self, _anchor, _stats): self.visible = True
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
    monkeypatch.setattr(module, "GLib", types.SimpleNamespace(idle_add=idle_add))
    monkeypatch.setattr(module, "time", types.SimpleNamespace(monotonic=lambda: clock[0]))
    widget = object.__new__(StatsWidget)
    widget._memory_percent_label, widget._memory_value_label = _TestLabel(), _TestLabel()
    widget._memory_section, widget._timer_id = None, 1
    widget._popup = types.SimpleNamespace(maybe=popup, get=lambda: popup)
    widget._stats_service = types.SimpleNamespace(read=SystemStats)
    widget._applications_running, widget._applications_read_at = False, float("-inf")

    def finish_scan():
        assert scanned.wait(3)
        scanned.clear()
        callback, args = pending.pop()
        callback(*args)

    widget._update_memory(SystemStats())
    assert not threads  # closed popup: no scan

    widget._on_memory_press(None, types.SimpleNamespace(button=1))
    widget._update_memory(SystemStats())  # still running: not started twice
    finish_scan()
    assert len(threads) == 1 and threads[0] is not threading.current_thread()
    assert popup.shown == 3 * 1024**3

    clock[0] += 4
    widget._update_memory(SystemStats())
    assert len(threads) == 1
    clock[0] += 1
    widget._update_memory(SystemStats())
    finish_scan()
    assert len(threads) == 2

    popup.visible = False
    clock[0] += 60
    widget._update_memory(SystemStats())
    assert len(threads) == 2


if __name__ == "__main__":
    test_stats_widget_uses_total_system_ram_usage_not_app_only()
    test_thermal_colors_follow_editable_thresholds()
    print("stats memory tests OK")
