"""Tests for control center network helpers, panel views, and navigation."""

from __future__ import annotations

from collections import defaultdict

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")

from gi.repository import Gio, GLib

from shell.eventbus import EventBus
from shell.models import NetworkConnectivitySnapshot, NetworkInterfaceSnapshot, WifiAccessPointSnapshot
from shell.servicios.red.network import (
    NetworkService,
    _decode_ssid,
    _wifi_connection_settings,
    _wifi_settings_with_password,
    compose_network_snapshot,
    read_wireless_radio_state,
    wifi_scan_allowed,
)
from shell.window_identity import BarAnchor


def _iface(
    *,
    interface: str,
    device_type: str = "ethernet",
    state: str = "connected",
    device_path: str = "/org/freedesktop/NetworkManager/Devices/2",
) -> NetworkInterfaceSnapshot:
    return NetworkInterfaceSnapshot(
        interface=interface,
        device_type=device_type,
        state=state,
        connection_name="Profile",
        ip_address="192.168.1.9" if state == "connected" else "",
        link_up=state == "connected",
        speed_mbps=100 if device_type == "ethernet" and state == "connected" else None,
        mac_address="00:11:22:33:44:55",
        device_path=device_path,
    )


def test_decode_ssid_from_bytes() -> None:
    assert _decode_ssid([70, 111, 111]) == "Foo"
    assert _decode_ssid(b"Bar") == "Bar"


def test_compose_network_snapshot_includes_wifi_metadata() -> None:
    snapshot = compose_network_snapshot(
        (
            _iface(interface="enp42s0"),
            _iface(
                interface="wlan0",
                device_type="wifi",
                state="disconnected",
                device_path="/org/freedesktop/NetworkManager/Devices/3",
            ),
        ),
        connectivity=NetworkConnectivitySnapshot(level="full"),
        wireless_enabled=True,
        wireless_hardware_enabled=True,
        wifi_access_points=(
            WifiAccessPointSnapshot(
                path="/ap/1",
                ssid="Home",
                strength=80,
                secured=True,
                frequency_mhz=5180,
            ),
        ),
    )
    assert snapshot.wireless_enabled is True
    assert snapshot.wifi is not None
    assert snapshot.wifi.interface == "wlan0"
    assert len(snapshot.wifi_access_points) == 1
    assert snapshot.wifi_access_points[0].ssid == "Home"


def test_wifi_scan_allowed_requires_ready_interface() -> None:
    unavailable = compose_network_snapshot(
        (
            _iface(
                interface="wlan0",
                device_type="wifi",
                state="unavailable",
                device_path="/org/freedesktop/NetworkManager/Devices/3",
            ),
        ),
        connectivity=NetworkConnectivitySnapshot(level="unknown"),
        wireless_enabled=True,
        wireless_hardware_enabled=True,
    )
    ready = compose_network_snapshot(
        (
            _iface(
                interface="wlan0",
                device_type="wifi",
                state="disconnected",
                device_path="/org/freedesktop/NetworkManager/Devices/3",
            ),
        ),
        connectivity=NetworkConnectivitySnapshot(level="unknown"),
        wireless_enabled=True,
        wireless_hardware_enabled=True,
    )
    assert wifi_scan_allowed(unavailable) is False
    assert wifi_scan_allowed(ready) is True


def test_request_wifi_scan_skips_unavailable_interface() -> None:
    service = NetworkService(EventBus())
    service._snapshot = compose_network_snapshot(
        (
            _iface(
                interface="wlan0",
                device_type="wifi",
                state="unavailable",
                device_path="/org/freedesktop/NetworkManager/Devices/3",
            ),
        ),
        connectivity=NetworkConnectivitySnapshot(level="unknown"),
        wireless_enabled=True,
        wireless_hardware_enabled=True,
    )
    service._bus = object()
    assert service._request_wifi_scan_idle() is False


def test_read_wireless_radio_state_from_nm_proxy() -> None:
    nm_proxy = type("NM", (), {})()
    nm_proxy.get_cached_property = lambda name: {
        "WirelessEnabled": GLib.Variant("b", True),
        "WirelessHardwareEnabled": GLib.Variant("b", True),
    }[name]
    enabled, hardware = read_wireless_radio_state(nm_proxy)
    assert enabled is True
    assert hardware is True


def test_set_wireless_enabled_uses_dbus_properties_set() -> None:
    service = NetworkService(EventBus())
    calls: list[tuple] = []

    class Bus:
        def call_sync(
            self,
            _name,
            _path,
            _iface,
            method,
            params,
            reply_type,
            flags,
            timeout,
        ):
            calls.append((method, params.unpack(), reply_type, flags, timeout))
            return None

    service._bus = Bus()
    service._nm_proxy = object()
    assert service._set_wireless_enabled_idle(True) is False
    assert calls[0][0] == "Set"
    assert calls[0][1][1] == "WirelessEnabled"
    assert calls[0][1][2] is True
    assert calls[0][2] is None
    assert calls[0][3] == Gio.DBusCallFlags.NONE


def test_wifi_connection_settings_includes_security() -> None:
    settings = _wifi_connection_settings("Cafe", "secret")
    assert "802-11-wireless-security" in settings
    security = settings["802-11-wireless-security"]
    psk = security["psk"]
    if isinstance(psk, GLib.Variant):
        psk = psk.unpack()
    assert psk == "secret"
    ssid = settings["802-11-wireless"]["ssid"]
    if isinstance(ssid, GLib.Variant):
        ssid = ssid.unpack()
    assert _decode_ssid(ssid) == "Cafe"


def test_wifi_settings_with_password_preserves_profile_and_updates_security() -> None:
    settings = {
        "connection": {
            "id": GLib.Variant("s", "Cafe"),
            "uuid": GLib.Variant("s", "profile-uuid"),
        },
        "802-11-wireless": {
            "ssid": GLib.Variant("ay", b"Cafe"),
            "mode": GLib.Variant("s", "infrastructure"),
        },
    }

    updated = _wifi_settings_with_password(settings, "new-secret")
    unpacked = GLib.Variant("a{sa{sv}}", updated).unpack()

    assert unpacked["connection"]["uuid"] == "profile-uuid"
    assert _decode_ssid(unpacked["802-11-wireless"]["ssid"]) == "Cafe"
    security = unpacked["802-11-wireless-security"]
    assert security["key-mgmt"] == "wpa-psk"
    assert security["psk"] == "new-secret"


def test_ethernet_click_opens_network_panel_only() -> None:
    from types import SimpleNamespace
    from unittest.mock import Mock, patch
    from shell.controllers.control_center import ControlCenterController
    from shell.window_identity import AnchorButtonGeometry

    qt = SimpleNamespace(current_view="search", is_visible=False, hide=Mock(), toggle=Mock())
    shell = SimpleNamespace(qt_center=qt, ai_prompt_controller=Mock(), pickers_controller=Mock(),
                            steam_controller=Mock(), applications_controller=Mock())
    controller = ControlCenterController(defaultdict(BarAnchor), shell)
    with patch("shell.controllers.control_center.anchor_button_geometry", return_value=AnchorButtonGeometry(100, 0, 26, 49, 113, 49)):
        controller.toggle_network_panel()
    qt.toggle.assert_called_once_with(view="network", anchor=dict(x=100, y=0, width=26, height=49))
    qt.current_view = "network"
    qt.is_visible = True
    controller.toggle_network_panel()
    qt.hide.assert_called_once()
    qt.is_visible = False
    with patch("shell.controllers.control_center.anchor_button_geometry", return_value=AnchorButtonGeometry(130, 0, 26, 49, 143, 49)):
        controller.toggle_bluetooth_panel()
    qt.toggle.assert_called_with(view="bluetooth", anchor=dict(x=130, y=0, width=26, height=49))
