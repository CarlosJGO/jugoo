"""Etiquetas y reseñas de cada juego, leídas de la caché local de Steam (appinfo).

``steam-game-list`` da horas y fechas, pero no de qué va cada juego. Steam lo
guarda en ``appcache/appinfo``: sin red ni clave de API. Es un extra: si el
formato cambia, las recomendaciones siguen funcionando sin estos datos.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct
from typing import Iterable

from .library import steam_root_candidates

_MAGIC_V40 = 0x07564428  # claves escritas en cada entrada
_MAGIC_V41 = 0x07564429  # tabla de claves al final del archivo
_MAGIC_V42 = 0x0756442A  # un archivo por fragmento, con índice y tabla propios
_ENTRY_HEADER = 68
_SHARD_HEADER = 44
_SHARD_INDEX_ENTRY = 16
_SHARD_DATA_PREFIX = 20


@dataclass(frozen=True)
class Ficha:
    tags: tuple[int, ...] = ()  # de más a menos representativa
    review: int | None = None  # % de reseñas positivas
    few_reviews: bool = False


class _Lector:
    def __init__(self, data: bytes, position: int, keys: list[str] | None):
        self.data, self.position, self.keys = data, position, keys

    def number(self, fmt: str):
        value = struct.unpack_from(fmt, self.data, self.position)[0]
        self.position += struct.calcsize(fmt)
        return value

    def text(self) -> str:
        end = self.data.index(b'\0', self.position)
        value = self.data[self.position:end].decode('utf-8', 'replace')
        self.position = end + 1
        return value

    def node(self) -> dict:
        result: dict = {}
        while True:
            kind = self.number('<B')
            if kind == 8:
                return result
            key = self.text() if self.keys is None else self.keys[self.number('<I')]
            if kind == 0:
                result[key] = self.node()
            elif kind == 1:
                result[key] = self.text()
            elif kind in (2, 4, 6):
                result[key] = self.number('<i')
            elif kind == 3:
                result[key] = self.number('<f')
            elif kind == 7:
                result[key] = self.number('<Q')
            else:
                raise ValueError(f'tipo VDF desconocido: {kind}')


def _entries_v42(data: bytes, wanted: set[int]):
    _, _, count, index_size, key_count, keys_size, _, _, _ = struct.unpack_from('<9I', data, 8)
    keys_start = _SHARD_HEADER + index_size
    data_start = keys_start + keys_size
    reader = _Lector(data, keys_start, None)
    keys = [reader.text() for _ in range(key_count)]
    position = _SHARD_HEADER
    for _ in range(count):
        appid, offset, _size, extra = struct.unpack_from('<4I', data, position)
        position += _SHARD_INDEX_ENTRY + extra
        if appid in wanted:
            yield appid, _Lector(data, data_start + offset + _SHARD_DATA_PREFIX, keys)


def _entries_single(data: bytes, wanted: set[int], magic: int):
    position, keys = 8, None
    if magic == _MAGIC_V41:
        reader = _Lector(data, struct.unpack_from('<Q', data, 8)[0], None)
        keys = [reader.text() for _ in range(reader.number('<I'))]
        position = 16
    while (appid := struct.unpack_from('<I', data, position)[0]) != 0:
        size = struct.unpack_from('<I', data, position + 4)[0]
        if appid in wanted:
            yield appid, _Lector(data, position + _ENTRY_HEADER, keys)
        position += 8 + size


def _ficha(common: dict) -> Ficha:
    tags = common.get('store_tags')
    review = common.get('review_percentage')
    return Ficha(
        tags=tuple(tag for tag in tags.values() if isinstance(tag, int)) if isinstance(tags, dict) else (),
        review=review if isinstance(review, int) and 0 <= review <= 100 else None,
        # Steam reserva el 8 y el 9 (y el 1 y el 2) para cuando hay muchas reseñas.
        few_reviews=common.get('review_score') in (3, 7),
    )


def _read_file(path: Path, wanted: set[int]) -> dict[int, Ficha]:
    data = path.read_bytes()
    magic = struct.unpack_from('<I', data)[0]
    if magic == _MAGIC_V42:
        entries = _entries_v42(data, wanted)
    elif magic in (_MAGIC_V40, _MAGIC_V41):
        entries = _entries_single(data, wanted, magic)
    else:
        raise ValueError(f'formato de appinfo desconocido: 0x{magic:08X}')
    result = {}
    for appid, reader in entries:
        common = reader.node().get('appinfo', {}).get('common', {})
        if isinstance(common, dict):
            result[appid] = _ficha(common)
    return result


def leer_fichas(appids: Iterable[int], roots: Iterable[Path] | None = None) -> dict[int, Ficha]:
    """Fichas de los juegos pedidos; un archivo ilegible se salta, no rompe el resto."""
    wanted = set(appids)
    result: dict[int, Ficha] = {}
    for root in roots if roots is not None else steam_root_candidates():
        cache = Path(root) / 'appcache'
        for path in sorted((cache / 'appinfo').glob('appinfo_*.vdf')) or [cache / 'appinfo.vdf']:
            try:
                result.update(_read_file(path, wanted))
            except FileNotFoundError:
                continue
            except (OSError, ValueError, IndexError, struct.error, RecursionError) as error:
                print(f'shell: steam: no pude leer {path.name}: {error}')
        if result:
            break
    return result
