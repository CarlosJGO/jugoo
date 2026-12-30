"""Publish floating-popup spawn coordinates for Hyprland to apply at map.

A client cannot place its xdg_toplevel before map. Hyprland's static ``move`` window
rule can, if the coordinates are known first. Callers write those coordinates
here *before* ``present_popup``; Notifications never call this module.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import subprocess
import tempfile

from .window_identity import monitor_containing_point

SPAWN_STATE_NAME = "popup-spawn.json"


@dataclass(frozen=True)
class SpawnPlacement:
    title: str
    x: int
    y: int
    local_x: int
    local_y: int
    monitor: str
    width: int = 0
    height: int = 0
    no_anim: int = -1  # -1 leaves existing rules unchanged; 0/1 are explicit.

    def to_dict(self) -> dict[str, int | str]:
        placement = asdict(self)
        del placement["title"]
        return placement


def spawn_state_path() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
    return Path(runtime) / "jugoo" / SPAWN_STATE_NAME


def read_spawn_payload(path: Path | None = None) -> dict[str, object]:
    dest = path if path is not None else spawn_state_path()
    if not dest.is_file():
        return {}
    try:
        payload = json.loads(dest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, dict):
        return {}
    return payload


def write_spawn_payload(placement: SpawnPlacement, *, path: Path | None = None) -> Path:
    dest = path if path is not None else spawn_state_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    existing = read_spawn_payload(dest)
    existing[placement.title] = placement.to_dict()
    # ensure_ascii=False: Qt titles include an em dash (" — "). Lua spawn
    # parsing is literal; \u2014 escapes would never match Hyprland titles.
    encoded = json.dumps(existing, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    handle, tmp_name = tempfile.mkstemp(
        prefix="popup-spawn.",
        suffix=".json",
        dir=str(dest.parent),
    )
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as tmp_file:
            tmp_file.write(encoded)
        os.replace(tmp_name, dest)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return dest


def notify_hyprland_spawn_reload() -> None:
    """Ask Hyprland to install named ``move`` rules from the spawn file now."""
    try:
        subprocess.run(
            ["hyprctl", "eval", "jugoo_reload_popup_spawns()"],
            check=False,
            capture_output=True,
            text=True,
            timeout=1.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return


def publish_absolute_spawn(
    *,
    title: str,
    x: int,
    y: int,
    width: int,
    height: int,
    notify: bool = True,
    no_anim: bool | None = None,
) -> SpawnPlacement:
    """Publish spawn coords for a window that is about to open.

    Writes ``popup-spawn.json`` and reloads Hyprland rules *before* map so
    ``window.open_early`` can place the toplevel under the bar button.
    """
    monitor = monitor_containing_point(int(x), int(y))
    placement = SpawnPlacement(
        title=title,
        x=int(x),
        y=int(y),
        local_x=int(x) - (monitor.x if monitor else 0),
        local_y=int(y) - (monitor.y if monitor else 0),
        monitor=monitor.name if monitor else "",
        width=int(width),
        height=int(height),
        no_anim=-1 if no_anim is None else int(no_anim),
    )
    write_spawn_payload(placement)
    if notify:
        notify_hyprland_spawn_reload()
    return placement
