"""Laptop battery readings from /sys/class/power_supply (no extra dependencies).

On machines without a battery (desktops) ``read_battery`` returns ``None`` and the
bar hides the indicator, so the same config works on every PC.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

POWER_SUPPLY_ROOT = Path("/sys/class/power_supply")
LOW_PERCENT = 20
CRITICAL_PERCENT = 10


@dataclass(frozen=True)
class BatteryStatus:
    percent: int
    status: str  # Charging, Discharging, Full, Not charging, Unknown
    plugged: bool
    minutes_left: int | None = None
    health: int | None = None  # % de la capacidad de fábrica que conserva

    @property
    def charging(self) -> bool:
        return self.status == "Charging"


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def _read_int(path: Path) -> int | None:
    value = _read(path)
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def _is_system_battery(device: Path) -> bool:
    # Bluetooth mice/headsets also expose Battery supplies; scope=Device marks them.
    if _read(device / "type") != "Battery":
        return False
    if _read(device / "scope") == "Device":
        return False
    return _read(device / "present") != "0"


def _mains_online(root: Path) -> bool:
    try:
        devices = list(root.iterdir())
    except OSError:
        return False
    return any(
        _read(device / "type") == "Mains" and _read(device / "online") == "1"
        for device in devices
    )


def _minutes_left(device: Path, status: str) -> int | None:
    energy_now = _read_int(device / "energy_now") or _read_int(device / "charge_now")
    energy_full = _read_int(device / "energy_full") or _read_int(device / "charge_full")
    rate = _read_int(device / "power_now") or _read_int(device / "current_now")
    if not energy_now or not rate:
        return None
    if status == "Discharging":
        return round(energy_now / rate * 60)
    if status == "Charging" and energy_full and energy_full > energy_now:
        return round((energy_full - energy_now) / rate * 60)
    return None


def _health(device: Path) -> int | None:
    for kind in ("energy", "charge"):
        full = _read_int(device / f"{kind}_full")
        design = _read_int(device / f"{kind}_full_design")
        if full and design:
            return max(1, min(100, round(full * 100 / design)))
    return None


_SUPPLY_HEALTH = {
    "Good": "buena", "Overheat": "sobrecalentada", "Dead": "agotada", "Over voltage": "sobretensión",
    "Unspecified failure": "con fallos", "Cold": "fría",
}


def read_supply_health(root: Path = POWER_SUPPLY_ROOT) -> str | None:
    """Health of a desktop power supply (mains/UPS). Hardly any hardware reports it."""
    try:
        devices = sorted(root.iterdir())
    except OSError:
        return None
    for device in devices:
        if _read(device / "type") in {"Mains", "UPS"}:
            health = _SUPPLY_HEALTH.get(_read(device / "health") or "")
            if health:
                return health
    return None


def read_battery(root: Path = POWER_SUPPLY_ROOT) -> BatteryStatus | None:
    """First system battery, or ``None`` when the machine has none."""
    try:
        devices = sorted(root.iterdir())
    except OSError:
        return None
    for device in devices:
        if not _is_system_battery(device):
            continue
        percent = _read_int(device / "capacity")
        if percent is None:
            continue
        status = _read(device / "status") or "Unknown"
        plugged = status in {"Charging", "Full", "Not charging"} or _mains_online(root)
        return BatteryStatus(
            percent=max(0, min(100, percent)),
            status=status,
            plugged=plugged,
            minutes_left=_minutes_left(device, status),
            health=_health(device),
        )
    return None


def battery_icon_name(battery: BatteryStatus) -> str:
    """Standard freedesktop symbolic name (Adwaita / Qogir ship these)."""
    if battery.status == "Full" or (battery.plugged and battery.percent >= 100):
        return "battery-level-100-charged-symbolic"
    level = min(100, round(battery.percent / 10) * 10)
    if battery.charging:
        return f"battery-level-{level}-charging-symbolic"
    if battery.plugged:
        return f"battery-level-{level}-plugged-in-symbolic"
    return f"battery-level-{level}-symbolic"


def battery_visual_state(battery: BatteryStatus) -> str:
    if battery.charging or battery.plugged:
        return "charging"
    if battery.percent <= CRITICAL_PERCENT:
        return "critical"
    if battery.percent <= LOW_PERCENT:
        return "low"
    return "normal"


_STATUS_LABELS = {
    "Charging": "Cargando",
    "Discharging": "Descargando",
    "Full": "Cargada",
    "Not charging": "Conectada, sin cargar",
}


def _duration(minutes: int) -> str:
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes:02d} min" if hours else f"{minutes} min"


def status_label(battery: BatteryStatus) -> str:
    return _STATUS_LABELS.get(battery.status, "Batería")


def remaining_text(battery: BatteryStatus) -> str:
    """Estimate from the current draw; rounded because the draw jumps every second."""
    if not battery.minutes_left:
        return ""
    minutes = battery.minutes_left
    if minutes > 15:
        minutes = round(minutes / 5) * 5
    return f"Carga completa en {_duration(minutes)}" if battery.charging else f"Quedan unos {_duration(minutes)}"


def build_battery_tooltip(battery: BatteryStatus) -> str:
    text = f"Batería {battery.percent}% · {status_label(battery)}"
    if battery.minutes_left:
        text += f" · {'hasta llena' if battery.charging else 'restante'}: {_duration(battery.minutes_left)}"
    return text
