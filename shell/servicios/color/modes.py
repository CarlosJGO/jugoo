"""Mode names and the manual color line. No GTK."""

from __future__ import annotations

import re

from .types import ColorMode

_TOKEN = re.compile(r"^([A-Za-z_]+)\s*[:=]\s*(#[0-9A-Fa-f]{6})$")


def color_mode(value: object) -> ColorMode:
    """Unknown text is off, so a bad setting does not start a capture."""
    try:
        return ColorMode(str(value or "").strip().lower())
    except ValueError:
        return ColorMode.OFF


def parse_manual_colors(text: str) -> dict[str, str]:
    """``background=#112233, primary=#AABBCC``. A bad token is dropped."""
    found: dict[str, str] = {}
    for token in re.split(r"[\s,;]+", text.strip()):
        if not token:
            continue
        match = _TOKEN.match(token)
        if match is None:
            continue
        found[match.group(1).lower()] = match.group(2).upper()
    return found
