"""Lluvia de letras del tema Matrix, del color primario del tema que la use."""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Any

import cairo

from .base import EscenaBase, mix, rgb


@dataclass(frozen=True)
class Glyph:
    x: float
    y: float
    char: str
    size: float
    alpha: float
    speed: float
    phase: float


class Escena(EscenaBase):
    def __init__(self, width: int, height: int) -> None:
        super().__init__(width, height)
        self.glyphs = _generate(width, height)

    def paint(self, cr: cairo.Context, theme: Any, elapsed_ms: int) -> None:
        width, height = self.width, self.height
        void = rgb(theme.colors.background) if theme is not None else (0.01, 0.03, 0.03)
        glow = rgb(theme.colors.primary) if theme is not None else (0.25, 0.96, 0.42)
        gradient = cairo.LinearGradient(0, 0, 0, height)
        gradient.add_color_stop_rgb(0.0, *void)
        gradient.add_color_stop_rgb(1.0, *mix(void, glow, 0.02))
        cr.set_source(gradient)
        cr.rectangle(0, 0, width, height)
        cr.fill()

        ink = mix(glow, (1.0, 1.0, 1.0), 0.2)
        t = elapsed_ms / 1000.0
        cr.select_font_face("monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for glyph in self.glyphs:
            if glyph.x > width + 20 or glyph.y > height + 20:
                continue
            flicker = 0.2 + 0.8 * (0.5 + 0.5 * math.sin(t * glyph.speed + glyph.phase))
            cr.set_font_size(glyph.size)
            cr.set_source_rgba(*ink, max(0.12, min(1.0, glyph.alpha * flicker)))
            cr.move_to(glyph.x, glyph.y)
            cr.show_text(glyph.char)


def _generate(width: int, height: int) -> tuple[Glyph, ...]:
    rng = random.Random(0xC0D3E0 ^ (width * 65537) ^ (height * 131071))
    chars = "01ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    columns = max(8, min(20, int(width / 26)))
    stack_cap = max(8, min(18, int(height / 16)))
    glyphs: list[Glyph] = []
    for column in range(columns):
        x = 8.0 + column * (max(12.0, width / max(columns, 1) * 0.9))
        stack = rng.randint(7, stack_cap)
        for row in range(stack):
            y = float(row * rng.uniform(12.0, 18.0))
            glyphs.append(
                Glyph(
                    x=x,
                    y=y,
                    char=rng.choice(chars),
                    size=rng.uniform(9.0, 12.5),
                    alpha=rng.uniform(0.18, 0.8),
                    speed=rng.uniform(0.7, 1.8),
                    phase=rng.uniform(0.0, math.tau),
                )
            )
    return tuple(glyphs)
