"""Estadísticas en la barra: detailed / icon (fan only) / hidden."""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.icons_provider import ThemeIconProvider
from shell.settings.schema import settings_by_key
from shell.tests.qt_support import gui_application

QML = Path(__file__).parents[1] / "qt/qml"
PAYLOAD = {"cpu": 12, "temperature": 48, "memory": 40, "used": 4 * 1073741824,
           "gpu_tooltip": "GPU 51 °C", "gpu_level": "normal", "fan": False}


@pytest.mark.parametrize("mode,show_fan,visible,width", [
    ("detailed", True, True, 174), ("detailed", False, True, 144),
    ("icon", True, True, 32), ("icon", False, True, 32), ("hidden", True, False, 0)])
def test_stats_block_modes(mode, show_fan, visible, width):
    app = gui_application()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", CenterApi())
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.loadData(b'''
import QtQuick
import "bar"
Window { id: w; width: 300; height: 60; visible: true
    property var state: ({animations: false})
    property var sent: []
    function itemRect(item) { return [1, 1, Math.round(item.width), Math.round(item.height)] }
    function send(kind, target, button, rect, extra) { sent = sent.concat([kind + ":" + target]) }
    function scheduleLayout() {}
    StatsBlock { objectName: "stats"; bar: w }
}''', QUrl.fromLocalFile(str(QML / "StatsProbe.qml")))
    window = engine.rootObjects()[0]
    stats = window.findChild(QObject, "stats")
    try:
        stats.setProperty("payload", dict(PAYLOAD, display_mode=mode, show_fan=show_fan))
        QTest.qWait(20)
        assert stats.property("visible") is visible
        assert stats.property("width") == width
        assert window.findChild(QObject, "stats-fan").property("visible") is (
            mode == "icon" or (mode == "detailed" and show_fan))
        anchors = {}
        stats.report(anchors)
        if mode == "hidden":
            assert "memory" not in str(anchors.toVariant() if hasattr(anchors, "toVariant") else anchors)
        if mode == "icon":
            summary = stats.property("summary")
            assert "CPU 12%" in summary and "RAM 40%" in summary and ("GPU 51 °C" in summary) is show_fan
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def test_display_mode_setting():
    definition = settings_by_key()["estadisticas.display_mode"]
    assert definition.default == "detailed"
    assert [value for value, _ in definition.choices] == ["detailed", "icon", "hidden"]


@pytest.mark.parametrize("address,pci_class,vendor,apu,dedicated", [
    ("0000:00:02.0", "0x030000", "0x8086", False, False),  # Intel integrated
    ("0000:03:00.0", "0x030000", "0x8086", False, True),   # Intel Arc
    ("0000:01:00.0", "0x030200", "0x10de", False, True),   # laptop NVIDIA
    ("0000:03:00.0", "0x030000", "0x1002", False, True),   # Radeon card
    ("0000:05:00.0", "0x030000", "0x1002", True, False),   # Ryzen with graphics
    ("0000:01:00.0", "0x020000", "0x10de", False, False),  # not a display device
])
def test_fan_default_follows_the_dedicated_gpu(tmp_path, monkeypatch, address, pci_class, vendor, apu, dedicated):
    from shell.servicios.sistema import system
    device = tmp_path / address
    (device / "hwmon/hwmon3").mkdir(parents=True)
    (device / "class").write_text(pci_class + "\n")
    (device / "vendor").write_text(vendor + "\n")
    if apu:
        (device / "hwmon/hwmon3/in1_input").write_text("800\n")
    monkeypatch.setattr(system, "PCI_DEVICES_ROOT", tmp_path)
    system.has_dedicated_gpu.cache_clear()
    try:
        assert system.has_dedicated_gpu() is dedicated
        assert settings_by_key()["estadisticas.gpu_fan_visible"].default is dedicated
    finally:
        system.has_dedicated_gpu.cache_clear()
