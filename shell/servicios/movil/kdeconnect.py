"""Phone integration through kdeconnectd's session D-Bus API.

kdeconnectd owns discovery, TLS and the protocol; Jugoo only mirrors its device
state into ``PhoneSnapshot`` and forwards user actions (pairing, ring, share).
Phone notifications need no code here: kdeconnectd re-posts them through
org.freedesktop.Notifications, which Jugoo already owns.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Callable, Iterable

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")

from gi.repository import Gio, GLib

from ...eventbus import EventBus
from ...models import (
    PHONE_PAIR_NONE,
    PHONE_PAIR_PAIRED,
    PHONE_PAIR_REQUESTED,
    PHONE_PAIR_REQUESTED_BY_PEER,
    PhoneDevice,
    PhoneSnapshot,
)
from .comandos import RUNCOMMAND_PLUGIN, default_remote_commands, sync_remote_commands

PHONE_CHANGED = "phone_changed"
PHONE_PAIR_REQUEST = "phone_pair_request"
PHONE_PANEL_REQUESTED = "phone_panel_requested"

KDECONNECT_BUS = "org.kde.kdeconnect"
DAEMON_PATH = "/modules/kdeconnect"
DAEMON_IFACE = "org.kde.kdeconnect.daemon"
DEVICE_IFACE = "org.kde.kdeconnect.device"
BATTERY_IFACE = "org.kde.kdeconnect.device.battery"
SHARE_IFACE = "org.kde.kdeconnect.device.share"
FINDMYPHONE_IFACE = "org.kde.kdeconnect.device.findmyphone"
PING_IFACE = "org.kde.kdeconnect.device.ping"
NOTIFICATIONS_IFACE = "org.kde.kdeconnect.device.notifications"
NOTIFICATION_IFACE = "org.kde.kdeconnect.device.notifications.notification"
DBUS_PROPERTIES = "org.freedesktop.DBus.Properties"

_CALL_TIMEOUT_MS = 3000
_REFRESH_DEBOUNCE_MS = 250
_DAEMON_SPAWN_DELAY_MS = 3000
_KDECONNECTD_CANDIDATES = (
    "/usr/lib/x86_64-linux-gnu/libexec/kdeconnectd",  # Debian / Ubuntu
    "/usr/lib/aarch64-linux-gnu/libexec/kdeconnectd",
    "/usr/lib/kdeconnectd",  # Arch
    "/usr/libexec/kdeconnectd",  # Fedora
    "/usr/lib/libexec/kdeconnectd",
)

PhoneReader = Callable[[], PhoneSnapshot]
PhoneCaller = Callable[[str, str, str, "GLib.Variant | None"], None]

_LOG = logging.getLogger(__name__)


def device_path(device_id: str) -> str:
    return f"{DAEMON_PATH}/devices/{device_id}"


class PhoneService:
    """Publishes ``phone_changed`` / ``phone_pair_request`` from kdeconnectd."""

    def __init__(
        self,
        event_bus: EventBus,
        *,
        reader: PhoneReader | None = None,
        caller: PhoneCaller | None = None,
        sync_commands: Callable[[str], bool] | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._reader = reader
        self._caller = caller
        self._sync_commands = sync_commands or _sync_jugoo_commands
        self._snapshot = PhoneSnapshot.unavailable()
        self._emitted_once = False
        self._lock = threading.Lock()
        self._started = False
        self._watch_id = 0
        self._signal_id = 0
        self._bus: Gio.DBusConnection | None = None
        self._debounce_id = 0
        self._refresh_running = False
        self._refresh_again = False
        self._commands_synced: set[str] = set()
        self._spawn_check_id = 0

    @property
    def snapshot(self) -> PhoneSnapshot:
        return self._snapshot

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        if self._reader is not None:
            self.refresh()
            return
        # AUTO_START covers distros that ship a D-Bus activation file; the
        # delayed spawn covers the rest (Hyprland ignores XDG autostart).
        self._watch_id = Gio.bus_watch_name(
            Gio.BusType.SESSION,
            KDECONNECT_BUS,
            Gio.BusNameWatcherFlags.AUTO_START,
            self._on_name_appeared,
            self._on_name_vanished,
        )
        self._spawn_check_id = GLib.timeout_add(_DAEMON_SPAWN_DELAY_MS, self._spawn_daemon_if_missing)

    def close(self) -> None:
        self._started = False
        if self._spawn_check_id:
            GLib.source_remove(self._spawn_check_id)
            self._spawn_check_id = 0
        if self._debounce_id:
            GLib.source_remove(self._debounce_id)
            self._debounce_id = 0
        if self._bus is not None and self._signal_id:
            self._bus.signal_unsubscribe(self._signal_id)
        self._signal_id = 0
        if self._watch_id:
            Gio.bus_unwatch_name(self._watch_id)
            self._watch_id = 0
        self._bus = None

    def refresh(self) -> PhoneSnapshot:
        """Synchronous read; only meant for injected readers (tests)."""
        if self._reader is None:
            self.request_refresh()
            return self._snapshot
        try:
            snapshot = self._reader()
        except Exception as error:  # noqa: BLE001 — never crash the bar
            _LOG.debug("phone refresh failed: %s", error)
            snapshot = PhoneSnapshot.unavailable()
        self._publish(snapshot)
        return snapshot

    def request_refresh(self) -> None:
        """Debounced D-Bus re-read on a worker thread (signals arrive in bursts)."""
        if self._reader is not None:
            self.refresh()
            return
        if not self._started or self._debounce_id:
            return
        self._debounce_id = GLib.timeout_add(_REFRESH_DEBOUNCE_MS, self._on_debounce)

    # ---- user actions -------------------------------------------------

    def accept_pairing(self, device_id: str) -> None:
        self._call(device_path(device_id), DEVICE_IFACE, "acceptPairing")

    def reject_pairing(self, device_id: str) -> None:
        self._call(device_path(device_id), DEVICE_IFACE, "rejectPairing")

    def request_pairing(self, device_id: str) -> None:
        self._call(device_path(device_id), DEVICE_IFACE, "requestPairing")

    def unpair(self, device_id: str) -> None:
        self._commands_synced.discard(device_id)
        self._call(device_path(device_id), DEVICE_IFACE, "unpair")

    def ring(self, device_id: str) -> None:
        self._call(f"{device_path(device_id)}/findmyphone", FINDMYPHONE_IFACE, "ring")

    def ping(self, device_id: str) -> None:
        self._call(f"{device_path(device_id)}/ping", PING_IFACE, "sendPing")

    def share_url(self, device_id: str, url: str) -> None:
        """``http(s)://`` opens on the phone; ``file://`` uploads the file."""
        if not url:
            return
        self._call(
            f"{device_path(device_id)}/share",
            SHARE_IFACE,
            "shareUrl",
            GLib.Variant("(s)", (url,)),
        )

    def share_files(self, device_id: str, paths: Iterable[str | Path]) -> None:
        for path in paths:
            self.share_url(device_id, Path(path).expanduser().resolve().as_uri())

    def share_text(self, device_id: str, text: str) -> None:
        if not text:
            return
        self._call(
            f"{device_path(device_id)}/share",
            SHARE_IFACE,
            "shareText",
            GLib.Variant("(s)", (text,)),
        )

    def send_notification_reply(
        self,
        *,
        app_name: str,
        title: str,
        body: str,
        message: str,
    ) -> bool:
        """Reply to a phone notification via kdeconnectd's ``sendReply``.

        Plasma wires replies through ``KNotificationReplyAction``. On Jugoo we
        own ``org.freedesktop.Notifications`` and emit ``NotificationReplied``,
        but kdeconnectd does not consume that signal — it exposes ``sendReply``
        on each ``…/notifications/<id>`` object instead.
        """
        text = (message or "").strip()
        if not text:
            return False
        match = find_replyable_notification(
            self._iter_replyable_notifications(),
            app_name=app_name,
            title=title,
            body=body,
        )
        if match is None:
            _LOG.info(
                "no kdeconnect notification matched reply app=%r title=%r",
                app_name,
                title,
            )
            return False
        device_id, public_id, reply_id = match
        path = f"{device_path(device_id)}/notifications/{public_id}"
        if self._call_sync(path, NOTIFICATION_IFACE, "sendReply", GLib.Variant("(s)", (text,))):
            return True
        # Parent API: sendReply(replyId, message)
        parent = f"{device_path(device_id)}/notifications"
        return self._call_sync(
            parent,
            NOTIFICATIONS_IFACE,
            "sendReply",
            GLib.Variant("(ss)", (reply_id, text)),
        )

    # ---- internals ----------------------------------------------------

    def _call(
        self,
        path: str,
        interface: str,
        method: str,
        params: GLib.Variant | None = None,
    ) -> None:
        if self._caller is not None:
            self._caller(path, interface, method, params)
            return
        if self._bus is None:
            _LOG.debug("kdeconnectd not running; dropped %s.%s", interface, method)
            return

        def on_done(bus: Gio.DBusConnection, result: Gio.AsyncResult) -> None:
            try:
                bus.call_finish(result)
            except GLib.Error as error:
                _LOG.debug("%s.%s failed: %s", interface, method, error.message)
            self.request_refresh()

        self._bus.call(
            KDECONNECT_BUS,
            path,
            interface,
            method,
            params,
            None,
            Gio.DBusCallFlags.NONE,
            _CALL_TIMEOUT_MS,
            None,
            on_done,
        )

    def _call_sync(
        self,
        path: str,
        interface: str,
        method: str,
        params: GLib.Variant | None = None,
    ) -> bool:
        if self._caller is not None:
            self._caller(path, interface, method, params)
            return True
        if self._bus is None:
            return False
        try:
            self._bus.call_sync(
                KDECONNECT_BUS,
                path,
                interface,
                method,
                params,
                None,
                Gio.DBusCallFlags.NONE,
                _CALL_TIMEOUT_MS,
                None,
            )
            return True
        except GLib.Error as error:
            _LOG.debug("%s.%s failed: %s", interface, method, error.message)
            return False

    def _iter_replyable_notifications(self) -> Iterable[tuple[str, str, dict]]:
        """Yield ``(device_id, public_id, props)`` for notifications with a replyId."""
        snapshot = self.snapshot
        if not snapshot.available:
            return ()
        found: list[tuple[str, str, dict]] = []
        for device in snapshot.devices:
            if not device.paired or not device.reachable:
                continue
            base = f"{device_path(device.id)}/notifications"
            active = self._call_sync_result(
                base,
                NOTIFICATIONS_IFACE,
                "activeNotifications",
                None,
                "(as)",
            )
            if not active:
                continue
            for public_id in active[0]:
                props = self._get_all_properties(
                    f"{base}/{public_id}",
                    NOTIFICATION_IFACE,
                )
                if props and str(props.get("replyId") or "").strip():
                    found.append((device.id, str(public_id), props))
        return found

    def _call_sync_result(
        self,
        path: str,
        interface: str,
        method: str,
        params: GLib.Variant | None,
        reply_type: str,
    ) -> tuple | None:
        if self._bus is None:
            return None
        try:
            reply = self._bus.call_sync(
                KDECONNECT_BUS,
                path,
                interface,
                method,
                params,
                GLib.VariantType.new(reply_type),
                Gio.DBusCallFlags.NONE,
                _CALL_TIMEOUT_MS,
                None,
            )
        except GLib.Error as error:
            _LOG.debug("%s.%s failed: %s", interface, method, error.message)
            return None
        return reply.unpack()

    def _get_all_properties(self, path: str, interface: str) -> dict[str, object] | None:
        if self._bus is None:
            return None
        return _get_all(self._bus, path, interface)

    def _on_name_appeared(self, bus: Gio.DBusConnection, _name: str, _owner: str) -> None:
        self._bus = bus
        if not self._signal_id:
            # Any device/plugin signal (pairStateChanged, reachableChanged,
            # battery refreshed, deviceAdded…) just triggers a re-read.
            self._signal_id = bus.signal_subscribe(
                KDECONNECT_BUS,
                None,
                None,
                None,
                None,
                Gio.DBusSignalFlags.NONE,
                self._on_kdeconnect_signal,
            )
        self.request_refresh()

    def _on_name_vanished(self, bus: Gio.DBusConnection | None, _name: str) -> None:
        if bus is not None and self._signal_id:
            bus.signal_unsubscribe(self._signal_id)
        self._signal_id = 0
        self._bus = None
        self._publish(PhoneSnapshot.unavailable())

    def _spawn_daemon_if_missing(self) -> bool:
        self._spawn_check_id = 0
        if not self._started or self._bus is not None:
            return False
        binary = kdeconnectd_path()
        if binary is None:
            _LOG.debug("kdeconnectd not installed; phone integration stays off")
            return False
        try:
            subprocess.Popen(
                [binary],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as error:
            _LOG.debug("could not start %s: %s", binary, error)
        return False

    def _on_kdeconnect_signal(self, *_args) -> None:
        self.request_refresh()

    def _on_debounce(self) -> bool:
        self._debounce_id = 0
        bus = self._bus
        if bus is None or not self._started:
            return False
        with self._lock:
            if self._refresh_running:
                self._refresh_again = True
                return False
            self._refresh_running = True
        threading.Thread(
            target=self._refresh_worker,
            args=(bus,),
            daemon=True,
            name="jugoo-phone-refresh",
        ).start()
        return False

    def _refresh_worker(self, bus: Gio.DBusConnection) -> None:
        try:
            snapshot = read_kdeconnect_snapshot(bus)
        except Exception as error:  # noqa: BLE001
            _LOG.debug("kdeconnect read failed: %s", error)
            snapshot = PhoneSnapshot.unavailable()
        if self._started:
            self._publish(snapshot)
        with self._lock:
            self._refresh_running = False
            again = self._refresh_again
            self._refresh_again = False
        if again:
            GLib.idle_add(self._request_refresh_idle)

    def _request_refresh_idle(self) -> bool:
        self.request_refresh()
        return False

    def _publish(self, snapshot: PhoneSnapshot) -> None:
        with self._lock:
            previous = self._snapshot
            if self._emitted_once and snapshot == previous:
                return
            self._emitted_once = True
            self._snapshot = snapshot
        self._sync_paired_commands(snapshot)
        self._event_bus.emit(PHONE_CHANGED, snapshot)
        for device in new_pair_requests(previous, snapshot):
            self._event_bus.emit(PHONE_PAIR_REQUEST, device)

    def _sync_paired_commands(self, snapshot: PhoneSnapshot) -> None:
        for device in snapshot.devices:
            if not device.paired or device.id in self._commands_synced:
                continue
            self._commands_synced.add(device.id)
            try:
                changed = self._sync_commands(device.id)
            except Exception as error:  # noqa: BLE001
                _LOG.debug("runcommand sync failed for %s: %s", device.id, error)
                continue
            if changed and device.reachable:
                self._reload_runcommand(device.id)

    def _reload_runcommand(self, device_id: str) -> None:
        # kdeconnectd only reads the command list when the plugin loads.
        path = device_path(device_id)
        self._call(
            path,
            DEVICE_IFACE,
            "setPluginEnabled",
            GLib.Variant("(sb)", (RUNCOMMAND_PLUGIN, False)),
        )
        self._call(
            path,
            DEVICE_IFACE,
            "setPluginEnabled",
            GLib.Variant("(sb)", (RUNCOMMAND_PLUGIN, True)),
        )


def kdeconnectd_path() -> str | None:
    found = shutil.which("kdeconnectd")
    if found:
        return found
    for candidate in _KDECONNECTD_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    return None


def _sync_jugoo_commands(device_id: str) -> bool:
    return sync_remote_commands(device_id, default_remote_commands())


def new_pair_requests(previous: PhoneSnapshot, current: PhoneSnapshot) -> tuple[PhoneDevice, ...]:
    """Devices that just entered *requested by peer* (one popup per request)."""
    already = {device.id for device in previous.pending_pair_requests}
    return tuple(
        device for device in current.pending_pair_requests if device.id not in already
    )


def read_kdeconnect_snapshot(bus: Gio.DBusConnection) -> PhoneSnapshot:
    """Blocking read of every known device; call off the GTK thread."""
    reply = bus.call_sync(
        KDECONNECT_BUS,
        DAEMON_PATH,
        DAEMON_IFACE,
        "devices",
        GLib.Variant("(bb)", (False, False)),
        GLib.VariantType.new("(as)"),
        Gio.DBusCallFlags.NONE,
        _CALL_TIMEOUT_MS,
        None,
    )
    devices: list[PhoneDevice] = []
    for device_id in reply.unpack()[0]:
        props = _get_all(bus, device_path(device_id), DEVICE_IFACE)
        if props is None:
            continue
        battery = None
        if _bool(props.get("isPaired"), _bool(props.get("isTrusted"), False)) and _bool(
            props.get("isReachable"), False
        ):
            battery = _get_all(bus, f"{device_path(device_id)}/battery", BATTERY_IFACE)
        devices.append(device_from_props(device_id, props, battery))
    devices.sort(key=lambda device: (not device.paired, device.name.casefold()))
    return PhoneSnapshot(available=True, devices=tuple(devices))


def device_from_props(
    device_id: str,
    props: dict[str, object],
    battery_props: dict[str, object] | None = None,
) -> PhoneDevice:
    """Build a PhoneDevice from ``org.kde.kdeconnect.device`` properties."""
    paired = _bool(props.get("isPaired"), _bool(props.get("isTrusted"), False))
    pair_state = props.get("pairState")
    if isinstance(pair_state, int) and pair_state in {
        PHONE_PAIR_NONE,
        PHONE_PAIR_REQUESTED,
        PHONE_PAIR_REQUESTED_BY_PEER,
        PHONE_PAIR_PAIRED,
    }:
        state = int(pair_state)
    elif paired:
        state = PHONE_PAIR_PAIRED
    elif _bool(props.get("isPairRequestedByPeer"), False):
        state = PHONE_PAIR_REQUESTED_BY_PEER
    elif _bool(props.get("isPairRequested"), False):
        state = PHONE_PAIR_REQUESTED
    else:
        state = PHONE_PAIR_NONE

    charge: int | None = None
    charging = False
    if battery_props:
        raw_charge = battery_props.get("charge")
        if isinstance(raw_charge, int) and raw_charge >= 0:
            charge = max(0, min(100, raw_charge))
        charging = _bool(battery_props.get("isCharging"), False)

    plugins = props.get("supportedPlugins")
    return PhoneDevice(
        id=device_id,
        name=str(props.get("name") or device_id),
        device_type=str(props.get("type") or "phone"),
        reachable=_bool(props.get("isReachable"), False),
        pair_state=state,
        verification_key=str(props.get("verificationKey") or ""),
        battery_charge=charge,
        battery_charging=charging,
        plugins=tuple(str(item) for item in plugins) if isinstance(plugins, (list, tuple)) else (),
    )


def phone_icon_name(device: PhoneDevice | None) -> str:
    if device is not None and device.device_type == "tablet":
        return "tablet-symbolic"
    if device is not None and device.device_type in {"desktop", "laptop"}:
        return "computer-symbolic"
    return "phone-symbolic"


def build_phone_tooltip(device: PhoneDevice) -> str:
    parts = [device.name]
    if device.battery_charge is not None:
        parts.append(device.battery_label)
        if device.battery_charging:
            parts.append("cargando")
    return " · ".join(parts)


def phone_status_label(device: PhoneDevice) -> str:
    if device.pair_requested_by_peer:
        return "Quiere emparejarse"
    if device.pair_state == PHONE_PAIR_REQUESTED:
        return "Esperando confirmación en el teléfono…"
    if not device.paired:
        return "Disponible para emparejar" if device.reachable else "No emparejado"
    if not device.reachable:
        return "Emparejado · desconectado"
    if device.battery_charge is None:
        return "Conectado"
    suffix = " · cargando" if device.battery_charging else ""
    return f"Conectado · {device.battery_label}{suffix}"


def _get_all(bus: Gio.DBusConnection, path: str, interface: str) -> dict[str, object] | None:
    try:
        reply = bus.call_sync(
            KDECONNECT_BUS,
            path,
            DBUS_PROPERTIES,
            "GetAll",
            GLib.Variant("(s)", (interface,)),
            GLib.VariantType.new("(a{sv})"),
            Gio.DBusCallFlags.NONE,
            _CALL_TIMEOUT_MS,
            None,
        )
    except GLib.Error as error:
        _LOG.debug("GetAll %s %s failed: %s", path, interface, error.message)
        return None
    return dict(reply.unpack()[0])


def _bool(value: object, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    return default


def find_replyable_notification(
    candidates: Iterable[tuple[str, str, dict]],
    *,
    app_name: str,
    title: str,
    body: str,
) -> tuple[str, str, str] | None:
    """Pick the best kdeconnect notification for a desktop reply.

    Returns ``(device_id, public_id, reply_id)`` or ``None``.
    """
    app = (app_name or "").casefold().strip()
    summary = (title or "").strip()
    text = (body or "").strip()
    ranked: list[tuple[int, str, str, str]] = []
    for device_id, public_id, props in candidates:
        reply_id = str(props.get("replyId") or "").strip()
        if not reply_id:
            continue
        prop_app = str(props.get("appName") or "").casefold().strip()
        prop_title = str(props.get("title") or "").strip()
        prop_text = str(props.get("text") or "").strip()
        if app and prop_app != app:
            continue
        score = 0
        if app and prop_app == app:
            score += 4
        if summary and prop_title == summary:
            score += 4
        if text and prop_text == text:
            score += 3
        elif text and prop_text and (text in prop_text or prop_text in text):
            score += 1
        # Need app+title, or exact app+body, before we dare send a WhatsApp reply.
        if score < 8:
            continue
        ranked.append((score, device_id, public_id, reply_id))
    if not ranked:
        return None
    ranked.sort(key=lambda item: item[0], reverse=True)
    _score, device_id, public_id, reply_id = ranked[0]
    return device_id, public_id, reply_id
