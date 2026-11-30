"""Virtual pointer through /dev/uinput (raw ioctls, no python-evdev needed)."""

from __future__ import annotations

import fcntl
import os
import struct
import time
from typing import Callable

UINPUT_PATH = "/dev/uinput"

_UI_DEV_CREATE = 0x5501
_UI_DEV_DESTROY = 0x5502
_UI_SET_EVBIT = 0x40045564
_UI_SET_KEYBIT = 0x40045565
_UI_SET_RELBIT = 0x40045566
_UINPUT_SETUP_FORMAT = "HHHH80sI"
_UI_DEV_SETUP = (
    (1 << 30) | (struct.calcsize(_UINPUT_SETUP_FORMAT) << 16) | (ord("U") << 8) | 3
)

EV_SYN = 0x00
EV_KEY = 0x01
EV_REL = 0x02
SYN_REPORT = 0

REL_X = 0x00
REL_Y = 0x01
REL_HWHEEL = 0x06
REL_WHEEL = 0x08
REL_WHEEL_HI_RES = 0x0B
REL_HWHEEL_HI_RES = 0x0C

BTN_LEFT = 0x110
BTN_RIGHT = 0x111
BTN_MIDDLE = 0x112

BUTTONS = {"left": BTN_LEFT, "right": BTN_RIGHT, "middle": BTN_MIDDLE}

_BUS_VIRTUAL = 0x06
_WHEEL_NOTCH = 120
_EVENT_FORMAT = "llHHi"
DEVICE_NAME = "Jugoo Remote Pointer"


class UinputUnavailable(OSError):
    """Raised when /dev/uinput cannot be opened (missing module or permissions)."""


class UinputPointer:
    """Relative mouse with three buttons and hi-res scrolling."""

    def __init__(
        self,
        *,
        path: str = UINPUT_PATH,
        opener: Callable[[str, int], int] = os.open,
        ioctl: Callable[..., object] = fcntl.ioctl,
        writer: Callable[[int, bytes], int] = os.write,
        closer: Callable[[int], None] = os.close,
    ) -> None:
        self._ioctl = ioctl
        self._writer = writer
        self._closer = closer
        self._fd: int | None = None
        self._rest_x = 0.0
        self._rest_y = 0.0
        self._wheel_v = 0
        self._wheel_h = 0
        try:
            fd = opener(path, os.O_WRONLY | os.O_NONBLOCK)
        except OSError as exc:
            raise UinputUnavailable(exc.errno, f"{path}: {exc.strerror}") from exc
        try:
            self._setup(fd)
        except OSError:
            closer(fd)
            raise
        self._fd = fd

    def _setup(self, fd: int) -> None:
        self._ioctl(fd, _UI_SET_EVBIT, EV_KEY)
        for code in BUTTONS.values():
            self._ioctl(fd, _UI_SET_KEYBIT, code)
        self._ioctl(fd, _UI_SET_EVBIT, EV_REL)
        for code in (REL_X, REL_Y, REL_WHEEL, REL_HWHEEL, REL_WHEEL_HI_RES, REL_HWHEEL_HI_RES):
            self._ioctl(fd, _UI_SET_RELBIT, code)
        setup = struct.pack(
            _UINPUT_SETUP_FORMAT,
            _BUS_VIRTUAL,
            0x1209,
            0x4A47,
            1,
            DEVICE_NAME.encode(),
            0,
        )
        self._ioctl(fd, _UI_DEV_SETUP, setup)
        self._ioctl(fd, _UI_DEV_CREATE)

    @property
    def is_open(self) -> bool:
        return self._fd is not None

    def move(self, dx: float, dy: float) -> None:
        total_x = dx + self._rest_x
        total_y = dy + self._rest_y
        step_x = int(total_x)
        step_y = int(total_y)
        self._rest_x = total_x - step_x
        self._rest_y = total_y - step_y
        events = []
        if step_x:
            events.append((EV_REL, REL_X, step_x))
        if step_y:
            events.append((EV_REL, REL_Y, step_y))
        self._emit(events)

    def button(self, name: str, pressed: bool) -> None:
        code = BUTTONS.get(name)
        if code is None:
            raise ValueError(f"unknown button: {name}")
        self._emit([(EV_KEY, code, 1 if pressed else 0)])

    def click(self, name: str) -> None:
        self.button(name, True)
        self.button(name, False)

    def scroll(self, vertical: int, horizontal: int = 0) -> None:
        """Scroll in hi-res units (120 = one wheel notch); positive vertical is up."""
        events = []
        if vertical:
            events.append((EV_REL, REL_WHEEL_HI_RES, vertical))
            self._wheel_v += vertical
            notches = int(self._wheel_v / _WHEEL_NOTCH)
            if notches:
                self._wheel_v -= notches * _WHEEL_NOTCH
                events.append((EV_REL, REL_WHEEL, notches))
        if horizontal:
            events.append((EV_REL, REL_HWHEEL_HI_RES, horizontal))
            self._wheel_h += horizontal
            notches = int(self._wheel_h / _WHEEL_NOTCH)
            if notches:
                self._wheel_h -= notches * _WHEEL_NOTCH
                events.append((EV_REL, REL_HWHEEL, notches))
        self._emit(events)

    def release_all(self) -> None:
        if self._fd is None:
            return
        self._emit([(EV_KEY, code, 0) for code in BUTTONS.values()])

    def close(self) -> None:
        fd = self._fd
        if fd is None:
            return
        try:
            self.release_all()
            self._ioctl(fd, _UI_DEV_DESTROY)
        except OSError:
            pass
        finally:
            self._fd = None
            self._closer(fd)

    def _emit(self, events: list[tuple[int, int, int]]) -> None:
        if not events or self._fd is None:
            return
        now = time.time()
        sec = int(now)
        usec = int((now - sec) * 1_000_000)
        payload = b"".join(
            struct.pack(_EVENT_FORMAT, sec, usec, kind, code, value)
            for kind, code, value in events
        )
        payload += struct.pack(_EVENT_FORMAT, sec, usec, EV_SYN, SYN_REPORT, 0)
        self._writer(self._fd, payload)
