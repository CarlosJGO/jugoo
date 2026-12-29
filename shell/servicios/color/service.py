"""One in-flight sample, an adaptive timer, and a gated palette.

The shell passes ``apply_colors`` and ``push_borders``. Until a mode is set,
nothing is captured and nothing is painted.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import json
import subprocess
import threading
import time
from typing import Any

from ...eventbus import EventBus
from ...identity import WAYLAND_APP_ID
from ..escritorio.hyprland import (
    ACTIVE_WINDOW_CHANGED,
    FULLSCREEN_CHANGED,
    MONITOR_CHANGED,
)
from ...ui.theme import THEME_CHANGED, Theme, ThemeColors
from .analyze import extract as extract_swatches
from .palette import roles as build_roles
from .stability import PaletteGate
from .screen import focused_output, output_from_monitor, work_region
from .source import GrimColorSource, ProcessSlot
from .types import CAPTURE_MODES, CaptureRequest, CaptureSkipped, ColorMode, ColorSample, OutputFrame, Swatch
from .watch import WaywallenWatch

FAST_INTERVAL_MS = 2000
SLOW_INTERVAL_MS = 12000

Later = Callable[[int, Callable[[], None]], int]
Main = Callable[[Callable[[], None]], None]
Spawn = Callable[[Callable[[], None]], None]
Probe = Callable[[], OutputFrame | None]
Outputs = Callable[[], list[OutputFrame]]
Restore = Callable[[], None]
WatchFactory = Callable[[Callable[[str], None]], Any]


@dataclass(frozen=True)
class _Tick:
    kind: str
    pixels: bytes | None = None
    swatches: tuple[Swatch, ...] = ()
    colors: ThemeColors | None = None
    monitor_name: str = ""
    reason: str = ""


def _hypr_monitors() -> list[Any]:
    try:
        raw = subprocess.check_output(
            ["hyprctl", "monitors", "-j"],
            timeout=2,
            stderr=subprocess.DEVNULL,
        )
        monitors = json.loads(raw)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return []
    if not isinstance(monitors, list):
        return []
    return monitors


def hypr_focused_output() -> OutputFrame | None:
    return focused_output(_hypr_monitors())


def hypr_outputs() -> list[OutputFrame]:
    frames: list[OutputFrame] = []
    for item in _hypr_monitors():
        if not isinstance(item, dict):
            continue
        frame = output_from_monitor(item)
        if frame.name and frame.width > 0 and frame.height > 0:
            frames.append(frame)
    return frames


def _glib_later(delay_ms: int, callback: Callable[[], None]) -> int:
    from gi.repository import GLib

    def fire() -> bool:
        try:
            callback()
        except Exception as error:
            print(f"Jugoo color: timer skipped: {error}")
        return False

    return int(GLib.timeout_add(delay_ms, fire))


def _glib_main(callback: Callable[[], None]) -> None:
    from gi.repository import GLib

    def fire() -> bool:
        try:
            callback()
        except Exception as error:
            print(f"Jugoo color: update skipped: {error}")
        return False

    GLib.idle_add(fire)


def _thread_spawn(target: Callable[[], None]) -> None:
    threading.Thread(target=target, name="jugoo-color", daemon=True).start()


class AdaptiveColorService:
    def __init__(
        self,
        event_bus: EventBus,
        *,
        source: Any = None,
        probe: Probe | None = None,
        outputs: Outputs | None = None,
        restore: Restore | None = None,
        schedule_later: Later | None = None,
        schedule_cancel: Callable[[int], None] | None = None,
        schedule_main: Main | None = None,
        spawn: Spawn | None = None,
        watch_factory: WatchFactory | None = None,
        extract: Callable[[ColorSample], tuple[Swatch, ...]] | None = None,
        roles: Callable[[Theme, tuple[Swatch, ...]], ThemeColors] | None = None,
        apply_colors: Callable[[ThemeColors], None] | None = None,
        push_borders: Callable[[ThemeColors], None] | None = None,
        motion_busy: Callable[[], bool] | None = None,
        clock_ms: Callable[[], int] | None = None,
    ) -> None:
        self._bus = event_bus
        self._source = source if source is not None else GrimColorSource()
        self._probe = probe or hypr_focused_output
        self._outputs = outputs or hypr_outputs
        self._restore = restore
        self._later = schedule_later or _glib_later
        self._cancel = schedule_cancel
        self._main = schedule_main or _glib_main
        self._spawn = spawn or _thread_spawn
        self._watch_factory = watch_factory if watch_factory is not None else WaywallenWatch
        self._extract = extract or extract_swatches
        self._roles = roles or build_roles
        self._apply_colors = apply_colors
        self._push_borders = push_borders
        self._motion_busy_fn = motion_busy
        self._clock_ms = clock_ms
        self._motion_held = False
        self._applying = False
        self._borders: tuple[str, str, str, str] | None = None
        self._gate = PaletteGate(
            present=self._present,
            later=self._later,
            cancel=self._cancel,
            now=self._now_ms,
            busy=self._motion_busy,
        )
        self._lock = threading.Lock()
        self._mode = ColorMode.OFF
        self._generation = 0
        self._busy = False
        self._rerun = False
        self._closed = False
        self._started = False
        self._pause_reasons: set[str] = set()
        self._timer = 0
        self._fast_ms = FAST_INTERVAL_MS
        self._slow_ms = SLOW_INTERVAL_MS
        self._chroma = 0.85
        self._interval_ms = self._fast_ms
        self._output: OutputFrame | None = None
        self._window_address = ""
        self._window_app_id = ""
        self._fullscreen = False
        self._wallpaper_id = ""
        self._watch: Any = None
        self._base: Theme | None = None
        self._previous_pixels: bytes | None = None
        self._last_swatches: tuple[Swatch, ...] = ()
        self._last_colors: ThemeColors | None = None
        self._last_error = ""
        self._last_monitor = ""
        self._bar_inset = 0
        self._monitor_pin = ""
        self._manual: dict[str, str] = {}

    @property
    def mode(self) -> ColorMode:
        return self._mode

    @property
    def interval_ms(self) -> int:
        return self._interval_ms

    @property
    def last_colors(self) -> ThemeColors | None:
        return self._last_colors

    @property
    def last_swatches(self) -> tuple[Swatch, ...]:
        return self._last_swatches

    @property
    def last_error(self) -> str:
        return self._last_error

    @property
    def last_monitor(self) -> str:
        return self._last_monitor

    @property
    def shown_colors(self) -> ThemeColors | None:
        return self._gate.shown

    @property
    def transitioning(self) -> bool:
        return self._gate.transitioning

    @property
    def generation(self) -> int:
        return self._generation

    @property
    def pause_reasons(self) -> frozenset[str]:
        return frozenset(self._pause_reasons)

    @property
    def slot(self) -> ProcessSlot | None:
        return getattr(self._source, "slot", None)

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        # On the spot: queued, it would arrive once ``_applying`` is over and our
        # own palette would pass for the theme of the user.
        self._bus.subscribe(THEME_CHANGED, self._on_theme, on_main=False)
        self._bus.subscribe(ACTIVE_WINDOW_CHANGED, self._on_active_window)
        self._bus.subscribe(FULLSCREEN_CHANGED, self._on_fullscreen)
        self._bus.subscribe(MONITOR_CHANGED, self._on_monitor)

    def close(self) -> None:
        self._closed = True
        self._bump()
        slot = self.slot
        if slot is not None:
            slot.terminate()
        self._disarm()
        self._gate.close()
        self._close_watch()
        if self._started:
            self._bus.unsubscribe(THEME_CHANGED, self._on_theme)
            self._bus.unsubscribe(ACTIVE_WINDOW_CHANGED, self._on_active_window)
            self._bus.unsubscribe(FULLSCREEN_CHANGED, self._on_fullscreen)
            self._bus.unsubscribe(MONITOR_CHANGED, self._on_monitor)
            self._started = False

    def set_mode(self, mode: ColorMode) -> None:
        if mode is self._mode:
            return
        self._mode = mode
        self._bump()
        self._previous_pixels = None
        self._interval_ms = self._fast_ms
        slot = self.slot
        if slot is not None:
            slot.terminate()
        self._disarm()
        self._sync_watch()
        if mode not in (ColorMode.SCREEN, ColorMode.WALLPAPER):
            self._pause_reasons.discard("fullscreen")
        if mode is ColorMode.WINDOW:
            if self._last_error == "monitor":
                self._last_error = ""
            self._pause_reasons.discard("monitor")
        if mode is ColorMode.WINDOW and self._fullscreen:
            self._interval_ms = self._slow_ms
        if mode in (ColorMode.SCREEN, ColorMode.WALLPAPER) and self._fullscreen:
            self.pause("fullscreen")
            if self._output is None:
                self.refresh_output()
            return
        if mode is ColorMode.OFF:
            self._gate.stop()
            if self._restore is not None:
                self._restore()
            return
        if mode is ColorMode.MANUAL:
            if self._manual:
                self.set_manual_colors(self._manual)
            return
        if mode in (ColorMode.SCREEN, ColorMode.WALLPAPER) and (
            self._output is None or "monitor" in self._pause_reasons
        ):
            self.refresh_output()
        elif self._schedules():
            self.request_tick()

    def set_bar_inset(self, top_px: int) -> None:
        """Extra top strip from the bar's real allocation.

        Hyprland ``reserved`` already drops the exclusive zone. When the bar is
        taller than that zone, the next capture starts below the allocation.
        """
        self._bar_inset = max(0, int(top_px))

    def set_output(self, output: OutputFrame) -> None:
        if self._output == output:
            return
        self._output = output
        self._invalidate()

    @property
    def monitor_pin(self) -> str:
        return self._monitor_pin

    def set_monitor(self, name: str) -> None:
        """Empty follows the focused output. A name stays on that monitor."""
        self._monitor_pin = name.strip()
        self.refresh_output()

    def set_window(self, *, address: str, app_id: str, fullscreen: bool) -> None:
        changed = address != self._window_address or app_id != self._window_app_id
        self._window_address = address
        self._window_app_id = app_id
        self._apply_fullscreen(fullscreen)
        if changed and self._mode is ColorMode.WINDOW and self._schedules():
            self.request_tick()

    def set_base_theme(self, theme: Theme) -> None:
        self._base = theme
        if self._mode is ColorMode.MANUAL and self._manual:
            self.set_manual_colors(self._manual)
        elif self._last_swatches and self._mode is not ColorMode.OFF:
            self._last_colors = self._palette(theme, self._last_swatches)
            if self._last_colors is not None:
                self._offer(self._last_colors)

    def set_manual_colors(self, overrides: dict[str, str]) -> ThemeColors | None:
        from .palette import roles_from_manual

        self._manual = {
            str(key): str(value)
            for key, value in overrides.items()
            if str(key).strip() and str(value).strip()
        }
        if self._mode is not ColorMode.MANUAL or self._base is None:
            return None
        try:
            colors = roles_from_manual(self._base, self._manual)
        except ValueError:
            self._last_error = "manual"
            return None
        self._last_colors = colors
        self._last_error = ""
        self._offer(colors)
        return colors

    def note_wallpaper(self, wallpaper_id: str) -> None:
        if wallpaper_id == self._wallpaper_id:
            return
        self._wallpaper_id = wallpaper_id
        if self._mode is ColorMode.WALLPAPER and self._schedules():
            self.request_tick()

    def set_chroma(self, percent: int) -> None:
        """0 keeps a colored bar close to gray. 100 keeps the source tint."""
        self._chroma = max(0.0, min(1.0, int(percent) / 100.0))
        if not self._last_swatches or self._base is None or self._mode is ColorMode.OFF:
            return
        colors = self._palette(self._base, self._last_swatches)
        if colors is None:
            return
        self._last_colors = colors
        self._offer(colors)

    def set_sample_interval(self, seconds: int) -> None:
        """Seconds between captures after a change. A still frame stretches it."""
        fast = max(1, min(30, int(seconds))) * 1000
        if fast == self._fast_ms:
            return
        self._fast_ms = fast
        self._slow_ms = fast * 6
        self._interval_ms = self._paced_interval()
        if self._schedules() and self._timer:
            self._arm()

    def restore_base_theme(self) -> None:
        """Back to the TOML. Turning the mode off already reloads once."""
        if self._mode is not ColorMode.OFF:
            self.set_mode(ColorMode.OFF)
            return
        self._gate.stop()
        if self._restore is not None:
            self._restore()

    def note_motion(self, busy: bool) -> None:
        """Hold a palette change while a shell animation (door, radial, deck) is moving."""
        self._motion_held = busy
        if busy:
            self._gate.motion_started()
        else:
            self._gate.motion_ended()

    def pause(self, reason: str = "user") -> None:
        fresh = reason not in self._pause_reasons
        self._pause_reasons.add(reason)
        self._disarm()
        if fresh:
            self._drop_flight()

    def resume(self) -> None:
        """Drop a user pause. A fullscreen pause stays until the window leaves fullscreen."""
        self._pause_reasons.discard("user")
        if self._schedules():
            self.request_tick()

    def refresh_output(self) -> None:
        if self._monitor_pin:
            match = next(
                (item for item in self._outputs() if item.name == self._monitor_pin),
                None,
            )
            if match is None:
                self._last_error = "monitor"
                if "monitor" not in self._pause_reasons:
                    self.pause("monitor")
                return
            self._last_error = ""
            resumed = "monitor" in self._pause_reasons
            self._pause_reasons.discard("monitor")
            if self._output == match:
                if resumed and self._schedules():
                    self.request_tick()
                return
            self.set_output(match)
            return
        output = self._probe()
        if output is None:
            if self._mode in (ColorMode.SCREEN, ColorMode.WALLPAPER):
                self._last_error = "monitor"
                if "monitor" not in self._pause_reasons:
                    self.pause("monitor")
            return
        resumed = "monitor" in self._pause_reasons
        self._pause_reasons.discard("monitor")
        if self._last_error == "monitor":
            self._last_error = ""
        if self._output == output:
            if resumed and self._schedules():
                self.request_tick()
            return
        self.set_output(output)

    def request_tick(self) -> None:
        with self._lock:
            if self._closed or self._pause_reasons or self._mode not in CAPTURE_MODES:
                return
            if self._busy:
                self._rerun = True
                return
            self._busy = True
            generation = self._generation
            previous = self._previous_pixels
            previous_monitor = self._last_monitor
            request = self._build_request(generation)
            base = self._base
        try:
            self._spawn(
                lambda: self._worker(request, generation, previous, previous_monitor, base)
            )
        except Exception:
            with self._lock:
                self._busy = False
            raise

    def _worker(
        self,
        request: CaptureRequest,
        generation: int,
        previous: bytes | None,
        previous_monitor: str,
        base: Theme | None,
    ) -> None:
        with self._lock:
            dropped = self._closed or generation != self._generation or bool(self._pause_reasons)
        if dropped:
            self._main(lambda: self._finish(_Tick(kind="skipped", reason="dropped"), generation))
            return
        if request.mode is ColorMode.WINDOW and request.window_app_id == WAYLAND_APP_ID:
            result = _Tick(kind="skipped", reason="shell")
        else:
            try:
                sample = self._source.capture(request)
                result = self._read_sample(sample, previous, previous_monitor, base)
            except CaptureSkipped as error:
                result = _Tick(kind="skipped", reason=error.reason)
            except Exception as error:
                print(f"Jugoo color: sample failed: {error}")
                result = _Tick(kind="skipped", reason="error")
        try:
            self._main(lambda: self._finish(result, generation))
        except Exception as error:
            print(f"Jugoo color: update skipped: {error}")
            with self._lock:
                self._busy = False
                self._rerun = False

    def _read_sample(
        self,
        sample: ColorSample,
        previous: bytes | None,
        previous_monitor: str,
        base: Theme | None,
    ) -> _Tick:
        if (
            previous is not None
            and sample.pixels == previous
            and sample.monitor_name == previous_monitor
        ):
            return _Tick(kind="unchanged", pixels=previous, monitor_name=sample.monitor_name)
        swatches = self._extract(sample)
        colors = self._palette(base, swatches) if base is not None else None
        return _Tick(
            kind="sample",
            pixels=sample.pixels,
            swatches=swatches,
            colors=colors,
            monitor_name=sample.monitor_name,
        )

    def _finish(self, result: _Tick, generation: int) -> None:
        with self._lock:
            stale = self._closed or generation != self._generation
            rerun = self._rerun
            self._rerun = False
            self._busy = False
            offered: ThemeColors | None = None
            if not stale and result.kind == "sample":
                self._previous_pixels = result.pixels
                self._last_swatches = result.swatches
                self._last_monitor = result.monitor_name
                self._last_error = ""
                self._interval_ms = self._paced_interval()
                if result.colors is not None:
                    self._last_colors = result.colors
                    offered = result.colors
            elif not stale and result.kind == "unchanged":
                self._interval_ms = min(self._slow_ms, max(self._fast_ms, self._interval_ms * 2))
                self._last_error = ""
            elif not stale:
                self._last_error = result.reason
        if offered is not None:
            try:
                self._offer(offered)
            except Exception as error:
                print(f"Jugoo color: palette skipped: {error}")
        if stale:
            if rerun and not self._closed:
                self.request_tick()
            return
        if self._schedules():
            self._arm()
        if rerun:
            self.request_tick()

    def _capture_region(self) -> tuple[int, int, int, int] | None:
        if self._output is None:
            return None
        region = work_region(self._output)
        extra = max(0, self._bar_inset - self._output.reserved[1])
        if extra <= 0:
            return region
        x, y, width, height = region
        return (x, y + extra, width, max(0, height - extra))

    def _build_request(self, generation: int) -> CaptureRequest:
        region = self._capture_region()
        name = self._output.name if self._output is not None else ""
        return CaptureRequest(
            mode=self._mode,
            monitor_name=name,
            region=region,
            window_address=self._window_address,
            window_app_id=self._window_app_id,
            toplevel_id="",
            wallpaper_id=self._wallpaper_id,
            generation=generation,
        )

    def _apply_fullscreen(self, enabled: bool) -> None:
        self._fullscreen = enabled
        if self._mode is ColorMode.WINDOW:
            self._interval_ms = self._slow_ms if enabled else self._fast_ms
            if self._timer:
                self._arm()
            return
        if self._mode not in (ColorMode.SCREEN, ColorMode.WALLPAPER):
            return
        if enabled:
            self.pause("fullscreen")
            return
        if "fullscreen" not in self._pause_reasons:
            return
        self._pause_reasons.discard("fullscreen")
        if self._schedules():
            self.request_tick()

    def _invalidate(self) -> None:
        self._bump()
        self._previous_pixels = None
        self._disarm()
        slot = self.slot
        if slot is not None:
            slot.terminate()
        if self._schedules():
            self.request_tick()

    def _bump(self) -> None:
        with self._lock:
            self._generation += 1

    def _drop_flight(self) -> None:
        """Forget a capture that is already queued so its frame is not applied."""
        self._bump()
        slot = self.slot
        if slot is not None:
            slot.terminate()

    def _paced_interval(self) -> int:
        if self._mode is ColorMode.WINDOW and self._fullscreen:
            return self._slow_ms
        return self._fast_ms

    def _schedules(self) -> bool:
        return not self._closed and not self._pause_reasons and self._mode in CAPTURE_MODES

    def _arm(self) -> None:
        self._disarm()
        if not self._schedules():
            return
        delay = self._interval_ms

        def fire() -> None:
            self._timer = 0
            self.request_tick()

        self._timer = self._later(delay, fire)

    def _disarm(self) -> None:
        token = self._timer
        self._timer = 0
        if not token:
            return
        if self._cancel is not None:
            self._cancel(token)
            return
        from gi.repository import GLib

        GLib.source_remove(token)

    def _sync_watch(self) -> None:
        if self._mode is ColorMode.WALLPAPER:
            if self._watch is None and self._watch_factory is not None:
                self._watch = self._watch_factory(self.note_wallpaper)
                self._watch.start()
            return
        self._close_watch()

    def _close_watch(self) -> None:
        if self._watch is None:
            return
        self._watch.close()
        self._watch = None

    def _palette(self, theme: Theme, swatches: tuple[Swatch, ...]) -> ThemeColors | None:
        if self._roles is not build_roles:
            return self._roles(theme, swatches)
        return build_roles(theme, swatches, chroma=self._chroma)

    def _offer(self, colors: ThemeColors) -> None:
        animate, duration_ms, fallback = self._motion_plan()
        if self._apply_colors is None and self._push_borders is None:
            animate = False
            duration_ms = 0
        self._gate.offer(
            colors,
            animate=animate,
            duration_ms=duration_ms,
            fallback=fallback,
        )

    def _motion_plan(self) -> tuple[bool, int, ThemeColors | None]:
        theme = self._base
        if theme is None or not theme.animation.enabled or theme.animation.duration <= 0:
            return False, 0, theme.colors if theme is not None else None
        return True, int(theme.animation.duration), theme.colors

    def _motion_busy(self) -> bool:
        if self._motion_held:
            return True
        return bool(self._motion_busy_fn and self._motion_busy_fn())

    def _now_ms(self) -> int:
        if self._clock_ms is not None:
            return int(self._clock_ms())
        return int(time.monotonic() * 1000)

    def _present(self, colors: ThemeColors, settled: bool) -> None:
        if self._apply_colors is not None:
            self._applying = True
            try:
                self._apply_colors(colors)
            finally:
                self._applying = False
        if not settled or self._push_borders is None:
            return
        signature = (colors.primary, colors.secondary, colors.accent, colors.border)
        if signature == self._borders:
            return
        self._borders = signature
        try:
            self._push_borders(colors)
        except Exception as error:
            print(f"Jugoo color: border update skipped: {error}")

    def _on_theme(self, theme: Any) -> None:
        if self._applying or not isinstance(theme, Theme):
            return
        # Later: it may repaint, and this one is still being announced.
        self._main(lambda: self._adopt(theme))

    def _adopt(self, theme: Theme) -> None:
        """An outside theme painted its own colors, here and in Hyprland: ours go back on top."""
        palette = self._gate.committed if self._mode is not ColorMode.OFF else None
        self._borders = None
        self._gate.forget()
        if palette is not None:
            self._gate.offer(palette, animate=False, duration_ms=0, fallback=None)
        self.set_base_theme(theme)

    def _on_active_window(self, window: Any) -> None:
        self.set_window(
            address=str(getattr(window, "address", "") or ""),
            app_id=str(getattr(window, "app_class", "") or ""),
            fullscreen=bool(getattr(window, "is_fullscreen", False)),
        )

    def _on_fullscreen(self, snapshot: Any) -> None:
        window = getattr(snapshot, "active_window", None)
        if window is None:
            return
        self._window_address = str(getattr(window, "address", "") or self._window_address)
        self._window_app_id = str(getattr(window, "app_class", "") or self._window_app_id)
        self._apply_fullscreen(bool(getattr(window, "is_fullscreen", False)))

    def _on_monitor(self, _snapshot: Any) -> None:
        self.refresh_output()
