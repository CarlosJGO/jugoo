"""Refcounted hold so overlapping shell animations share one busy signal.

The adaptive-color service binds a listener. A palette accepted while the
depth is above zero waits until the last animation releases.
"""

from __future__ import annotations

from collections.abc import Callable

Listener = Callable[[bool], None]

_depth = 0
_listeners: list[Listener] = []


def bind_shell_motion(listener: Listener) -> None:
    if listener not in _listeners:
        _listeners.append(listener)


def unbind_shell_motion(listener: Listener) -> None:
    try:
        _listeners.remove(listener)
    except ValueError:
        return


def hold_shell_motion() -> None:
    global _depth
    _depth += 1
    if _depth == 1:
        for listener in tuple(_listeners):
            listener(True)


def release_shell_motion() -> None:
    global _depth
    if _depth <= 0:
        return
    _depth -= 1
    if _depth == 0:
        for listener in tuple(_listeners):
            listener(False)


class MotionHold:
    """One animation's claim on the shared depth. ``release`` is idempotent."""

    def __init__(self) -> None:
        self._held = False

    def hold(self) -> None:
        if self._held:
            return
        self._held = True
        hold_shell_motion()

    def release(self) -> None:
        if not self._held:
            return
        self._held = False
        release_shell_motion()
