"""Capture scheduling and palette math. No display and no live grim."""

from __future__ import annotations

from dataclasses import replace

import gi

gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib

from shell.eventbus import EventBus
from shell.identity import WAYLAND_APP_ID
from shell.models import ActiveWindow
from shell.servicios.color.apply import hypr_border_commands
from shell.servicios.color.attach import attach_color_service, detach_color_service
from shell.servicios.color.analyze import extract
from shell.servicios.color.palette import (
    contrast_hex,
    roles,
    roles_from_manual,
    saturation_hex,
)
from shell.servicios.color.screen import focused_output, work_region
from shell.servicios.color.modes import color_mode, parse_manual_colors
from shell.servicios.color.service import (
    FAST_INTERVAL_MS,
    SLOW_INTERVAL_MS,
    AdaptiveColorService,
)
from shell.servicios.color.stability import (
    HIGH_DISTANCE,
    LOW_DISTANCE,
    PaletteGate,
    blend_colors,
    ease,
    palette_distance,
)
from shell.servicios.color.source import (
    CaptureSkipped,
    GrimColorSource,
    ProcessSlot,
    build_grim_argv,
    downsample_ppm,
    run_grim,
    stable_id_for_address,
)
from shell.servicios.color.types import CaptureRequest, ColorMode, ColorSample, OutputFrame, Swatch
from shell.servicios.color.watch import wallpaper_id_from_changed
from shell.servicios.escritorio.hyprland import FULLSCREEN_CHANGED, MONITOR_CHANGED
from shell.ui.shell_motion import (
    bind_shell_motion,
    hold_shell_motion,
    release_shell_motion,
    unbind_shell_motion,
)
from shell.ui.theme import Theme, ThemeAnimation, ThemeColors, ThemeEffects, ThemeManager, ThemeShape


HDMI = OutputFrame("HDMI-A-1", 0, 0, 1920, 1080, (0, 55, 0, 0))
PIXELS = bytes([16, 24, 40]) * 4
SAMPLE = ColorSample(2, 2, PIXELS, "HDMI-A-1", 1)
OTHER = ColorSample(2, 2, bytes([220, 40, 40]) * 4, "HDMI-A-1", 1)


def _space() -> Theme:
    return Theme(
        key="space",
        name="Space",
        colors=ThemeColors(
            background="#04060E",
            surface="#0B1020",
            surface_alt="#101728",
            surface_hover="#18213A",
            surface_active="#202C50",
            primary="#7C8CFF",
            secondary="#8B5CF6",
            accent="#D946EF",
            text="#E8E9F2",
            text_muted="#9298B5",
            text_disabled="#555B75",
            border="#29345C",
            border_active="#5264B5",
            success="#5CE6A8",
            warning="#F5C76B",
            error="#FF6B8A",
            info="#65B7FF",
        ),
        effects=ThemeEffects(blur=8, opacity=0.94, background="space"),
        shape=ThemeShape(radius=12),
        animation=ThemeAnimation(enabled=True, duration=160),
    )


def _sample(width: int, height: int, base: bytes, blocks: tuple[tuple[int, int, int, int, bytes], ...] = ()) -> ColorSample:
    pixels = bytearray(base * (width * height))
    for origin_x, origin_y, block_width, block_height, color in blocks:
        for row in range(origin_y, min(height, origin_y + block_height)):
            start = (row * width + origin_x) * 3
            end = (row * width + min(width, origin_x + block_width)) * 3
            pixels[start:end] = color * ((end - start) // 3)
    return ColorSample(width, height, bytes(pixels), "HDMI-A-1", 1)


def _ppm(width: int, height: int, color: bytes) -> bytes:
    return f"P6\n{width} {height}\n255\n".encode() + color * (width * height)


class _Clock:
    def __init__(self) -> None:
        self.pending: dict[int, tuple[int, object]] = {}
        self._next = 0
        self.now = 0

    def later(self, delay_ms: int, callback) -> int:
        self._next += 1
        self.pending[self._next] = (delay_ms, callback)
        return self._next

    def cancel(self, token: int) -> None:
        self.pending.pop(token, None)

    def fire(self) -> int:
        token = next(iter(self.pending))
        delay_ms, callback = self.pending.pop(token)
        callback()
        return delay_ms


class _Deferred:
    def __init__(self) -> None:
        self.jobs: list = []

    def __call__(self, target) -> None:
        self.jobs.append(target)

    def run(self) -> None:
        self.jobs.pop(0)()


class _Source:
    def __init__(self, sample: ColorSample = SAMPLE) -> None:
        self.sample = sample
        self.error: CaptureSkipped | None = None
        self.calls = 0
        self.requests: list[CaptureRequest] = []
        self.on_capture = None

    def capture(self, request: CaptureRequest) -> ColorSample:
        self.calls += 1
        self.requests.append(request)
        if self.on_capture is not None:
            self.on_capture(request)
        if self.error is not None:
            raise self.error
        return self.sample


class _Watch:
    def __init__(self, on_change) -> None:
        self.on_change = on_change
        self.started = 0
        self.closed = 0

    def start(self) -> None:
        self.started += 1

    def close(self) -> None:
        self.closed += 1


def _service(
    source: _Source,
    *,
    spawn=None,
    extract=None,
    restore=None,
    probe=None,
    apply_colors=None,
    push_borders=None,
    outputs=None,
):
    clock = _Clock()
    bus = EventBus()
    watches: list[_Watch] = []
    holder = {"output": HDMI}

    def factory(on_change):
        watch = _Watch(on_change)
        watches.append(watch)
        return watch

    service = AdaptiveColorService(
        bus,
        source=source,
        probe=probe or (lambda: holder["output"]),
        outputs=outputs,
        restore=restore,
        schedule_later=clock.later,
        schedule_cancel=clock.cancel,
        schedule_main=lambda callback: callback(),
        spawn=spawn or (lambda target: target()),
        watch_factory=factory,
        extract=extract,
        apply_colors=apply_colors,
        push_borders=push_borders,
        clock_ms=lambda: clock.now,
    )
    return service, clock, bus, watches, holder


def test_work_region_excludes_the_top_bar() -> None:
    assert work_region(HDMI) == (0, 55, 1920, 1025)
    focused = focused_output(
        [
            {"name": "DP-1", "x": 1920, "y": 0, "width": 1280, "height": 720, "reserved": [0, 0, 0, 0]},
            {"name": "HDMI-A-1", "x": 0, "y": 0, "width": 1920, "height": 1080, "reserved": [0, 55, 0, 0], "focused": True},
        ]
    )
    assert focused is not None
    assert focused.name == "HDMI-A-1"
    assert focused.reserved == (0, 55, 0, 0)


def test_stable_id_is_what_grim_accepts() -> None:
    clients = [
        {"address": "0x559a9fc43080", "class": "steam", "stableId": "18000033"},
        {"address": "0x10", "stableId": ""},
    ]
    assert stable_id_for_address(clients, "0x559A9FC43080") == "18000033"
    assert stable_id_for_address(clients, "0x10") == ""
    assert stable_id_for_address(clients, "0x0") == ""


def test_grim_argv_uses_region_or_toplevel_and_skips_the_cursor() -> None:
    screen = CaptureRequest(
        mode=ColorMode.SCREEN,
        monitor_name="HDMI-A-1",
        region=(0, 55, 1920, 1025),
        window_address="",
        window_app_id="",
        toplevel_id="",
        wallpaper_id="",
        generation=1,
    )
    argv = build_grim_argv(screen, "")
    assert argv[:3] == ["grim", "-t", "ppm"]
    assert "-c" not in argv
    assert "-T" not in argv
    assert "0,55 1920x1025" in argv
    assert argv[-1] == "-"

    window = CaptureRequest(
        mode=ColorMode.WINDOW,
        monitor_name="HDMI-A-1",
        region=None,
        window_address="0xabc",
        window_app_id="zen",
        toplevel_id="",
        wallpaper_id="",
        generation=2,
    )
    try:
        build_grim_argv(window, "")
    except CaptureSkipped as error:
        assert error.reason == "no-toplevel"
    else:
        raise AssertionError("missing toplevel must skip")
    window_argv = build_grim_argv(window, "18000033")
    assert window_argv[window_argv.index("-T") + 1] == "18000033"
    assert "-g" not in window_argv


def test_grim_source_downsamples_without_spawning_grim() -> None:
    payload = _ppm(80, 40, bytes([16, 24, 40]))
    seen: dict[str, list[str]] = {}

    def run(argv, _slot):
        seen["argv"] = argv
        return payload

    source = GrimColorSource(run=run, resolve=lambda address: "18000033" if address == "0xabc" else "")
    sample = source.capture(
        CaptureRequest(
            mode=ColorMode.WINDOW,
            monitor_name="HDMI-A-1",
            region=None,
            window_address="0xabc",
            window_app_id="zen",
            toplevel_id="",
            wallpaper_id="",
            generation=4,
        )
    )
    assert seen["argv"][seen["argv"].index("-T") + 1] == "18000033"
    assert sample.width == 48
    assert sample.height == 24
    assert len(sample.pixels) == 48 * 24 * 3
    assert sample.generation == 4
    width, height, _pixels = downsample_ppm(payload, max_edge=48)
    assert (width, height) == (48, 24)


def test_stable_id_resolves_once_until_the_window_changes() -> None:
    payload = _ppm(8, 8, bytes([16, 24, 40]))
    resolved: list[str] = []
    fail = {"on": False}

    def resolve(address: str) -> str:
        resolved.append(address)
        return "18000033" if address == "0xabc" else "18000034"

    def run(_argv, _slot) -> bytes:
        if fail["on"]:
            raise CaptureSkipped("grim")
        return payload

    source = GrimColorSource(run=run, resolve=resolve)

    def window(address: str, generation: int) -> CaptureRequest:
        return CaptureRequest(
            mode=ColorMode.WINDOW,
            monitor_name="HDMI-A-1",
            region=None,
            window_address=address,
            window_app_id="zen",
            toplevel_id="",
            wallpaper_id="",
            generation=generation,
        )

    source.capture(window("0xabc", 1))
    source.capture(window("0xabc", 2))
    assert resolved == ["0xabc"]
    source.capture(window("0xdef", 3))
    assert resolved == ["0xabc", "0xdef"]
    fail["on"] = True
    try:
        source.capture(window("0xdef", 4))
    except CaptureSkipped as error:
        assert error.reason == "grim"
    else:
        raise AssertionError("grim failure must skip")
    fail["on"] = False
    source.capture(window("0xdef", 5))
    assert resolved == ["0xabc", "0xdef", "0xdef"]


def test_off_mode_does_not_capture() -> None:
    source = _Source()
    service, _clock, _bus, _watches, _holder = _service(source)
    service.set_output(HDMI)
    service.set_mode(ColorMode.OFF)
    assert source.calls == 0


def test_screen_request_uses_the_monitor_name_and_work_region() -> None:
    source = _Source()
    service, _clock, _bus, _watches, _holder = _service(source)
    service.set_output(HDMI)
    service.set_mode(ColorMode.SCREEN)
    assert source.calls == 1
    request = source.requests[0]
    assert request.monitor_name == "HDMI-A-1"
    assert request.region == (0, 55, 1920, 1025)
    assert service.last_monitor == "HDMI-A-1"


def test_one_flight_keeps_a_single_rerun() -> None:
    source = _Source()
    deferred = _Deferred()
    service, _clock, _bus, _watches, _holder = _service(source, spawn=deferred)
    service.set_output(HDMI)
    service.set_mode(ColorMode.SCREEN)
    service.request_tick()
    service.request_tick()
    assert source.calls == 0
    assert len(deferred.jobs) == 1
    deferred.run()
    assert source.calls == 1
    assert len(deferred.jobs) == 1
    deferred.run()
    assert source.calls == 2
    assert deferred.jobs == []


def test_monitor_change_drops_the_sample_in_flight() -> None:
    source = _Source()
    deferred = _Deferred()
    dp = OutputFrame("DP-1", 1920, 0, 1280, 720)
    service, _clock, _bus, _watches, _holder = _service(
        source,
        spawn=deferred,
        outputs=lambda: [HDMI, dp],
    )
    service.set_output(HDMI)
    service.set_base_theme(_space())
    service.set_mode(ColorMode.SCREEN)

    def bump(_request) -> None:
        service.set_monitor("DP-1")

    source.on_capture = bump
    deferred.run()
    assert service.last_colors is None
    assert service.last_error == ""
    assert len(deferred.jobs) == 1
    deferred.run()
    assert source.requests[-1].monitor_name == "DP-1"


def test_identical_frames_skip_extraction_and_slow_the_timer() -> None:
    source = _Source()
    calls: list[int] = []
    service, clock, _bus, _watches, _holder = _service(
        source,
        extract=lambda _sample: calls.append(1) or (),
    )
    service.set_output(HDMI)
    service.set_mode(ColorMode.SCREEN)
    assert calls == [1]
    assert service.interval_ms == FAST_INTERVAL_MS
    assert clock.fire() == FAST_INTERVAL_MS
    assert calls == [1]
    assert service.interval_ms == FAST_INTERVAL_MS * 2
    source.sample = OTHER
    assert clock.fire() == FAST_INTERVAL_MS * 2
    assert calls == [1, 1]
    assert service.interval_ms == FAST_INTERVAL_MS


def test_fullscreen_pauses_screen_and_wallpaper_only() -> None:
    source = _Source()
    service, clock, _bus, _watches, _holder = _service(source)
    service.set_output(HDMI)
    service.set_mode(ColorMode.SCREEN)
    service.set_window(address="0x1", app_id="zen", fullscreen=True)
    assert "fullscreen" in service.pause_reasons
    assert clock.pending == {}
    paused_calls = source.calls
    service.resume()
    assert source.calls == paused_calls
    assert "fullscreen" in service.pause_reasons

    service.set_mode(ColorMode.WINDOW)
    assert "fullscreen" not in service.pause_reasons
    service.set_window(address="0x2", app_id="zen", fullscreen=True)
    assert "fullscreen" not in service.pause_reasons
    assert source.calls > paused_calls


def test_fullscreen_drops_the_inflight_screen_sample() -> None:
    source = _Source()
    deferred = _Deferred()
    service, _clock, _bus, _watches, _holder = _service(source, spawn=deferred)
    service.set_output(HDMI)
    service.set_base_theme(_space())
    service.set_mode(ColorMode.SCREEN)
    assert source.calls == 0
    assert len(deferred.jobs) == 1
    generation = service.generation
    service.set_window(address="0x1", app_id="zen", fullscreen=True)
    assert service.generation != generation
    assert "fullscreen" in service.pause_reasons
    deferred.run()
    assert source.calls == 0
    assert service.last_colors is None
    assert deferred.jobs == []
    service.set_mode(ColorMode.WALLPAPER)
    assert source.calls == 0
    assert "fullscreen" in service.pause_reasons


def test_window_fullscreen_waits_the_slow_interval() -> None:
    source = _Source()
    service, clock, _bus, _watches, _holder = _service(source)
    service.set_window(address="0x1", app_id="zen", fullscreen=False)
    service.set_mode(ColorMode.WINDOW)
    assert "fullscreen" not in service.pause_reasons
    assert service.interval_ms == FAST_INTERVAL_MS
    service.set_window(address="0x1", app_id="zen", fullscreen=True)
    assert "fullscreen" not in service.pause_reasons
    assert service.interval_ms == SLOW_INTERVAL_MS
    assert next(iter(clock.pending.values()))[0] == SLOW_INTERVAL_MS
    source.sample = OTHER
    assert clock.fire() == SLOW_INTERVAL_MS
    assert service.interval_ms == SLOW_INTERVAL_MS
    service.set_window(address="0x1", app_id="zen", fullscreen=False)
    assert service.interval_ms == FAST_INTERVAL_MS
    assert next(iter(clock.pending.values()))[0] == FAST_INTERVAL_MS


def test_shell_window_is_not_sampled() -> None:
    source = _Source()
    service, _clock, _bus, _watches, _holder = _service(source)
    service.set_window(address="0x1", app_id=WAYLAND_APP_ID, fullscreen=False)
    service.set_mode(ColorMode.WINDOW)
    assert source.calls == 0
    assert service.last_error == "shell"


def test_failed_capture_keeps_the_previous_palette() -> None:
    source = _Source()
    service, clock, _bus, _watches, _holder = _service(source)
    service.set_output(HDMI)
    service.set_base_theme(_space())
    service.set_mode(ColorMode.SCREEN)
    kept = service.last_colors
    assert kept is not None
    source.error = CaptureSkipped("no-toplevel")
    clock.fire()
    assert service.last_colors is kept
    assert service.last_error == "no-toplevel"
    assert clock.pending


def test_off_restores_once_and_close_does_not() -> None:
    source = _Source()
    restored: list[int] = []
    service, _clock, _bus, _watches, _holder = _service(source, restore=lambda: restored.append(1))
    service.set_output(HDMI)
    service.set_mode(ColorMode.SCREEN)
    service.set_mode(ColorMode.OFF)
    service.close()
    assert restored == [1]


def test_wallpaper_id_triggers_one_tick_and_the_watch_stops_with_the_mode() -> None:
    source = _Source()
    service, _clock, _bus, watches, _holder = _service(source)
    service.set_output(HDMI)
    service.set_mode(ColorMode.WALLPAPER)
    assert watches[0].started == 1
    assert source.calls == 1
    service.note_wallpaper("258044")
    service.note_wallpaper("258044")
    assert source.calls == 2
    assert source.requests[-1].wallpaper_id == "258044"
    service.set_mode(ColorMode.SCREEN)
    assert watches[0].closed == 1
    assert wallpaper_id_from_changed({"CurrentWallpaperId": " 258044 "}) == "258044"
    assert wallpaper_id_from_changed({}) is None


def test_monitor_event_follows_the_focused_output() -> None:
    source = _Source()
    service, _clock, bus, _watches, holder = _service(source)
    service.start()
    service.set_output(HDMI)
    service.set_mode(ColorMode.SCREEN)
    holder["output"] = OutputFrame("DP-1", 1920, 0, 1280, 720, (0, 40, 0, 0))
    bus.emit(MONITOR_CHANGED, None)
    assert source.requests[-1].monitor_name == "DP-1"
    assert source.requests[-1].region == (1920, 40, 1280, 680)


def test_theme_change_reuses_swatches_without_another_capture() -> None:
    source = _Source()
    service, _clock, _bus, _watches, _holder = _service(source)
    base = _space()
    service.set_output(HDMI)
    service.set_base_theme(base)
    service.set_mode(ColorMode.SCREEN)
    assert service.last_colors is not None
    assert service.last_colors.success == base.colors.success
    calls = source.calls
    shifted = Theme(
        key=base.key,
        name=base.name,
        colors=ThemeColors(
            **{name: getattr(base.colors, name) for name in ThemeColors.__dataclass_fields__}
            | {"success": "#112233"}
        ),
        effects=base.effects,
        shape=base.shape,
        animation=base.animation,
    )
    service.set_base_theme(shifted)
    assert source.calls == calls
    assert service.last_colors is not None
    assert service.last_colors.success == "#112233"


def test_manual_colors_reject_bad_hex_and_keep_status_roles_readable() -> None:
    source = _Source()
    service, _clock, _bus, _watches, _holder = _service(source)
    base = _space()
    service.set_base_theme(base)
    assert service.set_manual_colors({"primary": "#00FF00"}) is None
    service.set_mode(ColorMode.MANUAL)
    assert service.set_manual_colors({"primary": "red"}) is None
    assert service.last_error == "manual"
    colors = service.set_manual_colors({"text": "#111111", "success": "#000000"})
    assert colors is not None
    assert colors.success == base.colors.success
    assert contrast_hex(colors.text, colors.background) >= 4.5
    assert source.calls == 0


def test_extract_keeps_dominant_color_and_merges_nearby_shades() -> None:
    mixed = _sample(
        20,
        10,
        bytes([16, 24, 40]),
        ((14, 0, 6, 10, bytes([124, 140, 255])),),
    )
    swatches = extract(mixed)
    assert swatches
    assert swatches[0].weight > swatches[-1].weight
    assert swatches[0].hex != swatches[-1].hex
    close = _sample(
        10,
        10,
        bytes([16, 24, 40]),
        ((5, 0, 5, 10, bytes([24, 32, 48])),),
    )
    assert len(extract(close)) == 1
    assert extract(ColorSample(0, 0, b"", "HDMI-A-1", 1)) == ()


def test_palette_clamps_neon_keeps_gray_accents_and_passes_contrast() -> None:
    base = _space()
    dark = extract(
        _sample(
            20,
            10,
            bytes([16, 24, 40]),
            ((14, 0, 6, 10, bytes([124, 140, 255])),),
        )
    )
    colors = roles(base, dark)
    assert colors.success == base.colors.success
    assert colors.warning == base.colors.warning
    assert colors.error == base.colors.error
    assert colors.info == base.colors.info
    assert contrast_hex(colors.text, colors.background) >= 4.5
    assert contrast_hex(colors.text_muted, colors.background) >= 3.0
    assert contrast_hex(colors.primary, colors.background) >= 3.0
    primary = int(colors.primary[5:7], 16)
    red = int(colors.primary[1:3], 16)
    assert primary > red
    assert colors.primary != base.colors.accent

    neon = roles(
        base,
        extract(_sample(10, 10, bytes([0, 0, 0]), ((0, 0, 4, 10, bytes([0, 255, 0])),))),
    )
    assert neon.background != "#000000"
    assert neon.primary != "#00FF00"
    assert saturation_hex(neon.primary) <= 0.72
    assert contrast_hex(neon.text, neon.background) >= 4.5

    gray = roles(base, extract(_sample(8, 8, bytes([128, 128, 128]))))
    assert gray.primary == base.colors.primary
    assert gray.secondary == base.colors.secondary
    assert gray.accent == base.colors.accent
    assert gray.background != "#808080"

    light = roles(
        base,
        extract(
            _sample(
                20,
                10,
                bytes([244, 241, 234]),
                ((0, 0, 6, 10, bytes([226, 59, 59])),),
            )
        ),
    )
    assert contrast_hex(light.text, light.background) >= 4.5
    assert contrast_hex(light.text, light.surface) >= 4.5
    assert contrast_hex(light.primary, light.surface) >= 3.0
    assert int(light.background[1:3], 16) > 180
    assert int(light.primary[1:3], 16) > int(light.primary[5:7], 16)
    assert int(light.text[1:3], 16) < 80
    assert roles(base, ()) is base.colors

    deep = roles(base, (Swatch("#0B3A8A", 1.0),))
    flat = roles(base, (Swatch("#0B3A8A", 1.0),), chroma=0.0)
    assert saturation_hex(deep.background) >= 0.40
    assert saturation_hex(flat.background) < saturation_hex(deep.background)
    assert saturation_hex(gray.background) <= 0.12
    borrowed = roles(
        base,
        extract(_sample(10, 10, bytes([40, 40, 44]), ((0, 0, 4, 10, bytes([20, 70, 180])),))),
    )
    assert saturation_hex(borrowed.background) >= 0.25


def _recolored(colors: ThemeColors, **fields: str) -> ThemeColors:
    return replace(colors, **fields)


def test_hysteresis_ignores_noise_and_accepts_a_repeated_mid_shift() -> None:
    base = _space().colors
    near = _recolored(base, primary="#808CFF")
    middle = _recolored(base, primary="#FFCCFF")
    far = _recolored(base, primary="#00FF66", background="#000000")
    assert palette_distance(base, near) < LOW_DISTANCE
    assert LOW_DISTANCE <= palette_distance(base, middle) < HIGH_DISTANCE
    assert palette_distance(middle, far) >= HIGH_DISTANCE

    applied: list[str] = []
    clock = _Clock()
    gate = PaletteGate(
        present=lambda colors, settled: applied.append(colors.primary),
        later=clock.later,
        cancel=clock.cancel,
        now=lambda: clock.now,
        busy=lambda: False,
    )
    gate.offer(base, animate=False, duration_ms=0, fallback=None)
    gate.offer(near, animate=False, duration_ms=0, fallback=None)
    gate.offer(middle, animate=False, duration_ms=0, fallback=None)
    assert applied == [base.primary]
    gate.offer(middle, animate=False, duration_ms=0, fallback=None)
    assert applied[-1] == middle.primary
    gate.offer(far, animate=False, duration_ms=0, fallback=None)
    assert applied[-1] == far.primary
    assert clock.pending == {}


def test_status_colors_patch_without_counting_as_a_new_palette() -> None:
    base = _space().colors
    applied: list[tuple[str, bool]] = []
    clock = _Clock()
    gate = PaletteGate(
        present=lambda colors, settled: applied.append((colors.success, settled)),
        later=clock.later,
        cancel=clock.cancel,
        now=lambda: clock.now,
        busy=lambda: False,
    )
    gate.offer(base, animate=False, duration_ms=0, fallback=None)
    gate.offer(_recolored(base, success="#112233"), animate=False, duration_ms=0, fallback=None)
    assert applied == [(base.success, True), ("#112233", False)]
    assert gate.committed is not None
    assert gate.committed.primary == base.primary
    assert gate.committed.success == "#112233"


def test_a_light_bar_keeps_dark_text_while_fading() -> None:
    base = _space()
    dark = roles(base, (Swatch("#101820", 1.0), Swatch("#7C8CFF", 0.3)))
    light = roles(
        base,
        extract(
            _sample(
                20,
                10,
                bytes([244, 241, 234]),
                ((0, 0, 6, 10, bytes([226, 59, 59])),),
            )
        ),
    )
    for progress in (0.2, 0.35, 0.5, 0.65, 0.8, 1.0):
        frame = blend_colors(dark, light, progress)
        assert contrast_hex(frame.text, frame.background) >= 4.5, progress
        assert contrast_hex(frame.text, frame.surface) >= 4.5, progress
        assert contrast_hex(frame.primary, frame.surface) >= 3.0, progress
    settled = blend_colors(dark, light, 1.0)
    assert int(settled.text[1:3], 16) < 80
    assert int(settled.background[1:3], 16) > 180


def test_fade_eases_symmetrically_and_lands_on_the_target() -> None:
    assert (ease(0), ease(1)) == (0, 1)
    assert abs(ease(0.25) + ease(0.75) - 1) < 1e-9
    assert ease(0.25) < 0.25
    base = _space().colors
    far = _recolored(base, primary="#FF4488", background="#201018")
    applied: list[ThemeColors] = []
    clock = _Clock()
    gate = PaletteGate(
        present=lambda colors, settled: applied.append(colors),
        later=clock.later,
        cancel=clock.cancel,
        now=lambda: clock.now,
        busy=lambda: False,
    )
    gate.offer(far, animate=True, duration_ms=100, fallback=base)
    assert applied == []
    clock.now = 25
    clock.fire()
    eased = blend_colors(base, far, ease(0.25))
    linear = blend_colors(base, far, 0.25)
    assert applied[-1] == eased
    assert applied[-1] != linear
    clock.now = 100
    clock.fire()
    assert applied[-1] == far
    assert not gate.transitioning
    assert clock.pending == {}


def test_motion_holds_the_palette_until_the_animation_ends() -> None:
    base = _space().colors
    far = _recolored(base, primary="#00FF66", background="#000000")
    applied: list[str] = []
    held = {"busy": False}
    clock = _Clock()
    gate = PaletteGate(
        present=lambda colors, settled: applied.append(colors.primary),
        later=clock.later,
        cancel=clock.cancel,
        now=lambda: clock.now,
        busy=lambda: held["busy"],
    )
    gate.offer(base, animate=False, duration_ms=0, fallback=None)
    held["busy"] = True
    gate.offer(far, animate=False, duration_ms=0, fallback=None)
    assert applied == [base.primary]
    held["busy"] = False
    gate.motion_ended()
    assert applied[-1] == far.primary


def test_motion_pauses_an_existing_fade_and_resumes_the_latest_palette() -> None:
    base = _space().colors
    target = _recolored(base, background="#F0F0F0", primary="#203040")
    latest = _recolored(target, background="#FFDDEE", primary="#00AA00", accent="#1122FF")
    clock = _Clock()
    busy = [False]
    applied = []
    gate = PaletteGate(
        present=lambda colors, settled: applied.append((colors, settled)),
        later=clock.later,
        cancel=clock.cancel,
        now=lambda: clock.now,
        busy=lambda: busy[0],
    )
    gate.offer(target, animate=True, duration_ms=100, fallback=base)
    clock.now = 25
    clock.fire()
    frame = gate.shown
    busy[0] = True
    gate.motion_started()
    assert not clock.pending
    assert not gate.transitioning
    gate.offer(latest, animate=True, duration_ms=100, fallback=base)
    clock.now = 500
    assert gate.shown == frame
    assert len(applied) == 1
    busy[0] = False
    gate.motion_ended()
    assert gate.shown == frame
    clock.now = 600
    clock.fire()
    assert applied[-1] == (latest, True)
    assert not clock.pending
    gate.close()


def test_service_holds_during_motion_and_pushes_borders_only_when_settled() -> None:
    source = _Source()
    frames: list[tuple[str, bool]] = []
    borders: list[ThemeColors] = []

    def present(colors: ThemeColors) -> None:
        frames.append((colors.primary, False))

    service, clock, _bus, _watches, _holder = _service(
        source,
        apply_colors=present,
        push_borders=borders.append,
    )
    quiet = Theme(
        key="space",
        name="Space",
        colors=_space().colors,
        effects=_space().effects,
        shape=_space().shape,
        animation=ThemeAnimation(enabled=True, duration=100),
    )
    service.set_base_theme(quiet)
    service.note_motion(True)
    far = _recolored(quiet.colors, primary="#00FF66", background="#000000")
    service._offer(far)
    assert frames == []
    assert borders == []
    service.note_motion(False)
    assert frames == []
    clock.now = 25
    clock.fire()
    assert frames[-1][0] != far.primary
    assert borders == []
    clock.now = 100
    clock.fire()
    assert frames[-1][0] == far.primary
    assert len(borders) == 1
    assert borders[0].primary == far.primary
    assert all("reload" not in command for command in hypr_border_commands(far))


def test_runtime_colors_skip_hyprland_reload() -> None:
    from shell.identity import project_root

    bus = EventBus()
    reloads: list[int] = []
    manager = ThemeManager(
        bus,
        themes_dir=project_root() / "themes",
        structural_css_path=project_root() / "shell" / "style.css",
        active_name="space",
        hypr_export_path=None,
        reload_hyprland=lambda: reloads.append(1),
    )
    base = _space().colors
    assert manager.apply_runtime_colors(base) is False
    if Gdk.Screen.get_default() is None:
        return
    manager.start()
    assert reloads == []
    seen: list[Theme] = []
    bus.subscribe("theme_changed", seen.append)
    success = manager.theme.colors.success
    shifted = _recolored(manager.theme.colors, background="#102030")
    assert manager.apply_runtime_colors(shifted) is True
    assert reloads == []
    assert manager.theme.colors.background == "#102030"
    assert manager.theme.colors.success == success
    assert seen[-1].colors.background == "#102030"
    broken = _recolored(shifted, primary="red")
    assert manager.apply_runtime_colors(broken) is False
    assert manager.theme.colors.background == "#102030"


def test_shell_motion_overlaps_until_the_last_release() -> None:
    seen: list[bool] = []
    bind_shell_motion(seen.append)
    try:
        hold_shell_motion()
        hold_shell_motion()
        release_shell_motion()
        assert seen == [True]
        release_shell_motion()
        assert seen == [True, False]
        release_shell_motion()
        assert seen == [True, False]
    finally:
        unbind_shell_motion(seen.append)


def test_bar_inset_extends_past_the_reserved_zone() -> None:
    source = _Source()
    service, _clock, _bus, _watches, _holder = _service(source)
    service.set_output(HDMI)
    service.set_bar_inset(40)
    service.set_mode(ColorMode.SCREEN)
    assert source.requests[0].region == (0, 55, 1920, 1025)
    service.set_mode(ColorMode.OFF)
    source.requests.clear()
    service.set_bar_inset(80)
    service.set_mode(ColorMode.SCREEN)
    assert source.requests[0].region == (0, 80, 1920, 1000)


def test_attach_paints_through_the_theme_and_waits_for_motion() -> None:
    from types import SimpleNamespace

    bus = EventBus()
    quiet = Theme(
        key="space",
        name="Space",
        colors=_space().colors,
        effects=_space().effects,
        shape=_space().shape,
        animation=ThemeAnimation(enabled=False, duration=160),
    )
    applied: list[str] = []
    borders: list[ThemeColors] = []
    reloads: list[int] = []
    manager = SimpleNamespace(
        theme=quiet,
        apply_runtime_colors=lambda colors: applied.append(colors.primary) or True,
        reload_current=lambda: reloads.append(1) or True,
    )
    source = _Source()
    clock = _Clock()
    service = attach_color_service(
        bus,
        manager,
        source=source,
        push_borders=borders.append,
        schedule_later=clock.later,
        schedule_cancel=clock.cancel,
        schedule_main=lambda callback: callback(),
        spawn=lambda target: target(),
        clock_ms=lambda: clock.now,
    )
    try:
        assert service.mode is ColorMode.OFF
        assert source.calls == 0
        hold_shell_motion()
        far = _recolored(quiet.colors, primary="#00FF66", background="#000000")
        service._offer(far)
        assert applied == []
        assert borders == []
        release_shell_motion()
        assert applied == ["#00FF66"]
        assert len(borders) == 1
        service.set_output(HDMI)
        service.set_mode(ColorMode.SCREEN)
        assert source.calls == 1
        service.set_mode(ColorMode.OFF)
        assert reloads == [1]
        assert service.mode is ColorMode.OFF
    finally:
        release_shell_motion()
        detach_color_service(service)


def test_slower_sampling_waits_longer_and_off_restores_again() -> None:
    source = _Source()
    reloads: list[int] = []
    service, clock, _bus, _watches, _holder = _service(source, restore=lambda: reloads.append(1))
    service.set_output(HDMI)
    service.set_sample_interval(8)
    service.set_mode(ColorMode.SCREEN)
    assert clock.fire() == 8000
    service.restore_base_theme()
    assert service.mode is ColorMode.OFF
    assert reloads == [1]
    service.restore_base_theme()
    assert reloads == [1, 1]


def test_mode_names_and_manual_line_drop_garbage() -> None:
    assert color_mode("WALLPAPER") is ColorMode.WALLPAPER
    assert color_mode("no-existe") is ColorMode.OFF
    assert parse_manual_colors("background=#112233, nope, primary=red accent=#ABCDEF") == {
        "background": "#112233",
        "accent": "#ABCDEF",
    }


def test_pinned_monitor_stays_put_and_pauses_when_it_leaves() -> None:
    source = _Source()
    dp = OutputFrame("DP-1", 1920, 0, 1280, 720)
    listed = {"frames": [HDMI, dp]}
    service, _clock, _bus, _watches, _holder = _service(source, outputs=lambda: listed["frames"])
    service.set_monitor("DP-1")
    service.set_mode(ColorMode.SCREEN)
    assert source.requests[-1].monitor_name == "DP-1"
    assert source.requests[-1].region == (1920, 0, 1280, 720)
    taken = source.calls
    listed["frames"] = [HDMI]
    service.refresh_output()
    assert "monitor" in service.pause_reasons
    assert source.calls == taken
    listed["frames"] = [HDMI, dp]
    service.refresh_output()
    assert "monitor" not in service.pause_reasons
    assert source.calls == taken + 1
    assert source.requests[-1].monitor_name == "DP-1"


def test_missing_grim_is_a_skip() -> None:
    try:
        run_grim(["/no/such/jugoo-grim"], ProcessSlot())
    except CaptureSkipped as error:
        assert error.reason == "grim"
    else:
        raise AssertionError("missing grim must skip")


def test_restart_samples_the_probed_output() -> None:
    source = _Source()
    service, _clock, _bus, _watches, _holder = _service(source)
    service.set_mode(ColorMode.SCREEN)
    assert source.calls == 1
    assert source.requests[-1].region == (0, 55, 1920, 1025)


def test_resolution_change_drops_the_inflight_sample() -> None:
    source = _Source()
    deferred = _Deferred()
    service, _clock, _bus, _watches, holder = _service(source, spawn=deferred)
    service.set_output(HDMI)
    service.set_base_theme(_space())
    service.set_mode(ColorMode.SCREEN)
    assert source.calls == 0
    holder["output"] = OutputFrame("HDMI-A-1", 0, 0, 1280, 720, (0, 40, 0, 0))
    service.refresh_output()
    deferred.run()
    assert service.last_colors is None
    assert len(deferred.jobs) == 1
    deferred.run()
    assert source.requests[-1].region == (0, 40, 1280, 680)
    assert service.last_colors is not None


def test_output_loss_pauses_and_comes_back() -> None:
    source = _Source()
    service, _clock, _bus, _watches, holder = _service(source)
    service.set_mode(ColorMode.SCREEN)
    taken = source.calls
    holder["output"] = None
    service.refresh_output()
    assert "monitor" in service.pause_reasons
    assert service.last_error == "monitor"
    assert source.calls == taken
    holder["output"] = HDMI
    service.refresh_output()
    assert "monitor" not in service.pause_reasons
    assert service.last_error == ""
    assert source.calls == taken + 1


def test_window_mode_keeps_sampling_when_the_output_is_gone() -> None:
    source = _Source()
    service, _clock, _bus, _watches, holder = _service(source)
    service.set_window(address="0x1", app_id="zen", fullscreen=False)
    service.set_mode(ColorMode.WINDOW)
    taken = source.calls
    holder["output"] = None
    service.refresh_output()
    assert "monitor" not in service.pause_reasons
    assert source.calls == taken


def test_a_paint_error_keeps_the_timer() -> None:
    source = _Source()

    def paint(_colors: ThemeColors) -> None:
        raise RuntimeError("css")

    service, clock, _bus, _watches, _holder = _service(source, apply_colors=paint)
    service.set_output(HDMI)
    service.set_base_theme(_space())
    service.set_mode(ColorMode.SCREEN)
    assert service.last_colors is not None
    assert service.last_error == ""
    assert clock.pending


def test_a_bad_sample_read_keeps_going() -> None:
    source = _Source()

    def explode(_sample: ColorSample) -> tuple[Swatch, ...]:
        raise RuntimeError("extract")

    service, clock, _bus, _watches, _holder = _service(source, extract=explode)
    service.set_output(HDMI)
    service.set_base_theme(_space())
    service.set_mode(ColorMode.SCREEN)
    assert service.last_colors is None
    assert service.last_error == "error"
    assert clock.pending


def test_close_drops_the_inflight_sample() -> None:
    source = _Source()
    deferred = _Deferred()
    applied: list[ThemeColors] = []
    service, _clock, _bus, _watches, _holder = _service(
        source,
        spawn=deferred,
        apply_colors=applied.append,
    )
    service.set_output(HDMI)
    service.set_base_theme(_space())
    service.set_mode(ColorMode.SCREEN)
    service.close()
    deferred.run()
    assert source.calls == 0
    assert applied == []
    assert service.last_colors is None


def test_manual_mode_paints_without_a_capture_and_comes_back() -> None:
    source = _Source()
    applied: list[ThemeColors] = []
    quiet = Theme(
        key="space",
        name="Space",
        colors=_space().colors,
        effects=_space().effects,
        shape=_space().shape,
        animation=ThemeAnimation(enabled=False, duration=160),
    )
    service, _clock, _bus, _watches, _holder = _service(source, apply_colors=applied.append)
    service.set_base_theme(quiet)
    assert service.set_manual_colors({"background": "#112233", "success": "#000000"}) is None
    service.set_output(HDMI)
    service.set_mode(ColorMode.MANUAL)
    assert source.calls == 0
    assert applied[-1].success == quiet.colors.success
    service.set_mode(ColorMode.SCREEN)
    assert source.calls == 1
    service.set_mode(ColorMode.MANUAL)
    assert source.calls == 1
    assert applied[-1].success == quiet.colors.success


def test_fullscreen_event_uses_the_active_window() -> None:
    source = _Source()
    service, _clock, bus, _watches, _holder = _service(source)
    service.start()
    service.set_output(HDMI)
    service.set_mode(ColorMode.SCREEN)
    window = ActiveWindow(
        address="0x55",
        app_class="zen",
        application_name="Zen",
        title="Zen",
        icon="",
        fullscreen=1,
    )
    bus.emit(FULLSCREEN_CHANGED, type("Snapshot", (), {"active_window": window})())
    assert "fullscreen" in service.pause_reasons
    assert service.pause_reasons


def _production_service(base: Theme, clock: _Clock, push_borders=None):
    """The service on the bus of the shell: each event waits its turn in GLib."""
    bus = EventBus(dispatch_on_main=True)
    painted: list[Theme] = []

    def apply_colors(colors: ThemeColors) -> None:  # as ThemeManager does
        painted.append(replace(base, colors=replace(colors)))
        bus.emit("theme_changed", painted[-1])

    service = AdaptiveColorService(
        bus,
        source=_Source(),
        apply_colors=apply_colors,
        push_borders=push_borders,
        schedule_later=clock.later,
        schedule_cancel=clock.cancel,
        clock_ms=lambda: clock.now,
    )
    service.start()
    service.set_base_theme(base)
    service.set_output(HDMI)
    service.set_mode(ColorMode.MANUAL)
    return service, bus, painted


def _drain() -> None:
    context = GLib.MainContext.default()
    while context.iteration(False):
        pass


RED = (Swatch("#202028", 0.7), Swatch("#C02020", 0.3))
GRAY = (Swatch("#808080", 1.0),)


def test_own_colors_never_become_the_base_theme() -> None:
    base = replace(_space(), animation=ThemeAnimation(enabled=False, duration=160))
    service, bus, painted = _production_service(base, _Clock())
    try:
        service._last_swatches = RED
        service.set_chroma(85)
        _drain()
        assert painted[-1].colors.primary != base.colors.primary
        assert service._base is base
        # A gray scene has no tint of its own: the accents of the TOML come back.
        service._last_swatches = GRAY
        service.set_chroma(85)
        _drain()
        assert service.last_colors == roles(base, GRAY)
    finally:
        service.close()


def test_a_fade_does_not_rebuild_the_palette_on_each_frame() -> None:
    clock = _Clock()
    service, _bus, painted = _production_service(_space(), clock)
    built: list[Theme] = []
    try:
        service._last_swatches = RED
        service._roles = lambda theme, swatches: built.append(theme) or roles(theme, swatches)
        service.set_chroma(85)
        while service.transitioning:
            clock.now += 16
            clock.fire()
            _drain()
        assert len(painted) > 5
        assert len(built) == 1
        assert painted[-1].colors == service.last_colors
    finally:
        service.close()


def test_another_theme_during_a_fade_becomes_the_base() -> None:
    clock = _Clock()
    service, bus, _painted = _production_service(_space(), clock)
    try:
        service._last_swatches = RED
        service.set_chroma(85)
        clock.now += 48
        clock.fire()  # one frame of ours is still queued
        other = replace(_space(), key="other", colors=_recolored(_space().colors, success="#112233"))
        bus.emit("theme_changed", other)
        _drain()
        assert service._base is other
        assert service.last_colors is not None
        assert service.last_colors.success == "#112233"
    finally:
        service.close()


def _reload(theme: Theme, bus: EventBus, painted: list[Theme]) -> None:
    """Another font or theme: ThemeManager paints the TOML and says so."""
    painted.append(theme)
    bus.emit("theme_changed", theme)
    _drain()


def test_a_reloaded_theme_does_not_cover_the_palette() -> None:
    clock = _Clock()
    borders: list[ThemeColors] = []
    base = replace(_space(), animation=ThemeAnimation(enabled=False, duration=160))
    service, bus, painted = _production_service(base, clock, borders.append)
    try:
        service._last_swatches = RED
        service.set_chroma(85)
        _drain()
        palette = service.last_colors
        _reload(base, bus, painted)
        assert painted[-1].colors == palette
        assert borders == [palette, palette]  # the reload of Hyprland took them too
        frames = len(painted)
        _drain()
        assert len(painted) == frames
        # Other status colors: they come from the new theme.
        _reload(replace(base, colors=_recolored(base.colors, success="#112233")), bus, painted)
        assert painted[-1].colors == replace(palette, success="#112233")
    finally:
        service.close()


def test_a_reload_during_a_fade_ends_on_the_palette() -> None:
    clock = _Clock()
    service, bus, painted = _production_service(_space(), clock)
    try:
        service._last_swatches = RED
        service.set_chroma(85)
        clock.now += 48
        clock.fire()
        _reload(_space(), bus, painted)
        while service.transitioning:
            clock.now += 16
            clock.fire()
            _drain()
        assert painted[-1].colors == service.last_colors
        assert not clock.pending
    finally:
        service.close()


def test_a_reload_keeps_the_manual_colors() -> None:
    base = replace(_space(), animation=ThemeAnimation(enabled=False, duration=160))
    service, bus, painted = _production_service(base, _Clock())
    try:
        service._last_swatches = RED  # left by a mode used before
        manual = service.set_manual_colors({"background": "#103020"})
        _reload(base, bus, painted)
        assert painted[-1].colors == manual
    finally:
        service.close()


def test_the_same_palette_comes_back_after_turning_it_off() -> None:
    base = replace(_space(), animation=ThemeAnimation(enabled=False, duration=160))
    service, bus, painted = _production_service(base, _Clock())
    try:
        manual = service.set_manual_colors({"background": "#103020"})
        service.set_mode(ColorMode.OFF)
        _reload(base, bus, painted)
        assert painted[-1] is base
        service.set_mode(ColorMode.MANUAL)
        assert painted[-1].colors == manual
    finally:
        service.close()


def test_with_the_mode_off_a_theme_is_only_remembered() -> None:
    service, bus, painted = _production_service(_space(), _Clock())
    try:
        service.set_mode(ColorMode.OFF)
        service._last_swatches = RED
        other = replace(_space(), key="other")
        bus.emit("theme_changed", other)
        _drain()
        assert service._base is other
        assert painted == []
    finally:
        service.close()


def _main() -> None:
    test_work_region_excludes_the_top_bar()
    test_stable_id_is_what_grim_accepts()
    test_grim_argv_uses_region_or_toplevel_and_skips_the_cursor()
    test_grim_source_downsamples_without_spawning_grim()
    test_stable_id_resolves_once_until_the_window_changes()
    test_off_mode_does_not_capture()
    test_screen_request_uses_the_monitor_name_and_work_region()
    test_one_flight_keeps_a_single_rerun()
    test_monitor_change_drops_the_sample_in_flight()
    test_identical_frames_skip_extraction_and_slow_the_timer()
    test_fullscreen_pauses_screen_and_wallpaper_only()
    test_fullscreen_drops_the_inflight_screen_sample()
    test_window_fullscreen_waits_the_slow_interval()
    test_shell_window_is_not_sampled()
    test_failed_capture_keeps_the_previous_palette()
    test_off_restores_once_and_close_does_not()
    test_wallpaper_id_triggers_one_tick_and_the_watch_stops_with_the_mode()
    test_monitor_event_follows_the_focused_output()
    test_theme_change_reuses_swatches_without_another_capture()
    test_manual_colors_reject_bad_hex_and_keep_status_roles_readable()
    test_extract_keeps_dominant_color_and_merges_nearby_shades()
    test_palette_clamps_neon_keeps_gray_accents_and_passes_contrast()
    test_hysteresis_ignores_noise_and_accepts_a_repeated_mid_shift()
    test_status_colors_patch_without_counting_as_a_new_palette()
    test_a_light_bar_keeps_dark_text_while_fading()
    test_fade_eases_symmetrically_and_lands_on_the_target()
    test_motion_holds_the_palette_until_the_animation_ends()
    test_motion_pauses_an_existing_fade_and_resumes_the_latest_palette()
    test_service_holds_during_motion_and_pushes_borders_only_when_settled()
    test_runtime_colors_skip_hyprland_reload()
    test_shell_motion_overlaps_until_the_last_release()
    test_bar_inset_extends_past_the_reserved_zone()
    test_attach_paints_through_the_theme_and_waits_for_motion()
    test_slower_sampling_waits_longer_and_off_restores_again()
    test_mode_names_and_manual_line_drop_garbage()
    test_pinned_monitor_stays_put_and_pauses_when_it_leaves()
    test_missing_grim_is_a_skip()
    test_restart_samples_the_probed_output()
    test_resolution_change_drops_the_inflight_sample()
    test_output_loss_pauses_and_comes_back()
    test_window_mode_keeps_sampling_when_the_output_is_gone()
    test_a_paint_error_keeps_the_timer()
    test_a_bad_sample_read_keeps_going()
    test_close_drops_the_inflight_sample()
    test_manual_mode_paints_without_a_capture_and_comes_back()
    test_own_colors_never_become_the_base_theme()
    test_a_fade_does_not_rebuild_the_palette_on_each_frame()
    test_another_theme_during_a_fade_becomes_the_base()
    test_with_the_mode_off_a_theme_is_only_remembered()
    test_a_reloaded_theme_does_not_cover_the_palette()
    test_a_reload_during_a_fade_ends_on_the_palette()
    test_a_reload_keeps_the_manual_colors()
    test_the_same_palette_comes_back_after_turning_it_off()
    test_fullscreen_event_uses_the_active_window()
    print("adaptive color tests ok")


if __name__ == "__main__":
    _main()
