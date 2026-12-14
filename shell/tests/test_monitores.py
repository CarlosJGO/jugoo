"""Monitores: resolución/escala por monitor, Lua generado, bridge y editor QML."""
import os
from pathlib import Path

import pytest

from shell.qt.bridge.protocol import BridgeError, validate_message
from shell.servicios.pantalla.monitores import (
    MonitorRuleError,
    load_rules,
    monitors_snapshot,
    normalize_mode,
    set_monitor_rule,
    sorted_modes,
)

FAKE_MONITORS = [
    {
        "name": "DP-1",
        "description": "Dell U2720Q",
        "width": 1920,
        "height": 1080,
        "refreshRate": 60.0,
        "scale": 1.0,
        "disabled": False,
        "availableModes": ["1920x1080@60.00Hz", "3840x2160@60.00Hz", "3840x2160@30.00Hz", "1920x1080@60.00Hz"],
    }
]


@pytest.fixture
def store(tmp_path):
    return {"path": tmp_path / "monitores.json", "lua_path": tmp_path / "hypr/config/jugoo_monitores.lua"}


def test_normalize_mode():
    assert normalize_mode("1920x1080@143.98Hz") == "1920x1080@143.98"
    assert normalize_mode("2560x1440") == "2560x1440"
    assert normalize_mode("highrr") == "highrr"
    with pytest.raises(MonitorRuleError):
        normalize_mode('1920x1080"); os.execute("x')


def test_sorted_modes_highest_first_and_unique():
    assert sorted_modes(FAKE_MONITORS[0]["availableModes"]) == [
        "3840x2160@60.00",
        "3840x2160@30.00",
        "1920x1080@60.00",
    ]


def test_set_rule_writes_lua_and_auto_removes_it(store):
    set_monitor_rule("DP-1", "2560x1440@144", "1.25", reload=False, **store)
    lua = store["lua_path"].read_text()
    assert 'output   = "DP-1"' in lua
    assert 'mode     = "2560x1440@144"' in lua
    assert 'scale    = "1.25"' in lua
    assert load_rules(store["path"]) == {"DP-1": {"mode": "2560x1440@144", "scale": "1.25"}}

    set_monitor_rule("DP-1", "auto", "auto", reload=False, **store)
    assert load_rules(store["path"]) == {}
    assert "hl.monitor" not in store["lua_path"].read_text()


def test_auto_mode_with_custom_scale_keeps_highres(store):
    set_monitor_rule("eDP-1", "auto", "1.5", reload=False, **store)
    lua = store["lua_path"].read_text()
    assert 'mode     = "highres"' in lua
    assert 'scale    = "1.5"' in lua


def test_rejects_bad_name_and_scale(store):
    with pytest.raises(MonitorRuleError):
        set_monitor_rule('DP-1"', "auto", "1", reload=False, **store)
    with pytest.raises(MonitorRuleError):
        set_monitor_rule("DP-1", "auto", "9", reload=False, **store)


def test_snapshot_merges_live_modes_and_saved_rule(store):
    set_monitor_rule("DP-1", "highrr", "auto", reload=False, **store)
    snap = monitors_snapshot(path=store["path"], query=lambda: FAKE_MONITORS)
    mon = snap["monitors"][0]
    assert mon["highest"] == "3840x2160@60.00"
    assert mon["current"] == "1920x1080@60.00"
    assert mon["mode"] == "highrr"
    assert snap["scales"][0] == "auto"


def test_bridge_validation():
    validate_message({"op": "monitors.snapshot", "payload": {}})
    validate_message({"op": "monitors.set", "payload": {"name": "DP-1", "mode": "auto", "scale": "auto"}})
    with pytest.raises(BridgeError):
        validate_message({"op": "monitors.set", "payload": {"name": "", "mode": "auto"}})
    with pytest.raises(BridgeError):
        validate_message({"op": "monitors.set", "payload": {"name": "DP-1", "mode": 3}})


def test_acomodador_block_loads_generated_monitors():
    import importlib.util

    spec = importlib.util.spec_from_file_location("acomodador", Path(__file__).parents[2] / "acomodador.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert 'pcall(require, "config.jugoo_monitores")' in module.JUGOO_REQUIRE_BLOCK


def test_qml_editor_lists_modes_and_applies(tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QObject, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest

    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.tests.qt_support import gui_application

    qml = Path(__file__).parents[1] / "qt/qml"
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(qml))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    requests = []
    rules = {"DP-1": {"mode": "auto", "scale": "auto"}}

    def fake(op, data):
        requests.append((op, data))
        if op == "monitors.snapshot":
            snap = monitors_snapshot(path=tmp_path / "none.json", query=lambda: FAKE_MONITORS)
            snap["monitors"][0].update(rules["DP-1"])
            return snap
        if op == "monitors.set":
            rules["DP-1"] = {"mode": data["mode"], "scale": data["scale"]}
            return {"ok": True}
        return {}

    registered._safe_request = fake
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 500; visible: true
    MonitorsEditor { objectName: "editor"; width: 620 }
}''', QUrl.fromLocalFile(str(qml / "MonitorsProbe.qml")))
    assert engine.rootObjects(), warnings
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._safe_request = fake
    editor = window.findChild(QObject, "editor")
    try:
        editor.reload()
        QTest.qWait(30)
        combo = _find_item(window.contentItem(), "mode-DP-1")
        assert combo is not None, warnings
        labels = combo.property("model").toVariant() if hasattr(combo.property("model"), "toVariant") else combo.property("model")
        assert labels[0].startswith("Automático")
        assert any("3840 × 2160 · 60 Hz" in str(label) for label in labels)

        # Index 2 = first real mode (after Automático and Mayor frecuencia): the 4K one.
        combo.activated.emit(2)
        QTest.qWait(30)
        assert ("monitors.set", {"name": "DP-1", "mode": "3840x2160@60.00", "scale": "auto"}) in requests
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def _find_item(item, name):
    if item.objectName() == name:
        return item
    for child in item.childItems():
        found = _find_item(child, name)
        if found is not None:
            return found
    return None
