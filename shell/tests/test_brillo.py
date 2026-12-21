"""Indicador de brillo: aviso del kernel simulado y la misma ventana que el volumen."""
import os
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

from shell.controllers import volume_osd
from shell.eventbus import EventBus
from shell.models import AudioSnapshot, SystemVolumeState
from shell.servicios.pantalla import brillo
from shell.servicios.pantalla.brillo import VigilanteBrillo


@pytest.fixture
def luz(tmp_path, monkeypatch):
    folder = tmp_path / "intel_backlight"
    folder.mkdir()
    for name, value in (("max_brightness", "19200"), ("brightness", "9600"), ("actual_brightness", "9600")):
        (folder / name).write_text(value + "\n")
    watches = {}

    def add(_fd, _priority, condition, callback):
        assert condition == brillo.GLib.IOCondition.PRI | brillo.GLib.IOCondition.ERR
        watches[len(watches) + 1] = callback
        return len(watches)
    monkeypatch.setattr(brillo.GLib, "io_add_watch", add)
    monkeypatch.setattr(brillo.GLib, "source_remove", watches.pop)
    return tmp_path, folder, watches


def test_only_real_changes_are_told(luz):
    root, folder, watches = luz
    told = mock.Mock()
    watcher = VigilanteBrillo(told, carpeta=root)
    watcher.start()
    watcher.start()
    assert len(watches) == 1
    notify = lambda: watches[1](0, None)
    assert notify() is True  # despertar sin cambio, como al volver de suspender
    told.assert_not_called()
    for value, percent in ((10560, 55), (19200, 100), (0, 0)):
        (folder / "brightness").write_text(str(value))
        assert notify() is True
        assert told.call_args.args == (percent,)
    watcher.close()
    assert not watches


def test_no_backlight_and_broken_backlight(luz, tmp_path):
    root, folder, watches = luz
    VigilanteBrillo(mock.Mock(), carpeta=tmp_path / "nada").start()
    (folder / "max_brightness").write_text("0")
    VigilanteBrillo(mock.Mock(), carpeta=root).start()
    assert not watches


def test_a_screen_that_disappears_stops_being_watched(luz):
    root, folder, watches = luz
    watcher = VigilanteBrillo(mock.Mock(), carpeta=root)
    watcher.start()
    (folder / "brightness").unlink()
    assert watches[1](0, None) is False
    watches.clear()  # GLib quita la fuente al recibir False
    watcher.close()


def test_one_osd_for_the_last_change(monkeypatch):
    monkeypatch.setattr(volume_osd, "GLib", mock.Mock(timeout_add=mock.Mock(return_value=5)))
    volume = lambda percent: AudioSnapshot(workspaces_audio=(), system_volume=SystemVolumeState("s", "Parlantes", percent / 100, False))
    audio, shell = mock.Mock(snapshot=volume(40)), mock.Mock()
    osd = volume_osd.VolumeOsdController(EventBus(), audio, shell)
    osd.start()
    last = lambda: shell.qt_center.publish_volume_osd.call_args.args[0]
    osd.show_brightness(55)
    assert last() == {"visible": True, "kind": "brightness", "percent": 55, "muted": False, "device": "Brillo"}
    osd._hide_idle()
    assert not last()["visible"] and last()["kind"] == "brightness"  # se desvanece siendo brillo
    osd.show_brightness(60)
    osd._handle_audio_changed(volume(45))
    assert "kind" not in last() and last()["percent"] == 45
    osd.close()
    count = shell.qt_center.publish_volume_osd.call_count
    osd.show_brightness(70)
    assert shell.qt_center.publish_volume_osd.call_count == count


def test_window_swaps_the_speaker_for_a_sun():
    from PyQt6.QtCore import QObject, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.bridge.protocol import Message
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.tests.qt_support import gui_application

    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    assert configure_layer_shell(engine)
    root = Path(__file__).parents[1] / "qt/qml"
    engine.addImportPath(str(root))
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.load(QUrl.fromLocalFile(str(root / "VolumeOsdWindow.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    shots = os.environ.get("JUGOO_OSD_SHOTS")
    try:
        sun = window.findChild(QObject, "brightness-sun")
        for name, payload in (("volumen", {"device": "Parlantes", "percent": 55}),
                              ("brillo", {"kind": "brightness", "device": "Brillo", "percent": 55})):
            api._handle_push(Message(op="volume.osd", payload={"visible": True, "muted": False, "animations": False} | payload))
            QTest.qWait(300 if shots else 30)
            assert sun.property("visible") is (name == "brillo")
            assert window.findChild(QObject, "volume-device").property("text") == payload["device"]
            assert window.findChild(QObject, "volume-percent").property("text") == "55%"
            if shots:
                window.grabWindow().save(f"{shots}/{name}.png")
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
