"""Conexión Wi-Fi contra un NetworkManager falso en un bus D-Bus privado.

Los mensajes viajan de verdad por D-Bus: un tipo mal armado falla aquí y no en
el equipo del usuario.
"""
import json
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

if __name__ != "__main__":
    import pytest

from gi.repository import Gio, GLib

NM = "org.freedesktop.NetworkManager"
ROOT = "/org/freedesktop/NetworkManager"
DEVICE = ROOT + "/Devices/2"
PROFILE = ROOT + "/Settings/1"
NEW_PROFILE = ROOT + "/Settings/2"
ACTIVE = ROOT + "/ActiveConnection/5"
OLD_PROFILE = ROOT + "/Settings/9"
OLD_ACTIVE = ROOT + "/ActiveConnection/1"
GOOD = "clave-buena"

XML = f"""<node>
<interface name="{NM}">
  <method name="ActivateConnection"><arg type="o" direction="in"/><arg type="o" direction="in"/>
    <arg type="o" direction="in"/><arg type="o" direction="out"/></method>
  <method name="AddAndActivateConnection"><arg type="a{{sa{{sv}}}}" direction="in"/>
    <arg type="o" direction="in"/><arg type="o" direction="in"/>
    <arg type="o" direction="out"/><arg type="o" direction="out"/></method>
</interface>
<interface name="{NM}.Device">
  <property name="AvailableConnections" type="ao" access="read"/>
  <property name="ActiveConnection" type="o" access="read"/>
</interface>
<interface name="{NM}.Connection.Active">
  <property name="Connection" type="o" access="read"/>
</interface>
<interface name="{NM}.AccessPoint">
  <property name="Ssid" type="ay" access="read"/><property name="Strength" type="y" access="read"/>
  <property name="Frequency" type="u" access="read"/><property name="WpaFlags" type="u" access="read"/>
  <property name="RsnFlags" type="u" access="read"/>
</interface>
<interface name="{NM}.Settings.Connection">
  <method name="GetSettings"><arg type="a{{sa{{sv}}}}" direction="out"/></method>
  <method name="GetSecrets"><arg type="s" direction="in"/><arg type="a{{sa{{sv}}}}" direction="out"/></method>
  <method name="Update"><arg type="a{{sa{{sv}}}}" direction="in"/></method>
  <method name="Delete"/>
</interface></node>"""


def fake_network_manager(address, saved, reason, after):
    """Servidor: anota en stdout lo recibido y emite los estados como el real.

    `after` es la conexión activa que queda en el dispositivo tras un fallo.
    """
    flags = Gio.DBusConnectionFlags
    bus = Gio.DBusConnection.new_for_address_sync(
        address, flags.AUTHENTICATION_CLIENT | flags.MESSAGE_BUS_CONNECTION, None, None)
    info = {item.name: item for item in Gio.DBusNodeInfo.new_for_xml(XML).interfaces}
    profile = {"psk": "", "active": OLD_ACTIVE}

    def log(name, value=None, signature=""):
        print(json.dumps([name, value, signature]), flush=True)

    def settle():
        ok = profile["psk"] == GOOD
        profile["active"] = ACTIVE if ok else after
        if not ok:
            bus.emit_signal(None, DEVICE, NM + ".Device", "StateChanged",
                            GLib.Variant("(uuu)", (120, 60, reason)))
        bus.emit_signal(None, ACTIVE, NM + ".Connection.Active", "StateChanged",
                        GLib.Variant("(uu)", (2, 1) if ok else (4, 3)))
        return False

    def call(_bus, _sender, path, _iface, method, args, invocation):
        if method == "GetSettings":
            reply = GLib.Variant("(a{sa{sv}})", ({
                "connection": {"id": GLib.Variant("s", "Casa"), "timestamp": GLib.Variant("t", 7),
                               "permissions": GLib.Variant("as", [])},
                "802-11-wireless": {"ssid": GLib.Variant("ay", b"Casa")}},))
        elif method == "GetSecrets":
            reply = GLib.Variant("(a{sa{sv}})", ({args.unpack()[0]: {"psk": GLib.Variant("s", "de " + path)}},))
        elif method == "Delete":
            log(method, path)
            reply = None
        else:
            if method in ("Update", "AddAndActivateConnection"):
                settings = args.unpack()[0]
                profile["psk"] = settings["802-11-wireless-security"]["psk"]
                timestamp = args.get_child_value(0).lookup_value("connection", None).lookup_value("timestamp", None)
                log(method, settings["802-11-wireless-security"], timestamp.get_type_string() if timestamp else "")
            else:
                log(method, args.unpack())
            if method != "Update":
                # La señal sale pegada a la respuesta: el cliente no debe perderla.
                GLib.idle_add(settle)
            reply = {"ActivateConnection": GLib.Variant("(o)", (ACTIVE,)),
                     "AddAndActivateConnection": GLib.Variant("(oo)", (NEW_PROFILE, ACTIVE))}.get(method)
        invocation.return_value(reply)

    def prop(_bus, _sender, path, _iface, name):
        return {"ActiveConnection": GLib.Variant("o", profile["active"]),
                "Connection": GLib.Variant("o", OLD_PROFILE),
                "AvailableConnections": GLib.Variant("ao", [PROFILE] if saved else []),
                "Ssid": GLib.Variant("ay", b"Casa"), "Strength": GLib.Variant("y", 64),
                "Frequency": GLib.Variant("u", 5200), "WpaFlags": GLib.Variant("u", 0),
                "RsnFlags": GLib.Variant("u", int(path.rsplit("/", 1)[1]) if "AccessPoint" in path else 0)}[name]

    for path, iface in ((ROOT, NM), (DEVICE, NM + ".Device"), (OLD_ACTIVE, NM + ".Connection.Active"),
                        (OLD_PROFILE, NM + ".Settings.Connection"),
                        (PROFILE, NM + ".Settings.Connection"), (NEW_PROFILE, NM + ".Settings.Connection"),
                        *((f"{ROOT}/AccessPoint/{rsn}", NM + ".AccessPoint") for rsn in (0x100, 0x200, 0x400))):
        bus.register_object(path, info[iface], call, prop, None)
    Gio.bus_own_name_on_connection(bus, NM, Gio.BusNameOwnerFlags.NONE,
                                   lambda *_: log("ready"), None)
    GLib.MainLoop().run()


if __name__ == "__main__":
    fake_network_manager(sys.argv[1], sys.argv[2] == "saved", int(sys.argv[3]), sys.argv[4])
    sys.exit()

from shell.eventbus import EventBus
from shell.servicios.red import network


def pump(condition, seconds=3):
    context, limit = GLib.MainContext.default(), time.monotonic() + seconds
    while not condition() and time.monotonic() < limit:
        context.iteration(False)
        time.sleep(0.005)
    assert condition()


@pytest.fixture
def connect(monkeypatch):
    processes, services, buses = [], [], []

    def start(password, *, saved=False, rsn=0x100, reason=7, previous=False, hotspot=False, after="/"):
        daemon = subprocess.Popen(
            ["dbus-daemon", "--session", "--nofork", "--print-address"], stdout=subprocess.PIPE, text=True)
        processes.append(daemon)
        address = daemon.stdout.readline().strip()
        server = subprocess.Popen(
            [sys.executable, str(Path(__file__)), address, "saved" if saved else "new", str(reason), after],
            stdout=subprocess.PIPE, text=True)
        processes.append(server)
        assert json.loads(server.stdout.readline())[0] == "ready"
        flags = Gio.DBusConnectionFlags
        bus = Gio.DBusConnection.new_for_address_sync(
            address, flags.AUTHENTICATION_CLIENT | flags.MESSAGE_BUS_CONNECTION, None, None)
        bus.set_exit_on_close(False)
        buses.append(bus)
        service = network.NetworkService(EventBus())
        services.append(service)
        if previous:
            service._snapshot = SimpleNamespace(
                wifi=SimpleNamespace(connected=True), hotspot=SimpleNamespace(active=hotspot))
        service._bus = bus
        service._nm_proxy = Gio.DBusProxy.new_sync(
            bus, Gio.DBusProxyFlags.NONE, None, NM, ROOT, NM, None)
        monkeypatch.setattr(service, "_wifi_device_path", lambda: DEVICE)
        monkeypatch.setattr(service, "_schedule_refresh", lambda *_: None)
        monkeypatch.setattr(service, "_schedule_connectivity_followup", lambda **_: None)
        service._connect_wifi_idle(f"{ROOT}/AccessPoint/{rsn}", password)

        def calls():
            server.terminate()
            return [json.loads(line) for line in server.stdout]
        return SimpleNamespace(service=service, calls=calls)

    yield start
    for service in services:
        service._end_wifi_attempt()
    for bus in buses:
        bus.close_sync(None)
    for process in reversed(processes):
        process.terminate()
        process.wait()
        process.stdout.close()


@pytest.mark.parametrize("saved", [False, True])
def test_right_password_connects(connect, saved):
    run = connect(GOOD, saved=saved)
    assert run.service._wifi_connection_error == ""
    pump(lambda: not run.service._wifi_connection_target)
    assert run.service._wifi_connection_error == ""
    assert not run.service._wifi_connection_timeout_source_id
    calls = run.calls()
    assert [name for name, *_ in calls] == (["Update", "ActivateConnection"] if saved else ["AddAndActivateConnection"])
    assert calls[0][1] == {"key-mgmt": "wpa-psk", "psk": GOOD}
    if saved:  # Los demás valores del perfil vuelven con su tipo original.
        assert calls[0][2] == "t"


@pytest.mark.parametrize("saved", [False, True])
def test_wrong_password_is_reported_and_not_kept(connect, saved):
    run = connect("clave-mala", saved=saved)
    pump(lambda: run.service._wifi_connection_error)
    assert run.service._wifi_connection_error == "No se pudo conectar a Casa: Contraseña incorrecta."
    assert not run.service._wifi_connection_timeout_source_id
    deleted = [path for name, path, _ in run.calls() if name == "Delete"]
    # Solo se borra el perfil creado por el intento, nunca uno que ya existía.
    assert deleted == ([] if saved else [NEW_PROFILE])


def _activations(run):
    """Lo que se pide activar una vez fallado el intento."""
    pump(lambda: run.service._wifi_connection_error)
    return [args for name, args, _ in run.calls() if name == "ActivateConnection"]


def test_failed_switch_returns_to_the_previous_network(connect):
    run = connect("clave-mala", previous=True)
    assert _activations(run) == [[OLD_PROFILE, DEVICE, "/"]]
    assert "Contraseña incorrecta" in run.service._wifi_connection_error


@pytest.mark.parametrize("options", [
    {},  # No había red antes.
    {"previous": True, "hotspot": True},
    {"previous": True, "after": OLD_ACTIVE},  # NetworkManager ya ha reconectado solo.
])
def test_failed_switch_leaves_the_rest_alone(connect, options):
    assert _activations(connect("clave-mala", **options)) == []


def test_turning_wifi_off_during_the_attempt_is_not_undone(connect):
    run = connect("clave-mala", previous=True)
    assert run.service._wifi_attempt_previous_profile == OLD_PROFILE
    run.service._bus, bus = SimpleNamespace(call_sync=lambda *_: None), run.service._bus
    run.service._set_wireless_enabled_idle(False)
    run.service._bus = bus
    assert _activations(run) == []


def test_other_failures_do_not_blame_the_password(connect):
    run = connect("clave-mala", reason=53)
    pump(lambda: run.service._wifi_connection_error)
    assert "ya no está al alcance" in run.service._wifi_connection_error


@pytest.mark.parametrize("password, rsn, text", [
    ("corta", 0x100, "al menos 8 caracteres"),
    ("", 0x100, "Escribe la contraseña"),
    (GOOD, 0x200, "red de empresa"),
])
def test_impossible_attempts_explain_why(connect, password, rsn, text):
    run = connect(password, rsn=rsn)
    assert text in run.service._wifi_connection_error
    assert run.calls() == []


def test_saved_password_is_the_one_of_the_connected_network(connect):
    assert connect("corta", saved=True).service.wifi_password() == "de " + OLD_PROFILE


def test_pc_password_is_checked_by_pam_helper(monkeypatch):
    runs = []

    def run(command, **options):
        runs.append((command, options["input"]))
        return SimpleNamespace(returncode=0 if options["input"] == b"buena\0" else 7)
    monkeypatch.setattr(network.shutil, "which", lambda *_, **__: "/usr/bin/unix_chkpwd")
    monkeypatch.setattr(network.subprocess, "run", run)
    assert network.pc_password_ok("buena")
    assert not network.pc_password_ok("mala")
    assert all("buena" not in part for part in runs[0][0])  # Nunca en los argumentos: se ven en ps.
    monkeypatch.setattr(network.shutil, "which", lambda *_, **__: None)
    assert not network.pc_password_ok("buena")


def test_wpa3_only_network_uses_sae(connect):
    run = connect(GOOD, rsn=0x400)
    pump(lambda: not run.service._wifi_connection_target)
    assert run.calls()[0][1]["key-mgmt"] == "sae"


def test_unexpected_error_never_leaves_the_panel_silent(connect, monkeypatch):
    def broken(*_args, **_kwargs):
        raise TypeError("clave-buena")
    monkeypatch.setattr(network, "_wifi_connection_settings", broken)
    run = connect(GOOD)
    assert run.service._wifi_connection_error == "No se pudo conectar a Casa: Error interno de Jugoo."


def test_returning_to_the_previous_network_keeps_the_error(monkeypatch):
    service = network.NetworkService(EventBus())
    service._bus = service._nm_proxy = SimpleNamespace()
    service._device_watchers = {DEVICE: None}
    service._wifi_connection_target = "Casa"
    service._wifi_connection_error = "No se pudo conectar a Casa: Contraseña incorrecta."
    iface = network.NetworkInterfaceSnapshot("wlan0", "wifi", "connected", "Otra", "", True, None, "", DEVICE)
    active = ["Otra"]
    monkeypatch.setattr(network, "read_interface_snapshot", lambda *_: iface)
    monkeypatch.setattr(network, "read_manager_connectivity",
                        lambda *_, **__: network.NetworkConnectivitySnapshot("full"))
    monkeypatch.setattr(network, "read_wireless_radio_state", lambda *_: (True, True))
    monkeypatch.setattr(network, "read_wifi_access_points", lambda *_: (
        network.WifiAccessPointSnapshot("/ap", active[0], 80, True, 5200, active=True),))
    monkeypatch.setattr(service, "_read_wifi_mode", lambda *_: 2)
    monkeypatch.setattr(service, "_read_hotspot_snapshot", lambda *_, **__: network.HotspotSnapshot.empty())
    service._refresh_snapshot(emit=False)
    assert "Contraseña incorrecta" in service.snapshot.wifi_connection_error
    active[0] = "Casa"
    service._refresh_snapshot(emit=False)
    assert service.snapshot.wifi_connection_error == ""
