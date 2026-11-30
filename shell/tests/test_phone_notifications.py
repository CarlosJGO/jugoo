"""Phone notifications forwarded by KDE Connect: app name, origin and inline reply."""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("GLib", "2.0")

from gi.repository import GLib

from shell.eventbus import EventBus
from shell.models import NotificationAction, NotificationSnapshot
from shell.servicios.notificaciones.notification_hints import forwarded_notification_fields
from shell.servicios.notificaciones.notification_persistence import (
    _snapshot_from_dict,
    _snapshot_to_dict,
)
from shell.servicios.notificaciones.notifications import (
    NOTIFICATION_REPLIED,
    NotificationService,
    _SERVER_CAPABILITIES,
)


class _Invocation:
    def __init__(self) -> None:
        self.value: GLib.Variant | None = None

    def return_value(self, value: GLib.Variant) -> None:
        self.value = value


def _kdeconnect_hints(*, reply: bool) -> dict[str, GLib.Variant]:
    hints = {
        "desktop-entry": GLib.Variant("s", "org.kde.kdeconnect.daemon"),
        "x-kde-display-appname": GLib.Variant("s", "WhatsApp"),
        "x-kde-origin-name": GLib.Variant("s", "Redmi 12"),
    }
    if reply:
        hints["x-kde-reply-placeholder-text"] = GLib.Variant("s", "Responder a WhatsApp...")
    return hints


def _notify(service: NotificationService, *, reply: bool) -> NotificationSnapshot:
    actions = ["inline-reply", "Responder"] if reply else []
    invocation = _Invocation()
    service._method_notify(
        GLib.Variant(
            "(susssasa{sv}i)",
            (
                "KDE Connect",
                0,
                "",
                "Juan",
                "Nos vemos a las 5 &amp; llevo pan",
                actions,
                _kdeconnect_hints(reply=reply),
                -1,
            ),
        ),
        invocation,
    )
    assert invocation.value is not None
    snapshot = service.get(invocation.value.unpack()[0])
    assert snapshot is not None
    return snapshot


def test_server_advertises_kde_capabilities() -> None:
    for capability in ("inline-reply", "x-kde-display-appname", "x-kde-origin-name"):
        assert capability in _SERVER_CAPABILITIES


def test_forwarded_fields_use_display_appname_and_unescape_body() -> None:
    fields = forwarded_notification_fields(
        app_name="KDE Connect",
        summary="Juan",
        body="a &lt;b&gt; &amp; c",
        actions=["inline-reply", "Reply", "mark", "Marcar"],
        hints={
            "x-kde-display-appname": "Tel&eacute;fono",
            "x-kde-origin-name": "Redmi 12",
            "x-kde-reply-placeholder-text": "Reply to WhatsApp...",
        },
    )
    assert fields.app_name == "Teléfono"
    assert fields.body == "a <b> & c"
    assert fields.origin_device == "Redmi 12"
    assert fields.reply_placeholder == "Reply to WhatsApp..."


def test_forwarded_fields_leave_regular_notifications_untouched() -> None:
    fields = forwarded_notification_fields(
        app_name="Firefox",
        summary="Descarga",
        body="a &amp; b",
        actions=["default", "Abrir"],
        hints={},
    )
    assert (fields.app_name, fields.body, fields.origin_device, fields.reply_placeholder) == (
        "Firefox",
        "a &amp; b",
        "",
        "",
    )


def test_phone_notification_is_stored_per_phone_app(tmp_path: Path) -> None:
    service = NotificationService(EventBus(), history_path=tmp_path / "n.json", icon_cache_dir=tmp_path)
    snapshot = _notify(service, reply=False)
    assert snapshot.app_name == "WhatsApp"
    assert snapshot.summary == "Juan"
    assert snapshot.body == "Nos vemos a las 5 & llevo pan"
    assert snapshot.origin_device == "Redmi 12"
    assert snapshot.can_reply is False
    assert service.app_key_for(snapshot) == "whatsapp"

    service.set_app_blocked("whatsapp", blocked=True)
    invocation = _Invocation()
    service._method_notify(
        GLib.Variant(
            "(susssasa{sv}i)",
            ("KDE Connect", 0, "", "Ana", "hola", [], _kdeconnect_hints(reply=False), -1),
        ),
        invocation,
    )
    assert invocation.value.unpack()[0] == 0


def test_reply_emits_event_and_marks_read(tmp_path: Path) -> None:
    bus = EventBus()
    replies: list[tuple[int, str]] = []
    bus.subscribe(NOTIFICATION_REPLIED, replies.append)
    phone_calls: list[tuple[str, str]] = []

    def phone_reply(snapshot, message: str) -> bool:
        phone_calls.append((snapshot.app_name, message))
        return True

    service = NotificationService(
        bus,
        history_path=tmp_path / "n.json",
        icon_cache_dir=tmp_path,
        phone_reply=phone_reply,
    )
    snapshot = _notify(service, reply=True)
    assert snapshot.can_reply
    assert snapshot.reply_placeholder == "Responder a WhatsApp..."

    assert service.reply(snapshot.id, "   ") is False
    assert service.reply(snapshot.id, " Ya voy ") is True
    assert replies == [(snapshot.id, "Ya voy")]
    assert phone_calls == [("WhatsApp", "Ya voy")]
    assert service.get(snapshot.id).read is True

    service.dismiss(snapshot.id)
    assert service.reply(snapshot.id, "otra") is False


def test_reply_fails_when_kdeconnect_send_reply_misses(tmp_path: Path) -> None:
    service = NotificationService(
        EventBus(),
        history_path=tmp_path / "n.json",
        icon_cache_dir=tmp_path,
        phone_reply=lambda *_args: False,
    )
    snapshot = _notify(service, reply=True)
    assert service.reply(snapshot.id, "hola") is False
    assert service.get(snapshot.id).read is False


def test_persistence_round_trips_phone_fields() -> None:
    snapshot = NotificationSnapshot(
        id=7,
        app_name="WhatsApp",
        app_icon="",
        summary="Juan",
        body="hola",
        actions=(NotificationAction("inline-reply", "Responder"),),
        urgency=1,
        timestamp=1.0,
        expire_timeout_ms=-1,
        origin_device="Redmi 12",
        reply_placeholder="Responder…",
    )
    restored = _snapshot_from_dict(_snapshot_to_dict(snapshot))
    assert restored == snapshot
    legacy = _snapshot_to_dict(snapshot)
    del legacy["origin_device"], legacy["reply_placeholder"]
    assert _snapshot_from_dict(legacy).origin_device == ""
