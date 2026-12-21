"""Biblioteca completa de Steam: la exporta ``steam-game-list`` y se guarda una semana.

https://github.com/aesxsc/steam-game-list-exporter (lo instala instalar.sh con pipx).
Lee solo la caché local de Steam: ni red ni clave de API.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from ...models import normalize_steam_appid
from .fichas import Ficha, leer_fichas

COMANDO = 'steam-game-list'
CADUCIDAD_SEG = 7 * 24 * 3600
_VERSION = 1
_TIMEOUT_SEG = 60


class ExportadorAusente(RuntimeError):
    """``steam-game-list`` no está instalado."""


@dataclass(frozen=True)
class JuegoBiblioteca:
    appid: str
    name: str
    minutes: int = 0
    recent_minutes: int = 0  # últimas dos semanas
    last_played: float = 0.0
    achievements: float | None = None  # % conseguido; Steam solo lo guarda de algunos
    tags: tuple[int, ...] = ()
    review: int | None = None
    few_reviews: bool = False


@dataclass(frozen=True)
class Biblioteca:
    games: tuple[JuegoBiblioteca, ...] = ()
    fetched_at: float = 0.0
    turn: int = 0  # qué tanda de sugerencias toca

    def caducada(self, now: float | None = None) -> bool:
        age = (time.time() if now is None else now) - self.fetched_at
        return not self.games or not 0 <= age < CADUCIDAD_SEG


def buscar_exportador() -> str | None:
    # pipx instala en ~/.local/bin, que no siempre está en el PATH de la sesión.
    return shutil.which(COMANDO) or shutil.which(COMANDO, path=str(Path.home() / '.local/bin'))


def _timestamp(value: object) -> float:
    try:
        return datetime.fromisoformat(value).timestamp() if isinstance(value, str) else 0.0
    except ValueError:
        return 0.0


def _minutes(value: object) -> int:
    return max(0, value) if type(value) is int else 0


def _run(command: str) -> list:
    env = {key: value for key, value in os.environ.items() if key not in ('PYTHONPATH', 'PYTHONHOME')}
    with tempfile.TemporaryDirectory(prefix='jugoo-steam-') as folder:
        output = Path(folder) / 'juegos.json'
        result = subprocess.run(
            [command, '--format', 'json', '--all-metrics', '--include-appid', '--output', str(output)],
            env=env, capture_output=True, text=True, timeout=_TIMEOUT_SEG)
        if result.returncode != 0:
            raise ValueError(result.stderr.strip()[-300:] or f'{COMANDO} terminó con {result.returncode}')
        rows = json.loads(output.read_text(encoding='utf-8'))
    if not isinstance(rows, list):
        raise ValueError('Exportación de Steam inválida')
    return rows


def exportar(*, turn: int = 0) -> Biblioteca:
    command = buscar_exportador()
    if command is None:
        raise ExportadorAusente(COMANDO)
    rows = {appid: row for row in _run(command)
            if isinstance(row, dict) and (appid := normalize_steam_appid(row.get('appid')))}
    if not rows:
        raise ValueError('La exportación de Steam vino vacía')
    fichas = leer_fichas(int(appid) for appid in rows)
    games = []
    for appid, row in rows.items():
        percent = row.get('achievement_percent')
        ficha = fichas.get(int(appid), Ficha())
        games.append(JuegoBiblioteca(
            appid=appid, name=str(row.get('name') or f'App {appid}')[:256],
            minutes=_minutes(row.get('playtime_minutes')),
            recent_minutes=_minutes(row.get('recent_playtime_minutes')),
            last_played=_timestamp(row.get('last_played')),
            achievements=float(percent) if isinstance(percent, (int, float)) else None,
            tags=ficha.tags, review=ficha.review, few_reviews=ficha.few_reviews))
    return Biblioteca(tuple(games), time.time(), turn)


def cargar(path: Path) -> Biblioteca:
    """Última exportación guardada; vacía si no hay o no se entiende."""
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if data['version'] != _VERSION:
            return Biblioteca()
        games = tuple(JuegoBiblioteca(**{**row, 'tags': tuple(row['tags'])}) for row in data['games'])
        return Biblioteca(games, float(data['fetched_at']), int(data['turn']))
    except FileNotFoundError:
        return Biblioteca()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'shell: steam: no pude leer {path.name}: {error}')
        return Biblioteca()


def guardar(path: Path, library: Biblioteca) -> None:
    temporary = path.with_suffix('.tmp')
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps({'version': _VERSION, **asdict(library)}, ensure_ascii=False), encoding='utf-8')
        temporary.replace(path)
    except OSError as error:
        print(f'shell: steam: no pude guardar {path.name}: {error}')
        temporary.unlink(missing_ok=True)
