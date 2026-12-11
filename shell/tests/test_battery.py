from __future__ import annotations

from pathlib import Path

from shell.servicios.sistema.battery import (
    BatteryStatus,
    battery_icon_name,
    battery_visual_state,
    build_battery_tooltip,
    read_battery,
)


def _supply(root: Path, name: str, **files: str) -> None:
    device = root / name
    device.mkdir(parents=True)
    for key, value in files.items():
        (device / key).write_text(value + "\n")


def test_no_battery_returns_none(tmp_path: Path) -> None:
    _supply(tmp_path, "AC0", type="Mains", online="1")
    assert read_battery(tmp_path) is None


def test_missing_root_returns_none(tmp_path: Path) -> None:
    assert read_battery(tmp_path / "missing") is None


def test_reads_discharging_battery(tmp_path: Path) -> None:
    _supply(tmp_path, "AC0", type="Mains", online="0")
    _supply(
        tmp_path, "BAT0", type="Battery", present="1", capacity="60", status="Discharging",
        energy_now="13933000", energy_full="23181000", power_now="3948000",
    )
    battery = read_battery(tmp_path)
    assert battery == BatteryStatus(percent=60, status="Discharging", plugged=False, minutes_left=212)
    assert battery_icon_name(battery) == "battery-level-60-symbolic"
    assert battery_visual_state(battery) == "normal"
    assert build_battery_tooltip(battery) == "Batería 60% · Descargando · restante: 3 h 32 min"


def test_ignores_peripheral_batteries(tmp_path: Path) -> None:
    _supply(tmp_path, "hidpp_battery_0", type="Battery", scope="Device", capacity="90", status="Discharging")
    assert read_battery(tmp_path) is None


def test_icons_and_states() -> None:
    charging = BatteryStatus(percent=47, status="Charging", plugged=True)
    assert battery_icon_name(charging) == "battery-level-50-charging-symbolic"
    assert battery_visual_state(charging) == "charging"
    full = BatteryStatus(percent=100, status="Full", plugged=True)
    assert battery_icon_name(full) == "battery-level-100-charged-symbolic"
    low = BatteryStatus(percent=15, status="Discharging", plugged=False)
    assert battery_visual_state(low) == "low"
    critical = BatteryStatus(percent=4, status="Discharging", plugged=False)
    assert battery_icon_name(critical) == "battery-level-0-symbolic"
    assert battery_visual_state(critical) == "critical"
