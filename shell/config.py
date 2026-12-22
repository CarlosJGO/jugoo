"""User-editable shell configuration that cannot be expressed in GTK CSS."""

from __future__ import annotations

import os

# Theme catalog entry from ``themes/<name>.toml``.
ACTIVE_THEME = "space"
# Adaptive color. ``off`` paints the TOML. Anything else replaces the theme
# colors in the shell and leaves night mode, SDDM and workspace accents alone.
COLOR_MODE = "wallpaper"
COLOR_MONITOR = ""
COLOR_MANUAL = ""
# 0 flattens a colored bar toward gray. 100 keeps the source tint.
COLOR_CHROMA = 85
# Seconds between captures after the picture changes. A still frame stretches it.
COLOR_INTERVAL_S = "2"
HYPRLAND_THEME_EXPORT_PATH = "~/.config/hypr/config/jugoo_theme_generated.lua"

# Settings Center overlay (same layer-shell family as Search/Clipboard/Emoji).
SETTINGS_CARD_WIDTH = 780
SETTINGS_CARD_HEIGHT = 560
# Unified control center: three sibling panels, shared height, flexible center width.
CONTROL_CENTER_LEFT_WIDTH = 200
CONTROL_CENTER_RIGHT_WIDTH = 220
CONTROL_CENTER_CENTER_MIN_WIDTH = 440
CONTROL_CENTER_CENTER_SETTINGS_WIDTH = 560
CONTROL_CENTER_HEIGHT = 560
CONTROL_CENTER_GAP = 0
CONTROL_CENTER_CHROME = 24  # shell padding
CONTROL_CENTER_WIDTH = (
    CONTROL_CENTER_LEFT_WIDTH
    + CONTROL_CENTER_CENTER_MIN_WIDTH
    + CONTROL_CENTER_RIGHT_WIDTH
    + CONTROL_CENTER_CHROME
)
CONTROL_CENTER_SETTINGS_WIDTH = (
    CONTROL_CENTER_LEFT_WIDTH
    + CONTROL_CENTER_CENTER_SETTINGS_WIDTH
    + CONTROL_CENTER_RIGHT_WIDTH
    + CONTROL_CENTER_CHROME
)

# ``None`` mirrors Hyprland exactly. Set an integer to retain empty targets 1..N.
PERSISTENT_WORKSPACES: int | None = None

# Number of consecutive Hyprland workspaces represented by one draggable block.
WORKSPACES_PER_BLOCK = 3

# Layer-shell top inset. 0 anchors the bar flush with the monitor edge (y=0).
TOP_MARGIN = 0

# Bar height in px. Grows by itself when the widgets need more (widget_sizes.py).
BAR_HEIGHT = 55
# Size of the bar widgets, in %: all of them, and those set by hand ({"tray": 90}).
BAR_WIDGET_SCALE = 100
BAR_WIDGET_SCALES_JSON = "{}"

# Retract the top bar when a floating window intrudes into its strip.
BAR_RETRACT_ENABLED = True
# The bar never shows on these workspaces, whatever is open there.
BAR_HIDDEN_WORKSPACES = ("gaming",)
BAR_RETRACT_POLL_MS = 32
BAR_RETRACT_GAP_PX = 4
BAR_RETRACT_ANIM_TICK_MS = 16

# Optional shell chrome (safe to disable; core bar still works).
SHELL_ANIMATIONS_ENABLED = True
STARFIELD_ENABLED = True
DISINTEGRATE_CLOSE_ENABLED = True
KEYBOARD_CAT_ENABLED = True
# The cat sways while music plays (reuses the visualizer levels; no extra capture).
KEYBOARD_CAT_DANCE_ENABLED = True
# Laptop battery icon + percent in the bar (auto-hidden when there is no battery).
BATTERY_INDICATOR_ENABLED = True
# Important notifications at 20 % and 10 % (never on machines without a battery).
BATTERY_ALERTS_ENABLED = True
# Game features as a whole: gaming workspace (Hyprland), Steam panel, weekly
# 'Para ti' refresh and game mode. Off = none of them run.
GAMING_FEATURES_ENABLED = True
# Performance profile while something runs in the gaming workspace.
POWER_GAME_MODE_ENABLED = True
# Power profile chosen from the CPU load (performance/balanced) and low battery (saver).
POWER_AUTO_ENABLED = True
# The cat turns into a ring while the system downloads or updates.
DOWNLOAD_RING_ENABLED = True
# Open-app icons that slide in from the left screen edge.
APP_DOCK_ENABLED = True
WORKSPACE_MINI_CAVA_ENABLED = True
AUDIO_VISUALIZER_ENABLED = True

# Screen-edge padding when clamping anchored popups.
POPUP_EDGE_MARGIN = 8

# Volume OSD auto-hide delay after the last default-sink volume/mute/output change.
VOLUME_OSD_HIDE_DELAY_MS = 1200

# GTK 3 exposes these through widget APIs rather than its CSS property set.
WORKSPACE_BUTTON_SPACING = 4
APPLICATION_ICON_SPACING = 6
APPLICATION_ICON_SIZE = 18
FOCUSED_APPLICATION_ICON_SIZE = 21
WORKSPACE_MINI_CAVA_BARS = 7
WORKSPACE_MINI_CAVA_FPS = 18
ACTIVE_WINDOW_ICON_SIZE = 24
ACTIVE_WINDOW_CONTENT_SPACING = 8
# How long the cava volume % stays “punched” after a change (gamefeel).
ACTIVE_WINDOW_VOLUME_FLASH_MS = 900
# Stable pixel width for the active-window block (title length must not affect bar layout).
ACTIVE_WINDOW_WIDTH = 280
WORKSPACE_VISIBLE_ICON_LIMIT = 4
WORKSPACE_POPUP_OFFSET = 6
# Audio refreshes on `pactl subscribe` events; this is only the safety re-check.
AUDIO_POLL_INTERVAL_SEC = 30.0

# Clock display formats (strftime).
CLOCK_TIME_FORMAT = "%I:%M %p"
CLOCK_DATE_FORMAT = "%a · %d %b"

# Keyboard cat: one folder per cat under shell/assets/cat/keyboard/.
KEYBOARD_CAT_STYLE = "morado"
# Swap to a random cat: "off", "time" (every N minutes) or "presses" (every N
# key presses/clicks). The chosen cat above stays the base one.
KEYBOARD_CAT_ROTATION = "off"
KEYBOARD_CAT_ROTATION_MINUTES = 15
KEYBOARD_CAT_ROTATION_PRESSES = 500
# Pixel size is derived from pinned-apps / sibling height.
# Keep 0 so the glyph can sit flush on the bar floor.
KEYBOARD_CAT_VERTICAL_INSET = 0

# Tasks module.
TASKS_PATH = "tasks.json"
TASKS_ICON_SIZE = 16
TASKS_POPUP_OFFSET = 8
TASKS_POPUP_WIDTH = 380
TASKS_POPUP_MAX_HEIGHT = 520
TASKS_ROLLOVER_INTERVAL_SEC = 30
CLOCK_CALENDAR_TASKS_MAX_HEIGHT = 220

# Background task watcher (separate process; does not keep Llama loaded).
TASK_WATCHER_ENABLED = True
TASK_WATCHER_POLL_INTERVAL_SEC = 45
TASK_WATCHER_DISTRACTION_THRESHOLD_SEC = 20 * 60
TASK_WATCHER_URGENT_WINDOW_SEC = 2 * 60 * 60
TASK_WATCHER_FUTURE_HORIZON_SEC = 8 * 60 * 60
TASK_WATCHER_REMINDER_COOLDOWN_SEC = 60 * 60
TASK_WATCHER_SNOOZE_SHORT_SEC = 15 * 60
TASK_WATCHER_SNOOZE_LONG_SEC = 60 * 60
TASK_WATCHER_MAX_REMINDERS_PER_OCCURRENCE = 4
TASK_WATCHER_NOTIFICATION_TIMEOUT_MS = 12000
TASK_WATCHER_AI_ENABLED = True
TASK_WATCHER_AI_BINARY = "llama-cli"
# Optional local model (llama.cpp). Default: $XDG_DATA_HOME/jugoo/models/.
TASK_WATCHER_AI_MODEL_PATH = os.path.join(
    os.environ.get("XDG_DATA_HOME") or "~/.local/share",
    "jugoo", "models", "llama-3.1-8b-instruct-q6_k.gguf",
)
TASK_WATCHER_AI_CONTEXT_SIZE = 1024
TASK_WATCHER_AI_MAX_TOKENS = 128
TASK_WATCHER_AI_TIMEOUT_SEC = 15
TASK_STARTUP_BRIEFING_ENABLED = True
TASK_STARTUP_BRIEFING_MAX_TOKENS = 120
# Mild creativity for briefing only (reminders keep llama-cli defaults).
TASK_STARTUP_BRIEFING_TEMPERATURE = 0.9
TASK_STARTUP_BRIEFING_TOP_P = 0.92
TASK_STARTUP_BRIEFING_REPEAT_PENALTY = 1.12
TASK_WATCHER_AI_NGL = 99
TASK_WATCHER_AI_BATCH_SIZE = 32
TASK_WATCHER_AI_THREADS = 2
TASK_WATCHER_AI_LAYER_COUNT = 32
TASK_WATCHER_RESOURCE_MONITOR_ENABLED = True
TASK_WATCHER_MINIMUM_VRAM_MARGIN_BYTES = 64 * 1024 * 1024
TASK_WATCHER_MAXIMUM_GPU_USAGE_PERCENT = 80.0
TASK_WATCHER_MINIMUM_AVAILABLE_RAM_BYTES = 1536 * 1024 * 1024
TASK_WATCHER_COMPUTE_OVERHEAD_BYTES = 64 * 1024 * 1024
TASK_WATCHER_QUIET_AFTER_INTERVALS = 2
TASK_WATCHER_STALE_AFTER_INTERVALS = 3

# System statistics module. Color steps and the GPU fan start are editable
# from the Estadísticas settings page; the service reads these live.
SYSTEM_STATS_UPDATE_INTERVAL = 1
# How the bar shows stats: detailed (CPU/RAM/fan) | icon (fan only, data on hover) | hidden.
STATS_DISPLAY_MODE = "detailed"
STATS_SECTION_SPACING = 12
STATS_CPU_BAR_WIDTH = 52
STATS_CPU_BAR_TEMP_MIN_C = 30.0
STATS_CPU_BAR_TEMP_MAX_C = 95.0
STATS_CPU_COLD_C = 50
STATS_CPU_NORMAL_C = 75
STATS_CPU_WARM_C = 85
STATS_GPU_COLD_C = 49
STATS_GPU_NORMAL_C = 72
STATS_GPU_FAN_START_C = 50
STATS_GPU_FAN_ICON_SIZE = 20

# System tray module.
TRAY_ICON_SIZE = 16
TRAY_ICON_PADDING = 4
TRAY_SLOT_SIZE = TRAY_ICON_SIZE + (TRAY_ICON_PADDING * 2)
TRAY_ITEM_SPACING = 4
TRAY_STACKED = False

# Network module (NetworkManager-backed service).
NETWORK_ICON_SIZE = 16
NETWORK_REFRESH_DEBOUNCE_MS = 200
NETWORK_FALLBACK_POLL_SEC = 30
NETWORK_CONNECTIVITY_FOLLOWUP_DELAYS_MS = (200, 800, 2000, 5000)
NETWORK_WIFI_SCAN_FOLLOWUP_DELAYS_MS = (300, 1200, 3000)

# Weather in the bar (MET Norway). The chosen city always wins over GeoClue.
CLIMA_MOSTRAR = True
CLIMA_AUTOMATICA = True
CLIMA_UNIDAD = "c"

# Control center popup.
CONTROL_CENTER_POPUP_OFFSET = 6
CONTROL_CENTER_POPUP_WIDTH = 400
CONTROL_CENTER_POPUP_MAX_HEIGHT = 560

# Power menu module.
POWER_ICON_SIZE = 16
POWER_MENU_OFFSET = 6

# Notifications D-Bus server (org.freedesktop.Notifications).
NOTIFICATIONS_BUS_NAME = "org.freedesktop.Notifications"
NOTIFICATIONS_DEV_BUS_NAME = "org.freedesktop.Notifications.ShellDev"
NOTIFICATIONS_OBJECT_PATH = "/org/freedesktop/Notifications"
NOTIFICATIONS_INTERFACE = "org.freedesktop.Notifications"
NOTIFICATIONS_PRODUCTION_RETRY_SEC = 5

# Bar button.
NOTIFICATION_ICON_SIZE = 16
NOTIFICATIONS_BELL_ANIMATION_MS = 650

# History persistence.
NOTIFICATIONS_HISTORY_PATH = "notifications.json"
NOTIFICATIONS_MAX_HISTORY = 200
NOTIFICATIONS_PAUSED_DEFAULT = False

# Popup list.
NOTIFICATION_POPUP_OFFSET = 10
NOTIFICATION_POPUP_WIDTH = 360
NOTIFICATION_POPUP_MAX_HEIGHT = 540
NOTIFICATION_POPUP_ICON_SIZE = 20
NOTIFICATION_POPUP_ROW_BODY_LINES = 4
NOTIFICATION_POPUP_LIST_SPACING = 6
# Chrome maps first. Each block then slides in on its own; the next one waits
# this long so a batch already in memory still stacks one by one. The row
# duration is how long that block (and the window) takes to grow.
NOTIFICATION_POPUP_REVEAL_STAGGER_MS = 120
NOTIFICATION_POPUP_ROW_APPEAR_MS = 200

# Grouped notifications as a card that slides out from behind the popup
# (separate window that Hyprland slides with its windowsMove animation).
# How long Hyprland's windowsMove takes (speed 5 in hypr/config/animations.lua
# = 500 ms); the next group only loads after it.
NOTIFICATIONS_DECK_DURATION_MS = 500
NOTIFICATIONS_DECK_DIRECTION = "auto"  # auto | left | right
NOTIFICATIONS_DECK_REDUCED_MOTION = False
# Popup ∪ card form one hover region, read from Hyprland's pointer position
# every NOTIFICATIONS_HOVER_POLL_MS while the popup is open. The card goes
# back once the pointer has been out of it for NOTIFICATIONS_DECK_HOVER_GRACE_MS.
NOTIFICATIONS_DECK_HOVER_GRACE_MS = 120
# The pointer must rest this long on a parent before the card acts on it.
NOTIFICATIONS_DECK_HOVER_INTENT_MS = 140
NOTIFICATIONS_HOVER_POLL_MS = 40
# Laying out a long list takes ~1 ms per row; past this the card says "y N más".
NOTIFICATIONS_DECK_MAX_ROWS = 30
# The card is the popup minus this inset per side, so at rest no edge shows.
NOTIFICATION_DECK_INSET = 6
# Width still tucked under the popup when the card is out.
NOTIFICATION_DECK_OVERLAP = 18

# Timeouts (milliseconds). 0 = persist until manually dismissed.
NOTIFICATIONS_DEFAULT_TIMEOUT_MS = 5000
NOTIFICATIONS_CRITICAL_TIMEOUT_MS = 15000
NOTIFICATIONS_CRITICAL_PERSIST = True

# Incoming toast (separate from history popup).
NOTIFICATIONS_TOAST_ENABLED = True
NOTIFICATIONS_MAX_VISIBLE_TOASTS = 3
NOTIFICATIONS_TOAST_STACK_STEP = 88
NOTIFICATIONS_TOAST_WIDTH = 340
NOTIFICATIONS_TOAST_MAX_HEIGHT = 96
NOTIFICATIONS_TOAST_TIMEOUT_MS = 5000
# No toast/sound when the sender has a window on the active workspace (critical still shows).
NOTIFICATIONS_SUPPRESS_ON_ACTIVE_WORKSPACE = True

# Fullscreen "whisper": own compact HUD chip (not a scaled-down toast).
NOTIFICATIONS_WHISPER_WIDTH = 300
NOTIFICATIONS_WHISPER_MAX_HEIGHT = 34
NOTIFICATIONS_WHISPER_ICON_SIZE = 14
NOTIFICATIONS_WHISPER_MAX_VISIBLE = 1
NOTIFICATIONS_WHISPER_TIMEOUT_MS = 3200
NOTIFICATIONS_WHISPER_CRITICAL_TIMEOUT_MS = 5500
NOTIFICATIONS_WHISPER_TOP_MARGIN = 14

# Assistant card (startup briefing / Jugoo speaking). Separate from toasts.
ASSISTANT_CARD_WIDTH = 420
ASSISTANT_CARD_MAX_HEIGHT = 420
ASSISTANT_CARD_MESSAGE_MAX_HEIGHT = 300
ASSISTANT_ICON_SIZE = 32
ASSISTANT_TOP_MARGIN = 56
AI_PROMPT_TOP_MARGIN = 52
AI_PROMPT_WIDTH = 520
ASSISTANT_SLIDE_PX = 10

# History grouping: "summary" = by contacto/título (WhatsApp-style);
# "app" = todas las de una app juntas. EXCEPTIONS flips the default per app key.
NOTIFICATIONS_GROUPING_MODE = "summary"
NOTIFICATIONS_GROUPING_EXCEPTIONS = ""

# Sound (non-blocking; shell works without the file).
NOTIFICATIONS_SOUND_ENABLED = True
NOTIFICATIONS_SOUND_PATH = "assets/notification.ogg"
# File chosen in Settings; empty = the one above.
NOTIFICATIONS_SOUND_CUSTOM_PATH = ""
NOTIFICATIONS_SOUND_MAX_EXECUTIONS_PER_WINDOW = 3
NOTIFICATIONS_SOUND_WINDOW_SECONDS = 60
NOTIFICATIONS_SOUND_BLOCK_DURATION_SECONDS = 60

# Icon cache for image-data hints (outside the config tree).
NOTIFICATIONS_ICON_CACHE_DIR = ".cache/waybar-shell/notification-icons"

# MPRIS media service.
MEDIA_MPRIS_PREFIX = "org.mpris.MediaPlayer2."
MEDIA_OBJECT_PATH = "/org/mpris/MediaPlayer2"
MEDIA_PLAYER_INTERFACE = "org.mpris.MediaPlayer2.Player"
MEDIA_ROOT_INTERFACE = "org.mpris.MediaPlayer2"
MEDIA_DBUS_PROPERTIES = "org.freedesktop.DBus.Properties"
MEDIA_REFRESH_DEBOUNCE_MS = 150
MEDIA_TRACK_CHANGE_REFRESH_MS = 300
MEDIA_POSITION_POLL_MS = 1000
MEDIA_ARTWORK_CACHE_DIR = ".cache/waybar-shell/media-artwork"
MEDIA_ARTWORK_DOWNLOAD_TIMEOUT_SEC = 8
MEDIA_POPUP_OFFSET = 6
MEDIA_POPUP_WIDTH = 320
MEDIA_POPUP_MAX_HEIGHT = 520
MEDIA_ARTWORK_SIZE = 200
MEDIA_STRAWBERRY_DESKTOP_IDS = (
    "org.strawberrymusicplayer.strawberry.desktop",
    "strawberry.desktop",
)
MEDIA_STRAWBERRY_COMMAND = "strawberry"
MEDIA_STRAWBERRY_IDLE_KILL_SEC = 60
MEDIA_STRAWBERRY_PLAY_POLL_MS = 400
MEDIA_STRAWBERRY_PLAY_POLL_MAX_MS = 15_000
MEDIA_STRAWBERRY_PLAY_RETRY_MS = 500
# Coalesce MPRIS Volume writes while dragging the popup slider.
MEDIA_VOLUME_FLUSH_MS = 40
# Strawberry volume step for global binds (MainMod+Shift+F9/F11).
MEDIA_STRAWBERRY_VOLUME_STEP = 0.05

# Pinned application dock (in-bar; overflow drops below the strip).
PINNED_APPS_VISIBLE_LIMIT = 9
# Apps per ring of the pinned-apps radial; above it the radial grows outward.
RADIAL_RING_LIMIT = 8
PINNED_APP_ICON_SIZE = 20
PINNED_APP_SPACING = 2
PINNED_OVERFLOW_OFFSET = 4
# Cap overflow / dock-menu height so long pin lists scroll instead of growing forever.
# Extras hugs content; this is only the scroll ceiling (~2–3 icon rows).
PINNED_OVERFLOW_MAX_HEIGHT = 112
PINNED_APP_MENU_MAX_HEIGHT = 340
PINNED_APPS_PATH = "pinned-apps.json"

# Application launcher overlay (Super+Space).
LAUNCHER_WIDTH = 440
LAUNCHER_MAX_HEIGHT = 520
LAUNCHER_ROW_ICON_SIZE = 28
LAUNCHER_LIST_SPACING = 2

# Steam games catalog. Libraries come from Steam's libraryfolders.vdf; these
# extra paths (separated by ";" or ":") only back it up when it misses one.
STEAM_EXTRA_LIBRARY_PATHS = ""
STEAM_PREFS_PATH = "steam-prefs.json"
# Missing covers come from Steam's CDN by appid unless this is off (local only).
STEAM_ARTWORK_DOWNLOAD_ENABLED = True
STEAM_ARTWORK_DOWNLOAD_TIMEOUT_SEC = 8
# Right-edge games panel (full height). Card covers keep Steam's 2:3 capsule ratio.
STEAM_PANEL_WIDTH = 460
# Minimum cover width: the grid fits as many columns as allow it, then widens covers to fill the row.
STEAM_CARD_WIDTH = 112
# Extra appids to hide (separated by ; , or spaces), added to those in steam-prefs.json.
STEAM_IGNORED_APPIDS = ""
STEAM_SHOW_IGNORED = False

# Clipboard picker (Super+V). History is local-only and never logged.
# Limits apply only to Jugoo persistence — never to the system clipboard.
CLIPBOARD_HISTORY_PATH = "clipboard-history.json"
CLIPBOARD_IMAGES_DIR = "clipboard/images"
CLIPBOARD_HISTORY_LIMIT = 200
CLIPBOARD_MAX_TEXT_BYTES = 1 * 1024 * 1024
CLIPBOARD_MAX_HISTORY_BYTES = 25 * 1024 * 1024
# Backward-compatible alias used by older imports/tests.
CLIPBOARD_MAX_ITEM_BYTES = CLIPBOARD_MAX_TEXT_BYTES
CLIPBOARD_PREVIEW_CHARS = 96
CLIPBOARD_PREVIEW_LINES = 2
CLIPBOARD_THUMBNAIL_SIZE = 56
# Split card: history list + full detail pane (same window).
CLIPBOARD_PICKER_WIDTH = 820
CLIPBOARD_PICKER_HEIGHT = 480
CLIPBOARD_LIST_WIDTH = 300
CLIPBOARD_DETAIL_IMAGE_MAX = 520

# Emoji picker (Super+period).
EMOJI_PICKER_COLUMNS = 9

# Hyprland workspace for music players: whatever sounds there counts as music.
MUSIC_WORKSPACE = "Musica"

# Audio visualizer (PipeWire monitor sampling for the active-window block).
AUDIO_VISUALIZER_STYLE = "cava"
AUDIO_VISUALIZER_BAR_COUNT = 14
AUDIO_VISUALIZER_FPS = 14
AUDIO_VISUALIZER_INTERVAL_MS = 1000 // AUDIO_VISUALIZER_FPS
AUDIO_VISUALIZER_PCM_RATE = 16000
AUDIO_VISUALIZER_PCM_CHANNELS = 1
AUDIO_VISUALIZER_PCM_LATENCY = 256
