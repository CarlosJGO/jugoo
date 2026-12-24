"""Stable Linux identity for Jugoo. No GTK imports so installers can use it headless."""

from __future__ import annotations

from pathlib import Path

APPLICATION_ID = "com.jugoo.Shell"
APPLICATION_NAME = "Jugoo"
APPLICATION_COMMENT = "Desktop shell para Hyprland"
ICON_NAME = APPLICATION_ID
COMMAND_NAME = "jugoo"

# Hyprland `class` / Wayland app_id. Must stay identical to APPLICATION_ID.
WAYLAND_APP_ID = APPLICATION_ID

TITLE_BAR = APPLICATION_NAME
TITLE_POWER_MENU = f"{APPLICATION_NAME} Power Menu"
TITLE_POWER_CONFIRM = f"{APPLICATION_NAME} Power Confirm"
TITLE_WORKSPACE_PANEL = f"{APPLICATION_NAME} Workspace Panel"
TITLE_WORKSPACE_AUDIO = f"{APPLICATION_NAME} Workspace Audio"
TITLE_NOTIFICATIONS = f"{APPLICATION_NAME} Notifications"
TITLE_NOTIFICATION_DECK = f"{APPLICATION_NAME} Notification Deck"
TITLE_NOTIFICATION_TOAST = f"{APPLICATION_NAME} Notification Toast"
TITLE_ASSISTANT = f"{APPLICATION_NAME} Assistant"
TITLE_CONTROL_CENTER = f"{APPLICATION_NAME} Control Center"
TITLE_NETWORK_PANEL = f"{APPLICATION_NAME} Network Panel"
TITLE_BLUETOOTH_PANEL = f"{APPLICATION_NAME} Bluetooth Panel"
TITLE_MEDIA_POPUP = f"{APPLICATION_NAME} Media Popup"
TITLE_VOLUME_OSD = f"{APPLICATION_NAME} Volume OSD"
TITLE_CLOCK_CALENDAR = f"{APPLICATION_NAME} Clock Calendar"
TITLE_TASKS = f"{APPLICATION_NAME} Tasks"
TITLE_MEMORY_POPUP = f"{APPLICATION_NAME} Memory Popup"
TITLE_APP_LAUNCHER = f"{APPLICATION_NAME} Launcher"
TITLE_QT_CENTER = f"{APPLICATION_NAME} Qt Center"
TITLE_QT_CLIPBOARD = f"{APPLICATION_NAME} Qt Clipboard"
TITLE_QT_EMOJI = f"{APPLICATION_NAME} Qt Emoji"
TITLE_QT_NOTIFICATIONS = f"{APPLICATION_NAME} Qt Notifications"
TITLE_QT_NOTIFICATION_TOAST = f"{APPLICATION_NAME} Qt Notification Toast"
TITLE_QT_NOTIFICATION_DECK = f"{APPLICATION_NAME} Qt Notification Deck"
TITLE_QT_VOLUME_OSD = f"{APPLICATION_NAME} Qt Volume OSD"
TITLE_QT_POWER = f"{APPLICATION_NAME} Qt Power Menu"
TITLE_QT_BLUETOOTH = f"{APPLICATION_NAME} Qt Bluetooth Panel"
TITLE_QT_NETWORK = f"{APPLICATION_NAME} Qt Network Panel"
TITLE_QT_TASKS = f"{APPLICATION_NAME} Qt Tasks Panel"
TITLE_QT_WEATHER = f"{APPLICATION_NAME} Qt Weather Panel"
TITLE_QT_CRONO = f"{APPLICATION_NAME} Qt Crono"
TITLE_QT_RADIAL = f"{APPLICATION_NAME} Qt Radial Launcher"


def qt_toast_title(slot: int) -> str:
    return f"{TITLE_QT_NOTIFICATION_TOAST} Slot {int(slot)}"


def qt_compositor_title(base_title: str) -> str:
    """Hyprland-visible title for Qt windows.

    QGuiApplication.setApplicationDisplayName(TITLE_QT_CENTER) makes Wayland
    report ``"{base} — Jugoo Qt Center"``. Spawn rules and hyprctl selectors
    must use this full string (exact match), same as GTK popup titles.
    """
    return f"{base_title} — {TITLE_QT_CENTER}"
TITLE_RADIAL_LAUNCHER = f"{APPLICATION_NAME} Radial Launcher"
TITLE_CLIPBOARD_PICKER = f"{APPLICATION_NAME} Clipboard"
TITLE_EMOJI_PICKER = f"{APPLICATION_NAME} Emoji"
TITLE_SETTINGS = f"{APPLICATION_NAME} Configuraciones"
TITLE_PINNED_OVERFLOW = f"{APPLICATION_NAME} Pinned Overflow"
TITLE_APP_MENU = f"{APPLICATION_NAME} App Menu"
TITLE_AI_PROMPT = f"{APPLICATION_NAME} AI Prompt"

_LOGO_CANDIDATES = (
    f"{APPLICATION_ID}.svg",
    f"{APPLICATION_ID}.png",
    "jugoo.svg",
    "jugoo.png",
    "logo.svg",
    "logo.png",
    "icon.svg",
    "icon.png",
)


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def assets_dir() -> Path:
    return Path(__file__).resolve().parent / "assets"


def discover_logo(directory: Path | None = None) -> Path | None:
    """Return the first official logo asset, ignoring placeholder files."""
    root = directory if directory is not None else assets_dir()
    if not root.is_dir():
        return None
    for name in _LOGO_CANDIDATES:
        path = root / name
        if not path.is_file():
            continue
        if "placeholder" in path.stem.casefold():
            continue
        return path
    return None
