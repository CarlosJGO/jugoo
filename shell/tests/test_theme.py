from __future__ import annotations

import tempfile
from pathlib import Path

from shell.identity import project_root
from shell.ui.theme import (
    color_to_rgb,
    discover_themes,
    export_hypr_theme,
    load_theme,
)


ROOT = project_root()
SPACE_PATH = ROOT / "themes" / "space.toml"
MATRIX_PATH = ROOT / "themes" / "matrix.toml"


def test_space_theme_has_complete_semantic_contract() -> None:
    theme = load_theme(SPACE_PATH)
    assert theme.key == "space"
    assert theme.name == "Space"
    assert theme.colors.background == "#04060E"
    assert theme.colors.primary == "#7C8CFF"
    assert theme.colors.accent == "#D946EF"
    assert theme.effects.blur == 8
    assert theme.shape.radius == 12
    assert theme.animation.enabled


def test_theme_catalog_discovers_space() -> None:
    assert discover_themes(ROOT / "themes")["space"] == SPACE_PATH


def test_theme_catalog_discovers_matrix() -> None:
    themes = discover_themes(ROOT / "themes")
    assert themes["matrix"] == MATRIX_PATH


def test_invalid_theme_is_rejected_before_application() -> None:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "broken.toml"
        path.write_text("[colors]\nbackground = 'red'\n", encoding="utf-8")
        try:
            load_theme(path)
        except ValueError as error:
            assert "missing [meta] section" in str(error) or "colors." in str(error)
        else:
            raise AssertionError("invalid theme was accepted")


def test_theme_color_converts_for_cairo() -> None:
    assert color_to_rgb("#FF8000") == (1.0, 128 / 255.0, 0.0)


def test_hyprland_export_uses_semantic_theme() -> None:
    theme = load_theme(SPACE_PATH)
    with tempfile.TemporaryDirectory() as directory:
        destination = Path(directory) / "jugoo_theme_generated.lua"
        export_hypr_theme(theme, destination)
        payload = destination.read_text(encoding="utf-8")
    assert 'active_border = { colors = { "rgba(7c8cffff)", "rgba(d946efff)" }' in payload
    assert "rounding = 12" in payload
    assert "size = 8" in payload
    assert "hl.animation" not in payload


def test_hyprland_export_without_border_effect() -> None:
    from unittest.mock import patch

    from shell import config
    from shell.servicios.color.apply import hypr_border_commands

    theme = load_theme(SPACE_PATH)
    with (
        patch.object(config, "WINDOW_BORDER_EFFECT_ENABLED", False),
        tempfile.TemporaryDirectory() as directory,
    ):
        payload = export_hypr_theme(theme, Path(directory) / "theme.lua").read_text(encoding="utf-8")
        runtime = hypr_border_commands(theme.colors)[0][-1]
    assert 'active_border = "rgba(7c8cffff)"' in payload
    assert 'leaf = "border", enabled = false' in payload
    assert 'leaf = "borderangle", enabled = false' in payload
    assert runtime == "rgba(7c8cffff)"


def test_hyprland_export_with_own_border_colors() -> None:
    from unittest.mock import patch

    from shell import config
    from shell.servicios.color.apply import hypr_border_commands

    theme = load_theme(SPACE_PATH)

    def export(focus: str, base: str) -> tuple[str, dict[str, str]]:
        with (
            patch.object(config, "WINDOW_BORDER_FOCUS_COLOR", focus),
            patch.object(config, "WINDOW_BORDER_BASE_COLOR", base),
            tempfile.TemporaryDirectory() as directory,
        ):
            path = export_hypr_theme(theme, Path(directory) / "theme.lua")
            return path.read_text(encoding="utf-8"), {c[2]: c[3] for c in hypr_border_commands(theme.colors)}

    payload, runtime = export("#808080", "#000000")
    for name in ("active_border", "border_active", "border_locked_active"):
        assert f'{name} = "rgba(808080ff)"' in payload
    for name in ("inactive_border", "border_inactive", "border_locked_inactive"):
        assert f'{name} = "rgba(000000ff)"' in payload
    assert runtime["general:col.active_border"] == "rgba(808080ff)"
    assert runtime["general:col.inactive_border"] == "rgba(000000ff)"
    # A mistyped color never reaches the Lua file.
    assert export('red" }', "#12345\n") == export("", "")


def test_hyprland_export_with_gaps_and_square_corners() -> None:
    from unittest.mock import patch

    from shell import config

    theme = load_theme(SPACE_PATH)
    with tempfile.TemporaryDirectory() as directory:
        destination = Path(directory) / "theme.lua"
        assert "gaps_" not in export_hypr_theme(theme, destination).read_text(encoding="utf-8")
        with patch.object(config, "WINDOW_GAP_PX", 8), patch.object(config, "WINDOW_ROUNDED_ENABLED", False):
            payload = export_hypr_theme(theme, destination).read_text(encoding="utf-8")
    assert "gaps_in = 4," in payload and "gaps_out = 8," in payload
    assert "rounding = 0," in payload
