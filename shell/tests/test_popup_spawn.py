from __future__ import annotations

from pathlib import Path
from unittest import mock

from shell.window_identity import MonitorRect, monitors_from_hyprland_payload
from shell.popup_spawn import (
    SpawnPlacement,
    publish_absolute_spawn,
    read_spawn_payload,
    write_spawn_payload,
)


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


def test_monitor_sizes_are_the_ones_windows_see() -> None:
    mode = {"x": 0, "y": 0, "width": 2880, "height": 1800}
    scaled, turned = monitors_from_hyprland_payload([dict(mode, scale=1.5), dict(mode, scale=2.0, transform=1)])
    assert (scaled.width, scaled.height) == (1920, 1200)
    assert (turned.width, turned.height) == (900, 1440)


def test_published_place_is_local_to_its_monitor() -> None:
    monitor = MonitorRect(x=1920, y=0, width=2560, height=1440, name="HDMI-A-1")
    with (
        mock.patch("shell.popup_spawn.monitor_containing_point", return_value=monitor),
        mock.patch("shell.popup_spawn.write_spawn_payload") as write,
        mock.patch("shell.popup_spawn.notify_hyprland_spawn_reload"),
    ):
        publish_absolute_spawn(title="Jugoo Qt Notes", x=1960, y=48, width=320, height=400)
    placed = write.call_args.args[0]
    assert (placed.x, placed.local_x, placed.local_y, placed.monitor) == (1960, 40, 48, "HDMI-A-1")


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
