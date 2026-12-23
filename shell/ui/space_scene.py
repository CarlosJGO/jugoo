"""Escena espacial del tema Space: vacío, nebulosas, estrellas, planetas errantes y asteroides.

La comparten GTK y Qt (solo Cairo, sin temporizadores ni estado de ventana). Lo que
no se mueve se dibuja una vez en un lienzo guardado y cada planeta o asteroide es
una imagen ya hecha que se desplaza: por cuadro solo se pintan las estrellas que
titilan y esas pocas imágenes. Todo sale del tamaño y del tiempo, así que el mismo
panel enseña siempre el mismo cielo.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Any

import cairo

RGB = tuple[float, float, float]
Theme = Any

# Fracción del color de fondo del tema que queda en el vacío.
_VOID = 0.4
_DUST_DENSITY = 1 / 420      # polvo quieto, estrellas por px²
_TWINKLE_DENSITY = 1 / 2100  # estrellas que titilan
_CLOUD_STEP = 8
_METEOR_PERIOD = 34.0
_METEOR_SECONDS = 0.9

_WHITE: RGB = (0.93, 0.95, 1.0)
_STAR_TINTS: tuple[RGB, ...] = (
    _WHITE, _WHITE, (0.70, 0.81, 1.0), (0.80, 0.88, 1.0), (1.0, 0.87, 0.70), (1.0, 0.76, 0.66),
)
_ROCK: RGB = (0.46, 0.43, 0.44)
_KINDS = ("anillado", "gaseoso", "rocoso", "helado")


@dataclass(frozen=True)
class Star:
    x: float
    y: float
    radius: float
    base: float
    amplitude: float
    speed: float
    phase: float
    tint: RGB
    spikes: bool


@dataclass(frozen=True)
class Body:
    """Planeta o asteroide: cruza la escena en horizontal y vuelve a entrar por el otro lado."""
    kind: str
    x: float
    y: float
    radius: float
    drift: float  # px/s
    bob: float
    phase: float
    spin: float  # rad/s
    tilt: float
    seed: int

    @property
    def reach(self) -> float:
        return self.radius * (2.5 if self.kind == "anillado" else 1.5) + 2

    def place(self, t: float, width: float) -> tuple[float, float]:
        span = width + 2 * self.reach
        x = (self.x + self.reach + self.drift * t) % span - self.reach
        return x, self.y + self.bob * math.sin(t * 0.11 + self.phase)


def _rgb(color: str) -> RGB:
    return tuple(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))  # type: ignore[return-value]


def _mix(a: RGB, b: RGB, amount: float) -> RGB:
    return tuple(x + (y - x) * amount for x, y in zip(a, b))  # type: ignore[return-value]


def _scale(color: RGB, factor: float) -> RGB:
    return tuple(min(1.0, part * factor) for part in color)  # type: ignore[return-value]


def _palette(theme: Theme | None) -> tuple[RGB, RGB, RGB]:
    """Vacío, color frío y color cálido de la escena."""
    if theme is None:
        return (0.008, 0.012, 0.024), (0.49, 0.55, 1.0), (0.85, 0.27, 0.94)
    primary = _rgb(theme.colors.primary)
    return (_scale(_rgb(theme.colors.background), _VOID), primary,
            _rgb(getattr(theme.colors, "accent", theme.colors.primary)))


class SpaceScene:
    def __init__(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self._rng_seed = 0x5A1FE1D ^ (width * 73856093) ^ (height * 19349663)
        rng = random.Random(self._rng_seed)
        area = width * height
        self.dust = tuple(
            (rng.uniform(0, width), rng.uniform(0, height), rng.uniform(0.55, 1.35),
             rng.uniform(0.12, 0.5), rng.choice(_STAR_TINTS))
            for _ in range(max(24, min(900, int(area * _DUST_DENSITY)))))
        self.stars = tuple(self._star(rng) for _ in range(max(6, min(90, int(area * _TWINKLE_DENSITY)))))
        self.planets = self._planets(rng)
        self.asteroids = self._asteroids(rng)
        self._backdrop: cairo.ImageSurface | None = None
        self._sprites: dict[Body, cairo.ImageSurface] = {}
        self._cache_key: tuple | None = None

    # --- Contenido ---------------------------------------------------------
    def _star(self, rng: random.Random) -> Star:
        big = rng.random() < 0.16
        return Star(
            x=rng.uniform(2, max(3, self.width - 2)), y=rng.uniform(1.5, max(2.5, self.height - 1.5)),
            radius=rng.uniform(1.0, 1.4) if big else rng.uniform(0.55, 0.95),
            base=rng.uniform(0.5, 0.7) if big else rng.uniform(0.25, 0.5),
            amplitude=rng.uniform(0.2, 0.35), speed=rng.uniform(0.6, 2.0), phase=rng.uniform(0, math.tau),
            tint=rng.choice(_STAR_TINTS), spikes=big)

    def _planets(self, rng: random.Random) -> tuple[Body, ...]:
        width, height = self.width, self.height
        if width < 200 or height < 30:
            return ()
        strip = height < 100
        count = max(1, min(4, round(width / 420))) if strip else 2
        kinds = list(_KINDS)
        rng.shuffle(kinds)
        if strip:  # la barra se ve siempre: que no falte el de los anillos
            kinds.sort(key=lambda kind: kind != "anillado")
        bodies = []
        for index in range(count):
            kind = kinds[index % len(kinds)]
            if strip:
                radius = height * rng.uniform(0.12, 0.19)
                if kind == "anillado":
                    radius = height * 0.14
                y = rng.uniform(0.25, 0.7) * height
            else:
                # Uno grande y uno lejano; nunca en la misma mitad.
                radius = min(width, height) * (rng.uniform(0.065, 0.085) if index == 0 else rng.uniform(0.022, 0.034))
                y = height * (rng.uniform(0.08, 0.42) if index == 0 else rng.uniform(0.58, 0.92))
            bodies.append(Body(
                kind=kind, x=(index + rng.uniform(0.2, 0.8)) * width / count, y=y, radius=radius,
                drift=rng.uniform(1.6, 3.2) if strip else rng.uniform(0.6, 1.4),
                bob=min(4.0, height * 0.05), phase=rng.uniform(0, math.tau), spin=0.0,
                tilt=rng.uniform(-0.5, -0.2), seed=rng.randrange(1 << 30)))
        return tuple(bodies)

    def _asteroids(self, rng: random.Random) -> tuple[Body, ...]:
        width, height = self.width, self.height
        if width < 120 or height < 30:
            return ()
        count = max(1, min(6, round(width * max(1.0, height / 200) / 260)))
        return tuple(Body(
            kind="asteroide", x=rng.uniform(0, width), y=rng.uniform(0.08, 0.92) * height,
            radius=rng.uniform(1.6, 3.6), drift=-rng.uniform(4.0, 11.0), bob=rng.uniform(1.0, 5.0),
            phase=rng.uniform(0, math.tau), spin=rng.choice((-1, 1)) * rng.uniform(0.15, 0.6),
            tilt=0.0, seed=rng.randrange(1 << 30)) for _ in range(count))

    def _meteor(self, t: float) -> tuple[float, float, float, float] | None:
        """Estrella fugaz: x, y, ángulo y avance (0-1) si hay una en este instante."""
        turn, elapsed = divmod(t, _METEOR_PERIOD)
        rng = random.Random(self._rng_seed + int(turn))
        start = rng.uniform(4.0, _METEOR_PERIOD - 2)
        progress = (elapsed - start) / _METEOR_SECONDS
        if self.width < 200 or not 0 <= progress <= 1:
            return None
        angle = rng.uniform(0.08, 0.16) if self.height < 100 else rng.uniform(0.35, 0.7)
        travel = min(260.0, self.width * 0.45) * progress
        return (rng.uniform(0.05, 0.7) * self.width + travel * math.cos(angle),
                rng.uniform(0.05, 0.4) * self.height + travel * math.sin(angle), angle, progress)

    def lively(self, elapsed_ms: int) -> bool:
        """Hay algo rápido en escena: necesita todos los cuadros para verse fluido."""
        return self._meteor(elapsed_ms / 1000) is not None

    # --- Dibujo ------------------------------------------------------------
    def release(self) -> None:
        """Suelta los lienzos guardados (ventana oculta); se rehacen al volver a pintar."""
        self._backdrop, self._cache_key = None, None
        self._sprites = {}

    def paint(self, cr: cairo.Context, theme: Theme | None, elapsed_ms: int) -> None:
        scale = abs(cr.user_to_device_distance(1, 0)[0]) * cr.get_target().get_device_scale()[0]
        palette = _palette(theme)
        key = (scale, palette)
        if key != self._cache_key:
            self.release()
            self._cache_key = key
            self._backdrop = self._draw_backdrop(scale, *palette)
            self._sprites = {body: _draw_body(body, scale, palette) for body in self.planets + self.asteroids}
        cr.set_source_surface(self._backdrop, 0, 0)
        cr.paint()

        animate = theme is None or theme.animation.enabled
        t = elapsed_ms / 1000.0 if animate else 0.0
        for star in self.stars:
            glow = star.base + (star.amplitude * (0.5 + 0.5 * math.sin(t * star.speed + star.phase)) if animate else 0.1)
            cr.set_source_rgba(*star.tint, min(1.0, glow))
            cr.arc(star.x, star.y, star.radius, 0, math.tau)
            cr.fill()
            if star.spikes:
                reach = star.radius * (2.2 + 2.2 * glow)
                cr.set_source_rgba(*star.tint, glow * 0.38)
                cr.rectangle(star.x - reach, star.y - 0.3, reach * 2, 0.6)
                cr.rectangle(star.x - 0.3, star.y - reach, 0.6, reach * 2)
                cr.fill()
        for body in self.planets + self.asteroids:
            x, y = body.place(t, self.width)
            cr.save()
            cr.translate(x, y)
            if body.spin:
                cr.rotate(body.phase + t * body.spin)
            cr.set_source_surface(self._sprites[body], -body.reach, -body.reach)
            cr.paint()
            cr.restore()
        meteor = self._meteor(t) if animate else None
        if meteor:
            _draw_meteor(cr, *meteor)

    def _draw_backdrop(self, scale: float, void: RGB, cool: RGB, warm: RGB) -> cairo.ImageSurface:
        width, height = self.width, self.height
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, math.ceil(width * scale), math.ceil(height * scale))
        surface.set_device_scale(scale, scale)
        cr = cairo.Context(surface)
        self._draw_clouds(cr, void, cool, warm)
        # Puntos de menos de 1,5 px: un cuadrado se ve igual que un círculo y cuesta la mitad.
        for x, y, side, alpha, tint in self.dust:
            cr.set_source_rgba(*tint, alpha)
            cr.rectangle(x, y, side, side)
            cr.fill()
        surface.flush()
        return surface

    def _draw_clouds(self, target: cairo.Context, void: RGB, cool: RGB, warm: RGB) -> None:
        """Nebulosas: manchas anchas y muy tenues, para que el negro tenga fondo.

        Tan difusas que se dibujan en pequeño y se amplían: con el lienzo entero
        eran lo más caro de abrir un panel.
        """
        width, height = self.width, self.height
        small = cairo.ImageSurface(cairo.FORMAT_RGB24, width // _CLOUD_STEP + 2, height // _CLOUD_STEP + 2)
        cr = cairo.Context(small)
        cr.set_source_rgb(*void)
        cr.paint()
        cr.scale(1 / _CLOUD_STEP, 1 / _CLOUD_STEP)
        rng = random.Random(self._rng_seed ^ 0x2EB01A)
        clouds = max(2, min(5, round(width / 300)))
        for index in range(clouds):
            color = cool if index % 2 == 0 else warm
            reach = rng.uniform(0.7, 1.2) * max(90.0, min(height, 380.0))
            cr.save()
            cr.translate((index + rng.uniform(0.15, 0.85)) * width / clouds, rng.uniform(0.1, 0.95) * height)
            cr.scale(rng.uniform(1.5, 2.3), 1)
            cloud = cairo.RadialGradient(0, 0, 0, 0, 0, reach)
            strength = rng.uniform(0.07, 0.12)
            cloud.add_color_stop_rgba(0, *color, strength)
            cloud.add_color_stop_rgba(0.45, *color, strength * 0.42)
            cloud.add_color_stop_rgba(1, *color, 0)
            cr.set_source(cloud)
            cr.paint()
            cr.restore()
        small.flush()
        target.save()
        target.scale(_CLOUD_STEP, _CLOUD_STEP)
        target.set_source_surface(small, 0, 0)
        target.get_source().set_filter(cairo.FILTER_BILINEAR)
        target.get_source().set_extend(cairo.EXTEND_PAD)
        target.paint()
        target.restore()


def _draw_body(body: Body, scale: float, palette: tuple[RGB, RGB, RGB]) -> cairo.ImageSurface:
    side = math.ceil(2 * body.reach * scale)
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, side, side)
    surface.set_device_scale(scale, scale)
    cr = cairo.Context(surface)
    cr.translate(body.reach, body.reach)
    rng = random.Random(body.seed)
    if body.kind == "asteroide":
        _draw_asteroid(cr, body.radius, rng)
    else:
        _draw_planet(cr, body, rng, *palette)
    surface.flush()
    return surface


def _draw_asteroid(cr: cairo.Context, radius: float, rng: random.Random) -> None:
    corners = 9
    points = [(math.cos(i * math.tau / corners) * radius * rng.uniform(0.7, 1.15),
               math.sin(i * math.tau / corners) * radius * rng.uniform(0.6, 1.0)) for i in range(corners)]
    cr.move_to(*points[0])
    for point in points[1:]:
        cr.line_to(*point)
    cr.close_path()
    light = cairo.LinearGradient(-radius, -radius, radius, radius)
    light.add_color_stop_rgb(0, *_scale(_ROCK, 1.35))
    light.add_color_stop_rgb(1, *_scale(_ROCK, 0.3))
    cr.set_source(light)
    cr.fill_preserve()
    cr.clip()
    cr.set_source_rgba(0, 0, 0, 0.35)
    for _ in range(2):
        cr.arc(rng.uniform(-0.5, 0.5) * radius, rng.uniform(-0.5, 0.5) * radius, radius * 0.22, 0, math.tau)
        cr.fill()


def _draw_planet(cr: cairo.Context, body: Body, rng: random.Random, void: RGB, cool: RGB, warm: RGB) -> None:
    r = body.radius
    base = {"anillado": _mix((0.86, 0.68, 0.48), warm, 0.18), "gaseoso": _mix((0.45, 0.50, 0.82), cool, 0.45),
            "rocoso": _mix((0.74, 0.40, 0.29), warm, 0.10), "helado": _mix((0.52, 0.80, 0.86), cool, 0.20)}[body.kind]
    ring = _mix(base, _WHITE, 0.35)

    # Atmósfera: un halo mínimo alrededor del disco.
    halo = cairo.RadialGradient(-r * 0.12, -r * 0.12, r * 0.8, -r * 0.12, -r * 0.12, r * 1.26)
    halo.add_color_stop_rgba(0, *base, 0.2)
    halo.add_color_stop_rgba(0.5, *base, 0.07)
    halo.add_color_stop_rgba(1, *base, 0)
    cr.set_source(halo)
    cr.arc(0, 0, r * 1.4, 0, math.tau)
    cr.fill()

    cr.rotate(body.tilt)
    if body.kind == "anillado":
        _draw_ring(cr, r, ring, math.pi, math.tau)  # mitad de atrás

    # En un grupo y recortado una sola vez: recortar cada capa deja un borde claro.
    cr.push_group()
    cr.set_source_rgb(*base)
    cr.paint()
    if body.kind in {"anillado", "gaseoso"}:
        y = -r
        while y < r:
            band = r * rng.uniform(0.14, 0.34)
            tone = _scale(base, rng.uniform(0.62, 1.22))
            cr.set_source_rgba(*tone, 0.75)
            cr.rectangle(-r, y, 2 * r, band)
            cr.fill()
            y += band
        if body.kind == "gaseoso":
            cr.save()
            cr.translate(-r * 0.2, r * 0.3)
            cr.scale(1, 0.55)
            cr.set_source_rgba(*_mix(warm, _WHITE, 0.35), 0.6)
            cr.arc(0, 0, r * 0.26, 0, math.tau)
            cr.fill()
            cr.restore()
    elif body.kind == "rocoso":
        for _ in range(7):
            x, y, size = rng.uniform(-0.8, 0.6) * r, rng.uniform(-0.8, 0.8) * r, rng.uniform(0.1, 0.25) * r
            cr.set_source_rgba(*_scale(base, 0.55), 0.8)
            cr.arc(x, y, size, 0, math.tau)
            cr.fill()
            cr.set_source_rgba(*_scale(base, 1.3), 0.5)
            cr.set_line_width(max(0.4, size * 0.22))
            cr.arc(x, y, size, 0.3, 2.2)
            cr.stroke()
    else:
        cr.set_source_rgba(*_WHITE, 0.55)
        for side in (-1, 1):
            cr.save()
            cr.translate(0, side * r)
            cr.scale(1, 0.4)
            cr.arc(0, 0, r * 0.75, 0, math.tau)
            cr.restore()
            cr.fill()
    # Luz desde arriba a la izquierda; el lado de noche se pierde en el vacío.
    cr.rotate(-body.tilt)  # hasta pop_group, que devuelve la inclinación
    night = cairo.RadialGradient(-r * 0.55, -r * 0.55, r * 0.25, -r * 0.3, -r * 0.3, r * 1.45)
    night.add_color_stop_rgba(0, *void, 0.08)
    night.add_color_stop_rgba(0.42, *void, 0.42)
    night.add_color_stop_rgba(0.8, *void, 0.94)
    night.add_color_stop_rgba(1, *void, 0.98)
    cr.set_source(night)
    cr.paint()
    cr.pop_group_to_source()
    cr.arc(0, 0, r, 0, math.tau)
    cr.fill()

    if body.kind == "anillado":
        _draw_ring(cr, r, ring, 0, math.pi)  # mitad de delante


def _draw_ring(cr: cairo.Context, r: float, color: RGB, start: float, end: float) -> None:
    for reach, width, alpha in ((1.55, 0.2, 0.6), (1.88, 0.26, 0.8), (2.2, 0.1, 0.4)):
        cr.save()
        cr.scale(1, 0.27)
        cr.arc(0, 0, r * reach, start, end)
        cr.set_line_width(r * width)
        cr.set_source_rgba(*color, alpha * 0.8)
        cr.stroke()
        cr.restore()


def _draw_meteor(cr: cairo.Context, x: float, y: float, angle: float, progress: float) -> None:
    fade = math.sin(progress * math.pi)
    tail_x, tail_y = x - 46 * math.cos(angle), y - 46 * math.sin(angle)
    trail = cairo.LinearGradient(x, y, tail_x, tail_y)
    trail.add_color_stop_rgba(0, *_WHITE, 0.9 * fade)
    trail.add_color_stop_rgba(0.3, 0.7, 0.8, 1.0, 0.35 * fade)
    trail.add_color_stop_rgba(1, 0.7, 0.8, 1.0, 0)
    cr.set_source(trail)
    cr.set_line_width(1.3)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x, y)
    cr.line_to(tail_x, tail_y)
    cr.stroke()
