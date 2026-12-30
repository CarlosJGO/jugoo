"""Single source of truth for Hyprland IPC state and high-level shell events."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import threading
import time
from typing import Any

from ... import config
from ...eventbus import EventBus
from ...hypr_socket import hypr_query
from .bar_retract import (
    WorkspaceKey,
    active_workspace_names,
    focused_workspace_id,
    fullscreen_workspace_ids,
    monitor_has_fullscreen,
    monitor_workspace_name,
    visible_special_names,
    visible_workspace_by_monitor,
)
from ...icons import DESKTOP_ICON, application_for_window, icon_for_window
from ...models import (
    ActiveWindow,
    FloatingClient,
    HyprlandSnapshot,
    Window,
    WorkspaceRecord,
    compose_workspaces,
    pick_temporary_workspace_id,
    plan_workspace_content_moves,
    with_active_workspace,
    with_focused_window,
)


HYPRLAND_GONE = "hyprland_gone"
WORKSPACE_CHANGED = "workspace_changed"
WORKSPACE_REQUESTED = "workspace_requested"
WORKSPACE_REORDER_REQUESTED = "workspace_reorder_requested"
ACTIVE_WINDOW_CHANGED = "active_window_changed"
WINDOW_OPENED = "window_opened"
WINDOW_CLOSED = "window_closed"
WINDOW_FOCUS_REQUESTED = "window_focus_requested"
WINDOW_MOVE_REQUESTED = "window_move_requested"  # {"address", "workspace": nombre}
FULLSCREEN_CHANGED = "fullscreen_changed"
MONITOR_CHANGED = "monitor_changed"
FLOATING_LAYOUT_CHANGED = "floating_layout_changed"


# What Hyprland says -> what the shell is told. Of the pairs it sends together
# (``movewindow`` and ``movewindowv2``) only the first is here: whatever is asked
# after it already tells about both.
_CHANGES = {
    "activewindow": WORKSPACE_CHANGED,
    "workspace": WORKSPACE_CHANGED,
    "focusedmon": WORKSPACE_CHANGED,
    "activespecial": WORKSPACE_CHANGED,
    "moveworkspace": WORKSPACE_CHANGED,
    "movewindow": WORKSPACE_CHANGED,
    "createworkspace": WORKSPACE_CHANGED,
    "destroyworkspace": WORKSPACE_CHANGED,
    "renameworkspace": WORKSPACE_CHANGED,
    "urgent": WORKSPACE_CHANGED,
    "changefloatingmode": WORKSPACE_CHANGED,
    "windowtitlev2": WORKSPACE_CHANGED,
    "configreloaded": WORKSPACE_CHANGED,  # p. ej. al apagar las funciones de juego
    "openwindow": WINDOW_OPENED,
    "closewindow": WINDOW_CLOSED,
    "fullscreen": FULLSCREEN_CHANGED,
    "monitoradded": MONITOR_CHANGED,
    "monitorremoved": MONITOR_CHANGED,
}
# These leave every window where it was: no need to read them all again.
_FOCUS_ONLY = {"activewindow"}
_SHOWN_ONLY = _FOCUS_ONLY | {"workspace", "focusedmon", "activespecial"}


class HyprlandError(RuntimeError):
    """Raised when the compositor IPC cannot provide a valid answer."""


_TITLES_SETTLE_SEC = 0.15


# Solo existe con Configuración → Juegos → Funciones de juego encendida.
GAMING_WORKSPACE = "gaming"


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


class HyprlandService:
    """Owns one socket listener, the current snapshot, and all Hyprland commands."""

    def __init__(self, event_bus: EventBus, persistent_workspaces: int | None) -> None:
        from ...ui.workspace_accents import (
            configured_workspace_names,
            is_hypr_special_name,
        )

        self._event_bus = event_bus
        self._persistent_workspaces = persistent_workspaces
        self._configured_workspace_names = configured_workspace_names()
        self._is_hypr_special_name = is_hypr_special_name
        self._snapshot: HyprlandSnapshot | None = None
        self._snapshot_lock = threading.RLock()
        self._floating_clients: tuple[FloatingClient, ...] = ()
        self._active_workspace_id = 0
        # Bar fullscreen hint: workspaces with a real fullscreen client, and
        # the workspace each monitor is showing.
        self._fullscreen_workspaces: frozenset[WorkspaceKey] = frozenset()
        self._monitor_workspaces: dict[str, WorkspaceKey] = {}
        self._monitor_workspace_names: dict[str, str] = {}
        self._visible_specials: frozenset[str] = frozenset()
        self._stop_event = threading.Event()
        self._socket: socket.socket | None = None
        self._socket_lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._command_threads: set[threading.Thread] = set()
        self._command_threads_lock = threading.Lock()
        self._event_bus.subscribe(
            WORKSPACE_REQUESTED,
            self._on_workspace_requested,
            on_main=False,
        )
        self._event_bus.subscribe(
            WORKSPACE_REORDER_REQUESTED,
            self._on_workspace_reorder_requested,
            on_main=False,
        )
        self._event_bus.subscribe(
            WINDOW_FOCUS_REQUESTED,
            self._on_window_focus_requested,
            on_main=False,
        )
        self._event_bus.subscribe(
            WINDOW_MOVE_REQUESTED,
            self._on_window_move_requested,
            on_main=False,
        )

    @property
    def snapshot(self) -> HyprlandSnapshot | None:
        with self._snapshot_lock:
            return self._snapshot

    @property
    def floating_clients(self) -> tuple[FloatingClient, ...]:
        with self._snapshot_lock:
            return self._floating_clients

    @property
    def active_workspace_id(self) -> int:
        with self._snapshot_lock:
            return self._active_workspace_id

    def monitor_has_fullscreen(self, monitor_name: str) -> bool:
        """True while ``monitor_name`` shows a window in real fullscreen."""
        with self._snapshot_lock:
            return monitor_has_fullscreen(
                monitor_name,
                self._monitor_workspaces,
                self._fullscreen_workspaces,
            )

    def is_locked(self) -> bool:
        """True while a session lock (hyprlock) covers the screen."""
        try:
            return bool(self._json("locked").get("locked"))
        except (HyprlandError, AttributeError):
            return False

    def workspace_name_on(self, monitor_name: str) -> str:
        """Name of the regular workspace ``monitor_name`` shows ('' if unknown)."""
        with self._snapshot_lock:
            return monitor_workspace_name(monitor_name, self._monitor_workspace_names)

    @property
    def visible_workspace_names(self) -> frozenset[str]:
        """Regular workspaces on screen, one per monitor."""
        with self._snapshot_lock:
            return frozenset(self._monitor_workspace_names.values())

    @property
    def visible_special_workspace_names(self) -> frozenset[str]:
        """Special workspaces on screen, as of the last event: asks Hyprland nothing."""
        with self._snapshot_lock:
            return self._visible_specials

    def _fast_fullscreen_hint(self, payload: str) -> None:
        """React to ``fullscreen>>0`` before the slow full refresh.

        The full refresh runs several ``hyprctl`` calls, which slow down a lot
        while windows animate; the bar would come back late. Leaving fullscreen
        concerns the focused workspace, so drop it from the fullscreen set now
        and let the refresh that follows confirm the real state.
        """
        if payload.strip() != "0":
            return
        with self._snapshot_lock:
            workspace_id = self._active_workspace_id
            if workspace_id not in self._fullscreen_workspaces:
                return
            self._fullscreen_workspaces = self._fullscreen_workspaces - {workspace_id}
            floating = self._floating_clients
        self._event_bus.emit(FLOATING_LAYOUT_CHANGED, floating)

    def _refresh_monitor_workspaces(self) -> int:
        """Note what each monitor shows; returns the id of the workspace in use."""
        try:
            monitors = self._json("monitors")
        except HyprlandError:
            monitors = None
        else:
            with self._snapshot_lock:
                self._monitor_workspaces = visible_workspace_by_monitor(monitors)
                self._monitor_workspace_names = active_workspace_names(monitors)
                self._visible_specials = frozenset(visible_special_names(monitors))
        focused = focused_workspace_id(monitors)
        if focused is None:
            focused = int(self._json("activeworkspace").get("id", 0))
        return focused

    def poll_floating_layout(self) -> tuple[FloatingClient, ...]:
        """Refresh floating client geometry (used while dragging near the bar)."""
        try:
            clients_raw = self._json("clients")
        except HyprlandError:
            return self.floating_clients
        clients = self._floating_clients_from_raw(clients_raw)
        fullscreen_ids = fullscreen_workspace_ids(clients_raw)
        with self._snapshot_lock:
            self._fullscreen_workspaces = fullscreen_ids
            changed = clients != self._floating_clients
            self._floating_clients = clients
        if changed:
            self._event_bus.emit(FLOATING_LAYOUT_CHANGED, clients)
        return clients

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._event_loop,
            name="hyprland-socket2-listener",
            daemon=True,
        )
        self._thread.start()

    def close(self) -> None:
        self._stop_event.set()
        self._event_bus.unsubscribe(WORKSPACE_REQUESTED, self._on_workspace_requested)
        self._event_bus.unsubscribe(
            WORKSPACE_REORDER_REQUESTED,
            self._on_workspace_reorder_requested,
        )
        self._event_bus.unsubscribe(WINDOW_FOCUS_REQUESTED, self._on_window_focus_requested)
        self._event_bus.unsubscribe(WINDOW_MOVE_REQUESTED, self._on_window_move_requested)
        with self._socket_lock:
            if self._socket is not None:
                try:
                    self._socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                self._socket.close()
                self._socket = None
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None
        with self._command_threads_lock:
            command_threads = tuple(self._command_threads)
        for command_thread in command_threads:
            if command_thread is not threading.current_thread():
                command_thread.join(timeout=2.0)

    def _on_workspace_requested(self, workspace_id: Any) -> None:
        """Run compositor commands off the main thread."""
        if self._stop_event.is_set():
            return

        def worker() -> None:
            try:
                self._handle_workspace_requested(workspace_id)
            finally:
                with self._command_threads_lock:
                    self._command_threads.discard(threading.current_thread())

        command_thread = threading.Thread(
            target=worker,
            name="hyprland-command",
            daemon=True,
        )
        with self._command_threads_lock:
            self._command_threads.add(command_thread)
        command_thread.start()

    def _on_window_focus_requested(self, address: Any) -> None:
        """Focus a mapped client off the main thread."""
        if self._stop_event.is_set() or not isinstance(address, str) or not address.strip():
            return

        def worker() -> None:
            try:
                self._focus_window(address.strip())
            except HyprlandError as error:
                print(f"shell: {error}")
            finally:
                with self._command_threads_lock:
                    self._command_threads.discard(threading.current_thread())

        command_thread = threading.Thread(
            target=worker,
            name="hyprland-window-focus",
            daemon=True,
        )
        with self._command_threads_lock:
            self._command_threads.add(command_thread)
        command_thread.start()

    def _focus_window(self, address: str) -> None:
        escaped_address = address.replace("\\", "\\\\").replace('"', '\\"')
        self._dispatch_lua(f'hl.dsp.focus({{ window = "address:{escaped_address}" }})')

    def _on_window_move_requested(self, payload: Any) -> None:
        """Send one window to a workspace, without following it, off the main thread."""
        if self._stop_event.is_set() or not isinstance(payload, dict):
            return
        address, name = payload.get("address"), payload.get("workspace")
        if not (isinstance(address, str) and address and isinstance(name, str) and name):
            return
        named = not (name.isdigit() or self._is_hypr_special_name(name))

        def worker() -> None:
            try:
                self._move_window(address, f"name:{name}" if named else name)
            except HyprlandError as error:
                print(f"shell: {error}")
            finally:
                with self._command_threads_lock:
                    self._command_threads.discard(threading.current_thread())

        command_thread = threading.Thread(
            target=worker,
            name="hyprland-window-move",
            daemon=True,
        )
        with self._command_threads_lock:
            self._command_threads.add(command_thread)
        command_thread.start()

    def _on_workspace_reorder_requested(self, payload: Any) -> None:
        """Move or swap windows between two normal workspaces off the main thread."""
        if self._stop_event.is_set() or not isinstance(payload, dict):
            return
        try:
            source_workspace = int(payload["source_workspace"])
            target_workspace = int(payload["target_workspace"])
        except (KeyError, TypeError, ValueError):
            return
        if source_workspace < 1 or target_workspace < 1 or source_workspace == target_workspace:
            return

        def worker() -> None:
            try:
                self._move_workspace_contents(source_workspace, target_workspace)
            except (HyprlandError, TypeError, ValueError) as error:
                print(f"shell: {error}")
            finally:
                with self._command_threads_lock:
                    self._command_threads.discard(threading.current_thread())

        command_thread = threading.Thread(
            target=worker,
            name="hyprland-workspace-content-move",
            daemon=True,
        )
        with self._command_threads_lock:
            self._command_threads.add(command_thread)
        command_thread.start()

    def _move_workspace_contents(self, source_id: int, target_id: int) -> None:
        clients = self._json("clients")
        if not isinstance(clients, list):
            return

        temporary_id = pick_temporary_workspace_id(
            (client.get("workspace") or {}).get("id") for client in clients
        )
        moves = plan_workspace_content_moves(
            source_id,
            target_id,
            self._workspace_addresses(clients, source_id),
            self._workspace_addresses(clients, target_id),
            temporary_id,
        )
        for address, workspace_id in moves:
            self._move_window(address, workspace_id)
        if moves:
            time.sleep(0.05)
        self._dispatch_workspace(target_id, str(target_id), False)

    @staticmethod
    def _workspace_addresses(clients: list[dict[str, Any]], workspace_id: int) -> tuple[str, ...]:
        return tuple(
            str(client["address"])
            for client in clients
            if client.get("mapped")
            and not client.get("hidden")
            and client.get("address")
            and (client.get("workspace") or {}).get("id") == workspace_id
            and not client.get("pinned")
        )

    def _move_window(self, address: str, workspace: int | str) -> None:
        escaped_address = address.replace("\\", "\\\\").replace('"', '\\"')
        workspace = str(workspace).replace("\\", "\\\\").replace('"', '\\"')
        self._dispatch_lua(
            'hl.dsp.window.move({'
            f'window="address:{escaped_address}", '
            f'workspace="{workspace}", '
            'follow=false'
            '})'
        )

    def _handle_workspace_requested(self, workspace_id: Any) -> None:
        try:
            requested_id = int(workspace_id)
        except (TypeError, ValueError) as error:
            print(f"shell: {error}")
            return

        snapshot = self.snapshot
        workspace_name: str | None = None
        is_special = False
        if snapshot is not None:
            for workspace in snapshot.workspaces:
                if workspace.id == requested_id:
                    workspace_name = workspace.name
                    is_special = workspace.is_special
                    if workspace.active and not is_special:
                        if not self.get_visible_special_workspace_names():
                            return
                    break
        if workspace_name is None:
            from ...ui.workspace_accents import is_hypr_special_name

            # Fallback when the strip asked for an id not in the last snapshot.
            is_special = requested_id < 0 and is_hypr_special_name(str(requested_id))

        if is_special and workspace_name and self._special_workspace_is_visible(workspace_name):
            return

        try:
            self._dispatch_workspace(requested_id, workspace_name, is_special)
        except HyprlandError as error:
            print(f"shell: {error}")

    def _event_loop(self) -> None:
        """Reconnect while retaining exactly one active socket reader, until Hyprland is no more."""
        found = False
        while not self._stop_event.is_set():
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as event_socket:
                    event_socket.settimeout(1.0)
                    try:
                        event_socket.connect(str(self._event_socket_path()))
                    except (FileNotFoundError, ConnectionRefusedError):
                        if found:
                            self._emit(HYPRLAND_GONE, None)
                            return
                        raise
                    found = True
                    with self._socket_lock:
                        self._socket = event_socket
                    try:
                        snapshot = self._refresh_full()
                        self._emit(WORKSPACE_CHANGED, snapshot)
                        self._emit_active_window(snapshot)
                    except HyprlandError as error:
                        print(f"shell: {error}")
                    self._read_events(event_socket)
            except (HyprlandError, FileNotFoundError, ConnectionRefusedError, OSError):
                self._stop_event.wait(1)
            finally:
                with self._socket_lock:
                    self._socket = None

    def _read_events(self, event_socket: socket.socket) -> None:
        pending = b""
        titles_due: float | None = None
        while not self._stop_event.is_set():
            wait = 1.0
            if titles_due is not None:
                wait = titles_due - time.monotonic()
                if wait <= 0:
                    titles_due, wait = None, 1.0
                    self._handle_socket_event("windowtitlev2")
            event_socket.settimeout(wait)
            try:
                chunk = event_socket.recv(4096)
            except socket.timeout:
                continue
            if not chunk:
                return
            pending += chunk
            lines = pending.split(b"\n")
            pending = lines.pop()
            events: list[str] = []
            for raw_line in lines:
                event, separator, payload = raw_line.decode("utf-8", errors="replace").partition(">>")
                if separator:
                    if event == "windowtitle":
                        continue  # always followed by windowtitlev2
                    if event == "windowtitlev2":
                        # Titles come in bursts (spinners, pages loading): one
                        # refresh per burst. The focused window's own title
                        # arrives at once through ``activewindow``.
                        if titles_due is None:
                            titles_due = time.monotonic() + _TITLES_SETTLE_SEC
                        continue
                    if event == "fullscreen":
                        self._fast_fullscreen_hint(payload)
                    events.append(event)
            if events:
                self._handle_socket_event(*events)

    def _handle_socket_event(self, *events: str) -> None:
        """One round for all that was already waiting: Hyprland answers how it all ended."""
        seen = {event for event in events if event in _CHANGES}
        if not seen:
            return
        try:
            if seen <= _FOCUS_ONLY:
                snapshot = self._refresh_active_window()
            elif seen <= _SHOWN_ONLY:
                snapshot = self._refresh_active_workspace()
            else:
                snapshot = self._refresh_full()
        except HyprlandError as error:
            print(f"shell: {error}")
            return
        for change in dict.fromkeys(_CHANGES[event] for event in events if event in seen):
            self._emit(change, snapshot)
        self._emit_active_window(snapshot)

    def _refresh_full(self) -> HyprlandSnapshot:
        clients_raw = self._json("clients")
        records = [self._workspace(item) for item in self._json("workspaces")]
        known_workspace_names = {record.name for record in records}
        for name in self._configured_workspace_names:
            if name in known_workspace_names:
                continue
            # Sigue escrito en la config de hypr aunque esté apagado; si de verdad
            # existe (tiene ventanas), Hyprland ya lo listó arriba.
            if name == GAMING_WORKSPACE and not config.GAMING_FEATURES_ENABLED:
                continue
            records.append(
                WorkspaceRecord(
                    id=self._workspace_id({"name": name}),
                    name=name,
                    is_special=self._is_hypr_special_name(name),
                )
            )
        windows = tuple(self._window(item) for item in clients_raw)
        active_workspace_id = self._refresh_monitor_workspaces()
        active_window = self._active_window(self._json("activewindow"))
        floating = self._floating_clients_from_raw(clients_raw)
        fullscreen_ids = fullscreen_workspace_ids(clients_raw)
        snapshot = HyprlandSnapshot(
            workspaces=compose_workspaces(
                records,
                windows,
                active_workspace_id,
                self._persistent_workspaces,
                icon_for_window,
                active_window.address or None,
            ),
            active_window=active_window,
        )
        with self._snapshot_lock:
            floating_changed = (
                floating != self._floating_clients
                or active_workspace_id != self._active_workspace_id
            )
            self._floating_clients = floating
            self._active_workspace_id = active_workspace_id
            self._fullscreen_workspaces = fullscreen_ids
        replaced = self._replace_snapshot(snapshot)
        if floating_changed:
            self._event_bus.emit(FLOATING_LAYOUT_CHANGED, floating)
        return replaced

    def _refresh_active_workspace(self) -> HyprlandSnapshot:
        snapshot = self.snapshot
        active_workspace_id = self._refresh_monitor_workspaces()
        if snapshot is None or not any(workspace.id == active_workspace_id for workspace in snapshot.workspaces):
            return self._refresh_full()
        active_window = self._active_window(self._json("activewindow"))
        with self._snapshot_lock:
            self._active_workspace_id = active_workspace_id
        return self._replace_snapshot(
            replace(
                snapshot,
                active_window=active_window,
                workspaces=with_focused_window(
                    with_active_workspace(snapshot.workspaces, active_workspace_id),
                    active_window.address or None,
                ),
            )
        )

    def _refresh_active_window(self) -> HyprlandSnapshot:
        snapshot = self.snapshot
        if snapshot is None:
            return self._refresh_full()
        active_window = self._active_window(self._json("activewindow"))
        return self._replace_snapshot(
            replace(
                snapshot,
                active_window=active_window,
                workspaces=with_focused_window(snapshot.workspaces, active_window.address or None),
            )
        )

    def _replace_snapshot(self, snapshot: HyprlandSnapshot) -> HyprlandSnapshot:
        with self._snapshot_lock:
            self._snapshot = snapshot
        return snapshot

    def _emit(self, event_name: str, snapshot: HyprlandSnapshot) -> None:
        self._event_bus.emit(event_name, snapshot)

    def _emit_active_window(self, snapshot: HyprlandSnapshot) -> None:
        self._event_bus.emit(ACTIVE_WINDOW_CHANGED, snapshot.active_window)

    @staticmethod
    def _workspace(item: dict[str, Any]) -> WorkspaceRecord:
        from ...ui.workspace_accents import is_hypr_special_name

        workspace_id = HyprlandService._workspace_id(item)
        name = str(item.get("name") or item.get("id") or workspace_id)
        return WorkspaceRecord(
            id=workspace_id,
            name=name,
            # Named workspaces (e.g. gaming) can hash to negative ids; only
            # Hypr ``special:…`` scratchpads are true specials for toggle.
            is_special=is_hypr_special_name(name),
        )

    @staticmethod
    def _workspace_id(item: dict[str, Any]) -> int:
        workspace_id = item.get("id")
        if workspace_id is not None:
            return int(workspace_id)

        from ...ui.workspace_accents import is_hypr_special_name

        name = str(item.get("name") or item.get("address") or "")
        if name and (is_hypr_special_name(name) or not name.isdigit()):
            digest = hashlib.blake2b(name.encode("utf-8"), digest_size=8).digest()
            return -1 - (int.from_bytes(digest, byteorder="big") & 0x7FFFFFFF)
        if name.isdigit():
            return int(name)
        raise HyprlandError("Hyprland workspace is missing its numeric id")

    @staticmethod
    def _window(item: dict[str, Any]) -> Window:
        workspace = item.get("workspace") or {}
        app_class = str(item.get("class", ""))
        pid = item.get("pid")
        try:
            pid = int(pid) if pid is not None else None
        except (TypeError, ValueError):
            pid = None

        window = Window(
            address=str(item.get("address", "")),
            app_class=app_class,
            title=str(item.get("title", "")),
            workspace_id=HyprlandService._workspace_id(workspace) if workspace else 0,
            pid=pid,
            is_game=_is_game_client(item),
        )
        application = application_for_window(window)
        return Window(
            address=window.address,
            app_class=app_class,
            title=window.title,
            workspace_id=window.workspace_id,
            application_name=application.name,
            icon=application.icon,
            pid=window.pid,
            is_game=window.is_game,
            fullscreen=_int(item.get("fullscreen")),
        )

    @staticmethod
    def _floating_clients_from_raw(items: Any) -> tuple[FloatingClient, ...]:
        if not isinstance(items, list):
            return ()
        clients: list[FloatingClient] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            if not bool(item.get("floating")):
                continue
            if not bool(item.get("mapped", True)):
                continue
            if bool(item.get("hidden", False)):
                continue
            # Skip clients Hyprland marks as not currently visible on a monitor.
            if item.get("visible") is False:
                continue
            at = item.get("at") or [0, 0]
            size = item.get("size") or [0, 0]
            try:
                x, y = int(at[0]), int(at[1])
                width, height = int(size[0]), int(size[1])
            except (TypeError, ValueError, IndexError):
                continue
            workspace = item.get("workspace") or {}
            try:
                workspace_id = int(workspace.get("id", 0))
            except (TypeError, ValueError):
                workspace_id = 0
            try:
                monitor = int(item.get("monitor", 0) or 0)
            except (TypeError, ValueError):
                monitor = 0
            try:
                fullscreen = int(item.get("fullscreen", 0) or 0)
            except (TypeError, ValueError):
                fullscreen = 0
            clients.append(
                FloatingClient(
                    address=str(item.get("address", "")),
                    app_class=str(item.get("class", "")),
                    x=x,
                    y=y,
                    width=width,
                    height=height,
                    workspace_id=workspace_id,
                    monitor=monitor,
                    fullscreen=fullscreen,
                    pinned=bool(item.get("pinned", False)),
                )
            )
        clients.sort(key=lambda client: client.address)
        return tuple(clients)

    @staticmethod
    def _active_window(item: dict[str, Any]) -> ActiveWindow:
        address = str(item.get("address", ""))
        if not address:
            return ActiveWindow(
                address="",
                app_class="",
                application_name="Escritorio",
                title="Sin ventanas activas",
                icon=DESKTOP_ICON,
            )
        window = Window(
            address=address,
            app_class=str(item.get("class", "")),
            title=str(item.get("title", "")),
            workspace_id=0,
            pid=item.get("pid"),
            is_game=_is_game_client(item),
        )
        application = application_for_window(window)
        fullscreen = int(item.get("fullscreen", 0) or 0)
        maximized = int(item.get("maximized", 0) or 0)
        return ActiveWindow(
            address=address,
            app_class=window.app_class,
            application_name=application.name,
            title=window.title,
            icon=application.icon,
            fullscreen=fullscreen,
            maximized=maximized,
        )

    def _dispatch_workspace(
        self,
        workspace_id: int,
        workspace_name: str | None,
        is_special: bool,
    ) -> None:
        if is_special:
            expression = self._special_workspace_expression(workspace_name)
            self._dispatch_lua(expression)
            return

        # An open special would stay on top of the one that was asked for.
        for special_name in self.get_visible_special_workspace_names():
            self._dispatch_lua(self._special_workspace_expression(special_name))

        if workspace_name and not workspace_name.isdigit() and not workspace_name.startswith("special:"):
            self._dispatch_lua(f'hl.dsp.focus({{ workspace = "name:{workspace_name}" }})')
            return

        self._dispatch_lua(f"hl.dsp.focus({{ workspace = {workspace_id} }})")

    @staticmethod
    def _special_workspace_expression(workspace_name: str | None) -> str:
        if not workspace_name or workspace_name == "special:special":
            return "hl.dsp.workspace.toggle_special()"
        if workspace_name.startswith("special:"):
            suffix = workspace_name.split(":", 1)[1]
            return f'hl.dsp.workspace.toggle_special("{suffix}")'
        return f'hl.dsp.focus({{ workspace = "{workspace_name}" }})'

    def get_visible_special_workspace_names(self) -> tuple[str, ...]:
        """Asks Hyprland now, for a command about to depend on it; to paint, use the property."""
        try:
            return visible_special_names(self._json("monitors"))
        except HyprlandError:
            return ()

    def _special_workspace_is_visible(self, workspace_name: str) -> bool:
        return workspace_name in self.get_visible_special_workspace_names()

    @staticmethod
    def _dispatch_lua(expression: str) -> None:
        try:
            subprocess.run(
                ["hyprctl", "dispatch", expression],
                check=True,
                capture_output=True,
                text=True,
                timeout=2.0,
            )
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            stderr = ""
            if isinstance(error, subprocess.CalledProcessError):
                stderr = (error.stderr or error.stdout or "").strip()
            detail = f": {stderr}" if stderr else ""
            raise HyprlandError(f"could not execute Hyprland dispatch{detail}") from error

    @staticmethod
    def _json(command: str) -> Any:
        try:
            try:
                reply = hypr_query(f"j/{command}", timeout=2.0)
            except TimeoutError:
                raise  # Hyprland is stuck; hyprctl would only wait again
            except OSError:
                reply = subprocess.run(
                    ["hyprctl", "-j", command],
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=2.0,
                ).stdout
            return json.loads(reply)
        except (
            OSError,
            subprocess.CalledProcessError,
            subprocess.TimeoutExpired,
            json.JSONDecodeError,
        ) as error:
            raise HyprlandError(f"could not read Hyprland {command}") from error

    @staticmethod
    def _event_socket_path() -> Path:
        signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
        if not signature:
            raise HyprlandError("HYPRLAND_INSTANCE_SIGNATURE is not set")
        runtime_dir = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"))
        return runtime_dir / "hypr" / signature / ".socket2.sock"


def _is_game_client(item: dict[str, Any]) -> bool:
    tags = item.get("tags") or []
    if isinstance(tags, str):
        tags = tags.replace(",", " ").split()
    return item.get("contentType", item.get("content_type", "")) == "game" or any(
        tag.rstrip("*") == "jugoo-game" for tag in tags
    )
