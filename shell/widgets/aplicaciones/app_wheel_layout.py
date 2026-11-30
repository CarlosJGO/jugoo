"""Geometry for the quick-access application wheel (no GTK, unit-testable).

The wheel places up to ``APP_WHEEL_MAX_ITEMS`` apps on a circle centered on
the pointer. The ring is clamped so it never leaves the monitor.
"""

from __future__ import annotations

import math
from typing import Sequence, TypeVar

APP_WHEEL_MAX_ITEMS = 15
APP_WHEEL_ITEM_SIZE = 64
APP_WHEEL_ITEM_GAP = 18
APP_WHEEL_MIN_RADIUS = 118.0
APP_WHEEL_EDGE_MARGIN = 16

_AppT = TypeVar("_AppT")


def wheel_applications(
    pinned: Sequence[_AppT],
    favorites: Sequence[_AppT] = (),
) -> tuple[_AppT, ...]:
    """Apps shown on the wheel, kept separate from the dock.

    Launcher favorites are the wheel's own list, so the dock can stay small.
    Dock pins are only a fallback when no favorites are set, so the wheel is
    never empty on a fresh install.
    """
    source = favorites if favorites else pinned
    return tuple(source[:APP_WHEEL_MAX_ITEMS])


def wheel_radius(count: int) -> float:
    """Ring radius that keeps neighbouring items from overlapping.

    Each item needs one ``slot`` of arc length on the circle; the radius grows
    with the number of items but never drops below the hub size.
    """
    if count <= 0:
        return APP_WHEEL_MIN_RADIUS
    slot = APP_WHEEL_ITEM_SIZE + APP_WHEEL_ITEM_GAP
    needed = count * slot / (2.0 * math.pi)
    return max(APP_WHEEL_MIN_RADIUS, needed)


def wheel_extent(count: int) -> float:
    """Distance from the ring center to the outer edge of the items."""
    return wheel_radius(count) + APP_WHEEL_ITEM_SIZE / 2.0


def clamp_wheel_center(
    anchor_x: float,
    anchor_y: float,
    *,
    width: int,
    height: int,
    count: int,
) -> tuple[float, float]:
    """Move the wheel center inward so the whole ring fits in ``width``×``height``."""
    extent = wheel_extent(count) + APP_WHEEL_EDGE_MARGIN
    return (
        _clamp_axis(anchor_x, float(width), extent),
        _clamp_axis(anchor_y, float(height), extent),
    )


def _clamp_axis(value: float, size: float, extent: float) -> float:
    low = extent
    high = size - extent
    if high < low:
        # Monitor too small for the ring: center it rather than fail.
        return size / 2.0
    return min(max(value, low), high)


def wheel_slot_centers(
    count: int,
    center_x: float,
    center_y: float,
) -> tuple[tuple[float, float], ...]:
    """Centers of ``count`` evenly spaced slots, first one at 12 o'clock, clockwise."""
    if count <= 0:
        return ()
    radius = wheel_radius(count)
    start = -math.pi / 2.0
    step = 2.0 * math.pi / count
    return tuple(
        (
            center_x + radius * math.cos(start + step * index),
            center_y + radius * math.sin(start + step * index),
        )
        for index in range(count)
    )


def item_top_left(slot_center: tuple[float, float]) -> tuple[int, int]:
    """Top-left corner for an item whose center is ``slot_center``."""
    half = APP_WHEEL_ITEM_SIZE / 2.0
    return (int(round(slot_center[0] - half)), int(round(slot_center[1] - half)))
