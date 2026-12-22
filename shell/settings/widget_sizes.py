"""Size of each bar widget: a general percentage plus the ones set by hand."""
from __future__ import annotations

import json
import math

MINIMUM, MAXIMUM, STEP = 60, 130, 5
BAR_HEIGHT = 55
_BAR_MARGIN = 4  # 51 px, the tallest widget, inside a 55 px bar

# id, name in Settings, height at 100 %.
WIDGETS = (
    ("media", "Ventana activa y música", 51),
    ("radial", "Apps ancladas", 40),
    ("cat", "Gato y descargas", 51),
    ("workspaces", "Workspaces", 44),
    ("tray", "Bandeja del sistema", 40),
    ("status", "Sonido, red, Bluetooth y batería", 51),
    ("stats", "CPU, RAM y ventilador", 40),
    ("date", "Tareas y reloj", 40),
    ("settings", "Configuración", 40),
    ("power", "Sesión", 40),
)


def manual_sizes(raw: object) -> dict[str, int]:
    """Widgets with a size of their own. Those ignore the general one."""
    try:
        data = json.loads(str(raw or "{}"))
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {key: max(MINIMUM, min(MAXIMUM, int(data[key]))) for key, _name, _height in WIDGETS
            if isinstance(data.get(key), (int, float)) and not isinstance(data[key], bool)
            and math.isfinite(data[key])}


def widget_scales(general: int, raw: object) -> dict[str, float]:
    manual = manual_sizes(raw)
    return {key: manual.get(key, general) / 100 for key, _name, _height in WIDGETS}


def bar_height(scales: dict[str, float]) -> int:
    """Grows only when an enlarged widget no longer fits; never shrinks."""
    return max(BAR_HEIGHT, *(math.ceil(height * scales[key]) + _BAR_MARGIN for key, _name, height in WIDGETS))
