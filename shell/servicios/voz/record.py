"""Microphone capture via PipeWire ``pw-record`` (16-bit mono 16 kHz WAV)."""

from __future__ import annotations

import os
import shutil
import subprocess
import wave
from pathlib import Path

from ...runtime_paths import xdg_runtime_dir

_DEFAULT_SECONDS = 4.0
_SAMPLE_RATE = 16_000
_CHANNELS = 1
_SAMPLE_WIDTH = 2  # s16le


class RecordError(RuntimeError):
    """Raised when microphone capture fails."""


def voice_audio_path() -> Path:
    root = xdg_runtime_dir()
    root.mkdir(parents=True, exist_ok=True)
    return root / "voice-listen.wav"


def record_microphone(
    path: Path | None = None,
    *,
    seconds: float = _DEFAULT_SECONDS,
    cancel_check=None,
) -> Path:
    """Record ``seconds`` of mono 16 kHz audio to ``path``.

    ``cancel_check`` is an optional callable returning True to abort early.
    """
    destination = path if path is not None else voice_audio_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        try:
            destination.unlink()
        except OSError:
            pass

    duration = max(0.8, float(seconds))
    recorder = shutil.which("pw-record")
    if recorder:
        return _record_pw(recorder, destination, duration, cancel_check)
    arecord = shutil.which("arecord")
    if arecord:
        return _record_arecord(arecord, destination, duration, cancel_check)
    raise RecordError(
        "No encontré pw-record ni arecord. Instala pipewire-bin o alsa-utils."
    )


def _record_pw(
    binary: str,
    destination: Path,
    seconds: float,
    cancel_check,
) -> Path:
    # Raw s16le → wrap as WAV ourselves so STT backends get a standard file.
    raw_path = destination.with_suffix(".raw")
    command = [
        binary,
        "--format=s16",
        f"--rate={_SAMPLE_RATE}",
        f"--channels={_CHANNELS}",
        str(raw_path),
    ]
    try:
        _run_timed(command, seconds, cancel_check)
        _raw_to_wav(raw_path, destination)
    finally:
        try:
            raw_path.unlink(missing_ok=True)
        except TypeError:
            # Python <3.8 style; we are on 3.13 but keep safe.
            if raw_path.exists():
                raw_path.unlink()
        except OSError:
            pass
    if not destination.is_file() or destination.stat().st_size < 64:
        raise RecordError("La grabación quedó vacía. Revisa el micrófono.")
    return destination


def _record_arecord(
    binary: str,
    destination: Path,
    seconds: float,
    cancel_check,
) -> Path:
    command = [
        binary,
        "-q",
        "-f",
        "S16_LE",
        "-r",
        str(_SAMPLE_RATE),
        "-c",
        str(_CHANNELS),
        "-d",
        str(max(1, int(round(seconds)))),
        str(destination),
    ]
    _run_timed(command, seconds + 0.5, cancel_check)
    if not destination.is_file() or destination.stat().st_size < 64:
        raise RecordError("La grabación quedó vacía. Revisa el micrófono.")
    return destination


def _run_timed(command: list[str], seconds: float, cancel_check) -> None:
    env = os.environ.copy()
    try:
        proc = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            env=env,
        )
    except OSError as error:
        raise RecordError(f"No pude iniciar la grabación: {error}") from error

    deadline = seconds
    # Poll in short slices so cancel_check can abort.
    import time

    started = time.monotonic()
    while True:
        if cancel_check is not None and cancel_check():
            _terminate(proc)
            raise RecordError("cancelled")
        code = proc.poll()
        if code is not None:
            if code != 0 and cancel_check is not None and cancel_check():
                raise RecordError("cancelled")
            # pw-record keeps going until killed; arecord exits on -d.
            if code not in (0, None) and time.monotonic() - started < 0.3:
                err = (proc.stderr.read() if proc.stderr else b"") or b""
                text = err.decode("utf-8", errors="replace").strip()
                raise RecordError(text or f"Grabación falló (código {code}).")
            break
        if time.monotonic() - started >= deadline:
            _terminate(proc)
            break
        time.sleep(0.05)


def _terminate(proc: subprocess.Popen) -> None:
    try:
        proc.terminate()
        try:
            proc.wait(timeout=1.5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=1.0)
    except Exception:
        pass


def _raw_to_wav(raw_path: Path, wav_path: Path) -> None:
    data = raw_path.read_bytes()
    if not data:
        raise RecordError("La grabación quedó vacía. Revisa el micrófono.")
    with wave.open(str(wav_path), "wb") as handle:
        handle.setnchannels(_CHANNELS)
        handle.setsampwidth(_SAMPLE_WIDTH)
        handle.setframerate(_SAMPLE_RATE)
        handle.writeframes(data)
