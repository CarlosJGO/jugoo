"""Shared Cairo scenery for GTK and Qt; contains no toolkit state or I/O.

The animated scenes live in ``escenas``, one per file.
"""
from __future__ import annotations
import math
from typing import Any, Sequence
import cairo

Theme = Any
CornerRadii = float | tuple[float, float, float, float]


def color_to_rgb(color: str) -> tuple[float, float, float]:
    return tuple(int(color[i:i+2], 16) / 255 for i in (1, 3, 5))


def _normalize_radii(value: CornerRadii) -> tuple[float, float, float, float]:
    if isinstance(value, (int, float)):
        radius = max(0.0, float(value))
        return (radius, radius, radius, radius)
    if len(value) != 4:
        raise ValueError("corner_radius tuple must be (tl, tr, br, bl)")
    return tuple(max(0.0, float(part)) for part in value)  # type: ignore[return-value]


def _path_rounded_rect(
    cr: cairo.Context,
    x: float,
    y: float,
    width: float,
    height: float,
    radii: Sequence[float],
) -> None:
    tl, tr, br, bl = radii
    if tl <= 0 and tr <= 0 and br <= 0 and bl <= 0:
        cr.rectangle(x, y, width, height)
        return

    max_tl = min(tl, width / 2.0, height / 2.0)
    max_tr = min(tr, width / 2.0, height / 2.0)
    max_br = min(br, width / 2.0, height / 2.0)
    max_bl = min(bl, width / 2.0, height / 2.0)

    cr.new_sub_path()
    if max_tr > 0:
        cr.arc(x + width - max_tr, y + max_tr, max_tr, -math.pi / 2.0, 0.0)
    else:
        cr.move_to(x + width, y)
    if max_br > 0:
        cr.arc(x + width - max_br, y + height - max_br, max_br, 0.0, math.pi / 2.0)
    else:
        cr.line_to(x + width, y + height)
    if max_bl > 0:
        cr.arc(x + max_bl, y + height - max_bl, max_bl, math.pi / 2.0, math.pi)
    else:
        cr.line_to(x, y + height)
    if max_tl > 0:
        cr.arc(x + max_tl, y + max_tl, max_tl, math.pi, 3.0 * math.pi / 2.0)
    else:
        cr.line_to(x, y)
    cr.close_path()


def _theme_background_name(theme: Theme | None) -> str:
    if theme is None:
        return "space"
    return str(getattr(theme.effects, "background", "space")).lower()


def _paint_flat_background(
    cr: cairo.Context,
    width: float,
    height: float,
    theme: Theme | None,
) -> None:
    cr.set_source_rgb(*(color_to_rgb(theme.colors.background) if theme is not None else (0.02, 0.03, 0.06)))
    cr.rectangle(0, 0, width, height)
    cr.fill()


def _rim_rgb(theme: Theme | None) -> tuple[float, float, float]:
    if theme is None:
        return (0.32, 0.39, 0.55)
    return color_to_rgb(theme.colors.border_active)
