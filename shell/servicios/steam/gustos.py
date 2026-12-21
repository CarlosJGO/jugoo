"""Qué recomendar de tu biblioteca, a partir de lo que ya juegas. Sin E/S ni red.

Cada juego es un vector de etiquetas de la tienda, donde pesan más las que lo
definen y las menos comunes en tu biblioteca. Tu gusto es la suma de los
vectores de lo que juegas, según horas y cuánto hace que lo abriste. Un juego
puntúa por parecido con ese gusto y por sus reseñas.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
import math
from typing import Collection

from .biblioteca import Biblioteca, JuegoBiblioteca

_DIA = 86400.0
SIN_ESTRENAR_MIN = 60  # con menos de una hora cuenta como sin probar
RETOMAR_MIN = 120
RETOMAR_DIAS = 90
RESENA_MINIMA = 60
_CANDIDATOS = 24
_POR_TANDA = 4
_RETOMAR_POR_TANDA = 3

# id de etiqueta de Steam -> (familia, nombre). Solo las que describen un juego:
# «Un jugador», «Acción» o «Indie» no dicen nada. Una familia se nombra una vez.
ETIQUETAS: dict[int, tuple[str, str]] = {
    9: ('estrategia', 'estrategia'), 1741: ('estrategia', 'estrategia por turnos'), 1708: ('estrategia', 'táctica'),
    14139: ('estrategia', 'táctica por turnos'), 1645: ('defensa', 'tower defense'),
    122: ('rpg', 'RPG'), 4231: ('rpg', 'RPG de acción'),
    1716: ('roguelike', 'roguelike'), 3959: ('roguelike', 'roguelite'), 42804: ('roguelike', 'roguelike de acción'),
    1625: ('plataformas', 'plataformas'), 5379: ('plataformas', 'plataformas 2D'), 5395: ('plataformas', 'plataformas 3D'),
    5537: ('plataformas', 'puzles y plataformas'), 1628: ('metroidvania', 'metroidvania'),
    1662: ('supervivencia', 'supervivencia'), 1100689: ('supervivencia', 'supervivencia'),
    1667: ('terror', 'terror'), 1721: ('terror', 'terror psicológico'), 3978: ('terror', 'terror y supervivencia'),
    1663: ('disparos', 'FPS'), 1774: ('disparos', 'disparos'), 3814: ('disparos', 'disparos en tercera persona'),
    4637: ('disparos', 'disparos cenitales'), 4255: ('disparos', "shoot 'em up"), 4885: ('bullet hell', 'bullet hell'),
    1643: ('construcción', 'construcción'), 7332: ('construcción', 'construcción de bases'),
    12472: ('gestión', 'gestión'), 8945: ('gestión', 'gestión de recursos'), 255534: ('automatización', 'automatización'),
    1685: ('cooperativo', 'cooperativo'), 3843: ('cooperativo', 'cooperativo en línea'), 3841: ('cooperativo', 'cooperativo local'),
    3810: ('sandbox', 'sandbox'), 1695: ('mundo abierto', 'mundo abierto'), 1702: ('crafteo', 'crafteo'),
    3834: ('exploración', 'exploración'), 1720: ('mazmorras', 'mazmorras'), 1664: ('puzles', 'puzles'),
    1687: ('sigilo', 'sigilo'), 9204: ('simulación inmersiva', 'simulación inmersiva'), 1742: ('historia', 'buena historia'),
    1646: ('hack and slash', 'hack and slash'), 1743: ('peleas', 'peleas'), 4158: ('peleas', "beat 'em up"),
    29482: ('souls', 'tipo Souls'), 1666: ('cartas', 'cartas'), 32322: ('cartas', 'construcción de mazos'),
    1698: ('point and click', 'point and click'), 3799: ('novela visual', 'novela visual'), 1752: ('ritmo', 'ritmo'),
    699: ('carreras', 'carreras'), 701: ('deportes', 'deportes'), 87918: ('granjas', 'granjas'), 1770: ('mesa', 'juego de mesa'),
    3942: ('ciencia ficción', 'ciencia ficción'), 1755: ('espacio', 'espacio'), 1684: ('fantasía', 'fantasía'),
    4604: ('fantasía', 'fantasía oscura'), 4172: ('medieval', 'medieval'), 1659: ('zombis', 'zombis'),
    3835: ('postapocalíptico', 'postapocalíptico'), 5716: ('misterio', 'misterio'), 3964: ('pixel art', 'pixel art'),
    5125: ('procedural', 'mundos procedurales'), 3968: ('física', 'física'), 1773: ('arcade', 'arcade'),
    5363: ('destrucción', 'destrucción'), 3878: ('competitivo', 'competitivo'), 1654: ('relajante', 'relajante'),
    5900: ('paseo', 'simulador de caminar'), 4328: ('ciudades', 'construcción de ciudades'),
}

_MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
          'noviembre', 'diciembre')


@dataclass(frozen=True)
class Sugerencia:
    appid: str
    name: str
    text: str  # por qué está aquí
    detail: str = ''  # reseñas y de qué va
    share: float = 0.0  # 0–1, longitud de la barra del top


@dataclass(frozen=True)
class Resumen:
    headline: str = ''
    recommendations: tuple[Sugerencia, ...] = ()
    comeback: tuple[Sugerencia, ...] = ()
    recent: tuple[Sugerencia, ...] = ()
    top_played: tuple[Sugerencia, ...] = ()
    facts: tuple[str, ...] = ()


def duracion(minutes: int) -> str:
    if minutes < 60:
        return f'{minutes} min'
    hours = minutes / 60
    text = f'{hours:.1f}'.removesuffix('.0') if hours < 10 else f'{hours:,.0f}'
    return text.replace(',', ' ').replace('.', ',') + ' h'


def hace(days: float) -> str:
    if days < 60:
        return f'{max(1, round(days))} días'
    months = round(days / 30.4)
    if months < 24:
        return 'un año' if months == 12 else f'{months} meses'
    return f'{round(days / 365)} años'


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} y {names[-1]}"


def _nombrar(tags, limit: int) -> list[str]:
    names: dict[str, str] = {}
    for tag in tags:
        if tag in ETIQUETAS:
            names.setdefault(*ETIQUETAS[tag])
    return list(names.values())[:limit]


class _Perfil:
    def __init__(self, games: tuple[JuegoBiblioteca, ...], now: float):
        frequency = Counter(tag for game in games for tag in set(game.tags))
        self._rarity = {tag: math.log((len(games) + 1) / (count + 1)) for tag, count in frequency.items()}
        self._vectors = {game.appid: self._vector(game) for game in games}
        self.played: dict[str, tuple[JuegoBiblioteca, float]] = {}
        self.taste: Counter[int] = Counter()
        for game in games:
            if game.minutes < SIN_ESTRENAR_MIN:
                continue
            days = max(0.0, now - game.last_played) / _DIA
            weight = math.log1p(game.minutes / 60) * (0.35 + 0.65 * math.exp(-days / 240))
            self.played[game.appid] = game, weight
            for tag, value in self._vectors[game.appid].items():
                self.taste[tag] += weight * value
        self._norm = math.sqrt(sum(value * value for value in self.taste.values())) or 1.0

    def _vector(self, game: JuegoBiblioteca) -> dict[int, float]:
        raw = {tag: self._rarity[tag] / (1 + index / 4) for index, tag in enumerate(game.tags)}
        norm = math.sqrt(sum(value * value for value in raw.values())) or 1.0
        return {tag: value / norm for tag, value in raw.items()}

    def similar(self, one: str, other: str) -> float:
        a, b = self._vectors[one], self._vectors[other]
        return sum(value * b.get(tag, 0.0) for tag, value in a.items())

    def affinity(self, game: JuegoBiblioteca) -> float:
        return sum(value * self.taste[tag] for tag, value in self._vectors[game.appid].items()) / self._norm

    def because(self, game: JuegoBiblioteca) -> list[str]:
        """Hasta dos juegos tuyos que explican la sugerencia."""
        scored = sorted(((self.similar(game.appid, appid), weight, other.name)
                         for appid, (other, weight) in self.played.items() if appid != game.appid),
                        key=lambda item: item[0] * math.sqrt(item[1]), reverse=True)
        return [name for similarity, _, name in scored[:2] if similarity >= 0.25]

    def favourites(self, limit: int) -> list[str]:
        return _nombrar((tag for tag, _ in self.taste.most_common()), limit)


def _quality(game: JuegoBiblioteca) -> float:
    if game.review is None:
        return 0.4
    value = max(0.0, (game.review - 50) / 50)
    return value * 0.8 if game.few_reviews else value


def _detail(game: JuegoBiblioteca) -> str:
    parts = [] if game.review is None else [f'{game.review} % positivas']
    return ' · '.join(parts + _nombrar(game.tags, 2))


def _varied(scored: list[tuple[float, JuegoBiblioteca]], profile: _Perfil, page: int) -> list[JuegoBiblioteca]:
    """De mejor a peor, sin llenar una misma tanda de juegos casi iguales."""
    pending = sorted(scored, key=lambda item: (-item[0], item[1].name))[:_CANDIDATOS * 2]
    chosen: list[JuegoBiblioteca] = []
    while pending and len(chosen) < _CANDIDATOS:
        current = chosen[len(chosen) - len(chosen) % page:]
        best = max(pending, key=lambda item: item[0] - 0.35 * max(
            (profile.similar(item[1].appid, other.appid) for other in current), default=0.0))
        pending.remove(best)
        chosen.append(best[1])
    return chosen


def _page(games: list[JuegoBiblioteca], size: int, turn: int) -> list[JuegoBiblioteca]:
    pages = max(1, math.ceil(len(games) / size))
    start = turn % pages * size
    return games[start:start + size]


def _worth(game: JuegoBiblioteca) -> bool:
    return game.review is None or game.review >= RESENA_MINIMA


def _unplayed(games, profile: _Perfil, turn: int) -> tuple[Sugerencia, ...]:
    candidates = [game for game in games if game.minutes < SIN_ESTRENAR_MIN and _worth(game)]
    best = max((profile.affinity(game) for game in candidates), default=0.0) or 1.0
    scored = [(0.6 * profile.affinity(game) / best + 0.4 * _quality(game), game) for game in candidates]
    result = []
    for game in _page(_varied(scored, profile, _POR_TANDA), _POR_TANDA, turn):
        because = profile.because(game)
        text = f'Se parece a {_join(because)}.' if because else 'De lo mejor valorado que tienes sin estrenar.'
        if game.minutes:
            text += f' Solo le diste {duracion(game.minutes)}.'
        result.append(Sugerencia(game.appid, game.name, text, _detail(game)))
    return tuple(result)


def _comeback(games, profile: _Perfil, now: float, turn: int) -> tuple[Sugerencia, ...]:
    candidates = [game for game in games if game.minutes >= RETOMAR_MIN and game.last_played
                  and now - game.last_played >= RETOMAR_DIAS * _DIA and game.achievements != 100 and _worth(game)]
    best = max((profile.affinity(game) for game in candidates), default=0.0) or 1.0
    scored = [(0.5 * min(1.0, math.log1p(game.minutes / 60) / math.log1p(60)) + 0.3 * profile.affinity(game) / best
               + 0.2 * _quality(game), game) for game in candidates]
    return tuple(
        Sugerencia(game.appid, game.name,
                   f'Le dedicaste {duracion(game.minutes)} y llevas {hace((now - game.last_played) / _DIA)} sin abrirlo.',
                   _detail(game))
        for game in _page(_varied(scored, profile, _RETOMAR_POR_TANDA), _RETOMAR_POR_TANDA, turn))


def _facts(games, played: list[JuegoBiblioteca], total: int, now: float) -> tuple[str, ...]:
    facts = []
    if len(played) > 10:
        share = round(sum(game.minutes for game in played[:5]) * 100 / total)
        facts.append(f'Tus 5 juegos más jugados se llevan el {share} % de tus horas.')
    unopened = [game for game in games if not game.minutes and game.review is not None and not game.few_reviews]
    if unopened:
        best = max(unopened, key=lambda game: game.review)
        facts.append(f'Lo mejor valorado que nunca abriste es {best.name}, con un {best.review} % de reseñas positivas.')
    forgotten = [game for game in played if game.minutes >= 600 and game.last_played]
    if forgotten:
        oldest = min(forgotten, key=lambda game: game.last_played)
        if now - oldest.last_played >= 180 * _DIA:
            when = datetime.fromtimestamp(oldest.last_played)
            facts.append(f'{oldest.name} suma {duracion(oldest.minutes)}, pero no lo abres desde '
                         f'{_MESES[when.month - 1]} de {when.year}.')
    return tuple(facts)


def resumir(library: Biblioteca, now: float, ignored: Collection[str] = ()) -> Resumen:
    games = tuple(game for game in library.games if game.appid not in ignored)
    if not games:
        return Resumen()
    profile = _Perfil(games, now)
    played = sorted((game for game in games if game.minutes), key=lambda game: -game.minutes)
    total = sum(game.minutes for game in played)
    headline = f'{len(games)} juegos · {duracion(total)} jugadas · {len(games) - len(played)} sin estrenar'
    if favourites := profile.favourites(4):
        headline += f'\nLo tuyo: {_join(favourites)}.'
    recent = sorted((game for game in games if game.recent_minutes), key=lambda game: -game.recent_minutes)[:4]
    return Resumen(
        headline=headline,
        recommendations=_unplayed(games, profile, library.turn),
        comeback=_comeback(games, profile, now, library.turn),
        recent=tuple(Sugerencia(game.appid, game.name, duracion(game.recent_minutes)) for game in recent),
        top_played=tuple(Sugerencia(game.appid, game.name, duracion(game.minutes), share=game.minutes / played[0].minutes)
                         for game in played[:5]),
        facts=_facts(games, played, total, now),
    )
