"""Lo que tiene que saber hacer una escena. Solo Cairo: nada de Qt, GTK ni temporizadores."""
from __future__ import annotations

from typing import Any

import cairo

RGB = tuple[float, float, float]


def rgb(color: str) -> RGB:
    return tuple(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))  # type: ignore[return-value]


def mix(a: RGB, b: RGB, amount: float) -> RGB:
    return tuple(x + (y - x) * amount for x, y in zip(a, b))  # type: ignore[return-value]


class EscenaBase:
    """Se crea una por tamaño de ventana y se le pide que pinte cada cuadro.

    Todo debe salir del tamaño y de ``elapsed_ms``: así un panel enseña siempre
    lo mismo. Los colores se leen del tema, no se fijan aquí, para que cualquier
    paleta pueda usar cualquier escena.
    """

    def __init__(self, width: int, height: int) -> None:
        self.width, self.height = width, height

    def paint(self, cr: cairo.Context, theme: Any, elapsed_ms: int) -> None:
        raise NotImplementedError

    def release(self) -> None:
        """La ventana se ocultó: soltar lo que se guardara para dibujar más rápido."""

    def lively(self, elapsed_ms: int) -> bool:
        """True si pasa algo rápido y hacen falta todos los cuadros."""
        return False
