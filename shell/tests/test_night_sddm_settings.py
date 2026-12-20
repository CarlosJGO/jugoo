"""Night mode status/backend and the SDDM Apply/Restore buttons in Settings."""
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

from shell.qt.bridge.protocol import Message
from shell.qt.bridge.serialize import serialize_settings_catalog
from shell.qt.host import sddm as host_sddm
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.icons_provider import ThemeIconProvider
from shell.servicios.sddm.effective import active_display_manager
from shell.servicios.sddm.service import SddmApplyResult
from shell.settings import night_mode
from shell.settings.schema import build_settings_catalog
from shell.tests.qt_support import gui_application

QML = Path(__file__).parents[1] / "qt/qml"
ON = dict(enabled=True, temperature=3000, auto_schedule=False, start_hour=21, end_hour=7)


def test_night_mode_explains_a_missing_tool_and_finds_it_once_installed(monkeypatch):
    installed = []
    monkeypatch.setattr(night_mode, "detect_backend", lambda: installed[0] if installed else None)
    monkeypatch.setattr(night_mode, "_run", lambda command, check: subprocess.CompletedProcess(command, 3, "", ""))
    started = []
    monkeypatch.setattr(night_mode.subprocess, "Popen",
                        lambda command, **_: started.append(command) or SimpleNamespace(poll=lambda: None))
    service = night_mode.NightModeService()
    assert not service.configure(**ON).active_now
    ok, text = service.status_text()
    assert not ok and "hyprsunset" in text
    installed.append("hyprsunset")
    assert service.configure(**ON).active_now
    assert started == [["hyprsunset", "-t", "3000"]]
    assert service.status_text() == (True, "Activo: 3000 K.")


def test_night_mode_waiting_for_its_schedule_says_so(monkeypatch):
    monkeypatch.setattr(night_mode, "detect_backend", lambda: "hyprsunset")
    monkeypatch.setattr(night_mode, "_run", lambda command, check: subprocess.CompletedProcess(command, 0, "", ""))
    service = night_mode.NightModeService()
    monkeypatch.setattr(service, "_should_be_active", lambda: False)
    service.configure(**ON | {"auto_schedule": True})
    assert service.status_text()[1].startswith("En espera") and "21:00 a 07:00" in service.status_text()[1]


def test_display_manager_comes_from_the_enabled_unit(tmp_path):
    link = tmp_path / "display-manager.service"
    assert active_display_manager(link) == ""
    link.symlink_to("/usr/lib/systemd/system/plasmalogin.service")
    assert active_display_manager(link) == "plasmalogin"


def _actions(result):
    values = {"sddm.enabled": True}
    pushes, calls, pending = [], [], []
    service = SimpleNamespace(
        status=lambda _s: SimpleNamespace(managed=True, message="estado"),
        settings_snapshot=lambda get: {"sddm.enabled": get("sddm.enabled")},
        apply_async=lambda snapshot, done: calls.append("apply") or pending.append(lambda: done(result)),
        restore_async=lambda done: calls.append("restore") or pending.append(lambda: done(result)),
    )
    host = SimpleNamespace(_dispatch_main=lambda work: work(), _native_dialog_open=False,
                           _server=SimpleNamespace(broadcast=pushes.append))
    settings = SimpleNamespace(get=values.get, set=lambda k, v: values.update({k: v}))
    return host_sddm.QtSddmActions(host, settings, service=service), host, values, pushes, calls, pending


@pytest.mark.parametrize("ok", [True, False])
def test_sddm_apply_reports_the_result_and_holds_the_menu_open(monkeypatch, ok):
    monkeypatch.setattr(host_sddm, "active_display_manager", lambda: "sddm")
    actions, host, _values, pushes, calls, pending = _actions(SddmApplyResult(ok=ok, message="detalle"))
    assert actions.run("apply")["busy"] and host._native_dialog_open
    actions.run("apply")
    assert calls == ["apply"]  # second click while running
    pending.pop()()
    state = pushes[-1].payload
    assert (state["ok"], state["busy"], host._native_dialog_open) == (ok, False, False)
    assert ok or state["message"] == "detalle"


def test_sddm_restore_switches_management_off(monkeypatch):
    monkeypatch.setattr(host_sddm, "active_display_manager", lambda: "sddm")
    actions, _host, values, _pushes, calls, pending = _actions(SddmApplyResult(ok=True, message=""))
    actions.run("restore")
    pending.pop()()
    assert calls == ["restore"] and values["sddm.enabled"] is False


def test_sddm_is_not_applied_under_another_login_manager(monkeypatch):
    monkeypatch.setattr(host_sddm, "active_display_manager", lambda: "plasmalogin")
    actions, _host, _values, _pushes, calls, _pending = _actions(None)
    state = actions.run("apply")
    assert not calls and not state["available"] and "Plasma Login Manager" in state["message"]


def _items(item):
    yield item
    for child in item.childItems():
        yield from _items(child)


def test_pages_show_status_slider_and_buttons():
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
Window { width: 640; height: 1500; visible: true; color: "#14142a"
    SettingsView { objectName: "view"; anchors.fill: parent }
}''', QUrl.fromLocalFile(str(QML / "NightProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    sddm = {"available": True, "managed": False, "busy": False, "ok": True, "message": "listo"}
    requests = []

    def fake(op, data):
        requests.append((op, data))
        return {"night_mode.status": {"ok": False, "message": "falta"}, "sddm.action": sddm}.get(op, {})

    api._connected = True
    api._safe_request = fake
    catalog = build_settings_catalog()
    values = {i.key: i.default for i in catalog} | {"sddm.enabled": True, "modo_noche.temperature": 3000}
    api._settings_json = json.dumps(serialize_settings_catalog(catalog, values))
    view = window.findChild(QObject, "view")
    shots = os.environ.get("JUGOO_PAGES_SHOTS")

    def page(name):
        view.setProperty("categoryId", name)
        api.settingsJsonChanged.emit()
        QTest.qWait(40)
        if shots:
            window.grabWindow().save(f"{shots}/nuevo-{name}.png")
        return {i.objectName(): i for i in _items(window.contentItem()) if i.objectName()}

    try:
        items = page("pantalla")
        assert items["night-mode-status"].property("text") == "falta"
        slider = items["modo_noche.temperature-slider"]
        assert [slider.property(p) for p in ("from", "to", "value")] == [2500, 6500, 3000]
        assert items["modo_noche.temperature-value"].property("text") == "3000 K"
        slider.setProperty("value", 4000)
        slider.metaObject().invokeMethod(slider, "save")
        assert requests[-1] == ("settings.set", {"key": "modo_noche.temperature", "value": 4000})

        items = page("bloqueo")
        assert items["sddm.form_opacity-value"].property("text") == "0.55"  # decimals survive
        assert items["sddm-apply"].isEnabled() and not items["sddm-restore"].isEnabled()
        items["sddm-apply"].clicked.emit()
        assert requests[-1] == ("sddm.action", {"kind": "apply"})
        api._handle_push(Message(op="sddm.changed", payload=sddm | {"available": False, "message": "otro"}))
        assert items["sddm-status"].property("text") == "otro" and not items["sddm-apply"].isEnabled()
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
