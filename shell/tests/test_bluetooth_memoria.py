"""Bluetooth remembers the power choice and reconnects the last device."""

from __future__ import annotations

import json

import pytest
from gi.repository import GLib

from shell.eventbus import EventBus
from shell.models import BluetoothDeviceSnapshot, BluetoothSnapshot
from shell.servicios.bluetooth import bluetooth as bt
from shell.servicios.bluetooth.memoria import BluetoothMemory, load_memory, save_memory

ADDR = "AA:BB:CC:DD:EE:FF"


def _device(connected: bool = False, paired: bool = True) -> BluetoothDeviceSnapshot:
    return BluetoothDeviceSnapshot(address=ADDR, name="Auriculares", path="/org/bluez/hci0/dev_AA",
                                   paired=paired, connected=connected)


def _snapshot(*, powered: bool, devices=()) -> BluetoothSnapshot:
    return BluetoothSnapshot(available=True, powered=powered, discovering=False, devices=tuple(devices))


def _service(tmp_path, memory: BluetoothMemory | None = None) -> bt.BluetoothService:
    path = tmp_path / "bluetooth.json"
    if memory is not None:
        save_memory(path, memory)
    service = bt.BluetoothService(EventBus(dispatch_on_main=False), memory_path=path)
    service._adapter_path = "/org/bluez/hci0"
    service._started = True
    return service


def test_memory_roundtrip_and_bad_files(tmp_path) -> None:
    path = tmp_path / "bluetooth.json"
    assert load_memory(path) == BluetoothMemory()
    save_memory(path, BluetoothMemory(powered=True, last_device=ADDR))
    assert load_memory(path) == BluetoothMemory(powered=True, last_device=ADDR)
    path.write_text("[1, 2]")
    assert load_memory(path) == BluetoothMemory()


def test_new_connection_is_remembered(tmp_path) -> None:
    service = _service(tmp_path)
    service._remember_new_connection(_snapshot(powered=True, devices=[_device()]),
                                     _snapshot(powered=True, devices=[_device(connected=True)]))
    assert json.loads((tmp_path / "bluetooth.json").read_text())["last_device"] == ADDR


def test_restore_without_memory_leaves_adapter_alone(tmp_path, monkeypatch) -> None:
    service = _service(tmp_path)
    calls = []
    monkeypatch.setattr(service, "_set_powered_idle", lambda *a: calls.append(a))
    service._snapshot = _snapshot(powered=True)
    service._restore_memory()
    assert calls == []


def test_restore_off_turns_adapter_off(tmp_path, monkeypatch) -> None:
    service = _service(tmp_path, BluetoothMemory(powered=False, last_device=ADDR))
    calls, reconnects = [], []
    monkeypatch.setattr(service, "_set_powered_idle", lambda *a: calls.append(a))
    monkeypatch.setattr(service, "_schedule_reconnect", lambda: reconnects.append(1))
    service._snapshot = _snapshot(powered=True)
    service._restore_memory()
    service._restore_memory()  # once per run
    assert calls == [(False,)] and reconnects == []


def test_restore_on_powers_and_reconnects(tmp_path, monkeypatch) -> None:
    service = _service(tmp_path, BluetoothMemory(powered=True, last_device=ADDR))
    calls, reconnects = [], []
    monkeypatch.setattr(service, "_set_powered_idle", lambda *a: calls.append(a))
    monkeypatch.setattr(service, "_schedule_reconnect", lambda: reconnects.append(1))
    service._snapshot = _snapshot(powered=False)
    service._restore_memory()
    assert calls == [(True,)] and reconnects == [1]


class _FakeBus:
    def __init__(self) -> None:
        self.calls = []

    def call(self, *args) -> None:
        self.calls.append(args)


def test_reconnect_tick_connects_last_paired_device(tmp_path) -> None:
    service = _service(tmp_path, BluetoothMemory(powered=True, last_device=ADDR))
    service._bus = _FakeBus()
    service._snapshot = _snapshot(powered=True, devices=[_device()])
    service._reconnect_tick()
    (call,) = service._bus.calls
    assert call[1] == "/org/bluez/hci0/dev_AA" and call[3] == "Connect"


def test_reconnect_tick_skips_when_off_or_already_connected(tmp_path) -> None:
    service = _service(tmp_path, BluetoothMemory(powered=True, last_device=ADDR))
    service._bus = _FakeBus()
    service._snapshot = _snapshot(powered=False, devices=[_device()])
    service._reconnect_tick()
    service._snapshot = _snapshot(powered=True, devices=[_device(connected=True)])
    service._reconnect_tick()
    service._snapshot = _snapshot(powered=True, devices=[_device(paired=False)])
    service._reconnect_tick()
    assert service._bus.calls == []


def _adapter_returns(service) -> None:
    """What BlueZ sends after a suspend: the adapter goes, comes back off, then is powered on."""
    path, iface = service._adapter_path, bt.ADAPTER_INTERFACE
    off, on = ({"Powered": GLib.Variant("b", value)} for value in (False, True))
    service._objects = {path: {iface: {"Powered": False}}}
    service._on_interfaces_removed(None, None, "", "", "", GLib.Variant("(oas)", (path, [iface])))
    service._refresh_debounced()
    service._on_interfaces_added(None, None, "", "", "", GLib.Variant("(oa{sa{sv}})", (path, {iface: off})))
    service._refresh_debounced()
    service._on_properties_changed(None, None, path, "", "", GLib.Variant("(sa{sv}as)", (iface, on, [])))


@pytest.mark.parametrize("saved, late, expected", [
    (False, False, [False]),  # BlueZ turned it on: off again
    (False, True, []),        # turned on later from another program: respected
    (True, False, []),
    (None, False, []),
])
def test_adapter_back_from_suspend_stays_off(tmp_path, monkeypatch, saved, late, expected) -> None:
    service = _service(tmp_path, BluetoothMemory(powered=saved))
    monkeypatch.setattr(service, "_schedule_refresh", lambda: None)
    sent = []
    monkeypatch.setattr(service, "_set_adapter_property", lambda name, value: sent.append(value.unpack()) or True)
    _adapter_returns(service)
    if late:
        service._auto_enable_until = 0
    service._refresh_debounced()
    service._refresh_debounced()
    assert sent == expected and service._snapshot.powered is not bool(expected)
