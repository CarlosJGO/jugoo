"""Bar-block grow/shrink for popups.

The live flight is disabled: resizing or swapping a frozen picture left empty
windows that sometimes never hid. ``emerge_rect`` stays for geometry tests and
a future approach that does not steal show/hide.
"""

from __future__ import annotations

from collections.abc import Callable

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import Gtk

Rect = tuple[int, int, int, int]


def emerge_duration_ms() -> int:
    return 0


def emerge_rect(origin: Rect, dest: Rect, progress: float) -> Rect:
    """Linear blend. ``progress`` 0 is the bar block, 1 is the open popup."""
    progress = 0.0 if progress < 0.0 else 1.0 if progress > 1.0 else progress
    return tuple(
        int(round(origin[index] + (dest[index] - origin[index]) * progress))
        for index in range(4)
    )  # type: ignore[return-value]


def will_emerge(_window: Gtk.Window) -> bool:
    return False


def watch_emerge_open(window: Gtk.Window, callback: Callable[[], None]) -> None:
    setattr(window, "_jugoo_emerge_opened", callback)


def emerge_present(_window: Gtk.Window) -> bool:
    return False


def emerge_hide(_window: Gtk.Window) -> bool:
    return False


class EmergeFlight:
    """Leftover flight object from a previous shell session/code path."""

    def __init__(self, window: Gtk.Window) -> None:
        self._window = window

    @property
    def running(self) -> bool:
        return False

    @property
    def target(self) -> float:
        return 1.0

    def open(self) -> None:
        return

    def close(self) -> None:
        return

    def retarget(self, _target: float) -> None:
        return

    def abort_to_content(self) -> None:
        window = self._window
        window._jugoo_emerge_lock = False  # type: ignore[attr-defined]
        setattr(window, "_jugoo_emerge_opened", None)
        stack = window.get_child()
        if not isinstance(stack, Gtk.Stack):
            window.set_opacity(1.0)
            return
        content = None
        for child in stack.get_children():
            name = stack.child_get_property(child, "name")
            if name == "content":
                content = child
                break
        if content is not None:
            stack.set_visible_child(content)
            content.show()
        for child in stack.get_children():
            name = stack.child_get_property(child, "name")
            if name == "cover":
                child.hide()
        window.set_opacity(1.0)
