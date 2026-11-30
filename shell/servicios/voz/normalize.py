"""Normalize spoken Spanish for robust phrase matching."""

from __future__ import annotations

import re
import unicodedata

_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")

# Leading/trailing fillers common in short voice commands.
_FILLERS = (
    "por favor",
    "porfa",
    "oye jugoo",
    "oye",
    "eh",
    "este",
    "bueno",
    "jugoo",
    "hola jugoo",
    "hola",
)


def strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text or "")
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")


def normalize_voice_text(text: str) -> str:
    """Lowercase, strip accents/punctuation, collapse spaces, drop fillers."""
    raw = strip_accents(str(text or "")).casefold().strip()
    raw = _PUNCT_RE.sub(" ", raw)
    raw = _SPACE_RE.sub(" ", raw).strip()
    if not raw:
        return ""
    changed = True
    while changed and raw:
        changed = False
        for filler in _FILLERS:
            if raw == filler:
                return ""
            prefix = f"{filler} "
            if raw.startswith(prefix):
                raw = raw[len(prefix) :].strip()
                changed = True
            suffix = f" {filler}"
            if raw.endswith(suffix):
                raw = raw[: -len(suffix)].strip()
                changed = True
    return raw
