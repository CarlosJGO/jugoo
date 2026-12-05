from __future__ import annotations

from pathlib import Path
from unittest import mock

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")

from shell.identity import APPLICATION_NAME
from shell.window_identity import monitors_from_hyprland_payload
from shell.popup_spawn import (
    SpawnMonitor,
    SpawnPlacement,
    monitors_from_hyprctl_payload,
    placement_for_anchor,
    read_spawn_payload,
    write_spawn_payload,
)


def test_monitors_from_hyprctl_payload_skips_invalid_entries() -> None:
    monitors = monitors_from_hyprctl_payload(
        [
            {"name": "DP-1", "x": 0, "y": 0, "width": 1920, "height": 1080},
            {"name": "broken"},
            {"name": "HDMI-A-1", "x": 1920, "y": 0, "width": 2560, "height": 1440},
        ]
    )
    assert len(monitors) == 2
    assert monitors[0].name == "DP-1"
    assert monitors[1].x == 1920


def test_hyprland_monitor_parser_identifies_focused_output() -> None:
    monitors = monitors_from_hyprland_payload(
        [
            {"x": 0, "y": 0, "width": 1920, "height": 1080},
            {
                "x": 1920,
                "y": 0,
                "width": 2560,
                "height": 1440,
                "focused": True,
            },
            {"x": "invalid", "y": 0, "width": 800, "height": 600},
        ]
    )

    assert len(monitors) == 2
    assert not monitors[0].focused
    assert monitors[1].focused
    assert (monitors[1].x, monitors[1].width) == (1920, 2560)


def test_bar_origin_unites_block_and_popup() -> None:
    monitors = (SpawnMonitor(name="DP-1", x=0, y=0, width=1920, height=1080),)
    placement = placement_for_anchor(
        title="Jugoo Notifications",
        button_center_x=1020,
        button_bottom=32,
        popup_width=360,
        popup_height=500,
        offset=8,
        monitors=monitors,
        origin=(1000, 4, 40, 28),
    )
    assert placement is not None
    assert placement.x == 840
    assert placement.y == 40
    assert placement.union_x == 840
    assert placement.union_y == 4
    assert placement.union_w == 360
    assert placement.union_h == 536
    assert placement.union_local_x == 840
    assert placement.union_local_y == 4
    assert placement.origin_local_x == 1000
    assert placement.origin_local_y == 4
    assert placement.emerges_from_bar
    from shell.ui.bar_popup_motion import motion_rect

    start = motion_rect(
        (placement.origin_x, placement.origin_y, placement.origin_w, placement.origin_h),
        (placement.x, placement.y, placement.width, placement.height),
        (placement.union_x, placement.union_y, placement.union_w, placement.union_h),
        0,
    )
    end = motion_rect(
        (placement.origin_x, placement.origin_y, placement.origin_w, placement.origin_h),
        (placement.x, placement.y, placement.width, placement.height),
        (placement.union_x, placement.union_y, placement.union_w, placement.union_h),
        1,
    )
    assert start == (160.0, 0.0, 40.0, 28.0)
    assert end == (0.0, 36.0, 360.0, 500.0)


def test_placement_without_origin_stays_on_the_popup() -> None:
    placement = placement_for_anchor(
        title="Jugoo Clock Calendar",
        button_center_x=200,
        button_bottom=40,
        popup_width=320,
        popup_height=400,
        offset=8,
        monitors=(),
    )
    assert placement is not None
    assert placement.emerges_from_bar is False
    assert placement.union_w == 0


def test_placement_for_anchor_is_monitor_local() -> None:
    monitors = (
        SpawnMonitor(name="HDMI-A-1", x=1920, y=0, width=2560, height=1440),
    )
    placement = placement_for_anchor(
        title=f"{APPLICATION_NAME} Clock Calendar",
        button_center_x=1920 + 200,
        button_bottom=40,
        popup_width=320,
        popup_height=400,
        offset=8,
        monitors=monitors,
    )
    assert placement is not None
    assert placement.x == 1920 + 200 - 160
    assert placement.y == 48
    assert placement.local_x == 200 - 160
    assert placement.local_y == 48
    assert placement.monitor == "HDMI-A-1"


def test_write_spawn_payload_merges_titles(tmp_path: Path) -> None:
    path = tmp_path / "popup-spawn.json"
    first = SpawnPlacement(
        title="Jugoo Clock Calendar",
        x=10,
        y=20,
        local_x=10,
        local_y=20,
        monitor="DP-1",
    )
    second = SpawnPlacement(
        title="Jugoo Tasks",
        x=30,
        y=40,
        local_x=30,
        local_y=40,
        monitor="DP-1",
    )
    write_spawn_payload(first, path=path)
    write_spawn_payload(second, path=path)
    payload = read_spawn_payload(path)
    assert payload["Jugoo Clock Calendar"]["x"] == 10
    assert payload["Jugoo Tasks"]["y"] == 40
    updated = SpawnPlacement(
        title="Jugoo Clock Calendar",
        x=99,
        y=20,
        local_x=10,
        local_y=20,
        monitor="DP-1",
    )
    write_spawn_payload(updated, path=path)
    payload = read_spawn_payload(path)
    assert payload["Jugoo Clock Calendar"]["x"] == 99
    assert payload["Jugoo Tasks"]["x"] == 30


def test_spawn_json_is_readable_by_lua_pattern(tmp_path: Path) -> None:
    path = tmp_path / "popup-spawn.json"
    write_spawn_payload(
        SpawnPlacement(
            title="Jugoo Power Menu",
            x=100,
            y=48,
            local_x=100,
            local_y=48,
            monitor="DP-1",
        ),
        path=path,
    )
    body = path.read_text(encoding="utf-8")
    assert '"Jugoo Power Menu"' in body
    assert '"local_x": 100' in body
    assert '"monitor": "DP-1"' in body


def test_popup_top_stays_below_the_bar() -> None:
    from shell.window_identity import compute_popup_top_left

    _left, top = compute_popup_top_left(
        button_center_x=100,
        button_bottom=20,
        popup_width=80,
        popup_height=100,
        offset=4,
        floor_top=48,
    )
    assert top == 48


def test_center_move_retries_until_the_window_exists() -> None:
    from gi.repository import GLib

    from shell import window_identity

    title = "Jugoo Notification Group"
    with mock.patch("shell.window_identity.subprocess.run") as run:
        window_identity.schedule_hyprland_popup_move(title, 120, 80)
        deadline = GLib.get_monotonic_time() + 200_000
        while GLib.get_monotonic_time() < deadline:
            GLib.main_context_default().iteration(False)
    assert run.call_count >= 2


def test_popup_moves_are_off_thread_and_replaced_requests_are_discarded() -> None:
    from shell import window_identity

    title = "Jugoo Test Position"
    jobs = []
    with (
        mock.patch.object(window_identity._popup_move_executor, "submit", side_effect=jobs.append),
        mock.patch.object(window_identity, "_hyprland_move_popup") as move,
    ):
        window_identity.schedule_hyprland_popup_move(title, 10, 20)
        old_sources = tuple(window_identity._popup_move_sources[title])
        window_identity.schedule_hyprland_popup_move(title, 30, 40)
        move.assert_not_called()
        for source_id in old_sources:
            assert window_identity.GLib.MainContext.default().find_source_by_id(source_id) is None
        jobs[0]()
        move.assert_not_called()
        jobs[1]()
        move.assert_called_once_with(title, 30, 40)
        window_identity.cancel_hyprland_popup_move(title)
        jobs[1]()
        assert move.call_count == 1


def test_emerge_rect_runs_from_the_block_to_the_popup() -> None:
    from shell.ui.bar_emerge import emerge_rect

    origin = (1000, 4, 40, 28)
    dest = (840, 40, 360, 500)
    assert emerge_rect(origin, dest, 0) == origin
    assert emerge_rect(origin, dest, 1) == dest
    assert emerge_rect(origin, dest, 0.5) == (920, 22, 200, 264)


def test_popup_box_lua_disables_compositor_animation() -> None:
    from shell.window_identity import popup_box_lua

    lua = popup_box_lua("Jugoo Notifications", 10, 20, 360, 480)
    assert 'prop = "no_anim"' in lua
    assert "x = 10" in lua
    assert "y = 20" in lua
    assert "x = 360" in lua
    assert "y = 480" in lua
    assert "popin" not in lua
    assert lua.index("window.resize") < lua.index("window.move")


def test_qt_popup_resize_uses_address_selector_and_restores_top_left() -> None:
    from shell import window_identity
    with (
        mock.patch.object(window_identity, "_client_address_by_title_prefix", return_value="0xabc"),
        mock.patch.object(window_identity, "_hyprland_eval_fast") as evaluate,
        mock.patch.object(window_identity.subprocess, "run") as run,
    ):
        assert window_identity.place_window_by_title_prefix("Jugoo Qt Notifications", 20, 65, 360, 110)
    lua = evaluate.call_args.args[0]
    assert 'window = "address:0xabc"' in lua
    assert lua.index("window.resize") < lua.index("window.move")
    assert [call.args[0][2] for call in run.call_args_list] == ["resizewindowpixel", "movewindowpixel"]


def test_notify_hyprland_spawn_reload_is_eval_not_move() -> None:
    from shell import popup_spawn

    with mock.patch("shell.popup_spawn.subprocess.run") as run:
        popup_spawn.notify_hyprland_spawn_reload()
    run.assert_called_once()
    args = run.call_args[0][0]
    assert args[:2] == ["hyprctl", "eval"]
    assert "jugoo_reload_popup_spawns()" in args
    joined = " ".join(args)
    assert "window.move" not in joined


def _run() -> None:
    import inspect
    import tempfile

    namespace = {name: value for name, value in globals().items() if name.startswith("test_")}
    for name, test in sorted(namespace.items()):
        parameters = inspect.signature(test).parameters
        if "tmp_path" in parameters:
            with tempfile.TemporaryDirectory() as folder:
                test(Path(folder))
        else:
            test()
        print(f"ok {name}")


if __name__ == "__main__":
    _run()


def test_qt_spawn_animation_gate_survives_other_window_mapping(tmp_path: Path):
    import json
    import os
    import shutil
    import subprocess
    import pytest

    lua = shutil.which("lua")
    if not lua:
        pytest.skip("Lua interpreter is not installed")
    runtime = tmp_path / "jugoo"
    runtime.mkdir()
    state = runtime / "popup-spawn.json"
    state.write_text(json.dumps({
        "Jugoo Qt Notifications": {"x": 10, "y": 60, "no_anim": 0},
        "Jugoo Qt Notification Toast Slot 0": {"x": 10, "y": 70, "no_anim": 1},
    }))
    source = Path(__file__).parents[2] / "packaging/hyprland/jugoo_popup_place.lua"
    harness = '''
local rules = {}
local open_early
hl = {
    window_rule = function(rule) rules[rule.name] = rule end,
    on = function(event, callback) open_early = callback end,
}
dofile(arg[1])
jugoo_reload_popup_spawns()
assert(rules["jugoo-spawn-Jugoo-Qt-Notifications"].no_anim == false)
assert(rules["jugoo-spawn-Jugoo-Qt-Notification-Toast-Slot-0"].no_anim == true)
open_early({title = "Jugoo Qt Notifications"})
rules = {}
jugoo_reload_popup_spawns()
assert(rules["jugoo-spawn-Jugoo-Qt-Notification-Toast-Slot-0"].no_anim == true)
'''
    result = subprocess.run([lua, "-", str(source)], input=harness, text=True,
        capture_output=True, env=dict(os.environ, XDG_RUNTIME_DIR=str(tmp_path)))
    assert result.returncode == 0, result.stderr
    remaining = json.loads(state.read_text())
    assert remaining["Jugoo Qt Notification Toast Slot 0"]["no_anim"] == 1
