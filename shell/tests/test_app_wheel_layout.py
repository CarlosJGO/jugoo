"""Unit tests for the quick-access app wheel geometry (no GTK required)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from shell.actions import dispatch_action, known_action_names, remote_launchable_actions
from shell.widgets.aplicaciones.app_wheel_layout import (
    APP_WHEEL_EDGE_MARGIN,
    APP_WHEEL_ITEM_SIZE,
    APP_WHEEL_MAX_ITEMS,
    clamp_wheel_center,
    item_top_left,
    wheel_applications,
    wheel_extent,
    wheel_radius,
    wheel_slot_centers,
)


@dataclass(frozen=True)
class _App:
    id: str


def test_radius_never_below_minimum_and_grows_with_count() -> None:
    assert wheel_radius(0) == wheel_radius(1) == wheel_radius(3)
    assert wheel_radius(APP_WHEEL_MAX_ITEMS) > wheel_radius(6)


def test_adjacent_items_do_not_overlap() -> None:
    for count in range(2, APP_WHEEL_MAX_ITEMS + 1):
        centers = wheel_slot_centers(count, 0.0, 0.0)
        chord = math.dist(centers[0], centers[1])
        assert chord >= APP_WHEEL_ITEM_SIZE, (count, chord)


def test_first_slot_is_at_twelve_oclock_and_order_is_clockwise() -> None:
    centers = wheel_slot_centers(4, 500.0, 400.0)
    radius = wheel_radius(4)
    assert math.isclose(centers[0][0], 500.0, abs_tol=1e-6)
    assert math.isclose(centers[0][1], 400.0 - radius, abs_tol=1e-6)
    # Clockwise on screen (y grows downward): the second slot is to the right.
    assert centers[1][0] > 500.0


def test_slots_lie_on_the_circle_and_are_evenly_spaced() -> None:
    count = 10
    cx, cy = 300.0, 300.0
    radius = wheel_radius(count)
    centers = wheel_slot_centers(count, cx, cy)
    assert len(centers) == count
    for x, y in centers:
        assert math.isclose(math.dist((x, y), (cx, cy)), radius, rel_tol=1e-9)
    gaps = [math.dist(centers[i], centers[(i + 1) % count]) for i in range(count)]
    assert max(gaps) - min(gaps) < 1e-6


def test_empty_wheel_has_no_slots() -> None:
    assert wheel_slot_centers(0, 10.0, 10.0) == ()


def test_clamp_keeps_whole_ring_inside_monitor() -> None:
    width, height, count = 1920, 1080, 10
    extent = wheel_extent(count) + APP_WHEEL_EDGE_MARGIN
    # Pointer in the bottom-right corner.
    cx, cy = clamp_wheel_center(1915, 1075, width=width, height=height, count=count)
    assert cx == width - extent
    assert cy == height - extent
    for x, y in wheel_slot_centers(count, cx, cy):
        left, top = item_top_left((x, y))
        assert left >= 0 and top >= 0
        assert left + APP_WHEEL_ITEM_SIZE <= width
        assert top + APP_WHEEL_ITEM_SIZE <= height


def test_clamp_leaves_centered_pointer_alone() -> None:
    assert clamp_wheel_center(960, 540, width=1920, height=1080, count=8) == (960, 540)


def test_clamp_centers_when_monitor_is_too_small() -> None:
    cx, cy = clamp_wheel_center(10, 10, width=200, height=200, count=12)
    assert (cx, cy) == (100.0, 100.0)


def test_item_top_left_is_centered_on_slot() -> None:
    assert item_top_left((100.0, 50.0)) == (
        100 - APP_WHEEL_ITEM_SIZE // 2,
        50 - APP_WHEEL_ITEM_SIZE // 2,
    )


def test_wheel_applications_prefers_favorites_then_dock_pins() -> None:
    pinned = (_App("a"), _App("b"))
    favorites = (_App("x"),)
    # Wheel is its own list: favorites win, dock pins are only a fallback.
    assert wheel_applications(pinned, favorites) == favorites
    assert wheel_applications(pinned, ()) == pinned
    assert wheel_applications((), ()) == ()


def test_wheel_holds_up_to_fifteen_apps() -> None:
    assert APP_WHEEL_MAX_ITEMS == 15
    favorites = tuple(_App(str(i)) for i in range(20))
    assert len(wheel_applications((), favorites)) == 15


def test_wheel_applications_is_capped() -> None:
    many = tuple(_App(str(i)) for i in range(APP_WHEEL_MAX_ITEMS + 5))
    assert len(wheel_applications(many)) == APP_WHEEL_MAX_ITEMS


def test_app_wheel_action_is_registered() -> None:
    assert "app-wheel" in known_action_names()


class _FakeShell:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def toggle_app_wheel(self) -> None:
        self.calls.append("app-wheel")


def test_dispatch_app_wheel_calls_shell() -> None:
    shell = _FakeShell()
    assert dispatch_action("app-wheel", shell) is None
    assert shell.calls == ["app-wheel"]


def test_app_wheel_is_hidden_from_phone_remote_but_still_a_pc_action() -> None:
    names = {action.name for action in remote_launchable_actions()}
    assert "app-wheel" not in names
    # The PC keeps its global bind: the action is still registered and dispatchable.
    assert "app-wheel" in known_action_names()
    # Other global binds still reach the phone list.
    assert "launcher" in names
    assert "control-center" in names
