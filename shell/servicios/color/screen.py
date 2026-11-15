"""Monitor geometry for a capture request. No GTK and no grim."""

from __future__ import annotations

from typing import Any

from .types import OutputFrame


def work_region(output: OutputFrame) -> tuple[int, int, int, int]:
    """Monitor rectangle minus the exclusive zone (the bar sits in that zone)."""
    left, top, right, bottom = output.reserved
    return (
        output.x + left,
        output.y + top,
        max(0, output.width - left - right),
        max(0, output.height - top - bottom),
    )


def output_from_monitor(item: dict[str, Any]) -> OutputFrame:
    reserved = item.get("reserved") or (0, 0, 0, 0)
    edges = tuple(int(reserved[index]) if index < len(reserved) else 0 for index in range(4))
    return OutputFrame(
        name=str(item.get("name") or ""),
        x=int(item.get("x") or 0),
        y=int(item.get("y") or 0),
        width=int(item.get("width") or 0),
        height=int(item.get("height") or 0),
        reserved=(edges[0], edges[1], edges[2], edges[3]),
    )


def focused_output(monitors: list[Any]) -> OutputFrame | None:
    chosen: OutputFrame | None = None
    for item in monitors:
        if not isinstance(item, dict):
            continue
        frame = output_from_monitor(item)
        if not frame.name or frame.width <= 0 or frame.height <= 0:
            continue
        if item.get("focused"):
            return frame
        if chosen is None:
            chosen = frame
    return chosen
