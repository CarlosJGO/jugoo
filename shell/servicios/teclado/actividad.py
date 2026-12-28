"""Listen for global key presses and clicks via Linux evdev without extra packages.

Opens the ``/dev/input`` keyboard node plus mice/touchpads in a background
thread and emits ``KEYBOARD_ACTIVITY`` on the EventBus (clicks arrive as
presses of ``BTN_LEFT``/``BTN_RIGHT``/...). The kernel is asked to deliver
only key/button events, so moving the pointer never wakes the thread.
Requires read access to those nodes (typically the ``input`` group).
"""

from __future__ import annotations

from pathlib import Path
import ctypes
import fcntl
import os
import select
import struct
import threading
from typing import Iterable

from ...eventbus import EventBus

KEYBOARD_ACTIVITY = "keyboard_activity"
NO_PERMISSION = "no_permission"  # estado del lector: ver permiso.py
KEYBOARD_LISTENER_STATUS = "keyboard_listener_status"

# Payload kinds for KEYBOARD_ACTIVITY.
KEY_PRESS = "press"
KEY_RELEASE = "release"
# Devices were (re)opened: forget keys held before (their release may be lost).
KEY_RESET = "reset"

# Linux input_event on 64-bit: timeval (2× long) + type + code + value.
_EVENT_FORMAT = "llHHI"
_EVENT_SIZE = struct.calcsize(_EVENT_FORMAT)
_EV_KEY = 0x01
_KEY_RELEASE_VALUE = 0
_KEY_PRESS_VALUE = 1
_KEY_REPEAT_VALUE = 2

_INPUT_BY_ID = Path("/dev/input/by-id")
_INPUT_BY_PATH = Path("/dev/input/by-path")
_PROC_DEVICES = Path("/proc/bus/input/devices")
# Without devices (or without inotify): look again this often.
_RESCAN_INTERVAL_SEC = 5.0
# After a node appears in /dev/input, give udev time for permissions/links.
_HOTPLUG_SETTLE_SEC = 1.5
_IN_CREATE, _IN_DELETE = 0x100, 0x200
# Events per read(): one syscall per batch instead of per event.
_READ_BATCH = 64

# Pointer buttons (linux/input-event-codes.h).
BTN_LEFT = 0x110
BTN_RIGHT = 0x111
BTN_MIDDLE = 0x112
_BTN_MOUSE_LAST = 0x117
# Touchpad contact: libinput turns a short touch into a click (tap-to-click)
# in user space, so the kernel never sends BTN_LEFT for it.
_BTN_TOUCH = 0x14A
_BTN_TOOL_FINGERS = {0x145: 1, 0x14D: 2, 0x14E: 3, 0x14F: 4, 0x148: 5}
_TAP_MAX_SEC = 0.18
_TAP_BUTTONS = {1: BTN_LEFT, 2: BTN_RIGHT, 3: BTN_MIDDLE}
# Codes 0x100-0x15f are buttons (mouse, joystick, digitizer), not keys.
_BTN_FIRST, _BTN_END = 0x100, 0x160

# EVIOCSMASK = _IOW('E', 0x93, struct input_mask{u32 type, u32 size, u64 ptr}).
_EVIOCSMASK = 0x40104593


# Codes of the left half of the keyboard (physical position, any layout).
_LEFT_KEYS = frozenset((*range(1, 7), *range(15, 21), *range(29, 35), *range(41, 49), 56, *range(58, 64), 86, 125))
_KEY_SPACE = 57


def lado(code: int) -> int | None:
    """Hand of a key or click: 0 left, 1 right, None either (space, middle click)."""
    if code in (_KEY_SPACE, BTN_MIDDLE):
        return None
    return 0 if code in _LEFT_KEYS or code == BTN_LEFT else 1


def is_pointer_button(code: int) -> bool:
    return BTN_LEFT <= code <= _BTN_MOUSE_LAST


def _is_keyboard_key(code: int) -> bool:
    return not _BTN_FIRST <= code < _BTN_END


def discover_keyboard_device_paths(
    *,
    by_id: Path = _INPUT_BY_ID,
    by_path: Path = _INPUT_BY_PATH,
    proc_devices: Path = _PROC_DEVICES,
    input_root: Path = Path("/dev/input"),
) -> tuple[Path, ...]:
    """Return the best single keyboard event node (avoids duplicate press/release)."""
    found: list[Path] = []
    seen: set[Path] = set()

    for root, pattern in ((by_id, "*-event-kbd"), (by_path, "*-event-kbd")):
        if not root.is_dir():
            continue
        for link in sorted(root.glob(pattern)):
            try:
                resolved = link.resolve()
            except OSError:
                continue
            if resolved in seen:
                continue
            seen.add(resolved)
            found.append(link)

    if not found:
        for event_name in _event_names_from_proc(proc_devices):
            path = input_root / event_name
            try:
                resolved = path.resolve()
            except OSError:
                resolved = path
            if resolved in seen or not path.exists():
                continue
            seen.add(resolved)
            found.append(path)

    return select_primary_keyboard(tuple(found))


def discover_pointer_device_paths(
    *,
    proc_devices: Path = _PROC_DEVICES,
    input_root: Path = Path("/dev/input"),
) -> tuple[Path, ...]:
    """Mice and touchpads: every node with a ``mouseN`` handler and buttons."""
    return tuple(
        input_root / event
        for event in _event_names_from_proc(proc_devices, _looks_like_pointer)
        if (input_root / event).exists()
    )


def select_primary_keyboard(paths: tuple[Path, ...]) -> tuple[Path, ...]:
    """Pick one node so the same physical key is not reported twice."""
    if not paths:
        return ()
    # Extra HID interfaces are often ``…-if01-event-kbd`` (media/mouse).
    primary = [path for path in paths if "-if" not in path.name.casefold()]
    candidates = primary or list(paths)

    def score(path: Path) -> tuple[int, int, str]:
        name = path.name.casefold()
        return (
            0 if "keyboard" in name else 1,
            1 if "mouse" in name else 0,
            name,
        )

    candidates.sort(key=score)
    return (candidates[0],)


def _event_names_from_proc(proc_devices: Path, looks_like=None) -> tuple[str, ...]:
    """Parse ``/proc/bus/input/devices`` for nodes that look like keyboards."""
    looks_like = looks_like or _looks_like_keyboard
    try:
        text = proc_devices.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ()

    names: list[str] = []
    name = ""
    handlers = ""
    ev_bits = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if looks_like(name, handlers, ev_bits):
                event = _event_handler(handlers)
                if event is not None:
                    names.append(event)
            name = ""
            handlers = ""
            ev_bits = ""
            continue
        if line.startswith("N: Name="):
            name = line[8:].strip().strip('"')
        elif line.startswith("H: Handlers="):
            handlers = line[12:].strip()
        elif line.startswith("B: EV="):
            ev_bits = line[6:].strip()
    if looks_like(name, handlers, ev_bits):
        event = _event_handler(handlers)
        if event is not None:
            names.append(event)
    return tuple(names)


def _looks_like_keyboard(name: str, handlers: str, ev_bits: str) -> bool:
    if "kbd" not in handlers.split():
        return False
    if not _has_ev_key(ev_bits):
        return False
    lowered = name.casefold()
    if "keyboard" in lowered:
        return True
    # Real keyboards expose LEDs; many consumer-control interfaces do not.
    return "leds" in handlers.split()


def _looks_like_pointer(_name: str, handlers: str, ev_bits: str) -> bool:
    return any(token.startswith("mouse") for token in handlers.split()) and _has_ev_key(ev_bits)


def _has_ev_key(ev_bits: str) -> bool:
    try:
        return bool(int(ev_bits, 16) & _EV_KEY)
    except ValueError:
        return False


def _event_handler(handlers: str) -> str | None:
    for token in handlers.split():
        if token.startswith("event"):
            return token
    return None


def is_key_press_event(event_type: int, value: int) -> bool:
    """True only for the initial key-down (ignore repeats and releases)."""
    return event_type == _EV_KEY and value == _KEY_PRESS_VALUE


def is_key_release_event(event_type: int, value: int) -> bool:
    """True for key-up."""
    return event_type == _EV_KEY and value == _KEY_RELEASE_VALUE


class TapDetector:
    """Short touchpad contact -> click, as libinput's tap-to-click does:
    one finger is a left click, two a right click, three a middle click."""

    def __init__(self) -> None:
        self._down_at: float | None = None
        self._fingers = 0
        self._clicked = False

    def feed(self, code: int, value: int, when: float) -> list[tuple[str, int]]:
        if code in _BTN_TOOL_FINGERS:
            if value:
                self._fingers = max(self._fingers, _BTN_TOOL_FINGERS[code])
            return []
        if is_pointer_button(code):
            # A real (clickpad) press during the touch: that one counts.
            self._clicked = True
            return []
        if code != _BTN_TOUCH:
            return []
        if value:
            self._down_at, self._fingers, self._clicked = when, max(self._fingers, 1), False
            return []
        down_at, fingers, clicked = self._down_at, self._fingers, self._clicked
        self._down_at, self._fingers, self._clicked = None, 0, False
        button = _TAP_BUTTONS.get(fingers)
        if down_at is None or clicked or button is None or when - down_at > _TAP_MAX_SEC:
            return []
        return [(KEY_PRESS, button), (KEY_RELEASE, button)]


def _deliver_only_key_events(fd: int) -> bool:
    """EVIOCSMASK: the kernel drops motion/scan/LED events (and the empty
    SYN_REPORTs they leave), so the reader sleeps while the pointer moves."""
    types = ctypes.create_string_buffer((1 << _EV_KEY).to_bytes(8, "little"), 8)
    try:
        fcntl.ioctl(fd, _EVIOCSMASK, struct.pack("IIQ", 0, 8, ctypes.addressof(types)))
    except OSError:
        return False
    return True


def _listen_paths() -> tuple[Path, ...]:
    """The keyboard plus every pointer, each physical node once."""
    paths: list[Path] = []
    seen: set[Path] = set()
    for path in (*discover_keyboard_device_paths(), *discover_pointer_device_paths()):
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        if resolved not in seen:
            seen.add(resolved)
            paths.append(path)
    return tuple(paths)


def _watch_input_dir(root: str = "/dev/input") -> int:
    """inotify fd that turns readable when an input node appears or goes
    away, so hot-plug needs no periodic rescans; -1 if unavailable."""
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    except (OSError, AttributeError):
        return -1
    if fd < 0:
        return -1
    if libc.inotify_add_watch(fd, root.encode(), _IN_CREATE | _IN_DELETE) < 0:
        os.close(fd)
        return -1
    return fd


def _drain_fd(fd: int) -> bytes:
    """Empty a non-blocking fd (pending inotify records) so it stops being ready."""
    data = b""
    try:
        while chunk := os.read(fd, 4096):
            data += chunk
    except OSError:
        pass
    return data


def _node_created(records: bytes) -> bool:
    """True if inotify records (struct inotify_event) include an IN_CREATE."""
    offset = 0
    while offset + 16 <= len(records):
        _wd, mask, _cookie, length = struct.unpack_from("iIII", records, offset)
        if mask & _IN_CREATE:
            return True
        offset += 16 + length
    return False


class KeyboardActivityService:
    """Background reader that fans out key activity onto the EventBus.

    It sleeps in ``select`` until a key/button event, a hot-plug change in
    ``/dev/input`` or ``close()``: no periodic wake-ups while devices exist.
    """

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._permission_warned = False
        self._status = ""
        self._wake_r = self._wake_w = -1
        self._wanted = False
        self._paused = False

    def start(self) -> None:
        self._wanted = True
        if self._paused or self._thread is not None:
            return
        self._stop_event.clear()
        self._wake_r, self._wake_w = os.pipe2(os.O_NONBLOCK | os.O_CLOEXEC)
        self._thread = threading.Thread(
            target=self._run,
            name="keyboard-activity",
            daemon=True,
        )
        self._thread.start()

    def close(self) -> None:
        self._wanted = False
        self._stop()

    def pause(self, paused: bool) -> None:
        """Nobody sees the cat: the devices are closed, not just ignored."""
        if paused == self._paused:
            return
        self._paused = paused
        if not self._wanted:
            return
        if paused:
            self._stop()
            # Keys still held: their release will not be seen.
            self._event_bus.emit(KEYBOARD_ACTIVITY, {"kind": KEY_RESET, "code": -1})
        else:
            self.start()

    def _stop(self) -> None:
        self._stop_event.set()
        if self._wake_w >= 0:
            try:
                os.write(self._wake_w, b"x")
            except OSError:
                pass
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None
        for fd in (self._wake_r, self._wake_w):
            if fd >= 0:
                try:
                    os.close(fd)
                except OSError:
                    pass
        self._wake_r = self._wake_w = -1

    @property
    def status(self) -> str:
        """Last KEYBOARD_LISTENER_STATUS emitted, for who subscribes later."""
        return self._status

    def _set_status(self, status: str) -> None:
        if status != self._status:
            self._status = status
            self._event_bus.emit(KEYBOARD_LISTENER_STATUS, status)

    def _run(self) -> None:
        watch = _watch_input_dir()
        try:
            while not self._stop_event.is_set():
                handles = self._open_devices(_listen_paths())
                if not handles:
                    self._stop_event.wait(_RESCAN_INTERVAL_SEC)
                    continue
                self._event_bus.emit(KEYBOARD_ACTIVITY, {"kind": KEY_RESET, "code": -1})
                try:
                    hotplug = self._poll_devices(handles, watch)
                finally:
                    for handle in handles:
                        try:
                            handle.close()
                        except OSError:
                            pass
                if hotplug:
                    self._stop_event.wait(_HOTPLUG_SETTLE_SEC)
                    _drain_fd(watch)  # one reopen for the whole burst of nodes
        finally:
            if watch >= 0:
                os.close(watch)

    def _open_devices(self, paths: Iterable[Path]) -> list:
        opened = []
        denied = False
        for path in paths:
            try:
                handle = open(path, "rb", buffering=0)
            except PermissionError:
                denied = True
                continue
            except OSError:
                continue
            try:
                flags = fcntl.fcntl(handle.fileno(), fcntl.F_GETFL)
                fcntl.fcntl(handle.fileno(), fcntl.F_SETFL, flags | os.O_NONBLOCK)
            except OSError:
                handle.close()
                continue
            _deliver_only_key_events(handle.fileno())
            opened.append(handle)
        if opened:
            self._set_status("listening")
        elif denied:
            self._set_status(NO_PERMISSION)
            if not self._permission_warned:
                self._permission_warned = True
                print(
                    "Jugoo keyboard cat: no read access to /dev/input "
                    "(sudo usermod -aG input \"$USER\" && re-login, "
                    "or: sg input -c jugoo)."
                )
        else:
            self._set_status("no_device")
        return opened

    def _poll_devices(self, handles: list, watch: int = -1) -> bool:
        """Read until stopped, a device goes away or /dev/input changes.
        True: a node appeared, reopen after udev settles; False: reopen now."""
        fileno_map = {handle.fileno(): handle for handle in handles}
        taps = {fd: TapDetector() for fd in fileno_map}
        waits = [*fileno_map, *(fd for fd in (self._wake_r, watch) if fd >= 0)]
        # Without inotify, fall back to reopening every few seconds.
        timeout = None if watch >= 0 else _RESCAN_INTERVAL_SEC
        while not self._stop_event.is_set():
            try:
                ready, _, _ = select.select(waits, [], [], timeout)
            except (ValueError, OSError):
                return False
            if not ready:
                return False
            gone = False
            for fd in ready:
                handle = fileno_map.get(fd)
                if handle is None:
                    continue
                events, lost = self._drain_key_events(handle, taps[fd])
                gone = gone or lost
                for kind, code in events:
                    self._event_bus.emit(KEYBOARD_ACTIVITY, {"kind": kind, "code": code})
            if watch in ready:
                # A new node needs udev to settle first; a removal does not.
                return _node_created(_drain_fd(watch))
            if gone:
                return False
        return False

    def _drain_key_events(
        self, handle, tap: TapDetector | None = None
    ) -> tuple[list[tuple[str, int]], bool]:
        """Events read now, and whether the device is gone (unplugged)."""
        events: list[tuple[str, int]] = []
        while True:
            try:
                raw = handle.read(_EVENT_SIZE * _READ_BATCH)
            except BlockingIOError:
                break
            except OSError:
                return events, True
            if raw is None:
                break
            if len(raw) < _EVENT_SIZE:
                return events, True
            whole = len(raw) - len(raw) % _EVENT_SIZE
            for sec, usec, event_type, code, value in struct.iter_unpack(_EVENT_FORMAT, raw[:whole]):
                events.extend(classify_event(event_type, int(code), value, sec + usec / 1e6, tap))
            if len(raw) < _EVENT_SIZE * _READ_BATCH:
                break
        return events, False


def classify_event(
    event_type: int, code: int, value: int, when: float, tap: TapDetector | None = None
) -> list[tuple[str, int]]:
    """Keys and pointer buttons -> press/release; touchpad taps -> a click.
    Key repeats (value=2) and other buttons are ignored on purpose."""
    if event_type != _EV_KEY:
        return []
    found = tap.feed(code, value, when) if tap is not None else []
    if not (_is_keyboard_key(code) or is_pointer_button(code)):
        return found
    if is_key_press_event(event_type, value):
        found.append((KEY_PRESS, code))
    elif is_key_release_event(event_type, value):
        found.append((KEY_RELEASE, code))
    return found
