"""Tests for the compact system-volume bar widget helpers."""

from __future__ import annotations

from shell.models import SystemVolumeState
from shell.widgets.barra.volume import _volume_icon_name, _volume_tooltip


def _state(*, percent: int, muted: bool = False) -> SystemVolumeState:
    return SystemVolumeState(
        sink_name="alsa_output.pci",
        sink_description="Speakers",
        volume=percent / 100.0,
        is_muted=muted,
    )


def test_volume_icon_levels() -> None:
    assert _volume_icon_name(None) == "audio-volume-medium-symbolic"
    assert _volume_icon_name(_state(percent=0)) == "audio-volume-muted-symbolic"
    assert _volume_icon_name(_state(percent=20)) == "audio-volume-low-symbolic"
    assert _volume_icon_name(_state(percent=50)) == "audio-volume-medium-symbolic"
    assert _volume_icon_name(_state(percent=90)) == "audio-volume-high-symbolic"
    assert _volume_icon_name(_state(percent=90, muted=True)) == "audio-volume-muted-symbolic"


def test_volume_tooltip() -> None:
    assert "Speakers" in _volume_tooltip(_state(percent=42))
    assert "42%" in _volume_tooltip(_state(percent=42))
    assert "Silenciado" in _volume_tooltip(_state(percent=42, muted=True))


if __name__ == "__main__":
    test_volume_icon_levels()
    test_volume_tooltip()
    print("volume bar tests OK")
