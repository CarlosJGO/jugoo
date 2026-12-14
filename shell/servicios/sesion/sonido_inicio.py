"""Play the login sound once per user session.

The sound is fixed in code (``shell/assets/sonido_inicio.wav``): to change it,
replace that file. The UI only toggles it (``general.sonido_inicio_sesion``).

"Once per session" uses a marker in ``$XDG_RUNTIME_DIR/jugoo``, which systemd
clears on logout/reboot, so restarting the shell (``shellr``) stays silent.
"""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
from pathlib import Path

from ...identity import assets_dir
from . import claim_session

SETTING_KEY = "general.sonido_inicio_sesion"
SOUND_FILE = "sonido_inicio.wav"
_DELAY_SEC = 1.5
_ATTEMPTS = 3
_RETRY_GAP_SEC = 1.0
_TIMEOUT_SEC = 15


def sound_path() -> Path:
    return assets_dir() / SOUND_FILE


def _playback_commands(path: Path) -> list[list[str]]:
    commands = (
        ["pw-play", "--volume", "0.8", str(path)],
        ["paplay", str(path)],
        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "error", "-i", str(path)],
    )
    return [command for command in commands if shutil.which(command[0])]


def _play(path: Path, *, delay: float) -> None:
    time.sleep(delay)
    commands = _playback_commands(path)
    if not commands:
        print("shell: sonido de inicio: no hay reproductor (pw-play, paplay, ffplay)")
        return
    # Right after login PipeWire may still be starting: retry a few times.
    for attempt in range(_ATTEMPTS):
        for command in commands:
            try:
                subprocess.run(command, check=True, capture_output=True, timeout=_TIMEOUT_SEC)
                return
            except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                continue
        if attempt + 1 < _ATTEMPTS:
            time.sleep(_RETRY_GAP_SEC)
    print("shell: sonido de inicio: no se pudo reproducir")


def play_login_sound_once(enabled: bool, *, delay: float = _DELAY_SEC) -> bool:
    """Start playback in the background if enabled and not yet played this session."""
    # Claim the session even when disabled: switching it on later and
    # restarting the shell must not play it in the middle of the session.
    if not claim_session("sonido-inicio") or not enabled:
        return False
    path = sound_path()
    if not path.is_file():
        print(f"shell: sonido de inicio: falta {path}")
        return False
    threading.Thread(target=_play, args=(path,), kwargs={"delay": delay}, name="jugoo-sonido-inicio", daemon=True).start()
    return True
