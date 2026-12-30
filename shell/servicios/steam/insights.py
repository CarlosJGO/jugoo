"""«Para ti»: sugerencias sobre toda la biblioteca de Steam, no solo lo instalado.

Se abre con lo guardado en disco y la biblioteca se vuelve a exportar una vez por
semana (o con «Actualizar»). Todo el trabajo va fuera del hilo principal.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
import subprocess
import threading
import time
from typing import Callable, Collection

from ...eventbus import EventBus
from ...runtime_paths import steam_library_path
from . import biblioteca
from .biblioteca import Biblioteca, ExportadorAusente
from .gustos import Sugerencia, resumir
from .images import ARTWORK_VERTICAL, find_librarycache_image, librarycache_dirs

STEAM_INSIGHTS_CHANGED = 'steam_insights_changed'
# Contenido: uno de los modos de abajo.
STEAM_INSIGHTS_REFRESH_REQUESTED = 'steam_insights_refresh_requested'

MODE_OPEN = 'open'  # mostrar lo guardado; exportar solo si ya pasó una semana
MODE_ALTERNATIVE = 'alternative'  # siguiente tanda, con los mismos datos
MODE_REFRESH = 'refresh'  # exportar ahora

INSIGHT_SECTIONS = ('recommendations', 'comeback', 'recent', 'top_played')


@dataclass(frozen=True)
class InsightGame:
    appid: str
    name: str
    text: str
    detail: str = ''
    share: float = 0.0
    image_path: str = ''


@dataclass(frozen=True)
class InsightsSnapshot:
    headline: str = ''
    recommendations: tuple[InsightGame, ...] = ()
    comeback: tuple[InsightGame, ...] = ()
    recent: tuple[InsightGame, ...] = ()
    top_played: tuple[InsightGame, ...] = ()
    facts: tuple[str, ...] = ()
    note: str = ''
    message: str = ''
    busy: bool = False
    scanned: bool = False

    @property
    def games(self) -> tuple[InsightGame, ...]:
        return tuple(game for section in INSIGHT_SECTIONS for game in getattr(self, section))


def build_snapshot(library: Biblioteca, *, ignored: Collection[str] = (), message: str = '',
                   now: float | None = None) -> InsightsSnapshot:
    now = time.time() if now is None else now
    summary = resumir(library, now, ignored)
    dirs = librarycache_dirs()

    def cards(games: tuple[Sugerencia, ...]) -> tuple[InsightGame, ...]:
        return tuple(InsightGame(game.appid, game.name, game.text, game.detail, game.share,
                                 str(find_librarycache_image(game.appid, ARTWORK_VERTICAL, dirs) or ''))
                     for game in games)

    note = ''
    if library.games:
        note = f'Datos del {datetime.fromtimestamp(library.fetched_at):%d/%m/%Y}. Se actualizan solos cada semana.'
    return InsightsSnapshot(headline=summary.headline, facts=summary.facts, note=note, message=message, scanned=True,
                            **{section: cards(getattr(summary, section)) for section in INSIGHT_SECTIONS})


class SteamInsightsService:
    def __init__(self, bus: EventBus, *, path: Path | None = None, export=biblioteca.exportar,
                 ignored: Callable[[], Collection[str]] = tuple, run_async: Callable | None = None):
        self._bus, self._export, self._ignored = bus, export, ignored
        self._path = path or steam_library_path()
        self._run_async = run_async or (lambda work: threading.Thread(target=work, name='steam-insights', daemon=True).start())
        self._snapshot = InsightsSnapshot()
        self._lock = threading.Lock()
        self._working = False
        self._closed = False
        bus.subscribe(STEAM_INSIGHTS_REFRESH_REQUESTED, self._requested, on_main=False)

    @property
    def snapshot(self) -> InsightsSnapshot:
        with self._lock:
            return self._snapshot

    def request(self, mode: str = MODE_OPEN) -> None:
        with self._lock:
            if self._closed or self._working:
                return
            self._working = True
        self._run_async(lambda: self._work(mode))

    def _work(self, mode: str) -> None:
        try:
            snapshot = self._build(mode)
        except Exception as error:  # el panel no puede quedarse en «Actualizando…»
            print(f'shell: steam: falló «Para ti»: {error!r}')
            snapshot = replace(self.snapshot, busy=False, scanned=True, message='No pude preparar tu resumen.')
        self._publish(snapshot)
        with self._lock:
            self._working = False

    def _build(self, mode: str) -> InsightsSnapshot:
        library = biblioteca.cargar(self._path)
        message = ''
        stale = library.caducada()
        if mode == MODE_REFRESH or stale:
            self._publish(replace(self.snapshot, busy=True, message=''))
            try:
                # Cada semana toca otra tanda; «Actualizar» a mano conserva la que ves.
                turn = library.turn + (1 if library.games and mode != MODE_REFRESH else 0)
                library = self._export(turn=turn)
                biblioteca.guardar(self._path, library)
            except ExportadorAusente:
                message = 'Falta «steam-game-list». Ejecuta ./instalar.sh y elige el grupo de Steam.'
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                print(f'shell: steam: no pude exportar la biblioteca: {error}')
                message = 'No pude leer tu biblioteca. Abre la pestaña Biblioteca de Steam y vuelve a intentarlo.'
        elif mode == MODE_ALTERNATIVE:
            library = replace(library, turn=library.turn + 1)
            biblioteca.guardar(self._path, library)
        return build_snapshot(library, ignored=frozenset(self._ignored()), message=message)

    def _publish(self, snapshot: InsightsSnapshot) -> None:
        with self._lock:
            if self._closed:
                return
            self._snapshot = snapshot
        self._bus.emit(STEAM_INSIGHTS_CHANGED, snapshot)

    def _requested(self, mode: object) -> None:
        if mode in (MODE_OPEN, MODE_ALTERNATIVE, MODE_REFRESH):
            self.request(mode)

    def close(self) -> None:
        with self._lock:
            self._closed = True
        self._bus.unsubscribe(STEAM_INSIGHTS_REFRESH_REQUESTED, self._requested)
