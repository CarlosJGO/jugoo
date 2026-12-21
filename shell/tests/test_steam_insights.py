import json
import stat
import struct
import subprocess

import pytest

from shell.eventbus import EventBus
from shell.servicios.steam import biblioteca
from shell.servicios.steam.biblioteca import Biblioteca, CADUCIDAD_SEG, ExportadorAusente, JuegoBiblioteca, cargar, exportar, guardar
from shell.servicios.steam.fichas import Ficha, leer_fichas
from shell.servicios.steam.gustos import duracion, hace, resumir
from shell.servicios.steam.insights import (
    InsightGame, InsightsSnapshot, SteamInsightsService, build_snapshot,
    STEAM_INSIGHTS_CHANGED, STEAM_INSIGHTS_REFRESH_REQUESTED,
)

NOW = 1_790_000_000.0
DAY = 86400
ROGUE, HORROR, FARM = 1716, 1667, 87918


def played(appid, name, tags, hours=50, days=5, **extra):
    return JuegoBiblioteca(appid, name, minutes=hours * 60, last_played=NOW - days * DAY, tags=tags, review=90, **extra)


def library(**extra):
    return Biblioteca((
        played('1', 'Isaac', (ROGUE, 19)),
        played('2', 'Hades', (ROGUE, 122), hours=20, days=200),
        JuegoBiblioteca('3', 'Dead Cells', tags=(ROGUE, 19), review=97),
        JuegoBiblioteca('4', 'Farm', tags=(FARM, 597), review=97),
        JuegoBiblioteca('5', 'Malo', tags=(ROGUE, 19), review=30),
        JuegoBiblioteca('6', 'Miedo', tags=(HORROR, 19), review=80),
    ), fetched_at=NOW, **extra)


# ── Motor ────────────────────────────────────────────────────────────────────
def test_unplayed_games_like_yours_come_first_and_explain_why():
    result = resumir(library(), NOW)
    names = [game.name for game in result.recommendations]
    assert names[0] == 'Dead Cells' and 'Malo' not in names and 'Isaac' not in names
    assert 'Isaac' in result.recommendations[0].text
    assert result.recommendations[0].detail == '97 % positivas · roguelike'


def test_comeback_needs_real_hours_and_months_away():
    result = resumir(library(), NOW)
    assert [game.name for game in result.comeback] == ['Hades']
    assert result.comeback[0].text == 'Le dedicaste 20 h y llevas 7 meses sin abrirlo.'


def test_ignored_games_disappear_and_empty_library_is_empty():
    result = resumir(library(), NOW, {'3', '1'})
    assert all(game.appid not in {'1', '3'} for game in result.recommendations + result.top_played)
    assert resumir(Biblioteca(), NOW).headline == ''


def test_each_turn_shows_another_batch_and_wraps_around():
    games = tuple(JuegoBiblioteca(str(i), f'G{i}', tags=(ROGUE, 100 + i), review=80) for i in range(1, 7))
    pages = [{game.appid for game in resumir(Biblioteca(games, NOW, turn), NOW).recommendations} for turn in range(3)]
    assert len(pages[0]) == 4 and not pages[0] & pages[1] and pages[2] == pages[0]


def test_works_without_tags_reviews_or_hours():
    games = (JuegoBiblioteca('1', 'A'), JuegoBiblioteca('2', 'B', minutes=600, last_played=NOW))
    result = resumir(Biblioteca(games, NOW), NOW)
    assert [game.name for game in result.recommendations] == ['A'] and result.top_played[0].share == 1


def test_texts():
    assert [duracion(m) for m in (35, 60, 90, 80 * 60, 2368 * 60)] == ['35 min', '1 h', '1,5 h', '80 h', '2 368 h']
    assert [hace(d) for d in (120, 365, 548, 800)] == ['4 meses', 'un año', '18 meses', '2 años']


# ── Exportación y caché ──────────────────────────────────────────────────────
def fake_exporter(folder, body):
    folder.mkdir(parents=True)
    script = folder / 'steam-game-list'
    script.write_text(f'#!/bin/sh\n{body}\n')
    script.chmod(script.stat().st_mode | stat.S_IEXEC)


def test_export_runs_the_tool_from_local_bin_and_merges_tags(tmp_path, monkeypatch):
    rows = [dict(name='Terraria', appid=105600, playtime_minutes=120, recent_playtime_minutes=None,
                 last_played='2026-12-10T01:36:14Z', achievement_percent=50, installed=False),
            dict(name='Sin datos', appid=20, playtime_minutes=None, last_played=None, achievement_percent=None)]
    (tmp_path / 'rows.json').write_text(json.dumps(rows))
    # El último argumento es la ruta de --output.
    fake_exporter(tmp_path / '.local/bin', f'for last; do :; done; test -z "$PYTHONPATH" && cat "{tmp_path}/rows.json" > "$last"')
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('PATH', '/usr/bin:/bin')
    monkeypatch.setenv('PYTHONPATH', '/jugoo')
    monkeypatch.setattr(biblioteca, 'leer_fichas', lambda ids: {105600: Ficha((3810,), 97)})
    result = exportar(turn=3)
    first, second = result.games
    assert (first.appid, first.minutes, first.recent_minutes, first.tags, first.review) == ('105600', 120, 0, (3810,), 97)
    assert first.last_played > 0 and second.minutes == 0 and second.last_played == 0
    assert result.turn == 3 and not result.caducada()


def test_missing_or_failing_tool(tmp_path, monkeypatch):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('PATH', '/nada')
    with pytest.raises(ExportadorAusente):
        exportar()
    monkeypatch.setenv('PATH', '/usr/bin:/bin')
    fake_exporter(tmp_path / '.local/bin', 'echo "error: open the Library tab" >&2; exit 1')
    with pytest.raises(ValueError, match='Library tab'):
        exportar()


def test_cache_round_trip_expires_weekly_and_survives_garbage(tmp_path):
    path = tmp_path / 'data/steam.json'
    guardar(path, library(turn=2))
    loaded = cargar(path)
    assert loaded == library(turn=2)
    assert not loaded.caducada(NOW + CADUCIDAD_SEG - 1) and loaded.caducada(NOW + CADUCIDAD_SEG)
    assert loaded.caducada(NOW - 1)  # reloj atrasado
    for text in ('{', '[]', '{"version": 9}', '{"version": 1, "games": [{}]}'):
        path.write_text(text)
        assert cargar(path) == Biblioteca()


# ── Fichas (appinfo binario) ─────────────────────────────────────────────────
def appinfo_node(keys=None):
    def key(name):
        return struct.pack('<I', keys.index(name)) if keys is not None else name.encode() + b'\0'
    tags = b''.join(b'\x02' + key(str(i)) + struct.pack('<i', tag) for i, tag in enumerate((ROGUE, 19)))
    common = (b'\x01' + key('name') + b'Juego\0' + b'\x00' + key('store_tags') + tags + b'\x08'
              + b'\x02' + key('review_score') + struct.pack('<i', 7)
              + b'\x02' + key('review_percentage') + struct.pack('<i', 91))
    return b'\x00' + key('appinfo') + b'\x00' + key('common') + common + b'\x08\x08\x08'


KEYS = ['appinfo', 'common', 'name', 'store_tags', '0', '1', 'review_score', 'review_percentage']
TABLE = b''.join(key.encode() + b'\0' for key in KEYS)


def single_file(magic):
    body = b'\0' * 60 + appinfo_node(KEYS if magic == 0x07564429 else None)
    entry = struct.pack('<II', 10, len(body)) + body
    other = struct.pack('<II', 99, 60) + b'\0' * 60
    if magic == 0x07564428:
        return struct.pack('<II', magic, 1) + other + entry + struct.pack('<I', 0)
    entries = other + entry + struct.pack('<I', 0)
    return struct.pack('<IIQ', magic, 1, 16 + len(entries)) + entries + struct.pack('<I', len(KEYS)) + TABLE


def shard_file():
    data = b'\0' * 20 + appinfo_node(KEYS)
    index = struct.pack('<4I', 10, 0, len(data), 4) + b'\0' * 4
    header = struct.pack('<9I', 0, 1, 1, len(index), len(KEYS), len(TABLE), len(data), 0, 0)
    return struct.pack('<II', 0x0756442A, 1) + header + index + TABLE + data


@pytest.mark.parametrize('name, content', [
    ('appinfo.vdf', single_file(0x07564428)), ('appinfo.vdf', single_file(0x07564429)),
    ('appinfo/appinfo_00.vdf', shard_file())])
def test_reads_every_appinfo_format(tmp_path, name, content):
    path = tmp_path / 'appcache' / name
    path.parent.mkdir(parents=True)
    path.write_bytes(content)
    assert leer_fichas([10, 11], [tmp_path]) == {10: Ficha((ROGUE, 19), 91, True)}


def test_unreadable_appinfo_does_not_break_anything(tmp_path):
    (tmp_path / 'appcache').mkdir()
    assert leer_fichas([10], [tmp_path]) == {}
    for content in (b'', b'\x2a', b'\x2aDV\x07' + b'\0' * 10, single_file(0x07564428)[:90]):
        (tmp_path / 'appcache/appinfo.vdf').write_bytes(content)
        assert leer_fichas([10], [tmp_path]) == {}


# ── Servicio ─────────────────────────────────────────────────────────────────
class Harness:
    def __init__(self, tmp_path, fresh=None):
        import time
        self.bus, self.events, self.exports, self.error = EventBus(), [], [], None
        self.path = tmp_path / 'steam.json'
        self.time = time.time
        if fresh is not None:
            guardar(self.path, Biblioteca(library().games, time.time() - (0 if fresh else CADUCIDAD_SEG + 5)))
        self.service = SteamInsightsService(self.bus, path=self.path, export=self.export, run_async=lambda work: work())
        self.bus.subscribe(STEAM_INSIGHTS_CHANGED, self.events.append)

    def export(self, *, turn):
        self.exports.append(turn)
        if self.error:
            raise self.error
        return Biblioteca(library().games, self.time(), turn)

    def ask(self, mode):
        self.bus.emit(STEAM_INSIGHTS_REFRESH_REQUESTED, mode)
        return self.service.snapshot


def test_open_uses_the_saved_week_without_running_the_tool(tmp_path):
    h = Harness(tmp_path, fresh=True)
    assert h.exports == [] and h.events == []
    assert h.ask('open').recommendations and h.exports == [] and len(h.events) == 1
    assert 'cada semana' in h.service.snapshot.note


def test_stale_week_exports_once_with_the_next_batch(tmp_path):
    h = Harness(tmp_path, fresh=False)
    h.ask('open'); h.ask('open')
    assert h.exports == [1] and h.events[0].busy and not h.events[1].busy


def test_alternative_advances_and_persists_while_refresh_keeps_the_batch(tmp_path):
    h = Harness(tmp_path, fresh=True)
    h.ask('alternative')
    assert h.exports == [] and cargar(h.path).turn == 1
    h.ask('refresh')
    assert h.exports == [1]


@pytest.mark.parametrize('error, text', [(ExportadorAusente(), 'instalar.sh'), (ValueError('x'), 'Biblioteca'),
                                         (subprocess.TimeoutExpired('x', 1), 'Biblioteca'), (RuntimeError('x'), 'No pude')])
def test_failures_keep_old_data_and_say_what_to_do(tmp_path, error, text):
    h = Harness(tmp_path, fresh=True)
    h.ask('open')
    h.error = error
    snapshot = h.ask('refresh')
    assert text in snapshot.message and snapshot.recommendations and not snapshot.busy
    h.error = None
    assert h.ask('refresh').message == ''


def test_concurrent_requests_collapse_and_close_drops_late_results(tmp_path):
    bus, jobs, events = EventBus(), [], []
    service = SteamInsightsService(bus, path=tmp_path / 'x.json', export=lambda turn: library(), run_async=jobs.append)
    bus.subscribe(STEAM_INSIGHTS_CHANGED, events.append)
    service.request(); service.request()
    assert len(jobs) == 1
    service.close(); jobs[0]()
    assert events == []
    bus.emit(STEAM_INSIGHTS_REFRESH_REQUESTED, 'open')
    assert len(jobs) == 1


# ── Vista GTK heredada ───────────────────────────────────────────────────────
def test_insights_widget_uses_text_and_existing_launch_callback():
    from gi.repository import Gtk
    if not Gtk.init_check()[0]: pytest.skip('GTK necesita un display')
    from shell.widgets.juegos.insights import SteamInsightsView
    launched=[];requested=[]
    view=SteamInsightsView(on_refresh=requested.append,on_activate=launched.append)
    view.set_snapshot(InsightsSnapshot(recommendations=(InsightGame('10','Example','Porque sí'),),top_played=(InsightGame('10','Example','12 h'),),scanned=True))
    buttons=[w for w in view._body.get_children() if isinstance(w,Gtk.Button)]
    assert len(buttons)==2
    buttons[0].clicked()
    assert launched[0].appid=='10' and launched[0].library_path==''
    view._another.clicked();assert requested==[True]
    view.set_snapshot(InsightsSnapshot(scanned=True))
    assert not view._another.get_sensitive()
    view.destroy()


def test_tab_switcher_enter_cannot_launch_installed_selection():
    import gi
    gi.require_version('Gtk','3.0');gi.require_version('Gdk','3.0')
    from gi.repository import Gtk,Gdk
    if not Gtk.init_check()[0]:pytest.skip('GTK necesita un display')
    from shell.models import SteamGame,SteamCatalogSnapshot
    from shell.widgets.juegos.steam_panel import SteamGamesPanel
    launched=[];requested=[]
    host=Gtk.Window()
    panel=SteamGamesPanel(host,on_activate=lambda game:launched.append(game.appid),on_insights=requested.append)
    try:
        panel.set_snapshot(SteamCatalogSnapshot(games=(SteamGame('10','Example','/test'),),scanned=True))
        panel.get_focus=lambda:panel._section_switcher.get_children()[0]
        event=Gdk.Event.new(Gdk.EventType.KEY_PRESS);event.keyval=Gdk.KEY_Return
        assert panel._on_key_press(panel,event) is False
        assert launched==[]
        panel._insights.show_all();panel._sections.set_visible_child_name('insights')
        assert requested==[False]
        assert panel._on_key_press(panel,event) is False and launched==[]
    finally:
        panel.destroy();host.destroy()
