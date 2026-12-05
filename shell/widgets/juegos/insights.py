"""Texto breve: sugerencias, top jugados y curiosidades; sin catálogo adicional."""
from __future__ import annotations

from typing import Callable
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk, Pango

from ...models import SteamGame
from ...servicios.steam.insights import InsightGame, InsightsSnapshot


class SteamInsightsView(Gtk.Box):
    def __init__(self, *, on_refresh: Callable[[bool], None], on_activate: Callable[[SteamGame], None]):
        super().__init__(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        self._on_activate = on_activate
        self._headline = self._label('',secondary=True)
        self.pack_start(self._headline,False,False,0)
        controls = Gtk.Box(spacing=8)
        self._another = Gtk.Button(label='Otras ideas')
        self._another.connect('clicked',lambda *_:on_refresh(True))
        self._refresh = Gtk.Button(label='Actualizar')
        self._refresh.connect('clicked',lambda *_:on_refresh(False))
        controls.pack_start(self._another,True,True,0)
        controls.pack_start(self._refresh,False,False,0)
        self.pack_start(controls,False,False,0)
        self._status = self._label('Preparando tu resumen…',secondary=True)
        self.pack_start(self._status,False,False,0)
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        scrolled.set_vexpand(True)
        self._body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=13)
        scrolled.add(self._body)
        self.pack_start(scrolled,True,True,0)

    @staticmethod
    def _label(text: str, *, secondary: bool = False) -> Gtk.Label:
        label = Gtk.Label(label=text)
        label.set_xalign(0)
        label.set_line_wrap(True)
        label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        label.set_max_width_chars(42)
        label.get_style_context().add_class('steam-panel-summary' if secondary else 'steam-panel-title')
        return label

    def _section(self, title: str) -> None:
        self._body.pack_start(self._label(title),False,False,0)

    def _game(self, game: InsightGame, *, rank: int | None = None) -> None:
        button = Gtk.Button()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5)
        box.set_margin_top(9);box.set_margin_bottom(9)
        box.set_margin_start(10);box.set_margin_end(10)
        title = self._label((f'{rank}. ' if rank else '')+game.name,secondary=True)
        title.get_style_context().add_class('steam-insight-name')
        box.pack_start(title,False,False,0)
        box.pack_start(self._label(game.text,secondary=True),False,False,0)
        button.add(box)
        button.connect('clicked',lambda *_:self._on_activate(SteamGame(appid=game.appid,name=game.name,library_path='')))
        self._body.pack_start(button,False,False,0)

    def set_snapshot(self, snapshot: InsightsSnapshot) -> None:
        self._headline.set_text(snapshot.headline)
        self._another.set_sensitive(not snapshot.busy and bool(snapshot.recommendations))
        self._refresh.set_sensitive(not snapshot.busy)
        self._status.set_text('Actualizando…' if snapshot.busy else snapshot.message)
        # Conservar lo visible durante la lectura, sin repintar un catálogo.
        if snapshot.busy:
            return
        for child in self._body.get_children():child.destroy()
        self._section('Deberías mirar estos')
        for game in snapshot.recommendations:self._game(game)
        if not snapshot.recommendations:
            self._body.pack_start(self._label('Por ahora no hay sugerencias con datos suficientes.',secondary=True),False,False,0)
        self._section('Tu top de jugados')
        for index,game in enumerate(snapshot.top_played,1):self._game(game,rank=index)
        if not snapshot.top_played:
            self._body.pack_start(self._label('Aún no hay tiempo de juego confirmado.',secondary=True),False,False,0)
        if snapshot.facts:
            self._section('¿Sabías que…?')
            for fact in snapshot.facts:self._body.pack_start(self._label('• '+fact,secondary=True),False,False,0)
        if snapshot.note:self._body.pack_start(self._label(snapshot.note,secondary=True),False,False,0)
        self._body.show_all()
