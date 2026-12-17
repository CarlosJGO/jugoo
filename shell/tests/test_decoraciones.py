"""Title-bar ownership: hyprbars only when the client has no caption buttons."""

from __future__ import annotations

import importlib.util
from pathlib import Path


def _load():
    path = Path(__file__).resolve().parents[2] / "packaging" / "hyprland" / "decoraciones.py"
    spec = importlib.util.spec_from_file_location("decoraciones", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


decoraciones = _load()


def test_chrome_and_cursor_draw_their_own_buttons() -> None:
    assert decoraciones.client_draws_title_buttons(class_name="google-chrome")
    assert decoraciones.client_draws_title_buttons(class_name="cursor")
    assert decoraciones.client_draws_title_buttons(class_name="firefox-esr")
    assert decoraciones.client_draws_title_buttons(class_name="com.anthropic.Claude")
    assert decoraciones.client_draws_title_buttons(
        class_name="unknown", executable="/usr/lib/claude-desktop/claude-desktop"
    )
    assert decoraciones.client_draws_title_buttons(
        class_name="AidyC", executable="/usr/lib/electron/electron"
    )
    assert decoraciones.client_draws_title_buttons(
        class_name="org.gnome.Nautilus", maps="libadwaita-1.so.0"
    )


def test_classic_windows_keep_the_server_bar() -> None:
    assert not decoraciones.client_draws_title_buttons(class_name="Tk")
    assert not decoraciones.client_draws_title_buttons(class_name="xfce4-terminal")
    assert not decoraciones.client_draws_title_buttons(
        class_name="thunar", executable="/usr/bin/thunar"
    )
    assert not decoraciones.client_draws_title_buttons(class_name="com.jugoo.Shell")


def test_rules_accumulate_and_skip_rewrites() -> None:
    first = decoraciones.updated_rules("", ["cursor", "google-chrome"])
    assert first is not None
    assert "jugoo-sin-barra-cursor" in first
    assert "hyprbars:no_bar = true" in first
    assert decoraciones.updated_rules(first, ["cursor"]) is None
    second = decoraciones.updated_rules(first, ["firefox-esr"])
    assert second is not None
    assert "firefox-esr" in second
    assert "cursor" in second
    assert "com.jugoo.Shell" not in decoraciones.render_csd_rules(["com.jugoo.Shell", "cursor"])


if __name__ == "__main__":
    test_chrome_and_cursor_draw_their_own_buttons()
    test_classic_windows_keep_the_server_bar()
    test_rules_accumulate_and_skip_rewrites()
    print("ok")
