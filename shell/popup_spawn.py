"""Publish floating-popup spawn coordinates for Hyprland to apply at map.

GTK cannot place an xdg_toplevel before map. Hyprland's static ``move`` window
rule can, if the coordinates are known first. Callers write those coordinates
here *before* ``present_popup``; Notifications never call this module.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import tempfile

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")

from gi.repository import Gtk

from .window_identity import (
    BarAnchor,
    MonitorRect,
    anchor_button_geometry,
    compute_popup_top_left,
    popup_window_size,
    shell_window_bottom,
)


SPAWN_STATE_NAME = "popup-spawn.json"

# Set by the Qt bar: called with (anchor, placement) when a GTK popup is about
# to open from the bar, so that its icon jumps there.
on_bar_popup = None


@dataclass(frozen=True)
class SpawnMonitor:
    name: str
    x: int
    y: int
    width: int
    height: int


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
    origin_x: int = 0
    origin_y: int = 0
    origin_w: int = 0
    origin_h: int = 0
    union_x: int = 0
    union_y: int = 0
    union_w: int = 0
    union_h: int = 0
    union_local_x: int = 0
    union_local_y: int = 0
    origin_local_x: int = 0
    origin_local_y: int = 0
    no_anim: int = -1  # -1 leaves existing rules unchanged; 0/1 are explicit.

    def to_dict(self) -> dict[str, int | str]:
        return {
            "x": self.x,
            "y": self.y,
            "local_x": self.local_x,
            "local_y": self.local_y,
            "monitor": self.monitor,
            "width": self.width,
            "height": self.height,
            "origin_x": self.origin_x,
            "origin_y": self.origin_y,
            "origin_w": self.origin_w,
            "origin_h": self.origin_h,
            "union_x": self.union_x,
            "union_y": self.union_y,
            "union_w": self.union_w,
            "union_h": self.union_h,
            "union_local_x": self.union_local_x,
            "union_local_y": self.union_local_y,
            "origin_local_x": self.origin_local_x,
            "origin_local_y": self.origin_local_y,
            "no_anim": self.no_anim,
        }

    @property
    def emerges_from_bar(self) -> bool:
        return self.origin_w >= 8 and self.origin_h >= 8


def spawn_state_path() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
    return Path(runtime) / "jugoo" / SPAWN_STATE_NAME


def monitors_from_hyprctl_payload(payload: object) -> tuple[SpawnMonitor, ...]:
    if not isinstance(payload, list):
        return ()
    monitors: list[SpawnMonitor] = []
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        try:
            monitors.append(
                SpawnMonitor(
                    name=str(entry.get("name") or ""),
                    x=int(entry["x"]),
                    y=int(entry["y"]),
                    width=int(entry["width"]),
                    height=int(entry["height"]),
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return tuple(monitors)


def monitor_containing(x: int, y: int, monitors: tuple[SpawnMonitor, ...]) -> SpawnMonitor | None:
    for monitor in monitors:
        if monitor.x <= x < monitor.x + monitor.width and monitor.y <= y < monitor.y + monitor.height:
            return monitor
    return monitors[0] if monitors else None


def placement_for_anchor(
    *,
    title: str,
    button_center_x: int,
    button_bottom: int,
    popup_width: int,
    popup_height: int,
    offset: int,
    monitors: tuple[SpawnMonitor, ...],
    fixed_top: int | None = None,
    margin: int | None = None,
    extra_y_offset: int = 0,
    origin: tuple[int, int, int, int] | None = None,
    floor_top: int | None = None,
) -> SpawnPlacement | None:
    """Top-left spawn coordinates, global and monitor-local.

    ``origin`` is the bar block that opened the popup, in the same global
    coordinates as the popup. When it is present, ``union_*`` is the rectangle
    that contains both, so the window can be born there and the card can grow
    out of the block.
    """
    monitor = monitor_containing(button_center_x, button_bottom, monitors)
    rect = None
    if monitor is not None:
        rect = MonitorRect(
            x=monitor.x,
            y=monitor.y,
            width=monitor.width,
            height=monitor.height,
        )
    left, top = compute_popup_top_left(
        button_center_x=button_center_x,
        button_bottom=button_bottom,
        popup_width=popup_width,
        popup_height=popup_height,
        offset=offset + extra_y_offset,
        fixed_top=(fixed_top + extra_y_offset) if fixed_top is not None else None,
        monitor=rect,
        margin=margin,
        floor_top=floor_top,
    )
    origin_x = origin_y = origin_w = origin_h = 0
    origin_local_x = origin_local_y = 0
    union_x = union_y = union_w = union_h = 0
    union_local_x = union_local_y = 0
    if origin is not None and origin[2] >= 8 and origin[3] >= 8:
        from .ui.bar_popup_motion import union_of

        origin_x, origin_y, origin_w, origin_h = (int(v) for v in origin)
        if monitor is None:
            origin_local_x, origin_local_y = origin_x, origin_y
        else:
            origin_local_x = origin_x - monitor.x
            origin_local_y = origin_y - monitor.y
        union_x, union_y, union_w, union_h = union_of(
            (origin_x, origin_y, origin_w, origin_h),
            (left, top, int(popup_width), int(popup_height)),
        )
        if monitor is None:
            union_local_x, union_local_y = union_x, union_y
        else:
            union_local_x = union_x - monitor.x
            union_local_y = union_y - monitor.y
    shared = dict(
        title=title,
        x=left,
        y=top,
        width=int(popup_width),
        height=int(popup_height),
        origin_x=origin_x,
        origin_y=origin_y,
        origin_w=origin_w,
        origin_h=origin_h,
        origin_local_x=origin_local_x,
        origin_local_y=origin_local_y,
        union_x=union_x,
        union_y=union_y,
        union_w=union_w,
        union_h=union_h,
        union_local_x=union_local_x,
        union_local_y=union_local_y,
    )
    if monitor is None:
        return SpawnPlacement(
            local_x=left,
            local_y=top,
            monitor="",
            **shared,
        )
    return SpawnPlacement(
        local_x=left - monitor.x,
        local_y=top - monitor.y,
        monitor=monitor.name,
        **shared,
    )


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
    """Publish spawn coords for a non-GTK window (e.g. Qt notifications).

    Writes ``popup-spawn.json`` and reloads Hyprland rules *before* map so
    ``window.open_early`` can place the toplevel under the bar button.
    """
    left = int(x)
    top = int(y)
    monitors = query_spawn_monitors()
    monitor = monitor_containing(left, top, monitors)
    if monitor is None:
        placement = SpawnPlacement(
            title=title,
            x=left,
            y=top,
            local_x=left,
            local_y=top,
            monitor="",
            width=int(width),
            height=int(height),
            no_anim=-1 if no_anim is None else int(no_anim),
        )
    else:
        placement = SpawnPlacement(
            title=title,
            x=left,
            y=top,
            local_x=left - monitor.x,
            local_y=top - monitor.y,
            monitor=monitor.name,
            width=int(width),
            height=int(height),
            no_anim=-1 if no_anim is None else int(no_anim),
        )
    write_spawn_payload(placement)
    if notify:
        notify_hyprland_spawn_reload()
    return placement


def query_spawn_monitors() -> tuple[SpawnMonitor, ...]:
    try:
        result = subprocess.run(
            ["hyprctl", "-j", "monitors"],
            check=False,
            capture_output=True,
            text=True,
            timeout=1.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ()
    if result.returncode != 0 or not result.stdout.strip():
        return ()
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        return ()
    return monitors_from_hyprctl_payload(payload)


def publish_popup_spawn(
    window: Gtk.Window,
    anchor: BarAnchor,
    *,
    title: str,
    offset: int,
    fixed_top: int | None = None,
    margin: int | None = None,
    extra_y_offset: int = 0,
    notify: bool = True,
) -> int | None:
    """Compute spawn coordinates, publish them, and return the top edge used."""
    geometry = anchor_button_geometry(anchor)
    if geometry is None:
        setattr(window, "_jugoo_bar_spawn", None)
        return None

    from .ui.bar_popup_motion import bar_motion_enabled

    popup_width, popup_height = popup_window_size(window)
    floor_top = shell_window_bottom(anchor)
    origin = None
    if (
        bar_motion_enabled()
        and geometry.width >= 8
        and geometry.height >= 8
    ):
        origin = (geometry.left, geometry.top, geometry.width, geometry.height)
    placement = placement_for_anchor(
        title=title,
        button_center_x=geometry.center_x,
        button_bottom=geometry.bottom,
        popup_width=popup_width,
        popup_height=popup_height,
        offset=offset,
        monitors=query_spawn_monitors(),
        fixed_top=fixed_top,
        margin=margin,
        extra_y_offset=extra_y_offset,
        origin=origin,
        floor_top=floor_top,
    )
    if placement is None:
        setattr(window, "_jugoo_bar_spawn", None)
        return None
    setattr(window, "_jugoo_bar_spawn", placement)
    write_spawn_payload(placement)
    if notify:
        notify_hyprland_spawn_reload()
    # An open popup publishes again when its content changes.
    if origin is not None and on_bar_popup is not None and not window.get_visible():
        on_bar_popup(anchor, placement)
    return placement.y
