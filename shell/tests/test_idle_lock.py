"""Idle timeouts and lock/login wallpaper helpers."""

from __future__ import annotations

import random
from pathlib import Path

from shell.servicios.energia.idle import (
    NEVER,
    IdleTimeouts,
    apply_idle_timeouts,
    parse_timeout_minutes,
    render_hypridle_conf,
)
from shell.servicios.energia.lock_wallpaper import (
    MODE_FIXED,
    MODE_RANDOM,
    preview_wallpaper_path,
    replace_hyprlock_background_path,
    resolve_lock_wallpaper,
    run_hyprlock,
    write_temp_hyprlock_config,
)
from shell.settings.schema import CategoryId, build_settings_catalog, settings_by_key


def test_catalog_exposes_pantalla_y_bloqueo() -> None:
    catalog = build_settings_catalog()
    by_key = settings_by_key(catalog)
    assert CategoryId.PANTALLA_BLOQUEO in {item.category for item in catalog}
    assert by_key["pantalla.lock_timeout_min"].category is CategoryId.PANTALLA_BLOQUEO
    assert by_key["pantalla.suspend_timeout_min"].default == "30"
    assert ("never", "Nunca") in by_key["pantalla.lock_timeout_min"].choices
    assert by_key["pantalla.lock_wallpaper_mode"].default == "random"
    assert by_key["sddm.background_mode"].category is CategoryId.PANTALLA_BLOQUEO
    assert by_key["sddm.background_path"].category is CategoryId.PANTALLA_BLOQUEO


def test_parse_timeout_minutes() -> None:
    assert parse_timeout_minutes("5") == 5
    assert parse_timeout_minutes(NEVER) is None
    assert parse_timeout_minutes("0") is None
    assert parse_timeout_minutes("nope") is None


def test_render_hypridle_omits_never_listeners() -> None:
    text = render_hypridle_conf(
        IdleTimeouts(lock_minutes=NEVER, suspend_minutes=NEVER),
        lock_cmd="pidof hyprlock || jugoo --hyprlock",
    )
    assert "systemctl suspend" not in text
    assert "on-timeout = pidof hyprlock" not in text
    assert "lock_cmd = pidof hyprlock || jugoo --hyprlock" in text


def test_render_hypridle_defaults_match_previous_behaviour() -> None:
    text = render_hypridle_conf(
        IdleTimeouts(lock_minutes="5", suspend_minutes="30"),
        lock_cmd="jugoo --hyprlock",
    )
    assert "timeout = 300" in text
    assert "timeout = 900" in text  # dpms = 5min * 3
    assert "timeout = 1800" in text
    assert "systemctl suspend" in text


def test_apply_idle_skips_restart_when_unchanged(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def runner(command: list[str]) -> None:
        calls.append(command)

    path = apply_idle_timeouts(
        IdleTimeouts(lock_minutes="5", suspend_minutes="30"),
        hypr_dir=tmp_path,
        lock_cmd="jugoo --hyprlock",
        runner=runner,
    )
    assert path.is_file()
    assert any("hypridle" in " ".join(cmd) for cmd in calls)
    calls.clear()
    apply_idle_timeouts(
        IdleTimeouts(lock_minutes="5", suspend_minutes="30"),
        hypr_dir=tmp_path,
        lock_cmd="jugoo --hyprlock",
        runner=runner,
    )
    assert calls == []


def test_wallpaper_resolve_and_preview(tmp_path: Path) -> None:
    one = tmp_path / "a.jpg"
    two = tmp_path / "b.jpg"
    one.write_bytes(b"one")
    two.write_bytes(b"two")
    pool = (one, two)
    assert preview_wallpaper_path(MODE_RANDOM, "", pool=pool) == one
    assert preview_wallpaper_path(MODE_FIXED, str(two), pool=pool) == two
    assert preview_wallpaper_path(MODE_FIXED, str(tmp_path / "missing.jpg")) is None

    rng = random.Random(0)
    picked = resolve_lock_wallpaper(MODE_RANDOM, "", pool=pool, rng=rng)
    assert picked in pool
    assert resolve_lock_wallpaper(MODE_FIXED, str(two), pool=pool) == two


def test_replace_hyprlock_path_and_run(tmp_path: Path) -> None:
    wallpaper = tmp_path / "bg.png"
    wallpaper.write_bytes(b"png")
    base = tmp_path / "hyprlock.conf"
    base.write_text(
        "background {\n    path = /old/image.png\n    blur_passes = 1\n}\n",
        encoding="utf-8",
    )
    rendered = replace_hyprlock_background_path(base.read_text(encoding="utf-8"), wallpaper)
    assert f"path = {wallpaper}" in rendered
    assert "/old/image.png" not in rendered

    temp = write_temp_hyprlock_config(
        wallpaper,
        base_config=base,
        destination=tmp_path / "temp.conf",
    )
    assert temp.is_file()
    assert str(wallpaper) in temp.read_text(encoding="utf-8")

    seen: list[list[str]] = []

    def executor(command: list[str]) -> int:
        seen.append(command)
        return 0

    code = run_hyprlock(
        mode=MODE_FIXED,
        fixed_path=str(wallpaper),
        base_config=base,
        hyprlock_bin="/usr/bin/hyprlock",
        executor=executor,
    )
    assert code == 0
    assert seen and seen[0][0] == "/usr/bin/hyprlock"
    assert seen[0][1] == "-c"


def test_resolve_login_background_random(tmp_path: Path) -> None:
    from unittest import mock

    from shell.servicios.sddm import service as sddm_service

    image = tmp_path / "login.jpg"
    image.write_bytes(b"jpg")
    with mock.patch(
        "shell.servicios.energia.lock_wallpaper.read_wallpaper_pool",
        lambda list_path=None: (image,),
    ):
        path = sddm_service._resolve_login_background(
            {"sddm.background_mode": "random", "sddm.background_path": ""}
        )
    assert path == image
    missing = sddm_service._resolve_login_background(
        {"sddm.background_mode": "fixed", "sddm.background_path": ""}
    )
    assert missing is None


if __name__ == "__main__":
    import sys

    import pytest

    raise SystemExit(pytest.main([__file__, "-q", "--tb=short", *sys.argv[1:]]))
