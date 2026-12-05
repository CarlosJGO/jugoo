from dataclasses import replace
import json
import subprocess
import time

import pytest

from shell.eventbus import EventBus
from shell.servicios.steam.insights import (
    parse_brief, fetch_brief, InsightsSnapshot, SteamInsightsService,
    STEAM_INSIGHTS_CHANGED, STEAM_INSIGHTS_REFRESH_REQUESTED,
)


def sample():
    return {'version':1,'headline':'12 h conocidas','recommendations':[{'app_id':10,'name':'Example','reason':'Le dedicaste tiempo y hace meses que no lo abres.'}],
        'top_played':[{'app_id':10,'name':'Example','value':'12 h'}],'facts':['Tu juego más jugado…'],'note':'','message':''}


def test_contract_is_small_and_rejects_unknown_versions():
    parsed=parse_brief(sample())
    assert parsed.recommendations[0].appid=='10'
    assert parsed.top_played[0].text=='12 h'
    assert parsed.scanned
    for invalid in (None,[],{'version':9},{'version':1,'facts':{}},{'version':1,'recommendations':'wrong'}):
        with pytest.raises(ValueError):parse_brief(invalid)


def test_contract_bounds_text_lists_and_deduplicates_ids():
    data=sample();data['recommendations']*=10;data['facts']=['x'*1000]*10
    parsed=parse_brief(data)
    assert len(parsed.recommendations)==1 and len(parsed.facts)==3
    assert all(len(f)<=800 for f in parsed.facts)


def test_backend_runs_from_linked_project_not_jugoo(tmp_path,monkeypatch):
    monkeypatch.setenv('XDG_DATA_HOME',str(tmp_path/'data'))
    monkeypatch.setenv('PYTHONPATH','/jugoo-host')
    project=tmp_path/'separate project';(project/'src/steamanalytics').mkdir(parents=True)
    (project/'.venv/bin').mkdir(parents=True);(project/'.venv/bin/python').touch()
    descriptor=tmp_path/'data/steamanalytics/provider.json';descriptor.parent.mkdir(parents=True)
    descriptor.write_text(json.dumps({'project':str(project)}))
    calls=[]
    def run(command,**kwargs):
        calls.append((command,kwargs))
        return subprocess.CompletedProcess(command,0,stdout=json.dumps(sample()))
    monkeypatch.setattr(subprocess,'run',run)
    result=fetch_brief(alternative=True,refresh=False)
    command,args=calls[0]
    assert command[:2]==[str(project/'.venv/bin/python'),'-m']
    assert '--alternative' in command and '--refresh' not in command
    assert args['cwd']==project and 'PYTHONPATH' not in args['env'] and args['timeout']==20
    assert result.recommendations


def test_service_is_lazy_coalesces_and_publishes_on_bus():
    bus=EventBus();jobs=[];events=[]
    service=SteamInsightsService(bus,fetch=lambda **_:parse_brief(sample()),run_async=jobs.append)
    bus.subscribe(STEAM_INSIGHTS_CHANGED,events.append)
    assert jobs==[]  # Sin proceso ni lectura al construir/abrir instalados.
    bus.emit(STEAM_INSIGHTS_REFRESH_REQUESTED,{})
    bus.emit(STEAM_INSIGHTS_REFRESH_REQUESTED,{})
    assert len(jobs)==1 and events[-1].busy
    jobs[0]()
    assert not events[-1].busy and events[-1].recommendations
    service.close();bus.emit(STEAM_INSIGHTS_REFRESH_REQUESTED,{})
    assert len(jobs)==1


def test_refresh_failure_keeps_previous_summary():
    bus=EventBus();fail=[False]
    def fetch(**kwargs):
        if fail[0]:raise subprocess.TimeoutExpired('backend',20)
        return parse_brief(sample())
    service=SteamInsightsService(bus,fetch=fetch,run_async=lambda work:work())
    service.refresh_async();before=service.snapshot
    fail[0]=True;service.refresh_async()
    assert service.snapshot.recommendations==before.recommendations
    assert service.snapshot.message and not service.snapshot.busy
    service.close()


def test_closing_service_drops_late_results():
    bus=EventBus();jobs=[];events=[]
    service=SteamInsightsService(bus,fetch=lambda **_:parse_brief(sample()),run_async=jobs.append)
    bus.subscribe(STEAM_INSIGHTS_CHANGED,events.append)
    service.refresh_async();service.close();jobs[0]()
    assert len(events)==1


def test_insights_widget_uses_text_and_existing_launch_callback():
    from gi.repository import Gtk
    if not Gtk.init_check()[0]: pytest.skip('GTK necesita un display')
    from shell.widgets.juegos.insights import SteamInsightsView
    launched=[];requested=[]
    view=SteamInsightsView(on_refresh=requested.append,on_activate=launched.append)
    view.set_snapshot(parse_brief(sample()))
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
