"""Tests for keyboard-cat sizing and input device discovery."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import gi
import pytest

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

from shell.eventbus import EventBus

from shell.servicios.teclado.actividad import KEYBOARD_ACTIVITY as KEYBOARD_ACTIVITY_EVENT
from shell.servicios.teclado.actividad import (
    BTN_LEFT,
    BTN_MIDDLE,
    BTN_RIGHT,
    KEY_PRESS,
    KEY_RELEASE,
    TapDetector,
    classify_event,
    discover_keyboard_device_paths,
    discover_pointer_device_paths,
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
from shell.widgets.barra import keyboard_cat as keyboard_cat_module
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


def _run_loop(ms: int) -> None:
    loop = GLib.MainLoop()
    GLib.timeout_add(ms, lambda: (loop.quit(), False)[1])
    loop.run()


def test_fast_typing_alternates_every_press_and_rolls_over() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    try:
        cat._on_key_press(30)
        assert cat._typing and cat._frame_index == 0
        cat._on_key_press(31)  # rollover: next key before releasing the first
        assert cat._frame_index == 1
        cat._on_key_release(30)
        assert cat._typing and cat._frame_index == 1  # 31 still down
        cat._on_key_press(32)
        assert cat._frame_index == 0
        cat._on_key_release(31)
        cat._on_key_release(32)
        assert cat._typing and cat._idle_source_id  # quick tap: shown 60 ms
        _run_loop(90)
        assert not cat._typing and cat._shown_pixbuf is cat._standy
    finally:
        cat.destroy()
        host.destroy()


def test_holding_keeps_the_paw_down_until_release() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    try:
        cat._on_key_press(30)
        frame = cat._shown_pixbuf
        _run_loop(250)
        assert cat._typing and cat._shown_pixbuf is frame and not cat._idle_source_id
        cat._on_key_release(30)  # held longer than the minimum: up at once
        assert not cat._typing and cat._shown_pixbuf is cat._standy
    finally:
        cat.destroy()
        host.destroy()


def test_clicks_alternate_paws_like_keys() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    try:
        frames = []
        for button in (BTN_LEFT, BTN_LEFT, BTN_LEFT, BTN_RIGHT):
            cat._on_key_press(button)
            frames.append(cat._frame_index)
            cat._on_key_release(button)
        assert frames == [0, 1, 0, 1]
    finally:
        cat.destroy()
        host.destroy()


def test_reset_forgets_lost_releases_and_destroy_cleans_up() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    cat._on_key_press(30)
    cat._on_keyboard_activity({"kind": "reset", "code": -1})
    assert not cat._typing and not cat._pressed_codes
    cat._on_key_press(30)
    cat._on_key_release(30)
    source = cat._idle_source_id
    assert source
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



def test_discover_pointers_reads_mouse_handlers(tmp_path: Path) -> None:
    for name in ("event4", "event5", "event6"):
        (tmp_path / name).write_bytes(b"")
    proc = tmp_path / "devices"
    proc.write_text(
        'N: Name="Keyboard"\nH: Handlers=sysrq kbd leds event4\nB: EV=120013\n\n'
        'N: Name="ELAN Mouse"\nH: Handlers=event5 mouse0\nB: EV=17\n\n'
        'N: Name="ELAN Touchpad"\nH: Handlers=event6 mouse1\nB: EV=1b\n\n'
        'N: Name="Gone"\nH: Handlers=event9 mouse2\nB: EV=17\n\n'
        'N: Name="Accelerometer"\nH: Handlers=event7 js0\nB: EV=9\n',
        encoding="utf-8",
    )
    found = discover_pointer_device_paths(proc_devices=proc, input_root=tmp_path)
    assert found == (tmp_path / "event5", tmp_path / "event6")


def test_clicks_and_keys_are_reported_but_not_other_buttons() -> None:
    assert classify_event(1, BTN_LEFT, 1, 0.0) == [(KEY_PRESS, BTN_LEFT)]
    assert classify_event(1, BTN_RIGHT, 0, 0.0) == [(KEY_RELEASE, BTN_RIGHT)]
    assert classify_event(1, 30, 1, 0.0) == [(KEY_PRESS, 30)]
    assert classify_event(1, 30, 2, 0.0) == []  # key repeat
    assert classify_event(1, 0x14A, 1, 0.0) == []  # BTN_TOUCH alone is no click
    assert classify_event(1, 0x130, 1, 0.0) == []  # gamepad BTN_SOUTH
    assert classify_event(2, 0, 5, 0.0) == []  # pointer motion (EV_REL)


def _touch(tap: TapDetector, tool: int, start: float, end: float, click: bool = False):
    found = []
    found += classify_event(1, tool, 1, start, tap)
    found += classify_event(1, 0x14A, 1, start, tap)
    if click:
        found += classify_event(1, BTN_LEFT, 1, start + 0.05, tap)
        found += classify_event(1, BTN_LEFT, 0, start + 0.08, tap)
    found += classify_event(1, 0x14A, 0, end, tap)
    found += classify_event(1, tool, 0, end, tap)
    return found


def test_touchpad_taps_become_clicks_like_tap_to_click() -> None:
    tap = TapDetector()
    assert _touch(tap, 0x145, 1.0, 1.1) == [(KEY_PRESS, BTN_LEFT), (KEY_RELEASE, BTN_LEFT)]
    assert _touch(tap, 0x14D, 2.0, 2.1) == [(KEY_PRESS, BTN_RIGHT), (KEY_RELEASE, BTN_RIGHT)]
    assert _touch(tap, 0x14E, 3.0, 3.1) == [(KEY_PRESS, BTN_MIDDLE), (KEY_RELEASE, BTN_MIDDLE)]
    assert _touch(tap, 0x145, 4.0, 4.6) == []  # long touch: moving the pointer
    # A physical clickpad press counts once, not again as a tap.
    assert _touch(tap, 0x145, 5.0, 5.1, click=True) == [(KEY_PRESS, BTN_LEFT), (KEY_RELEASE, BTN_LEFT)]


def test_rotation_by_presses_swaps_cat_and_off_brings_back_the_base() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    try:
        base = cat._assets
        cat.configure_rotation("presses", 15, 3)
        for code in (30, 31):
            cat._on_key_press(code)
            cat._on_key_release(code)
        assert cat._assets == base
        cat._on_key_press(BTN_LEFT)  # clicks count too
        rotated = cat._assets
        assert rotated != base and rotated.name in available_cats()
        cat.set_style(cat._base_style)  # another cat setting changed: keep it
        assert cat._assets == rotated
        cat.configure_rotation("off", 15, 3)
        assert cat._assets == base
        cat._on_key_press(32)
        assert cat._assets == base
    finally:
        cat.destroy()
        host.destroy()


def test_rotation_by_time_uses_one_timer_and_never_repeats_the_cat() -> None:
    host = Gtk.Box()
    cat = KeyboardCatWidget(EventBus(), host)
    try:
        with mock.patch.object(keyboard_cat_module.GLib, "timeout_add_seconds", return_value=4242) as timer, \
                mock.patch.object(keyboard_cat_module.GLib, "source_remove") as remove:
            cat.configure_rotation("time", 2, 500)
            timer.assert_called_once_with(120, cat._rotate_on_timer)
            for _ in range(10):
                before = cat._assets
                assert cat._rotate_on_timer() is True
                assert cat._assets != before
            cat.configure_rotation("time", 2, 500)  # unchanged: same timer
            assert timer.call_count == 1
            cat.configure_rotation("off", 2, 500)
            remove.assert_called_once_with(4242)
            cat._rotation_source_id = 0
    finally:
        cat.destroy()
        host.destroy()



def _service_with_fake_device():
    import os
    import struct
    import threading

    from shell.servicios.teclado.actividad import KeyboardActivityService

    bus = EventBus()
    got = []
    bus.subscribe(KEYBOARD_ACTIVITY_EVENT, got.append)
    service = KeyboardActivityService(bus)
    service._wake_r, service._wake_w = os.pipe2(os.O_NONBLOCK)
    device_r, device_w = os.pipe2(os.O_NONBLOCK)
    watch_r, watch_w = os.pipe2(os.O_NONBLOCK)
    handle = open(device_r, "rb", buffering=0)
    write = lambda code, value: os.write(device_w, struct.pack("llHHI", 0, 0, 1, code, value))
    result = []
    thread = threading.Thread(target=lambda: result.append(service._poll_devices([handle], watch_r)))
    service.test_watch_r = watch_r
    return service, got, write, (device_w, watch_w), thread, result, handle


def test_reader_sleeps_until_events_and_stops_on_close() -> None:
    import os
    import time

    service, got, write, (device_w, watch_w), thread, result, handle = _service_with_fake_device()
    thread.start()
    write(30, 1); write(30, 0); write(BTN_LEFT, 1)
    deadline = time.monotonic() + 2
    while len(got) < 3 and time.monotonic() < deadline:
        time.sleep(0.01)
    assert [(e["kind"], e["code"]) for e in got] == [
        (KEY_PRESS, 30), (KEY_RELEASE, 30), (KEY_PRESS, BTN_LEFT)]
    service.close()  # wakes the select through the pipe, no polling needed
    thread.join(1)
    assert not thread.is_alive() and result == [False]
    handle.close(); os.close(device_w); os.close(watch_w)


def test_reader_reopens_on_hotplug_and_when_a_device_goes_away() -> None:
    import os
    import struct

    service, got, write, (device_w, watch_w), thread, result, handle = _service_with_fake_device()
    write(30, 1)
    os.write(watch_w, struct.pack("iIII", 1, 0x100, 0, 0))  # IN_CREATE, same wake-up as the key
    thread.start(); thread.join(1)
    assert result == [True] and got[0]["code"] == 30
    with pytest.raises(BlockingIOError):  # the notice was consumed, or it would loop
        os.read(service.test_watch_r, 1)
    service2, _got, _write, (device_w2, watch_w2), thread2, result2, handle2 = _service_with_fake_device()
    os.write(watch_w2, struct.pack("iIII", 1, 0x200, 0, 0))  # IN_DELETE: reopen at once
    os.close(device_w2)  # unplugged: read gives EOF
    thread2.start(); thread2.join(1)
    assert result2 == [False]
    for item in (handle, handle2):
        item.close()
    for fd in (device_w, watch_w, watch_w2, service.test_watch_r, service2.test_watch_r, service._wake_r, service._wake_w, service2._wake_r, service2._wake_w):
        os.close(fd)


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
