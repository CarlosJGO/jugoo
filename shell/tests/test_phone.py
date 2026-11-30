"""PhoneService / KDE Connect parsing and runcommand config tests (no daemon)."""

from __future__ import annotations

from pathlib import Path

from shell.eventbus import EventBus
from shell.models import (
    PHONE_PAIR_NONE,
    PHONE_PAIR_PAIRED,
    PHONE_PAIR_REQUESTED_BY_PEER,
    PhoneDevice,
    PhoneSnapshot,
)
from shell.servicios.movil.comandos import (
    RemoteCommand,
    default_remote_commands,
    format_commands_value,
    parse_commands_value,
    runcommand_config_path,
    sync_remote_commands,
)
from shell.servicios.movil.kdeconnect import (
    DEVICE_IFACE,
    FINDMYPHONE_IFACE,
    PHONE_CHANGED,
    PHONE_PAIR_REQUEST,
    SHARE_IFACE,
    PhoneService,
    build_phone_tooltip,
    device_from_props,
    new_pair_requests,
    phone_status_label,
)


def _device(device_id: str = "abc", **kwargs) -> PhoneDevice:
    defaults = {"name": "Pixel", "reachable": True, "pair_state": PHONE_PAIR_PAIRED}
    defaults.update(kwargs)
    return PhoneDevice(id=device_id, **defaults)


def test_device_from_props_paired_with_battery() -> None:
    device = device_from_props(
        "abc",
        {
            "name": "Pixel 8",
            "type": "phone",
            "isReachable": True,
            "isPaired": True,
            "pairState": 3,
            "verificationKey": "1A2B3C4D",
            "supportedPlugins": ["kdeconnect_battery", "kdeconnect_share"],
        },
        {"charge": 76, "isCharging": True},
    )
    assert device.connected
    assert device.battery_label == "76%"
    assert device.battery_charging is True
    assert device.plugins == ("kdeconnect_battery", "kdeconnect_share")
    assert build_phone_tooltip(device) == "Pixel 8 · 76% · cargando"
    assert phone_status_label(device) == "Conectado · 76% · cargando"


def test_device_from_props_legacy_flags_without_pair_state() -> None:
    trusted = device_from_props("a", {"name": "Old", "isTrusted": True, "isReachable": False})
    assert trusted.pair_state == PHONE_PAIR_PAIRED
    assert not trusted.connected
    assert phone_status_label(trusted) == "Emparejado · desconectado"

    peer = device_from_props("b", {"name": "New", "isPairRequestedByPeer": True})
    assert peer.pair_state == PHONE_PAIR_REQUESTED_BY_PEER

    stranger = device_from_props("c", {"isReachable": True})
    assert stranger.name == "c"
    assert stranger.pair_state == PHONE_PAIR_NONE
    assert phone_status_label(stranger) == "Disponible para emparejar"


def test_device_from_props_ignores_unknown_battery_charge() -> None:
    device = device_from_props("a", {"name": "P", "isPaired": True}, {"charge": -1})
    assert device.battery_charge is None
    assert device.battery_label == ""


def test_snapshot_primary_prefers_connected_phone() -> None:
    snapshot = PhoneSnapshot(
        available=True,
        devices=(
            _device("tab", name="Alpha Tab", device_type="tablet"),
            _device("off", name="Aaa", reachable=False),
            _device("phone", name="Zeta"),
        ),
    )
    assert snapshot.primary is not None
    assert snapshot.primary.id == "phone"
    assert PhoneSnapshot(available=True, devices=(_device(reachable=False),)).primary is None


def test_new_pair_requests_only_reports_transitions() -> None:
    before = PhoneSnapshot(available=True, devices=(_device("a", pair_state=PHONE_PAIR_NONE),))
    asking = PhoneSnapshot(
        available=True,
        devices=(_device("a", pair_state=PHONE_PAIR_REQUESTED_BY_PEER),),
    )
    assert [device.id for device in new_pair_requests(before, asking)] == ["a"]
    assert new_pair_requests(asking, asking) == ()


def test_service_emits_changes_pair_requests_and_syncs_commands_once() -> None:
    bus = EventBus()
    changes: list[PhoneSnapshot] = []
    requests: list[PhoneDevice] = []
    synced: list[str] = []
    bus.subscribe(PHONE_CHANGED, changes.append)
    bus.subscribe(PHONE_PAIR_REQUEST, requests.append)

    current = {"snapshot": PhoneSnapshot(available=True)}
    service = PhoneService(
        bus,
        reader=lambda: current["snapshot"],
        caller=lambda *_args: None,
        sync_commands=lambda device_id: synced.append(device_id) or False,
    )
    service.start()
    assert len(changes) == 1

    current["snapshot"] = PhoneSnapshot(
        available=True,
        devices=(_device("a", pair_state=PHONE_PAIR_REQUESTED_BY_PEER),),
    )
    service.refresh()
    assert [device.id for device in requests] == ["a"]
    assert synced == []

    current["snapshot"] = PhoneSnapshot(available=True, devices=(_device("a"),))
    service.refresh()
    service.refresh()
    assert synced == ["a"]
    assert len(changes) == 3
    assert len(requests) == 1


def test_service_reloads_runcommand_when_config_changed() -> None:
    calls: list[tuple[str, str, str, object]] = []
    service = PhoneService(
        EventBus(),
        reader=lambda: PhoneSnapshot(available=True, devices=(_device("a"),)),
        caller=lambda path, iface, method, params: calls.append(
            (path, iface, method, params.unpack() if params is not None else None)
        ),
        sync_commands=lambda _device_id: True,
    )
    service.start()
    assert calls == [
        ("/modules/kdeconnect/devices/a", DEVICE_IFACE, "setPluginEnabled", ("kdeconnect_runcommand", False)),
        ("/modules/kdeconnect/devices/a", DEVICE_IFACE, "setPluginEnabled", ("kdeconnect_runcommand", True)),
    ]


def test_service_actions_target_device_plugins(tmp_path: Path) -> None:
    calls: list[tuple[str, str, str, object]] = []
    service = PhoneService(
        EventBus(),
        reader=lambda: PhoneSnapshot(available=True),
        caller=lambda path, iface, method, params: calls.append(
            (path, iface, method, params.unpack() if params is not None else None)
        ),
    )
    target = tmp_path / "foto.png"
    target.write_bytes(b"x")
    service.accept_pairing("a")
    service.ring("a")
    service.share_files("a", [target])
    service.share_url("a", "")
    assert calls == [
        ("/modules/kdeconnect/devices/a", DEVICE_IFACE, "acceptPairing", None),
        ("/modules/kdeconnect/devices/a/findmyphone", FINDMYPHONE_IFACE, "ring", None),
        ("/modules/kdeconnect/devices/a/share", SHARE_IFACE, "shareUrl", (target.as_uri(),)),
    ]


def test_commands_value_round_trip_with_non_ascii() -> None:
    commands = {"jugoo_x": {"name": "Música \"ya\"", "command": "echo 'a\\b'"}}
    raw = format_commands_value(commands)
    assert raw.startswith('"@ByteArray(')
    assert raw.isascii()
    assert parse_commands_value(raw) == commands


def test_parse_commands_value_accepts_qsettings_hex_escapes() -> None:
    raw = '"@ByteArray({\\"k\\":{\\"name\\":\\"M\\xfasica\\",\\"command\\":\\"ls\\"}})"'
    assert parse_commands_value(raw) == {"k": {"name": "Música", "command": "ls"}}


def test_sync_preserves_user_commands_and_is_idempotent(tmp_path: Path) -> None:
    path = runcommand_config_path("dev1", tmp_path)
    path.parent.mkdir(parents=True)
    user = {"mine": {"name": "Mi script", "command": "~/bin/x"}, "jugoo_old": {"name": "x", "command": "y"}}
    path.write_text(
        f"[General]\ncommands={format_commands_value(user)}\nother=1\n",
        encoding="utf-8",
    )
    commands = (RemoteCommand("jugoo_lock", "Bloquear PC", "jugoo action lock"),)

    assert sync_remote_commands("dev1", commands, config_home=tmp_path) is True
    text = path.read_text(encoding="utf-8")
    assert "other=1" in text
    raw = next(line for line in text.splitlines() if line.startswith("commands="))
    stored = parse_commands_value(raw.split("=", 1)[1])
    assert stored == {
        "mine": user["mine"],
        "jugoo_lock": {"name": "Bloquear PC", "command": "jugoo action lock"},
    }
    assert sync_remote_commands("dev1", commands, config_home=tmp_path) is False


def test_sync_creates_missing_config(tmp_path: Path) -> None:
    commands = default_remote_commands("/home/u/.local/bin/jugoo")
    assert sync_remote_commands("dev2", commands, config_home=tmp_path) is True
    text = runcommand_config_path("dev2", tmp_path).read_text(encoding="utf-8")
    assert text.startswith("[General]\ncommands=")
    stored = parse_commands_value(text.splitlines()[1].split("=", 1)[1])
    assert stored["jugoo_lock"]["command"] == "/home/u/.local/bin/jugoo action lock"
    assert {key for key in stored} == {command.key for command in commands}


def test_sync_leaves_unknown_format_untouched(tmp_path: Path) -> None:
    path = runcommand_config_path("dev3", tmp_path)
    path.parent.mkdir(parents=True)
    original = '[General]\ncommands="not json"\n'
    path.write_text(original, encoding="utf-8")
    commands = (RemoteCommand("jugoo_lock", "Bloquear PC", "x"),)
    assert sync_remote_commands("dev3", commands, config_home=tmp_path) is False
    assert path.read_text(encoding="utf-8") == original


def test_default_commands_quote_executable_path() -> None:
    commands = default_remote_commands("/opt/my apps/jugoo")
    assert commands[0].command == "'/opt/my apps/jugoo' action lock"
    assert all(command.key.startswith("jugoo_") for command in commands)
