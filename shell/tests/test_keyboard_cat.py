"""Tests for the keyboard/pointer reader behind the bar cat (devices and events)."""

from __future__ import annotations

from pathlib import Path

import pytest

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


def test_key_events_ignore_repeat() -> None:
    assert is_key_press_event(1, 1) is True
    assert is_key_press_event(1, 2) is False
    assert is_key_press_event(1, 0) is False
    assert is_key_release_event(1, 0) is True
    assert is_key_release_event(1, 1) is False
    assert is_key_release_event(0, 0) is False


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
