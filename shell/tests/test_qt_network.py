"""Qt network presentation preserves service actions, drafts and window lifecycle."""
import json
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl, Qt
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.models import (NetworkSnapshot, NetworkInterfaceSnapshot, NetworkConnectivitySnapshot,
                          WifiAccessPointSnapshot, HotspotSnapshot, HotspotClientSnapshot)
from shell.qt.bridge.protocol import Message, BridgeError, encode_message
from shell.qt.host.network import QtNetworkPanel, network_payload
from shell.qt.runtime.api import CenterApi
from shell.servicios.red.network import network_bar_state, network_view


def snapshot():
    ethernet = NetworkInterfaceSnapshot("enp1s0", "ethernet", "connected", "Cable", "192.168.1.2", True, 1000, "aa:bb:cc:dd:ee:ff", "/eth")
    wifi = replace(ethernet, interface="wlan0", device_type="wifi", state="disconnected", device_path="/wifi")
    return NetworkSnapshot(ethernet, wifi, ethernet, NetworkConnectivitySnapshot("full"), True, True,
        (WifiAccessPointSnapshot("/ap/1", "Casa <&>", 85, True, 5200), WifiAccessPointSnapshot("/ap/2", "Abierta", 48, False, 2412)),
        hotspot=HotspotSnapshot("off", available=True, supports_ap=True, supports_2_4ghz=True, ssid="Jugoo", password_configured=True))


def test_payload_preserves_all_sections_without_secrets():
    data = network_payload(snapshot())
    assert data["ethernet_speed"] == "1 Gbps"
    assert data["connectivity_label"] == "Internet"
    assert data["scan_allowed"]
    assert data["wifi_access_points"][0]["ssid"] == "Casa <&>"
    assert "password" not in data["hotspot"]
    hotspot = replace(snapshot().hotspot, active=True, connected_clients=(HotspotClientSnapshot("aa", "10.0.0.2"),), clients_available=True)
    data = network_payload(replace(snapshot(), hotspot=hotspot))
    assert not data["scan_allowed"]
    assert data["hotspot"]["connected_clients"][0]["ip_address"] == "10.0.0.2"


@pytest.fixture
def panel():
    host = SimpleNamespace(_show_generation=7, is_visible=True, current_view="network")
    service = Mock(snapshot=snapshot())
    return QtNetworkPanel(host, service)


@pytest.mark.parametrize("kind, data, method, args, kwargs", [
    ("ethernet", {}, "toggle_ethernet", (), {}),
    ("wireless", {"enabled": False}, "set_wireless_enabled", (False,), {}),
    ("scan", {}, "request_wifi_scan", (), {}),
    ("connect", {"path": "/ap/1", "password": "test-only"}, "connect_wifi", ("/ap/1", "test-only"), {}),
    ("disconnect", {}, "disconnect_wifi", (), {}),
    ("hotspot", {"enabled": True, "ssid": "Jugoo", "password": "test-only", "band": "auto"}, "set_hotspot_enabled", (True,), dict(ssid="Jugoo", password="test-only", band="auto")),
    ("hotspot_apply", {"ssid": "Jugoo", "password": "", "band": "2.4"}, "apply_hotspot_config", ("Jugoo", "", "2.4"), {}),
])
def test_actions_reuse_network_service(panel, kind, data, method, args, kwargs):
    payload = dict(data, kind=kind, session=7)
    encode_message(Message(op="network.action", payload=payload))
    assert panel.handle(payload) == {"ok": True}
    getattr(panel.service, method).assert_called_once_with(*args, **kwargs)


def test_obsolete_sessions_and_missing_access_points_are_rejected(panel):
    assert not panel.handle(dict(kind="ethernet", session=6))["ok"]
    assert not panel.handle(dict(kind="connect", path="/gone", session=7))["ok"]
    panel.host.current_view = "settings"
    assert not panel.handle(dict(kind="ethernet", session=7))["ok"]
    assert not panel.service.mock_calls


def test_reveal_needs_the_pc_password(panel, monkeypatch):
    monkeypatch.setattr("shell.qt.host.network.pc_password_ok", lambda password: password == "pc")
    panel.service.wifi_password.return_value = "clave-wifi"
    ask = lambda password: panel.handle(dict(kind="reveal", password=password, session=7))
    assert not ask("pc")["ok"]  # Sin Wi-Fi conectado.
    base = snapshot()
    panel.service.snapshot = replace(base, wifi=replace(base.wifi, state="connected"))
    assert "clave-wifi" not in str(ask("otra"))
    panel.service.wifi_password.assert_not_called()
    assert ask("pc") == {"ok": True, "password": "clave-wifi"}


def test_icon_and_tab_follow_the_connection_in_use():
    base = snapshot()
    wifi_on = replace(base.wifi, state="connected")
    cable_off = replace(base.ethernet, state="unavailable")
    on_wifi = replace(base, ethernet=cable_off, wifi=wifi_on, primary=wifi_on)
    sharing = replace(base, hotspot=replace(base.hotspot, active=True, shared_connection=True))
    assert network_view(base) == "ethernet"
    assert network_bar_state(base)["icon"] == "network-wired-symbolic"
    assert network_view(on_wifi) == "wifi"
    assert network_bar_state(on_wifi)["icon"].startswith("network-wireless-signal")
    assert network_view(sharing) == "hotspot"
    assert network_bar_state(sharing) == {"icon": "network-wireless-hotspot-symbolic", "state": "connected",
                                          "tooltip": "Punto de acceso\nJugoo\nCompartiendo Internet"}
    assert network_view(NetworkSnapshot.empty()) == "wifi"


@pytest.mark.parametrize("payload", [
    dict(kind="reveal", session=1), dict(kind="reveal", session=1, password=""),
    dict(kind="shell", session=1), dict(kind="scan", session="1"),
    dict(kind="wireless", session=1, enabled=1), dict(kind="connect", session=1),
    dict(kind="hotspot", session=1, enabled=True, band="6"),
    dict(kind="hotspot_apply", session=1, band="auto"),
    dict(kind="connect", session=1, path="/ap/1", password=123),
])
def test_protocol_rejects_invalid_network_actions(payload):
    with pytest.raises(BridgeError):
        encode_message(Message(op="network.action", payload=payload))


def test_qml_panel_actions_drafts_and_lifecycle(tmp_path):
    from shell.tests.qt_support import gui_application
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    app = gui_application()
    api = CenterApi()
    requests = []
    api._safe_request = lambda op, payload: (dict(network_payload(snapshot()), session=7) if op == "network.snapshot" else (requests.append((op, payload)) or {"ok": True}))
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    root = Path(__file__).resolve().parents[1] / "qt" / "qml"
    engine.addImportPath(str(root))
    from shell.qt.runtime.layer_shell import configure_layer_shell
    configure_layer_shell(engine)
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda items: warnings.extend(item.toString() for item in items))
    engine.load(QUrl.fromLocalFile(str(root / "NetworkWindow.qml")))
    assert engine.rootObjects(), warnings
    win = engine.rootObjects()[0]
    data = dict(network_payload(snapshot()), session=7)
    api._apply_network(data)
    api._handle_push(Message(op="show", payload={"view": "network", "anchor": {"popup_width": 460, "popup_height": 620}}))
    QTest.qWait(60)
    assert win.isVisible() and api.view == "network"
    win.setProperty("tab", 1)
    # Secure AP opens the password form, never an immediate network request.
    win.connect(data["wifi_access_points"][0])
    field = win.findChild(QObject, "network-wifi-password")
    assert field is not None
    field.setProperty("text", "test-only")
    win.submitWifi()
    assert requests[-1] == ("network.action", dict(kind="connect", session=7, path="/ap/1", password="test-only"))
    assert field.property("text") == ""
    def selected_path():
        ap = win.property("selectedAp")
        return (ap if isinstance(ap, dict) else ap.toVariant())["path"]
    # Un fallo reabre el formulario de esa red para corregir la contraseña.
    failed = dict(data, wifi_connection_target="Casa <&>", wifi_connection_error="Contraseña incorrecta")
    api._apply_network(failed)
    assert selected_path() == "/ap/1"
    # Una búsqueda que cambia o quita el punto de acceso no borra lo escrito.
    field.setProperty("text", "a medias")
    other = dict(data["wifi_access_points"][0], path="/ap/9")
    api._apply_network(dict(failed, wifi_access_points=[other]))
    assert selected_path() == "/ap/9"
    api._apply_network(dict(failed, wifi_access_points=[]))
    assert field.property("text") == "a medias"
    # Mientras conecta no se puede enviar otra vez.
    api._apply_network(dict(data, wifi_connection_target="Casa <&>"))
    win.submitWifi()
    assert len([op for op, _ in requests if op == "network.action"]) == 1
    win.clearWifi()
    api._apply_network(data)
    win.setProperty("tab", 2)
    ssid = win.findChild(QObject, "network-hotspot-ssid")
    ssid.setProperty("text", "Borrador")
    win.setProperty("hotspotDirty", True)
    api._apply_network(data)
    assert ssid.property("text") == "Borrador"
    QTest.qWait(30)
    assert win.grabWindow().save(str(tmp_path / "network-hotspot.png"))
    # Snapshot state never controls input without a user gesture.
    assert len([op for op, _ in requests if op == "network.action"]) == 1
    api._handle_push(Message(op="hide", payload={"immediate": True}))
    assert not win.isVisible()
    assert field.property("text") == ""
    # Ver la contraseña de la red conectada, con la del PC, y que no quede al cerrar.
    base = snapshot()
    online = dict(network_payload(replace(base, wifi=replace(base.wifi, state="connected"),
        wifi_access_points=(replace(base.wifi_access_points[0], active=True),))), session=7)
    api._safe_request = lambda op, payload: online if op == "network.snapshot" else (
        {"ok": True, "password": "clave-wifi"} if payload.get("password") == "pc" else {"ok": False, "error": "no"})
    api._handle_push(Message(op="show", payload={"view": "network", "anchor": {"popup_width": 460, "popup_height": 620, "tab": 1}}))
    QTest.qWait(60)
    assert win.isVisible() and win.property("tab") == 1
    pc = win.findChild(QObject, "network-pc-password")
    win.findChild(QObject, "network-reveal").click()
    pc.setProperty("text", "otra")
    win.submitReveal()
    assert win.property("feedback") == "no" and not win.property("revealed")
    pc.setProperty("text", "pc")
    win.submitReveal()
    assert win.property("revealed") == "clave-wifi" and pc.property("text") == ""
    assert "clave-wifi" not in api.networkJson
    QTest.qWait(200)
    assert win.grabWindow().save(str(tmp_path / "network-reveal.png"))
    api._handle_push(Message(op="hide", payload={"immediate": True}))
    assert win.property("revealed") == ""
    api._handle_push(Message(op="show", payload={"view": "network"}))
    QTest.qWait(20)
    assert win.isVisible()
    api._handle_push(Message(op="show", payload={"view": "search"}))
    assert not win.isVisible()
    assert not warnings, warnings
    win.hide()
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


@pytest.mark.parametrize("monitor, anchor", [
    ((0, 0, 1920, 1080), dict(x=1890, y=0, width=26, height=49)),
    ((-1280, 0, 1280, 720), dict(x=-1270, y=0, width=26, height=49)),
    ((0, -720, 1280, 720), dict(x=700, y=-720, width=26, height=49)),
    ((0, 0, 853, 480), dict(x=700, y=0, width=26, height=49)),
])
def test_placement_fits_logical_monitor_without_xdg_spawn_repairs(panel, monkeypatch, monitor, anchor):
    from shell.window_identity import MonitorRect
    from shell.identity import TITLE_QT_NETWORK, qt_compositor_title
    mon = MonitorRect(*monitor)
    monkeypatch.setattr("shell.window_identity.monitor_containing_point", lambda *_: mon)
    publish = Mock()
    schedule = Mock()
    monkeypatch.setattr("shell.popup_spawn.publish_absolute_spawn", publish)
    monkeypatch.setattr("shell.window_identity.schedule_hyprland_popup_box", schedule)
    panel.host._native_entry_enabled = lambda: True
    placement = panel.place(anchor)
    rect = panel.geometry
    assert mon.x <= rect["x"] and rect["x"] + rect["width"] <= mon.x + mon.width
    assert rect["y"] >= anchor["y"] + anchor["height"]
    assert rect["y"] + rect["height"] <= mon.y + mon.height
    assert placement["popup_height"] == rect["height"]
    assert (placement["popup_x"], placement["popup_y"]) == (rect["x"], rect["y"])
    publish.assert_not_called()
    schedule.assert_not_called()


def test_network_push_only_updates_the_active_panel(panel):
    panel.host._server = SimpleNamespace(broadcast=Mock())
    panel.changed()
    message = panel.host._server.broadcast.call_args.args[0]
    assert message.op == "network.changed" and message.payload["session"] == 7
    panel.host.current_view = "search"
    panel.host._server.broadcast.reset_mock()
    panel.changed()
    panel.host._server.broadcast.assert_not_called()
