"""Steam presentation adapter; catalog and insights remain owned by their services."""
from dataclasses import asdict, replace
from pathlib import Path

from ... import config
from ...models import SteamCatalogSnapshot, SteamGame
from ...servicios.steam.insights import (INSIGHT_SECTIONS, MODE_ALTERNATIVE, MODE_OPEN,
    MODE_REFRESH, InsightsSnapshot)
from ...widgets.juegos.presentation import summary_text, status_message
from ..bridge.protocol import Message


class QtSteamPanel:
    def __init__(self, on_activate, on_insights):
        self.host = None
        self.catalog = SteamCatalogSnapshot()
        self.insights = InsightsSnapshot()
        self.on_activate = on_activate
        self.on_insights = on_insights

    def snapshot(self):
        from ...ui.theme import active_theme
        theme = active_theme()
        duration = 360 if theme is None else (max(300, min(420, theme.animation.duration * 2)) if theme.animation.enabled else 0)
        games = []
        for game in self.catalog.games:
            data = asdict(game)
            data['image_url'] = Path(game.image_path).as_uri() if Path(game.image_path).is_absolute() else ''
            games.append(data)
        installed = {game.appid for game in self.catalog.games}
        insights = asdict(self.insights)
        for section in INSIGHT_SECTIONS:
            for data in insights[section]:
                data['image_url'] = Path(data['image_path']).as_uri() if data['image_path'] else ''
                data['installed'] = data['appid'] in installed
        return dict(games=games, summary=summary_text(self.catalog), status=status_message(self.catalog),
                    insights=insights, width=max(300, min(900, config.STEAM_PANEL_WIDTH)),
                    card_width=config.STEAM_CARD_WIDTH, duration=duration,
                    session=self.host._show_generation if self.host else -1)

    def is_effectively_open(self):
        return self.host is not None and self.host.current_view == 'steam' and (self.host.is_visible or self.host._pending_show is not None)

    def open_panel(self):
        if self.host is not None:
            self.host.show(view='steam')

    def close_panel(self):
        if self.is_effectively_open():
            self.host.hide()

    def dismiss_immediately(self):
        if self.is_effectively_open():
            self.host.hide(animate=False)

    def changed(self):
        if self.host is not None and self.is_effectively_open():
            self.host._server.broadcast(Message(op='steam.changed', payload=self.snapshot()))

    def set_snapshot(self, snapshot):
        self.catalog = snapshot
        self.changed()

    def set_insights(self, snapshot):
        self.insights = snapshot
        self.changed()

    def update_game(self, game):
        self.catalog = replace(self.catalog, games=tuple(game if item.appid == game.appid else item for item in self.catalog.games))
        self.changed()

    def handle(self, payload):
        if not self.is_effectively_open() or payload.get('session') != self.host._show_generation:
            return dict(ok=False, error='El panel Steam ya no está activo')
        kind = payload.get('kind')
        if kind == 'insights':
            self.on_insights(MODE_ALTERNATIVE if payload.get('alternative') else MODE_OPEN)
        elif kind == 'insights_refresh':
            self.on_insights(MODE_REFRESH)
        elif kind == 'activate':
            appid = payload.get('appid')
            game = next((item for item in self.catalog.games if item.appid == appid), None)
            if game is None:
                insight = next((item for item in self.insights.games if item.appid == appid), None)
                if insight is None:
                    return dict(ok=False, error='El juego ya no está disponible')
                game = SteamGame(appid=insight.appid, name=insight.name, library_path='')
            self.on_activate(game)
        else:
            return dict(ok=False, error='Acción Steam desconocida')
        return dict(ok=True)
