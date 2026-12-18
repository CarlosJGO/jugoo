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


def step_retract_px(
    *,
    current: float,
    target: float,
    rate: float = 0.42,
    min_step: float = 2.0,
) -> float:
    """Ease ``current`` toward ``target`` for a soft retract animation.

    The defaults are quick enough to follow a dragged window; a lower ``rate``
    gives the slower glide used when the bar hides/returns for fullscreen.
    """
    delta = float(target) - float(current)
    if abs(delta) < 0.5:
        return float(target)
    # Never stalls near the end thanks to ``min_step``.
    step = max(float(min_step), abs(delta) * float(rate))
    if delta > 0:
        return min(float(target), float(current) + step)
    return max(float(target), float(current) - step)


# Hyprland ``fullscreen`` is a bit mask: 1 = maximize (respects the bar's
# reserved zone), 2 = real fullscreen (covers the bar).
_FULLSCREEN_BIT = 2


def fullscreen_workspace_ids(raw_clients: object) -> frozenset[int]:
    """Workspaces holding a mapped client in real (not maximize) fullscreen."""
    ids: set[int] = set()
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
        workspace = item.get("workspace") or {}
        try:
            ids.add(int(workspace.get("id")))
        except (TypeError, ValueError):
            continue
    return frozenset(ids)


def visible_workspace_by_monitor(raw_monitors: object) -> dict[str, int]:
    """Monitor name -> workspace shown on it (an open special workspace wins)."""
    shown: dict[str, int] = {}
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
            try:
                workspace_id = int(workspace.get("id"))
            except (TypeError, ValueError):
                continue
            if workspace_id != 0 and (workspace is active or workspace.get("name")):
                shown[name] = workspace_id
                break
    return shown


def monitor_has_fullscreen(
    monitor_name: str,
    shown: dict[str, int],
    fullscreen_ids: frozenset[int],
) -> bool:
    """Whether the bar's monitor currently shows a fullscreen window.

    With an unknown bar monitor and a single output, that output is used.
    """
    if monitor_name in shown:
        return shown[monitor_name] in fullscreen_ids
    if not monitor_name and len(shown) == 1:
        return next(iter(shown.values())) in fullscreen_ids
    return False
