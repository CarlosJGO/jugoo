"""GTK-side controller: socket server + process lifecycle + service handlers."""

from __future__ import annotations

from typing import Any, Callable

from ...eventbus import EventBus
from ...identity import project_root
from ...servicios.aplicaciones.applications import (
    APP_FAVORITE_TOGGLE_REQUESTED,
    APP_IGNORE_TOGGLE_REQUESTED,
    APP_PIN_TOGGLE_REQUESTED,
    APPLICATIONS_CHANGED,
    ApplicationsService,
)
from ...servicios.bluetooth.bluetooth import BLUETOOTH_CHANGED
from ...servicios.notificaciones.notifications import (
    NOTIFICATIONS_BLOCKED_CHANGED,
    NOTIFICATIONS_CHANGED,
    NOTIFICATIONS_PAUSED_CHANGED,
    NOTIFICATIONS_SOUND_MUTE_CHANGED,
    NotificationService,
)
from ...servicios.portapapeles.servicio import CLIPBOARD_CHANGED, ClipboardService
from ...servicios.red.network import NETWORK_CHANGED
from ...settings.manager import SETTINGS_CHANGED, SettingsManager
from ...ui.theme import THEME_CHANGED
from ..bridge.protocol import PANEL_VIEWS, POPUP_VIEWS, Message
from ..bridge.serialize import (
    serialize_apps_snapshot,
    serialize_clipboard_snapshot,
    serialize_emoji_snapshot,
    serialize_notification,
    serialize_app_rules,
    serialize_notifications_snapshot,
    serialize_settings_catalog,
    serialize_theme_tokens,
    serialize_user_profile,
)
from .process import ensure_qt_center, pid_alive, read_pid, stop_qt_center
from .server import BridgeServer

try:
    from gi.repository import GLib
except ImportError:  # pragma: no cover — host always has GI in the shell
    GLib = None  # type: ignore[assignment]

_SHOW_RETRY_MS = 50
_SHOW_RETRY_MAX = 40
_NOTIFICATIONS_PUSH_COALESCE_MS = 40


class QtCenterHost:
    """Owns the bridge server and routes launcher/settings/clipboard into Qt."""

    def __init__(
        self,
        event_bus: EventBus,
        applications: ApplicationsService,
        settings_manager: SettingsManager,
        *,
        network=None,
        bluetooth=None,
        on_power_action=None,
        clipboard: ClipboardService | None = None,
        on_clipboard_select: Callable[[str], None] | None = None,
        on_clipboard_prepare: Callable[[], None] | None = None,
        on_emoji_select: Callable[[str], None] | None = None,
        on_emoji_prepare: Callable[[], None] | None = None,
        emoji_catalog: Callable[[], tuple[Any, ...]] | None = None,
        emoji_recent: Callable[[], tuple[Any, ...]] | None = None,
        notifications: NotificationService | None = None,
        toast_manager: Any = None,
        on_notification_activate: Callable[[Any], None] | None = None,
        on_notification_app_blocked: Callable[[str], None] | None = None,
        enabled: bool = False,
        theme_colors: Callable[[], dict[str, str]] | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._applications = applications
        self._settings = settings_manager
        self._clipboard = clipboard
        self._on_clipboard_select = on_clipboard_select
        self._on_clipboard_prepare = on_clipboard_prepare
        self._on_emoji_select = on_emoji_select
        self._on_emoji_prepare = on_emoji_prepare
        self._emoji_catalog = emoji_catalog
        self._emoji_recent = emoji_recent
        self._notifications = notifications
        self._toast_manager = toast_manager
        self._on_notification_activate = on_notification_activate
        self._on_notification_app_blocked = on_notification_app_blocked
        self._enabled = enabled
        self._theme_colors = theme_colors or _default_theme_colors
        self._visible = False
        self._current_view = "search"
        self._pending_show: dict[str, Any] | None = None
        self._show_generation = 0
        self._restarted_for_show = False
        self._system_stats = None
        self._format_capacity = None
        self._notifications_push_source = 0
        self._theme_push_source = 0
        self._open_group_ids: tuple[int, ...] = ()
        self._notifications_anchor: dict[str, Any] | None = None
        self._network_anchor: dict[str, Any] = {}
        self._bluetooth_anchor: dict[str, Any] = {}
        self._power_anchor: dict[str, Any] = {}
        self._tasks_anchor: dict[str, Any] = {}
        self.tasks = None  # QtTasksPanel, bound by the shell (needs the task services)
        self._weather_anchor: dict[str, Any] = {}
        self.crono = None  # QtCronoWindow, bound by the shell (needs notifications)
        self.orbit = None  # QtOrbita, bound by the shell (needs Hyprland)
        self.shot = None  # QtCaptura, bound by the shell (needs notifications)
        self.weather = None  # QtWeatherPanel, bound by the shell (needs ServicioClima)
        # The popups (host/popups.py), bound by the shell.
        self.clock = self.memory = self.pinned = self.ask = self.media = self.workspace = None
        self.assistant = None  # QtAssistant, bound by the shell (needs notifications)
        self._native_dialog_open = False
        self._outside_dismiss_epoch = 0
        self._volume_osd_payload: dict[str, Any] = {"visible": False}
        self._server = BridgeServer(
            handler=self._handle,
            on_main=self._dispatch_main,
        )
        from .notes import QtNotesPanel
        self.notes = QtNotesPanel(self)
        from .radial import QtRadialLauncher
        self.radial = QtRadialLauncher(self)
        from .network import QtNetworkPanel
        self.network = QtNetworkPanel(self, network)
        if network is not None:
            self._event_bus.subscribe(NETWORK_CHANGED, self.network.changed)
        from .sddm import QtSddmActions
        self.sddm = QtSddmActions(self, settings_manager)
        from .power import QtPowerMenu
        self.power = QtPowerMenu(self, on_power_action)
        from .bluetooth import QtBluetoothPanel
        self.bluetooth = QtBluetoothPanel(self, bluetooth)
        if bluetooth is not None:
            self._event_bus.subscribe(BLUETOOTH_CHANGED, self.bluetooth.changed)
        self._event_bus.subscribe(THEME_CHANGED, self._on_theme_changed)
        self._event_bus.subscribe(APPLICATIONS_CHANGED, self._on_apps_changed)
        self._event_bus.subscribe(SETTINGS_CHANGED, self._on_settings_changed)
        if clipboard is not None:
            self._event_bus.subscribe(CLIPBOARD_CHANGED, self._on_clipboard_changed)
        if notifications is not None:
            self._event_bus.subscribe(NOTIFICATIONS_CHANGED, self._on_notifications_changed)
            self._event_bus.subscribe(
                NOTIFICATIONS_PAUSED_CHANGED, self._on_notifications_changed
            )
            self._event_bus.subscribe(
                NOTIFICATIONS_SOUND_MUTE_CHANGED, self._on_app_rules_changed
            )
            self._event_bus.subscribe(
                NOTIFICATIONS_BLOCKED_CHANGED, self._on_app_rules_changed
            )

    @property
    def enabled(self) -> bool:
        return self._enabled

    def start_if_needed(self) -> None:
        if self._enabled and not self._server.client_count:
            ensure_qt_center(root=project_root())

    @property
    def current_view(self) -> str:
        return self._current_view

    @property
    def is_visible(self) -> bool:
        return self._visible and self._server.client_count > 0

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        if not self._enabled:
            self.hide()
            return
        # Warm the Qt process so the first/next open is not a cold PyQt+QML spawn.
        ensure_qt_center(root=project_root())

    def start(self) -> None:
        self._server.start()
        if self._enabled:
            # Always respawn so QML/protocol cutovers (e.g. ClipboardWindow) are
            # not stuck on a pre-migration singleton that still holds the pid file.
            stop_qt_center()
            ensure_qt_center(root=project_root())

    def close(self) -> None:
        if getattr(self, "notes", None):
            self.notes.close()
        if getattr(self, "bluetooth", None) is not None:
            self.bluetooth.close()
            self._event_bus.unsubscribe(BLUETOOTH_CHANGED, self.bluetooth.changed)
        if getattr(self, "network", None) is not None:
            self._event_bus.unsubscribe(NETWORK_CHANGED, self.network.changed)
        if getattr(self, "radial", None) is not None:
            self.radial.shutdown()
        if getattr(self, "_theme_push_source", 0) and GLib is not None:
            GLib.source_remove(self._theme_push_source)
            self._theme_push_source = 0
        self._event_bus.unsubscribe(THEME_CHANGED, self._on_theme_changed)
        self._event_bus.unsubscribe(APPLICATIONS_CHANGED, self._on_apps_changed)
        self._event_bus.unsubscribe(SETTINGS_CHANGED, self._on_settings_changed)
        if self._clipboard is not None:
            self._event_bus.unsubscribe(CLIPBOARD_CHANGED, self._on_clipboard_changed)
        if self._notifications is not None:
            self._event_bus.unsubscribe(
                NOTIFICATIONS_CHANGED, self._on_notifications_changed
            )
            self._event_bus.unsubscribe(
                NOTIFICATIONS_PAUSED_CHANGED, self._on_notifications_changed
            )
            self._event_bus.unsubscribe(
                NOTIFICATIONS_SOUND_MUTE_CHANGED, self._on_app_rules_changed
            )
            self._event_bus.unsubscribe(
                NOTIFICATIONS_BLOCKED_CHANGED, self._on_app_rules_changed
            )
        if self._notifications_push_source and GLib is not None:
            GLib.source_remove(self._notifications_push_source)
            self._notifications_push_source = 0
        try:
            self._server.broadcast(Message(op="quit", payload={"reason": "host_close"}))
        except Exception:  # noqa: BLE001
            pass
        self._server.stop()
        stop_qt_center()

    def showing(self, view: str) -> bool:
        # Only treat as open when we have a live bridge client. A stale _visible
        # (Esc hid UI but hide IPC failed) would otherwise call hide forever.
        return bool(self._visible and self._server.client_count > 0 and self._current_view == view)

    def toggle(
        self,
        *,
        view: str = "search",
        category: str | None = None,
        anchor: dict[str, Any] | None = None,
    ) -> None:
        if self.showing(view):
            self.hide()
            return
        self._visible = False
        self.show(view=view, category=category, anchor=anchor)

    def show(
        self,
        *,
        view: str = "search",
        category: str | None = None,
        anchor: dict[str, Any] | None = None,
    ) -> None:
        if not self._enabled:
            return
        if getattr(self, "radial", None) is not None:
            self.radial.close(immediate=True)
        if view == "clipboard" and self._on_clipboard_prepare is not None:
            self._on_clipboard_prepare()
        if view == "emoji" and self._on_emoji_prepare is not None:
            self._on_emoji_prepare()
        if view == "search":
            self._schedule_apps_refresh()
        if view == "notes":
            self.notes.service.submit("refresh")
        if view == "power":
            self._power_anchor = dict(anchor or {})
            self.power.reset()
        if view == "bluetooth":
            self._bluetooth_anchor = dict(anchor or {})
        if view == "tasks":
            if self.tasks is None:
                return
            self._tasks_anchor = dict(anchor or {})
        if view == "weather":
            if self.weather is None:
                return
            self._weather_anchor = dict(anchor or {})
        if view in POPUP_VIEWS:
            if getattr(self, view) is None:
                return
            setattr(self, f"_{view}_anchor", dict(anchor or {}))
        if view == "network":
            self._network_anchor = dict(anchor or {})
            if self.network.service is not None:
                from ...servicios.red.network import wifi_scan_allowed
                if wifi_scan_allowed(self.network.service.snapshot):
                    self.network.service.request_wifi_scan()
        payload: dict[str, Any] = {"view": view}
        if category:
            payload["category"] = category
        if anchor:
            payload["anchor"] = dict(anchor)
        self._notifications_anchor = dict(anchor) if view == "notifications" and anchor else None
        self._current_view = view
        self._pending_show = payload
        self._show_generation += 1
        self._restarted_for_show = False
        generation = self._show_generation
        ensure_qt_center(root=project_root())
        self._deliver_show(payload, generation, attempt=0)

    def hide(self, *, animate: bool = True) -> None:
        self._pending_show = None
        self._show_generation += 1
        self._visible = False
        self._open_group_ids = ()
        self._notifications_anchor = None
        if self._notifications is not None:
            self._notifications.resume_expirations()
        if not self._server.client_count:
            return
        from ...ui.theme import active_theme

        theme = active_theme()
        motion_enabled = theme is None or theme.animation.enabled

        # QML plays the way out of each window (qml/stage).
        self._server.broadcast(Message(op="hide", payload={"immediate": not animate or not motion_enabled}))

    def _visible_card_titles(self) -> tuple[str, ...]:
        from ...identity import (TITLE_QT_CENTER, TITLE_QT_CLIPBOARD, TITLE_QT_EMOJI,
                                 TITLE_QT_NOTIFICATIONS, TITLE_QT_NOTIFICATION_DECK)

        if self._current_view in {"steam", "notes"}:
            return ()  # Fullscreen layers: they see clicks outside by themselves.
        if self._current_view in POPUP_VIEWS:
            return ()  # Only known by the geometry of their panel.
        if self._current_view == "notifications":
            return (TITLE_QT_NOTIFICATIONS, TITLE_QT_NOTIFICATION_DECK) if self._open_group_ids else (TITLE_QT_NOTIFICATIONS,)
        if self._current_view == "power":
            from ...identity import TITLE_QT_POWER
            return (TITLE_QT_POWER,)
        if self._current_view == "bluetooth":
            from ...identity import TITLE_QT_BLUETOOTH
            return (TITLE_QT_BLUETOOTH,)
        if self._current_view == "network":
            from ...identity import TITLE_QT_NETWORK
            return (TITLE_QT_NETWORK,)
        if self._current_view == "tasks":
            from ...identity import TITLE_QT_TASKS
            return (TITLE_QT_TASKS,)
        if self._current_view == "weather":
            from ...identity import TITLE_QT_WEATHER
            return (TITLE_QT_WEATHER,)
        if self._current_view == "clipboard":
            return (TITLE_QT_CLIPBOARD,)
        if self._current_view == "emoji":
            return (TITLE_QT_EMOJI,)
        return (TITLE_QT_CENTER,)

    def dismiss_notifications_outside(self) -> None:
        """Compatibility alias for the shared Qt outside-click handler."""
        self.dismiss_outside()

    def _bar_button(self, view: str) -> tuple | None:
        """Where the bar button of a window without anchor is, in global px."""
        anchors = getattr(getattr(self, "bar", None), "_anchors", {})
        return getattr(anchors.get(view), "_jugoo_qt_geometry", None)

    def dismiss_outside(self) -> None:
        """Probe compositor geometry off-thread for every visible Qt picker."""
        if self._current_view in {"steam", "notes"}:
            return  # The fullscreen layer handles backdrop clicks directly.
        if not self.is_visible or getattr(self, "_native_dialog_open", False):
            return
        from threading import Thread
        from ...window_identity import hyprland_cursor_position

        generation = self._show_generation
        epoch = getattr(self, "_outside_dismiss_epoch", 0)
        view = self._current_view
        titles = self._visible_card_titles()
        anchor = dict((getattr(self, "_" + view + "_anchor", None) if view in PANEL_VIEWS else self._notifications_anchor) or {})
        deck_open = bool(self._open_group_ids)

        def probe() -> None:
            point = hyprland_cursor_position()
            if point is None:
                return
            # The button that opened it closes it: closing here too would open it again.
            button = self._bar_button(view)
            if button and button[0] <= point[0] < button[0] + button[2] and button[1] <= point[1] < button[1] + button[3]:
                return
            if view == "notifications":
                if notification_point_inside(point, anchor, deck_open):
                    return
            else:
                if view in PANEL_VIEWS and (anchor.get("x", 0) <= point[0] < anchor.get("x", 0) + anchor.get("width", 0)
                        and anchor.get("y", 0) <= point[1] < anchor.get("y", 0) + anchor.get("height", 0)):
                    return
                from ...identity import qt_compositor_title
                from ...ui.disintegrate_hide import _client_global_rect
                panel = getattr(self, view, None) if view in PANEL_VIEWS else None
                if panel is not None and panel.geometry:
                    rects = [tuple(panel.geometry[key] for key in ("x", "y", "width", "height"))]
                else:
                    rects = [_client_global_rect(qt_compositor_title(title))
                             or _client_global_rect(title) for title in titles]
                # Missing geometry during map/unmap is not an outside click.
                if not rects or any(rect is None for rect in rects):
                    return
                if any(x <= point[0] < x + width and y <= point[1] < y + height
                       for x, y, width, height in rects):
                    return

            def finish() -> bool:
                if (generation == self._show_generation and self._visible
                    and view == self._current_view
                    and epoch == getattr(self, "_outside_dismiss_epoch", 0)
                    and not getattr(self, "_native_dialog_open", False)):
                    self.hide()
                return False

            self._dispatch_main(finish)

        Thread(target=probe, name="qt-popup-outside", daemon=True).start()

    def _deliver_show(
        self,
        payload: dict[str, Any],
        generation: int,
        *,
        attempt: int,
    ) -> None:
        if generation != self._show_generation:
            return
        if self._server.client_count:
            view = str(payload.get("view") or "search")
            # Spawn rules must land before the Qt toplevel maps.
            if view == "notifications":
                self._place_notifications_popup(payload.get("anchor"))
                if self._notifications_anchor:
                    payload["anchor"] = dict(self._notifications_anchor)
            if view in PANEL_VIEWS:
                panel = getattr(self, view)
                payload["anchor"] = panel.place(payload.get("anchor"))
                op = "popup.changed" if view in POPUP_VIEWS else view + ".changed"
                self._server.broadcast(Message(op=op, payload=panel.snapshot()))
            if view == "notes":
                self._server.broadcast(Message(op="notes.changed", payload=self.notes.snapshot()))
            if view == "steam":
                self._server.broadcast(Message(op="steam.changed", payload=self.steam.snapshot()))
            self._server.broadcast(Message(op="show", payload=payload))
            self._visible = True
            self._current_view = view
            if self._pending_show == payload:
                self._pending_show = None
            return

        # Stale singleton: PID alive but no socket client — restart once.
        if attempt >= 8 and not self._restarted_for_show:
            pid = read_pid()
            if pid is not None and pid_alive(pid) and self._server.client_count == 0:
                self._restarted_for_show = True
                stop_qt_center()
                ensure_qt_center(root=project_root())
                self._arm_show_retry(payload, generation, attempt=0)
                return

        if attempt >= _SHOW_RETRY_MAX:
            print(
                "Jugoo qt-center: no client connected after show; menu may need a restart",
                flush=True,
            )
            return

        self._arm_show_retry(payload, generation, attempt=attempt + 1)

    def _arm_show_retry(
        self,
        payload: dict[str, Any],
        generation: int,
        *,
        attempt: int,
    ) -> None:
        if GLib is None:
            return

        def tick() -> bool:
            self._deliver_show(payload, generation, attempt=attempt)
            return False

        GLib.timeout_add(_SHOW_RETRY_MS, tick)

    def _dispatch_main(self, callback: Callable[[], bool | None]) -> None:
        if GLib is None:
            callback()
            return
        GLib.idle_add(callback)

    def _handle(self, message: Message) -> dict[str, Any] | None:
        op = message.op
        payload = message.payload or {}

        if op == "panel.resize":
            from .panel_geometry import resize_control_panel
            return resize_control_panel(self, payload)

        if op == "notes.snapshot":
            return self.notes.snapshot()
        if op == "notes.action":
            return self.notes.handle(payload)
        if op == "steam.snapshot":
            return self.steam.snapshot()
        if op == "steam.action":
            return self.steam.handle(payload)

        if op == "tasks.snapshot":
            return self.tasks.snapshot() if self.tasks is not None else {}
        if op == "tasks.action":
            if self.tasks is None:
                return {"ok": False, "error": "Tareas no disponibles"}
            return self.tasks.handle(payload)

        if op == "weather.snapshot":
            return self.weather.snapshot() if self.weather is not None else {}
        if op == "weather.action":
            if self.weather is None:
                return {"ok": False, "error": "Clima no disponible"}
            return self.weather.handle(payload)

        if op == "popup.action":
            popup = getattr(self, payload["view"])
            return popup.handle(payload) if popup is not None else {"ok": False, "error": "No disponible"}

        if op == "crono.watch":
            if self.crono is not None:
                self.crono.watching = payload["on"]
            return {"ok": True}
        if op == "crono.finished":
            return self.crono.handle(payload) if self.crono is not None else {"ok": False}

        if op == "shot.event":
            return self.shot.handle(payload) if self.shot is not None else {"ok": False}

        if op == "orbit.event":
            return self.orbit.handle(payload) if self.orbit is not None else {"ok": False}

        if op == "power.snapshot":
            return self.power.snapshot()
        if op == "power.event":
            return self.power.handle(payload)

        if op == "bluetooth.snapshot":
            return self.bluetooth.snapshot()
        if op == "bluetooth.action":
            return self.bluetooth.handle(payload)

        if op == "network.snapshot":
            return self.network.snapshot()
        if op == "network.action":
            return self.network.handle(payload)

        if op == "bar.snapshot":
            bar = getattr(self, "bar", None)
            return bar.inspect() if bar else {"enabled": False}

        if op == "bar.event":
            bar = getattr(self, "bar", None)
            return bar.handle(payload) if bar else {"ok": False}

        if op == "radial.event":
            return self.radial.handle(payload)

        if op == "hello":
            if getattr(self, "shot", None) is not None:
                self.shot.reset()
            if getattr(self, "orbit", None) is not None:
                self.orbit.reset()
            state = self._full_state()
            if self._pending_show is not None:
                pending = dict(self._pending_show)
                state["pending_show"] = pending
                self._visible = True
                self._current_view = str(pending.get("view") or "search")
                self._pending_show = None
                if self._current_view == "notifications":
                    self._place_notifications_popup(pending.get("anchor"))
                if self._current_view in PANEL_VIEWS:
                    pending["anchor"] = getattr(self, self._current_view).place(pending.get("anchor"))
            elif self._visible:
                state["pending_show"] = {"view": self._current_view}
                if self._current_view in PANEL_VIEWS:
                    state["pending_show"]["anchor"] = getattr(self, self._current_view).place(getattr(self, "_" + self._current_view + "_anchor"))
            return {"op": "hello.ok", **state}

        if op == "ping":
            return {"op": "pong"}

        if op == "show":
            self._visible = True
            self._current_view = str(payload.get("view") or self._current_view)
            return {"ok": True, "visible": True}

        if op == "hide":
            self.hide()
            return {"ok": True, "visible": False}

        if op == "quit":
            self._visible = False
            return {"ok": True}

        if op == "apps.snapshot":
            query = str(payload.get("query") or "")
            return serialize_apps_snapshot(self._applications.snapshot, query=query)

        if op == "search.open_folder":
            from ...servicios.busqueda.gestor_archivos import abrir_carpeta

            error = abrir_carpeta(str(payload["path"]))
            return {"ok": not error, "error": error}

        if op == "search.copy":
            from ...servicios.portapapeles import copy_text

            return {"ok": copy_text(str(payload["text"]))}

        if op == "apps.launch":
            self._applications.launch(str(payload["id"]))
            return {"ok": True}

        if op == "apps.new_instance":
            self._applications.launch_new_instance(str(payload["id"]))
            return {"ok": True}

        if op == "apps.pin":
            self._event_bus.emit(APP_PIN_TOGGLE_REQUESTED, str(payload["id"]))
            return {"ok": True}

        if op == "apps.favorite":
            self._event_bus.emit(APP_FAVORITE_TOGGLE_REQUESTED, str(payload["id"]))
            return {"ok": True}

        if op == "apps.ignore":
            self._event_bus.emit(APP_IGNORE_TOGGLE_REQUESTED, str(payload["id"]))
            return {"ok": True}

        if op == "apps.show_hidden":
            self._applications.set_include_hidden(bool(payload["enabled"]))
            return {"ok": True}

        if op == "apps.show_ignored":
            self._applications.set_include_ignored(bool(payload["enabled"]))
            return {"ok": True}

        if op == "settings.catalog":
            catalog = _available_settings(self._settings.catalog())
            return serialize_settings_catalog(
                catalog,
                {item.key: self._settings.get(item.key) for item in catalog},
                choices_for=getattr(self._settings, "choices_for", None),
            )

        if op == "settings.get_all":
            return {
                "values": {
                    item.key: self._settings.get(item.key) for item in self._settings.catalog()
                }
            }

        if op == "settings.set":
            key = str(payload["key"])
            value = payload["value"]
            changed = self._settings.set(key, value)
            return {"ok": True, "changed": changed, "value": self._settings.get(key)}

        if op == "settings.veto_cat":
            return {
                "ok": self._settings.veto_cat(str(payload["name"])),
                "choices": [{"value": value, "label": label}
                            for value, label in self._settings.choices_for("barra.keyboard_cat_style")],
            }

        if op == "settings.keyboard_access":
            return self._grant_keyboard_access()

        if op == "settings.pick_image":
            return self._pick_image(str(payload["key"]), str(payload.get("title") or ""))

        if op == "settings.pick_sound":
            return self._pick_sound(str(payload["key"]), str(payload.get("title") or ""))

        if op == "settings.preview_sound":
            return self._preview_sound(str(payload["key"]))

        if op == "night_mode.status":
            ok, message = self._settings.night_mode.status_text()
            return {"ok": ok, "message": message}

        if op == "sddm.action":
            return self.sddm.run(str(payload["kind"]))

        if op == "settings.pick_file":
            return self._pick_file(str(payload.get("title") or ""))

        if op == "shortcuts.snapshot":
            from ...servicios.atajos.manager import list_user_app_shortcuts
            from ...servicios.atajos.registry import ShortcutRegistry

            snapshot = ShortcutRegistry().load()
            return {
                "shortcuts": [
                    item.to_dict() | {"keys_display": item.keys_display, "target": item.target_label}
                    for item in list_user_app_shortcuts()
                ],
                "active_binds": _active_binds_payload(snapshot.entries),
            }

        if op == "shortcuts.describe":
            from ...servicios.atajos import descripciones

            try:
                descripciones.guardar(str(payload["signature"]), str(payload.get("description") or ""))
            except (OSError, ValueError) as error:
                return {"ok": False, "error": str(error)}
            return {"ok": True}

        if op in {"shortcuts.add", "shortcuts.update", "shortcuts.remove"}:
            return self._edit_shortcut(op, payload)

        if op == "desktop_wallpaper.apply":
            from ...servicios.escritorio.wallpaper import apply_desktop_wallpaper

            return apply_desktop_wallpaper(str(payload.get("path") or ""))

        if op == "monitors.snapshot":
            from ...servicios.pantalla.monitores import monitors_snapshot

            return monitors_snapshot()

        if op == "monitors.set":
            from ...servicios.pantalla.monitores import MonitorRuleError, set_monitor_rule

            try:
                set_monitor_rule(
                    str(payload.get("name") or ""),
                    str(payload.get("mode") or "auto"),
                    str(payload.get("scale") or "auto"),
                )
            except (MonitorRuleError, OSError) as error:
                return {"ok": False, "error": str(error)}
            return {"ok": True}

        if op in {"monitors.disable", "monitors.enable", "monitors.confirm", "monitors.revert"}:
            from ...servicios.pantalla import monitores

            try:
                if op == "monitors.disable":
                    return {"ok": True} | monitores.start_disable_trial(payload["name"])
                if op == "monitors.enable":
                    monitores.set_monitor_disabled(payload["name"], False)
                elif op == "monitors.confirm":
                    monitores.confirm_disable_trial(payload["token"])
                else:
                    monitores.revert_disable_trial(payload["token"])
            except (monitores.MonitorRuleError, OSError) as error:
                return {"ok": False, "error": str(error)}
            return {"ok": True}

        if op == "wallpaper.preview":
            return self._wallpaper_preview(
                str(payload.get("mode") or "random"),
                str(payload.get("path") or ""),
            )

        if op == "theme.snapshot":
            return self._theme_payload()

        if op == "profile.snapshot":
            return self._profile_payload()

        if op == "clipboard.snapshot":
            return self._clipboard_payload()

        if op == "clipboard.select":
            entry_id = str(payload["id"])
            # Paste must reach the remembered target immediately.
            self.hide(animate=False)
            if self._on_clipboard_select is not None:
                self._on_clipboard_select(entry_id)
            return {"ok": True}

        if op == "emoji.snapshot":
            return self._emoji_payload()

        if op == "emoji.select":
            glyph = str(payload["glyph"])
            self.hide(animate=False)
            if self._on_emoji_select is not None:
                self._on_emoji_select(glyph)
            return {"ok": True}

        if op == "notifications.toast_event":
            if self.assistant is not None and self.assistant.handle_event(payload):
                return {"ok": True}
            if self._toast_manager is not None:
                self._toast_manager.handle_event(payload)
            return {"ok": True}

        if op == "notifications.resize":
            if self._notifications_anchor and self._current_view == "notifications":
                height = max(110, min(540, int(payload["height"])))
                if self._notifications_anchor.get("popup_height") != height:
                    self._notifications_anchor["popup_height"] = height
                    self._place_notifications_popup_window(preserve_entry=False)
                    if self._open_group_ids:
                        self._place_notification_deck_window(preserve_entry=False)
            return {"ok": True}

        if op == "notifications.snapshot":
            return self._notifications_payload()

        if op == "notifications.app_rules":
            return self._app_rules_payload()

        if op == "notifications.mark_read":
            if self._notifications is not None:
                self._notifications.mark_read(int(payload["id"]))
            return {"ok": True}

        if op == "notifications.mark_all_read":
            if self._notifications is not None:
                self._notifications.mark_all_read()
            return {"ok": True}

        if op == "notifications.dismiss":
            if self._notifications is not None:
                self._notifications.dismiss(int(payload["id"]))
            return {"ok": True}

        if op == "notifications.dismiss_many":
            if self._notifications is not None:
                self._notifications.dismiss_many(int(item) for item in payload["ids"])
            return {"ok": True}

        if op == "notifications.clear_all":
            if self._notifications is not None:
                self._notifications.dismiss_all()
            self._open_group_ids = ()
            self._push_group_closed()
            return {"ok": True}

        if op == "notifications.invoke":
            note_id = int(payload["id"])
            action = str(payload["action"])
            activate = payload.get("activate")
            if activate is None:
                activate = action == "default"
            snapshot = None
            if self._notifications is not None:
                snapshot = self._notifications.get(note_id)
                if snapshot is not None:
                    keys = {item.key for item in snapshot.actions}
                    if action in keys:
                        self._notifications.invoke_action(note_id, action)
                    else:
                        self._notifications.mark_read(note_id)
            if (
                bool(activate)
                and snapshot is not None
                and self._on_notification_activate is not None
            ):
                self._on_notification_activate(snapshot)
            return {"ok": True}

        if op == "notifications.toggle_paused":
            if self._notifications is not None:
                self._notifications.toggle_paused()
            return {"ok": True, "paused": bool(getattr(self._notifications, "paused", False))}

        if op == "notifications.toggle_app_mute":
            muted = False
            if self._notifications is not None:
                muted = bool(
                    self._notifications.toggle_app_sound_muted(str(payload["app_key"]))
                )
            return {"ok": True, "muted": muted}

        if op == "notifications.toggle_app_blocked":
            blocked = False
            app_key = str(payload["app_key"])
            if self._notifications is not None:
                blocked = bool(self._notifications.toggle_app_blocked(app_key))
            if blocked and self._on_notification_app_blocked is not None:
                self._on_notification_app_blocked(app_key)
            return {"ok": True, "blocked": blocked}

        if op == "notifications.open_group":
            return self._open_notification_group(
                [int(item) for item in payload["ids"]]
            )

        if op == "notifications.close_group":
            self._open_group_ids = ()
            self._push_group_closed()
            return {"ok": True}

        if op == "notifications.hover":
            if self._notifications is not None:
                if bool(payload["inside"]):
                    self._notifications.hold_expirations()
                else:
                    self._notifications.resume_expirations()
            return {"ok": True}

        return {"ok": True}

    def _clipboard_payload(self) -> dict[str, Any]:
        if self._clipboard is None:
            return {"entries": [], "count": 0}
        return serialize_clipboard_snapshot(
            self._clipboard.entries,
            resolve_image=self._clipboard.image_absolute_path,
        )

    def _emoji_payload(self) -> dict[str, Any]:
        from ...config import EMOJI_PICKER_COLUMNS

        catalog = self._emoji_catalog() if self._emoji_catalog is not None else ()
        recent = self._emoji_recent() if self._emoji_recent is not None else ()
        return serialize_emoji_snapshot(
            catalog,
            recent,
            columns=EMOJI_PICKER_COLUMNS,
        )

    def _native_entry_enabled(self) -> bool:
        from ...ui.theme import active_theme
        from ... import config
        theme = active_theme()
        return theme.animation.enabled if theme is not None else config.SHELL_ANIMATIONS_ENABLED

    def publish_volume_osd(self, payload: dict[str, Any]) -> None:
        """The passive layer anchors itself; no xdg spawn, move or resize calls."""
        if not self._enabled:
            return
        self._volume_osd_payload = dict(payload, animations=self._native_entry_enabled())
        if payload.get("visible"):
            self.start_if_needed()
        self._server.broadcast(Message(op="volume.osd", payload=self._volume_osd_payload))

    def publish_assistant(self, payload: dict[str, Any]) -> None:
        if payload["visible"]:
            self.start_if_needed()
        self._server.broadcast(Message(op="assistant.changed", payload=payload))

    def publish_toasts(self, payload: dict[str, Any]) -> None:
        if not self._enabled:
            return
        prepared = self._prepare_toasts(payload)
        if self._server.client_count:
            self._server.broadcast(Message(op="notifications.toasts", payload=prepared))
        elif payload.get("items"):
            ensure_qt_center(root=project_root())

    def _prepare_toasts(self, payload: dict[str, Any]) -> dict[str, Any]:
        if payload.get("whisper"):
            # Layer-shell anchors compact chips directly to the active output.
            # Do not send xdg window resize/move or spawn rules for layers.
            return dict(payload, animations=self._native_entry_enabled())
        if not payload.get("items"):
            return payload
        from ...identity import qt_toast_title, qt_compositor_title
        from ...window_identity import (monitor_containing_point, compute_popup_top_left,
                                        schedule_hyprland_popup_box)
        from ...popup_spawn import publish_absolute_spawn
        from ...config import NOTIFICATION_POPUP_OFFSET, NOTIFICATIONS_WHISPER_TOP_MARGIN

        anchor = payload.get("anchor") or {}
        width = int(payload["width"])
        height = len(payload["items"]) * (int(payload["card_height"]) + 8) - 8
        cx = int(anchor.get("x", 0)) + int(anchor.get("width", 0)) // 2
        bottom = int(anchor.get("y", 0)) + int(anchor.get("height", 0))
        monitor = monitor_containing_point(cx, bottom)
        x, y = compute_popup_top_left(button_center_x=cx, button_bottom=bottom,
                                     popup_width=width, popup_height=height,
                                     offset=NOTIFICATION_POPUP_OFFSET, monitor=monitor)
        if payload.get("whisper") and monitor is not None:
            x = monitor.x + (monitor.width - width) // 2
            y = monitor.y + NOTIFICATIONS_WHISPER_TOP_MARGIN
        card_height = int(payload["card_height"])
        for index, item in enumerate(payload["items"]):
            title = item.get("window_title") or qt_toast_title(int(item["id"]))
            card_y = y + index * (card_height + 8)
            publish_absolute_spawn(title=qt_compositor_title(title),
                                   x=x, y=card_y, width=width, height=card_height,
                                   no_anim=not self._native_entry_enabled())
            schedule_hyprland_popup_box(title, x, card_y, width, card_height,
                                       exact_title=False, preserve_entry=True)
        return payload

    def _notifications_payload(self) -> dict[str, Any]:
        if self._notifications is None:
            return {
                "groups": [],
                "count": 0,
                "unread": 0,
                "paused": False,
                "muted_apps": {},
                "blocked_apps": {},
            }
        return serialize_notifications_snapshot(
            self._notifications.history_snapshots,
            paused=self._notifications.paused,
            muted_apps=self._notifications.sound_muted_apps,
            blocked_apps=self._notifications.blocked_apps,
            unread_count=self._notifications.unread_count,
            default_mode=str(self._settings.get("notificaciones.grouping_mode") or ""),
            exceptions=str(
                self._settings.get("notificaciones.grouping_exceptions") or ""
            ),
        )

    def _place_notifications_popup(self, anchor: object = None) -> None:
        """Pin the Qt notifications window under the bell.

        Same path as GTK bar popups: write ``popup-spawn.json`` with the
        **exact** Hyprland title (including `` — Jugoo Qt Center``) *before*
        map, then retry move by address after map. Does not change Hyprland Lua.
        """
        from ...config import (
            NOTIFICATION_POPUP_MAX_HEIGHT,
            NOTIFICATION_POPUP_OFFSET,
            NOTIFICATION_POPUP_WIDTH,
        )
        from ...window_identity import compute_popup_top_left, monitor_containing_point

        data = anchor if isinstance(anchor, dict) else self._notifications_anchor
        if not isinstance(data, dict):
            return
        try:
            ax = int(data.get("x") or 0)
            ay = int(data.get("y") or 0)
            aw = int(data.get("width") or 0)
            ah = int(data.get("height") or 0)
        except (TypeError, ValueError):
            return
        if aw <= 0 or ah <= 0:
            return
        center_x = ax + aw // 2
        bottom = ay + ah
        monitor = monitor_containing_point(center_x, bottom)
        left, top = compute_popup_top_left(
            button_center_x=center_x,
            button_bottom=bottom,
            popup_width=NOTIFICATION_POPUP_WIDTH,
            popup_height=NOTIFICATION_POPUP_MAX_HEIGHT,
            offset=NOTIFICATION_POPUP_OFFSET,
            monitor=monitor,
        )
        self._notifications_anchor = {
            "x": ax,
            "y": ay,
            "width": aw,
            "height": ah,
            "popup_x": left,
            "popup_y": top,
            "popup_width": NOTIFICATION_POPUP_WIDTH,
            "popup_height": NOTIFICATION_POPUP_MAX_HEIGHT,
        }
        self._place_notifications_popup_window()

    def _place_notifications_popup_window(self, *, preserve_entry: bool = True) -> None:
        """Pin the history popup at ``popup_x`` — never resizes for the deck."""
        from ...config import NOTIFICATION_POPUP_MAX_HEIGHT, NOTIFICATION_POPUP_WIDTH
        from ...identity import TITLE_QT_NOTIFICATIONS, qt_compositor_title
        from ...popup_spawn import publish_absolute_spawn
        from ...window_identity import schedule_hyprland_popup_box

        anchor = self._notifications_anchor or {}
        try:
            left = int(anchor.get("popup_x") or 0)
            top = int(anchor.get("popup_y") or 0)
        except (TypeError, ValueError):
            return
        if not anchor:
            return
        width = NOTIFICATION_POPUP_WIDTH
        height = int(anchor.get("popup_height") or NOTIFICATION_POPUP_MAX_HEIGHT)
        hypr_title = qt_compositor_title(TITLE_QT_NOTIFICATIONS)
        publish_absolute_spawn(
            title=hypr_title,
            x=left,
            y=top,
            width=width,
            height=height,
            no_anim=True,  # it comes out of its bar icon (qml/stage)
        )
        schedule_hyprland_popup_box(
            TITLE_QT_NOTIFICATIONS,
            left,
            top,
            width,
            height,
            exact_title=False,
            preserve_entry=preserve_entry,
        )

    def _place_notification_deck_window(self, *, preserve_entry: bool = True) -> None:
        """Pin the deck toplevel to the left of the history popup."""
        from ...config import NOTIFICATION_POPUP_MAX_HEIGHT
        from ...identity import TITLE_QT_NOTIFICATION_DECK, qt_compositor_title
        from ...popup_spawn import publish_absolute_spawn
        from ...window_identity import schedule_hyprland_popup_box

        anchor = self._notifications_anchor or {}
        try:
            left = int(anchor.get("popup_x") or 0)
            top = int(anchor.get("popup_y") or 0)
        except (TypeError, ValueError):
            return
        if not anchor:
            return
        deck_w, gap = 300, 8
        x = left - deck_w - gap
        height = int(anchor.get("popup_height") or NOTIFICATION_POPUP_MAX_HEIGHT)
        hypr_title = qt_compositor_title(TITLE_QT_NOTIFICATION_DECK)
        publish_absolute_spawn(
            title=hypr_title,
            x=x,
            y=top,
            width=deck_w,
            height=height,
            no_anim=not self._native_entry_enabled(),
        )
        schedule_hyprland_popup_box(
            TITLE_QT_NOTIFICATION_DECK,
            x,
            top,
            deck_w,
            height,
            exact_title=False,
            preserve_entry=preserve_entry,
        )

    def _open_notification_group(self, ids: list[int]) -> dict[str, Any]:
        if self._notifications is None or not ids:
            self._open_group_ids = ()
            self._push_group_closed()
            return {"ok": False, "open": False, "items": [], "ids": []}
        wanted = set(ids)
        items = [
            snapshot
            for snapshot in self._notifications.history_snapshots
            if int(snapshot.id) in wanted and not snapshot.dismissed
        ]
        items.sort(key=lambda item: item.timestamp, reverse=True)
        previous_ids = self._open_group_ids
        self._open_group_ids = tuple(int(item.id) for item in items)
        payload = {
            "ok": True,
            "open": bool(items),
            "ids": list(self._open_group_ids),
            "title": str(items[0].summary or items[0].app_name or "Notificación")
            if items
            else "Notificación",
            "app_name": str(items[0].app_name or "") if items else "",
            "items": [serialize_notification(item) for item in items],
        }
        # History stays put; pin the separate deck window, then push data.
        if self._open_group_ids and not previous_ids:
            self._place_notification_deck_window()
        if self._server.client_count:
            self._server.broadcast(Message(op="notifications.group", payload=payload))
        return payload

    def _push_group_closed(self) -> None:
        # History geometry unchanged; deck QML hides itself after its slide-out.
        if self._server.client_count:
            self._server.broadcast(
                Message(
                    op="notifications.group",
                    payload={
                        "ok": True,
                        "open": False,
                        "ids": [],
                        "items": [],
                        "title": "",
                    },
                )
            )

    def _full_state(self) -> dict[str, Any]:
        return {
            "apps": serialize_apps_snapshot(self._applications.snapshot),
            "settings": serialize_settings_catalog(
                self._settings.catalog(),
                {item.key: self._settings.get(item.key) for item in self._settings.catalog()},
                choices_for=getattr(self._settings, "choices_for", None),
            ),
            "theme": self._theme_payload(),
            "profile": self._profile_payload(),
            "clipboard": self._clipboard_payload(),
            "toasts": self._prepare_toasts(self._toast_manager.payload()) if self._toast_manager else {},
            "notifications": self._notifications_payload(),
            "power": self.power.snapshot() if getattr(self, "power", None) else {},
            "tasks": self.tasks.snapshot() if getattr(self, "tasks", None) else {},
            "weather": self.weather.snapshot() if getattr(self, "weather", None) else {},
            "popup": getattr(self, self._current_view).snapshot() if self._visible and self._current_view in POPUP_VIEWS else {},
            "bluetooth": self.bluetooth.snapshot() if getattr(self, "bluetooth", None) else {},
            "notes": self.notes.snapshot() if getattr(self, "notes", None) else {},
            "steam": self.steam.snapshot() if getattr(self, "steam", None) else {},
            "network": self.network.snapshot() if getattr(self, "network", None) else {},
            "assistant": self.assistant.payload() if getattr(self, "assistant", None) else {"visible": False},
            "volume_osd": getattr(self, "_volume_osd_payload", {"visible": False}),
            "bar": self.bar.snapshot() if getattr(self, "bar", None) else {"enabled": False},
            "bar_menu": self.bar.menu.snapshot() if getattr(self, "bar", None) else {"visible": False},
            "visible": self._visible,
            "radial": self.radial.snapshot() if getattr(self, "radial", None) else {"visible": False},
        }

    def _theme_payload(self, theme=None):
        from ... import config
        from ...ui.theme import active_theme
        theme = theme or active_theme()
        return serialize_theme_tokens(self._theme_colors(), theme=theme,
                                      starfield=config.STARFIELD_ENABLED)

    def _on_theme_changed(self, _theme):
        if not self._server.client_count or getattr(self, "_theme_push_source", 0):
            return
        if GLib is None:
            self._flush_theme()
        else:
            self._theme_push_source = GLib.timeout_add(33, self._flush_theme)

    def _flush_theme(self):
        self._theme_push_source = 0
        if self._server.client_count:
            self._server.broadcast(Message(op="theme.changed", payload=self._theme_payload()))
        return False

    def _profile_payload(self) -> dict[str, Any]:
        if self._system_stats is None:
            from ...servicios.sistema.system import SystemStatsService, format_capacity_bytes

            self._system_stats = SystemStatsService()
            self._format_capacity = format_capacity_bytes
        identity = self._system_stats.identity_summary()
        ram_label = None
        if identity.ram_total_bytes:
            ram_label = self._format_capacity(identity.ram_total_bytes)
        return serialize_user_profile(
            settings_get=self._settings.get,
            hostname=identity.hostname or "",
            cpu_model=identity.cpu_model,
            gpu_name=identity.gpu_name,
            ram_label=ram_label,
        )

    def _wallpaper_preview(self, mode: str, path: str) -> dict[str, Any]:
        from ...servicios.energia.lock_wallpaper import preview_wallpaper_path

        image = preview_wallpaper_path(mode, path)
        if image is None or not image.is_file():
            return {"ok": False, "url": "", "name": "", "path": ""}
        return {
            "ok": True,
            "url": image.resolve().as_uri(),
            "name": image.name,
            "path": str(image),
        }

    def _edit_shortcut(self, op: str, payload: dict[str, Any]) -> dict[str, Any]:
        from ...servicios.atajos.manager import (
            UserAppShortcutError,
            add_user_app_shortcut,
            remove_user_app_shortcut,
            update_user_app_shortcut,
        )

        try:
            if op == "shortcuts.remove":
                if not remove_user_app_shortcut(str(payload.get("id") or "")):
                    raise UserAppShortcutError("Atajo no encontrado.")
                return {"ok": True}
            args = {
                "kind": str(payload.get("kind") or "app"),
                "app_id": str(payload.get("app_id") or ""),
                "app_name": str(payload.get("app_name") or ""),
                "command": str(payload.get("command") or ""),
                "mods": tuple(str(payload.get("mods") or "").split()),
                "key": str(payload.get("key") or ""),
                "description": str(payload.get("description") or ""),
            }
            if op == "shortcuts.add":
                add_user_app_shortcut(**args)
            else:
                update_user_app_shortcut(str(payload.get("id") or ""), **args)
            return {"ok": True}
        except (UserAppShortcutError, OSError, ValueError) as error:
            return {"ok": False, "error": str(error)}

    def _pick_file(self, title: str) -> dict[str, Any]:
        """Any file (scripts, binaries…); returns its path and a command that runs it."""
        from ...servicios.sesion.aplicaciones_inicio import command_for_file
        from ...ui.image_files import choose_file_path

        self._outside_dismiss_epoch = getattr(self, "_outside_dismiss_epoch", 0) + 1
        self._native_dialog_open = True
        try:
            chosen = choose_file_path(None, title=title or "Seleccionar archivo")
        finally:
            self._native_dialog_open = False
            self._outside_dismiss_epoch += 1
        if chosen is None:
            return {"ok": False, "cancelled": True}
        return {"ok": True, "path": str(chosen), "name": chosen.name, "command": command_for_file(chosen)}

    def _pick_sound(self, key: str, title: str) -> dict[str, Any]:
        from ...ui.image_files import choose_audio_path

        self._outside_dismiss_epoch = getattr(self, "_outside_dismiss_epoch", 0) + 1
        self._native_dialog_open = True
        try:
            chosen = choose_audio_path(None, title=title or "Seleccionar sonido")
        finally:
            self._native_dialog_open = False
            self._outside_dismiss_epoch += 1
        if chosen is None:
            return {"ok": False, "cancelled": True}
        changed = self._settings.set(key, str(chosen))
        return {"ok": True, "changed": changed, "path": str(chosen)}

    def _preview_sound(self, key: str) -> dict[str, Any]:
        from ...servicios.audio.sonidos import SoundPreview

        preview = getattr(self, "_sound_preview", None)
        if preview is None:
            preview = self._sound_preview = SoundPreview()
        preview.play(key, self._settings.get(key))
        return {"ok": True}

    def _grant_keyboard_access(self) -> dict[str, Any]:
        """Add the user to the input group in a thread: pkexec waits for the password."""
        import threading

        from ...servicios.sddm.service import _default_pkexec
        from ...servicios.teclado.permiso import conceder

        if getattr(self, "_granting_keyboard", False):
            return {"ok": False}
        self._granting_keyboard = True

        def done(ok: bool, message: str) -> bool:
            self._granting_keyboard = False
            if self._notifications is not None:
                self._notifications.post(
                    app_name="Jugoo", app_icon="input-keyboard", body=message,
                    summary="Permiso del teclado" if ok else "No se dio el permiso del teclado")
            return False

        def run() -> None:
            try:
                ok, message = conceder(_default_pkexec)
            except Exception as error:  # noqa: BLE001
                ok, message = False, str(error)
            GLib.idle_add(done, ok, message)

        threading.Thread(target=run, name="jugoo-keyboard-access", daemon=True).start()
        return {"ok": True}

    def _pick_image(self, key: str, title: str) -> dict[str, Any]:
        from ...ui.image_files import choose_image_path
        from ...ui.profile_images import install_profile_image, is_profile_image_setting

        self._outside_dismiss_epoch = getattr(self, "_outside_dismiss_epoch", 0) + 1
        self._native_dialog_open = True
        try:
            chosen = choose_image_path(None, title=title or "Seleccionar imagen")
        finally:
            self._native_dialog_open = False
            self._outside_dismiss_epoch += 1
        if chosen is None:
            return {"ok": False, "cancelled": True}
        value_path = chosen
        if is_profile_image_setting(key):
            try:
                value_path = install_profile_image(chosen, key)
            except OSError as error:
                return {"ok": False, "error": str(error)}
        changed = self._settings.set(key, str(value_path))
        return {
            "ok": True,
            "changed": changed,
            "path": str(value_path),
            "value": str(value_path),
            "url": value_path.resolve().as_uri() if value_path.is_file() else "",
        }

    def _schedule_apps_refresh(self) -> None:
        """Rescan .desktop dirs when they changed, without delaying the open."""

        def refresh() -> bool:
            try:
                self._applications.refresh_catalog()
            except Exception as error:  # noqa: BLE001
                print(f"shell: qt center: app catalog refresh failed: {error}")
            return False

        if GLib is None:
            refresh()
        else:
            GLib.idle_add(refresh)

    def _on_apps_changed(self, _snapshot: object) -> None:
        if not self._server.client_count:
            return
        self._server.broadcast(
            Message(
                op="apps.changed",
                payload=serialize_apps_snapshot(self._applications.snapshot),
            )
        )

    def _on_settings_changed(self, payload: object) -> None:
        if not self._server.client_count:
            return
        data = payload if isinstance(payload, dict) else {}
        self._server.broadcast(
            Message(
                op="settings.changed",
                payload={
                    "key": data.get("key"),
                    "value": data.get("value"),
                    "values": {
                        item.key: self._settings.get(item.key)
                        for item in self._settings.catalog()
                    },
                },
            )
        )
        key = str(data.get("key") or "")
        if key == "juegos.steam_panel_width" and getattr(self, "steam", None):
            self.steam.changed()
        if key in {
            "general.avatar_path",
            "general.machine_image_path",
            "general.avatar_crop",
            "general.machine_image_crop",
            "general.profile_fields_json",
        }:
            self._server.broadcast(
                Message(op="profile.changed", payload=self._profile_payload())
            )
        if key in {
            "notificaciones.grouping_mode",
            "notificaciones.grouping_exceptions",
        }:
            self._on_notifications_changed()

    def _on_clipboard_changed(self, entries: object) -> None:
        if not self._server.client_count:
            return
        if not self._visible or self._current_view != "clipboard":
            return
        if not isinstance(entries, tuple):
            return
        self._server.broadcast(
            Message(
                op="clipboard.changed",
                payload=serialize_clipboard_snapshot(
                    entries,
                    resolve_image=(
                        None
                        if self._clipboard is None
                        else self._clipboard.image_absolute_path
                    ),
                ),
            )
        )

    def _app_rules_payload(self) -> dict[str, Any]:
        if self._notifications is None:
            return {"muted": [], "blocked": []}
        return serialize_app_rules(
            self._notifications.snapshots,
            self._applications.snapshot,
            muted=self._notifications.sound_muted_apps,
            blocked=self._notifications.blocked_apps,
        )

    def _on_app_rules_changed(self, _payload: object = None) -> None:
        # Rare, and Settings may be showing them: sent whatever the open view.
        if self._server.client_count:
            self._server.broadcast(
                Message(op="notifications.app_rules", payload=self._app_rules_payload())
            )
        self._on_notifications_changed()

    def _on_notifications_changed(self, _payload: object = None) -> None:
        if not self._server.client_count:
            return
        if not self._visible or self._current_view != "notifications":
            return
        if self._notifications_push_source:
            return
        if GLib is None:
            self._flush_notifications_push()
            return

        def tick() -> bool:
            self._notifications_push_source = 0
            self._flush_notifications_push()
            return False

        self._notifications_push_source = GLib.timeout_add(
            _NOTIFICATIONS_PUSH_COALESCE_MS, tick
        )

    def _flush_notifications_push(self) -> None:
        if not self._server.client_count:
            return
        if not self._visible or self._current_view != "notifications":
            return
        self._server.broadcast(
            Message(op="notifications.changed", payload=self._notifications_payload())
        )
        if self._open_group_ids:
            self._open_notification_group(list(self._open_group_ids))


def _default_theme_colors() -> dict[str, str]:
    from dataclasses import fields

    from ...ui.theme import active_theme

    theme = active_theme()
    if theme is None:
        return {}
    colors = theme.colors
    return {field.name: getattr(colors, field.name) for field in fields(colors)}


def notification_point_inside(point, anchor, deck_open: bool) -> bool:
    """History, bell and optional deck share one hit region in compositor coords."""
    x, y = point
    rects = [(anchor.get("x", 0), anchor.get("y", 0),
              anchor.get("width", 0), anchor.get("height", 0))]
    left, top = anchor.get("popup_x", 0), anchor.get("popup_y", 0)
    height = anchor.get("popup_height", 0)
    rects.append((left, top, anchor.get("popup_width", 0), height))
    if deck_open:
        rects.append((left - 308, top, 300, height))
    return any(w > 0 and h > 0 and lx <= x < lx + w and ty <= y < ty + h
               for lx, ty, w, h in rects)


def _available_settings(catalog):
    """Hide settings for hardware this machine lacks (lid and battery on desktops)."""
    from ...servicios.energia.lid import SETTING_KEY as LID_KEY, has_lid
    from ...servicios.sistema.battery import read_battery

    missing = set() if has_lid() else {LID_KEY}
    if read_battery() is None:
        missing.add("barra.battery_alerts")
    return tuple(item for item in catalog if item.key not in missing)


def _active_binds_payload(entries) -> list[dict[str, Any]]:
    """Binds de base (no los personalizados) para Configuración → Atajos.

    Una fila por combinación: Hyprland puede tener varios binds en la misma
    (SUPER+TAB+1 y SUPER+1 se ven iguales) y la descripción es por combinación.
    """
    from ...servicios.atajos.keys import keys_signature

    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in entries:
        signature = keys_signature(item.keys)
        if item.editable or not signature or signature in seen:
            continue
        seen.add(signature)
        rows.append({"keys": item.keys, "signature": signature, "description": item.description,
                     "default_description": item.default_description or item.description,
                     "custom": item.custom_description, "category": item.category})
    return rows
