"""Match a transcript against the voice command catalog."""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher

from .normalize import normalize_voice_text
from .phrases import VoiceCommand, build_voice_catalog

# Accept fuzzy matches at/above this ratio when no exact containment hit.
_MIN_FUZZY_RATIO = 0.78


@dataclass(frozen=True, slots=True)
class MatchResult:
    command: VoiceCommand
    phrase: str
    score: float
    transcript: str


def match_transcript(
    transcript: str,
    commands: tuple[VoiceCommand, ...] | None = None,
    *,
    min_fuzzy: float = _MIN_FUZZY_RATIO,
) -> MatchResult | None:
    """Return the best matching command, or ``None`` if nothing is confident."""
    cleaned = normalize_voice_text(transcript)
    if not cleaned:
        return None
    catalog = commands if commands is not None else build_voice_catalog()
    best: MatchResult | None = None

    for command in catalog:
        for phrase in command.normalized_phrases:
            score = _score_pair(cleaned, phrase)
            if score <= 0:
                continue
            if best is None or score > best.score:
                best = MatchResult(
                    command=command,
                    phrase=phrase,
                    score=score,
                    transcript=cleaned,
                )

    if best is None:
        return None
    if best.score >= 1.0:
        return best
    if best.score >= min_fuzzy:
        return best
    return None


def _score_pair(transcript: str, phrase: str) -> float:
    if not transcript or not phrase:
        return 0.0
    if transcript == phrase:
        return 1.0
    # Prefer containment of the full phrase in what was heard.
    if phrase in transcript:
        # Longer phrase relative to transcript → stronger.
        return 0.95 + 0.04 * (len(phrase) / max(len(transcript), 1))
    if transcript in phrase and len(transcript) >= 8:
        return 0.9
    # Token overlap for mild STT noise.
    t_tokens = set(transcript.split())
    p_tokens = set(phrase.split())
    if t_tokens and p_tokens and t_tokens == p_tokens:
        return 0.98
    if t_tokens and p_tokens and p_tokens.issubset(t_tokens):
        return 0.92
    ratio = SequenceMatcher(None, transcript, phrase).ratio()
    return ratio
