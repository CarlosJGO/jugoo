"""Audio service providing single source of truth for workspace audio streams."""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
from dataclasses import dataclass, replace
from typing import Any, Callable

from ... import config as shell_config
from ...eventbus import EventBus
from ...models import (
    AudioDevice,
    AudioSnapshot,
    AudioStream,
    HyprlandSnapshot,
    SystemVolumeState,
    Window,
    WorkspaceAudioState,
)

AUDIO_CHANGED = "audio_changed"
WORKSPACE_CHANGED = "workspace_changed"
WINDOW_OPENED = "window_opened"
WINDOW_CLOSED = "window_closed"
_AUDIO_COMMAND_TIMEOUT_SEC = 2.0
_QUERY_RETRY_SEC = 0.5

# ``pactl subscribe`` facilities that can change the snapshot. ``client`` stays
# out: every pactl query is itself a client, so it would refresh forever.
_AUDIO_FACILITIES = frozenset(
    {"sink", "sink-input", "source", "source-output", "server", "card"}
)


def is_audio_event(line: str) -> bool:
    """True for ``Event 'change' on sink #69`` style lines that matter here."""
    facility = line.partition(" on ")[2].split(" ", 1)[0].strip()
    return facility in _AUDIO_FACILITIES


def parent_pid(pid: int) -> int:
    """The process that started ``pid``; 0 if it is gone."""
    try:
        with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as file:
            # The name goes in brackets and may contain anything, brackets too.
            return int(file.read().rpartition(")")[2].split()[1])
    except (OSError, ValueError, IndexError):
        return 0


# Codec / chip nicks that do not identify the listening device for humans.
_CODEC_LABEL = re.compile(
    r"^(?:ALC|CMI|USB)\d+\b|^HD-Audio\b|\bALC\d+\s+(?:Analog|Digital)\b",
    re.IGNORECASE,
)

_PORT_TYPE_LABELS = {
    "headphones": "Auriculares",
    "headset": "Auriculares",
    "line": "Parlantes",
    "speaker": "Parlantes",
    "speakers": "Parlantes",
    "hdmi": "HDMI",
    "displayport": "DisplayPort",
}


def _clean_label(value: object) -> str:
    text = str(value or "").strip()
    if not text or text == "(null)":
        return ""
    return text


def _is_codec_label(text: str) -> bool:
    value = text.strip()
    if not value:
        return True
    if _CODEC_LABEL.search(value):
        return True
    lowered = value.casefold()
    return lowered in {"analog", "digital", "stereo", "estéreo analógico", "estereo analogico"}


def _label_from_port_name(port_name: str) -> str:
    name = port_name.casefold()
    if "headphone" in name or "headset" in name:
        return "Auriculares"
    if "lineout" in name or "line-out" in name or "line_out" in name:
        return "Parlantes"
    if "speaker" in name:
        return "Parlantes"
    if "hdmi" in name:
        return "HDMI"
    if "displayport" in name or name.endswith("-dp") or ".dp-" in name:
        return "DisplayPort"
    return ""


def _active_port_label(item: dict[str, Any]) -> str:
    """Human label for the sink's active port (headphones vs speakers, etc.)."""
    active = _clean_label(item.get("active_port"))
    if not active:
        return ""

    ports = item.get("ports") or []
    port: dict[str, Any] | None = None
    if isinstance(ports, dict):
        candidate = ports.get(active)
        if isinstance(candidate, dict):
            port = candidate
    elif isinstance(ports, list):
        for entry in ports:
            if isinstance(entry, dict) and _clean_label(entry.get("name")) == active:
                port = entry
                break

    if port is not None:
        port_type = _clean_label(port.get("type"))
        mapped = _PORT_TYPE_LABELS.get(port_type.casefold())
        if mapped:
            return mapped
        description = _clean_label(port.get("description"))
        if description and not _is_codec_label(description):
            return description

    return _label_from_port_name(active)


def friendly_device_description(item: dict[str, Any], *, fallback: str = "") -> str:
    """Pick a human-readable sink/source label from pactl JSON.

    Prefer the active port (Auriculares / Parlantes) over codec nicks like
    ``ALC897 Analog``, which do not tell the user where sound is coming from.
    """
    props = item.get("properties", {}) or {}
    port_label = _active_port_label(item)
    nick = _clean_label(props.get("node.nick"))

    if port_label in {"Auriculares", "Parlantes"}:
        return port_label

    if nick and not _is_codec_label(nick):
        return nick

    if port_label:
        return port_label

    candidates = (
        props.get("device.product.name"),
        props.get("device.description"),
        item.get("description"),
        props.get("node.description"),
        item.get("name"),
        fallback,
    )
    for value in candidates:
        text = _clean_label(value)
        if text and not _is_codec_label(text):
            return text
    for value in candidates:
        text = _clean_label(value)
        if text:
            return text
    return fallback or "Salida de audio"


def build_system_volume_state(
    sinks: list[dict[str, Any]],
    default_sink_name: str,
) -> SystemVolumeState | None:
    """Resolve default-sink volume/mute from pactl sink list JSON."""
    if not default_sink_name:
        return None
    target = default_sink_name.strip()
    selected: dict[str, Any] | None = None
    for item in sinks:
        name = str(item.get("name", "")).strip()
        if name == target:
            selected = item
            break
    if selected is None and sinks:
        selected = sinks[0]
    if selected is None:
        return None
    name = str(selected.get("name", target)).strip() or target
    return SystemVolumeState(
        sink_name=name,
        sink_description=friendly_device_description(selected, fallback=name),
        volume=AudioService._volume_from_item(selected),
        is_muted=bool(selected.get("mute", False)),
    )


def audio_output_icon_name(state: SystemVolumeState | None) -> str:
    """Choose a symbolic icon for the active physical output when identifiable."""
    if state is None:
        return "audio-speakers-symbolic"
    output_name = f"{state.sink_description} {state.sink_name}".casefold()
    headphone_terms = (
        "auricular",
        "audifono",
        "audífono",
        "headphone",
        "headset",
        "earbud",
        "earphone",
    )
    if any(term in output_name for term in headphone_terms):
        return "audio-headphones-symbolic"
    return "audio-speakers-symbolic"


@dataclass(frozen=True)
class _PactlState:
    sinks: list[dict[str, Any]]
    sources: list[dict[str, Any]]
    playback: list[dict[str, Any]]
    capture: list[dict[str, Any]]
    default_sink: str


class AudioService:
    """Monitors audio streams and maps them to workspaces using EventBus snapshot events."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._snapshot = AudioSnapshot(workspaces_audio=())
        self._snapshot_lock = threading.RLock()
        self._refresh_lock = threading.RLock()
        self._hyprland_windows: tuple[Window, ...] = ()
        # Last pactl reply; window changes are mapped onto it without asking again.
        self._pactl_state: _PactlState | None = None
        self._stop_event = threading.Event()
        self._wake = threading.Event()
        self._query_failed = False
        self._thread: threading.Thread | None = None
        self._subscribe_thread: threading.Thread | None = None
        self._subscribe_process: subprocess.Popen[str] | None = None
        self._operation_threads: set[threading.Thread] = set()
        self._operation_threads_lock = threading.Lock()
        self._stream_volume_lock = threading.Lock()
        self._pending_stream_volumes: dict[str, float] = {}
        self._stream_volume_updates_running: set[str] = set()
        # Default-sink volume from the bar slider: coalesced like stream volumes.
        self._pending_system_volume: float | None = None
        self._system_volume_update_running = False

        self._event_bus.subscribe(WORKSPACE_CHANGED, self._on_hyprland_workspace_changed, on_main=False)
        self._event_bus.subscribe(WINDOW_OPENED, self._on_hyprland_workspace_changed, on_main=False)
        self._event_bus.subscribe(WINDOW_CLOSED, self._on_hyprland_workspace_changed, on_main=False)

    @property
    def snapshot(self) -> AudioSnapshot:
        with self._snapshot_lock:
            return self._snapshot

    def refresh(self) -> None:
        """Synchronously rebuild the audio snapshot from current sink inputs."""
        self._refresh_audio()

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._monitor_loop,
            name="audio-service-monitor",
            daemon=True,
        )
        self._thread.start()
        self._subscribe_thread = threading.Thread(
            target=self._subscribe_loop,
            name="audio-service-subscribe",
            daemon=True,
        )
        self._subscribe_thread.start()

    def close(self) -> None:
        self._stop_event.set()
        self._wake.set()
        process = self._subscribe_process
        self._subscribe_process = None
        if process is not None:
            try:
                process.terminate()
                process.wait(timeout=0.5)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    process.kill()
                except OSError:
                    pass
        for thread in (self._thread, self._subscribe_thread):
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=2.0)
        self._thread = None
        self._subscribe_thread = None
        with self._operation_threads_lock:
            operation_threads = tuple(self._operation_threads)
        for thread in operation_threads:
            if thread is not threading.current_thread():
                thread.join(timeout=_AUDIO_COMMAND_TIMEOUT_SEC + 0.5)
        self._event_bus.unsubscribe(WORKSPACE_CHANGED, self._on_hyprland_workspace_changed)
        self._event_bus.unsubscribe(WINDOW_OPENED, self._on_hyprland_workspace_changed)
        self._event_bus.unsubscribe(WINDOW_CLOSED, self._on_hyprland_workspace_changed)

    def set_stream_volume(self, stream_id: str, volume: float) -> None:
        """Set volume (0.0 to 1.0) for a playback or capture stream."""
        if self._stop_event.is_set():
            return
        stream_id = str(stream_id)
        clamped_volume = max(0.0, min(1.0, volume))
        stream_kind = self._stream_kind_for_id(stream_id)
        with self._stream_volume_lock:
            self._pending_stream_volumes[stream_id] = clamped_volume
            if stream_id in self._stream_volume_updates_running:
                return
            self._stream_volume_updates_running.add(stream_id)

        self._start_operation(
            "audio-set-volume",
            lambda: self._flush_stream_volume(stream_id, stream_kind),
        )

    def set_system_volume(self, volume: float) -> None:
        """Set default-sink volume (0.0 to 1.0) from the bar slider.

        Drags emit many values; only the latest pending one is applied, by a
        single worker, so commands can't finish out of order.
        """
        if self._stop_event.is_set():
            return
        clamped_volume = max(0.0, min(1.0, volume))
        self._apply_system_volume_local(clamped_volume)
        with self._stream_volume_lock:
            self._pending_system_volume = clamped_volume
            if self._system_volume_update_running:
                return
            self._system_volume_update_running = True
        self._start_operation("audio-set-system-volume", self._flush_system_volume)

    def _flush_system_volume(self) -> None:
        while not self._stop_event.is_set():
            with self._stream_volume_lock:
                volume = self._pending_system_volume
                self._pending_system_volume = None
                if volume is None:
                    self._system_volume_update_running = False
                    return
            if not self._run_command(
                ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{round(volume * 100)}%"]
            ):
                self._run_command(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{volume:.2f}"])
        with self._stream_volume_lock:
            self._system_volume_update_running = False

    def _apply_system_volume_local(self, volume: float) -> None:
        """Optimistic snapshot update so the bar follows the drag immediately."""
        with self._snapshot_lock:
            current = self._snapshot.system_volume
            if current is None:
                return
            self._snapshot = replace(
                self._snapshot, system_volume=replace(current, volume=volume)
            )
            snapshot = self.snapshot
        self._event_bus.emit(AUDIO_CHANGED, snapshot)

    def _flush_stream_volume(self, stream_id: str, stream_kind: str) -> None:
        while not self._stop_event.is_set():
            with self._stream_volume_lock:
                volume = self._pending_stream_volumes.pop(stream_id, None)
                if volume is None:
                    self._stream_volume_updates_running.discard(stream_id)
                    return

            vol_pct = f"{int(volume * 100)}%"
            if stream_kind == "capture":
                command = ["pactl", "set-source-output-volume", str(stream_id), vol_pct]
            else:
                command = ["pactl", "set-sink-input-volume", str(stream_id), vol_pct]
            succeeded = self._run_command(command)
            if not succeeded and stream_kind != "capture":
                succeeded = self._run_command(
                    ["wpctl", "set-volume", str(stream_id), str(volume)],
                )
            if succeeded and not self._stop_event.is_set():
                self._update_stream_volume_local(stream_id, volume)

        with self._stream_volume_lock:
            self._pending_stream_volumes.pop(stream_id, None)
            self._stream_volume_updates_running.discard(stream_id)

    def toggle_stream_mute(self, stream_id: str) -> None:
        """Toggle mute state for a playback or capture stream."""
        stream_kind = self._stream_kind_for_id(stream_id)

        def _exec_toggle() -> None:
            if stream_kind == "capture":
                command = ["pactl", "set-source-output-mute", str(stream_id), "toggle"]
            else:
                command = ["pactl", "set-sink-input-mute", str(stream_id), "toggle"]
            if self._run_command(command) and not self._stop_event.is_set():
                self._toggle_stream_mute_local(stream_id)

        self._start_operation("audio-toggle-mute", _exec_toggle)

    def set_playback_sink(self, stream_id: str, sink_id: str) -> None:
        """Route a playback stream to a different output device."""
        def _exec_move() -> None:
            if self._run_command(["pactl", "move-sink-input", str(stream_id), str(sink_id)]):
                self.refresh()

        self._start_operation("audio-move-playback", _exec_move)

    def set_capture_source(self, stream_id: str, source_id: str) -> None:
        """Route a capture stream to a different input device."""
        def _exec_move() -> None:
            if self._run_command(["pactl", "move-source-output", str(stream_id), str(source_id)]):
                self.refresh()

        self._start_operation("audio-move-capture", _exec_move)

    def _stream_kind_for_id(self, stream_id: str) -> str:
        with self._snapshot_lock:
            for ws_state in self._snapshot.workspaces_audio:
                for stream in ws_state.streams:
                    if stream.id == stream_id:
                        return stream.stream_kind
        return "playback"

    def _on_hyprland_workspace_changed(self, payload: Any) -> None:
        if isinstance(payload, HyprlandSnapshot):
            windows: list[Window] = []
            for ws in payload.workspaces:
                windows.extend(ws.windows)
            if tuple(windows) == self._hyprland_windows:
                return
            self._hyprland_windows = tuple(windows)
            # Windows only decide where each stream is shown. Changes in the
            # streams themselves arrive through ``pactl subscribe``.
            with self._refresh_lock:
                if self._pactl_state is not None:
                    self._publish(self._pactl_state)
                    return
            self._refresh_audio()

    def _monitor_loop(self) -> None:
        """Refresh when an event wakes it; the timeout is only a safety net.

        Events that land during a refresh leave ``_wake`` set, so a burst ends
        in one extra refresh with the final state instead of one per event.
        """
        while not self._stop_event.is_set():
            self._wake.clear()
            succeeded = False
            try:
                succeeded = self._refresh_audio()
            except Exception as err:
                print(f"shell (audio service): {err}")
            if succeeded:
                self._wake.wait(max(1.0, float(shell_config.AUDIO_POLL_INTERVAL_SEC)))
            else:
                # No event announces that a failed query would work again.
                self._stop_event.wait(_QUERY_RETRY_SEC)

    def _subscribe_loop(self) -> None:
        """Wake the monitor when Pulse/PipeWire reports device or stream changes."""
        while not self._stop_event.is_set():
            try:
                process = subprocess.Popen(
                    ["pactl", "subscribe"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    env={**os.environ, "LC_ALL": "C"},  # the lines are translated
                )
            except OSError:
                return
            self._subscribe_process = process
            self._wake.set()  # changes while there was no subscription
            stdout = process.stdout
            if stdout is None:
                return
            try:
                for line in stdout:
                    if self._stop_event.is_set():
                        break
                    if is_audio_event(line):
                        self._wake.set()
            finally:
                try:
                    process.terminate()
                    process.wait(timeout=0.5)
                except Exception:
                    pass
                if self._subscribe_process is process:
                    self._subscribe_process = None
            if self._stop_event.is_set():
                break
            self._stop_event.wait(1.0)

    def _refresh_audio(self) -> bool:
        """Rebuild the snapshot; False when some pactl query failed."""
        with self._refresh_lock:
            self._query_failed = False
            self._refresh_audio_locked()
            succeeded = not self._query_failed
        if not succeeded and threading.current_thread() is not self._thread:
            self._wake.set()  # the monitor retries until it works
        return succeeded

    def _refresh_audio_locked(self) -> None:
        self._pactl_state = _PactlState(
            sinks=self._query_pactl_json("sinks"),
            sources=self._query_pactl_json("sources"),
            playback=self._query_pactl_json("sink-inputs"),
            capture=self._query_pactl_json("source-outputs"),
            default_sink=self._query_default_sink_name(),
        )
        self._publish(self._pactl_state)

    def _publish(self, state: _PactlState) -> None:
        output_devices = self._devices_from_sinks(state.sinks)
        input_devices = self._devices_from_sources(state.sources)
        output_by_id = {device.id: device for device in output_devices}
        input_by_id = {device.id: device for device in input_devices}

        mapped_states = self._build_workspace_states(
            state.playback,
            state.capture,
            output_by_id,
            input_by_id,
        )
        system_volume = build_system_volume_state(state.sinks, state.default_sink)
        new_snapshot = AudioSnapshot(
            workspaces_audio=tuple(mapped_states.values()),
            output_devices=tuple(output_devices),
            input_devices=tuple(input_devices),
            system_volume=system_volume,
        )

        with self._snapshot_lock:
            changed = self._snapshot != new_snapshot
            had_audio = any(state.has_audio for state in self._snapshot.workspaces_audio)
            self._snapshot = new_snapshot
            has_audio = any(state.has_audio for state in new_snapshot.workspaces_audio)

        if changed or (has_audio and not had_audio):
            self._event_bus.emit(AUDIO_CHANGED, self.snapshot)

    def _query_default_sink_name(self) -> str:
        try:
            result = subprocess.run(
                ["pactl", "get-default-sink"],
                capture_output=True,
                text=True,
                timeout=1.0,
                check=False,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            pass
        self._query_failed = True
        return ""

    def _query_pactl_json(self, target: str) -> list[dict[str, Any]]:
        try:
            res = subprocess.run(
                ["pactl", "-f", "json", "list", target],
                capture_output=True,
                text=True,
                timeout=1.5,
            )
            if res.returncode == 0 and res.stdout.strip():
                data = json.loads(res.stdout)
                if isinstance(data, list):
                    return data
        except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
            pass
        self._query_failed = True
        return []

    @staticmethod
    def _run_command(command: list[str]) -> bool:
        """Execute an audio control command without allowing it to block forever."""
        try:
            result = subprocess.run(
                command,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=_AUDIO_COMMAND_TIMEOUT_SEC,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            print(f"shell (audio service): command unavailable: {error}")
            return False
        if result.returncode != 0:
            print(f"shell (audio service): command failed ({result.returncode}): {' '.join(command[:2])}")
            return False
        return True

    def _start_operation(self, name: str, operation: Callable[[], None]) -> None:
        """Track short-lived control threads so shutdown can wait for them."""
        if self._stop_event.is_set():
            return

        def run() -> None:
            try:
                operation()
            finally:
                with self._operation_threads_lock:
                    self._operation_threads.discard(threading.current_thread())

        thread = threading.Thread(target=run, name=name, daemon=True)
        with self._operation_threads_lock:
            self._operation_threads.add(thread)
        thread.start()

    def _query_output_devices(self) -> list[AudioDevice]:
        return self._devices_from_sinks(self._query_pactl_json("sinks"))

    def _query_input_devices(self) -> list[AudioDevice]:
        return self._devices_from_sources(self._query_pactl_json("sources"))

    def _devices_from_sinks(self, sinks: list[dict[str, Any]]) -> list[AudioDevice]:
        devices: list[AudioDevice] = []
        for item in sinks:
            device_id = str(item.get("index", item.get("id", "")))
            if not device_id:
                continue
            name = str(item.get("name", device_id))
            devices.append(
                AudioDevice(
                    id=device_id,
                    name=name,
                    description=friendly_device_description(item, fallback=name),
                    kind="output",
                ),
            )
        return devices

    def _devices_from_sources(self, sources: list[dict[str, Any]]) -> list[AudioDevice]:
        devices: list[AudioDevice] = []
        for item in sources:
            name = str(item.get("name", ""))
            if name.endswith(".monitor"):
                continue
            device_id = str(item.get("index", item.get("id", "")))
            if not device_id:
                continue
            devices.append(
                AudioDevice(
                    id=device_id,
                    name=name or device_id,
                    description=friendly_device_description(item, fallback=name or device_id),
                    kind="input",
                ),
            )
        return devices

    def _build_workspace_states(
        self,
        playback_raw: list[dict[str, Any]],
        capture_raw: list[dict[str, Any]],
        output_by_id: dict[str, AudioDevice],
        input_by_id: dict[str, AudioDevice],
    ) -> dict[int, WorkspaceAudioState]:
        by_workspace: dict[int, list[AudioStream]] = {}

        for item in playback_raw:
            stream = self._parse_stream_item(
                item,
                stream_kind="playback",
                device_by_id=output_by_id,
                device_key="sink",
            )
            if stream is None:
                continue
            by_workspace.setdefault(stream.workspace_id, []).append(stream)

        for item in capture_raw:
            stream = self._parse_stream_item(
                item,
                stream_kind="capture",
                device_by_id=input_by_id,
                device_key="source",
            )
            if stream is None:
                continue
            by_workspace.setdefault(stream.workspace_id, []).append(stream)

        workspace_states: dict[int, WorkspaceAudioState] = {}
        for ws_id, streams in by_workspace.items():
            has_audio = len(streams) > 0
            is_playing = any(
                stream.is_playing for stream in streams if stream.stream_kind == "playback"
            )
            has_muted = any(stream.is_muted for stream in streams)
            workspace_states[ws_id] = WorkspaceAudioState(
                workspace_id=ws_id,
                has_audio=has_audio,
                is_playing=is_playing,
                has_muted=has_muted,
                streams=tuple(streams),
            )

        return workspace_states

    def _parse_stream_item(
        self,
        item: dict[str, Any],
        *,
        stream_kind: str,
        device_by_id: dict[str, AudioDevice],
        device_key: str,
    ) -> AudioStream | None:
        stream_id = str(item.get("index", item.get("id", "")))
        if not stream_id:
            return None

        props = item.get("properties", {})
        app_name = (
            props.get("application.name")
            or props.get("node.name")
            or item.get("name", "Audio")
        )
        media_title = (
            props.get("media.name")
            or props.get("media.title")
            or item.get("media_name", app_name)
        )
        app_pid = props.get("application.process.id")
        corked = item.get("corked", False)
        is_muted = bool(item.get("mute", False))
        vol_val = self._volume_from_item(item)

        device_id = str(item.get(device_key, ""))
        device = device_by_id.get(device_id)
        device_name = device.description if device is not None else device_id or "Desconocido"

        pid = None
        if app_pid is not None:
            try:
                pid = int(app_pid)
            except (TypeError, ValueError):
                pid = None

        candidates: list[Window] = []
        if pid is not None:
            candidates = self._windows_of_process(pid)

        if not candidates:
            candidates = [
                win
                for win in self._hyprland_windows
                if (
                    app_name.lower() in win.app_class.lower()
                    or win.app_class.lower() in app_name.lower()
                    or app_name.lower() in win.application_name.lower()
                    or win.application_name.lower() in app_name.lower()
                )
            ]

        if not candidates:
            return None

        selected = self._select_best_window_candidate(candidates, media_title, app_name)
        icon_name = selected.icon or (
            "audio-input-microphone" if stream_kind == "capture" else "audio-volume-high"
        )

        return AudioStream(
            id=stream_id,
            application_name=str(app_name),
            title=str(media_title),
            icon=icon_name,
            volume=vol_val,
            is_muted=is_muted,
            is_playing=not corked if stream_kind == "playback" else True,
            stream_kind=stream_kind,
            device_id=device_id,
            device_name=device_name,
            workspace_id=selected.workspace_id,
            window_address=selected.address,
        )

    def _windows_of_process(self, pid: int) -> list[Window]:
        """Windows of the process, or of the closest one above it that has any.

        Chrome, Electron and web apps play from a child process, and by name they are not
        found either: the window is «YouTube» and the stream «Google Chrome».
        """
        for _ in range(16):
            if pid <= 1:
                break
            if windows := [win for win in self._hyprland_windows if win.pid == pid]:
                return windows
            pid = parent_pid(pid)
        return []

    @staticmethod
    def _volume_from_item(item: dict[str, Any]) -> float:
        volume_obj = item.get("volume", {})
        if isinstance(volume_obj, dict):
            for channel_data in volume_obj.values():
                if isinstance(channel_data, dict) and "value_percent" in channel_data:
                    raw_pct = str(channel_data["value_percent"]).rstrip("%")
                    try:
                        return float(raw_pct) / 100.0
                    except ValueError:
                        pass
        return 1.0

    def _select_best_window_candidate(
        self,
        candidates: list[Window],
        media_title: str,
        app_name: str,
    ) -> Window:
        if len(candidates) == 1:
            return candidates[0]

        normalized_title = media_title.casefold()
        normalized_app = app_name.casefold()

        def score(win: Window) -> int:
            score_value = 0
            if win.title and normalized_title and normalized_title in win.title.casefold():
                score_value += 20
            if win.title and normalized_app and normalized_app in win.title.casefold():
                score_value += 10
            if win.application_name and normalized_app and normalized_app in win.application_name.casefold():
                score_value += 5
            if win.workspace_id < 0:
                score_value += 1
            return score_value

        return max(candidates, key=score)

    def _map_streams(
        self,
        mapper: Callable[[AudioStream], AudioStream],
    ) -> None:
        with self._snapshot_lock:
            new_states: list[WorkspaceAudioState] = []
            for ws_state in self._snapshot.workspaces_audio:
                new_streams = tuple(mapper(stream) for stream in ws_state.streams)
                new_states.append(
                    WorkspaceAudioState(
                        workspace_id=ws_state.workspace_id,
                        has_audio=len(new_streams) > 0,
                        is_playing=any(
                            stream.is_playing
                            for stream in new_streams
                            if stream.stream_kind == "playback"
                        ),
                        has_muted=any(stream.is_muted for stream in new_streams),
                        streams=new_streams,
                    ),
                )
            self._snapshot = replace(self._snapshot, workspaces_audio=tuple(new_states))
        self._event_bus.emit(AUDIO_CHANGED, self.snapshot)

    def _update_stream_volume_local(self, stream_id: str, new_volume: float) -> None:
        self._map_streams(
            lambda stream: (
                replace(stream, volume=new_volume)
                if stream.id == stream_id
                else stream
            ),
        )

    def _toggle_stream_mute_local(self, stream_id: str) -> None:
        self._map_streams(
            lambda stream: (
                replace(stream, is_muted=not stream.is_muted)
                if stream.id == stream_id
                else stream
            ),
        )
