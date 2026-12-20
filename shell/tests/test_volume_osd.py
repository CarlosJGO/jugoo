"""Tests for default-sink volume OSD and focus-policy constants."""

from __future__ import annotations

from unittest import mock

from shell.config import VOLUME_OSD_HIDE_DELAY_MS
from shell.eventbus import EventBus
from shell.models import AudioSnapshot, SystemVolumeState
from shell.servicios.audio.audio import AudioService, build_system_volume_state, friendly_device_description



SAMPLE_SINK = {
    "index": 69,
    "name": "alsa_output.pci-0000_30_00.6.analog-stereo",
    "description": "(null)",
    "mute": False,
    "volume": {
        "front-left": {"value_percent": "72%"},
        "front-right": {"value_percent": "72%"},
    },
    "active_port": "analog-output-headphones",
    "ports": [
        {
            "name": "analog-output-lineout",
            "description": "(null)",
            "type": "Line",
        },
        {
            "name": "analog-output-headphones",
            "description": "Auriculares",
            "type": "Headphones",
        },
    ],
    "properties": {"node.nick": "ALC897 Analog"},
}

SAMPLE_SINK_SPEAKERS = {
    **SAMPLE_SINK,
    "active_port": "analog-output-lineout",
}

SAMPLE_HDMI_SINK = {
    "index": 45,
    "name": "alsa_output.pci-0000_12_00.1.hdmi-stereo",
    "description": "(null)",
    "mute": False,
    "volume": {
        "front-left": {"value_percent": "100%"},
        "front-right": {"value_percent": "100%"},
    },
    "active_port": "hdmi-output-0",
    "ports": [
        {
            "name": "hdmi-output-0",
            "description": "HDMI / DisplayPort",
            "type": "HDMI",
        },
    ],
    "properties": {"node.nick": "LM24-B201S"},
}


def _volume(*, percent: int = 72, muted: bool = False, description: str = "Auriculares") -> SystemVolumeState:
    return SystemVolumeState(
        sink_name="alsa_output.pci-0000_30_00.6.analog-stereo",
        sink_description=description,
        volume=percent / 100.0,
        is_muted=muted,
    )


def test_volume_osd_hide_delay_is_1200() -> None:
    assert VOLUME_OSD_HIDE_DELAY_MS == 1200


def test_friendly_device_description_prefers_port_over_codec_nick() -> None:
    assert friendly_device_description(SAMPLE_SINK) == "Auriculares"
    assert friendly_device_description(SAMPLE_SINK_SPEAKERS) == "Parlantes"
    assert friendly_device_description(SAMPLE_HDMI_SINK) == "LM24-B201S"


def test_build_system_volume_state_from_default_sink() -> None:
    state = build_system_volume_state(
        [SAMPLE_SINK],
        "alsa_output.pci-0000_30_00.6.analog-stereo",
    )
    assert state is not None
    assert state.percent == 72
    assert state.is_muted is False
    assert state.sink_description == "Auriculares"


def test_audio_service_includes_system_volume_in_snapshot() -> None:
    service = AudioService(EventBus())
    with mock.patch.object(service, "_query_pactl_json", side_effect=lambda target: {
        "sinks": [SAMPLE_SINK],
        "sources": [],
        "sink-inputs": [],
        "source-outputs": [],
    }.get(target, [])), mock.patch.object(
        service,
        "_query_default_sink_name",
        return_value=SAMPLE_SINK["name"],
    ):
        service._refresh_audio()

    assert service.snapshot.system_volume is not None
    assert service.snapshot.system_volume.percent == 72
    assert service.snapshot.system_volume.sink_description == "Auriculares"


def test_controller_baseline_deduplicates_and_updates_qt():
    from shell.controllers.volume_osd import VolumeOsdController
    audio, shell = mock.Mock(), mock.Mock()
    audio.snapshot = AudioSnapshot(workspaces_audio=(), system_volume=_volume(percent=40))
    controller = VolumeOsdController(EventBus(), audio, shell, hide_delay_ms=200)
    controller.start()
    publish = shell.qt_center.publish_volume_osd
    publish.assert_not_called()
    with mock.patch("shell.controllers.volume_osd.GLib.timeout_add", return_value=11) as timer, mock.patch("shell.controllers.volume_osd.GLib.source_remove"):
        controller._handle_audio_changed(audio.snapshot)
        publish.assert_not_called()
        for percent in (55, 60, 60):
            controller._handle_audio_changed(AudioSnapshot(workspaces_audio=(), system_volume=_volume(percent=percent)))
        assert publish.call_count == timer.call_count == 2
        assert publish.call_args.args[0] == dict(visible=True, percent=60, muted=False, device="Auriculares")
        assert timer.call_args.args[0] == 200
        controller._hide_idle()
        assert publish.call_args.args[0]["visible"] is False
        controller.close()
        count = publish.call_count
        controller._handle_audio_changed(AudioSnapshot(workspaces_audio=(), system_volume=_volume(percent=80)))
        assert publish.call_count == count


def test_controller_mute_device_and_delay_changes():
    from shell.controllers.volume_osd import VolumeOsdController
    audio, shell = mock.Mock(), mock.Mock()
    audio.snapshot = AudioSnapshot(workspaces_audio=(), system_volume=_volume())
    controller = VolumeOsdController(EventBus(), audio, shell)
    controller.start()
    with mock.patch("shell.controllers.volume_osd.GLib.timeout_add", return_value=11) as timer, mock.patch("shell.controllers.volume_osd.GLib.source_remove"):
        controller.set_hide_delay_ms(700)
        controller._handle_audio_changed(AudioSnapshot(workspaces_audio=(), system_volume=_volume(muted=True)))
        assert shell.qt_center.publish_volume_osd.call_args.args[0]["muted"] is True
        assert timer.call_args.args[0] == 700
        controller._handle_audio_changed(AudioSnapshot(workspaces_audio=(), system_volume=_volume(percent=125, description="HDMI Stereo")))
        assert shell.qt_center.publish_volume_osd.call_args.args[0]["percent"] == 125
        assert shell.qt_center.publish_volume_osd.call_args.args[0]["device"] == "HDMI Stereo"
        controller.close()


def test_qt_volume_publishing_has_no_compositor_positioning_or_workers():
    from shell.qt.host.controller import QtCenterHost
    host = QtCenterHost.__new__(QtCenterHost)
    host._enabled = True
    host._native_entry_enabled = lambda: True
    host._server = mock.Mock(client_count=1)
    with mock.patch("subprocess.run") as run, mock.patch("threading.Thread") as worker:
        for visible, percent in [(True, 10), (True, 20), (False, 20)]:
            host.publish_volume_osd(dict(visible=visible, percent=percent))
            assert host._server.broadcast.call_args.args[0].payload == dict(visible=visible, percent=percent, animations=True)
        run.assert_not_called()
        worker.assert_not_called()
    assert host._volume_osd_payload["visible"] is False
