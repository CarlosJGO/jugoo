"""Speech-to-text backends (Vosk preferred; optional fake text for tests)."""

from __future__ import annotations

import json
import os
import sys
import wave
from pathlib import Path

from ...runtime_paths import xdg_data_dir


class SttError(RuntimeError):
    """Raised when transcription cannot run."""


def default_vosk_model_path() -> Path:
    override = (os.environ.get("JUGOO_VOSK_MODEL") or "").strip()
    if override:
        return Path(override).expanduser()
    return xdg_data_dir() / "vosk" / "model-es"


def transcribe_wav(path: Path) -> str:
    """Return recognized Spanish text from a WAV file.

    Honours ``JUGOO_VOICE_FAKE_TEXT`` for tests / demos without a mic.
    """
    fake = (os.environ.get("JUGOO_VOICE_FAKE_TEXT") or "").strip()
    if fake:
        return fake

    if not path.is_file():
        raise SttError(f"No hay audio en {path}")

    _ensure_vosk_importable()
    try:
        from vosk import KaldiRecognizer, Model, SetLogLevel
    except ImportError as error:
        raise SttError(
            "Falta Vosk. En el venv del proyecto: pip install vosk "
            "y descarga el modelo ES en ~/.local/share/waybar-shell/vosk/model-es"
        ) from error

    model_path = default_vosk_model_path()
    if not model_path.is_dir():
        raise SttError(
            f"No encuentro el modelo Vosk en {model_path}. "
            "Ejecuta: bash scripts/setup-voice.sh"
        )

    SetLogLevel(-1)
    model = Model(str(model_path))
    with wave.open(str(path), "rb") as handle:
        if handle.getnchannels() != 1 or handle.getsampwidth() != 2:
            raise SttError("El audio debe ser mono PCM 16-bit.")
        rate = handle.getframerate()
        recognizer = KaldiRecognizer(model, rate)
        recognizer.SetWords(False)
        while True:
            data = handle.readframes(4000)
            if not data:
                break
            recognizer.AcceptWaveform(data)
        payload = json.loads(recognizer.FinalResult() or "{}")
    text = str(payload.get("text") or "").strip()
    return text


def _ensure_vosk_importable() -> None:
    """Allow Jugoo started with system Python to see the project/.voice venv vosk."""
    if "vosk" in sys.modules:
        return
    try:
        import vosk  # noqa: F401

        return
    except ImportError:
        pass

    candidates: list[Path] = []
    # Project .venv (dev checkout).
    project = Path(__file__).resolve().parents[3]
    for base in (
        project / ".venv",
        xdg_data_dir() / "voice-venv",
    ):
        lib = base / "lib"
        if not lib.is_dir():
            continue
        for child in lib.iterdir():
            site = child / "site-packages"
            if site.is_dir():
                candidates.append(site)
    for site in candidates:
        site_str = str(site)
        if site_str not in sys.path:
            sys.path.insert(0, site_str)
        try:
            import vosk  # noqa: F401

            return
        except ImportError:
            continue
