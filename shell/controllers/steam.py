"""Coordinates the Steam games panel with the catalog service and other overlays."""

from __future__ import annotations

from collections.abc import Callable
import threading

from gi.repository import GLib

from .. import config
from ..eventbus import EventBus
from ..servicios.escritorio import juegos_hypr
from ..settings.manager import SETTINGS_CHANGED
from ..settings.schema import GAMING_FEATURES_KEY
from ..models import SteamCatalogSnapshot, SteamGame
from ..qt.host.steam import QtSteamPanel
from ..servicios.steam.launch import (
    STEAM_GAME_LAUNCH_FAILED,
    STEAM_GAME_LAUNCH_REQUESTED,
    SteamLaunchOutcome,
    failure_message,
)
from ..servicios.steam.service import (
    STEAM_GAME_ARTWORK_CHANGED,
    STEAM_GAMES_CHANGED,
    SteamGamesService,
)
from ..servicios.steam.insights import (SteamInsightsService, InsightsSnapshot,
    STEAM_INSIGHTS_CHANGED, STEAM_INSIGHTS_REFRESH_REQUESTED)

Notifier = Callable[[str, str], None]

# La biblioteca se vuelve a exportar cada semana; esto solo mira si ya toca.
_WEEKLY_FIRST_CHECK_SEC = 120
_WEEKLY_CHECK_SEC = 6 * 3600


class SteamController:
    """Opening the panel closes other overlays and rescans libraries off the main thread.

    Also owns the "Funciones de juego" switch: off, the panel does not open, the
    weekly refresh skips and Hyprland drops the gaming workspace rules.

    Choosing a game asks the launcher (via the bus) and closes the panel right
    away; a failed launch comes back as a Jugoo notification.
    """

    def __init__(
        self,
        event_bus: EventBus,
        steam: SteamGamesService,
        shell_window: object,
        *,
        close_other_overlays: Callable[[], None],
        notify: Notifier | None = None,
    ) -> None:
        self._event_bus = event_bus
        self._steam = steam
        self._close_other_overlays = close_other_overlays
        self._notify = notify
        self._insights = SteamInsightsService(event_bus, ignored=lambda: steam.snapshot.ignored_appids)
        self._weekly_source = GLib.timeout_add_seconds(_WEEKLY_FIRST_CHECK_SEC, self._first_weekly_check)
        self._panel = QtSteamPanel(self._on_game_activated, self._request_insights)
        event_bus.subscribe(STEAM_INSIGHTS_CHANGED, self._on_insights_changed)
        event_bus.subscribe(STEAM_GAMES_CHANGED, self._on_games_changed)
        event_bus.subscribe(STEAM_GAME_ARTWORK_CHANGED, self._on_artwork_changed)
        event_bus.subscribe(STEAM_GAME_LAUNCH_FAILED, self._on_launch_failed)
        event_bus.subscribe(SETTINGS_CHANGED, self._on_settings_changed)

    def start(self) -> None:
        """After the settings load: bring Hyprland in line with the saved switch."""
        self._sync_hyprland()

    def bind_qt_host(self, host) -> None:
        self._panel.host = host
        host.steam = self._panel

    def toggle(self) -> None:
        panel = self._panel
        if panel.is_effectively_open():
            panel.close_panel()
            return
        if not config.GAMING_FEATURES_ENABLED:
            return
        self._close_other_overlays()
        panel.set_snapshot(self._steam.snapshot)
        panel.open_panel()
        self._steam.refresh_async()

    def close_panel(self) -> None:
        panel = self._panel
        if panel is not None:
            panel.close_panel()

    def close(self) -> None:
        GLib.source_remove(self._weekly_source)
        self._insights.close()
        self._event_bus.unsubscribe(STEAM_INSIGHTS_CHANGED, self._on_insights_changed)
        self._event_bus.unsubscribe(STEAM_GAMES_CHANGED, self._on_games_changed)
        self._event_bus.unsubscribe(STEAM_GAME_ARTWORK_CHANGED, self._on_artwork_changed)
        self._event_bus.unsubscribe(STEAM_GAME_LAUNCH_FAILED, self._on_launch_failed)
        self._event_bus.unsubscribe(SETTINGS_CHANGED, self._on_settings_changed)
        panel = self._panel
        if panel is not None:
            panel.dismiss_immediately()

    def _first_weekly_check(self) -> bool:
        self._weekly_source = GLib.timeout_add_seconds(_WEEKLY_CHECK_SEC, self._weekly_check)
        self._weekly_check()
        return GLib.SOURCE_REMOVE

    def _weekly_check(self) -> bool:
        if config.GAMING_FEATURES_ENABLED:
            self._insights.request()
        return GLib.SOURCE_CONTINUE

    def _on_settings_changed(self, payload: object) -> None:
        if not isinstance(payload, dict) or payload.get("key") != GAMING_FEATURES_KEY:
            return
        if not config.GAMING_FEATURES_ENABLED:
            self.close_panel()
        self._sync_hyprland()

    @staticmethod
    def _sync_hyprland() -> None:
        # hyprctl reload can take a moment: off the main thread.
        enabled = bool(config.GAMING_FEATURES_ENABLED)
        threading.Thread(target=juegos_hypr.sync, args=(enabled,), name="jugoo-juegos-hypr", daemon=True).start()

    def _request_insights(self, mode: str) -> None:
        self._event_bus.emit(STEAM_INSIGHTS_REFRESH_REQUESTED, mode)

    def _on_insights_changed(self, snapshot: object) -> None:
        panel = self._panel
        if panel is not None and isinstance(snapshot,InsightsSnapshot):
            panel.set_insights(snapshot)

    def _on_games_changed(self, snapshot: object) -> None:
        panel = self._panel
        if panel is not None and isinstance(snapshot, SteamCatalogSnapshot):
            panel.set_snapshot(snapshot)

    def _on_game_activated(self, game: SteamGame) -> None:
        self._event_bus.emit(STEAM_GAME_LAUNCH_REQUESTED, game)
        self.close_panel()

    def _on_launch_failed(self, outcome: object) -> None:
        if isinstance(outcome, SteamLaunchOutcome) and self._notify is not None:
            self._notify("Steam", failure_message(outcome))

    def _on_artwork_changed(self, game: object) -> None:
        panel = self._panel
        if panel is not None and isinstance(game, SteamGame):
            panel.update_game(game)
