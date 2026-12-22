"""MPRIS-backed media player monitoring and transport controls."""

from __future__ import annotations

import logging
import subprocess
import time
from dataclasses import replace
from typing import Any, Callable

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")

from gi.repository import Gio, GLib

_DBUS_TIMEOUT_MS = 3_000
_TRANSPORT_WAIT_MS = 8_000

from ...config import (
    MEDIA_DBUS_PROPERTIES,
    MEDIA_MPRIS_PREFIX,
    MEDIA_OBJECT_PATH,
    MEDIA_PLAYER_INTERFACE,
    MEDIA_POSITION_POLL_MS,
    MEDIA_REFRESH_DEBOUNCE_MS,
    MEDIA_ROOT_INTERFACE,
    MEDIA_STRAWBERRY_COMMAND,
    MEDIA_STRAWBERRY_DESKTOP_IDS,
    MEDIA_STRAWBERRY_IDLE_KILL_SEC,
    MEDIA_STRAWBERRY_PLAY_POLL_MAX_MS,
    MEDIA_STRAWBERRY_PLAY_POLL_MS,
    MEDIA_STRAWBERRY_PLAY_RETRY_MS,
    MEDIA_STRAWBERRY_VOLUME_STEP,
    MEDIA_TRACK_CHANGE_REFRESH_MS,
    MEDIA_VOLUME_FLUSH_MS,
)
from ...eventbus import EventBus
from ...models import MediaPlayerSnapshot, MediaSnapshot
from .media_artwork import MediaArtworkCache

MEDIA_CHANGED = "media_changed"
MEDIA_AUTO_PLAYER_ID = "__auto__"
MEDIA_DISPLAY_MODE_CHANGED = "media_display_mode_changed"
MEDIA_DISPLAY_WINDOW = "window"
MEDIA_DISPLAY_PLAYER = "player"

DBUS_BUS_NAME = "org.freedesktop.DBus"
DBUS_OBJECT_PATH = "/org/freedesktop/DBus"
DBUS_INTERFACE = "org.freedesktop.DBus"

_logger = logging.getLogger(__name__)

_SELECTION_PROPERTIES = frozenset({"PlaybackStatus"})
_CONTENT_PROPERTIES = frozenset(
    {
        "Metadata",
        "Identity",
        "CanPlay",
        "CanPause",
        "CanGoNext",
        "CanGoPrevious",
        "CanSeek",
        "CanControl",
        "LoopStatus",
    },
)
_VOLUME_PROPERTIES = frozenset({"Volume"})
_POSITION_PROPERTIES = frozenset({"Position"})

_LOOP_CYCLE = ("None", "Track", "Playlist")


def normalize_loop_status(raw: Any) -> str:
    value = str(raw or "None").strip()
    if value in _LOOP_CYCLE:
        return value
    return "None"


def normalize_playback_status(raw: Any) -> str:
    value = str(raw or "Stopped").strip().lower()
    if value == "playing":
        return "playing"
    if value == "paused":
        return "paused"
    return "stopped"


def metadata_field(metadata: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = metadata.get(key)
        if value is None:
            continue
        if isinstance(value, GLib.Variant):
            value = value.unpack()
        if isinstance(value, (list, tuple)):
            parts = [str(item).strip() for item in value if str(item).strip()]
            if parts:
                return ", ".join(parts)
            continue
        text = str(value).strip()
        if text:
            return text
    return ""


def metadata_int(metadata: dict[str, Any], key: str) -> int:
    value = metadata.get(key)
    if isinstance(value, GLib.Variant):
        value = value.unpack()
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


def parse_metadata_variant(metadata: Any) -> dict[str, Any]:
    if metadata is None:
        return {}
    if isinstance(metadata, GLib.Variant):
        metadata = metadata.unpack()
    if not isinstance(metadata, dict):
        return {}
    parsed: dict[str, Any] = {}
    for key, value in metadata.items():
        if isinstance(value, GLib.Variant):
            value = value.unpack()
        parsed[str(key)] = value
    return parsed


def dbus_property_names(changed_properties: Any, invalidated_properties: Any = None) -> set[str]:
    """Extract D-Bus property names from a PropertiesChanged payload."""
    names: set[str] = set()
    unpacked = changed_properties
    if isinstance(changed_properties, GLib.Variant):
        unpacked = changed_properties.unpack()
    if isinstance(unpacked, dict):
        names.update(str(key) for key in unpacked)
    if invalidated_properties:
        names.update(str(name) for name in invalidated_properties)
    return names


def _player_auto_sort_key(
    player: MediaPlayerSnapshot,
    activity_rank: dict[str, float],
) -> tuple[int, int, float, str]:
    proxy_penalty = 1 if player.bus_name.endswith(".playerctld") else 0
    status_rank = {"playing": 0, "paused": 1, "stopped": 2}.get(player.status, 3)
    activity = activity_rank.get(player.bus_name, 0.0)
    return (proxy_penalty, status_rank, -activity, player.bus_name)


def select_active_player_bus_name(
    players: tuple[MediaPlayerSnapshot, ...],
    *,
    manual: str | None,
    previous: str | None,
    activity_rank: dict[str, float],
) -> str | None:
    """Pick the active player, honoring a sticky manual override when present."""
    if not players:
        return None

    available = {player.bus_name for player in players}

    if manual and manual in available:
        return manual

    playing = [player for player in players if player.status == "playing"]
    if playing:
        return sorted(
            playing,
            key=lambda player: _player_auto_sort_key(player, activity_rank),
        )[0].bus_name

    if previous and previous in available:
        return previous

    return sorted(
        players,
        key=lambda player: _player_auto_sort_key(player, activity_rank),
    )[0].bus_name


def find_strawberry_bus_name(players: tuple[MediaPlayerSnapshot, ...]) -> str | None:
    """Prefer Strawberry as the dedicated music-player backend."""
    for player in players:
        if is_strawberry_player(player):
            return player.bus_name
    return None


def is_strawberry_bus_name(bus_name: str) -> bool:
    return "strawberry" in bus_name.casefold()


def is_strawberry_player(player: MediaPlayerSnapshot) -> bool:
    return (
        is_strawberry_bus_name(player.bus_name)
        or player.identity.casefold() == "strawberry"
    )


def window_mode_players(
    players: tuple[MediaPlayerSnapshot, ...],
) -> tuple[MediaPlayerSnapshot, ...]:
    """Window/cava sources never include Strawberry (that belongs to player mode)."""
    return tuple(player for player in players if not is_strawberry_player(player))


def compose_media_snapshot(
    players: tuple[MediaPlayerSnapshot, ...],
    *,
    manual: str | None,
    previous: str | None,
    activity_rank: dict[str, float],
    display_mode: str = MEDIA_DISPLAY_WINDOW,
) -> MediaSnapshot:
    if display_mode == MEDIA_DISPLAY_PLAYER:
        # Never fall back to Firefox/etc. — player mode is Strawberry-only.
        return MediaSnapshot(
            players=players,
            active_player=find_strawberry_bus_name(players),
        )

    candidates = window_mode_players(players)
    effective_manual = None if (manual and is_strawberry_bus_name(manual)) else manual
    effective_previous = (
        None if (previous and is_strawberry_bus_name(previous)) else previous
    )
    active = select_active_player_bus_name(
        candidates,
        manual=effective_manual,
        previous=effective_previous,
        activity_rank=activity_rank,
    )
    return MediaSnapshot(players=players, active_player=active)


def strawberry_playback_status(players: tuple[MediaPlayerSnapshot, ...]) -> str:
    """Return Strawberry's MPRIS status, or ``stopped`` when it is absent."""
    for player in players:
        if is_strawberry_player(player):
            return player.status or "stopped"
    return "stopped"


def display_mode_for_music_transition(
    *,
    previous_status: str | None,
    current_status: str,
) -> str | None:
    """Music priority for the cava panel.

    Playing → Reproductor; leaving playing (pause/stop/quit) → Ventana.
    Returns ``None`` when the mode should stay as the user left it.
    """
    playing = current_status == "playing"
    was_playing = previous_status == "playing"
    if playing and not was_playing:
        return MEDIA_DISPLAY_PLAYER
    if was_playing and not playing:
        return MEDIA_DISPLAY_WINDOW
    return None


class _PlayerState:
    __slots__ = (
        "bus_name",
        "root_proxy",
        "player_proxy",
        "property_signal_id",
        "root_property_signal_id",
        "player_dbus_signal_id",
        "last_activity",
        "artwork_path",
    )

    def __init__(
        self,
        bus_name: str,
        root_proxy: Gio.DBusProxy,
        player_proxy: Gio.DBusProxy,
        property_signal_id: int,
        root_property_signal_id: int = 0,
        player_dbus_signal_id: int = 0,
    ) -> None:
        self.bus_name = bus_name
        self.root_proxy = root_proxy
        self.player_proxy = player_proxy
        self.property_signal_id = property_signal_id
        self.root_property_signal_id = root_property_signal_id
        self.player_dbus_signal_id = player_dbus_signal_id
        self.last_activity = time.monotonic()
        self.artwork_path = ""


class MediaService:
    """Single source of truth for MPRIS players via session D-Bus signals."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._snapshot = MediaSnapshot.empty()
        self._started = False
        self._bus: Gio.DBusConnection | None = None
        self._players: dict[str, _PlayerState] = {}
        self._manual_player: str | None = None
        # Default Ventana: music priority flips to Reproductor only while Strawberry plays.
        self._display_mode = MEDIA_DISPLAY_WINDOW
        self._music_playback_status: str | None = None
        self._activity_rank: dict[str, float] = {}
        self._artwork_cache = MediaArtworkCache()
        self._artwork_paths: dict[str, str] = {}
        self._artwork_requests: dict[str, str] = {}
        self._refresh_source_id = 0
        self._position_source_id = 0
        self._track_refresh_source_id = 0
        self._name_owner_signal_id = 0
        self._strawberry_idle_source_id = 0
        self._pending_play_poll_id = 0
        self._pending_play_deadline = 0.0
        self._pending_play_retries_left = 0
        self._shell_launched_strawberry = False
        self._pending_volume: tuple[str, float] | None = None
        self._volume_flush_source_id = 0
        self._volume_write_generation = 0
        self._volume_inflight = False
        self._transport_busy = False
        self._transport_token = 0
        self._transport_baseline = ("", "")
        self._transport_polls_left = 0
        self._clear_transport_on_refresh = False

    @property
    def snapshot(self) -> MediaSnapshot:
        return self._snapshot

    @property
    def transport_busy(self) -> bool:
        """True while Next/Previous is in flight and the new track is not ready."""
        return self._transport_busy

    @property
    def manual_player(self) -> str | None:
        return self._manual_player

    @property
    def auto_player_selection(self) -> bool:
        return self._manual_player is None

    @property
    def display_mode(self) -> str:
        """``player`` locks to Strawberry; ``window`` uses the chosen MPRIS source for cava/bar.

        Music has priority: auto-switches to ``player`` while Strawberry is playing,
        and back to ``window`` when music is paused/stopped. Manual radio still works
        between those transitions.
        """
        return self._display_mode

    def set_display_mode(self, mode: str) -> None:
        next_mode = MEDIA_DISPLAY_WINDOW if mode == MEDIA_DISPLAY_WINDOW else MEDIA_DISPLAY_PLAYER
        if next_mode == self._display_mode:
            return
        self._display_mode = next_mode
        if next_mode == MEDIA_DISPLAY_WINDOW and self._manual_player:
            if is_strawberry_bus_name(self._manual_player):
                self._manual_player = None
        self._event_bus.emit(MEDIA_DISPLAY_MODE_CHANGED, self._display_mode)
        self._refresh_snapshot(emit=True)

    def toggle_display_mode(self) -> None:
        if self._display_mode == MEDIA_DISPLAY_PLAYER:
            self.set_display_mode(MEDIA_DISPLAY_WINDOW)
        else:
            self.set_display_mode(MEDIA_DISPLAY_PLAYER)

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        try:
            self._bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except GLib.Error as exc:
            _logger.warning("Session D-Bus unavailable for MPRIS: %s", exc.message)
            return

        self._name_owner_signal_id = self._bus.signal_subscribe(
            DBUS_BUS_NAME,
            DBUS_INTERFACE,
            "NameOwnerChanged",
            DBUS_OBJECT_PATH,
            None,
            Gio.DBusSignalFlags.NONE,
            self._on_name_owner_changed,
        )
        self._discover_existing_players()
        self._refresh_snapshot(emit=True)

    def close(self) -> None:
        self._started = False
        self._cancel_refresh()
        self._cancel_position_poll()
        self._cancel_track_change_refresh()
        self._cancel_pending_play_poll()
        self._cancel_strawberry_idle_watch()
        self._cancel_volume_flush()
        for state in list(self._players.values()):
            self._remove_player_state(state.bus_name)
        if self._bus is not None and self._name_owner_signal_id:
            self._bus.signal_unsubscribe(self._name_owner_signal_id)
            self._name_owner_signal_id = 0
        self._bus = None
        self._artwork_cache.close()

    def set_active_player(self, bus_name: str) -> None:
        if is_strawberry_bus_name(bus_name):
            return
        if bus_name and bus_name not in self._players:
            return
        self._manual_player = bus_name or None
        self._refresh_snapshot(emit=True)

    def set_auto_player_selection(self) -> None:
        if self._manual_player is None:
            return
        self._manual_player = None
        self._refresh_snapshot(emit=True)

    def play_pause(self) -> None:
        if self._ensure_player_backend(want_play=True):
            return
        self._call_active_player("PlayPause")

    def play(self) -> None:
        if self._ensure_player_backend(want_play=True):
            return
        self._call_active_player("Play")

    def pause(self) -> None:
        self._call_active_player("Pause")

    def stop(self) -> None:
        self._call_active_player("Stop")

    def next_track(self) -> None:
        if self._ensure_player_backend(want_play=True):
            return
        self._transport_with_track_refresh("Next")

    def previous_track(self) -> None:
        if self._ensure_player_backend(want_play=True):
            return
        self._transport_with_track_refresh("Previous")

    def play_pause_player(self) -> None:
        """Bar cava transport: always Strawberry, regardless of Ventana/Reproductor UI mode."""
        if self.ensure_strawberry_running(want_play=True):
            return
        self._mark_strawberry_managed()
        self._call_strawberry_player("PlayPause")

    def previous_track_player(self) -> None:
        """Bar cava transport: previous track on Strawberry only."""
        if self.ensure_strawberry_running(want_play=True):
            return
        self._mark_strawberry_managed()
        bus_name = find_strawberry_bus_name(self._snapshot.players)
        if bus_name is None:
            return
        state = self._players.get(bus_name)
        if state is None:
            return

        self._start_track_transport(state.player_proxy, "Previous", bus_name)

    def next_track_player(self) -> None:
        """Bar cava transport: next track on Strawberry only."""
        if self.ensure_strawberry_running(want_play=True):
            return
        self._mark_strawberry_managed()
        bus_name = find_strawberry_bus_name(self._snapshot.players)
        if bus_name is None:
            return
        state = self._players.get(bus_name)
        if state is None:
            return

        self._start_track_transport(state.player_proxy, "Next", bus_name)

    def volume_up_player(self) -> None:
        """Bar/global bind: raise Strawberry MPRIS volume."""
        self.adjust_strawberry_volume(MEDIA_STRAWBERRY_VOLUME_STEP)

    def volume_down_player(self) -> None:
        """Bar/global bind: lower Strawberry MPRIS volume."""
        self.adjust_strawberry_volume(-MEDIA_STRAWBERRY_VOLUME_STEP)

    def adjust_strawberry_volume(self, delta: float) -> None:
        """Change Strawberry player volume (not the system sink)."""
        if self.ensure_strawberry_running(want_play=False):
            return
        self._mark_strawberry_managed()
        bus_name = find_strawberry_bus_name(self._snapshot.players)
        if bus_name is None:
            return
        player = next(
            (item for item in self._snapshot.players if item.bus_name == bus_name),
            None,
        )
        if player is None or not player.can_control:
            return
        clamped = max(0.0, min(1.0, float(player.volume) + float(delta)))
        if abs(clamped - float(player.volume)) < 0.0005:
            return
        self._pending_volume = (bus_name, clamped)
        self._apply_volume_optimistically(bus_name, clamped)
        self._event_bus.emit(MEDIA_CHANGED, self._snapshot)
        if self._volume_flush_source_id or self._volume_inflight:
            return
        self._volume_flush_source_id = GLib.timeout_add(
            MEDIA_VOLUME_FLUSH_MS,
            self._flush_pending_volume,
        )

    def _call_strawberry_player(self, method: str) -> None:
        bus_name = find_strawberry_bus_name(self._snapshot.players)
        if bus_name is None:
            return
        state = self._players.get(bus_name)
        if state is None:
            return
        GLib.idle_add(self._player_method_idle, state.player_proxy, method)

    def _mark_strawberry_managed(self) -> None:
        """Jugoo owns Strawberry lifecycle (idle kill after pause) for this session."""
        self._shell_launched_strawberry = True

    def ensure_strawberry_running(self, *, want_play: bool = False) -> bool:
        """Launch Strawberry if player mode needs it and MPRIS is missing.

        Returns True when a launch was requested (caller should wait for MPRIS).
        """
        if find_strawberry_bus_name(self._snapshot.players) is not None:
            return False
        if want_play:
            self._arm_pending_play_after_launch()
        GLib.idle_add(self._launch_strawberry_idle)
        return True

    def _ensure_player_backend(self, *, want_play: bool = False) -> bool:
        if self._display_mode != MEDIA_DISPLAY_PLAYER:
            return False
        return self.ensure_strawberry_running(want_play=want_play)

    def _arm_pending_play_after_launch(self) -> None:
        self._pending_play_deadline = time.monotonic() + (
            MEDIA_STRAWBERRY_PLAY_POLL_MAX_MS / 1000.0
        )
        self._pending_play_retries_left = 4
        self._cancel_pending_play_poll()
        self._pending_play_poll_id = GLib.timeout_add(
            MEDIA_STRAWBERRY_PLAY_POLL_MS,
            self._pending_play_poll_tick,
        )

    def _cancel_pending_play_poll(self) -> None:
        if self._pending_play_poll_id:
            GLib.source_remove(self._pending_play_poll_id)
            self._pending_play_poll_id = 0

    def _pending_play_poll_tick(self) -> bool:
        if time.monotonic() > self._pending_play_deadline:
            self._pending_play_poll_id = 0
            self._pending_play_retries_left = 0
            return False
        bus_name = find_strawberry_bus_name(self._snapshot.players)
        if bus_name is None:
            return True
        state = self._players.get(bus_name)
        if state is None:
            return True
        # Check Strawberry itself — not snapshot.active (Ventana may select Firefox).
        strawberry = next(
            (
                player
                for player in self._snapshot.players
                if player.bus_name == bus_name
            ),
            None,
        )
        if strawberry is not None and strawberry.status == "playing":
            self._pending_play_poll_id = 0
            self._pending_play_retries_left = 0
            return False
        self._player_method_idle(state.player_proxy, "Play")
        self._pending_play_retries_left -= 1
        if self._pending_play_retries_left <= 0:
            # One last delayed Play after MPRIS settles.
            self._pending_play_poll_id = 0
            GLib.timeout_add(
                MEDIA_STRAWBERRY_PLAY_RETRY_MS,
                self._final_pending_play_idle,
                bus_name,
            )
            return False
        return True

    def _final_pending_play_idle(self, bus_name: str) -> bool:
        state = self._players.get(bus_name)
        if state is not None:
            self._player_method_idle(state.player_proxy, "Play")
        return False

    def _launch_strawberry_idle(self) -> bool:
        self._shell_launched_strawberry = True
        for desktop_id in MEDIA_STRAWBERRY_DESKTOP_IDS:
            try:
                info = Gio.DesktopAppInfo.new(desktop_id)
            except GLib.Error:
                info = None
            if info is None:
                continue
            try:
                if info.launch([], None):
                    _logger.info("Launched Strawberry via %s", desktop_id)
                    return False
            except GLib.Error as exc:
                _logger.debug("Could not launch %s: %s", desktop_id, exc.message)
        try:
            subprocess.Popen(
                [MEDIA_STRAWBERRY_COMMAND],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            _logger.info("Launched Strawberry via %s", MEDIA_STRAWBERRY_COMMAND)
        except OSError as exc:
            _logger.warning("Could not launch Strawberry: %s", exc)
            self._shell_launched_strawberry = False
        return False

    def _sync_strawberry_idle_watch(self) -> None:
        """Single idle timer: stop Jugoo-managed Strawberry after paused idle."""
        strawberry = None
        for player in self._snapshot.players:
            if is_strawberry_player(player):
                strawberry = player
                break
        if strawberry is not None and strawberry.status == "playing":
            self._cancel_strawberry_idle_watch()
            return
        if strawberry is None or not self._shell_launched_strawberry:
            self._cancel_strawberry_idle_watch()
            return
        if self._strawberry_idle_source_id:
            return
        self._strawberry_idle_source_id = GLib.timeout_add_seconds(
            MEDIA_STRAWBERRY_IDLE_KILL_SEC,
            self._strawberry_idle_kill_tick,
        )
        _logger.info(
            "Armed Strawberry idle kill in %ss (status=%s)",
            MEDIA_STRAWBERRY_IDLE_KILL_SEC,
            strawberry.status,
        )

    def _cancel_strawberry_idle_watch(self) -> None:
        if self._strawberry_idle_source_id:
            GLib.source_remove(self._strawberry_idle_source_id)
            self._strawberry_idle_source_id = 0

    def _strawberry_idle_kill_tick(self) -> bool:
        self._strawberry_idle_source_id = 0
        strawberry = None
        for player in self._snapshot.players:
            if is_strawberry_player(player):
                strawberry = player
                break
        if strawberry is not None and strawberry.status == "playing":
            return False
        self._kill_strawberry_process()
        return False

    def _kill_strawberry_process(self) -> None:
        self._cancel_pending_play_poll()
        self._cancel_strawberry_idle_watch()
        self._shell_launched_strawberry = False
        try:
            subprocess.run(
                ["pkill", "-x", MEDIA_STRAWBERRY_COMMAND],
                check=False,
                capture_output=True,
                timeout=2.0,
            )
            _logger.info(
                "Stopped idle Strawberry after %ss",
                MEDIA_STRAWBERRY_IDLE_KILL_SEC,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            _logger.debug("Could not stop Strawberry: %s", exc)

    def _transport_with_track_refresh(self, method: str) -> None:
        active = self.snapshot.active_player
        if active is None:
            return
        state = self._players.get(active)
        if state is None:
            return

        self._start_track_transport(state.player_proxy, method, active)

    def seek(self, offset_usec: int) -> None:
        if self._bus is None:
            return
        active = self.snapshot.active
        if active is None or not active.can_seek:
            return
        state = self._players.get(active.bus_name)
        if state is None:
            return
        GLib.idle_add(self._seek_idle, state.player_proxy, int(offset_usec))

    def seek_to(self, position_usec: int) -> None:
        active = self.snapshot.active
        if active is None:
            return
        delta = int(position_usec) - int(active.position_usec)
        if delta != 0:
            self.seek(delta)

    def set_volume(self, volume: float, *, immediate: bool = False) -> None:
        """Apply volume optimistically; flush to MPRIS asynchronously (coalesced)."""
        active = self.snapshot.active
        if active is None or not active.can_control:
            return
        clamped = max(0.0, min(1.0, float(volume)))
        if active.bus_name not in self._players:
            return
        self._pending_volume = (active.bus_name, clamped)
        self._apply_volume_optimistically(active.bus_name, clamped)
        if immediate:
            self._cancel_volume_flush()
            if self._volume_inflight:
                return
            self._flush_pending_volume()
            return
        if self._volume_flush_source_id or self._volume_inflight:
            return
        self._volume_flush_source_id = GLib.timeout_add(
            MEDIA_VOLUME_FLUSH_MS,
            self._flush_pending_volume,
        )

    def _apply_volume_optimistically(self, bus_name: str, volume: float) -> None:
        players = tuple(
            replace(player, volume=volume) if player.bus_name == bus_name else player
            for player in self._snapshot.players
        )
        if players == self._snapshot.players:
            return
        self._snapshot = MediaSnapshot(
            players=players,
            active_player=self._snapshot.active_player,
        )

    def _cancel_volume_flush(self) -> None:
        if self._volume_flush_source_id:
            GLib.source_remove(self._volume_flush_source_id)
            self._volume_flush_source_id = 0

    def _flush_pending_volume(self) -> bool:
        self._volume_flush_source_id = 0
        pending = self._pending_volume
        if pending is None or self._volume_inflight:
            return False
        bus_name, volume = pending
        self._pending_volume = None
        state = self._players.get(bus_name)
        if state is None:
            return False
        self._volume_write_generation += 1
        generation = self._volume_write_generation
        self._volume_inflight = True
        self._set_player_property_async(
            state.player_proxy,
            "Volume",
            GLib.Variant("d", volume),
            generation=generation,
        )
        return False

    def cycle_loop(self) -> None:
        active = self.snapshot.active
        if active is None or not active.can_control:
            return
        try:
            index = _LOOP_CYCLE.index(active.loop_status)
        except ValueError:
            index = 0
        next_status = _LOOP_CYCLE[(index + 1) % len(_LOOP_CYCLE)]
        state = self._players.get(active.bus_name)
        if state is None:
            return
        GLib.idle_add(
            self._set_player_property_idle,
            state.player_proxy,
            "LoopStatus",
            GLib.Variant("s", next_status),
        )

    @staticmethod
    def _set_player_property_idle(
        proxy: Gio.DBusProxy,
        name: str,
        value: GLib.Variant,
    ) -> bool:
        connection = proxy.get_connection()
        if connection is None:
            return False
        try:
            connection.call_sync(
                proxy.get_name(),
                proxy.get_object_path(),
                MEDIA_DBUS_PROPERTIES,
                "Set",
                GLib.Variant(
                    "(ssv)",
                    (MEDIA_PLAYER_INTERFACE, name, value),
                ),
                None,
                Gio.DBusCallFlags.NONE,
                _DBUS_TIMEOUT_MS,
                None,
            )
        except GLib.Error as exc:
            _logger.debug("MPRIS Set %s failed: %s", name, exc.message)
        return False

    def _set_player_property_async(
        self,
        proxy: Gio.DBusProxy,
        name: str,
        value: GLib.Variant,
        *,
        generation: int,
    ) -> None:
        connection = proxy.get_connection()
        if connection is None:
            return
        connection.call(
            proxy.get_name(),
            proxy.get_object_path(),
            MEDIA_DBUS_PROPERTIES,
            "Set",
            GLib.Variant(
                "(ssv)",
                (MEDIA_PLAYER_INTERFACE, name, value),
            ),
            None,
            Gio.DBusCallFlags.NONE,
            _DBUS_TIMEOUT_MS,
            None,
            self._on_set_player_property_finished,
            (name, generation),
        )

    def _on_set_player_property_finished(
        self,
        connection: Gio.DBusConnection,
        result: Gio.AsyncResult,
        user_data: object,
    ) -> None:
        name, generation = user_data  # type: ignore[misc]
        self._volume_inflight = False
        try:
            connection.call_finish(result)
        except GLib.Error as exc:
            _logger.debug("MPRIS Set %s failed: %s", name, exc.message)
        if name != "Volume":
            return
        if generation != self._volume_write_generation:
            return
        if self._pending_volume is None or self._volume_flush_source_id:
            return
        self._volume_flush_source_id = GLib.timeout_add(
            MEDIA_VOLUME_FLUSH_MS,
            self._flush_pending_volume,
        )

    def _call_active_player(self, method: str) -> None:
        active = self.snapshot.active_player
        if active is None:
            return
        state = self._players.get(active)
        if state is None:
            return
        GLib.idle_add(self._player_method_idle, state.player_proxy, method)

    @staticmethod
    def _player_method_idle(proxy: Gio.DBusProxy, method: str) -> bool:
        MediaService._call_player_method(proxy, method, lambda _ok: None)
        return False

    @staticmethod
    def _call_player_method(
        proxy: Gio.DBusProxy,
        method: str,
        on_done: Callable[[bool], None],
    ) -> None:
        """Send an MPRIS method without blocking the GTK thread."""

        def _finish(source: Gio.DBusProxy, result: Gio.AsyncResult, _data: object) -> None:
            try:
                source.call_finish(result)
            except GLib.Error as exc:
                _logger.debug("MPRIS %s failed: %s", method, exc.message)
                on_done(False)
                return
            on_done(True)

        try:
            proxy.call(
                method,
                None,
                Gio.DBusCallFlags.NONE,
                _DBUS_TIMEOUT_MS,
                None,
                _finish,
                None,
            )
        except GLib.Error as exc:
            _logger.debug("MPRIS %s failed: %s", method, exc.message)
            on_done(False)
            return
        # Test doubles record the call and never reply. A real proxy replies later.
        if not isinstance(proxy, Gio.DBusProxy):
            on_done(True)

    def _start_track_transport(self, proxy: Gio.DBusProxy, method: str, _bus_name: str) -> None:
        self._arm_transport_wait()

        def after(ok: bool) -> None:
            if not ok:
                self._clear_transport_wait()
                return
            self._clear_transport_on_refresh = True
            self._schedule_track_change_refresh()

        self._call_player_method(proxy, method, after)

    def _arm_transport_wait(self) -> None:
        self._transport_token += 1
        token = self._transport_token
        active = self._snapshot.active
        self._transport_baseline = (
            "" if active is None else active.title,
            "" if active is None else active.artwork_path,
        )
        self._transport_polls_left = 12
        if not self._transport_busy:
            self._transport_busy = True
            self._event_bus.emit(MEDIA_CHANGED, self._snapshot)

        def expire() -> bool:
            return self._expire_transport_wait(token)

        GLib.timeout_add(_TRANSPORT_WAIT_MS, expire)

    def _expire_transport_wait(self, token: int) -> bool:
        if token == self._transport_token:
            self._clear_transport_on_refresh = False
            self._clear_transport_wait()
        return False

    def _clear_transport_wait(self) -> None:
        self._transport_token += 1
        if not self._transport_busy:
            return
        self._transport_busy = False
        self._event_bus.emit(MEDIA_CHANGED, self._snapshot)

    def _seek_idle(self, proxy: Gio.DBusProxy, offset_usec: int) -> bool:
        try:
            proxy.call_sync(
                "Seek",
                GLib.Variant("(x)", (offset_usec,)),
                Gio.DBusCallFlags.NONE,
                _DBUS_TIMEOUT_MS,
                None,
            )
        except GLib.Error as exc:
            _logger.debug("MPRIS Seek failed: %s", exc.message)
            return False
        GLib.timeout_add(50, self._refresh_position_idle)
        return False

    def _refresh_position_idle(self) -> bool:
        self._refresh_snapshot(emit=True, position_only=True)
        return False

    def _discover_existing_players(self) -> None:
        if self._bus is None:
            return
        try:
            result = self._bus.call_sync(
                DBUS_BUS_NAME,
                DBUS_OBJECT_PATH,
                DBUS_INTERFACE,
                "ListNames",
                None,
                None,
                Gio.DBusCallFlags.NONE,
                _DBUS_TIMEOUT_MS,
                None,
            )
            for name in result.unpack()[0]:
                if str(name).startswith(MEDIA_MPRIS_PREFIX):
                    self._add_player(str(name))
        except GLib.Error as exc:
            _logger.debug("ListNames failed: %s", exc.message)

    def _on_name_owner_changed(
        self,
        _conn: Gio.DBusConnection,
        _sender: str | None,
        _path: str | None,
        _interface: str | None,
        _signal: str | None,
        params: GLib.Variant,
    ) -> None:
        name, _old_owner, new_owner = params.unpack()
        if not str(name).startswith(MEDIA_MPRIS_PREFIX):
            return
        bus_name = str(name)
        if new_owner:
            GLib.idle_add(self._add_player_idle, bus_name)
        else:
            GLib.idle_add(self._remove_player_idle, bus_name)

    def _add_player_idle(self, bus_name: str) -> bool:
        self._add_player(bus_name)
        return False

    def _remove_player_idle(self, bus_name: str) -> bool:
        self._remove_player_state(bus_name)
        return False

    def _add_player(self, bus_name: str) -> None:
        if self._bus is None or bus_name in self._players:
            return
        proxy_flags = Gio.DBusProxyFlags.GET_INVALIDATED_PROPERTIES
        try:
            root_proxy = Gio.DBusProxy.new_sync(
                self._bus,
                proxy_flags,
                None,
                bus_name,
                MEDIA_OBJECT_PATH,
                MEDIA_ROOT_INTERFACE,
                None,
            )
            player_proxy = Gio.DBusProxy.new_sync(
                self._bus,
                proxy_flags,
                None,
                bus_name,
                MEDIA_OBJECT_PATH,
                MEDIA_PLAYER_INTERFACE,
                None,
            )
        except GLib.Error as exc:
            _logger.debug("Could not watch MPRIS player %s: %s", bus_name, exc.message)
            return

        player_props_id = player_proxy.connect(
            "g-properties-changed",
            self._on_g_properties_changed,
            bus_name,
        )
        root_props_id = root_proxy.connect(
            "g-properties-changed",
            self._on_g_properties_changed,
            bus_name,
        )
        player_signal_id = player_proxy.connect(
            "g-signal",
            self._on_player_dbus_signal,
            bus_name,
        )
        self._players[bus_name] = _PlayerState(
            bus_name,
            root_proxy,
            player_proxy,
            player_props_id,
            root_props_id,
            player_signal_id,
        )
        self._activity_rank[bus_name] = time.monotonic()
        _logger.debug(
            "mpris player added bus=%s selected=%s mode=%s",
            bus_name,
            self._snapshot.active_player,
            self._selection_mode(),
        )
        self._request_refresh(immediate=True, reason=f"player-added:{bus_name}")
        self._sync_position_poll()

    def _remove_player_state(self, bus_name: str) -> None:
        state = self._players.pop(bus_name, None)
        if state is None:
            return
        self._disconnect_player_signals(state)
        self._activity_rank.pop(bus_name, None)
        for art_url, path in list(self._artwork_paths.items()):
            if path == state.artwork_path:
                self._artwork_paths.pop(art_url, None)
        if self._manual_player == bus_name:
            self._manual_player = None
        _logger.debug(
            "mpris player removed bus=%s selected=%s mode=%s",
            bus_name,
            self._snapshot.active_player,
            self._selection_mode(),
        )
        self._request_refresh(immediate=True, reason=f"player-removed:{bus_name}")
        self._sync_position_poll()

    @staticmethod
    def _disconnect_player_signals(state: _PlayerState) -> None:
        pairs = (
            (state.player_proxy, getattr(state, "property_signal_id", 0)),
            (state.root_proxy, getattr(state, "root_property_signal_id", 0)),
            (state.player_proxy, getattr(state, "player_dbus_signal_id", 0)),
        )
        for proxy, signal_id in pairs:
            if not signal_id:
                continue
            try:
                proxy.disconnect(signal_id)
            except Exception:
                pass

    def _on_g_properties_changed(
        self,
        _proxy: Gio.DBusProxy,
        changed_properties: GLib.Variant,
        invalidated_properties: Any,
        bus_name: str,
    ) -> None:
        changed = dbus_property_names(changed_properties, invalidated_properties)
        self._handle_property_changes(bus_name, changed)

    def _on_player_dbus_signal(
        self,
        _proxy: Gio.DBusProxy,
        _sender_name: str,
        signal_name: str,
        _parameters: GLib.Variant,
        bus_name: str,
    ) -> None:
        if signal_name != "Seeked":
            return
        if bus_name != self._snapshot.active_player:
            return
        self._refresh_snapshot(emit=True, position_only=True)

    def _handle_property_changes(self, bus_name: str, changed: set[str]) -> None:
        if not changed or bus_name not in self._players:
            return

        selection_changed = bool(changed & _SELECTION_PROPERTIES)
        content_changed = bool(changed & _CONTENT_PROPERTIES)
        volume_changed = bool(changed & _VOLUME_PROPERTIES)
        position_changed = bool(changed & _POSITION_PROPERTIES)
        if not (
            selection_changed or content_changed or volume_changed or position_changed
        ):
            _logger.debug(
                "mpris ignore bus=%s changed=%s selected=%s mode=%s",
                bus_name,
                sorted(changed),
                self._snapshot.active_player,
                self._selection_mode(),
            )
            return

        _logger.debug(
            "mpris PropertiesChanged bus=%s changed=%s PlaybackStatus=%s selected=%s mode=%s",
            bus_name,
            sorted(changed),
            self._peek_playback_status(bus_name),
            self._snapshot.active_player,
            self._selection_mode(),
        )

        if selection_changed or content_changed:
            reason = "PlaybackStatus" if selection_changed else "Metadata"
            self._request_refresh(immediate=True, reason=f"{reason}:{bus_name}")
            return

        if volume_changed:
            # Skip Strawberry Volume echoes while the slider is still coalescing writes.
            if (
                self._pending_volume is not None
                or self._volume_flush_source_id
                or self._volume_inflight
            ):
                return
            self._patch_volume_from_proxy(bus_name)
            return

        if position_changed and bus_name == self._snapshot.active_player:
            self._refresh_snapshot(emit=True, position_only=True)

    def _patch_volume_from_proxy(self, bus_name: str) -> None:
        state = self._players.get(bus_name)
        if state is None:
            return
        try:
            volume = float(_cached_property(state.player_proxy, "Volume", 1.0) or 0.0)
        except (TypeError, ValueError, GLib.Error):
            return
        volume = max(0.0, min(1.0, volume))
        previous = next(
            (player for player in self._snapshot.players if player.bus_name == bus_name),
            None,
        )
        if previous is None or abs(previous.volume - volume) < 0.001:
            return
        self._apply_volume_optimistically(bus_name, volume)
        self._event_bus.emit(MEDIA_CHANGED, self._snapshot)

    def _peek_playback_status(self, bus_name: str) -> str:
        state = self._players.get(bus_name)
        if state is None:
            return ""
        try:
            return normalize_playback_status(
                _cached_property(state.player_proxy, "PlaybackStatus", "Stopped"),
            )
        except Exception:
            return ""

    def _selection_mode(self) -> str:
        return "MANUAL" if self._manual_player else "AUTO"

    def _request_refresh(self, *, immediate: bool, reason: str = "") -> None:
        _logger.debug("media refresh requested immediate=%s reason=%s", immediate, reason)
        if immediate:
            self._cancel_refresh()
            self._refresh_snapshot(emit=True)
            return
        self._schedule_refresh()

    def _schedule_refresh(self) -> None:
        if self._refresh_source_id:
            return
        self._refresh_source_id = GLib.timeout_add(
            MEDIA_REFRESH_DEBOUNCE_MS,
            self._refresh_idle,
        )

    def _refresh_idle(self) -> bool:
        self._refresh_source_id = 0
        self._refresh_snapshot(emit=True)
        return False

    def _cancel_refresh(self) -> None:
        if self._refresh_source_id:
            GLib.source_remove(self._refresh_source_id)
            self._refresh_source_id = 0

    def _schedule_track_change_refresh(self) -> None:
        self._cancel_track_change_refresh()
        self._track_refresh_source_id = GLib.timeout_add(
            MEDIA_TRACK_CHANGE_REFRESH_MS,
            self._track_change_refresh_idle,
        )

    def _track_change_refresh_idle(self) -> bool:
        self._track_refresh_source_id = 0
        self._cancel_refresh()
        self._refresh_snapshot(emit=True)
        if not self._clear_transport_on_refresh:
            return False
        if self._transport_track_ready() or self._transport_polls_left <= 0:
            self._clear_transport_on_refresh = False
            self._clear_transport_wait()
            return False
        self._transport_polls_left -= 1
        self._schedule_track_change_refresh()
        return False

    def _transport_track_ready(self) -> bool:
        active = self._snapshot.active
        if active is None:
            return True
        title, artwork = self._transport_baseline
        return active.title != title or active.artwork_path != artwork

    def _cancel_track_change_refresh(self) -> None:
        if self._track_refresh_source_id:
            GLib.source_remove(self._track_refresh_source_id)
            self._track_refresh_source_id = 0

    def _sync_position_poll(self) -> None:
        active = self.snapshot.active
        should_poll = active is not None and active.status == "playing"
        if should_poll and not self._position_source_id:
            self._position_source_id = GLib.timeout_add(
                MEDIA_POSITION_POLL_MS,
                self._position_poll_tick,
            )
        elif not should_poll and self._position_source_id:
            GLib.source_remove(self._position_source_id)
            self._position_source_id = 0

    def _position_poll_tick(self) -> bool:
        self._refresh_snapshot(emit=True, position_only=True)
        active = self.snapshot.active
        if active is None or active.status != "playing":
            self._position_source_id = 0
            return False
        return True

    def _refresh_snapshot(self, *, emit: bool, position_only: bool = False) -> None:
        players: list[MediaPlayerSnapshot] = []
        for _bus_name, state in sorted(self._players.items()):
            snapshot = self._read_player_snapshot(state, position_only=position_only)
            if snapshot is not None:
                players.append(snapshot)
                if not position_only:
                    self._resolve_artwork(snapshot)

        player_tuple = tuple(players)
        mode_changed = False
        if not position_only:
            mode_changed = self._apply_music_priority_display_mode(player_tuple)
            self._bump_playing_activity(player_tuple)

        previous_active = self._snapshot.active_player
        next_snapshot = compose_media_snapshot(
            player_tuple,
            manual=self._manual_player,
            previous=previous_active,
            activity_rank=self._activity_rank,
            display_mode=self._display_mode,
        )

        changed = next_snapshot != self._snapshot
        if next_snapshot.active_player != previous_active:
            _logger.info(
                "%s PLAYER CHANGE: %s → %s",
                self._selection_mode(),
                previous_active or "-",
                next_snapshot.active_player or "-",
            )
        self._snapshot = next_snapshot
        self._sync_position_poll()
        self._sync_strawberry_idle_watch()
        if mode_changed:
            self._event_bus.emit(MEDIA_DISPLAY_MODE_CHANGED, self._display_mode)
        if emit and changed:
            active = next_snapshot.active
            _logger.debug(
                "MEDIA_CHANGED emitted selected=%s mode=%s status=%s title=%s",
                next_snapshot.active_player,
                self._selection_mode(),
                None if active is None else active.status,
                None if active is None else active.title,
            )
            self._event_bus.emit(MEDIA_CHANGED, self._snapshot)
        elif emit:
            _logger.debug(
                "MEDIA_CHANGED skipped (unchanged) selected=%s mode=%s",
                next_snapshot.active_player,
                self._selection_mode(),
            )

    def _apply_music_priority_display_mode(
        self, players: tuple[MediaPlayerSnapshot, ...]
    ) -> bool:
        """Flip Ventana/Reproductor when Strawberry starts or stops playing."""
        current = strawberry_playback_status(players)
        previous = self._music_playback_status
        desired = display_mode_for_music_transition(
            previous_status=previous,
            current_status=current,
        )
        self._music_playback_status = current

        # Pause/stop: stop any leftover Play-after-launch poll and reset idle timer
        # so the 60s countdown starts from this pause, not an earlier one.
        if previous == "playing" and current != "playing":
            self._cancel_pending_play_poll()
            self._cancel_strawberry_idle_watch()

        if desired is None or desired == self._display_mode:
            return False
        self._display_mode = desired
        if desired == MEDIA_DISPLAY_WINDOW and self._manual_player:
            if is_strawberry_bus_name(self._manual_player):
                self._manual_player = None
        _logger.info(
            "display mode → %s (strawberry %s)",
            desired,
            current,
        )
        return True

    def _bump_playing_activity(self, players: tuple[MediaPlayerSnapshot, ...]) -> None:
        previous = {player.bus_name: player for player in self._snapshot.players}
        now = time.monotonic()
        for player in players:
            prior = previous.get(player.bus_name)
            if player.status == "playing" and (prior is None or prior.status != "playing"):
                self._activity_rank[player.bus_name] = now

    def _read_player_snapshot(
        self,
        state: _PlayerState,
        *,
        position_only: bool,
    ) -> MediaPlayerSnapshot | None:
        player = state.player_proxy
        root = state.root_proxy
        try:
            if position_only:
                if self._snapshot.active_player == state.bus_name:
                    previous = self._snapshot.active
                    if previous is None:
                        return None
                    position = _fresh_player_property_int(
                        player,
                        "Position",
                        previous.position_usec,
                    )
                    return replace(previous, position_usec=position)
                for existing in self._snapshot.players:
                    if existing.bus_name == state.bus_name:
                        return existing
                return None

            metadata = parse_metadata_variant(_cached_property(player, "Metadata", {}))
            status = normalize_playback_status(_cached_property(player, "PlaybackStatus", "Stopped"))
            identity = str(_cached_property(root, "Identity", "") or "").strip()
            if not identity:
                identity = state.bus_name.removeprefix(MEDIA_MPRIS_PREFIX)
            title = metadata_field(metadata, "xesam:title")
            artist = metadata_field(metadata, "xesam:artist", "xesam:albumArtist")
            album = metadata_field(metadata, "xesam:album")
            art_url = metadata_field(metadata, "mpris:artUrl", "xps:artUrl")
            duration = metadata_int(metadata, "mpris:length")
            position = _fresh_player_property_int(player, "Position", 0)
            artwork_path = self._artwork_paths.get(art_url, state.artwork_path)
            state.artwork_path = artwork_path
            try:
                volume = float(_cached_property(player, "Volume", 1.0) or 0.0)
            except (TypeError, ValueError):
                volume = 1.0
            volume = max(0.0, min(1.0, volume))
            loop_status = normalize_loop_status(_cached_property(player, "LoopStatus", "None"))
            return MediaPlayerSnapshot(
                bus_name=state.bus_name,
                identity=identity,
                title=title,
                artist=artist,
                album=album,
                art_url=art_url,
                artwork_path=artwork_path,
                status=status,
                position_usec=position,
                duration_usec=duration,
                can_play=bool(_cached_property(player, "CanPlay", False)),
                can_pause=bool(_cached_property(player, "CanPause", False)),
                can_go_next=bool(_cached_property(player, "CanGoNext", False)),
                can_go_previous=bool(_cached_property(player, "CanGoPrevious", False)),
                can_seek=bool(_cached_property(player, "CanSeek", False)),
                volume=volume,
                loop_status=loop_status,
                can_control=bool(_cached_property(player, "CanControl", True)),
                url=metadata_field(metadata, "xesam:url"),
            )
        except GLib.Error as exc:
            _logger.debug("Failed to read MPRIS player %s: %s", state.bus_name, exc.message)
            return None

    def _resolve_artwork(self, player: MediaPlayerSnapshot) -> None:
        if not player.art_url:
            return

        def _on_ready(_url: str, path: str) -> None:
            if not self._started or self._artwork_requests.get(player.bus_name) != _url:
                return
            self._artwork_paths[_url] = path
            state = self._players.get(player.bus_name)
            if state is not None:
                state.artwork_path = path
            GLib.idle_add(self._refresh_after_artwork)

        self._artwork_requests[player.bus_name] = player.art_url
        cached = self._artwork_cache.resolve(player.art_url, on_ready=_on_ready)
        if cached:
            self._artwork_paths[player.art_url] = cached

    def _refresh_after_artwork(self) -> bool:
        self._refresh_snapshot(emit=True)
        return False

    def _cancel_position_poll(self) -> None:
        if self._position_source_id:
            GLib.source_remove(self._position_source_id)
            self._position_source_id = 0


def _cached_property(proxy: Gio.DBusProxy, name: str, default: Any = None) -> Any:
    variant = proxy.get_cached_property(name)
    if variant is None:
        return default
    return variant.unpack()


def _cached_property_int(proxy: Gio.DBusProxy, name: str, default: int = 0) -> int:
    try:
        return int(_cached_property(proxy, name, default))
    except (TypeError, ValueError):
        return default


def _fresh_player_property_int(
    proxy: Gio.DBusProxy,
    name: str,
    default: int = 0,
) -> int:
    connection = proxy.get_connection()
    bus_name = proxy.get_name()
    if connection is None or not bus_name:
        return _cached_property_int(proxy, name, default)
    try:
        result = connection.call_sync(
            bus_name,
            MEDIA_OBJECT_PATH,
            MEDIA_DBUS_PROPERTIES,
            "Get",
            GLib.Variant("(ss)", (MEDIA_PLAYER_INTERFACE, name)),
            GLib.VariantType.new("(v)"),
            Gio.DBusCallFlags.NONE,
            _DBUS_TIMEOUT_MS,
            None,
        )
        value = result.unpack()[0]
        if isinstance(value, GLib.Variant):
            return int(value.unpack())
        return int(value)
    except (GLib.Error, TypeError, ValueError):
        return _cached_property_int(proxy, name, default)
