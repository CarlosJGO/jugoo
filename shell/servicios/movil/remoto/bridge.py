"""Serialize desktop state for the phone and handle focus / reply / AI asks."""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
import time
from typing import Any, Callable, Iterable, Sequence

from ....models import NotificationSnapshot, Window, snapshot_windows
from .actividad import ActivityTracker, read_process_table
from .entrada import KEYS, clean_text, run_wtype

LOGGER = logging.getLogger(__name__)

ASK_TARGETS = ("cursor", "chatgpt", "jugoo")
MAX_WINDOWS = 40
MAX_NOTIFS = 30
MAX_BODY = 400
MAX_LAUNCHABLES = 48
_DESKTOP_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.+-]*$")

_CURSOR_HINTS = ("cursor",)
_CHATGPT_HINTS = ("chatgpt", "chat.openai", "openai")


def window_payload(window: Window, *, focused: str = "") -> dict[str, Any]:
    name = (window.application_name or window.app_class or "App").strip() or "App"
    title = (window.title or "").strip()
    return {
        "a": window.address,
        "n": name[:80],
        "t": title[:120],
        "c": (window.app_class or "")[:80],
        "w": int(window.workspace_id),
        "f": window.address == focused,
    }


def windows_payload(snapshot, *, limit: int = MAX_WINDOWS) -> list[dict[str, Any]]:
    windows = snapshot_windows(snapshot)
    focused = ""
    if snapshot is not None and snapshot.active_window is not None:
        focused = snapshot.active_window.address or ""
    items = [window_payload(window, focused=focused) for window in windows]
    items.sort(key=lambda item: (not item["f"], item["w"], item["n"].casefold()))
    return items[:limit]


def notification_payload(snapshot: NotificationSnapshot) -> dict[str, Any]:
    body = (snapshot.body or "").strip()
    if len(body) > MAX_BODY:
        body = body[: MAX_BODY - 1] + "…"
    return {
        "id": int(snapshot.id),
        "app": (snapshot.app_name or "App")[:80],
        "sum": (snapshot.summary or "")[:120],
        "body": body,
        "can": bool(snapshot.can_reply),
        "ph": (snapshot.reply_placeholder or "Responder…")[:80],
        "ts": float(snapshot.timestamp),
        "urg": int(snapshot.urgency),
        "origin": (snapshot.origin_device or "")[:80],
    }


def notifications_payload(
    snapshots: Sequence[NotificationSnapshot],
    *,
    limit: int = MAX_NOTIFS,
) -> list[dict[str, Any]]:
    ordered = sorted(snapshots, key=lambda item: item.timestamp, reverse=True)
    return [notification_payload(item) for item in ordered[:limit]]


def _haystack(window: Window) -> str:
    return " ".join(
        part.casefold()
        for part in (window.app_class, window.application_name, window.title)
        if part
    )


def find_target_window(
    windows: Iterable[Window],
    target: str,
    *,
    focused: str = "",
) -> Window | None:
    hints = {
        "cursor": _CURSOR_HINTS,
        "chatgpt": _CHATGPT_HINTS,
    }.get(target, ())
    if not hints:
        return None
    matches = [window for window in windows if any(hint in _haystack(window) for hint in hints)]
    if not matches:
        return None
    for window in matches:
        if window.address == focused:
            return window
    return matches[0]


def copy_to_clipboard(text: str) -> bool:
    executable = shutil.which("wl-copy")
    if executable is None:
        return False
    try:
        subprocess.run(
            [executable, "--", text],
            check=False,
            timeout=3,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except (OSError, subprocess.SubprocessError):
        LOGGER.exception("wl-copy falló")
        return False


def paste_and_submit(
    text: str,
    *,
    open_chat: tuple[str, ...] | None = None,
    keystrokes: Callable[[tuple[str, ...] | list[str]], None] = run_wtype,
    sleeper: Callable[[float], None] = time.sleep,
    clipboard: Callable[[str], bool] = copy_to_clipboard,
) -> bool:
    """Focus is assumed already done; optionally open chat, paste, then Enter."""
    cleaned = clean_text(text)
    if not cleaned:
        return False
    if open_chat:
        keystrokes(open_chat)
        sleeper(0.25)
    if clipboard(cleaned):
        sleeper(0.05)
        keystrokes(KEYS["paste"])
    else:
        keystrokes(["--", cleaned])
    sleeper(0.08)
    keystrokes(KEYS["enter"])
    return True


def launchables_payload(
    *,
    apps_snapshot: Any = None,
    shortcuts: Sequence[Any] = (),
    actions: Sequence[Any] = (),
) -> list[dict[str, Any]]:
    """Pinned dock + user shortcuts + Jugoo actions for the phone launcher."""
    items: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(app_id: str, name: str, group: str, keys: str = "") -> None:
        ident = (app_id or "").strip()
        label = (name or ident).strip()
        if not ident or not label or ident in seen:
            return
        if not _DESKTOP_ID_RE.fullmatch(ident) and not ident.startswith("action:"):
            return
        seen.add(ident)
        items.append(
            {
                "id": ident[:120],
                "n": label[:80],
                "g": group,
                "k": (keys or "")[:40],
            }
        )

    if apps_snapshot is not None:
        for application in getattr(apps_snapshot, "pinned_apps", lambda: ())():
            add(application.id, application.name, "dock")
        favorite_ids = getattr(apps_snapshot, "favorite_ids", ()) or ()
        for app_id in favorite_ids:
            application = apps_snapshot.app_by_id(app_id)
            if application is not None:
                add(application.id, application.name, "favoritos")
    for shortcut in shortcuts:
        add(
            str(getattr(shortcut, "app_id", "")),
            str(getattr(shortcut, "app_name", "") or getattr(shortcut, "app_id", "")),
            "atajo",
            str(getattr(shortcut, "keys_display", "")),
        )
    for action in actions:
        name = str(getattr(action, "name", "") or "")
        if not name:
            continue
        add(
            f"action:{name}",
            str(getattr(action, "description", "") or name),
            "jugoo",
        )
    return items[:MAX_LAUNCHABLES]


class RemoteDesktopBridge:
    """Callbacks into Jugoo services; safe to call from the remote server thread."""

    def __init__(
        self,
        *,
        get_hyprland_snapshot: Callable[[], Any] | None = None,
        focus_window: Callable[[str], None] | None = None,
        list_notifications: Callable[[], Sequence[NotificationSnapshot]] | None = None,
        dismiss_notification: Callable[[int], bool] | None = None,
        reply_notification: Callable[[int, str], bool] | None = None,
        ask_jugoo: Callable[[str], None] | None = None,
        list_launchables: Callable[[], Sequence[dict[str, Any]]] | None = None,
        launch_app: Callable[[str], bool] | None = None,
        run_action: Callable[[str], bool] | None = None,
        get_stats: Callable[[], tuple[float | None, float | None]] | None = None,
        read_processes: Callable[[], str] = read_process_table,
        keystrokes: Callable[[tuple[str, ...] | list[str]], None] = run_wtype,
        sleeper: Callable[[float], None] = time.sleep,
        clipboard: Callable[[str], bool] = copy_to_clipboard,
    ) -> None:
        self._get_hyprland = get_hyprland_snapshot
        self._focus = focus_window
        self._list_notifications = list_notifications
        self._dismiss = dismiss_notification
        self._reply = reply_notification
        self._ask_jugoo = ask_jugoo
        self._list_launchables = list_launchables
        self._launch_app = launch_app
        self._run_action = run_action
        self._get_stats = get_stats
        self._read_processes = read_processes
        self._activity = ActivityTracker()
        self._keystrokes = keystrokes
        self._sleep = sleeper
        self._clipboard = clipboard

    def windows_message(self) -> dict[str, Any]:
        snapshot = self._get_hyprland() if self._get_hyprland else None
        return {"t": "windows", "items": windows_payload(snapshot)}

    def notifications_message(self) -> dict[str, Any]:
        items = self._list_notifications() if self._list_notifications else ()
        return {"t": "notifs", "items": notifications_payload(items)}

    def launchables_message(self) -> dict[str, Any]:
        items = list(self._list_launchables()) if self._list_launchables else []
        return {"t": "launchables", "items": items[:MAX_LAUNCHABLES]}

    def sync_messages(self) -> list[dict[str, Any]]:
        return [
            self.windows_message(),
            self.notifications_message(),
            self.launchables_message(),
        ]

    def activity_message(self) -> dict[str, Any]:
        snapshot = self._get_hyprland() if self._get_hyprland else None
        cpu: float | None = None
        ram: float | None = None
        if self._get_stats is not None:
            try:
                cpu, ram = self._get_stats()
            except Exception:
                LOGGER.exception("no se pudieron leer CPU y RAM")
        try:
            processes = self._read_processes()
        except Exception:
            LOGGER.exception("no se pudo leer la tabla de procesos")
            processes = ""
        return self._activity.update(
            windows_payload(snapshot),
            processes=processes,
            cpu=cpu,
            ram=ram,
        )

    def focus(self, address: object) -> bool:
        if not isinstance(address, str):
            return False
        cleaned = address.strip()
        if not cleaned or self._focus is None:
            return False
        # Hyprland addresses are hex like 0x1234abcd
        if not re.fullmatch(r"0x[0-9a-fA-F]+", cleaned):
            return False
        self._focus(cleaned)
        return True

    def dismiss(self, notification_id: object) -> bool:
        if not isinstance(notification_id, int) or notification_id < 1:
            return False
        if self._dismiss is None:
            return False
        return bool(self._dismiss(notification_id))

    def reply(self, notification_id: object, text: object) -> bool:
        if not isinstance(notification_id, int) or notification_id < 1:
            return False
        message = clean_text(text).strip()
        if not message or self._reply is None:
            return False
        return bool(self._reply(notification_id, message))

    def launch(self, app_id: object) -> tuple[bool, str]:
        if not isinstance(app_id, str):
            return False, "App inválida"
        ident = app_id.strip()
        if ident.startswith("action:"):
            name = ident.removeprefix("action:").strip()
            if not name or self._run_action is None:
                return False, "Acción no disponible"
            if not self._run_action(name):
                return False, f"No se pudo ejecutar «{name}»"
            return True, f"Acción «{name}»"
        if not _DESKTOP_ID_RE.fullmatch(ident) or self._launch_app is None:
            return False, "App no permitida"
        allowed = {
            str(item.get("id"))
            for item in (self._list_launchables() if self._list_launchables else ())
            if isinstance(item, dict)
        }
        if allowed and ident not in allowed:
            return False, "App no está en tu lista remota"
        if not self._launch_app(ident):
            return False, "No se pudo abrir"
        return True, "Abriendo…"

    def ask(self, target: object, text: object) -> tuple[bool, str]:
        if target not in ASK_TARGETS:
            return False, "Destino desconocido"
        message = clean_text(text).strip()
        if not message:
            return False, "Escribe una orden"
        if target == "jugoo":
            if self._ask_jugoo is None:
                return False, "Jugoo ask no está disponible"
            self._ask_jugoo(message)
            return True, "Enviado a Jugoo"
        snapshot = self._get_hyprland() if self._get_hyprland else None
        windows = snapshot_windows(snapshot)
        focused = ""
        if snapshot is not None and snapshot.active_window is not None:
            focused = snapshot.active_window.address or ""
        window = find_target_window(windows, str(target), focused=focused)
        if window is None:
            label = "Cursor" if target == "cursor" else "ChatGPT"
            return False, f"No encontré {label} abierto"
        if self._focus is not None:
            self._focus(window.address)
            self._sleep(0.35)
        open_chat = ("-M", "ctrl", "l", "-m", "ctrl") if target == "cursor" else None
        ok = paste_and_submit(
            message,
            open_chat=open_chat,
            keystrokes=self._keystrokes,
            sleeper=self._sleep,
            clipboard=self._clipboard,
        )
        if not ok:
            return False, "No se pudo escribir la orden"
        label = "Cursor" if target == "cursor" else "ChatGPT"
        return True, f"Enviado a {label}"
