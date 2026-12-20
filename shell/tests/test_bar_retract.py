"""Tests for top-bar retract geometry (no GTK required)."""

from __future__ import annotations

from shell.models import FloatingClient
from shell.servicios.escritorio.bar_retract import compute_bar_retract_px, step_retract_px
from shell.servicios.escritorio.hyprland import HyprlandService


def _float(
    *,
    x: int = 100,
    y: int = 20,
    width: int = 400,
    height: int = 300,
    app_class: str = "kitty",
    fullscreen: int = 0,
) -> FloatingClient:
    return FloatingClient(
        address="0x1",
        app_class=app_class,
        x=x,
        y=y,
        width=width,
        height=height,
        workspace_id=1,
        monitor=0,
        fullscreen=fullscreen,
    )


def test_no_overlap_means_no_retract() -> None:
    assert (
        compute_bar_retract_px(
            bar_top=0,
            bar_height=40,
            bar_left=0,
            bar_width=1920,
            gap_px=4,
            clients=(_float(y=80),),
        )
        == 0
    )


def test_partial_intrusion_retracts_only_needed() -> None:
    # Bar occupies y=0..40. Window top at y=20 with gap 4 → clear at 16 → retract 24.
    assert (
        compute_bar_retract_px(
            bar_top=0,
            bar_height=40,
            bar_left=0,
            bar_width=1920,
            gap_px=4,
            clients=(_float(y=20),),
        )
        == 24
    )


def test_full_push_retracts_entire_bar() -> None:
    assert (
        compute_bar_retract_px(
            bar_top=0,
            bar_height=40,
            bar_left=0,
            bar_width=1920,
            gap_px=4,
            clients=(_float(y=0),),
        )
        == 40
    )


def test_ignores_shell_and_fullscreen() -> None:
    assert (
        compute_bar_retract_px(
            bar_top=0,
            bar_height=40,
            bar_left=0,
            bar_width=1920,
            gap_px=4,
            clients=(
                _float(y=0, app_class="com.jugoo.Shell"),
                _float(y=0, fullscreen=1),
            ),
            ignore_classes=("com.jugoo.Shell",),
        )
        == 0
    )


def test_horizontal_miss_does_not_retract() -> None:
    assert (
        compute_bar_retract_px(
            bar_top=0,
            bar_height=40,
            bar_left=0,
            bar_width=800,
            gap_px=4,
            clients=(_float(x=900, y=0),),
        )
        == 0
    )


def test_step_retract_eases_toward_target() -> None:
    mid = step_retract_px(current=0.0, target=40.0)
    assert 0.0 < mid < 40.0
    assert step_retract_px(current=39.8, target=40.0) == 40.0


def test_floating_clients_from_raw_filters() -> None:
    raw = [
        {
            "address": "0xaaa",
            "class": "kitty",
            "floating": True,
            "mapped": True,
            "hidden": False,
            "visible": True,
            "at": [10, 20],
            "size": [100, 200],
            "workspace": {"id": 2},
            "monitor": 0,
            "fullscreen": 0,
            "pinned": False,
        },
        {
            "address": "0xbbb",
            "class": "tiled",
            "floating": False,
            "mapped": True,
            "hidden": False,
            "at": [0, 0],
            "size": [50, 50],
            "workspace": {"id": 1},
            "monitor": 0,
        },
        {
            "address": "0xccc",
            "class": "ghost",
            "floating": True,
            "mapped": False,
            "hidden": False,
            "at": [0, 0],
            "size": [50, 50],
            "workspace": {"id": 1},
            "monitor": 0,
        },
    ]
    clients = HyprlandService._floating_clients_from_raw(raw)
    assert len(clients) == 1
    assert clients[0].address == "0xaaa"
    assert clients[0].y == 20
    assert clients[0].workspace_id == 2


def test_fullscreen_workspaces_ignore_maximize() -> None:
    from shell.servicios.escritorio.bar_retract import fullscreen_workspace_ids

    raw = [
        {"workspace": {"id": 1}, "fullscreen": 1, "mapped": True},  # maximize
        {"workspace": {"id": 2}, "fullscreen": 2, "mapped": True},
        {"workspace": {"id": 3}, "fullscreen": 3, "mapped": True},
        {"workspace": {"id": 4}, "fullscreen": 2, "mapped": False},
        {"workspace": {"id": 5}, "fullscreen": 2, "hidden": True},
    ]
    assert fullscreen_workspace_ids(raw) == frozenset({2, 3})
    assert fullscreen_workspace_ids(None) == frozenset()


def test_bar_monitor_fullscreen_follows_visible_workspace() -> None:
    from shell.servicios.escritorio.bar_retract import (
        monitor_has_fullscreen,
        visible_workspace_by_monitor,
    )

    monitors = [
        {"name": "eDP-1", "activeWorkspace": {"id": 2}, "specialWorkspace": {"id": 0, "name": ""}},
        {"name": "HDMI-A-1", "activeWorkspace": {"id": 5}, "specialWorkspace": {"id": -98, "name": "special:magic"}},
    ]
    shown = visible_workspace_by_monitor(monitors)
    assert shown == {"eDP-1": 2, "HDMI-A-1": -98}
    assert monitor_has_fullscreen("eDP-1", shown, frozenset({2}))
    assert not monitor_has_fullscreen("eDP-1", shown, frozenset({3}))
    # An open special workspace covers the fullscreen one behind it.
    assert not monitor_has_fullscreen("HDMI-A-1", shown, frozenset({5}))
    # Unknown bar monitor: only a single output is unambiguous.
    assert monitor_has_fullscreen("", {"eDP-1": 2}, frozenset({2}))
    assert not monitor_has_fullscreen("", shown, frozenset({2}))


def test_named_workspaces_without_numeric_id() -> None:
    from shell.servicios.escritorio.bar_retract import (
        active_workspace_names,
        fullscreen_workspace_ids,
        monitor_has_fullscreen,
        monitor_workspace_name,
        visible_workspace_by_monitor,
    )

    gaming = {"address": "gaming", "type": "normal", "name": "gaming"}
    closed = {"address": "", "type": "", "name": ""}
    scratch = {"address": "special:magic", "type": "special", "name": "special:magic"}
    fullscreen = fullscreen_workspace_ids([{"workspace": gaming, "fullscreen": 2}])

    monitors = [{"name": "eDP-1", "activeWorkspace": gaming, "specialWorkspace": closed}]
    assert monitor_has_fullscreen("eDP-1", visible_workspace_by_monitor(monitors), fullscreen)

    monitors[0]["specialWorkspace"] = scratch
    assert visible_workspace_by_monitor(monitors) == {"eDP-1": "special:magic"}
    # The bar stays hidden on gaming even with a scratchpad open over it.
    names = active_workspace_names(monitors)
    assert monitor_workspace_name("eDP-1", names) == "gaming"
    assert monitor_workspace_name("", names) == "gaming"
    assert monitor_workspace_name("HDMI-A-1", names) == ""


if __name__ == "__main__":
    test_no_overlap_means_no_retract()
    test_partial_intrusion_retracts_only_needed()
    test_full_push_retracts_entire_bar()
    test_ignores_shell_and_fullscreen()
    test_horizontal_miss_does_not_retract()
    test_step_retract_eases_toward_target()
    test_floating_clients_from_raw_filters()
    test_fullscreen_workspaces_ignore_maximize()
    test_bar_monitor_fullscreen_follows_visible_workspace()
    test_named_workspaces_without_numeric_id()
    print("bar retract tests OK")
