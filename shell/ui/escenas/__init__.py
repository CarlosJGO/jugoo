"""Fondos animados de los temas: un archivo por escena.

Para añadir uno, crea ``escenas/<nombre>.py`` con una clase ``Escena`` que herede
de ``base.EscenaBase``; un tema lo usa con ``[effects] background = "<nombre>"``.
No hay que registrarlo en ningún sitio. Qt y GTK dibujan la misma escena.
"""
from __future__ import annotations

from functools import lru_cache
from importlib import import_module
import pkgutil

from .base import EscenaBase

PREDETERMINADA = "space"


@lru_cache(maxsize=1)
def nombres() -> tuple[str, ...]:
    return tuple(sorted(item.name for item in pkgutil.iter_modules(__path__) if item.name != "base"))


def crear(nombre: str, ancho: int, alto: int) -> EscenaBase:
    if nombre not in nombres():
        nombre = PREDETERMINADA
    return import_module(f"{__name__}.{nombre}").Escena(ancho, alto)
