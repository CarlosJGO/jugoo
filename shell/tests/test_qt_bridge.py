"""Toolkit-agnostic tests for the Qt center IPC bridge."""

from __future__ import annotations

import json
import socket
import tempfile
import threading
import time
from pathlib import Path

import pytest

from shell.models import (
    ApplicationsSnapshot,
    DesktopApplication,
    NotificationAction,
    NotificationSnapshot,
)
from shell.qt.bridge.protocol import (
    PROTOCOL_VERSION,
    BridgeError,
    Message,
    decode_line,
    encode_message,
    validate_message,
)
from shell.qt.bridge.serialize import (
    serialize_apps_snapshot,
    serialize_clipboard_entry,
    serialize_clipboard_snapshot,
    serialize_emoji_record,
    serialize_emoji_snapshot,
    serialize_notification,
    serialize_notifications_snapshot,
    serialize_setting_def,
)
from shell.qt.host.server import BridgeServer
from shell.servicios.emojis.catalogo import EmojiRecord
from shell.servicios.portapapeles.historia import ClipboardEntry
from shell.settings.schema import CategoryId, SettingDef, build_settings_catalog


def test_protocol_round_trip_and_validation() -> None:
    raw = encode_message(Message(op="ping", id="1"))
    message = decode_line(raw)
    assert message.op == "ping"
    assert message.id == "1"

    with pytest.raises(BridgeError):
        validate_message({"v": PROTOCOL_VERSION, "op": "not-a-real-op"})
    with pytest.raises(BridgeError):
        decode_line(b"{not-json")
    with pytest.raises(BridgeError):
        validate_message(
            {
                "v": PROTOCOL_VERSION,
                "op": "show",
                "payload": {"view": "nope"},
            }
        )
    validate_message(
        {
            "v": PROTOCOL_VERSION,
            "op": "show",
            "payload": {"view": "clipboard"},
        }
    )
    validate_message(
        {
            "v": PROTOCOL_VERSION,
            "op": "show",
            "payload": {"view": "emoji"},
        }
    )
    validate_message(
        {
            "v": PROTOCOL_VERSION,
            "op": "show",
            "payload": {
                "view": "notifications",
                "anchor": {"x": 10, "y": 20, "width": 24, "height": 24},
            },
        }
    )
    validate_message(
        {
            "v": PROTOCOL_VERSION,
            "op": "clipboard.select",
            "payload": {"id": "abc"},
        }
    )
    validate_message(
        {
            "v": PROTOCOL_VERSION,
            "op": "emoji.select",
            "payload": {"glyph": "😀"},
        }
    )
    validate_message(
        {
            "v": PROTOCOL_VERSION,
            "op": "notifications.dismiss",
            "payload": {"id": 7},
        }
    )
    validate_message(
        {
            "v": PROTOCOL_VERSION,
            "op": "notifications.open_group",
            "payload": {"ids": [1, 2, 3]},
        }
    )
    validate_message(
        {
            "v": PROTOCOL_VERSION,
            "op": "notifications.hover",
            "payload": {"inside": True},
        }
    )
    with pytest.raises(BridgeError):
        validate_message(
            {
                "v": PROTOCOL_VERSION,
                "op": "clipboard.select",
                "payload": {"id": ""},
            }
        )
    with pytest.raises(BridgeError):
        validate_message(
            {
                "v": PROTOCOL_VERSION,
                "op": "emoji.select",
                "payload": {"glyph": ""},
            }
        )
    with pytest.raises(BridgeError):
        validate_message(
            {
                "v": PROTOCOL_VERSION,
                "op": "notifications.invoke",
                "payload": {"id": 1, "action": ""},
            }
        )


def test_serialize_apps_snapshot_filters() -> None:
    apps = (
        DesktopApplication(id="a.desktop", name="Alpha", icon="app"),
        DesktopApplication(id="b.desktop", name="Beta", icon="app"),
    )
    snapshot = ApplicationsSnapshot(
        applications=apps,
        favorite_ids=("b.desktop",),
        pinned_ids=("a.desktop",),
    )
    payload = serialize_apps_snapshot(snapshot, query="be")
    assert payload["count"] == 1
    assert payload["apps"][0]["id"] == "b.desktop"
    assert payload["apps"][0]["favorite"] is True


def test_serialize_setting_def_includes_choices() -> None:
    definition = SettingDef(
        key="demo.choice",
        category=CategoryId.AVANZADO,
        label="Demo",
        description="",
        value_type="choice",
        default="a",
        choices=(("a", "A"), ("b", "B")),
    )
    payload = serialize_setting_def(definition)
    assert payload["choices"] == [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]


def test_bridge_server_socket_mode_and_request() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "qt-center.sock"
        seen: list[str] = []

        def handler(message: Message):
            seen.append(message.op)
            if message.op == "ping":
                return {"op": "pong"}
            return {"ok": True}

        server = BridgeServer(socket_path=path, handler=handler, on_main=None)
        server.start()
        try:
            assert path.exists()
            assert (path.stat().st_mode & 0o777) == 0o600

            client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            client.settimeout(2.0)
            client.connect(str(path))
            client.sendall(encode_message(Message(op="ping", id="abc")))
            line = b""
            while b"\n" not in line:
                chunk = client.recv(4096)
                assert chunk
                line += chunk
            reply = decode_line(line.split(b"\n", 1)[0])
            assert reply.op == "result"
            assert reply.id == "abc"
            assert reply.payload is not None
            assert reply.payload.get("op") == "pong"
            client.close()
            assert "ping" in seen
        finally:
            server.stop()
        assert not path.exists()


def test_bridge_server_rejects_bad_json() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "qt-center.sock"
        server = BridgeServer(socket_path=path, handler=lambda _m: {"ok": True})
        server.start()
        try:
            client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            client.settimeout(2.0)
            client.connect(str(path))
            client.sendall(b"{bad\n")
            line = b""
            while b"\n" not in line:
                chunk = client.recv(4096)
                assert chunk
                line += chunk
            reply = decode_line(line.split(b"\n", 1)[0])
            assert reply.op == "error"
            client.close()
        finally:
            server.stop()


def test_serialize_clipboard_snapshot_includes_image_path(tmp_path: Path) -> None:
    image = tmp_path / "shot.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n")
    entries = (
        ClipboardEntry(id="t1", text="hola mundo", copied_at=1.0),
        ClipboardEntry(
            id="i1",
            kind="image",
            mime="image/png",
            path="clipboard/images/shot.png",
            copied_at=2.0,
        ),
    )
    payload = serialize_clipboard_snapshot(
        entries,
        resolve_image=lambda entry: image if entry.id == "i1" else None,
    )
    assert payload["count"] == 2
    text_row = payload["entries"][0]
    image_row = payload["entries"][1]
    assert text_row["id"] == "t1"
    assert text_row["is_image"] is False
    assert text_row["text"] == "hola mundo"
    assert image_row["is_image"] is True
    assert image_row["image_path"] == str(image.resolve())
    alone = serialize_clipboard_entry(entries[0])
    assert alone["id"] == "t1"


def test_serialize_emoji_snapshot_includes_recent() -> None:
    catalog = (
        EmojiRecord(glyph="😀", name="grinning face", aliases=("smile",)),
        EmojiRecord(glyph="🔥", name="fire"),
    )
    recent = (catalog[1],)
    payload = serialize_emoji_snapshot(catalog, recent, columns=9)
    assert payload["count"] == 2
    assert payload["columns"] == 9
    assert payload["catalog"][0]["glyph"] == "😀"
    assert payload["catalog"][0]["aliases"] == ["smile"]
    assert payload["recent"][0]["glyph"] == "🔥"
    alone = serialize_emoji_record(catalog[0])
    assert alone["name"] == "grinning face"


def test_serialize_notifications_snapshot_groups() -> None:
    snaps = (
        NotificationSnapshot(
            id=2,
            app_name="Chat",
            app_icon="chat",
            summary="Hola",
            body="mundo",
            actions=(NotificationAction(key="default", label="Abrir"),),
            urgency=1,
            timestamp=2.0,
            expire_timeout_ms=0,
            read=False,
        ),
        NotificationSnapshot(
            id=1,
            app_name="Chat",
            app_icon="chat",
            summary="Hola",
            body="antes",
            actions=(),
            urgency=1,
            timestamp=1.0,
            expire_timeout_ms=0,
            read=True,
        ),
        NotificationSnapshot(
            id=3,
            app_name="Mail",
            app_icon="mail",
            summary="Inbox",
            body="",
            actions=(),
            urgency=2,
            timestamp=3.0,
            expire_timeout_ms=0,
            read=False,
            dismissed=True,
        ),
    )
    payload = serialize_notifications_snapshot(
        snaps,
        paused=True,
        muted_apps=("chat",),
        blocked_apps=(),
        unread_count=1,
        default_mode="summary",
        exceptions="",
    )
    assert payload["paused"] is True
    assert payload["unread"] == 1
    assert payload["count"] == 2
    assert payload["muted_apps"]["chat"] is True
    assert len(payload["groups"]) == 1
    group = payload["groups"][0]
    assert group["count"] == 2
    assert group["ids"] == [2, 1]
    assert group["latest"]["id"] == 2
    alone = serialize_notification(snaps[0])
    assert alone["summary"] == "Hola"
    assert alone["actions"][0]["key"] == "default"


def test_catalog_no_longer_exposes_qt_center_fallback_flag() -> None:
    catalog = build_settings_catalog()
    keys = {item.key for item in catalog}
    assert "avanzado.qt_center_enabled" not in keys
    assert any(item.category is CategoryId.AVANZADO for item in catalog)


def test_process_pid_helpers(tmp_path: Path) -> None:
    from shell.qt.host import process as process_mod

    pid_path = tmp_path / "qt-center.pid"
    process_mod.write_pid(12345, path=pid_path)
    assert process_mod.read_pid(path=pid_path) == 12345
    assert (pid_path.stat().st_mode & 0o777) == 0o600
    process_mod.clear_pid(path=pid_path)
    assert process_mod.read_pid(path=pid_path) is None


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q", "--tb=short"]))
