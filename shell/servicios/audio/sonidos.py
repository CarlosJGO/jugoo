"""User-selectable Jugoo sounds: which file to play, and a preview for Settings."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
import threading

from ...identity import assets_dir


@dataclass(frozen=True)
class SoundSlot:
    asset: str
    volume: float
    # Longer files are cut here, in the preview as in the real thing.
    max_seconds: float


NOTIFICATION_SOUND_KEY = "multimedia.notification_sound_path"
STARTUP_SOUND_KEY = "multimedia.startup_sound_path"

SOUND_SLOTS: dict[str, SoundSlot] = {
    NOTIFICATION_SOUND_KEY: SoundSlot("notification.ogg", 0.55, 5.0),
    STARTUP_SOUND_KEY: SoundSlot("sonido_inicio.wav", 0.8, 15.0),
}


def sound_file(key: str, chosen: object = "") -> Path:
    """The chosen file, or Jugoo's own sound when unset or no longer there."""
    text = str(chosen or "").strip()
    if text:
        path = Path(text).expanduser()
        if path.is_file():
            return path
    return assets_dir() / SOUND_SLOTS[key].asset


def playback_commands(path: Path, volume: float) -> list[list[str]]:
    """Installed players, in order of preference (ffplay covers what the others cannot decode)."""
    commands = (
        ["pw-play", "--volume", str(volume), str(path)],
        ["paplay", "--volume", str(round(65536 * volume)), str(path)],
        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "error", "-volume", str(round(100 * volume)), "-i", str(path)],
    )
    return [command for command in commands if shutil.which(command[0])]


class SoundPreview:
    """Plays one sound at a time; a new preview replaces the one still playing."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._process: subprocess.Popen | None = None
        self._generation = 0

    def play(self, key: str, chosen: object) -> None:
        slot = SOUND_SLOTS[key]
        path = sound_file(key, chosen)
        with self._lock:
            self._generation += 1
            generation = self._generation
            if self._process is not None:
                self._process.terminate()
                self._process = None
        threading.Thread(
            target=self._run,
            args=(playback_commands(path, slot.volume), slot.max_seconds, generation),
            name="jugoo-sound-preview",
            daemon=True,
        ).start()

    def _run(self, commands: list[list[str]], max_seconds: float, generation: int) -> None:
        for command in commands:
            with self._lock:
                if generation != self._generation:
                    return
                try:
                    process = subprocess.Popen(
                        command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                except OSError:
                    continue
                self._process = process
            try:
                code = process.wait(timeout=max_seconds)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait()
                code = 0
            with self._lock:
                if self._process is process:
                    self._process = None
            if code == 0:
                return
        print("shell: sonidos: no se pudo reproducir la vista previa")
