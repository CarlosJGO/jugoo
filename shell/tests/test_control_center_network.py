"""Tests for control center network helpers, panel views, and navigation."""

from __future__ import annotations

import os

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
gi.require_version("Gtk", "3.0")

from gi.repository import Gio, GLib, Gtk

from shell.eventbus import EventBus
from shell.models import (
    NetworkConnectivitySnapshot,
    NetworkInterfaceSnapshot,
    NetworkSnapshot,
    WifiAccessPointSnapshot,
    WifiCredentials,
)
from shell.servicios.red.network import (
    NetworkService,
    _decode_ssid,
    _wifi_connection_settings_variant,
    _wifi_settings_with_password,
    compose_network_snapshot,
    merge_access_points_by_ssid,
    nmcli_wifi_error_message,
    parse_nmcli_wifi_credentials,
    read_wireless_radio_state,
    wifi_qr_payload,
    wifi_qr_security,
    wifi_scan_allowed,
)
from shell.servicios.red.network_hotspot import NM_802_11_MODE_AP, assemble_hotspot_snapshot
from shell.widgets.centro_control.views import ControlCenterView
from shell.widgets.barra.power import POWER_CONTROL_CENTER_REQUESTED
from shell.window_identity import TITLE_CONTROL_CENTER, TITLE_NETWORK_PANEL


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


def test_wifi_connection_settings_variant_includes_security() -> None:
    variant = _wifi_connection_settings_variant("Cafe", "secret")
    settings = variant.unpack()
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
    unpacked = updated.unpack()

    assert unpacked["connection"]["uuid"] == "profile-uuid"
    assert _decode_ssid(unpacked["802-11-wireless"]["ssid"]) == "Cafe"
    security = unpacked["802-11-wireless-security"]
    assert security["key-mgmt"] == "wpa-psk"
    assert security["psk"] == "new-secret"


def test_parse_nmcli_wifi_credentials() -> None:
    credentials = parse_nmcli_wifi_credentials("Cafe: 2\nwpa-psk\nno\npa:ss\\word\n")
    assert credentials == WifiCredentials(
        ssid="Cafe: 2",
        password="pa:ss\\word",
        security="WPA",
        hidden=False,
    )
    assert parse_nmcli_wifi_credentials("") is None


def test_nmcli_wifi_error_message_detects_bad_password() -> None:
    message = nmcli_wifi_error_message(
        "Home",
        "Error: Connection activation failed: Secrets were required, but not provided.\n",
    )
    assert "contraseña" in message
    assert nmcli_wifi_error_message("Home", "Error: No network with SSID 'Home' found.\n") == (
        "No se pudo conectar a Home: No network with SSID 'Home' found."
    )


def test_connect_wifi_uses_saved_profile_or_recreates_with_password() -> None:
    import shell.servicios.red.network as network

    calls: list[tuple[list[list[str]], int]] = []
    original = network.run_nmcli_chain
    network.run_nmcli_chain = lambda commands, _done, ignore_failures=0: calls.append(
        (commands, ignore_failures),
    )
    try:
        service = NetworkService(EventBus())
        service._snapshot = compose_network_snapshot(
            (_iface(interface="wlo1", device_type="wifi", state="disconnected"),),
            connectivity=NetworkConnectivitySnapshot(level="none"),
            wireless_enabled=True,
        )
        service._saved_wifi_profiles = lambda: {"Home": ("uuid-1",)}

        service.connect_wifi("/ap/1", "", "Home")
        service.connect_wifi("/ap/1", "secret123", "Home")
        service.connect_wifi("/ap/2", "", "Cafe")
    finally:
        network.run_nmcli_chain = original

    assert calls[0][0] == [["--wait", "30", "connection", "up", "uuid", "uuid-1", "ifname", "wlo1"]]
    assert calls[1][0] == [
        ["connection", "delete", "uuid", "uuid-1"],
        ["--wait", "30", "device", "wifi", "connect", "Home", "ifname", "wlo1", "password", "secret123"],
    ]
    assert calls[1][1] == 1
    assert calls[2][0] == [["--wait", "30", "device", "wifi", "connect", "Cafe", "ifname", "wlo1"]]


def test_merge_access_points_dedupes_ssid_and_marks_saved() -> None:
    points = merge_access_points_by_ssid(
        [
            WifiAccessPointSnapshot("/ap/1", "Home", 40, True, 2412),
            WifiAccessPointSnapshot("/ap/2", "Home", 70, True, 5180),
            WifiAccessPointSnapshot("/ap/3", "Cafe", 90, False, 2412),
            WifiAccessPointSnapshot("/ap/4", "Office", 20, True, 2412, active=True),
        ],
        saved_ssids={"Home", "Office"},
    )
    assert [point.ssid for point in points] == ["Office", "Home", "Cafe"]
    assert points[1].path == "/ap/2"
    assert points[1].saved is True
    assert points[2].saved is False


def test_wifi_qr_payload_escapes_special_characters() -> None:
    payload = wifi_qr_payload(
        WifiCredentials(ssid='My;Net', password='p:a"ss\\', security="WPA"),
    )
    assert payload == 'WIFI:T:WPA;S:My\\;Net;P:p\\:a\\"ss\\\\;;'
    assert wifi_qr_payload(WifiCredentials(ssid="Open", security="nopass")) == (
        "WIFI:T:nopass;S:Open;;"
    )
    assert wifi_qr_security("sae") == "SAE"
    assert wifi_qr_security("wpa-psk") == "WPA"
    assert wifi_qr_security("") == "nopass"


def _section(**callbacks):
    from shell.widgets.centro_control.network_section import ControlCenterNetworkSection

    defaults = {
        "on_toggle_ethernet": lambda: None,
        "on_toggle_wireless": lambda _enabled: None,
        "on_request_wifi_scan": lambda: None,
        "on_connect_wifi": lambda *_args: None,
        "on_disconnect_wifi": lambda: None,
        "on_toggle_hotspot": lambda *_args: None,
        "on_apply_hotspot": lambda *_args: None,
    }
    defaults.update(callbacks)
    return ControlCenterNetworkSection(NetworkService(EventBus()), **defaults)


def test_saved_secured_wifi_connects_without_password_prompt() -> None:
    connects: list[tuple[str, ...]] = []
    section = _section(on_connect_wifi=lambda *args: connects.append(args))
    access_point = WifiAccessPointSnapshot("/ap/saved", "Home", 80, True, 2412, saved=True)

    section._on_wifi_row_connect(access_point)

    assert connects == [("/ap/saved", "", "Home")]
    assert section._wifi_password_row.get_visible() is False


def test_failed_saved_wifi_prompts_for_password() -> None:
    section = _section()
    snapshot = compose_network_snapshot(
        (_iface(interface="wlan0", device_type="wifi", state="failed"),),
        connectivity=NetworkConnectivitySnapshot(level="none"),
        wireless_enabled=True,
        wifi_access_points=(
            WifiAccessPointSnapshot("/ap/home", "Home", 80, True, 2412, saved=True),
        ),
        wifi_connection_target="Home",
        wifi_connection_error="No se pudo conectar a Home. Comprueba la contraseña.",
    )

    section.refresh(snapshot)

    assert section._wifi_password_row.get_visible() is True
    assert section._pending_ap_path == "/ap/home"


def test_share_panel_shows_credentials_and_qr() -> None:
    def provide(callback) -> None:
        callback(WifiCredentials(ssid="Home", password="secret123"), "")

    section = _section(on_request_wifi_credentials=provide)
    section._on_wifi_share_clicked()

    assert section._share_panel.get_visible() is True
    assert "Home" in section._share_ssid.get_text()
    assert "secret123" not in section._share_password.get_text()
    section._share_reveal.set_active(True)
    assert "secret123" in section._share_password.get_text()
    if section._qr_matrix is not None:
        assert section._share_qr.get_visible() is True

    section._close_share_panel()
    assert section._share_panel.get_visible() is False
    assert section._shared_credentials is None


def test_network_section_refresh_updates_ethernet_labels() -> None:
    from shell.widgets.centro_control.network_section import ControlCenterNetworkSection

    service = NetworkService(EventBus())
    toggles: list[bool] = []
    section = ControlCenterNetworkSection(
        service,
        on_toggle_ethernet=lambda: None,
        on_toggle_wireless=lambda enabled: toggles.append(enabled),
        on_request_wifi_scan=lambda: None,
        on_connect_wifi=lambda *_args: None,
        on_disconnect_wifi=lambda: None,
        on_toggle_hotspot=lambda *_args: None,
        on_apply_hotspot=lambda *_args: None,
    )
    snapshot = compose_network_snapshot(
        (_iface(interface="enp42s0"),),
        connectivity=NetworkConnectivitySnapshot(level="full"),
        wireless_enabled=False,
        wireless_hardware_enabled=True,
        wifi_access_points=(),
    )
    section.refresh(snapshot)
    assert "Conectado" in section._ethernet_status.get_text()
    assert "192.168.1.9" in section._ethernet_details.get_text()


def test_network_section_shows_password_row_for_secured_wifi() -> None:
    from shell.widgets.centro_control.network_section import ControlCenterNetworkSection

    service = NetworkService(EventBus())
    section = ControlCenterNetworkSection(
        service,
        on_toggle_ethernet=lambda: None,
        on_toggle_wireless=lambda _enabled: None,
        on_request_wifi_scan=lambda: None,
        on_connect_wifi=lambda *_args: None,
        on_disconnect_wifi=lambda: None,
        on_toggle_hotspot=lambda *_args: None,
        on_apply_hotspot=lambda *_args: None,
    )
    access_point = WifiAccessPointSnapshot(
        path="/ap/secured",
        ssid="Secure Wi-Fi",
        strength=80,
        secured=True,
        frequency_mhz=2412,
    )

    section._on_wifi_row_connect(access_point)

    assert section._wifi_password_row.get_visible() is True
    assert section._pending_ap_path == "/ap/secured"


def test_network_section_shows_wifi_connection_error() -> None:
    from shell.widgets.centro_control.network_section import ControlCenterNetworkSection

    service = NetworkService(EventBus())
    section = ControlCenterNetworkSection(
        service,
        on_toggle_ethernet=lambda: None,
        on_toggle_wireless=lambda _enabled: None,
        on_request_wifi_scan=lambda: None,
        on_connect_wifi=lambda *_args: None,
        on_disconnect_wifi=lambda: None,
        on_toggle_hotspot=lambda *_args: None,
        on_apply_hotspot=lambda *_args: None,
    )
    snapshot = compose_network_snapshot(
        (_iface(interface="wlan0", device_type="wifi", state="failed"),),
        connectivity=NetworkConnectivitySnapshot(level="none"),
        wireless_enabled=True,
        wifi_connection_target="Home",
        wifi_connection_error="No se pudo conectar a Home. Comprueba la contraseña.",
    )

    section.refresh(snapshot)

    assert section._wifi_status.get_text() == (
        "No se pudo conectar a Home. Comprueba la contraseña."
    )


def test_hotspot_section_refresh_distinguishes_sharing_from_active() -> None:
    from shell.widgets.centro_control.network_section import ControlCenterNetworkSection
    from shell.models import WifiHotspotCapabilities

    service = NetworkService(EventBus())
    section = ControlCenterNetworkSection(
        service,
        on_toggle_ethernet=lambda: None,
        on_toggle_wireless=lambda _enabled: None,
        on_request_wifi_scan=lambda: None,
        on_connect_wifi=lambda *_args: None,
        on_disconnect_wifi=lambda: None,
        on_toggle_hotspot=lambda *_args: None,
        on_apply_hotspot=lambda *_args: None,
    )
    wifi = _iface(
        interface="wlan0",
        device_type="wifi",
        state="connected",
        device_path="/org/freedesktop/NetworkManager/Devices/3",
    )
    ethernet_down = _iface(
        interface="enp42s0",
        state="disconnected",
        device_path="/org/freedesktop/NetworkManager/Devices/2",
    )
    capabilities = WifiHotspotCapabilities(
        supports_ap=True,
        supports_2_4ghz=True,
        supports_5ghz=True,
    )
    no_upstream = assemble_hotspot_snapshot(
        wifi=wifi,
        ethernet=ethernet_down,
        capabilities=capabilities,
        wifi_mode=NM_802_11_MODE_AP,
        ssid="CashlyOs-WiFi",
        band="auto",
        password_configured=True,
        ipv4_shared=True,
        clients=(),
        connection_path="/org/freedesktop/NetworkManager/Settings/9",
        pending_enable=False,
        last_error_status="",
        last_error_message="",
        wireless_hardware_enabled=True,
    )
    snapshot = compose_network_snapshot(
        (ethernet_down, wifi),
        connectivity=NetworkConnectivitySnapshot(level="none"),
        wireless_enabled=True,
        hotspot=no_upstream,
    )
    section.refresh(snapshot)
    sharing_text = section._hotspot_section._sharing.get_text()
    assert "Compartiendo Internet" not in sharing_text
    assert "Ethernet" in sharing_text

    ethernet_up = _iface(interface="enp42s0")
    sharing = assemble_hotspot_snapshot(
        wifi=wifi,
        ethernet=ethernet_up,
        capabilities=capabilities,
        wifi_mode=NM_802_11_MODE_AP,
        ssid="CashlyOs-WiFi",
        band="auto",
        password_configured=True,
        ipv4_shared=True,
        clients=(),
        connection_path="/org/freedesktop/NetworkManager/Settings/9",
        pending_enable=False,
        last_error_status="",
        last_error_message="",
        wireless_hardware_enabled=True,
    )
    section.refresh(
        compose_network_snapshot(
            (ethernet_up, wifi),
            connectivity=NetworkConnectivitySnapshot(level="full"),
            wireless_enabled=True,
            hotspot=sharing,
        ),
    )
    assert "Compartiendo Internet" in section._hotspot_section._sharing.get_text()
    assert section._hotspot_section._status.get_text() == "Compartiendo Internet"


def test_network_panel_popup_uses_network_view() -> None:
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return

    from shell.widgets.centro_control.popup import ControlCenterPopup

    shell = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    service = NetworkService(EventBus())
    anchor = Gtk.Button(label="Ethernet")
    shell.add(anchor)

    popup = ControlCenterPopup(shell, service, view=ControlCenterView.NETWORK)
    assert popup.view is ControlCenterView.NETWORK
    assert popup.get_title() == TITLE_NETWORK_PANEL
    assert popup.get_name() == "shell-network-panel"

    popup.open_for(anchor)
    while Gtk.events_pending():
        Gtk.main_iteration()
    assert popup.get_visible()

    popup.close_popup()
    shell.destroy()
    popup.destroy()


def test_full_control_center_popup_uses_full_view() -> None:
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return

    from shell.widgets.centro_control.popup import ControlCenterPopup

    shell = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    service = NetworkService(EventBus())
    anchor = Gtk.Button(label="Power")
    shell.add(anchor)

    popup = ControlCenterPopup(shell, service, view=ControlCenterView.FULL)
    assert popup.view is ControlCenterView.FULL
    assert popup.get_title() == TITLE_CONTROL_CENTER
    assert popup.get_name() == "shell-control-center"

    popup.open_for(anchor)
    while Gtk.events_pending():
        Gtk.main_iteration()
    assert popup.get_visible()

    popup.close_popup()
    shell.destroy()
    popup.destroy()


def _make_controller_stub(*, network_visible: bool = False, full_visible: bool = False):
    from shell.controllers.control_center import ControlCenterController

    opened = {"network": False, "full": False}

    class Widget:
        def get_anchor_button(self):
            return object()

    controller = ControlCenterController.__new__(ControlCenterController)
    controller._outside_click = type("Dismiss", (), {
        "install": lambda *args, **kwargs: None,
        "uninstall": lambda *args, **kwargs: None,
    })()
    controller._ethernet_widget = Widget()
    controller._power_widget = type("Power", (), {
        "close_menu": lambda *_args, **_kwargs: None,
        "get_anchor_button": Widget().get_anchor_button,
    })()
    controller._shell_window = object()
    controller._event_bus = EventBus()
    controller._active_panel = None
    controller._active_anchor = None
    controller._network_panel = type("PopupHandle", (), {
        "is_visible": lambda self: network_visible,
        "maybe": None,
        "get": lambda self: type("Popup", (), {
            "open_for": lambda *_args: opened.__setitem__("network", True),
            "close_popup": lambda: None,
        })(),
    })()
    controller._full_center = type("PopupHandle", (), {
        "is_visible": lambda self: full_visible,
        "maybe": None,
        "get": lambda self: type("Popup", (), {
            "open_for": lambda *_args: opened.__setitem__("full", True),
            "close_popup": lambda: None,
        })(),
    })()
    controller._phone_widget = None
    controller._bluetooth_widget = None
    controller._bluetooth_panel = type("PopupHandle", (), {
        "is_visible": lambda self: False,
        "maybe": None,
    })()
    controller._phone_panel = type("PopupHandle", (), {
        "is_visible": lambda self: False,
        "maybe": None,
    })()
    for name in (
        "close_popup",
        "toggle_network_panel",
        "toggle_full_control_center",
        "_open_panel",
        "_handle_network_panel_requested",
        "_handle_full_control_center_requested",
    ):
        setattr(controller, name, getattr(ControlCenterController, name).__get__(controller))
    return controller, opened


def test_ethernet_click_opens_network_panel_only() -> None:
    controller, opened = _make_controller_stub()
    controller._handle_network_panel_requested()
    assert opened["network"] is True
    assert opened["full"] is False


def test_power_right_click_event_opens_full_control_center() -> None:
    controller, opened = _make_controller_stub()
    controller._handle_full_control_center_requested()
    assert opened["full"] is True
    assert opened["network"] is False


def test_power_event_constant_is_registered() -> None:
    bus = EventBus()
    seen: list[object] = []
    bus.subscribe(POWER_CONTROL_CENTER_REQUESTED, seen.append)
    bus.emit(POWER_CONTROL_CENTER_REQUESTED, object())
    assert seen


if __name__ == "__main__":
    test_decode_ssid_from_bytes()
    test_compose_network_snapshot_includes_wifi_metadata()
    test_wifi_scan_allowed_requires_ready_interface()
    test_request_wifi_scan_skips_unavailable_interface()
    test_read_wireless_radio_state_from_nm_proxy()
    test_set_wireless_enabled_uses_dbus_properties_set()
    test_wifi_connection_settings_variant_includes_security()
    test_wifi_settings_with_password_preserves_profile_and_updates_security()
    test_parse_nmcli_wifi_credentials()
    test_nmcli_wifi_error_message_detects_bad_password()
    test_connect_wifi_uses_saved_profile_or_recreates_with_password()
    test_merge_access_points_dedupes_ssid_and_marks_saved()
    test_wifi_qr_payload_escapes_special_characters()
    test_saved_secured_wifi_connects_without_password_prompt()
    test_failed_saved_wifi_prompts_for_password()
    test_share_panel_shows_credentials_and_qr()
    test_network_section_refresh_updates_ethernet_labels()
    test_network_section_shows_password_row_for_secured_wifi()
    test_network_section_shows_wifi_connection_error()
    test_hotspot_section_refresh_distinguishes_sharing_from_active()
    test_network_panel_popup_uses_network_view()
    test_full_control_center_popup_uses_full_view()
    test_ethernet_click_opens_network_panel_only()
    test_power_right_click_event_opens_full_control_center()
    test_power_event_constant_is_registered()
    print("control center network tests OK")


def test_bluetooth_popup_uses_bluetooth_view() -> None:
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return

    from shell.servicios.bluetooth.service import BluetoothService
    from shell.widgets.centro_control.popup import ControlCenterPopup

    shell = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    network = NetworkService(EventBus())
    bluetooth = BluetoothService(EventBus())
    anchor = Gtk.Button(label="Bluetooth")
    shell.add(anchor)

    popup = ControlCenterPopup(
        shell,
        network,
        view=ControlCenterView.BLUETOOTH,
        bluetooth_service=bluetooth,
    )
    assert popup.view is ControlCenterView.BLUETOOTH
    assert popup.get_name() == "shell-bluetooth-panel"
    assert popup.get_title() == "Bluetooth"
    assert popup._bluetooth_section is not None

    popup.open_for(anchor)
    while Gtk.events_pending():
        Gtk.main_iteration()
    assert popup.get_visible()

    popup.close_popup()
    shell.destroy()
    popup.destroy()


def test_full_control_center_shows_bluetooth_and_phone_together() -> None:
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return

    from shell.servicios.bluetooth.service import BluetoothService
    from shell.servicios.movil.kdeconnect import PhoneService
    from shell.widgets.centro_control.popup import ControlCenterPopup

    shell = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    network = NetworkService(EventBus())
    bluetooth = BluetoothService(EventBus())
    phone = PhoneService(EventBus())
    anchor = Gtk.Button(label="Power")
    shell.add(anchor)

    popup = ControlCenterPopup(
        shell,
        network,
        view=ControlCenterView.FULL,
        bluetooth_service=bluetooth,
        phone_service=phone,
    )
    assert popup._bluetooth_section is not None
    assert popup._phone_section is not None

    popup.close_popup()
    shell.destroy()
    popup.destroy()
