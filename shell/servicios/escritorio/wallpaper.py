"""Apply a fixed Hyprland wallpaper without changing compositor configuration."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


def apply_desktop_wallpaper(path: str) -> dict[str, object]:
    """Set the image on each active monitor through the running hyprpaper daemon."""
    image = Path(path).expanduser().resolve()
    if not image.is_file():
        return {"ok": False, "error": "No se encuentra el archivo de imagen."}
    try:
        monitors = subprocess.run(
            ["hyprctl", "-j", "monitors"], capture_output=True, text=True, timeout=5, check=True,
        )
        names = [item.get("name", "") for item in json.loads(monitors.stdout) if item.get("name")]
        if not names:
            return {"ok": False, "error": "Hyprland no reportó monitores activos."}
        for monitor in names:
            result = subprocess.run(
                ["hyprctl", "hyprpaper", "wallpaper", f"{monitor},{image}"],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode:
                return {"ok": False, "error": result.stderr.strip() or result.stdout.strip() or "hyprpaper rechazó la imagen."}
        return {"ok": True, "path": str(image)}
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return {"ok": False, "error": f"No se pudo aplicar el fondo: {error}"}
