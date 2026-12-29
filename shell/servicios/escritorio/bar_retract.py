"""Pure geometry for retracting the top bar away from floating windows."""

from __future__ import annotations

from typing import Sequence

from ...models import FloatingClient


def compute_bar_retract_px(
    *,
    bar_top: int,
    bar_height: int,
    bar_left: int,
    bar_width: int,
    gap_px: int,
    clients: Sequence[FloatingClient],
    ignore_classes: Sequence[str] = (),
) -> int:
    """Return how many pixels to pull the bar upward (0 … bar_height).

    A floating window whose top edge enters the bar strip causes the bar to
    retract just enough that the visible bar bottom clears that top edge
    (minus ``gap_px``). Pushing the window fully into the strip retracts the
    whole bar.
    """
    if bar_height <= 0 or bar_width <= 0:
        return 0

    bar_bottom = bar_top + bar_height
    bar_right = bar_left + bar_width
    ignored = {str(name).casefold() for name in ignore_classes if str(name).strip()}
    gap = max(0, int(gap_px))
    needed = 0

    for client in clients:
        if client.width <= 0 or client.height <= 0:
            continue
        if int(client.fullscreen or 0) != 0:
            continue
        if client.app_class.casefold() in ignored:
            continue

        client_right = client.x + client.width
        client_bottom = client.y + client.height
        if client_right <= bar_left or client.x >= bar_right:
            continue
        if client_bottom <= bar_top or client.y >= bar_bottom:
            continue

        # Clear the window's top edge with a small breathing gap.
        clear_y = client.y - gap
        retract = bar_bottom - clear_y
        if retract > needed:
            needed = retract

    if needed <= 0:
        return 0
    return min(int(needed), bar_height)


# Hyprland ``fullscreen`` is a bit mask: 1 = maximize (respects the bar's
# reserved zone), 2 = real fullscreen (covers the bar).
_FULLSCREEN_BIT = 2


# Hyprland 0.57 gives numeric ids only to numbered workspaces; named and special
# ones are told apart by name.
WorkspaceKey = int | str


def _workspace_key(workspace: dict) -> WorkspaceKey | None:
    try:
        workspace_id = int(workspace.get("id"))
    except (TypeError, ValueError):
        return str(workspace.get("name") or "") or None
    return workspace_id or None


def fullscreen_workspace_ids(raw_clients: object) -> frozenset[WorkspaceKey]:
    """Workspaces holding a mapped client in real (not maximize) fullscreen."""
    ids: set[WorkspaceKey] = set()
    if not isinstance(raw_clients, list):
        return frozenset()
    for item in raw_clients:
        if not isinstance(item, dict):
            continue
        if not bool(item.get("mapped", True)) or bool(item.get("hidden", False)):
            continue
        try:
            mode = int(item.get("fullscreen", 0) or 0)
        except (TypeError, ValueError):
            continue
        if not mode & _FULLSCREEN_BIT:
            continue
        key = _workspace_key(item.get("workspace") or {})
        if key is not None:
            ids.add(key)
    return frozenset(ids)


def visible_workspace_by_monitor(raw_monitors: object) -> dict[str, WorkspaceKey]:
    """Monitor name -> workspace shown on it (an open special workspace wins)."""
    shown: dict[str, WorkspaceKey] = {}
    if not isinstance(raw_monitors, list):
        return shown
    for item in raw_monitors:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "")
        if not name:
            continue
        special = item.get("specialWorkspace") or {}
        active = item.get("activeWorkspace") or {}
        for workspace in (special, active):
            key = _workspace_key(workspace)
            if key is not None and (workspace is active or workspace.get("name")):
                shown[name] = key
                break
    return shown


def active_workspace_names(raw_monitors: object) -> dict[str, str]:
    """Monitor name -> its regular workspace's name, even under an open special one."""
    if not isinstance(raw_monitors, list):
        return {}
    return {
        str(item["name"]): str((item.get("activeWorkspace") or {}).get("name") or "")
        for item in raw_monitors
        if isinstance(item, dict) and item.get("name")
    }


def focused_workspace_id(raw_monitors: object) -> int | None:
    """What ``activeworkspace`` would answer (0: it has no number); None if no monitor has the focus."""
    if not isinstance(raw_monitors, list):
        return None
    for item in raw_monitors:
        if isinstance(item, dict) and item.get("focused"):
            return int((item.get("activeWorkspace") or {}).get("id") or 0)
    return None


def visible_special_names(raw_monitors: object) -> tuple[str, ...]:
    """Special workspaces open over some monitor."""
    if not isinstance(raw_monitors, list):
        return ()
    names = ((item.get("specialWorkspace") or {}).get("name") for item in raw_monitors if isinstance(item, dict))
    return tuple(str(name) for name in names if name)


def monitor_workspace_name(monitor_name: str, names: dict[str, str]) -> str:
    """Workspace name on the bar's monitor; a single output needs no monitor name."""
    if not monitor_name and len(names) == 1:
        return next(iter(names.values()))
    return names.get(monitor_name, "")


def monitor_has_fullscreen(
    monitor_name: str,
    shown: dict[str, WorkspaceKey],
    fullscreen_ids: frozenset[WorkspaceKey],
) -> bool:
    """Whether the bar's monitor currently shows a fullscreen window.

    With an unknown bar monitor and a single output, that output is used.
    """
    if monitor_name in shown:
        return shown[monitor_name] in fullscreen_ids
    if not monitor_name and len(shown) == 1:
        return next(iter(shown.values())) in fullscreen_ids
    return False
