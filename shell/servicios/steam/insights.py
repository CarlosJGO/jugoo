"""Consume el resumen de SteamAnalytics como proceso separado, solo al pedirlo."""
from __future__ import annotations

from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
import subprocess
import threading
from typing import Callable

from ...eventbus import EventBus
from ...models import normalize_steam_appid

STEAM_INSIGHTS_CHANGED = 'steam_insights_changed'
STEAM_INSIGHTS_REFRESH_REQUESTED = 'steam_insights_refresh_requested'


@dataclass(frozen=True)
class InsightGame:
    appid: str
    name: str
    text: str


@dataclass(frozen=True)
class InsightsSnapshot:
    headline: str = ''
    recommendations: tuple[InsightGame, ...] = ()
    top_played: tuple[InsightGame, ...] = ()
    facts: tuple[str, ...] = ()
    note: str = ''
    message: str = ''
    busy: bool = False
    scanned: bool = False


def _text(value: object, limit: int = 800) -> str:
    return value[:limit] if isinstance(value, str) else ''


def parse_brief(value: object) -> InsightsSnapshot:
    if not isinstance(value, dict) or value.get('version') != 1:
        raise ValueError('Formato de resumen desconocido')
    def games(key: str, label: str, limit: int) -> tuple[InsightGame, ...]:
        rows = value.get(key, [])
        if not isinstance(rows, list):
            raise ValueError('Lista de resumen inválida')
        result = []
        seen = set()
        for row in rows[:limit]:
            if not isinstance(row, dict):
                raise ValueError('Juego de resumen inválido')
            appid = normalize_steam_appid(row.get('app_id'))
            if not appid or appid in seen:
                continue
            seen.add(appid)
            result.append(InsightGame(appid, _text(row.get('name'),256) or f'App {appid}', _text(row.get(label))))
        return tuple(result)
    facts = value.get('facts', [])
    if not isinstance(facts, list):
        raise ValueError('Curiosidades inválidas')
    return InsightsSnapshot(headline=_text(value.get('headline')), recommendations=games('recommendations','reason',3),
        top_played=games('top_played','value',5), facts=tuple(_text(f) for f in facts[:3] if isinstance(f,str)),
        note=_text(value.get('note')), message=_text(value.get('message')), scanned=True)


def fetch_brief(*, alternative: bool = False, refresh: bool = True) -> InsightsSnapshot:
    data_home = Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))
    descriptor = data_home/'steamanalytics/provider.json'
    info = json.loads(descriptor.read_text())
    project = Path(info['project']).expanduser()
    python = project/'.venv/bin/python'
    if not python.is_file() or not (project/'src/steamanalytics').is_dir():
        raise ValueError('Proveedor no disponible')
    command = [str(python),'-m','steamanalytics.cli','brief']
    if refresh: command.append('--refresh')
    if alternative: command.append('--alternative')
    env = dict(os.environ)
    env.pop('PYTHONPATH',None)
    env.pop('PYTHONHOME',None)
    result = subprocess.run(command,cwd=project,env=env,capture_output=True,text=True,timeout=20)
    if result.returncode != 0 or len(result.stdout) > 65536:
        raise ValueError('No se pudo obtener el resumen')
    return parse_brief(json.loads(result.stdout))


class SteamInsightsService:
    def __init__(self, bus: EventBus, *, fetch=fetch_brief, run_async: Callable | None = None):
        self._bus, self._fetch = bus, fetch
        self._run_async = run_async or (lambda work: threading.Thread(target=work,name='steam-insights',daemon=True).start())
        self._snapshot = InsightsSnapshot()
        self._lock = threading.Lock()
        self._closed = False
        bus.subscribe(STEAM_INSIGHTS_REFRESH_REQUESTED,self._requested,on_main=False)

    @property
    def snapshot(self) -> InsightsSnapshot:
        with self._lock:
            return self._snapshot

    def refresh_async(self, *, alternative: bool = False, refresh: bool = True) -> None:
        with self._lock:
            if self._closed or self._snapshot.busy:
                return
            self._snapshot = replace(self._snapshot,busy=True,message='')
            loading = self._snapshot
        self._bus.emit(STEAM_INSIGHTS_CHANGED,loading)
        def work():
            try:
                result = self._fetch(alternative=alternative,refresh=refresh)
            except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
                result = replace(loading,busy=False,scanned=True,message='No pude actualizar el resumen. Puedes volver a intentarlo.')
            with self._lock:
                if self._closed:
                    return
                self._snapshot = result
            self._bus.emit(STEAM_INSIGHTS_CHANGED,result)
        self._run_async(work)

    def _requested(self, request: object) -> None:
        args = request if isinstance(request,dict) else {}
        self.refresh_async(alternative=bool(args.get('alternative')),refresh=not bool(args.get('alternative')))

    def close(self) -> None:
        with self._lock:
            self._closed = True
        self._bus.unsubscribe(STEAM_INSIGHTS_REFRESH_REQUESTED,self._requested)
