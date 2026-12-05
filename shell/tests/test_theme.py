from __future__ import annotations

from dataclasses import replace
import re
import tempfile
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk

from shell.identity import project_root
from shell.ui.theme import (
    color_to_rgb,
    compile_gtk_css,
    discover_themes,
    export_hypr_theme,
    load_theme,
)


ROOT = project_root()
SPACE_PATH = ROOT / "themes" / "space.toml"
MATRIX_PATH = ROOT / "themes" / "matrix.toml"
STYLE_PATH = ROOT / "shell" / "style.css"
COLOR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}|rgba?\s*\(")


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


def test_structural_css_contains_no_palette_literals() -> None:
    structural_css = STYLE_PATH.read_text(encoding="utf-8")
    assert COLOR_LITERAL.search(re.sub(r"/\*.*?\*/", "", structural_css, flags=re.S)) is None


def test_compiled_space_css_parses_in_gtk3() -> None:
    theme = load_theme(SPACE_PATH)
    css = compile_gtk_css(theme, STYLE_PATH.read_text(encoding="utf-8"))
    assert "@define-color theme_background #04060E;" in css
    assert "@define-color shell_accent #7C8CFF;" in css
    provider = Gtk.CssProvider()
    provider.load_from_data(css.encode("utf-8"))


def test_theme_radius_scales_structural_radii() -> None:
    theme = load_theme(SPACE_PATH)
    css = compile_gtk_css(theme, "box { border-radius: 8px 0 16px 0; }")
    assert "border-radius: 8px 0 16px 0" in css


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


def test_menu_and_submenu_follow_light_and_dark_runtime_palettes() -> None:
    from shell.servicios.color.palette import contrast_hex, roles_from_manual

    base = load_theme(SPACE_PATH)
    screen = Gdk.Screen.get_default()
    assert screen is not None
    for background in ("#FFFFFF", "#111122"):
        colors = roles_from_manual(base, {"background": background})
        provider = Gtk.CssProvider()
        provider.load_from_data(compile_gtk_css(
            replace(base, colors=colors), STYLE_PATH.read_text(encoding="utf-8")
        ).encode())
        Gtk.StyleContext.add_provider_for_screen(
            screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        menu = Gtk.Menu()
        menu.get_style_context().add_class("tray-menu")
        parent = Gtk.MenuItem(label="Opciones")
        submenu = Gtk.Menu()
        item = Gtk.CheckMenuItem(label="Activado")
        submenu.append(item)
        parent.set_submenu(submenu)
        menu.append(parent)
        try:
            menu.show_all()
            for entry in (parent, item):
                label = entry.get_child()
                for state, surface in (
                    (Gtk.StateFlags.NORMAL, colors.surface_alt),
                    (Gtk.StateFlags.PRELIGHT, colors.surface_hover),
                    (Gtk.StateFlags.INSENSITIVE, colors.surface_alt),
                ):
                    entry.set_state_flags(state, True)
                    rgba = label.get_style_context().get_color(state)
                    foreground = "#{:02X}{:02X}{:02X}".format(
                        round(rgba.red * 255), round(rgba.green * 255), round(rgba.blue * 255)
                    )
                    minimum = 3.0 if state == Gtk.StateFlags.INSENSITIVE else 4.5
                    assert contrast_hex(foreground, surface) >= minimum, (background, state, foreground)
                entry.set_state_flags(Gtk.StateFlags.NORMAL, True)
        finally:
            menu.destroy()
            Gtk.StyleContext.remove_provider_for_screen(screen, provider)


if __name__ == "__main__":
    test_space_theme_has_complete_semantic_contract()
    test_theme_catalog_discovers_space()
    test_invalid_theme_is_rejected_before_application()
    test_structural_css_contains_no_palette_literals()
    test_compiled_space_css_parses_in_gtk3()
    test_theme_radius_scales_structural_radii()
    test_theme_color_converts_for_cairo()
    test_hyprland_export_uses_semantic_theme()
    test_menu_and_submenu_follow_light_and_dark_runtime_palettes()
