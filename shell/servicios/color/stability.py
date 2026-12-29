"""Hysteresis and the color fade. No GTK.

The fade eases in and out on a cosine curve.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from ...ui.theme import ThemeColors

# Mean weighted channel distance, 0–255. Below LOW the candidate is noise.
# Between LOW and HIGH it has to come back once. At HIGH it replaces at once.
LOW_DISTANCE = 6.0
HIGH_DISTANCE = 16.0
TICK_MS = 16

_RUNTIME = (
    "background",
    "surface",
    "surface_alt",
    "surface_hover",
    "surface_active",
    "primary",
    "secondary",
    "accent",
    "text",
    "text_muted",
    "text_disabled",
    "border",
    "border_active",
)
_WEIGHTS = {"background": 3.0, "primary": 3.0, "accent": 3.0, "text": 2.0}
_LOCKED = ("success", "warning", "error", "info")

Later = Callable[[int, Callable[[], None]], int]
Cancel = Callable[[int], None]
Present = Callable[[ThemeColors, bool], None]
Now = Callable[[], int]
Busy = Callable[[], bool]


def ease(progress: float) -> float:
    """Cosine ease-in-out."""
    from math import cos, pi

    progress = max(0.0, min(1.0, progress))
    return 0.5 - 0.5 * cos(pi * progress)


def palette_distance(left: ThemeColors, right: ThemeColors) -> float:
    """Weighted mean channel delta. Status colors are not part of the distance."""
    total = 0.0
    weight_sum = 0.0
    for name in _RUNTIME:
        weight = _WEIGHTS.get(name, 1.0)
        total += weight * _channel_delta(getattr(left, name), getattr(right, name))
        weight_sum += weight
    if weight_sum == 0:
        return 0.0
    return total / weight_sum


def blend_colors(origin: ThemeColors, target: ThemeColors, progress: float) -> ThemeColors:
    """Straight RGB mix. ``progress`` is already eased. Endpoints stay exact.

    Mid-fade greys would leave white text on a whitening bar; readability is
    repaired against the blended background before the frame is shown.
    """
    if progress <= 0:
        return origin
    if progress >= 1:
        return target
    mixed = {
        name: _mix_hex(getattr(origin, name), getattr(target, name), progress)
        for name in ThemeColors.__dataclass_fields__
    }
    from .palette import ensure_readable

    return ensure_readable(ThemeColors(**mixed))


class PaletteGate:
    """Decide whether a palette is worth showing, then fade to it."""

    def __init__(
        self,
        *,
        present: Present,
        later: Later,
        cancel: Cancel | None,
        now: Now,
        busy: Busy,
    ) -> None:
        self._present = present
        self._later = later
        self._cancel = cancel
        self._now = now
        self._busy = busy
        self._committed: ThemeColors | None = None
        self._shown: ThemeColors | None = None
        self._origin: ThemeColors | None = None
        self._target: ThemeColors | None = None
        self._started_ms = 0
        self._duration_ms = 0
        self._token = 0
        self._streak = 0
        self._mid: ThemeColors | None = None
        self._deferred: ThemeColors | None = None
        self._deferred_animate = False
        self._deferred_duration = 0
        self._deferred_fallback: ThemeColors | None = None
        self._closed = False

    @property
    def shown(self) -> ThemeColors | None:
        return self._shown

    @property
    def committed(self) -> ThemeColors | None:
        return self._committed

    @property
    def transitioning(self) -> bool:
        return self._target is not None

    def offer(
        self,
        colors: ThemeColors,
        *,
        animate: bool,
        duration_ms: int,
        fallback: ThemeColors | None,
    ) -> None:
        if self._closed:
            return
        if self._committed is not None and not self._wants_change(colors):
            self._patch_locked(colors)
            return
        if self._busy():
            self._deferred = colors
            self._deferred_animate = animate
            self._deferred_duration = duration_ms
            self._deferred_fallback = fallback
            return
        self._begin(colors, animate=animate, duration_ms=duration_ms, fallback=fallback)

    def motion_ended(self) -> None:
        if self._deferred is None or self._closed or self._busy():
            return
        colors = self._deferred
        animate = self._deferred_animate
        duration_ms = self._deferred_duration
        fallback = self._deferred_fallback
        self._deferred = None
        self._begin(colors, animate=animate, duration_ms=duration_ms, fallback=fallback)

    def motion_started(self) -> None:
        """Suspend an in-flight CSS fade while a shell surface is moving."""
        if self._target is None or self._closed:
            return
        if self._deferred is None:
            self._deferred = self._target
            self._deferred_animate = True
            self._deferred_duration = max(
                1, self._duration_ms - (self._now() - self._started_ms)
            )
            self._deferred_fallback = self._shown or self._origin
        self._stop_timer()
        self._origin = None
        self._target = None

    def stop(self) -> None:
        """Cancel the fade. The last settled palette stays committed."""
        self._stop_timer()
        self._origin = None
        self._target = None
        self._deferred = None

    def forget(self) -> None:
        """Nothing of ours is on screen any more: the next palette is painted, even the same one."""
        self.stop()
        self._shown = None
        self._committed = None

    def close(self) -> None:
        self._closed = True
        self.stop()

    def _wants_change(self, colors: ThemeColors) -> bool:
        assert self._committed is not None
        distance = palette_distance(self._committed, colors)
        if distance < LOW_DISTANCE:
            self._streak = 0
            self._mid = None
            return False
        if distance >= HIGH_DISTANCE:
            self._streak = 0
            self._mid = None
            return True
        if self._mid is not None and palette_distance(self._mid, colors) < LOW_DISTANCE:
            self._streak += 1
        else:
            self._streak = 1
            self._mid = colors
        if self._streak >= 2:
            self._streak = 0
            self._mid = None
            return True
        return False

    def _begin(
        self,
        colors: ThemeColors,
        *,
        animate: bool,
        duration_ms: int,
        fallback: ThemeColors | None,
    ) -> None:
        origin = self._shown or fallback or colors
        self._committed = colors
        if not animate or duration_ms <= 0 or _same_runtime(origin, colors):
            self._land(colors)
            return
        self._origin = origin
        self._target = colors
        self._started_ms = self._now()
        self._duration_ms = duration_ms
        self._stop_timer()
        self._tick()

    def _tick(self) -> None:
        if self._closed or self._origin is None or self._target is None:
            return
        if self._busy():
            self.motion_started()
            return
        elapsed = self._now() - self._started_ms
        if elapsed >= self._duration_ms:
            self._land(self._target)
            return
        if elapsed <= 0:
            self._token = self._later(TICK_MS, self._tick)
            return
        shown = blend_colors(self._origin, self._target, ease(elapsed / self._duration_ms))
        self._shown = shown
        self._present(shown, False)
        self._token = self._later(TICK_MS, self._tick)

    def _land(self, colors: ThemeColors) -> None:
        self._stop_timer()
        self._origin = None
        self._target = None
        self._shown = colors
        self._committed = colors
        self._present(colors, True)

    def _patch_locked(self, colors: ThemeColors) -> None:
        base = self._shown or self._committed
        if base is None or _locked_equal(base, colors):
            return
        patched = replace(
            base,
            success=colors.success,
            warning=colors.warning,
            error=colors.error,
            info=colors.info,
        )
        self._shown = patched
        if self._committed is not None:
            self._committed = replace(
                self._committed,
                success=colors.success,
                warning=colors.warning,
                error=colors.error,
                info=colors.info,
            )
        if self._target is not None:
            self._target = replace(
                self._target,
                success=colors.success,
                warning=colors.warning,
                error=colors.error,
                info=colors.info,
            )
        self._present(patched, False)

    def _stop_timer(self) -> None:
        token = self._token
        self._token = 0
        if not token:
            return
        if self._cancel is not None:
            self._cancel(token)
            return
        from gi.repository import GLib

        GLib.source_remove(token)


def _channel_delta(left: str, right: str) -> float:
    left_rgb = _rgb(left)
    right_rgb = _rgb(right)
    return sum(abs(a - b) for a, b in zip(left_rgb, right_rgb, strict=True)) / 3.0


def _rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[index:index + 2], 16) for index in (1, 3, 5))  # type: ignore[return-value]


def _mix_hex(left: str, right: str, progress: float) -> str:
    mixed = tuple(
        int(round(origin + (target - origin) * progress))
        for origin, target in zip(_rgb(left), _rgb(right), strict=True)
    )
    clamped = tuple(min(255, max(0, channel)) for channel in mixed)
    return "#{:02X}{:02X}{:02X}".format(*clamped)


def _same_runtime(left: ThemeColors, right: ThemeColors) -> bool:
    return all(getattr(left, name) == getattr(right, name) for name in _RUNTIME)


def _locked_equal(left: ThemeColors, right: ThemeColors) -> bool:
    return all(getattr(left, name) == getattr(right, name) for name in _LOCKED)
