"""Silenciar o bloquear vale para la app entera, se guarda y se quita desde Configuración."""
import json
import os
import time
from pathlib import Path
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import gi
import pytest

gi.require_version("Gtk", "3.0")
from gi.repository import GLib

from shell.eventbus import EventBus
from shell.models import ApplicationsSnapshot, DesktopApplication
from shell.qt.bridge.serialize import serialize_app_rules, serialize_notifications_snapshot
from shell.servicios.notificaciones.notifications import NOTIFICATION_RECEIVED, NotificationService

QML = Path(__file__).parents[2] / "shell/qt/qml"


@pytest.fixture
def open_service(tmp_path):
    services = []

    def build():
        service = NotificationService(
            EventBus(), history_path=tmp_path / "notifications.json", icon_cache_dir=tmp_path / "icons"
        )
        service._load_persisted_state()
        services.append(service)
        return service

    yield build
    for service in services:
        service.close()


def notify(service, app, title, *, icon="", hints=None):
    """What an app sends over D-Bus; returns the stored notification, or None."""
    received = []
    service._event_bus.subscribe(NOTIFICATION_RECEIVED, received.append)
    hints = {key: GLib.Variant("s", value) for key, value in (hints or {}).items()}
    service._method_notify(
        GLib.Variant("(susssasa{sv}i)", (app, 0, icon, title, "", [], hints, 0)), Mock()
    )
    service._event_bus.unsubscribe(NOTIFICATION_RECEIVED, received.append)
    return received[0] if received else None


def panel_key(service, snapshot):
    """The key the panel buttons send for the group of this notification."""
    groups = serialize_notifications_snapshot(service.history_snapshots, default_mode="summary")["groups"]
    return next(group["app_key"] for group in groups if snapshot.id in group["ids"])


def test_muting_one_song_mutes_the_player_for_good(open_service, tmp_path):
    service = open_service()
    covers = [tmp_path / f"cover{n}.png" for n in range(3)]
    for cover in covers:
        cover.touch()
    first = notify(service, "Strawberry", "Canción A", icon=str(covers[0]))
    service.toggle_app_sound_muted(panel_key(service, first))
    second = notify(service, "Strawberry", "Canción B", icon=str(covers[1]))
    other = notify(service, "Firefox", "Descarga")
    assert not service.should_play_sound(second) and service.should_play_sound(other)
    service.close()

    again = open_service()
    assert again.sound_muted_apps == ("strawberry",)
    assert not again.should_play_sound(notify(again, "Strawberry", "Canción C", icon=str(covers[2])))


def test_blocking_from_the_panel_stops_the_app_for_good(open_service):
    service = open_service()
    service.toggle_app_blocked(panel_key(service, notify(service, "Strawberry", "Canción A")))
    assert notify(service, "Strawberry", "Canción B") is None
    assert not service.history_snapshots
    service.close()
    again = open_service()
    assert notify(again, "Strawberry", "Canción C") is None
    again.toggle_app_blocked("strawberry")
    assert notify(again, "Strawberry", "Canción D")


def test_the_rule_is_on_disk_without_a_clean_exit(open_service, tmp_path):
    service = open_service()
    service.set_app_sound_muted("strawberry", muted=True)
    service.set_app_blocked("discord", blocked=True)
    deadline = time.monotonic() + 5
    while service._persist_busy and time.monotonic() < deadline:
        time.sleep(0.01)
    saved = json.loads((tmp_path / "notifications.json").read_text(encoding="utf-8"))
    assert saved["sound_muted_apps"] == ["strawberry"] and saved["blocked_apps"] == ["discord"]


@pytest.mark.parametrize("sender", [
    {"icon": "discord"}, {"hints": {"desktop-entry": "org.demo.App"}}, {},
])
def test_apps_that_send_no_name_can_be_blocked_too(open_service, sender):
    service = open_service()
    key = panel_key(service, notify(service, "", "Uno", **sender))
    service.toggle_app_blocked(key)
    assert notify(service, "", "Dos", **sender) is None
    assert notify(service, "", "De otra app", icon="otra") is not None
    assert notify(service, "Firefox", "Tres") is not None


def test_a_picture_is_never_taken_for_the_app(open_service, tmp_path):
    service = open_service()
    for name in ("a.png", "b.png"):
        (tmp_path / name).touch()
    first = notify(service, "", "Uno", icon=str(tmp_path / "a.png"))
    second = notify(service, "", "Dos", icon=str(tmp_path / "b.png"))
    assert panel_key(service, first) == panel_key(service, second)


def rules_of(service):
    apps = ApplicationsSnapshot(applications=(
        DesktopApplication(id="org.strawberrymusicplayer.strawberry", name="Strawberry", icon="strawberry"),))
    return serialize_app_rules(service.snapshots, apps, muted=service.sound_muted_apps, blocked=service.blocked_apps)


def test_rules_are_shown_with_a_name_and_an_icon(open_service):
    service = open_service()
    notify(service, "Google Chrome", "Hola")
    service.set_app_sound_muted("strawberry", muted=True)
    service.set_app_sound_muted("google chrome", muted=True)
    service.set_app_blocked("unknown", blocked=True)
    service.set_app_blocked("ya-no-esta", blocked=True)
    rules = rules_of(service)
    assert [(row["key"], row["name"]) for row in rules["muted"]] == [
        ("google chrome", "Google Chrome"), ("strawberry", "Strawberry")]
    assert rules["muted"][1]["icon"] == "strawberry" and rules["muted"][0]["icon"]
    assert [row["name"] for row in rules["blocked"]] == ["Apps sin nombre", "Ya-no-esta"]


def test_the_host_tells_settings_when_a_rule_changes(monkeypatch, open_service):
    from shell.qt.bridge.protocol import Message, encode_message
    from shell.qt.host.controller import QtCenterHost
    from shell.settings.manager import SettingsManager

    service = open_service()
    bus = service._event_bus
    manager = SettingsManager(bus, path=service._history_path.with_name("settings.json"))
    host = QtCenterHost(bus, Mock(snapshot=ApplicationsSnapshot()), manager, notifications=service)
    host._server = Mock(client_count=1)
    host._handle(Message(op="notifications.toggle_app_mute", payload={"app_key": "strawberry"}))
    pushed = [call.args[0] for call in host._server.broadcast.call_args_list]
    rules = [item.payload for item in pushed if item.op == "notifications.app_rules"]
    assert [row["key"] for row in rules[-1]["muted"]] == ["strawberry"]
    encode_message(Message(op="notifications.app_rules", payload=rules[-1]))
    assert host._handle(Message(op="notifications.app_rules", payload={})) == rules[-1]
    manager.close()


def test_settings_lists_the_rules_and_removes_them(open_service):
    from PyQt6.QtCore import QObject, QPointF, Qt, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.bridge.serialize import serialize_settings_catalog
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.settings.schema import build_settings_catalog
    from shell.tests.qt_support import gui_application

    service = open_service()
    service.set_app_sound_muted("strawberry", muted=True)
    service.set_app_blocked("discord", blocked=True)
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
Window { width: 640; height: 560; visible: true; color: "#0a0d18"
    SettingsView { objectName: "view"; anchors.fill: parent; anchors.margins: 12 }
}''', QUrl.fromLocalFile(str(QML / "AppRulesProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True

    def host(op, data):
        if op == "notifications.app_rules":
            return rules_of(service)
        if op == "notifications.toggle_app_mute":
            service.toggle_app_sound_muted(data["app_key"])
        if op == "notifications.toggle_app_blocked":
            service.toggle_app_blocked(data["app_key"])
        return {}

    api._safe_request = host
    catalog = build_settings_catalog()

    def items(root):
        for child in root.childItems():
            yield child
            yield from items(child)

    def rows():
        return {i.objectName(): i for i in items(window.contentItem())
                if i.objectName().startswith(("app-rule-muted", "app-rule-blocked")) and i.isVisible()}

    def shot(name):
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            window.grabWindow().save(f"{os.environ['JUGOO_PAGES_SHOTS']}/{name}.png")

    def remove(name):
        button = next(i for i in items(rows()[name]) if i.objectName() == "app-rule-remove")
        QTest.mouseClick(window, Qt.MouseButton.LeftButton,
                         pos=button.mapToScene(QPointF(button.width() / 2, button.height() / 2)).toPoint())
        QTest.qWait(40)

    try:
        api._settings_json = json.dumps(
            serialize_settings_catalog(catalog, {item.key: item.default for item in catalog}))
        api.settingsJsonChanged.emit()
        window.findChild(QObject, "view").setProperty("categoryId", "notificaciones")
        QTest.qWait(100)
        assert set(rows()) == {"app-rule-muted-strawberry", "app-rule-blocked-discord"}
        shot("bloqueos")
        remove("app-rule-muted-strawberry")
        assert service.sound_muted_apps == () and set(rows()) == {"app-rule-blocked-discord"}
        remove("app-rule-blocked-discord")
        assert service.blocked_apps == () and not rows()
        shot("bloqueos-vacio")
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
