"""Apply a fixed Hyprland wallpaper without changing compositor configuration.

The image is pushed through hyprpaper's IPC. hyprpaper is not autostarted by the
Hyprland config (waywallen used to own the desktop), so when its socket is missing
we spawn it detached with an empty Jugoo-owned config and wait for the socket.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

_SOCKET_WAIT_S = 2.5


def _hyprpaper_socket() -> Path | None:
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    if not runtime or not signature:
        return None
    return Path(runtime) / "hypr" / signature / ".hyprpaper.sock"


def _hyprpaper_running() -> bool:
    try:
        return subprocess.run(
            ["pgrep", "-x", "hyprpaper"], capture_output=True, timeout=2,
        ).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _empty_config() -> Path:
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "jugoo"
    cache.mkdir(parents=True, exist_ok=True)
    config = cache / "hyprpaper.conf"
    # splash = false: hyprpaper no dibuja las frases de Hyprland sobre el fondo.
    content = "# Generado por Jugoo: el fondo se fija por IPC.\nsplash = false\n"
    if not config.exists() or config.read_text(encoding="utf-8") != content:
        config.write_text(content, encoding="utf-8")
    return config


def ensure_hyprpaper() -> str | None:
    """Start hyprpaper when needed. Returns an error message, or None when ready."""
    socket = _hyprpaper_socket()
    if _hyprpaper_running() and (socket is None or socket.exists()):
        return None
    if shutil.which("hyprpaper") is None:
        return "hyprpaper no está instalado (pacman -S hyprpaper)."
    if not _hyprpaper_running():
        try:
            subprocess.Popen(
                ["hyprpaper", "-c", str(_empty_config())],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as error:
            return f"No se pudo iniciar hyprpaper: {error}"
    deadline = time.monotonic() + _SOCKET_WAIT_S
    while time.monotonic() < deadline:
        if socket is None or socket.exists():
            time.sleep(0.15)  # socket file appears just before it accepts
            return None
        time.sleep(0.1)
    return "hyprpaper no respondió a tiempo."


def apply_desktop_wallpaper(path: str) -> dict[str, object]:
    """Set the image on each active monitor through the hyprpaper daemon."""
    if not path.strip():
        return {"ok": False, "error": "Elige una imagen primero."}
    image = Path(path.strip()).expanduser().resolve()
    if not image.is_file():
        return {"ok": False, "error": "No se encuentra el archivo de imagen."}
    try:
        monitors = subprocess.run(
            ["hyprctl", "-j", "monitors"], capture_output=True, text=True, timeout=3, check=True,
        )
        names = [item.get("name", "") for item in json.loads(monitors.stdout) if item.get("name")]
        if not names:
            return {"ok": False, "error": "Hyprland no reportó monitores activos."}
        error = ensure_hyprpaper()
        if error:
            return {"ok": False, "error": error}
        for monitor in names:
            result = subprocess.run(
                ["hyprctl", "hyprpaper", "wallpaper", f"{monitor},{image}"],
                capture_output=True, text=True, timeout=5,
            )
            output = (result.stdout + result.stderr).strip()
            # hyprctl may print "error: …" with exit code 0 on some versions.
            if result.returncode or output.lower().startswith("error"):
                return {"ok": False, "error": output or "hyprpaper rechazó la imagen."}
        return {"ok": True, "path": str(image)}
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return {"ok": False, "error": f"No se pudo aplicar el fondo: {error}"}
