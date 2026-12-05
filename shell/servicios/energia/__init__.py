"""Power-management services."""

from .idle import (
    DEFAULT_LOCK_MINUTES,
    DEFAULT_SUSPEND_MINUTES,
    NEVER,
    TIMEOUT_CHOICES,
    IdleTimeouts,
    apply_idle_timeouts,
    parse_timeout_minutes,
    render_hypridle_conf,
    timeouts_from_settings,
)
from .lock_wallpaper import (
    MODE_FIXED,
    MODE_RANDOM,
    WALLPAPER_MODES,
    apply_lock_wallpaper_setting,
    preview_wallpaper_path,
    resolve_lock_wallpaper,
    run_hyprlock,
    settings_for_lock,
)
from .power import PowerService

__all__ = [
    "DEFAULT_LOCK_MINUTES",
    "DEFAULT_SUSPEND_MINUTES",
    "MODE_FIXED",
    "MODE_RANDOM",
    "NEVER",
    "TIMEOUT_CHOICES",
    "WALLPAPER_MODES",
    "IdleTimeouts",
    "PowerService",
    "apply_idle_timeouts",
    "apply_lock_wallpaper_setting",
    "parse_timeout_minutes",
    "preview_wallpaper_path",
    "render_hypridle_conf",
    "resolve_lock_wallpaper",
    "run_hyprlock",
    "settings_for_lock",
    "timeouts_from_settings",
]
