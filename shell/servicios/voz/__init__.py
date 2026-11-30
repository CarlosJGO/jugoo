"""Voice listen: capture → STT → phrase match → Jugoo action / app launch."""

from .match import MatchResult, match_transcript
from .normalize import normalize_voice_text
from .phrases import VoiceCommand, builtin_voice_commands, build_voice_catalog
from .session import VoiceSessionResult, run_voice_session

__all__ = (
    "MatchResult",
    "VoiceCommand",
    "VoiceSessionResult",
    "builtin_voice_commands",
    "build_voice_catalog",
    "match_transcript",
    "normalize_voice_text",
    "run_voice_session",
)
