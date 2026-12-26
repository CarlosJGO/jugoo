"""Selectable notification/login sounds: file choice, bridge, and the Settings page."""
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell import config
from shell.qt.bridge.protocol import BridgeError, Message, encode_message
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.icons_provider import ThemeIconProvider
from shell.servicios.audio import sonidos
from shell.servicios.notificaciones import notification_sound
from shell.servicios.sesion import sonido_inicio
from shell.settings.schema import settings_by_key
from shell.tests.qt_support import gui_application

QML = Path(__file__).parents[1] / "qt/qml"
KEYS = (sonidos.NOTIFICATION_SOUND_KEY, sonidos.STARTUP_SOUND_KEY)


def test_settings_live_in_the_sound_page():
    for key, section in zip(KEYS, ("Sonido de notificaciones", "Sonido de inicio")):
        definition = settings_by_key()[key]
        assert (definition.category.value, definition.section, definition.default) == ("multimedia", section, "")


@pytest.mark.parametrize("key", KEYS)
def test_chosen_file_wins_and_missing_one_falls_back(key, tmp_path):
    own = sonidos.sound_file(key)
    assert own.is_file()
    chosen = tmp_path / "mío.mp3"
    assert sonidos.sound_file(key, str(chosen)) == own
    chosen.write_bytes(b"x")
    assert sonidos.sound_file(key, str(chosen)) == chosen


def test_notification_widget_follows_the_setting(monkeypatch, tmp_path):
    from shell.controllers.notifications import NotificationsController

    chosen = tmp_path / "ding.ogg"
    chosen.write_bytes(b"x")
    monkeypatch.setattr(config, "NOTIFICATIONS_SOUND_CUSTOM_PATH", str(chosen))
    assert NotificationsController._sound_path.fget(SimpleNamespace()) == chosen


def test_long_files_are_cut_instead_of_restarted(monkeypatch, tmp_path):
    song = tmp_path / "song.mp3"
    song.write_bytes(b"x")
    calls = []

    def run(command, **kwargs):
        calls.append(command[0])
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(sonidos.shutil, "which", lambda name: name)
    sonido_inicio._play(song, delay=0)
    assert calls == ["pw-play"]

    class Inline:
        def __init__(self, *, target, **_):
            self.start = target

    monkeypatch.setattr(notification_sound.threading, "Thread", Inline)
    monkeypatch.setattr(notification_sound, "_SOUND_GATE", notification_sound.NotificationSoundGate())
    notification_sound.play_notification_sound(song, enabled=True)
    assert calls == ["pw-play", "pw-play"]


def test_host_saves_the_pick_and_keeps_it_on_cancel(monkeypatch, tmp_path):
    from shell.qt.host.controller import QtCenterHost

    saved = {}
    host = QtCenterHost.__new__(QtCenterHost)
    host._settings = SimpleNamespace(set=lambda k, v: saved.update({k: v}) or True, get=saved.get)
    monkeypatch.setattr("shell.ui.image_files.choose_audio_path", lambda *a, **k: None)
    assert host._pick_sound(KEYS[0], "") == {"ok": False, "cancelled": True} and not saved
    monkeypatch.setattr("shell.ui.image_files.choose_audio_path", lambda *a, **k: tmp_path / "a.ogg")
    assert host._pick_sound(KEYS[0], "")["ok"] and saved == {KEYS[0]: str(tmp_path / "a.ogg")}
    assert not host._native_dialog_open


@pytest.mark.parametrize("op", ["settings.pick_sound", "settings.preview_sound"])
def test_bridge_only_accepts_sound_settings(op):
    encode_message(Message(op=op, payload={"key": KEYS[0]}))
    with pytest.raises(BridgeError):
        encode_message(Message(op=op, payload={"key": "general.avatar_path"}))


def _items(item):
    yield item
    for child in item.childItems():
        yield from _items(child)


def test_multimedia_page_shows_both_editors_and_their_buttons_work():
    from shell.qt.bridge.serialize import serialize_settings_catalog
    from shell.settings.schema import build_settings_catalog

    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 700; visible: true
    SettingsView { objectName: "view"; anchors.fill: parent; categoryId: "multimedia" }
}''', QUrl.fromLocalFile(str(QML / "SoundProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    requests = []
    api._connected = True
    api._safe_request = lambda op, data: requests.append((op, data)) or {}
    catalog = build_settings_catalog()
    values = {item.key: item.default for item in catalog} | {KEYS[1]: "/música/inicio.mp3"}
    view = window.findChild(QObject, "view")
    try:
        api._settings_json = json.dumps(serialize_settings_catalog(catalog, values))
        api.settingsJsonChanged.emit()
        view.setProperty("categoryId", "multimedia")
        QTest.qWait(50)
        items = {i.objectName(): i for i in _items(window.contentItem()) if i.objectName()}
        assert items[KEYS[0] + "-name"].property("text") == "Sonido de Jugoo"
        assert items[KEYS[1] + "-name"].property("text") == "inicio.mp3"
        assert not items[KEYS[0] + "-reset"].property("visible")
        for suffix in ("-pick", "-preview", "-reset"):
            items[KEYS[1] + suffix].clicked.emit()
        assert [op for op, _ in requests] == ["settings.pick_sound", "settings.preview_sound", "settings.set"]
        assert requests[2][1] == {"key": KEYS[1], "value": ""}
        shot = os.environ.get("JUGOO_SOUND_SHOT")
        if shot:
            window.grabWindow().save(shot)
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
