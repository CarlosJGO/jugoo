from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import socket
import ssl
import struct
import time

import pytest

from shell.eventbus import EventBus
from shell.servicios.movil.remoto import uinput
from shell.servicios.movil.remoto.entrada import KEYS, RemoteInput, clean_text
from shell.servicios.movil.remoto.servidor import (
    REMOTE_CHANGED,
    AuthThrottle,
    RemoteControlService,
    load_state,
    origin_matches_host,
    remote_url,
)
from shell.servicios.movil.remoto.websocket import (
    OP_TEXT,
    WebSocket,
    accept_key,
    encode_frame,
    parse_request_head,
)


class FakeDevice:
    def __init__(self) -> None:
        self.ioctls: list[tuple] = []
        self.events: list[tuple[int, int, int]] = []
        self.closed = False

    def opener(self, path: str, flags: int) -> int:
        return 42

    def ioctl(self, fd: int, request: int, *args) -> int:
        self.ioctls.append((request, *args))
        return 0

    def writer(self, fd: int, payload: bytes) -> int:
        size = struct.calcsize(uinput._EVENT_FORMAT)
        for offset in range(0, len(payload), size):
            _sec, _usec, kind, code, value = struct.unpack(
                uinput._EVENT_FORMAT, payload[offset:offset + size]
            )
            if kind != uinput.EV_SYN:
                self.events.append((kind, code, value))
        return len(payload)

    def closer(self, fd: int) -> None:
        self.closed = True


def make_pointer(device: FakeDevice) -> uinput.UinputPointer:
    return uinput.UinputPointer(
        opener=device.opener,
        ioctl=device.ioctl,
        writer=device.writer,
        closer=device.closer,
    )


def test_uinput_setup_registers_buttons_and_creates_device() -> None:
    device = FakeDevice()
    make_pointer(device)
    requests = [call[0] for call in device.ioctls]
    assert (uinput._UI_SET_KEYBIT, uinput.BTN_LEFT) in device.ioctls
    assert (uinput._UI_SET_RELBIT, uinput.REL_WHEEL_HI_RES) in device.ioctls
    assert requests[-2] == uinput._UI_DEV_SETUP
    assert requests[-1] == uinput._UI_DEV_CREATE
    assert uinput._UI_DEV_SETUP == 0x405C5503


def test_uinput_move_accumulates_fractions() -> None:
    device = FakeDevice()
    pointer = make_pointer(device)
    pointer.move(0.6, -0.6)
    pointer.move(0.6, -0.6)
    assert device.events == [(uinput.EV_REL, uinput.REL_X, 1), (uinput.EV_REL, uinput.REL_Y, -1)]


def test_uinput_scroll_emits_notch_after_120_units() -> None:
    device = FakeDevice()
    pointer = make_pointer(device)
    pointer.scroll(-80)
    pointer.scroll(-80)
    assert (uinput.EV_REL, uinput.REL_WHEEL, -1) in device.events
    assert device.events.count((uinput.EV_REL, uinput.REL_WHEEL_HI_RES, -80)) == 2


def test_uinput_close_releases_and_destroys() -> None:
    device = FakeDevice()
    pointer = make_pointer(device)
    pointer.button("left", True)
    pointer.close()
    assert (uinput.EV_KEY, uinput.BTN_LEFT, 0) in device.events
    assert device.ioctls[-1] == (uinput._UI_DEV_DESTROY,)
    assert device.closed and not pointer.is_open


def test_uinput_permission_error_is_reported() -> None:
    def denied(path: str, flags: int) -> int:
        raise PermissionError(13, "Permission denied")

    with pytest.raises(uinput.UinputUnavailable):
        uinput.UinputPointer(opener=denied)


class RecordingPointer:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def move(self, dx, dy):
        self.calls.append(("move", dx, dy))

    def button(self, name, pressed):
        self.calls.append(("button", name, pressed))

    def click(self, name):
        self.calls.append(("click", name))

    def scroll(self, vertical, horizontal=0):
        self.calls.append(("scroll", vertical, horizontal))

    def release_all(self):
        self.calls.append(("release",))

    def close(self):
        self.calls.append(("close",))


def test_remote_input_validates_messages() -> None:
    pointer = RecordingPointer()
    keys: list = []
    remote = RemoteInput(pointer, keystrokes=keys.append)

    assert remote.handle({"t": "move", "dx": 5000, "dy": float("nan")})
    assert remote.handle({"t": "button", "b": "right"})
    assert remote.handle({"t": "button", "b": "left", "a": "down"})
    assert not remote.handle({"t": "button", "b": "side"})
    assert remote.handle({"t": "scroll", "dx": 0, "dy": -10})
    assert remote.handle({"t": "key", "k": "enter"})
    assert not remote.handle({"t": "key", "k": "rm -rf"})
    assert remote.handle({"t": "text", "s": "hola\x1b[31m ñ"})
    assert not remote.handle({"t": "exec", "cmd": "ls"})
    assert not remote.handle(["move"])

    assert pointer.calls == [
        ("move", 400.0, 0.0),
        ("click", "right"),
        ("button", "left", True),
        ("scroll", -40, 0),
    ]
    assert keys == [KEYS["enter"], ["--", "hola[31m ñ"]]


def test_clean_text_limits_and_normalizes() -> None:
    assert clean_text("a\r\nb\rc") == "a\nb\nc"
    assert len(clean_text("x" * 5000)) == 2000
    assert clean_text(12) == ""


def test_websocket_accept_key_matches_rfc_example() -> None:
    assert accept_key("dGhlIHNhbXBsZSBub25jZQ==") == "s3pPLMBiTxaQ9kYGzzhZRbK+xOo="


def test_parse_request_head() -> None:
    request = parse_request_head(
        b"GET /ws HTTP/1.1\r\nHost: 10.0.0.2:8765\r\nUpgrade: websocket\r\n"
        b"Connection: keep-alive, Upgrade\r\nSec-WebSocket-Key: abc"
    )
    assert request is not None and request.path == "/ws" and request.wants_websocket
    assert parse_request_head(b"garbage") is None


def _masked_frame(text: str, opcode: int = OP_TEXT) -> bytes:
    payload = text.encode()
    mask = os.urandom(4)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return bytes([0x80 | opcode, 0x80 | len(payload)]) + mask + masked


def test_websocket_reads_masked_text_and_rejects_unmasked() -> None:
    async def scenario() -> None:
        reader = asyncio.StreamReader()
        reader.feed_data(_masked_frame('{"t":"move"}'))
        socket_ = WebSocket(reader, _NullWriter())
        assert await socket_.receive_text() == '{"t":"move"}'

        bad = asyncio.StreamReader()
        bad.feed_data(encode_frame(b"hi"))
        with pytest.raises(Exception):
            await WebSocket(bad, _NullWriter()).receive_text()

    asyncio.run(scenario())


class _NullWriter:
    def write(self, data: bytes) -> None:
        pass

    async def drain(self) -> None:
        pass


def test_origin_must_match_host() -> None:
    assert origin_matches_host("https://10.0.0.2:8765", "10.0.0.2:8765")
    assert not origin_matches_host("https://evil.example", "10.0.0.2:8765")
    assert not origin_matches_host(None, "10.0.0.2:8765")


def test_auth_throttle_blocks_after_repeated_failures() -> None:
    now = [0.0]
    throttle = AuthThrottle(clock=lambda: now[0])
    for _ in range(5):
        throttle.record_failure("1.2.3.4")
    assert throttle.blocked("1.2.3.4")
    assert not throttle.blocked("5.6.7.8")
    now[0] = 61.0
    assert not throttle.blocked("1.2.3.4")


def test_service_persists_token_and_revokes(tmp_path) -> None:
    bus = EventBus()
    service = RemoteControlService(bus, state_dir=tmp_path)
    service.start()
    first = load_state(tmp_path / "remote_control.json")["token"]
    assert len(first) >= 16
    assert oct(os.stat(tmp_path / "remote_control.json").st_mode & 0o777) == "0o600"

    again = RemoteControlService(bus, state_dir=tmp_path)
    again.start()
    assert load_state(tmp_path / "remote_control.json")["token"] == first

    again.revoke()
    assert load_state(tmp_path / "remote_control.json")["token"] != first
    assert remote_url("10.0.0.2", 8765, "abc") == "https://10.0.0.2:8765/#k=abc"


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.mark.skipif(shutil.which("openssl") is None, reason="openssl required")
def test_end_to_end_auth_and_move(tmp_path) -> None:
    bus = EventBus()
    snapshots: list = []
    bus.subscribe(REMOTE_CHANGED, snapshots.append)
    pointer = RecordingPointer()
    port = _free_port()
    service = RemoteControlService(
        bus,
        state_dir=tmp_path,
        port=port,
        pointer_factory=lambda: pointer,
        keystrokes=lambda args: None,
        lan_ip=lambda: "127.0.0.1",
    )
    service.start()
    service.set_enabled(True)
    deadline = time.monotonic() + 15
    while not service.snapshot.running and time.monotonic() < deadline:
        assert not service.snapshot.error, service.snapshot.error
        time.sleep(0.05)
    assert service.snapshot.running
    token = service.snapshot.url.split("#k=", 1)[1]

    async def session(key: str) -> dict:
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        reader, writer = await asyncio.open_connection("127.0.0.1", port, ssl=context)
        nonce = base64.b64encode(os.urandom(16)).decode()
        writer.write(
            (
                "GET /ws HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{port}\r\n"
                f"Origin: https://127.0.0.1:{port}\r\n"
                "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {nonce}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            ).encode()
        )
        head = await reader.readuntil(b"\r\n\r\n")
        assert b"101" in head.split(b"\r\n")[0]
        writer.write(_masked_frame(json.dumps({"t": "auth", "k": key})))
        first, length = await reader.readexactly(2)
        reply = json.loads(await reader.readexactly(length & 0x7F))
        if reply.get("ok"):
            writer.write(_masked_frame(json.dumps({"t": "move", "dx": 3, "dy": 4})))
            await writer.drain()
            await asyncio.sleep(0.2)
        writer.close()
        return reply

    try:
        assert asyncio.run(session("wrong-token"))["ok"] is False
        assert asyncio.run(session(token))["ok"] is True
        deadline = time.monotonic() + 3
        while ("move", 3.0, 4.0) not in pointer.calls and time.monotonic() < deadline:
            time.sleep(0.05)
        assert ("move", 3.0, 4.0) in pointer.calls
    finally:
        service.set_enabled(False)
    assert not service.snapshot.running
    assert ("close",) in pointer.calls
    assert any(snapshot.running for snapshot in snapshots)


def test_bridge_finds_cursor_and_serializes_state() -> None:
    from shell.models import (
        ActiveWindow,
        HyprlandSnapshot,
        NotificationSnapshot,
        Window,
        Workspace,
    )
    from shell.servicios.movil.remoto.bridge import (
        RemoteDesktopBridge,
        find_target_window,
        notifications_payload,
        windows_payload,
    )

    window = Window(
        address="0xabc",
        app_class="cursor",
        title="jugoo — Cursor",
        workspace_id=2,
        application_name="Cursor",
    )
    chatgpt = Window(
        address="0xdef",
        app_class="firefox",
        title="ChatGPT — Mozilla Firefox",
        workspace_id=1,
        application_name="Firefox",
    )
    assert find_target_window([window, chatgpt], "cursor").address == "0xabc"
    assert find_target_window([window, chatgpt], "chatgpt").address == "0xdef"

    snapshot = HyprlandSnapshot(
        workspaces=(
            Workspace(
                id=1,
                name="1",
                active=False,
                windows=(chatgpt,),
                icons=(),
                focused_window_address=None,
            ),
            Workspace(
                id=2,
                name="2",
                active=True,
                windows=(window,),
                icons=(),
                focused_window_address="0xabc",
            ),
        ),
        active_window=ActiveWindow(
            address="0xabc",
            app_class="cursor",
            application_name="Cursor",
            title="jugoo",
            icon="",
        ),
    )
    items = windows_payload(snapshot)
    assert items[0]["a"] == "0xabc" and items[0]["f"] is True

    notif = NotificationSnapshot(
        id=7,
        app_name="WhatsApp",
        app_icon="",
        summary="Ana",
        body="hola",
        actions=(),
        urgency=1,
        timestamp=1.0,
        expire_timeout_ms=0,
        reply_placeholder="Responder…",
        origin_device="Redmi",
    )
    payload = notifications_payload([notif])[0]
    assert payload["can"] is True and payload["app"] == "WhatsApp"

    focused: list[str] = []
    replied: list[tuple[int, str]] = []
    asked: list[str] = []
    keys: list = []
    bridge = RemoteDesktopBridge(
        get_hyprland_snapshot=lambda: snapshot,
        focus_window=focused.append,
        list_notifications=lambda: (notif,),
        dismiss_notification=lambda nid: nid == 7,
        reply_notification=lambda nid, text: replied.append((nid, text)) or True,
        ask_jugoo=asked.append,
        keystrokes=keys.append,
        sleeper=lambda _s: None,
        clipboard=lambda _text: True,
    )
    assert bridge.focus("0xabc") is True
    assert focused == ["0xabc"]
    assert bridge.focus("not-an-address") is False
    assert bridge.reply(7, "sí") is True
    assert replied == [(7, "sí")]
    ok, msg = bridge.ask("jugoo", "resume el día")
    assert ok and asked == ["resume el día"]
    ok, msg = bridge.ask("cursor", "arregla el bug")
    assert ok and "Cursor" in msg
    assert any(call == KEYS["paste"] or call == KEYS["enter"] for call in keys)


def test_bridge_ask_missing_target() -> None:
    from shell.models import ActiveWindow, HyprlandSnapshot
    from shell.servicios.movil.remoto.bridge import RemoteDesktopBridge

    empty = HyprlandSnapshot(
        workspaces=(),
        active_window=ActiveWindow("", "", "", "", ""),
    )
    bridge = RemoteDesktopBridge(
        get_hyprland_snapshot=lambda: empty,
        sleeper=lambda _s: None,
    )
    ok, msg = bridge.ask("chatgpt", "hola")
    assert ok is False and "ChatGPT" in msg


def test_activity_tracks_title_changes_and_cpu() -> None:
    from shell.servicios.movil.remoto.actividad import ActivityTracker, classify_state, parse_processes

    now = [1000.0]
    tracker = ActivityTracker(clock=lambda: now[0])
    windows = [
        {
            "a": "0x1",
            "n": "Cursor",
            "t": "jugoo — Cursor",
            "c": "cursor",
            "f": True,
            "w": 1,
        }
    ]
    processes = " 1.0 cursor\n 20.5 firefox\n 0.1 bash\n"
    first = tracker.update(windows, processes=processes, cpu=22.0, ram=40.0)
    assert first["watch"][0]["state"] == "espera"
    assert first["cpu"] == 22.0
    assert parse_processes(processes)[0]["n"] == "cursor"

    now[0] = 1010
    windows[0]["t"] = "Agent — Cursor"
    second = tracker.update(windows, processes=" 15.0 cursor\n", cpu=30, ram=41)
    assert second["watch"][0]["state"] == "avanzo"
    assert second["events"][0]["was"] == "jugoo — Cursor"
    assert second["events"][0]["t"] == "Agent — Cursor"

    now[0] = 1200
    third = tracker.update(windows, processes=" 0.2 cursor\n", cpu=4, ram=40)
    assert third["watch"][0]["state"] == "quieto"
    assert classify_state(cpu=20, title_age_s=5, changed_recently=False) == "trabajando"


def test_launchables_and_whitelist() -> None:
    from shell.models import ApplicationsSnapshot, DesktopApplication
    from shell.servicios.movil.remoto.bridge import (
        RemoteDesktopBridge,
        launchables_payload,
    )

    apps = ApplicationsSnapshot(
        applications=(
            DesktopApplication(id="firefox", name="Firefox", icon="firefox"),
            DesktopApplication(id="cursor", name="Cursor", icon="cursor"),
        ),
        pinned_ids=("firefox",),
        favorite_ids=("cursor",),
    )

    class Shortcut:
        app_id = "cursor"
        app_name = "Cursor"
        keys_display = "Super+C"

    class Action:
        name = "launcher"
        description = "Abrir launcher"

    items = launchables_payload(
        apps_snapshot=apps,
        shortcuts=(Shortcut(),),
        actions=(Action(),),
    )
    ids = [item["id"] for item in items]
    assert "firefox" in ids and "cursor" in ids and "action:launcher" in ids

    launched: list[str] = []
    actions: list[str] = []
    bridge = RemoteDesktopBridge(
        list_launchables=lambda: items,
        launch_app=lambda app_id: launched.append(app_id) or True,
        run_action=lambda name: actions.append(name) or True,
    )
    assert bridge.launch("firefox")[0] is True
    assert launched == ["firefox"]
    assert bridge.launch("action:launcher")[0] is True
    assert actions == ["launcher"]
    assert bridge.launch("evil;rm")[0] is False
    assert bridge.launch("not-in-list")[0] is False


@pytest.mark.skipif(shutil.which("openssl") is None, reason="openssl required")
def test_local_ca_signs_lan_host(tmp_path) -> None:
    import subprocess

    from shell.servicios.movil.remoto.certs import (
        CA_CERT_FILENAME,
        ensure_certificate,
        certificate_hosts,
    )

    hosts = certificate_hosts(lan_ip="192.168.101.74")
    cert, key, ca = ensure_certificate(tmp_path, hosts)
    assert cert.is_file() and key.is_file() and ca.is_file()
    assert ca.name == CA_CERT_FILENAME
    # Same CA reused; server cert refreshed when hosts change
    cert2, _key2, ca2 = ensure_certificate(tmp_path, certificate_hosts(lan_ip="10.0.0.2"))
    assert ca2.read_bytes() == ca.read_bytes()
    san = subprocess.check_output(
        ["openssl", "x509", "-in", str(cert2), "-noout", "-ext", "subjectAltName"],
        text=True,
    )
    assert "10.0.0.2" in san
    assert "192.168.101.74" not in san
    verify = subprocess.run(
        ["openssl", "verify", "-CAfile", str(ca), str(cert2)],
        capture_output=True,
        check=False,
    )
    assert verify.returncode == 0


def test_find_replyable_notification_matches_whatsapp() -> None:
    from shell.servicios.movil.kdeconnect import find_replyable_notification

    candidates = [
        (
            "dev1",
            "8",
            {
                "appName": "WhatsApp",
                "title": "Aidyc",
                "text": "Aja",
                "replyId": "rid-whatsapp",
            },
        ),
        (
            "dev1",
            "4",
            {
                "appName": "Mensajes",
                "title": "85540",
                "text": "Bancolombia…",
                "replyId": "rid-sms",
            },
        ),
    ]
    match = find_replyable_notification(
        candidates,
        app_name="WhatsApp",
        title="Aidyc",
        body="Aja",
    )
    assert match == ("dev1", "8", "rid-whatsapp")
    assert (
        find_replyable_notification(
            candidates,
            app_name="Telegram",
            title="Aidyc",
            body="Aja",
        )
        is None
    )
