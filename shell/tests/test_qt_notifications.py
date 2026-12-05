"""Regressions for Qt notifications: hover, outside clicks and toast lifecycle."""
import json
import os
from dataclasses import replace
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import QObject, QPoint, Qt, QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.models import NotificationSnapshot
from shell.qt.bridge.protocol import BridgeError, Message, encode_message
from shell.qt.host.controller import QtCenterHost, notification_point_inside
from shell.qt.runtime.api import CenterApi
from shell.widgets.notificaciones.notification_toast_manager import NotificationToastManager
from shell.qt.host.toasts import QtToast, QtWhisper


@pytest.fixture(scope="module")
def qt_app():
    from shell.tests.qt_support import gui_application
    app = gui_application()
    yield app


def note(ident=1):
    return NotificationSnapshot(id=ident, app_name="Chat", summary="Hola", body="mensaje",
                                app_icon="", actions=(), urgency=1, timestamp=1,
                                expire_timeout_ms=0, read=False)


def test_outside_region_includes_bell_history_and_only_open_deck():
    anchor = dict(x=900, y=0, width=30, height=30, popup_x=600, popup_y=40,
                  popup_width=360, popup_height=540)
    for point in [(910, 10), (620, 50), (959, 579)]:
        assert notification_point_inside(point, anchor, False)
    assert not notification_point_inside((300, 60), anchor, False)
    assert notification_point_inside((300, 60), anchor, True)
    assert not notification_point_inside((980, 80), anchor, True)
    assert not notification_point_inside((10, 10), {}, True)


def test_history_shrink_repairs_position_immediately_and_keeps_anchor():
    host = QtCenterHost.__new__(QtCenterHost)
    host._current_view = "notifications"
    host._notifications_anchor = dict(popup_x=1400, popup_y=65, popup_height=502)
    host._open_group_ids = (1, 2)
    host._place_notifications_popup_window = Mock()
    host._place_notification_deck_window = Mock()
    for height in (433, 110):
        host._handle(Message(op="notifications.resize", payload={"height": height}))
        assert host._notifications_anchor == dict(popup_x=1400, popup_y=65, popup_height=height)
        host._place_notifications_popup_window.assert_called_with(preserve_entry=False)
        host._place_notification_deck_window.assert_called_with(preserve_entry=False)
    host._handle(Message(op="notifications.resize", payload={"height": 110}))
    assert host._place_notifications_popup_window.call_count == 2


def test_group_push_is_idempotent_and_zone_hover_is_aggregated(qt_app):
    api = CenterApi()
    requests = []
    api._safe_request = lambda op, data: requests.append((op, data))
    changed = []
    api.notificationsGroupJsonChanged.connect(lambda: changed.append(True))
    data = dict(open=True, ids=[1, 2], items=[], title="Chat")
    api._apply_notifications_group_payload(data)
    api._apply_notifications_group_payload(data)
    assert len(changed) == 1
    api.notificationsZoneHover("history", True)
    api.notificationsZoneHover("deck", True)
    api.notificationsZoneHover("history", False)
    api.notificationsZoneHover("deck", False)
    assert [d["inside"] for op, d in requests] == [True, False]


def test_hide_request_resumes_service_and_clears_group():
    host = QtCenterHost.__new__(QtCenterHost)
    host._show_generation = 1
    host._close_effects = SimpleNamespace(pending=False, start=lambda *_: False)
    host._current_view = "notifications"
    host._visible = True
    host._open_group_ids = (1, 2)
    host._notifications_anchor = {"x": 1}
    host._notifications = Mock()
    host._server = SimpleNamespace(client_count=1, broadcast=Mock())
    host._handle(Message(op="hide", payload={}))
    assert not host._visible
    assert host._open_group_ids == ()
    host._notifications.resume_expirations.assert_called_once()


def test_toast_fifo_actions_hover_and_timeout():
    service = Mock()
    service.resolve_display_timeout_ms.return_value = 5000
    shell = SimpleNamespace(qt_center=SimpleNamespace(publish_toasts=Mock()))
    opened, read = [], []
    manager = NotificationToastManager(shell, service, None,
        on_invoke_action=lambda *_: None, on_mark_read=read.append,
        on_open_app=opened.append, max_visible=1)
    for ident in [1, 2, 3]:
        manager.enqueue(note(ident))
    assert manager.visible_notification_ids == (1,)
    assert manager.pending_notification_ids == (2, 3)
    toast = manager._toasts[1]
    assert isinstance(toast, QtToast)
    manager.handle_event(dict(id=1, kind="hover", inside=True))
    assert toast._timer == 0
    manager.handle_event(dict(id=1, kind="hover", inside=False))
    assert toast._timer != 0
    manager.handle_event(dict(id=1, kind="activate"))
    assert opened[0].id == 1
    assert manager.visible_notification_ids == (2,)
    manager._toasts[2]._cancel_timer()
    manager._toasts[2]._expire()
    service.expire.assert_called_with(2)
    assert manager.visible_notification_ids == (3,)
    manager.clear_presentations()
    assert not manager.payload()["items"]
    assert manager.pending_count == manager.visible_count == 0
    manager.set_fullscreen(True)
    manager.enqueue(note(4))
    assert isinstance(manager._toasts[4], QtWhisper)
    assert manager.payload()["whisper"]
    manager.destroy()


def test_toast_protocol_validates_events():
    encode_message(Message(op="notifications.toast_event", payload=dict(id=1, kind="hover", inside=True)))
    with pytest.raises(BridgeError):
        encode_message(Message(op="notifications.toast_event", payload=dict(id=1, kind="timeout")))


def test_whisper_reading_time_starts_after_qml_presentation_and_pauses_on_hover(monkeypatch):
    scheduled = []
    monkeypatch.setattr("shell.qt.host.toasts.GLib.timeout_add", lambda ms, cb: scheduled.append(ms) or 0)
    service = Mock()
    service.resolve_display_timeout_ms.return_value = 100
    toast = QtWhisper(service, on_invoke_action=Mock(), on_dismiss=Mock())
    toast.show_notification(note(1))
    assert toast.timeout_ms() == 3200
    assert scheduled == []  # no time lost waiting for Qt to map the chip
    toast.event("presented")
    assert scheduled == [3200]
    toast.event("hover", inside=True)
    assert scheduled == [3200]
    toast.event("hover", inside=False)
    assert scheduled == [3200, 3200]
    toast.show_notification(replace(note(1), urgency=2))
    assert scheduled[-1] == 5500
    toast.destroy()


def test_fullscreen_changes_preserve_visible_and_pending_fifo():
    service = Mock()
    service.resolve_display_timeout_ms.return_value = 5000
    manager = NotificationToastManager(SimpleNamespace(qt_center=SimpleNamespace(publish_toasts=Mock())),
        service, None, on_invoke_action=Mock(), on_mark_read=Mock(), max_visible=3)
    try:
        for ident in range(1, 6):
            manager.enqueue(note(ident))
        manager.set_fullscreen(True)
        assert manager.visible_notification_ids == (1,)
        assert manager.pending_notification_ids == (2, 3, 4, 5)
        assert isinstance(manager._toasts[1], QtWhisper)
        manager.set_fullscreen(False)
        assert manager.visible_notification_ids == (1, 2, 3)
        assert manager.pending_notification_ids == (4, 5)
        service.expire.assert_not_called()
    finally:
        manager.destroy()


def test_fullscreen_reading_interval_survives_switch_to_short_normal_toast():
    service = Mock()
    service.resolve_display_timeout_ms.return_value = 100
    manager = NotificationToastManager(SimpleNamespace(qt_center=SimpleNamespace(publish_toasts=Mock())),
        service, None, on_invoke_action=Mock(), on_mark_read=Mock())
    try:
        manager.set_fullscreen(True)
        manager.enqueue(note(1))
        manager.enqueue(note(2))
        manager.set_fullscreen(False)
        assert manager.visible_notification_ids == (1, 2)
        assert all(toast.timeout_ms() == 3200 for toast in manager._toasts.values())
        manager.enqueue(note(3))  # unrelated normal toasts keep the sender's policy
        assert manager._toasts[3].timeout_ms() == 100
    finally:
        manager.destroy()


def test_whisper_close_uses_qml_fade_instead_of_xdg_capture():
    closed = Mock()
    host = SimpleNamespace(publish_toasts=Mock(), animate_toast_close=Mock())
    manager = NotificationToastManager(SimpleNamespace(qt_center=host), Mock(), None,
        on_invoke_action=Mock(), on_mark_read=Mock())
    manager.set_fullscreen(True)
    manager.enqueue(note(1))
    manager._toasts[1]._dismiss = closed
    manager._toasts[1].dismiss("timeout")
    host.animate_toast_close.assert_not_called()
    closed.assert_called_once_with(note(1), "timeout")
    manager.destroy()


def test_qml_windows_load_and_deck_can_reverse_close(qt_app):
    api = CenterApi()
    requests = []
    api._safe_request = lambda op, data: requests.append((op, data)) or {"ok": True}
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    from shell.qt.runtime.layer_shell import configure_layer_shell
    assert configure_layer_shell(engine)
    root = Path(__file__).parents[1] / "qt" / "qml"
    engine.addImportPath(str(root))
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda values: warnings.extend(str(value.toString()) for value in values))
    for name in ["NotificationsWindow.qml", "NotificationDeckWindow.qml", "NotificationToastWindow.qml", "VolumeOsdWindow.qml"]:
        engine.load(QUrl.fromLocalFile(str(root / name)))
    assert len(engine.rootObjects()) == 4, warnings
    history, deck, toast, volume = engine.rootObjects()
    assert not volume.isVisible()
    assert volume.flags() & Qt.WindowType.WindowTransparentForInput
    assert volume.flags() & Qt.WindowType.WindowDoesNotAcceptFocus
    for percent, muted in [(72, False), (125, False), (50, True)]:
        api._handle_push(Message(op="volume.osd", payload=dict(visible=True, percent=percent,
            muted=muted, device="Auriculares", animations=False)))
        QTest.qWait(10)
        assert volume.isVisible()
        assert volume.findChild(QObject, "volume-percent").property("text") == f"{percent}%"
        if muted:
            assert volume.findChild(QObject, "volume-device").property("text") == "Silenciado"
            assert volume.findChild(QObject, "volume-fill").property("width") == 0
    api._handle_push(Message(op="volume.osd", payload=dict(visible=False, animations=True)))
    QTest.qWait(30)
    api._handle_push(Message(op="volume.osd", payload=dict(visible=True, percent=30, animations=True)))
    QTest.qWait(200)
    assert volume.isVisible()  # a new keypress cancels the pending unmap
    api._handle_push(Message(op="volume.osd", payload=dict(visible=False, animations=False)))
    assert not volume.isVisible()
    assert history.height() == 110
    api._view = "notifications"
    api._set_visible(True)
    from shell.qt.bridge.serialize import serialize_notifications_snapshot
    api._apply_notifications_payload(serialize_notifications_snapshot([note(1), note(2)], default_mode="app"))
    QTest.qWait(50)
    assert history.height() > 110
    assert deck.height() == history.height()
    api._apply_notifications_payload({"groups": [], "count": 0})
    QTest.qWait(50)
    assert history.height() == 110
    assert deck.height() == 110

    api._view = "notifications"
    api._set_visible(True)
    payload = dict(open=True, ids=[1, 2], items=[dict(id=1, summary="hola")], title="Chat")
    api._apply_notifications_group_payload(payload)
    QTest.qWait(30)
    assert deck.isVisible()
    assert deck.findChild(QObject, "notification-deck-slider").property("x") == 0
    api._apply_notifications_group_payload(dict(open=False))
    QTest.qWait(50)
    api._apply_notifications_group_payload(payload)
    QTest.qWait(500)
    assert deck.isVisible()
    assert deck.property("panelIn")
    api._handle_push(Message(op="notifications.toasts", payload=dict(items=[dict(id=1, summary="hola")], card_height=120, width=400)))
    QTest.qWait(30)
    live_toasts = lambda: [w for w in qt_app.topLevelWindows() if w.objectName().startswith("jugoo-qt-notification-toast-") and w.isVisible()]
    assert len(live_toasts()) == 1, (warnings, [(w.objectName(), w.isVisible(), w.title()) for w in qt_app.topLevelWindows()])
    original_toast = live_toasts()[0]
    requests.clear()
    QTest.mouseClick(original_toast, Qt.MouseButton.LeftButton, pos=QPoint(100, 45))
    assert ("notifications.toast_event", dict(id=1, kind="activate", inside=False, action="")) in requests
    api._handle_push(Message(op="notifications.toasts", payload=dict(items=[dict(id=1, summary="updated"), dict(id=2, summary="second")], card_height=120, width=400)))
    assert len(live_toasts()) == 2
    assert original_toast in live_toasts()
    api._set_visible(False)
    assert not history.isVisible()
    assert not deck.isVisible()
    api._set_visible(True)
    api._apply_notifications_group_payload(payload)
    QTest.qWait(30)
    api._handle_push(Message(op="hide", payload={"immediate": False}))
    assert history.isVisible()  # fallback fade/slide must finish before unmap
    assert deck.isVisible()
    assert deck.property("closingLocally")
    assert deck.property("titleText") == "Chat"
    QTest.qWait(500)
    assert not history.isVisible()
    assert not deck.isVisible()
    api._set_visible(True)
    api._apply_notifications_group_payload(payload)
    api._handle_push(Message(op="hide", payload={"immediate": False}))
    QTest.qWait(50)
    api._set_visible(True)
    api._apply_notifications_group_payload(payload)
    QTest.qWait(500)
    assert history.isVisible() and deck.isVisible()  # reopen cancels both timers
    api._handle_push(Message(op="hide", payload={"immediate": True}))
    assert not history.isVisible() and not deck.isVisible()
    assert len(live_toasts()) == 2  # toasts are independent of modal view visibility
    api._handle_push(Message(op="notifications.toasts", payload=dict(items=[], immediate_close_ids=[1, 2])))
    assert not live_toasts()
    whisper = dict(items=[dict(id=901, summary="Aviso", whisper_title="Alice", whisper_body="hola", slot=0)],
                   whisper=True, width=300, card_height=34, animations=False)
    requests.clear()
    api._handle_push(Message(op="notifications.toasts", payload=whisper))
    QTest.qWait(40)
    compact = live_toasts()
    assert len(compact) == 1, warnings
    assert (compact[0].width(), compact[0].height()) == (300, 34)
    presented = lambda: [data for op, data in requests if op == "notifications.toast_event" and data["kind"] == "presented"]
    assert len(presented()) == 1
    api._handle_push(Message(op="notifications.toasts", payload=whisper))
    QTest.qWait(20)
    assert len(presented()) == 1  # snapshots do not restart the reading clock
    QTest.mouseClick(compact[0], Qt.MouseButton.LeftButton, pos=QPoint(100, 17))
    assert any(op == "notifications.toast_event" and data.get("kind") == "activate" and data["id"] == 901 for op, data in requests)
    api._handle_push(Message(op="notifications.toasts", payload=dict(items=[], immediate_close_ids=[901])))
    assert not live_toasts()
    assert not warnings, warnings
    engine.deleteLater()
    QTest.qWait(10)


def test_toast_compositor_rule_accepts_pointer_without_initial_focus():
    lua = shutil.which("lua")
    if lua is None:
        pytest.skip("Lua is needed to evaluate Hyprland window rules")
    rules = Path(__file__).parents[2] / "packaging/hyprland/jugoo_windowrules.lua"
    subprocess.run([lua, "-", str(rules)], input='''
local toast
hl = {
    window_rule = function(rule)
        if rule.name == "SHELL-QT-NOTIFICATION-TOAST" then toast = rule end
    end,
    layer_rule = function() end,
}
dofile(arg[1])
assert(toast, "missing toast rule")
assert(toast.no_focus == false, "no_focus prevents pointer input")
assert(toast.no_initial_focus == true, "arrival must preserve keyboard focus")
assert(toast.no_follow_mouse == true, "hover must preserve keyboard focus")
assert(toast.focus_on_activate == false)
assert(toast.pin == true)
''', text=True, check=True, capture_output=True)


def test_group_refresh_does_not_reposition_visible_deck():
    host = QtCenterHost.__new__(QtCenterHost)
    host._notifications = SimpleNamespace(history_snapshots=[note(1), note(2)])
    host._open_group_ids = ()
    host._place_notification_deck_window = Mock()
    host._server = SimpleNamespace(client_count=1, broadcast=Mock())
    for _ in range(10):
        assert host._open_notification_group([1, 2])["open"]
    host._place_notification_deck_window.assert_called_once()
    assert not host._open_notification_group([99])["open"]


def test_outside_click_probe_cannot_close_a_reopened_popup(monkeypatch):
    from threading import Event
    from shell import window_identity

    done = Event()
    pending = []
    host = QtCenterHost.__new__(QtCenterHost)
    host._server = SimpleNamespace(client_count=1)
    host._visible = True
    host._current_view = "notifications"
    host._show_generation = 2
    host._notifications_anchor = dict(x=900, y=0, width=30, height=30,
        popup_x=600, popup_y=40, popup_width=360, popup_height=540)
    host._open_group_ids = ()
    host.hide = Mock()
    monkeypatch.setattr(window_identity, "hyprland_cursor_position", lambda: (20, 20))

    def dispatch(callback):
        pending.append(callback)
        done.set()

    host._dispatch_main = dispatch
    host.dismiss_notifications_outside()
    assert done.wait(1)
    host._show_generation += 1  # another open superseded the queued outside click
    pending.pop()()
    host.hide.assert_not_called()
    done.clear()
    host.dismiss_notifications_outside()
    assert done.wait(1)
    pending.pop()()
    host.hide.assert_called_once()


def test_expiring_toast_keeps_slot_and_pixels_until_close_effect_ready():
    from unittest.mock import Mock
    callbacks = []
    closer = SimpleNamespace(cancel=Mock())
    host = SimpleNamespace(publish_toasts=Mock(),
        animate_toast_close=lambda note_id, ready: callbacks.append(ready) or closer)
    service = Mock()
    service.resolve_display_timeout_ms.return_value = 5000
    manager = NotificationToastManager(SimpleNamespace(qt_center=host), service, None,
        on_invoke_action=lambda *_: None, on_mark_read=lambda *_: None, max_visible=1)
    manager.enqueue(note(1))
    manager.enqueue(note(2))
    manager._toasts[1].dismiss("timeout")
    assert manager.visible_notification_ids == (1,)
    assert manager.pending_notification_ids == (2,)
    assert manager.payload()["items"][0]["closing"]
    assert len(callbacks) == 1
    manager._toasts[1].dismiss("timeout")
    assert len(callbacks) == 1
    callbacks[0](True)
    assert manager.visible_notification_ids == (2,)
    assert 1 in manager.payload()["immediate_close_ids"]
    service.expire.assert_called_with(1)
    manager.destroy()


def test_replacing_toast_cancels_capture_and_restarts_its_timeout():
    closer = SimpleNamespace(cancel=Mock())
    host = SimpleNamespace(publish_toasts=Mock(), animate_toast_close=lambda *_: closer)
    service = Mock()
    service.resolve_display_timeout_ms.return_value = 5000
    manager = NotificationToastManager(SimpleNamespace(qt_center=host), service, None,
        on_invoke_action=lambda *_: None, on_mark_read=lambda *_: None)
    manager.enqueue(note(1))
    toast = manager._toasts[1]
    toast.dismiss("timeout")
    manager.enqueue(note(1))
    closer.cancel.assert_called_once()
    assert not toast._closing and toast._timer
    assert manager.visible_notification_ids == (1,)
    manager.destroy()
