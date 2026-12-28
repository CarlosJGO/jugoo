"""Tests for AudioService device lists, capture streams, and stream grouping."""

from __future__ import annotations

from unittest import mock

from shell.eventbus import EventBus
from shell.models import AudioDevice, AudioStream, SystemVolumeState, Window, WorkspaceAudioState
from shell.servicios.audio.audio import AudioService, audio_output_icon_name
from shell.widgets.audio.audio_stream_row import group_streams_by_app


SAMPLE_SINKS = [
    {
        "index": 69,
        "name": "alsa_output.pci.analog-stereo",
        "description": "Analog Stereo",
        "properties": {"device.description": "Ryzen HD Audio"},
    },
]

SAMPLE_SOURCES = [
    {
        "index": 70,
        "name": "alsa_input.pci.analog-stereo",
        "description": "Analog Input",
        "properties": {},
    },
    {
        "index": 71,
        "name": "alsa_output.pci.analog-stereo.monitor",
        "description": "Monitor",
        "properties": {},
    },
]

SAMPLE_SINK_INPUT = {
    "index": 100,
    "sink": 69,
    "corked": False,
    "mute": False,
    "volume": {"mono": {"value_percent": "50%"}},
    "properties": {
        "application.name": "Firefox",
        "application.process.id": "1234",
        "media.name": "Example Track",
    },
}

SAMPLE_SOURCE_INPUT = {
    "index": 200,
    "source": 70,
    "mute": False,
    "volume": {"mono": {"value_percent": "80%"}},
    "properties": {
        "application.name": "Firefox",
        "application.process.id": "1234",
        "media.name": "Firefox",
    },
}


def _service_with_windows() -> AudioService:
    service = AudioService(EventBus())
    service._hyprland_windows = (
        Window(
            address="0xabc",
            app_class="firefox",
            title="Example Track",
            workspace_id=2,
            application_name="Firefox",
            icon="firefox",
            pid=1234,
        ),
    )
    return service


def test_query_output_devices_parses_pactl_json() -> None:
    service = AudioService(EventBus())
    with mock.patch.object(service, "_query_pactl_json", side_effect=lambda target: SAMPLE_SINKS if target == "sinks" else []):
        devices = service._query_output_devices()
    assert len(devices) == 1
    assert devices[0].kind == "output"
    assert devices[0].description == "Analog Stereo"


def test_query_input_devices_skips_monitors() -> None:
    service = AudioService(EventBus())
    with mock.patch.object(service, "_query_pactl_json", side_effect=lambda target: SAMPLE_SOURCES if target == "sources" else []):
        devices = service._query_input_devices()
    assert len(devices) == 1
    assert devices[0].name == "alsa_input.pci.analog-stereo"


def test_build_workspace_states_includes_playback_and_capture() -> None:
    service = _service_with_windows()
    output_by_id = {"69": AudioDevice(id="69", name="out", description="Analog Stereo", kind="output")}
    input_by_id = {"70": AudioDevice(id="70", name="in", description="Analog Input", kind="input")}

    states = service._build_workspace_states(
        [SAMPLE_SINK_INPUT],
        [SAMPLE_SOURCE_INPUT],
        output_by_id,
        input_by_id,
    )
    assert 2 in states
    streams = states[2].streams
    assert len(streams) == 2
    kinds = {stream.stream_kind for stream in streams}
    assert kinds == {"playback", "capture"}
    playback = next(stream for stream in streams if stream.stream_kind == "playback")
    capture = next(stream for stream in streams if stream.stream_kind == "capture")
    assert playback.device_name == "Analog Stereo"
    assert capture.device_name == "Analog Input"


def test_group_streams_by_app_merges_roles() -> None:
    playback = AudioStream(
        id="100",
        application_name="Firefox",
        title="Track",
        icon="firefox",
        volume=0.5,
        is_muted=False,
        is_playing=True,
        stream_kind="playback",
        device_id="69",
        device_name="Speakers",
        workspace_id=2,
        window_address="0xabc",
    )
    capture = AudioStream(
        id="200",
        application_name="Firefox",
        title="Firefox",
        icon="firefox",
        volume=0.8,
        is_muted=False,
        is_playing=True,
        stream_kind="capture",
        device_id="70",
        device_name="Mic",
        workspace_id=2,
        window_address="0xabc",
    )
    groups = group_streams_by_app((playback, capture))
    assert len(groups) == 1
    _key, grouped_playback, grouped_capture = groups[0]
    assert grouped_playback is playback
    assert grouped_capture is capture


def test_set_playback_sink_invokes_pactl_move() -> None:
    service = _service_with_windows()
    calls: list[list[str]] = []

    def fake_run(command, **_kwargs):
        calls.append(command)
        return mock.Mock(returncode=0)

    with mock.patch("shell.servicios.audio.audio.subprocess.run", fake_run):
        with mock.patch.object(service, "refresh", lambda: None):
            service.set_playback_sink("100", "69")
            import time
            time.sleep(0.08)
    assert calls and calls[0][:3] == ["pactl", "move-sink-input", "100"]


def test_capture_stream_kind_routes_volume_command() -> None:
    service = _service_with_windows()
    service._snapshot = service._snapshot.__class__(
        workspaces_audio=(
            WorkspaceAudioState(
                workspace_id=2,
                has_audio=True,
                is_playing=True,
                has_muted=False,
                streams=(
                    AudioStream(
                        id="200",
                        application_name="Firefox",
                        title="Firefox",
                        icon="firefox",
                        volume=0.5,
                        is_muted=False,
                        is_playing=True,
                        stream_kind="capture",
                        device_id="70",
                        device_name="Mic",
                        workspace_id=2,
                        window_address="0xabc",
                    ),
                ),
            ),
        ),
    )
    calls: list[list[str]] = []

    def fake_run(command, **_kwargs):
        calls.append(command)
        return mock.Mock(returncode=0)

    with mock.patch("shell.servicios.audio.audio.subprocess.run", fake_run):
        service.set_stream_volume("200", 0.25)
        import time
        time.sleep(0.08)
    assert calls and calls[0][:3] == ["pactl", "set-source-output-volume", "200"]


def test_set_stream_volume_coalesces_pending_updates_per_stream() -> None:
    service = _service_with_windows()
    scheduled: list[object] = []
    commands: list[list[str]] = []

    def fake_run(command: list[str]) -> bool:
        commands.append(command)
        if len(commands) == 1:
            service.set_stream_volume("100", 0.9)
        return True

    with mock.patch.object(
        service,
        "_start_operation",
        side_effect=lambda _name, operation: scheduled.append(operation),
    ):
        with mock.patch.object(service, "_run_command", side_effect=fake_run):
            service.set_stream_volume("100", 0.25)
            service.set_stream_volume("100", 0.5)
            assert len(scheduled) == 1
            scheduled[0]()

    assert commands == [
        ["pactl", "set-sink-input-volume", "100", "50%"],
        ["pactl", "set-sink-input-volume", "100", "90%"],
    ]


def test_audio_output_icon_tracks_headphones_and_speakers() -> None:
    headphones = SystemVolumeState(
        sink_name="alsa_output.analog-stereo",
        sink_description="Auriculares",
        volume=0.5,
        is_muted=False,
    )
    speakers = SystemVolumeState(
        sink_name="alsa_output.analog-stereo",
        sink_description="Parlantes",
        volume=0.5,
        is_muted=False,
    )

    assert audio_output_icon_name(headphones) == "audio-headphones-symbolic"
    assert audio_output_icon_name(speakers) == "audio-speakers-symbolic"
    assert audio_output_icon_name(None) == "audio-speakers-symbolic"


if __name__ == "__main__":
    test_query_output_devices_parses_pactl_json()
    test_query_input_devices_skips_monitors()
    test_build_workspace_states_includes_playback_and_capture()
    test_group_streams_by_app_merges_roles()
    test_set_playback_sink_invokes_pactl_move()
    test_capture_stream_kind_routes_volume_command()
    test_set_stream_volume_coalesces_pending_updates_per_stream()
    test_audio_output_icon_tracks_headphones_and_speakers()
    print("audio safe tests OK")


def test_system_volume_drag_is_coalesced_to_the_latest_value(monkeypatch):
    import threading
    from shell.eventbus import EventBus
    from shell.servicios.audio.audio import AudioService
    service = AudioService(EventBus())
    gate = threading.Event()
    commands = []

    def fake_run(command):
        commands.append(command)
        gate.wait(2)
        return True

    monkeypatch.setattr(AudioService, "_run_command", staticmethod(fake_run))
    service.set_system_volume(0.2)  # worker starts and blocks on the first command
    for value in (0.3, 0.4, 0.55):
        service.set_system_volume(value)
    gate.set()
    for thread in list(service._operation_threads):
        thread.join(2)
    volumes = [command[-1] for command in commands]
    assert volumes == ["20%", "55%"]
    assert not service._system_volume_update_running


def _wait_until(condition, timeout=3.0):
    import time
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.005)
    return False


def test_only_audio_facilities_wake_a_refresh():
    from shell.servicios.audio.audio import is_audio_event
    for facility in ("sink", "sink-input", "source", "source-output", "server", "card"):
        assert is_audio_event(f"Event 'change' on {facility} #69\n")
    # Our own queries are clients: reacting to them would loop.
    for line in ("Event 'new' on client #12\n", "Event 'change' on module #3\n", "", "Got SIGINT, exiting.\n"):
        assert not is_audio_event(line)


def test_monitor_is_idle_without_events_and_coalesces_bursts(monkeypatch):
    import threading
    service = AudioService(EventBus())
    refreshes, busy, gate = [], threading.Event(), threading.Event()

    def refresh():
        refreshes.append(1)
        if len(refreshes) == 2:
            busy.set()
            gate.wait(3)
        return True

    monkeypatch.setattr(service, "_refresh_audio", refresh)
    monkeypatch.setattr(service, "_subscribe_loop", lambda: None)
    service.start()
    try:
        assert _wait_until(lambda: len(refreshes) == 1)
        assert not _wait_until(lambda: len(refreshes) > 1, timeout=0.7)  # old poll: 0.5 s
        service._wake.set()
        assert busy.wait(3)
        for _ in range(20):
            service._wake.set()
        gate.set()
        assert _wait_until(lambda: len(refreshes) == 3)
        assert not _wait_until(lambda: len(refreshes) > 3, timeout=0.2)
    finally:
        gate.set()
        service.close()


def test_failed_query_is_retried_without_waiting_for_an_event(monkeypatch):
    service = AudioService(EventBus())
    results = iter([False, False])
    calls = []

    def refresh():
        calls.append(1)
        return next(results, True)

    monkeypatch.setattr("shell.servicios.audio.audio._QUERY_RETRY_SEC", 0.01)
    monkeypatch.setattr(service, "_refresh_audio", refresh)
    monkeypatch.setattr(service, "_subscribe_loop", lambda: None)
    service.start()
    try:
        assert _wait_until(lambda: len(calls) == 3)
    finally:
        service.close()


def test_refresh_reports_pactl_failures_and_asks_the_monitor_to_retry(monkeypatch):
    service = AudioService(EventBus())
    result = mock.Mock(returncode=1, stdout="")
    monkeypatch.setattr("shell.servicios.audio.audio.subprocess.run", lambda *_a, **_k: result)
    assert service._refresh_audio() is False
    assert service._wake.is_set()
    service._wake.clear()
    result.returncode, result.stdout = 0, "[]"
    assert service._refresh_audio() is True
    assert not service._wake.is_set()


def test_microphone_commands_use_real_pactl_names(monkeypatch):
    service = AudioService(EventBus())
    commands, targets = [], []
    monkeypatch.setattr(service, "_stream_kind_for_id", lambda _id: "capture")
    monkeypatch.setattr(service, "_start_operation", lambda _name, operation: operation())
    monkeypatch.setattr(service, "_run_command", lambda command: commands.append(command) or True)
    monkeypatch.setattr(service, "_query_default_sink_name", lambda: "")
    monkeypatch.setattr(service, "_query_pactl_json", lambda target: targets.append(target) or [])
    service.set_stream_volume("7", 0.4)
    service.toggle_stream_mute("7")
    service.set_capture_source("7", "70")
    assert [command[:3] for command in commands] == [
        ["pactl", "set-source-output-volume", "7"],
        ["pactl", "set-source-output-mute", "7"],
        ["pactl", "move-source-output", "7"],
    ]
    assert targets == ["sinks", "sources", "sink-inputs", "source-outputs"]


def test_window_changes_remap_streams_without_asking_pactl(monkeypatch):
    from dataclasses import replace
    from shell.models import ActiveWindow, HyprlandSnapshot, Workspace
    replies = {"sinks": SAMPLE_SINKS, "sources": SAMPLE_SOURCES,
               "sink-inputs": [SAMPLE_SINK_INPUT], "source-outputs": []}
    service, queries = _service_with_windows(), []
    monkeypatch.setattr(service, "_query_pactl_json", lambda target: queries.append(target) or replies[target])
    monkeypatch.setattr(service, "_query_default_sink_name", lambda: SAMPLE_SINKS[0]["name"])
    (window,) = service._hyprland_windows
    active = ActiveWindow(address="", app_class="", application_name="", title="", icon="")

    def emit(*windows):
        workspace = Workspace(id=2, name="2", active=True, windows=windows, icons=(), focused_window_address=None)
        service._on_hyprland_workspace_changed(HyprlandSnapshot(workspaces=(workspace,), active_window=active))

    def where():
        return [(s.workspace_id, s.window_address) for ws in service.snapshot.workspaces_audio for s in ws.streams]

    service._refresh_audio()
    assert where() == [(2, "0xabc")] and len(queries) == 4
    emit(replace(window, title="Otra pestaña"))
    assert where() == [(2, "0xabc")]
    emit(replace(window, workspace_id=5))
    assert where() == [(5, "0xabc")]
    # Two windows of one process: the title still decides, and it can change.
    other = replace(window, address="0xdef", title="Nada", workspace_id=7)
    emit(replace(window, title="Nada"), replace(other, title="Example Track"))
    assert where() == [(7, "0xdef")]
    emit()
    assert where() == []
    assert len(queries) == 4


def _stream_of(windows, parents, **properties):
    service = AudioService(EventBus())
    service._hyprland_windows = windows
    item = {"index": 5, "corked": False, "mute": False,
            "properties": {"application.name": "Google Chrome", "media.name": "Playback", **properties}}
    with mock.patch("shell.servicios.audio.audio.parent_pid", side_effect=lambda pid: parents.get(pid, 0)):
        return service._parse_stream_item(item, stream_kind="playback", device_by_id={}, device_key="sink")


def test_chrome_plays_from_a_child_of_the_process_with_the_window() -> None:
    # With YouTube open its window no longer matches by name either.
    chrome = Window("0x1", "google-chrome", "Canción - YouTube - Google Chrome", -1337, "YouTube", "youtube", pid=100)
    terminal = Window("0x2", "kitty", "kitty", 1, "Kitty", "kitty", pid=50)
    windows = (terminal, chrome)
    stream = _stream_of(windows, {300: 200, 200: 100, 100: 50}, **{"application.process.id": "300"})
    assert stream is not None and (stream.window_address, stream.workspace_id) == ("0x1", -1337)
    # Nothing above it has a window: by name, as before, or nowhere.
    assert _stream_of(windows, {300: 1}, **{"application.process.id": "300"}) is None
    named = _stream_of(windows, {300: 1}, **{"application.process.id": "300", "application.name": "kitty"})
    assert named is not None and named.window_address == "0x2"


def test_parent_pid_reads_the_real_process() -> None:
    import os

    from shell.servicios.audio.audio import parent_pid

    assert parent_pid(os.getpid()) == os.getppid()
    assert parent_pid(2**31 - 2) == 0
