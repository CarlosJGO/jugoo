"""Translate validated phone messages into pointer moves and wtype keystrokes."""

from __future__ import annotations

import logging
import math
import shutil
import subprocess
from typing import Callable, Protocol

LOGGER = logging.getLogger(__name__)

MAX_MOVE = 400.0
MAX_SCROLL = 400.0
MAX_TEXT = 2000
SCROLL_UNITS_PER_PX = 4

KEYS: dict[str, tuple[str, ...]] = {
    "enter": ("-k", "Return"),
    "backspace": ("-k", "BackSpace"),
    "delete": ("-k", "Delete"),
    "escape": ("-k", "Escape"),
    "tab": ("-k", "Tab"),
    "space": ("-k", "space"),
    "left": ("-k", "Left"),
    "right": ("-k", "Right"),
    "up": ("-k", "Up"),
    "down": ("-k", "Down"),
    "home": ("-k", "Home"),
    "end": ("-k", "End"),
    "page_up": ("-k", "Prior"),
    "page_down": ("-k", "Next"),
    "super": ("-M", "logo", "-m", "logo"),
    "copy": ("-M", "ctrl", "c", "-m", "ctrl"),
    "paste": ("-M", "ctrl", "v", "-m", "ctrl"),
    "undo": ("-M", "ctrl", "z", "-m", "ctrl"),
    "select_all": ("-M", "ctrl", "a", "-m", "ctrl"),
    "volume_up": ("-k", "XF86AudioRaiseVolume"),
    "volume_down": ("-k", "XF86AudioLowerVolume"),
    "mute": ("-k", "XF86AudioMute"),
    "play_pause": ("-k", "XF86AudioPlay"),
    "next": ("-k", "XF86AudioNext"),
    "previous": ("-k", "XF86AudioPrev"),
}


class Pointer(Protocol):
    def move(self, dx: float, dy: float) -> None: ...

    def button(self, name: str, pressed: bool) -> None: ...

    def click(self, name: str) -> None: ...

    def scroll(self, vertical: int, horizontal: int = 0) -> None: ...

    def release_all(self) -> None: ...


def run_wtype(args: tuple[str, ...] | list[str]) -> None:
    executable = shutil.which("wtype")
    if executable is None:
        LOGGER.warning("wtype no está instalado; no se puede escribir desde el móvil")
        return
    try:
        subprocess.run(
            [executable, *args],
            check=False,
            timeout=5,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        LOGGER.exception("wtype falló")


def _number(value: object, limit: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    if not math.isfinite(number):
        return 0.0
    return max(-limit, min(limit, number))


def clean_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    text = value[:MAX_TEXT].replace("\r\n", "\n").replace("\r", "\n")
    return "".join(ch for ch in text if ch == "\n" or ch == "\t" or ch >= " ")


class RemoteInput:
    """Applies one decoded JSON message; unknown or malformed input is ignored."""

    def __init__(
        self,
        pointer: Pointer,
        *,
        keystrokes: Callable[[tuple[str, ...] | list[str]], None] = run_wtype,
    ) -> None:
        self._pointer = pointer
        self._keystrokes = keystrokes

    def handle(self, message: object) -> bool:
        if not isinstance(message, dict):
            return False
        kind = message.get("t")
        if kind == "move":
            dx = _number(message.get("dx"), MAX_MOVE)
            dy = _number(message.get("dy"), MAX_MOVE)
            if dx or dy:
                self._pointer.move(dx, dy)
            return True
        if kind == "button":
            name = message.get("b")
            action = message.get("a", "click")
            if name not in ("left", "right", "middle"):
                return False
            if action == "click":
                self._pointer.click(name)
            elif action in ("down", "up"):
                self._pointer.button(name, action == "down")
            else:
                return False
            return True
        if kind == "scroll":
            dy = _number(message.get("dy"), MAX_SCROLL)
            dx = _number(message.get("dx"), MAX_SCROLL)
            vertical = round(dy * SCROLL_UNITS_PER_PX)
            horizontal = round(-dx * SCROLL_UNITS_PER_PX)
            if vertical or horizontal:
                self._pointer.scroll(vertical, horizontal)
            return True
        if kind == "text":
            text = clean_text(message.get("s"))
            if not text:
                return False
            self._keystrokes(["--", text])
            return True
        if kind == "key":
            args = KEYS.get(message.get("k"))  # type: ignore[arg-type]
            if args is None:
                return False
            self._keystrokes(args)
            return True
        return False

    def reset(self) -> None:
        self._pointer.release_all()
