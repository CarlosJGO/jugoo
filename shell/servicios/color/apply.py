"""Push settled border colors to Hyprland without a compositor reload."""

from __future__ import annotations

import subprocess
from collections.abc import Callable

from ...ui.theme import ThemeColors, window_border_colors

Runner = Callable[..., subprocess.CompletedProcess[bytes]]


def hypr_border_commands(colors: ThemeColors) -> list[list[str]]:
    """Keyword list matching ``export_hypr_theme``. Never includes ``reload``."""
    focused, locked, rest = window_border_colors(colors)
    accent = _hypr(colors.accent)
    secondary = _hypr(colors.secondary)
    border = _hypr(colors.border)
    active = " ".join(map(_hypr, focused)) + (" 45deg" if len(focused) == 2 else "")
    return [
        ["hyprctl", "keyword", "general:col.active_border", active],
        ["hyprctl", "keyword", "general:col.inactive_border", _hypr(rest)],
        ["hyprctl", "keyword", "group:col.border_active", _hypr(focused[0])],
        ["hyprctl", "keyword", "group:col.border_inactive", _hypr(rest)],
        ["hyprctl", "keyword", "group:col.border_locked_active", _hypr(locked)],
        ["hyprctl", "keyword", "group:col.border_locked_inactive", _hypr(rest)],
        ["hyprctl", "keyword", "group:groupbar:col.active", accent],
        ["hyprctl", "keyword", "group:groupbar:col.inactive", border],
        ["hyprctl", "keyword", "group:groupbar:col.locked_active", secondary],
        ["hyprctl", "keyword", "group:groupbar:col.locked_inactive", border],
    ]


def push_hypr_borders(colors: ThemeColors, *, run: Runner | None = None) -> bool:
    """Apply border keywords. A failed keyword does not raise."""
    runner = run or _run
    ok = True
    for command in hypr_border_commands(colors):
        try:
            result = runner(
                command,
                check=False,
                timeout=2,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except (OSError, subprocess.SubprocessError):
            ok = False
            continue
        if getattr(result, "returncode", 1) != 0:
            ok = False
    return ok


def _run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(command, **kwargs)  # type: ignore[arg-type]


def _hypr(color: str) -> str:
    return f"rgba({color[1:].lower()}ff)"
