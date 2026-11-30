"""Orchestrate one push-to-talk voice session (no GTK)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .match import MatchResult, match_transcript
from .phrases import VoiceCommand, build_voice_catalog
from .record import RecordError, record_microphone, voice_audio_path
from .stt import SttError, transcribe_wav

CancelCheck = Callable[[], bool]
StatusCallback = Callable[[str], None]


@dataclass(frozen=True, slots=True)
class VoiceSessionResult:
    ok: bool
    transcript: str = ""
    match: MatchResult | None = None
    error: str = ""
    cancelled: bool = False


def run_voice_session(
    *,
    seconds: float = 4.0,
    commands: tuple[VoiceCommand, ...] | None = None,
    cancel_check: CancelCheck | None = None,
    on_status: StatusCallback | None = None,
    audio_path: Path | None = None,
    transcribe=None,
    record=None,
) -> VoiceSessionResult:
    """Record → STT → match. Inject ``transcribe`` / ``record`` in tests."""
    catalog = commands if commands is not None else build_voice_catalog()
    path = audio_path if audio_path is not None else voice_audio_path()
    record_fn = record if record is not None else record_microphone
    transcribe_fn = transcribe if transcribe is not None else transcribe_wav

    def _status(value: str) -> None:
        if on_status is not None:
            on_status(value)

    _status("listening")
    try:
        record_fn(path, seconds=seconds, cancel_check=cancel_check)
    except RecordError as error:
        message = str(error)
        if message == "cancelled" or (cancel_check is not None and cancel_check()):
            return VoiceSessionResult(ok=False, cancelled=True, error="cancelado")
        return VoiceSessionResult(ok=False, error=message)

    if cancel_check is not None and cancel_check():
        return VoiceSessionResult(ok=False, cancelled=True, error="cancelado")

    _status("processing")
    try:
        transcript = str(transcribe_fn(path) or "").strip()
    except SttError as error:
        return VoiceSessionResult(ok=False, error=str(error))
    except Exception as error:  # noqa: BLE001
        return VoiceSessionResult(ok=False, error=f"STT falló: {error}")

    if cancel_check is not None and cancel_check():
        return VoiceSessionResult(ok=False, cancelled=True, transcript=transcript)

    if not transcript:
        return VoiceSessionResult(
            ok=False,
            transcript="",
            error="No te escuché. Prueba de nuevo cerca del micrófono.",
        )

    matched = match_transcript(transcript, catalog)
    if matched is None:
        return VoiceSessionResult(
            ok=False,
            transcript=transcript,
            error=(
                f"Escuché «{transcript}», pero no hay un atajo para eso. "
                "Prueba: abre el navegador."
            ),
        )
    return VoiceSessionResult(ok=True, transcript=transcript, match=matched)
