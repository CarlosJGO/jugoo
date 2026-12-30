"""PipeWire-backed audio level sampler for the active-window visualizer."""

from __future__ import annotations

import logging
import os
import select
import subprocess
import threading
import time
from dataclasses import replace

import gi

gi.require_version("GLib", "2.0")

from gi.repository import GLib

from ...config import (
    AUDIO_VISUALIZER_BAR_COUNT,
    AUDIO_VISUALIZER_INTERVAL_MS,
    AUDIO_VISUALIZER_PCM_CHANNELS,
    AUDIO_VISUALIZER_PCM_LATENCY,
    AUDIO_VISUALIZER_PCM_RATE,
)
from ...eventbus import EventBus
from ...models import AudioSnapshot, AudioVisualizerSnapshot, MediaSnapshot
from ...ui.theme import THEME_CHANGED, Theme, ThemeManager, color_to_rgb
from .audio import AUDIO_CHANGED, AudioService
from .audio_levels import (
    FFT_SIZE,
    PcmStream,
    bars_have_energy,
    compute_spectrum_frame,
    empty_bars,
    empty_colors,
    merge_visualizer_snapshot,
    pcm_rms,
    visualizer_should_sample,
)
from ..multimedia.media import MEDIA_CHANGED, MediaService
from .pipewire_monitor import pwcat_record_command, resolve_monitor_target
from .ritmo import Ritmo

AUDIO_VISUALIZER_CHANGED = "audio_visualizer_changed"

_logger = logging.getLogger(__name__)
_DEBUG_LOG_INTERVAL_SEC = 2.0
_PCM_BUFFER_BYTES = FFT_SIZE * 2  # one FFT window of s16 mono


class AudioVisualizerService:
    """Samples PipeWire monitor PCM and publishes smoothed bar levels."""

    def __init__(
        self,
        event_bus: EventBus,
        media_service: MediaService,
        audio_service: AudioService,
        theme_manager: ThemeManager | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._media_service = media_service
        self._audio_service = audio_service
        self._theme_manager = theme_manager
        self._spectrum_palette: tuple[tuple[float, float, float], ...] | None = None
        self._snapshot = AudioVisualizerSnapshot.hidden(AUDIO_VISUALIZER_BAR_COUNT)
        self._bars = empty_bars(AUDIO_VISUALIZER_BAR_COUNT)
        self._peaks = empty_bars(AUDIO_VISUALIZER_BAR_COUNT)
        self._colors = empty_colors(AUDIO_VISUALIZER_BAR_COUNT)
        self._pcm_buffer = bytearray()
        self._pcm_stream = PcmStream()
        self._monitor_target = ""
        self._target_stale = True  # look for the device again before listening
        self._stop_event = threading.Event()
        self._sampler_enabled = False
        # The dancing cat needs levels when the spectrum has nothing to show
        # (music without MPRIS, or the visualizer turned off).
        self._levels_requested = False
        self._levels_only = False
        self._closed = False
        self._paused = False
        self._ritmo = Ritmo(AUDIO_VISUALIZER_PCM_RATE)  # only fed while the cat dances
        self._playing_titles: tuple[str, ...] = ()
        self._sampler_thread: threading.Thread | None = None
        self._pwcat_process: subprocess.Popen[bytes] | None = None
        self._state_lock = threading.RLock()
        self._last_emit_monotonic = 0.0
        self._last_debug_log_monotonic = 0.0

        self._event_bus.subscribe(MEDIA_CHANGED, self._on_media_changed, on_main=False)
        self._event_bus.subscribe(AUDIO_CHANGED, self._on_audio_changed, on_main=False)
        self._event_bus.subscribe(THEME_CHANGED, self._on_theme_changed, on_main=False)

    @property
    def snapshot(self) -> AudioVisualizerSnapshot:
        return self._snapshot

    def start(self) -> None:
        if self._theme_manager is not None:
            self._on_theme_changed(self._theme_manager.theme)
        self._sync_sampling(force=True)

    def request_levels(self, wanted: bool) -> None:
        """Sample even if the spectrum is hidden; see ``snapshot.levels``."""
        if wanted == self._levels_requested:
            return
        self._levels_requested = wanted
        self._sync_sampling(force=True)

    def pause(self, paused: bool) -> None:
        """Nobody sees the bar: no capture. The last frame stays, so that the
        spectrum goes on from there instead of folding and unfolding."""
        with self._state_lock:
            if paused == self._paused:
                return
            self._paused = paused
            if paused:
                self._sampler_enabled = False
                self._stop_event.set()
                return
        self._sync_sampling(force=True)

    def close(self) -> None:
        with self._state_lock:
            self._closed = True
        self._event_bus.unsubscribe(MEDIA_CHANGED, self._on_media_changed)
        self._event_bus.unsubscribe(AUDIO_CHANGED, self._on_audio_changed)
        self._event_bus.unsubscribe(THEME_CHANGED, self._on_theme_changed)
        thread = self._sampler_thread
        self._stop_sampling()
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=1.0)  # pw-cat must not outlive the shell

    def _on_theme_changed(self, theme: Theme) -> None:
        palette = tuple(color_to_rgb(color) for color in theme.spectrum_palette)
        with self._state_lock:
            self._spectrum_palette = palette

    def _on_media_changed(self, media_snapshot: MediaSnapshot) -> None:
        titles = tuple(player.title for player in media_snapshot.players if player.is_playing)
        if titles != self._playing_titles:
            self._playing_titles = titles
            with self._state_lock:
                self._ritmo.reset()  # another song: listen anew, keep swaying meanwhile
        self._handle_target_or_sampling_changed()

    def _on_audio_changed(self, _audio_snapshot: AudioSnapshot) -> None:
        self._handle_target_or_sampling_changed()

    def _handle_target_or_sampling_changed(self) -> None:
        # On the emitting thread, often the main one: finding the device and ending
        # pw-cat wait for other processes, so they are left to the sampler.
        self._target_stale = True
        self._sync_sampling(force=True)

    def _sync_sampling(self, *, force: bool) -> None:
        from ... import config as shell_config

        enabled = bool(shell_config.AUDIO_VISUALIZER_ENABLED)
        if not enabled and not self._levels_requested:
            if self._sampler_enabled or force:
                self._stop_sampling()
            return
        spectrum_wanted = enabled and visualizer_should_sample(self._media_service.snapshot)
        with self._state_lock:
            if self._closed or self._paused:
                return
            # Neither wanted: keep it, so the fade-out belongs to whoever played.
            if spectrum_wanted or self._levels_requested:
                self._levels_only = not spectrum_wanted
                self._sampler_enabled = True
                self._wake_sampler_locked()
            elif self._sampler_enabled or force:
                self._sampler_enabled = False
                if bars_have_energy(self._bars):
                    self._wake_sampler_locked()  # to fade them out
                else:
                    self._clear_bars_locked()
                self._publish_snapshot()

    def _wake_sampler_locked(self) -> None:
        """One on its way out goes on; it only leaves under the lock (``_leaving``)."""
        self._stop_event.clear()
        if self._sampler_thread is None or not self._sampler_thread.is_alive():
            self._sampler_thread = threading.Thread(
                target=self._sampler_loop,
                name="audio-visualizer-sampler",
                daemon=True,
            )
            self._sampler_thread.start()

    def _clear_bars_locked(self) -> None:
        self._bars = empty_bars(AUDIO_VISUALIZER_BAR_COUNT)
        self._peaks = empty_bars(AUDIO_VISUALIZER_BAR_COUNT)
        self._colors = empty_colors(AUDIO_VISUALIZER_BAR_COUNT)

    def _stop_sampling(self) -> None:
        with self._state_lock:
            self._sampler_enabled = False
            self._stop_event.set()
            self._levels_only = False
            self._clear_bars_locked()
            self._publish_snapshot()

    def _leaving(self) -> bool:
        with self._state_lock:
            if not self._stop_event.is_set():
                return False
            self._sampler_thread = None
            process = self._take_pwcat_locked()
        self._end_process(process)
        return True

    def _sampler_loop(self) -> None:
        interval_sec = AUDIO_VISUALIZER_INTERVAL_MS / 1000.0
        while not self._leaving():
            with self._state_lock:
                enabled = self._sampler_enabled
                process = None if enabled else self._take_pwcat_locked()
            if not enabled:
                self._end_process(process)
                time.sleep(interval_sec)
                self._emit_decayed()
                continue

            self._ensure_pwcat_process()
            process = self._pwcat_process
            if process is None or process.stdout is None:
                time.sleep(interval_sec)
                self._emit_decayed()
                continue

            chunk = self._read_pcm_chunk(process)
            if not chunk:
                time.sleep(interval_sec * 0.5)  # if it died, the next round starts another
                self._emit_decayed()
                continue

            with self._state_lock:
                if not self._sampler_enabled:
                    continue  # stopped meanwhile: these bytes come late
                chunk = self._pcm_stream.decode(chunk)
                self._pcm_buffer.extend(chunk)
                if len(self._pcm_buffer) > _PCM_BUFFER_BYTES:
                    del self._pcm_buffer[:-_PCM_BUFFER_BYTES]
                pcm = bytes(self._pcm_buffer)
                self._bars, self._peaks, self._colors = compute_spectrum_frame(
                    pcm,
                    bar_count=AUDIO_VISUALIZER_BAR_COUNT,
                    previous_bars=self._bars,
                    previous_peaks=self._peaks,
                    sample_rate=AUDIO_VISUALIZER_PCM_RATE,
                    palette=self._spectrum_palette,
                )
                if self._levels_requested:
                    self._ritmo.feed(chunk, time.time())
                bars = tuple(self._bars)
                target = self._monitor_target

            self._maybe_log_debug(target, chunk, pcm, bars)

            now = time.monotonic()
            if now - self._last_emit_monotonic >= interval_sec:
                self._last_emit_monotonic = now
                self._publish_snapshot()

            time.sleep(max(0.0, interval_sec * 0.25))

    @staticmethod
    def _read_pcm_chunk(process: subprocess.Popen[bytes], *, max_bytes: int = 4096) -> bytes:
        stdout = process.stdout
        if stdout is None:
            return b""
        try:
            fd = stdout.fileno()
            ready, _, _ = select.select([fd], [], [], 0.08)
            if not ready:
                return b""
            return os.read(fd, max_bytes)
        except Exception as exc:
            _logger.debug("Visualizer PCM read failed: %s", exc)
            return b""

    def _maybe_log_debug(
        self,
        target: str,
        chunk: bytes,
        pcm: bytes,
        bars: tuple[float, ...],
    ) -> None:
        if not _logger.isEnabledFor(logging.DEBUG):
            return
        now = time.monotonic()
        if now - self._last_debug_log_monotonic < _DEBUG_LOG_INTERVAL_SEC:
            return
        self._last_debug_log_monotonic = now
        sample_count = len(pcm) // 2
        _logger.debug(
            "visualizer target=%s chunk_bytes=%d samples=%d chunk_rms=%.1f pcm_rms=%.1f bars=%s",
            target,
            len(chunk),
            sample_count,
            pcm_rms(chunk),
            pcm_rms(pcm),
            tuple(round(value, 2) for value in bars),
        )

    def _emit_decayed(self) -> None:
        with self._state_lock:
            if self._stop_event.is_set():
                return  # off, or the last frame has to stay
            self._bars, self._peaks, self._colors = compute_spectrum_frame(
                b"",
                bar_count=AUDIO_VISUALIZER_BAR_COUNT,
                previous_bars=self._bars,
                previous_peaks=self._peaks,
                sample_rate=AUDIO_VISUALIZER_PCM_RATE,
                palette=self._spectrum_palette,
            )
            exhausted = not self._sampler_enabled and not bars_have_energy(self._bars)
            if exhausted:
                self._clear_bars_locked()
                self._stop_event.set()
        now = time.monotonic()
        if now - self._last_emit_monotonic >= AUDIO_VISUALIZER_INTERVAL_MS / 1000.0 or exhausted:
            self._last_emit_monotonic = now
            self._publish_snapshot()

    def _ensure_pwcat_process(self) -> None:
        """Only on the sampler's thread, which alone starts pw-cat and waits for it."""
        with self._state_lock:
            stale, self._target_stale = self._target_stale, False
            target = self._monitor_target
        if stale or not target:
            target = resolve_monitor_target(
                self._media_service.snapshot,
                self._audio_service.snapshot,
            )
        process = self._pwcat_process
        if process is not None and process.poll() is None and target == self._monitor_target:
            return
        with self._state_lock:
            self._take_pwcat_locked()
            self._monitor_target = target
        self._end_process(process)
        _logger.debug("Visualizer monitor target -> %s", target)
        command = pwcat_record_command(
            target,
            rate=AUDIO_VISUALIZER_PCM_RATE,
            channels=AUDIO_VISUALIZER_PCM_CHANNELS,
            latency=AUDIO_VISUALIZER_PCM_LATENCY,
        )
        try:
            self._pcm_stream = PcmStream()
            self._pwcat_process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            _logger.debug("Started pw-cat for visualizer: %s", " ".join(command))
        except OSError as exc:
            _logger.debug("Could not start pw-cat visualizer: %s", exc)
            self._pwcat_process = None

    def _take_pwcat_locked(self) -> subprocess.Popen[bytes] | None:
        process, self._pwcat_process = self._pwcat_process, None
        if process is not None:
            self._pcm_buffer.clear()
            self._ritmo.reset()
        return process

    @staticmethod
    def _end_process(process: subprocess.Popen[bytes] | None) -> None:
        """Ask it to end and collect it, by force if it does not obey."""
        if process is None:
            return
        try:
            process.terminate()
            try:
                process.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=1.0)
        except (OSError, subprocess.TimeoutExpired) as exc:
            _logger.debug("Could not end pw-cat: %s", exc)
        if process.stdout is not None:
            process.stdout.close()

    def _publish_snapshot(self) -> None:
        with self._state_lock:  # nothing computed before stopping may be told after it
            visible, bars, peaks, colors = merge_visualizer_snapshot(
                self._media_service.snapshot,
                self._bars,
                bar_count=AUDIO_VISUALIZER_BAR_COUNT,
                colors=self._colors,
                peaks=self._peaks,
            )
            pulso = self._ritmo.pulso if self._levels_requested else None
            beat = (round(pulso.at, 3), round(pulso.period, 4)) if pulso is not None else ()
            if self._levels_only:
                next_snapshot = replace(
                    AudioVisualizerSnapshot.hidden(AUDIO_VISUALIZER_BAR_COUNT),
                    levels=bars,
                    beat=beat,
                )
            else:
                next_snapshot = AudioVisualizerSnapshot(
                    visible=visible,
                    bars=bars,
                    peaks=peaks,
                    colors=colors,
                    beat=beat,
                )
            if next_snapshot == self._snapshot:
                return
            self._snapshot = next_snapshot
            self._event_bus.emit(AUDIO_VISUALIZER_CHANGED, next_snapshot)
