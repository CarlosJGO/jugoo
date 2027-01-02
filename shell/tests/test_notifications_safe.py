"""Safe tests for the notification server (store + D-Bus roundtrip + persistence)."""

from __future__ import annotations

import json
import tempfile
import threading
import time
from pathlib import Path

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")

from gi.repository import Gio, GLib

from shell.config import NOTIFICATIONS_MAX_VISIBLE_TOASTS
from shell.eventbus import EventBus
from shell.models import ActiveWindow, NotificationSnapshot
from shell.servicios.notificaciones.notification_hints import urgency_from_hints
from shell.servicios.notificaciones.notification_app import notification_app_key
from shell.servicios.notificaciones.notification_persistence import (
    load_history,
    save_history,
    trim_history,
)
from shell.servicios.notificaciones.notifications import (
    CLOSE_REASON_CLOSE_CALL,
    NOTIFICATION_RECEIVED,
    NotificationService,
    NotificationStore,
    parse_notification_actions,
)
from shell.widgets.notificaciones.notification_toast_manager import NotificationToastManager
from shell.widgets.notificaciones.toast_presentation_queue import ToastPresentationQueue


def _add(
    store: NotificationStore,
    *,
    summary: str = "Summary",
    body: str = "",
    replaces_id: int = 0,
    urgency: int = 1,
    read: bool = False,
    dismissed: bool = False,
) -> NotificationSnapshot:
    return store.add(
        app_name="TestApp",
        replaces_id=replaces_id,
        app_icon="dialog-information",
        icon_name="dialog-information",
        image_path="",
        summary=summary,
        body=body,
        actions=(),
        urgency=urgency,
        expire_timeout_ms=-1,
        read=read,
        dismissed=dismissed,
    )


def test_parse_notification_actions() -> None:
    actions = parse_notification_actions(["default", "Open", "ignore", "Ignore"])
    assert [(action.key, action.label) for action in actions] == [
        ("default", "Open"),
        ("ignore", "Ignore"),
    ]


def test_urgency_from_hints_defaults_to_normal() -> None:
    assert urgency_from_hints({}) == 1
    assert urgency_from_hints({"urgency": GLib.Variant("y", 2)}) == 2


def test_store_add_dismiss_and_unread_count() -> None:
    store = NotificationStore()
    first = _add(store, body="World")
    assert first.id == 1
    assert store.unread_count() == 1
    assert len(store.active_snapshots) == 1
    assert len(store.history_snapshots) == 1

    dismissed = store.dismiss(first.id)
    assert dismissed is not None
    assert dismissed.dismissed is True
    assert store.unread_count() == 0
    assert store.active_snapshots == ()
    assert store.history_snapshots == ()
    assert len(store.snapshots) == 1


def test_store_expire_keeps_history() -> None:
    store = NotificationStore()
    item = _add(store, summary="Expire me")
    assert store.unread_count() == 1
    assert len(store.history_snapshots) == 1

    expired = store.expire(item.id)
    assert expired is not None
    assert expired.expired is True
    assert expired.dismissed is False
    assert store.active_snapshots == ()
    assert len(store.history_snapshots) == 1
    assert store.unread_count() == 1


def test_store_mark_read_decreases_unread() -> None:
    store = NotificationStore()
    item = _add(store, summary="Unread")
    assert store.unread_count() == 1
    updated = store.mark_read(item.id)
    assert updated is not None
    assert updated.read is True
    assert store.unread_count() == 0
    assert len(store.history_snapshots) == 1


def test_store_ten_notifications_unread_count() -> None:
    store = NotificationStore()
    for index in range(10):
        _add(store, summary=f"Notice {index + 1}")
    assert store.unread_count() == 10
    assert len(store.history_snapshots) == 10


def test_store_expire_does_not_mark_read() -> None:
    store = NotificationStore()
    item = _add(store, summary="Still unread")
    store.expire(item.id)
    assert store.unread_count() == 1
    store.mark_read(item.id)
    assert store.unread_count() == 0


def test_persistence_preserves_unread_after_expire() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "notifications.json"
        store = NotificationStore()
        item = _add(store, summary="Persist unread")
        store.expire(item.id)
        assert store.unread_count() == 1
        save_history(path, items=store.snapshots, paused=False, next_id=store.next_id)

        restored_store = NotificationStore()
        loaded, paused, next_id, muted, blocked = load_history(path)
        restored_store.restore(loaded, next_id)
        assert paused is False
        assert muted == frozenset()
        assert blocked == frozenset()
        assert restored_store.unread_count() == 1
        assert restored_store.history_snapshots[0].expired is True
        assert restored_store.history_snapshots[0].read is False


def test_toast_queue_respects_max_visible() -> None:
    queue = ToastPresentationQueue(NOTIFICATIONS_MAX_VISIBLE_TOASTS)
    assert queue.max_visible == 3
    for notification_id in range(1, 11):
        queue.enqueue(notification_id)
    promoted = queue.promote()
    assert len(promoted) == 3
    assert queue.visible_count() == 3
    assert queue.pending_count() == 7
    assert queue.visible_ids == (1, 2, 3)


def test_toast_queue_fifo_promotion_on_release() -> None:
    queue = ToastPresentationQueue(3)
    for notification_id in range(1, 11):
        queue.enqueue(notification_id)
    queue.promote()
    assert queue.visible_ids == (1, 2, 3)

    queue.release(1)
    promoted = queue.promote()
    assert promoted == ((0, 4),)
    assert queue.visible_ids == (4, 2, 3)
    assert queue.pending_count() == 6

    queue.release(2)
    queue.release(3)
    queue.release(4)
    promoted = queue.promote()
    assert [notification_id for _, notification_id in promoted] == [5, 6, 7]
    assert queue.visible_ids == (5, 6, 7)
    assert queue.pending_count() == 3
    assert queue.pending_ids == (8, 9, 10)


def test_toast_queue_clear_drops_pending_without_losing_ids() -> None:
    queue = ToastPresentationQueue(3)
    for notification_id in range(1, 6):
        queue.enqueue(notification_id)
    queue.promote()
    cancelled = queue.clear()
    assert cancelled == (1, 2, 3)
    assert queue.pending_count() == 0
    assert queue.visible_count() == 0


def test_toast_queue_does_not_duplicate_tracked_ids() -> None:
    queue = ToastPresentationQueue(3)
    queue.enqueue(1)
    queue.enqueue(1)
    queue.promote()
    queue.enqueue(1)
    assert queue.pending_count() == 0
    assert queue.visible_count() == 1


def test_toast_queue_replace_pending_keeps_latest() -> None:
    queue = ToastPresentationQueue(1)
    queue.enqueue(1)
    queue.promote()
    assert queue.visible_ids == (1,)

    dropped = queue.replace_pending_with(2)
    assert dropped == ()
    assert queue.pending_ids == (2,)

    dropped = queue.replace_pending_with(3)
    assert dropped == (2,)
    assert queue.pending_ids == (3,)
    assert queue.visible_ids == (1,)

    queue.release(1)
    promoted = queue.promote()
    assert promoted == ((0, 3),)
    assert queue.visible_ids == (3,)
    assert queue.pending_count() == 0


def test_format_whisper_chip_text_includes_body_snippet() -> None:
    from shell.widgets.notificaciones.notification_text import format_whisper_chip_text

    titled = NotificationSnapshot(
        id=1,
        app_name="WhatsApp",
        app_icon="",
        summary="Alice",
        body="hola, ¿vienes?",
        actions=(),
        urgency=1,
        timestamp=0.0,
        expire_timeout_ms=5000,
    )
    assert format_whisper_chip_text(titled) == ("Alice", "hola, ¿vienes?")

    body_has_summary = NotificationSnapshot(
        id=2,
        app_name="WhatsApp",
        app_icon="",
        summary="Alice",
        body="Alice: hola",
        actions=(),
        urgency=1,
        timestamp=0.0,
        expire_timeout_ms=5000,
    )
    assert format_whisper_chip_text(body_has_summary) == ("WhatsApp", "Alice: hola")

    no_body = NotificationSnapshot(
        id=3,
        app_name="App",
        app_icon="",
        summary="Solo título",
        body="",
        actions=(),
        urgency=1,
        timestamp=0.0,
        expire_timeout_ms=5000,
    )
    assert format_whisper_chip_text(no_body) == ("Solo título", "")


def test_service_expire_keeps_unread_count() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)
        service.start()
        snapshot = service._store.add(
            app_name="App",
            replaces_id=0,
            app_icon="",
            icon_name="",
            image_path="",
            summary="Expire",
            body="",
            actions=(),
            urgency=1,
            expire_timeout_ms=-1,
        )
        service._persist_state()
        assert service.unread_count == 1
        assert service.expire(snapshot.id) is True
        assert service.unread_count == 1
        assert service.active_snapshots == ()
        assert len(service.history_snapshots) == 1
        assert service.mark_read(snapshot.id) is True
        assert service.unread_count == 0
        service.close()


def test_store_replace_by_id() -> None:
    store = NotificationStore()
    first = _add(store, summary="One")
    second = _add(store, summary="Two", replaces_id=first.id)
    assert second.id == first.id
    assert second.summary == "Two"
    assert len(store.snapshots) == 1


def test_store_mark_all_read() -> None:
    store = NotificationStore()
    _add(store, summary="One")
    _add(store, summary="Two")
    assert store.unread_count() == 2
    changed = store.mark_all_read()
    assert changed == 2
    assert store.unread_count() == 0


def test_store_invoke_action_tracking() -> None:
    store = NotificationStore()
    item = store.add(
        app_name="App",
        replaces_id=0,
        app_icon="",
        icon_name="",
        image_path="",
        summary="Action",
        body="",
        actions=parse_notification_actions(["reply", "Reply"]),
        urgency=1,
        expire_timeout_ms=-1,
    )
    assert store.has_action(item.id, "reply") is True
    assert store.has_action(item.id, "missing") is False


def test_trim_history_prefers_active_items() -> None:
    items = (
        NotificationSnapshot(
            id=1,
            app_name="A",
            app_icon="",
            summary="old dismissed",
            body="",
            actions=(),
            urgency=1,
            timestamp=1.0,
            expire_timeout_ms=-1,
            read=True,
            dismissed=True,
        ),
        NotificationSnapshot(
            id=2,
            app_name="B",
            app_icon="",
            summary="active",
            body="",
            actions=(),
            urgency=1,
            timestamp=2.0,
            expire_timeout_ms=-1,
        ),
    )
    trimmed = trim_history(items, 1)
    assert len(trimmed) == 1
    assert trimmed[0].id == 2


def test_persistence_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "notifications.json"
        snapshot = NotificationSnapshot(
            id=7,
            app_name="Persist",
            app_icon="app",
            icon_name="icon",
            image_path="/tmp/icon.png",
            summary="Saved",
            body="Body",
            actions=parse_notification_actions(["default", "Open"]),
            urgency=2,
            timestamp=1234.5,
            expire_timeout_ms=5000,
            read=False,
            dismissed=False,
            expired=False,
        )
        save_history(
            path,
            items=(snapshot,),
            paused=True,
            next_id=8,
            sound_muted_apps=frozenset({"rustica"}),
            blocked_apps=frozenset({"discord"}),
        )
        loaded, paused, next_id, muted, blocked = load_history(path)
        assert paused is True
        assert next_id == 8
        assert muted == frozenset({"rustica"})
        assert blocked == frozenset({"discord"})
        assert len(loaded) == 1
        assert loaded[0].summary == "Saved"
        assert loaded[0].icon_name == "icon"
        assert loaded[0].actions[0].key == "default"
        assert loaded[0].expired is False
        assert loaded[0].kind == "normal"
        assert loaded[0].meta == ""

        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["version"] == 1
        assert payload["sound_muted_apps"] == ["rustica"]
        assert payload["blocked_apps"] == ["discord"]


def test_post_assistant_sets_kind_and_skips_normal_fields() -> None:
    from shell.models import (
        ASSISTANT_SOURCE_AI,
        ASSISTANT_SOURCE_FALLBACK,
        NOTIFICATION_KIND_ASSISTANT,
        NOTIFICATION_KIND_NORMAL,
        assistant_source_label,
    )

    event_bus = EventBus()
    received: list[NotificationSnapshot] = []
    event_bus.subscribe("notification_received", lambda snap: received.append(snap))
    with tempfile.TemporaryDirectory() as tmpdir:
        service = NotificationService(
            event_bus, history_path=Path(tmpdir) / "notifications.json"
        )

        assistant = service.post_assistant(
            body="Hoy toca enfocarte en lo urgente.",
            meta="2 pendientes",
            source=ASSISTANT_SOURCE_AI,
            expire_timeout_ms=12000,
        )
        fallback = service.post_assistant(
            body="Tienes 1 tarea pendiente para hoy.",
            source="broken-value",
            expire_timeout_ms=12000,
        )
        normal = service.post(app_name="Other", summary="Ping", body="hola")

        assert assistant is not None
        assert assistant.kind == NOTIFICATION_KIND_ASSISTANT
        assert assistant.source == ASSISTANT_SOURCE_AI
        assert assistant_source_label(assistant.source) == "Llama · IA local"
        assert assistant.body == "Hoy toca enfocarte en lo urgente."
        assert assistant.meta == "2 pendientes"
        assert assistant.summary == "Jugoo"
        assert fallback is not None
        assert fallback.source == ASSISTANT_SOURCE_FALLBACK
        assert assistant_source_label(fallback.source) == "Respaldo de Jugoo"
        assert normal is not None
        assert normal.kind == NOTIFICATION_KIND_NORMAL
        assert [item.kind for item in received] == [
            NOTIFICATION_KIND_ASSISTANT,
            NOTIFICATION_KIND_ASSISTANT,
            NOTIFICATION_KIND_NORMAL,
        ]
        service.close()


def test_assistant_kind_persists_in_history() -> None:
    from shell.models import ASSISTANT_SOURCE_AI, NOTIFICATION_KIND_ASSISTANT

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "notifications.json"
        snapshot = NotificationSnapshot(
            id=9,
            app_name="Jugoo",
            app_icon="com.jugoo.Shell",
            summary="Jugoo",
            body="Mensaje del asistente",
            actions=(),
            urgency=1,
            timestamp=1.0,
            expire_timeout_ms=12000,
            kind=NOTIFICATION_KIND_ASSISTANT,
            meta="1 pendiente",
            source=ASSISTANT_SOURCE_AI,
        )
        save_history(path, items=(snapshot,), paused=False, next_id=10)
        loaded, _, _, _, _ = load_history(path)
        assert loaded[0].kind == NOTIFICATION_KIND_ASSISTANT
        assert loaded[0].meta == "1 pendiente"
        assert loaded[0].source == ASSISTANT_SOURCE_AI
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["items"][0]["kind"] == "assistant"
        assert payload["items"][0]["source"] == "ai"


def test_assistant_geometry_differs_from_toast() -> None:
    from shell.config import (
        ASSISTANT_CARD_MAX_HEIGHT,
        ASSISTANT_CARD_WIDTH,
        NOTIFICATIONS_TOAST_MAX_HEIGHT,
        NOTIFICATIONS_TOAST_WIDTH,
        NOTIFICATIONS_WHISPER_MAX_HEIGHT,
        NOTIFICATIONS_WHISPER_WIDTH,
    )

    assert ASSISTANT_CARD_WIDTH == 420
    assert ASSISTANT_CARD_MAX_HEIGHT == 420
    assert ASSISTANT_CARD_WIDTH != NOTIFICATIONS_TOAST_WIDTH
    assert ASSISTANT_CARD_MAX_HEIGHT != NOTIFICATIONS_TOAST_MAX_HEIGHT
    assert ASSISTANT_CARD_MAX_HEIGHT > NOTIFICATIONS_TOAST_MAX_HEIGHT
    assert NOTIFICATIONS_WHISPER_WIDTH < NOTIFICATIONS_TOAST_WIDTH
    assert NOTIFICATIONS_WHISPER_MAX_HEIGHT < NOTIFICATIONS_TOAST_MAX_HEIGHT
    assert NOTIFICATIONS_WHISPER_WIDTH != ASSISTANT_CARD_WIDTH
    assert NOTIFICATIONS_WHISPER_MAX_HEIGHT != ASSISTANT_CARD_MAX_HEIGHT


def _pump_context(max_iterations: int = 200) -> None:
    context = GLib.MainContext.default()
    for _ in range(max_iterations):
        while context.iteration(False):
            pass
        GLib.usleep(10000)


def _call_dbus_while_pumping(callable_fn) -> object:
    result: dict[str, object] = {}
    error: dict[str, BaseException] = {}

    def worker() -> None:
        try:
            result["value"] = callable_fn()
        except BaseException as exc:  # pragma: no cover - surfaced below
            error["value"] = exc

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    deadline = time.time() + 5
    while thread.is_alive() and time.time() < deadline:
        _pump_context(10)
    thread.join(timeout=1)
    if thread.is_alive():
        raise TimeoutError("D-Bus call did not complete")
    if "value" in error:
        raise error["value"]
    return result.get("value")


def test_dbus_notify_dismiss_and_action() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        event_bus = EventBus()
        received: list[int] = []
        signals: list[tuple[str, tuple]] = []

        event_bus.subscribe(
            "notification_received",
            lambda snapshot: received.append(snapshot.id),
        )

        service = NotificationService(event_bus, history_path=history_path)
        service.start()

        for _ in range(500):
            _pump_context(1)
            if service.ready:
                break

        assert service.ready, "notification bus name was not acquired"
        assert service.active_bus_name in {
            "org.freedesktop.Notifications",
            "org.freedesktop.Notifications.ShellDev",
        }
        assert service.active_bus_name is not None
        bus_name = service.active_bus_name

        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        # What the application that sent the notification gets to know.
        subscription = bus.signal_subscribe(
            None, "org.freedesktop.Notifications", None, "/org/freedesktop/Notifications", None,
            Gio.DBusSignalFlags.NONE,
            lambda _bus, _sender, _path, _interface, name, args: signals.append((name, args.unpack())),
        )
        notify_variant = GLib.Variant(
            "(susssasa{sv}i)",
            (
                "ShellTest",
                0,
                "dialog-information",
                "Test summary",
                "Test body",
                ["default", "Open"],
                {"urgency": GLib.Variant("y", 1)},
                -1,
            ),
        )

        def notify_call() -> int:
            result = bus.call_sync(
                bus_name,
                "/org/freedesktop/Notifications",
                "org.freedesktop.Notifications",
                "Notify",
                notify_variant,
                GLib.VariantType.new("(u)"),
                Gio.DBusCallFlags.NONE,
                5000,
            )
            return int(result.unpack()[0])

        notification_id = int(_call_dbus_while_pumping(notify_call))
        assert notification_id > 0
        assert received == [notification_id]
        assert service.unread_count == 1
        assert history_path.is_file()

        service.mark_all_read()
        assert service.unread_count == 0

        def invoke_call() -> None:
            bus.call_sync(
                bus_name,
                "/org/freedesktop/Notifications",
                "org.freedesktop.Notifications",
                "InvokeAction",
                GLib.Variant("(us)", (notification_id, "default")),
                None,
                Gio.DBusCallFlags.NONE,
                5000,
            )

        _call_dbus_while_pumping(invoke_call)
        _pump_context(20)
        assert signals == [("ActionInvoked", (notification_id, "default"))]
        signals.clear()

        def close_call() -> None:
            bus.call_sync(
                bus_name,
                "/org/freedesktop/Notifications",
                "org.freedesktop.Notifications",
                "CloseNotification",
                GLib.Variant("(u)", (notification_id,)),
                None,
                Gio.DBusCallFlags.NONE,
                5000,
            )

        _call_dbus_while_pumping(close_call)
        _pump_context(20)
        assert signals == [("NotificationClosed", (notification_id, 3))]
        signals.clear()
        assert service.active_snapshots == ()
        assert len(service.history_snapshots) == 1
        assert service.history_snapshots[0].expired is True
        assert service.history_snapshots[0].dismissed is False

        restored, paused, _next_id, muted, blocked = load_history(history_path)
        assert paused is False
        assert muted == frozenset()
        assert blocked == frozenset()
        assert any(item.id == notification_id and item.expired for item in restored)

        service.dismiss(notification_id)
        _pump_context(20)
        assert signals == [("NotificationClosed", (notification_id, 3))]
        assert service.history_snapshots == ()

        bus.signal_unsubscribe(subscription)
        service.close()


def test_service_timeout_expires_but_keeps_history() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        event_bus = EventBus()
        service = NotificationService(event_bus, history_path=history_path)
        service.start()

        for _ in range(500):
            _pump_context(1)
            if service.ready:
                break
        assert service.ready

        bus_name = service.active_bus_name
        assert bus_name is not None
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        notify_variant = GLib.Variant(
            "(susssasa{sv}i)",
            (
                "TimeoutTest",
                0,
                "dialog-information",
                "Short lived",
                "Body",
                [],
                {},
                100,
            ),
        )

        def notify_call() -> int:
            result = bus.call_sync(
                bus_name,
                "/org/freedesktop/Notifications",
                "org.freedesktop.Notifications",
                "Notify",
                notify_variant,
                GLib.VariantType.new("(u)"),
                Gio.DBusCallFlags.NONE,
                5000,
            )
            return int(result.unpack()[0])

        notification_id = int(_call_dbus_while_pumping(notify_call))
        assert len(service.history_snapshots) == 1
        assert service.unread_count == 1

        deadline = time.time() + 3
        while time.time() < deadline:
            _pump_context(20)
            if not service.active_snapshots:
                break

        assert service.active_snapshots == ()
        assert len(service.history_snapshots) == 1
        assert service.history_snapshots[0].expired is True
        assert service.unread_count == 1
        restored, _, _, _, _ = load_history(history_path)
        assert any(item.id == notification_id and item.expired for item in restored)
        assert any(item.id == notification_id and not item.read for item in restored)

        service.close()


def test_toast_timeout_flow_expires_without_mark_read() -> None:
    """Simulates toast timeout: expire() only, unread unchanged."""
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)
        service.start()
        snapshot = _add(service._store, summary="Toast timeout")
        assert service.unread_count == 1
        assert service.expire(snapshot.id) is True
        assert service.unread_count == 1
        service.close()


def test_toast_click_flow_marks_read_without_actions() -> None:
    """Simulates toast click with no actions: mark_read lowers unread."""
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)
        service.start()
        snapshot = _add(service._store, summary="Toast click")
        assert service.unread_count == 1
        assert service.mark_read(snapshot.id) is True
        assert service.unread_count == 0
        service.close()


def test_popup_open_clears_queue_without_touching_history() -> None:
    """Simulates opening history: pending/visible queue cleared, unread intact."""
    queue = ToastPresentationQueue(NOTIFICATIONS_MAX_VISIBLE_TOASTS)
    store = NotificationStore()
    for index in range(1, 11):
        _add(store, summary=f"Notice {index}")
        queue.enqueue(index)
    queue.promote()
    assert store.unread_count() == 10
    assert queue.visible_count() == 3
    assert queue.pending_count() == 7

    queue.clear()
    assert queue.visible_count() == 0
    assert queue.pending_count() == 0
    assert store.unread_count() == 10
    assert len(store.history_snapshots) == 10


def test_notification_app_key_uses_stable_app_name() -> None:
    assert notification_app_key(app_name="Rustica", app_icon="") == "rustica"
    assert notification_app_key(app_name="Firefox", app_icon="") == "firefox"
    assert notification_app_key(app_name="", app_icon="discord.desktop") == "discord"


def test_activate_notification_sender_focuses_existing_window() -> None:
    from shell.models import (
        ActiveWindow,
        ApplicationsSnapshot,
        DesktopApplication,
        HyprlandSnapshot,
        Window,
        Workspace,
    )
    from shell.widgets.notificaciones.notification_activate import (
        activate_notification_sender,
        resolve_notification_app_id,
    )

    app = DesktopApplication(
        id="discord",
        name="Discord",
        icon="discord",
        wm_class="discord",
    )
    apps = ApplicationsSnapshot(applications=(app,))
    snapshot = NotificationSnapshot(
        id=1,
        app_name="Discord",
        app_icon="discord",
        summary="Ping",
        body="",
        actions=(),
        urgency=1,
        timestamp=0.0,
        expire_timeout_ms=0,
        desktop_entry="discord",
    )
    assert resolve_notification_app_id(snapshot, apps) == "discord"

    window = Window(
        address="0xabc",
        app_class="discord",
        title="Discord",
        workspace_id=3,
        application_name="Discord",
    )
    hypr = HyprlandSnapshot(
        workspaces=(
            Workspace(
                id=3,
                name="3",
                active=False,
                windows=(window,),
                icons=("discord",),
                focused_window_address=None,
            ),
        ),
        active_window=ActiveWindow(
            address="0xother",
            app_class="kitty",
            application_name="kitty",
            title="term",
            icon="kitty",
        ),
    )
    focused: list[str] = []
    activated: list[str] = []
    focused_existing = activate_notification_sender(
        snapshot,
        applications=apps,
        hyprland=hypr,
        focus_window=focused.append,
        activate_app=activated.append,
    )
    assert focused_existing is True
    assert focused == ["0xabc"]
    assert activated == []


def test_activate_notification_sender_activates_when_no_window() -> None:
    from shell.models import (
        ActiveWindow,
        ApplicationsSnapshot,
        DesktopApplication,
        HyprlandSnapshot,
        Workspace,
    )
    from shell.widgets.notificaciones.notification_activate import (
        activate_notification_sender,
    )

    app = DesktopApplication(id="spotify", name="Spotify", icon="spotify")
    apps = ApplicationsSnapshot(applications=(app,))
    snapshot = NotificationSnapshot(
        id=2,
        app_name="Spotify",
        app_icon="spotify",
        summary="Track",
        body="",
        actions=(),
        urgency=1,
        timestamp=0.0,
        expire_timeout_ms=0,
        desktop_entry="spotify",
    )
    hypr = HyprlandSnapshot(
        workspaces=(
            Workspace(
                id=1,
                name="1",
                active=True,
                windows=(),
                icons=(),
                focused_window_address=None,
            ),
        ),
        active_window=ActiveWindow(
            address="",
            app_class="",
            application_name="",
            title="",
            icon="",
        ),
    )
    focused: list[str] = []
    activated: list[str] = []
    focused_existing = activate_notification_sender(
        snapshot,
        applications=apps,
        hyprland=hypr,
        focus_window=focused.append,
        activate_app=activated.append,
    )
    assert focused_existing is False
    assert focused == []
    assert activated == ["spotify"]


def test_service_should_play_sound_respects_muted_apps() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)
        service.start()
        normal_snapshot = service._store.add(
            app_name="Firefox",
            replaces_id=0,
            app_icon="",
            icon_name="",
            image_path="",
            summary="Tab update",
            body="",
            actions=(),
            urgency=1,
            expire_timeout_ms=-1,
        )
        muted_snapshot = service._store.add(
            app_name="Rustica",
            replaces_id=0,
            app_icon="",
            icon_name="",
            image_path="",
            summary="Now playing",
            body="",
            actions=(),
            urgency=1,
            expire_timeout_ms=-1,
        )
        service.set_app_sound_muted("rustica", muted=True)
        assert service.should_play_sound(normal_snapshot) is True
        assert service.should_play_sound(muted_snapshot) is False
        service.set_app_sound_muted("rustica", muted=False)
        assert service.should_play_sound(muted_snapshot) is True
        service.close()


def test_sound_muted_apps_persist_after_restart() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)
        service.start()
        service.set_app_sound_muted("Rustica", muted=True)
        service.close()

        reloaded = NotificationService(EventBus(), history_path=history_path)
        reloaded.start()
        assert reloaded.is_app_sound_muted("rustica") is True
        assert reloaded.sound_muted_apps == ("rustica",)
        reloaded.close()


def test_muted_app_still_records_notification_history() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)
        service.start()
        service.set_app_sound_muted("Rustica", muted=True)
        snapshot = service._store.add(
            app_name="Rustica",
            replaces_id=0,
            app_icon="",
            icon_name="",
            image_path="",
            summary="Track",
            body="Artist",
            actions=(),
            urgency=1,
            expire_timeout_ms=-1,
        )
        service._persist_state()
        assert service.should_play_sound(snapshot) is False
        assert len(service.history_snapshots) == 1
        assert service.unread_count == 1
        service.close()


def test_blocked_app_does_not_record_or_emit() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        bus = EventBus()
        received: list[NotificationSnapshot] = []
        bus.subscribe(NOTIFICATION_RECEIVED, received.append)
        service = NotificationService(bus, history_path=history_path)
        service.start()

        service._store.add(
            app_name="Discord",
            replaces_id=0,
            app_icon="",
            icon_name="",
            image_path="",
            summary="Old",
            body="",
            actions=(),
            urgency=1,
            expire_timeout_ms=-1,
        )
        assert len(service.history_snapshots) == 1

        service.set_app_blocked("Discord", blocked=True)
        assert service.is_app_blocked("discord") is True
        assert service.blocked_apps == ("discord",)
        assert len(service.history_snapshots) == 0

        posted = service.post(
            app_name="Discord",
            summary="Hello",
            body="World",
        )
        assert posted is None
        assert received == []
        assert len(service.history_snapshots) == 0
        service.close()


def test_blocked_apps_persist_after_restart() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)
        service.start()
        service.set_app_blocked("Discord", blocked=True)
        service.close()

        reloaded = NotificationService(EventBus(), history_path=history_path)
        reloaded.start()
        assert reloaded.is_app_blocked("discord") is True
        assert reloaded.blocked_apps == ("discord",)
        reloaded.close()


def test_toast_manager_lifecycle() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)

        from types import SimpleNamespace
        shell_win = SimpleNamespace()
        btn = None
        invoked: list[tuple[int, str]] = []
        read_ids: list[int] = []

        mgr = NotificationToastManager(
            shell_win,
            service,
            btn,
            on_invoke_action=lambda nid, k: invoked.append((nid, k)),
            on_mark_read=lambda nid: read_ids.append(nid),
            max_visible=3,
        )

        s1 = _add(service._store, summary="Toast 1", body="Body 1")
        s2 = _add(service._store, summary="Toast 2", body="Body 2")
        s3 = _add(service._store, summary="Toast 3", body="Body 3")
        s4 = _add(service._store, summary="Toast 4", body="Body 4")

        mgr.enqueue(s1)
        mgr.enqueue(s2)
        mgr.enqueue(s3)
        mgr.enqueue(s4)

        assert mgr.visible_count == 3
        assert mgr.pending_count == 1
        assert len(mgr._toasts) == 3
        assert len(mgr._layer._cards) == 3

        # Dismiss toast 1
        mgr._toasts[s1.id].dismiss("click")
        assert s1.id in read_ids
        assert mgr.visible_count == 3
        assert mgr.pending_count == 0
        assert s4.id in mgr._toasts
        assert len(mgr._layer._cards) == 3

        # Updating an existing notification
        s2_updated = _add(service._store, summary="Toast 2 updated", replaces_id=s2.id)
        mgr.enqueue(s2_updated)
        assert mgr.visible_count == 3
        assert len(mgr._toasts) == 3

        mgr.clear_presentations()
        assert mgr.visible_count == 0
        assert len(mgr._toasts) == 0
        assert len(mgr._layer._cards) == 0

        mgr.destroy()
        service.close()


def test_toast_manager_fullscreen_uses_whisper() -> None:
    from shell.qt.host.toasts import QtToast as NotificationToast
    from shell.qt.host.toasts import QtWhisper as NotificationWhisper

    with tempfile.TemporaryDirectory() as tmpdir:
        history_path = Path(tmpdir) / "notifications.json"
        service = NotificationService(EventBus(), history_path=history_path)

        from types import SimpleNamespace
        shell_win = SimpleNamespace()
        btn = None
        mgr = NotificationToastManager(
            shell_win,
            service,
            btn,
            on_invoke_action=lambda *_args: None,
            on_mark_read=lambda *_args: None,
            max_visible=3,
        )

        normal = _add(service._store, summary="Normal toast")
        mgr.enqueue(normal)
        assert mgr.visible_count == 1
        assert isinstance(mgr._toasts[normal.id], NotificationToast)
        assert mgr._layer.placement == "bell"

        mgr.set_fullscreen(True)
        assert mgr.fullscreen is True
        assert mgr.visible_count == 1
        assert isinstance(mgr._toasts[normal.id], NotificationWhisper)
        assert mgr._layer.placement == "whisper"
        mgr._toasts[normal.id].dismiss("timeout")

        a = _add(service._store, summary="Whisper A", body="primer mensaje")
        b = _add(service._store, summary="Whisper B", body="intermedio")
        c = _add(service._store, summary="Whisper C", body="ultimo mensaje")
        mgr.enqueue(a)
        mgr.enqueue(b)
        mgr.enqueue(c)
        assert mgr.visible_count == 1
        assert mgr.pending_count == 2
        assert mgr.pending_notification_ids == (b.id, c.id)
        assert tuple(item.id for item in service.history_snapshots) == (
            normal.id,
            a.id,
            b.id,
            c.id,
        )
        assert isinstance(mgr._toasts[a.id], NotificationWhisper)
        assert a.id in mgr._toasts
        assert b.id not in mgr._toasts
        assert c.id not in mgr._toasts

        mgr._toasts[a.id].dismiss("timeout")
        assert a.id not in mgr._toasts
        assert b.id in mgr._toasts
        assert c.id not in mgr._toasts
        assert isinstance(mgr._toasts[b.id], NotificationWhisper)
        assert mgr._toasts[b.id].snapshot.body == "intermedio"
        mgr._toasts[b.id].dismiss("timeout")
        assert c.id in mgr._toasts
        assert isinstance(mgr._toasts[c.id], NotificationWhisper)
        assert mgr._toasts[c.id].snapshot.body == "ultimo mensaje"

        mgr.set_fullscreen(False)
        assert mgr.fullscreen is False
        assert mgr.visible_count == 1
        assert isinstance(mgr._toasts[c.id], NotificationToast)
        assert mgr._layer.placement == "bell"

        restored = _add(service._store, summary="Back to card")
        mgr.enqueue(restored)
        assert isinstance(mgr._toasts[restored.id], NotificationToast)

        mgr.destroy()
        service.close()


def test_active_window_true_fullscreen_not_maximize_consume() -> None:
    true_fullscreen = ActiveWindow(
        address="0x1",
        app_class="firefox",
        application_name="Firefox",
        title="YouTube",
        icon="firefox",
        fullscreen=1,
        maximized=0,
    )
    maximize_consume = ActiveWindow(
        address="0x2",
        app_class="firefox",
        application_name="Firefox",
        title="YouTube",
        icon="firefox",
        fullscreen=1,
        maximized=1,
    )

    assert true_fullscreen.is_fullscreen is True
    assert maximize_consume.is_fullscreen is False


if __name__ == "__main__":
    test_parse_notification_actions()
    test_urgency_from_hints_defaults_to_normal()
    test_store_add_dismiss_and_unread_count()
    test_store_expire_keeps_history()
    test_store_mark_read_decreases_unread()
    test_store_ten_notifications_unread_count()
    test_store_expire_does_not_mark_read()
    test_persistence_preserves_unread_after_expire()
    test_toast_queue_respects_max_visible()
    test_toast_queue_fifo_promotion_on_release()
    test_toast_queue_clear_drops_pending_without_losing_ids()
    test_toast_queue_does_not_duplicate_tracked_ids()
    test_toast_queue_replace_pending_keeps_latest()
    test_format_whisper_chip_text_includes_body_snippet()
    test_service_expire_keeps_unread_count()
    test_store_replace_by_id()
    test_store_mark_all_read()
    test_store_invoke_action_tracking()
    test_trim_history_prefers_active_items()
    test_persistence_roundtrip()
    test_post_assistant_sets_kind_and_skips_normal_fields()
    test_assistant_kind_persists_in_history()
    test_assistant_geometry_differs_from_toast()
    test_dbus_notify_dismiss_and_action()
    test_service_timeout_expires_but_keeps_history()
    test_toast_timeout_flow_expires_without_mark_read()
    test_toast_click_flow_marks_read_without_actions()
    test_popup_open_clears_queue_without_touching_history()
    test_notification_app_key_uses_stable_app_name()
    test_activate_notification_sender_focuses_existing_window()
    test_activate_notification_sender_activates_when_no_window()
    test_service_should_play_sound_respects_muted_apps()
    test_sound_muted_apps_persist_after_restart()
    test_muted_app_still_records_notification_history()
    test_blocked_app_does_not_record_or_emit()
    test_blocked_apps_persist_after_restart()
    test_toast_manager_lifecycle()
    test_toast_manager_fullscreen_uses_whisper()
    print("notification safe tests OK")


def test_small_talk_is_not_history_and_an_empty_bell_is_announced(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import Mock, patch

    from shell.controllers import notifications as controlador
    from shell.servicios.notificaciones.notifications import NOTIFICATIONS_FOUND_EMPTY

    bus = EventBus()
    service = NotificationService(bus, history_path=tmp_path / "state.json")
    vacias = Mock()
    bus.subscribe(NOTIFICATIONS_FOUND_EMPTY, vacias)
    qt = Mock(enabled=True, is_visible=False)
    widget = SimpleNamespace(_shell_window=SimpleNamespace(qt_center=qt), _service=service, _anchor=None, _event_bus=bus,
                             _clear_presentations=lambda: None)
    try:
        with patch.object(controlador, "anchor_button_geometry", return_value=None):
            service.post_assistant(body="Un chiste", urgency=0)
            assert service.history_snapshots == ()
            controlador.NotificationsController.toggle_popup(widget)
            assert vacias.call_count == 1
            service.post_assistant(body="¿Abro esto?", urgency=0, actions=(("si", "Sí"), ("no", "No")))
            service.post_assistant(body="Un aviso")
            assert len(service.history_snapshots) == 2
            controlador.NotificationsController.toggle_popup(widget)
            qt.is_visible, qt.current_view = True, "notifications"
            controlador.NotificationsController.toggle_popup(widget)  # cerrarla no cuenta
        assert vacias.call_count == 1
    finally:
        service.close()

