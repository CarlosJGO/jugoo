"""XDG-compliant locations for runtime data produced by the shell."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from .config import (
    CLIPBOARD_HISTORY_PATH,
    CLIPBOARD_IMAGES_DIR,
    PINNED_APPS_PATH,
    STEAM_PREFS_PATH,
    TASKS_PATH,
)

_APP_DIRECTORY = "waybar-shell"


def xdg_data_dir() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / _APP_DIRECTORY


def xdg_cache_dir() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / _APP_DIRECTORY


def xdg_runtime_dir() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime:
        return Path(runtime) / "jugoo"
    return Path(f"/tmp/jugoo-{os.getuid()}")


def notifications_history_path() -> Path:
    return xdg_data_dir() / "notifications.json"


def pinned_apps_path() -> Path:
    return xdg_data_dir() / PINNED_APPS_PATH


def steam_prefs_path() -> Path:
    return xdg_data_dir() / STEAM_PREFS_PATH


def steam_library_path() -> Path:
    """Weekly export of the whole Steam library (hours, dates, tags) behind «Para ti»."""
    return xdg_data_dir() / "steam-biblioteca.json"


def power_profile_path() -> Path:
    """Power profile the user chose: cpufreq forgets it on every boot."""
    return xdg_data_dir() / "perfil-energia.json"


def cursor_backup_path() -> Path:
    """GTK cursor theme from before a Jugoo cursor was chosen, to give it back."""
    return xdg_data_dir() / "cursor-anterior.json"


def tasks_path() -> Path:
    return xdg_data_dir() / TASKS_PATH


def briefing_path() -> Path:
    """Last startup briefing message (single entry, next to tasks.json)."""
    return xdg_data_dir() / "briefing.json"


def alarms_path() -> Path:
    """Alarms of the timer window."""
    return xdg_data_dir() / "alarmas.json"


def chat_diary_path() -> Path:
    """How much each app is used, and what the cat already said (servicios/charla)."""
    return xdg_data_dir() / "charla.json"


def greeting_path() -> Path:
    """When the cat last said hello, and which phrases it used (servicios/saludo)."""
    return xdg_data_dir() / "saludo.json"


def reminders_path() -> Path:
    """What the cat was asked to remember (servicios/recordatorios)."""
    return xdg_data_dir() / "recordatorios.json"


def memory_path() -> Path:
    """What the cat was told and later answers (servicios/memoria)."""
    return xdg_data_dir() / "memoria.json"


def notebook_path() -> Path:
    """Shopping lists, expenses and habits kept by the cat."""
    return xdg_data_dir() / "libreta.json"


def lessons_path() -> Path:
    """What the cat was taught: «cuando te diga X, haz Y»."""
    return xdg_data_dir() / "lecciones.json"


def unknown_phrases_path() -> Path:
    """What was asked to the cat and it did not understand."""
    return xdg_data_dir() / "frases-sin-entender.txt"


def ai_chat_path() -> Path:
    """Rolling conversation memory for the under-bar AI ask prompt."""
    return xdg_data_dir() / "ai_chat.json"


def reminder_state_path() -> Path:
    """Per-task reminder cooldown / mention bookkeeping (not user task data)."""
    return xdg_data_dir() / "reminder_state.json"


def clipboard_history_path() -> Path:
    return xdg_data_dir() / CLIPBOARD_HISTORY_PATH


def emoji_recents_path() -> Path:
    return xdg_data_dir() / "emoji_recents.json"


def clipboard_images_dir() -> Path:
    """Binary clipboard image store (relative paths live under this tree)."""
    return xdg_data_dir() / CLIPBOARD_IMAGES_DIR


def settings_path() -> Path:
    return xdg_data_dir() / "settings.json"


def vetoed_cats_path() -> Path:
    """Bar cats this user never wants to see, one per line. Jugoo only adds to it."""
    return xdg_data_dir() / "gatos-vetados.txt"


def user_app_shortcuts_path() -> Path:
    """User shortcuts (JSON source of truth; the Hyprland Lua file is generated)."""
    return xdg_data_dir() / "user-app-shortcuts.json"


def shortcut_descriptions_path() -> Path:
    """Descriptions the user wrote for base binds (overrides descripciones.json)."""
    return xdg_data_dir() / "atajos-descripciones.json"


def monitor_rules_path() -> Path:
    """Per-monitor mode/scale chosen in Configuración (the Hyprland Lua is generated)."""
    return xdg_data_dir() / "monitores.json"


def bluetooth_memory_path() -> Path:
    """Whether the user left Bluetooth on, and the last connected device."""
    return xdg_data_dir() / "bluetooth.json"


def aidyc_tasks_cache_path() -> Path:
    """Local cache/links for AIDYC tasks (source of truth remains AIDYC)."""
    return xdg_data_dir() / "aidyc_tasks_cache.json"


def aidyc_session_path() -> Path:
    """AIDYC login token for Jugoo tasks. The password is never stored."""
    return xdg_data_dir() / "aidyc_session.json"


def notification_icons_dir() -> Path:
    return xdg_cache_dir() / "notification-icons"


def steam_artwork_dir() -> Path:
    return xdg_cache_dir() / "steam-artwork"


def gtk_emoji_cache_path() -> Path:
    return xdg_cache_dir() / "gtk-emoji-en.data"


def media_artwork_dir() -> Path:
    return xdg_cache_dir() / "media-artwork"


def migrate_legacy_file(destination: Path, legacy_path: Path) -> None:
    """Copy a legacy state file once without overwriting the XDG location."""
    if destination.exists() or not legacy_path.is_file():
        return
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(legacy_path, destination)
    except OSError:
        # Migration is best-effort; normal startup must still work with no state.
        return
