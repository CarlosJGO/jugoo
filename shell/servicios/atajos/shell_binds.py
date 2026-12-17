"""Sync Jugoo shell action binds into classic ``hyprland.conf``.

Many installs use ``hyprland.conf`` (not ``hyprland.lua``). Packaging ships
``jugoo_binds.lua`` for Lua configs; this module keeps the same actions available
as a managed conf block so F-keys and multimedia binds actually load.
"""

from __future__ import annotations

import re
from pathlib import Path

from .hypr_sync import reload_hyprland
from .hyprland import default_hyprland_conf_path

MARKER_BEGIN = "# >>> jugoo-shell-binds begin"
MARKER_END = "# >>> jugoo-shell-binds end"

_BLOCK_RE = re.compile(
    re.escape(MARKER_BEGIN) + r".*?" + re.escape(MARKER_END),
    re.DOTALL,
)

# Classic Hyprland bind lines mirroring packaging/hyprland/jugoo_binds.lua
# (subset that does not fight common stock chords like SUPER+Return / SUPER+A).
# Bare F1/F2/F3 used to drive Strawberry volume and launch the player; that
# fights AidyC / AidyC-web (F1 = finalizar / facturar). System volume stays on
# XF86* / Super+F1…F5 via AidyCOS.
_SHELL_BIND_LINES: tuple[str, ...] = (
    "bind = SUPER, R, exec, jugoo action app-wheel",
    "bind = SUPER, period, exec, jugoo action emoji",
    "bind = SUPER, V, exec, jugoo action clipboard",
    "bind = SUPER, Z, exec, jugoo action settings",
    "bind = SUPER, X, exec, jugoo action control-center",
    "bind = SUPER ALT, C, exec, jugoo action session",
    "bindl = SUPER, F10, exec, jugoo action playStopMusic",
    "bindl = SUPER SHIFT, F10, exec, jugoo action media",
)


def render_shell_binds_block() -> str:
    lines = [
        MARKER_BEGIN,
        "# Managed by Jugoo (shell_binds sync / acomodador). Do not edit by hand.",
        *_SHELL_BIND_LINES,
        MARKER_END,
    ]
    return "\n".join(lines)


def sync_shell_binds_to_hypr(
    *,
    conf_path: Path | None = None,
    reload: bool = True,
) -> Path:
    """Replace/insert the managed shell-action bind block."""
    path = conf_path if conf_path is not None else default_hyprland_conf_path()
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        text = ""

    block = render_shell_binds_block()
    if _BLOCK_RE.search(text):
        updated = _BLOCK_RE.sub(block, text, count=1)
    else:
        trimmed = text.rstrip()
        updated = (trimmed + "\n\n" + block + "\n") if trimmed else (block + "\n")

    if updated != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(updated, encoding="utf-8")
        tmp.replace(path)

    if reload:
        reload_hyprland()
    return path
