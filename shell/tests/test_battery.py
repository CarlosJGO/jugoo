from __future__ import annotations

from types import SimpleNamespace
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


def test_health_compares_with_factory_capacity(tmp_path: Path) -> None:
    _supply(tmp_path, "BAT0", type="Battery", present="1", capacity="46", status="Discharging",
            energy_full="23330000", energy_full_design="37130000")
    assert read_battery(tmp_path).health == 63


def test_supply_health_is_only_shown_when_reported(tmp_path: Path) -> None:
    from shell.servicios.sistema.battery import read_supply_health

    _supply(tmp_path, "AC0", type="Mains", online="1")
    assert read_supply_health(tmp_path) is None
    _supply(tmp_path, "UPS0", type="UPS", health="Good")
    assert read_supply_health(tmp_path) == "buena"


# ── Avisos ───────────────────────────────────────────────────────────────────
class _Avisos:
    def __init__(self) -> None:
        from types import SimpleNamespace
        from shell.servicios.energia.avisos import AvisosBateria

        self.battery, self.posted, self.dismissed = None, [], []

        def post(**kwargs):
            self.posted.append(kwargs)
            return SimpleNamespace(id=len(self.posted))

        self.service = AvisosBateria(post, self.dismissed.append, lambda: self.battery)

    def at(self, percent, status="Discharging", plugged=False, minutes=None):
        self.battery = BatteryStatus(percent, status, plugged, minutes)
        self.service.revisar()
        return len(self.posted)


def test_alerts_once_per_level_and_again_after_charging() -> None:
    alerts = _Avisos()
    assert [alerts.at(p) for p in (60, 21, 20, 19, 11, 10, 9, 3)] == [0, 0, 1, 1, 1, 2, 2, 2]
    assert all(item["urgency"] == 2 for item in alerts.posted)
    assert alerts.posted[1]["expire_timeout_ms"] == 0 and "muy baja" in alerts.posted[1]["summary"]
    assert alerts.at(9, "Charging", plugged=True) == 2
    assert alerts.dismissed == [1, 2]  # el del 20 % deja paso al del 10 %, y ese al cargador
    assert alerts.at(9) == 3


def test_alert_includes_time_left_and_can_be_disabled(monkeypatch) -> None:
    from shell import config

    alerts = _Avisos()
    alerts.at(18, minutes=72)
    assert alerts.posted[0]["body"].startswith("Quedan unos 1 h 10 min. ")
    monkeypatch.setattr(config, "BATTERY_ALERTS_ENABLED", False)
    assert alerts.at(8) == 1


def test_desktops_never_watch_the_battery() -> None:
    alerts = _Avisos()
    alerts.service.start()
    assert alerts.service._source == 0 and alerts.posted == []


def test_alert_setting_only_exists_with_a_battery(monkeypatch) -> None:
    from shell.qt.host import controller
    from shell.servicios.sistema import battery
    from shell.settings.schema import build_settings_catalog

    for status, expected in ((None, False), (BatteryStatus(50, "Full", True), True)):
        monkeypatch.setattr(battery, "read_battery", lambda status=status: status)
        keys = {item.key for item in controller._available_settings(build_settings_catalog())}
        assert ("barra.battery_alerts" in keys) is expected


def test_the_cat_says_the_low_one_but_never_the_critical_one() -> None:
    alerts, said = _Avisos(), []
    alerts.service._decir = lambda topic, data, **_more: said.append((topic, data)) or SimpleNamespace(id=70)
    alerts.at(20, minutes=65)
    assert said == [("bateria_baja", {"nivel": 20, "tiempo": "1 hora y 5 minutos"})] and not alerts.posted
    assert alerts.at(10) == 1 and len(said) == 1
    alerts.at(50, plugged=True)
    alerts.service._decir = lambda *_a, **_k: None  # it cannot speak now
    assert alerts.at(20) == 2
