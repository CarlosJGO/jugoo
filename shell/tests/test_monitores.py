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
    only = {"value": True}

    def fake(op, data):
        requests.append((op, data))
        if op == "monitors.snapshot":
            snap = monitors_snapshot(path=tmp_path / "none.json", query=lambda: FAKE_MONITORS)
            snap["monitors"][0].update(rules["DP-1"], can_disable=not only["value"])
            return snap
        if op == "monitors.set":
            rules["DP-1"] = {"mode": data["mode"], "scale": data["scale"]}
            return {"ok": True}
        if op == "monitors.disable":
            return {"ok": True, "token": "t", "name": data["name"], "seconds": 15}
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

        # DP-1 es el único: no se puede desactivar. Con otro encendido, sí.
        button = _find_item(window.contentItem(), "toggle-DP-1")
        assert button.property("text") == "Desactivar" and not button.property("enabled")
        only["value"] = False
        editor.reload()
        QTest.qWait(30)
        button = _find_item(window.contentItem(), "toggle-DP-1")
        assert button.property("enabled")
        button.clicked.emit()
        QTest.qWait(30)
        assert ("monitors.disable", {"name": "DP-1"}) in requests
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def _wait_for(check, timeout_ms=5000):
    from PyQt6.QtTest import QTest

    for _ in range(timeout_ms // 20):
        if check():
            return True
        QTest.qWait(20)
    return bool(check())


def _find_item(item, name):
    if item.objectName() == name:
        return item
    for child in item.childItems():
        found = _find_item(child, name)
        if found is not None:
            return found
    return None


# ------------------------------------------------------------ desactivar

TWO = [{"name": "eDP-1", "disabled": False}, {"name": "HDMI-A-1", "disabled": False}]


def _sysfs(root, **status):
    (root / "card1").mkdir(parents=True, exist_ok=True)
    for name, value in status.items():
        folder = root / f"card1-{name.replace('_', '-')}"
        folder.mkdir(exist_ok=True)
        (folder / "status").write_text(value + "\n")
    return str(root)


@pytest.fixture
def trial(tmp_path, monkeypatch):
    """Prueba de desactivar sin Hyprland: registra qué se le pediría."""
    from shell.servicios.pantalla import monitores

    calls = []
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    monkeypatch.setattr(monitores, "_eval_lua", lambda code: calls.append(code) or True)
    monkeypatch.setattr(monitores, "reload_hyprland", lambda: calls.append("reload") or True)
    monkeypatch.setattr(monitores, "_spawn_watchdog", lambda f, s: calls.append(("watchdog", s)))
    sysfs = _sysfs(tmp_path / "drm", eDP_1="connected", HDMI_A_1="connected")
    return monitores, calls, {"query": lambda: TWO, "sysfs": sysfs}


def test_trial_writes_nothing_until_confirmed(trial, store):
    monitores, calls, env = trial
    set_monitor_rule("eDP-1", "1366x768@60", "1.25", reload=False, **store)
    before = store["lua_path"].read_text()
    data = monitores.start_disable_trial("eDP-1", **env)
    assert calls == [("watchdog", 17), 'hl.monitor({ output = "eDP-1", disabled = true })']
    assert data["seconds"] == 15 and store["lua_path"].read_text() == before

    monitores.confirm_disable_trial(data["token"], **store)
    # Resolución y escala elegidas se conservan, también al cambiar el modo después.
    assert load_rules(store["path"])["eDP-1"] == {"mode": "1366x768@60", "scale": "1.25", "disabled": True}
    set_monitor_rule("eDP-1", "auto", "auto", reload=False, **store)
    assert load_rules(store["path"])["eDP-1"]["disabled"] is True
    monitores.set_monitor_disabled("eDP-1", False, reload=False, **store)
    assert load_rules(store["path"]) == {} and "disabled" not in store["lua_path"].read_text()


def test_trial_revert_and_late_confirm(trial, store):
    monitores, calls, env = trial
    token = monitores.start_disable_trial("eDP-1", **env)["token"]
    with pytest.raises(MonitorRuleError):  # una a la vez
        monitores.start_disable_trial("HDMI-A-1", **env)
    assert monitores.revert_disable_trial(token) and calls[-1] == "reload"
    assert not monitores.revert_disable_trial(token)
    with pytest.raises(MonitorRuleError, match="tiempo"):
        monitores.confirm_disable_trial(token, **store)
    assert not store["path"].exists()
    with pytest.raises(MonitorRuleError):
        monitores.revert_disable_trial("../../x")


def test_only_monitor_cannot_be_disabled(trial, tmp_path):
    monitores, calls, env = trial
    for monitors, sysfs in (
        (TWO[:1], env["sysfs"]),
        ([TWO[0], {"name": "HDMI-A-1", "disabled": True}], env["sysfs"]),
        (TWO, _sysfs(tmp_path / "drm2", eDP_1="connected", HDMI_A_1="disconnected")),
    ):
        with pytest.raises(MonitorRuleError, match="único"):
            monitores.start_disable_trial("eDP-1", query=lambda m=monitors: m, sysfs=sysfs)
    assert calls == []


def test_watchdog_reverts_without_jugoo(tmp_path, monkeypatch):
    import time

    from shell.servicios.pantalla import monitores

    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "hyprctl").write_text(f'#!/bin/sh\necho "$@" >> "{tmp_path}/log"\n')
    (bindir / "hyprctl").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}:{os.environ['PATH']}")
    pending, confirmed = tmp_path / "a", tmp_path / "b"
    pending.write_text("eDP-1")  # «b» ya confirmado: no existe
    monitores._spawn_watchdog(confirmed, 0)
    monitores._spawn_watchdog(pending, 0.2)
    deadline = time.monotonic() + 5
    while not (tmp_path / "log").exists() and time.monotonic() < deadline:
        time.sleep(0.02)
    assert (tmp_path / "log").read_text() == "reload\n" and not pending.exists()


def test_generated_lua_never_leaves_you_blind(tmp_path):
    """Ejecuta el Lua real con un hl falso: se apaga solo si hay otro conectado."""
    import shutil
    import subprocess

    from shell.servicios.pantalla.monitores import render_lua

    lua = shutil.which("lua") or shutil.which("lua5.4")
    if lua is None:
        pytest.skip("sin intérprete de Lua")
    drm = tmp_path / "drm"
    sysfs = _sysfs(drm, eDP_1="connected", HDMI_A_1="connected")
    code = render_lua({"eDP-1": {"mode": "auto", "scale": "1", "disabled": True}}, sysfs=sysfs)
    status = drm / "card1-HDMI-A-1/status"
    script = f'''
local eventos = {{}}
hl = {{ monitor = function(m) print(m.output, m.mode, m.scale, m.disabled) end,
        timer = function(f) f() end, on = function(e, f) eventos[e] = f end }}
local function hdmi(v) local f = io.open("{status}", "w"); f:write(v); f:close() end
{code}
eventos["monitor.removed"]()                          -- el propio apagado: nada nuevo
hdmi("disconnected"); eventos["monitor.removed"]()    -- sin otro: se enciende
hdmi("connected"); eventos["monitor.added"]()         -- vuelve: se apaga
'''
    out = subprocess.run([lua, "-"], input=script, capture_output=True, text=True, timeout=10)
    assert out.returncode == 0, out.stderr
    assert out.stdout.split() == ["eDP-1", "highres", "1", "true", "eDP-1", "highres", "1", "false",
                                  "eDP-1", "highres", "1", "true"]


def test_bridge_validates_disable_ops():
    validate_message({"op": "monitors.disable", "payload": {"name": "eDP-1"}})
    validate_message({"op": "monitors.confirm", "payload": {"token": "a"}})
    for op in ("monitors.disable", "monitors.enable", "monitors.confirm", "monitors.revert"):
        with pytest.raises(BridgeError):
            validate_message({"op": op, "payload": {}})


def test_confirm_window_counts_down_and_resolves():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QMetaObject, QObject, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest

    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.tests.qt_support import gui_application

    qml = Path(__file__).parents[1] / "qt/qml"
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(qml))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    configure_layer_shell(engine)
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    requests, seconds = [], [15]

    def fake(op, data):
        requests.append((op, data))
        return {"ok": True, "token": "t", "name": "eDP-1", "seconds": seconds[0]}

    api._safe_request = fake
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.load(QUrl.fromLocalFile(str(qml / "MonitorConfirmWindow.qml")))
    assert engine.rootObjects(), warnings
    window = engine.rootObjects()[0]
    try:
        assert not window.isVisible()
        assert api.disableMonitor("eDP-1") == ""
        assert _wait_for(window.isVisible, 3000)
        assert "15 s" in window.findChild(QObject, "monitor-countdown").property("text")
        if os.environ.get("JUGOO_GUARDAR_MONITOR"):
            QTest.qWait(150)
            window.grabWindow().save(os.environ["JUGOO_GUARDAR_MONITOR"])
        QMetaObject.invokeMethod(window.findChild(QObject, "monitor-keep"), "click")
        assert requests[-1] == ("monitors.confirm", {"token": "t"})
        assert window.findChild(QObject, "cable").property("dropped")  # sigue desenchufado
        assert _wait_for(lambda: not window.isVisible(), 3000)

        seconds[0] = 0.6  # sin tocar nada: revierte
        api.disableMonitor("eDP-1")
        assert _wait_for(lambda: requests[-1][0] == "monitors.revert", 5000)
        assert _wait_for(lambda: not window.isVisible(), 3000)
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
