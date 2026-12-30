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
