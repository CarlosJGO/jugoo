"""Límite radial: apps per ring before the pinned radial grows outward."""
from collections import Counter
from types import SimpleNamespace
from unittest.mock import Mock

from shell import config
from shell.settings.schema import build_settings_catalog
from shell.widgets.aplicaciones.radial_layout import radial_layout


def _rings(layout):
    return sorted(Counter(p.ring for p in layout.positions).values(), reverse=True)


def test_ring_limit_adds_outer_rings_and_never_overfills():
    assert _rings(radial_layout(12, 1920, 1080, ring_limit=12)) == [12]
    assert _rings(radial_layout(12, 1920, 1080, ring_limit=8)) == [6, 6]
    assert _rings(radial_layout(12, 1920, 1080, ring_limit=5)) == [4, 4, 4]
    assert _rings(radial_layout(8, 1920, 1080, ring_limit=8)) == [8]
    assert _rings(radial_layout(9, 1920, 1080, ring_limit=8)) == [5, 4]


def test_ring_limit_is_clamped():
    assert radial_layout(12, 1920, 1080, ring_limit=0).ring_count == 4  # min 3 per ring
    assert radial_layout(30, 1920, 1080, ring_limit=99).ring_count == 2  # max 24 per ring


def test_setting_is_named_limite_radial_and_drives_config():
    (definition,) = [d for d in build_settings_catalog() if d.key == "widgets.radial_ring_limit"]
    assert definition.label == "Límite radial" and definition.config_attr == "RADIAL_RING_LIMIT"
    assert not [d for d in build_settings_catalog() if d.key == "widgets.pinned_apps_limit"]


def test_radial_host_uses_the_configured_limit(monkeypatch):
    from shell.qt.host import radial as radial_module

    apps = [SimpleNamespace(id=f"a{i}", name=f"A{i}", icon="") for i in range(12)]
    host = SimpleNamespace(
        _applications=SimpleNamespace(snapshot=SimpleNamespace(pinned_apps=lambda: apps)),
        _server=SimpleNamespace(broadcast=Mock(), client_count=1),
    )
    monkeypatch.setattr(config, "RADIAL_RING_LIMIT", 4)
    monkeypatch.setattr(radial_module.GLib, "timeout_add", lambda *_a: 1)
    monkeypatch.setattr(radial_module.GLib, "source_remove", lambda *_a: True)
    launcher = radial_module.QtRadialLauncher(host)
    assert launcher.show({"width": 1920, "height": 1080})
    assert launcher.snapshot()["layout"]["ring_count"] == 3
    launcher.shutdown()
