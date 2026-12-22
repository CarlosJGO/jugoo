"""Tests for keyboard-cat sizing and input device discovery."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import gi
import pytest

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

from shell.eventbus import EventBus

from shell.servicios.teclado.actividad import (
    discover_keyboard_device_paths,
    is_key_press_event,
    is_key_release_event,
    select_primary_keyboard,
)
from shell.servicios.teclado.gatos import (
    FRAMES,
    STANDY,
    available_cats,
    cat_choices,
    cat_dir,
    cat_label,
    cats_root,
    standy_uri,
)
from shell.widgets.barra.keyboard_cat import (
    KeyboardCatWidget,
    keyboard_cat_assets_dir,
    pixel_size_for_bar_height,
    typing_floor,
)


def test_pixel_size_tracks_bar_square() -> None:
    assert pixel_size_for_bar_height(55, inset=0, max_size=96) == 55
    assert pixel_size_for_bar_height(55, inset=1, max_size=96) == 53
    assert pixel_size_for_bar_height(120, inset=0, max_size=96) == 96


def test_pixel_size_never_exceeds_bar() -> None:
    assert pixel_size_for_bar_height(40, inset=0, max_size=96) == 40
    assert pixel_size_for_bar_height(0, inset=0, max_size=96) == 1


def test_key_events_ignore_repeat() -> None:
    assert is_key_press_event(1, 1) is True
    assert is_key_press_event(1, 2) is False
    assert is_key_press_event(1, 0) is False
    assert is_key_release_event(1, 0) is True
    assert is_key_release_event(1, 1) is False
    assert is_key_release_event(0, 0) is False


def test_fast_typing_alternates_every_press() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    try:
        cat._on_key_press(30)
        assert cat._frame_index == 0
        cat._on_key_release(30)
        assert cat._typing
        cat._on_key_press(31)
        assert cat._frame_index == 1
        cat._on_key_press(32)
        assert cat._frame_index == 0
        cat._on_key_release(31)
        cat._on_key_release(32)
        assert cat._typing
        assert cat._idle_source_id
        cat._return_to_standy()
        assert cat._shown_pixbuf is cat._standy
        assert not cat._typing
    finally:
        cat.destroy()
        host.destroy()


def test_idle_recovers_from_lost_key_release_and_cleans_up() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    cat._on_key_press(30)
    first_source = cat._idle_source_id
    cat._on_key_press(31)
    assert GLib.MainContext.default().find_source_by_id(first_source) is None
    loop = GLib.MainLoop()
    GLib.timeout_add(250, lambda: (loop.quit(), False)[1])
    loop.run()
    assert not cat._typing
    assert not cat._pressed_codes
    assert cat._idle_source_id == 0
    cat._on_key_press(30)
    source = cat._idle_source_id
    cat.destroy()
    assert GLib.MainContext.default().find_source_by_id(source) is None
    host.destroy()


def test_frames_draw_on_the_same_bar_floor() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    area = mock.Mock()
    area.get_allocated_width.return_value = 55
    area.get_allocated_height.return_value = 55
    try:
        cat._reload_pixbufs(55)
        for typing in (False, True):
            if typing:
                cat._show_frame(0)
            else:
                cat._show_standy()
            cr = mock.Mock()
            with mock.patch("shell.widgets.barra.keyboard_cat.Gdk.cairo_set_source_pixbuf") as paint:
                cat._draw_cat(area, cr)
            _pixbuf, _x, y = paint.call_args.args[1:]
            expected_floor = cat._typing_floor if typing else 1.0
            assert y == 55 - cat._shown_pixbuf.get_height() * expected_floor
            cr.clip.assert_called_once()
    finally:
        cat.destroy()
        host.destroy()


def test_select_primary_prefers_main_keyboard() -> None:
    paths = (
        Path("/dev/input/by-id/usb-MOUSE-if01-event-kbd"),
        Path("/dev/input/by-id/usb-SEMICO_USB_Gaming_Keyboard-event-kbd"),
        Path("/dev/input/by-id/usb-SEMICO_USB_Gaming_Keyboard-if01-event-kbd"),
    )
    assert select_primary_keyboard(paths) == (
        Path("/dev/input/by-id/usb-SEMICO_USB_Gaming_Keyboard-event-kbd"),
    )


def test_discover_prefers_by_id_symlinks(tmp_path: Path) -> None:
    by_id = tmp_path / "by-id"
    by_path = tmp_path / "by-path"
    by_id.mkdir(exist_ok=True)
    by_path.mkdir(exist_ok=True)
    event = tmp_path / "event4"
    event.write_bytes(b"")
    link = by_id / "usb-Test-Keyboard-event-kbd"
    link.symlink_to(event)

    found = discover_keyboard_device_paths(
        by_id=by_id,
        by_path=by_path,
        proc_devices=tmp_path / "missing-proc",
    )
    assert found == (link,)


def test_discover_falls_back_to_proc(tmp_path: Path) -> None:
    by_id = tmp_path / "by-id"
    by_path = tmp_path / "by-path"
    input_root = tmp_path / "input"
    by_id.mkdir(exist_ok=True)
    by_path.mkdir(exist_ok=True)
    input_root.mkdir(exist_ok=True)
    event = input_root / "event4"
    event.write_bytes(b"")
    proc = tmp_path / "devices"
    proc.write_text(
        "\n".join(
            [
                'N: Name="SEMICO USB Gaming Keyboard"',
                "H: Handlers=sysrq kbd leds event4",
                "B: EV=120013",
                "",
                'N: Name="Not A Pointer"',
                "H: Handlers=mouse0 event2",
                "B: EV=17",
                "",
            ]
        ),
        encoding="utf-8",
    )
    found = discover_keyboard_device_paths(
        by_id=by_id,
        by_path=by_path,
        proc_devices=proc,
        input_root=input_root,
    )
    assert found == (event,)


def test_keyboard_cat_assets_exist() -> None:
    assert {"blanco", "demonio_negro", "morado", "mutante", "serafin"} <= set(available_cats())
    for name in available_cats():
        for filename in (STANDY, *FRAMES):
            assert (cats_root() / name / filename).is_file(), (name, filename)
    assert keyboard_cat_assets_dir().name == "morado"  # the default cat


def test_each_cat_brings_its_own_floor() -> None:
    assert typing_floor(cat_dir("morado")) == pytest.approx(207 / 299)
    assert typing_floor(cat_dir("blanco")) == pytest.approx(203 / 299)
    assert typing_floor(cat_dir("mutante")) == pytest.approx(207 / 299)


def test_unknown_or_escaping_cat_falls_back_to_a_real_folder() -> None:
    for name in ("no-existe", "../../identity", "", None):
        assert cat_dir(name) == cats_root() / available_cats()[0]
    assert standy_uri("../blanco") == ""
    assert standy_uri("morado").endswith("/morado/keyboard_standy.svg")
    assert ("morado", "Morado") in cat_choices()


def test_label_comes_from_the_folder_without_the_zip_suffix() -> None:
    assert cat_label("morado") == "Morado"
    assert cat_label("demonio_negro_svg") == "Demonio negro"
    assert cat_label("serafin-svg") == "Serafin"
    assert cat_label("svg") == "Svg"


def test_set_style_swaps_sprites_and_keeps_the_pose() -> None:
    host = Gtk.Box()
    bus = EventBus()
    frames: list[object] = []
    bus.subscribe("keyboard_cat_frame", lambda *_a: frames.append(1))
    cat = KeyboardCatWidget(bus, host)
    try:
        cat.set_style("morado")
        before = cat._standy
        frames.clear()
        cat.set_style("morado")  # same cat: nothing to do
        assert not frames and cat._standy is before
        cat.set_style("blanco")
        assert cat._assets.name == "blanco" and cat._standy is not before
        assert cat._shown_pixbuf is cat._standy and frames
        assert cat._typing_floor == pytest.approx(203 / 299)
        cat._on_key_press(30)
        cat.set_style("morado")
        assert cat._typing and cat._shown_pixbuf is cat._frames[cat._frame_index]
    finally:
        cat.destroy()
        host.destroy()


if __name__ == "__main__":
    import tempfile

    test_pixel_size_tracks_bar_square()
    test_pixel_size_never_exceeds_bar()
    test_key_events_ignore_repeat()
    test_fast_typing_alternates_every_press()
    test_idle_recovers_from_lost_key_release_and_cleans_up()
    test_frames_draw_on_the_same_bar_floor()
    test_select_primary_prefers_main_keyboard()
    with tempfile.TemporaryDirectory() as raw:
        test_discover_prefers_by_id_symlinks(Path(raw))
    with tempfile.TemporaryDirectory() as raw:
        test_discover_falls_back_to_proc(Path(raw))
    test_keyboard_cat_assets_exist()
    print("ok")
