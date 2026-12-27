"""Size of each bar widget: a general percentage plus the ones set by hand."""
from __future__ import annotations

import json
import math

MINIMUM, MAXIMUM, STEP = 60, 130, 5
BAR_MINIMUM, BAR_MAXIMUM = 30, 80

# id, name in Settings, least bar height it needs at 100 %. Media, status and
# workspaces are drawn taller, but give that extra up in a shorter bar. The cat
# is a flat drawing on the lower edge: most of its box is empty.
WIDGETS = (
    ("media", "Ventana activa y música", 40),
    ("radial", "Apps ancladas", 40),
    ("cat", "Mascota y descargas", 30),
    ("workspaces", "Workspaces", 40),
    ("tray", "Bandeja del sistema", 40),
    ("status", "Sonido, red y Bluetooth", 40),
    ("stats", "CPU, RAM y ventilador", 40),
    ("date", "Tareas y reloj", 40),
    ("settings", "Configuración", 40),
    ("power", "Sesión y batería", 40),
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


def bar_height(chosen: int, scales: dict[str, float]) -> int:
    """The height set by the user, or more if some widget does not fit in it."""
    return max(int(chosen), *(math.ceil(round(height * scales[key], 3)) for key, _name, height in WIDGETS))
