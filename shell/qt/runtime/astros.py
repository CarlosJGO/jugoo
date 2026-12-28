"""Los dibujos de la vista de órbitas: ``image://astro/<cuál>?ink=<color>``.

``sun`` y ``glow`` (su corona), ``flash`` (un resplandor sin rayos), ``shade`` (la cara de noche de un planeta, con la
luz a la izquierda), ``stars`` (el cielo) y ``nebula`` (un remolino de gas). Se pintan una vez, al tamaño pedido:
luego solo se mueven y se estiran.
"""

from __future__ import annotations

import math
import random
from urllib.parse import parse_qs

from PyQt6.QtCore import QPointF, QSize, Qt
from PyQt6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPolygonF, QRadialGradient
from PyQt6.QtQuick import QQuickImageProvider


def _mix(one: QColor, other: QColor, part: float) -> QColor:
    return QColor.fromRgbF(*(a + (b - a) * part for a, b in zip(one.getRgbF()[:3], other.getRgbF()[:3])))


def _alpha(color: QColor, alpha: float) -> QColor:
    faded = QColor(color)
    faded.setAlphaF(alpha)
    return faded


def _sun(painter: QPainter, w: float, h: float, ink: QColor) -> None:
    middle, radius = QPointF(w / 2, h / 2), min(w, h) / 2 - 1
    disc = QPainterPath()
    disc.addEllipse(middle, radius, radius)
    light = QRadialGradient(middle, radius)
    light.setColorAt(0, _mix(ink, QColor("white"), 0.82))
    light.setColorAt(0.5, _mix(ink, QColor("white"), 0.5))
    light.setColorAt(0.86, ink)
    light.setColorAt(1, _mix(ink, QColor("black"), 0.3))
    painter.fillPath(disc, light)
    # Granulación: manchas suaves, más claras y más oscuras que la superficie.
    painter.setClipPath(disc)
    painter.setPen(Qt.PenStyle.NoPen)
    dice = random.Random(ink.name())
    for spot in range(34):
        angle, far = dice.uniform(0, math.tau), radius * math.sqrt(dice.uniform(0.12, 1))
        size = radius * dice.uniform(0.1, 0.3)
        where = QPointF(middle.x() + math.cos(angle) * far, middle.y() + math.sin(angle) * far)
        tone = QColor("white") if spot % 2 else _mix(ink, QColor("black"), 0.45)
        blur = QRadialGradient(where, size)
        blur.setColorAt(0, _alpha(tone, 0.26))
        blur.setColorAt(1, _alpha(tone, 0))
        painter.setBrush(blur)
        painter.drawEllipse(where, size, size)


def _flash(painter: QPainter, w: float, h: float, ink: QColor) -> None:
    middle, radius = QPointF(w / 2, h / 2), min(w, h) / 2
    halo = QRadialGradient(middle, radius)
    for place, alpha in ((0, 0.95), (0.3, 0.62), (0.42, 0.3), (0.62, 0.1), (1, 0)):
        halo.setColorAt(place, _alpha(_mix(ink, QColor("white"), 0.25 * (1 - place)), alpha))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(halo)
    painter.drawEllipse(middle, radius, radius)


def _glow(painter: QPainter, w: float, h: float, ink: QColor) -> None:
    _flash(painter, w, h, ink)
    middle, radius = QPointF(w / 2, h / 2), min(w, h) / 2
    dice = random.Random(7)
    rays = 22
    for ray in range(rays):
        angle = math.tau * (ray + dice.uniform(-0.3, 0.3)) / rays
        reach, wide = radius * dice.uniform(0.6, 0.98), dice.uniform(0.03, 0.075)
        tip = QPointF(middle.x() + math.cos(angle) * reach, middle.y() + math.sin(angle) * reach)
        fade = QRadialGradient(middle, reach)
        fade.setColorAt(0.25, _alpha(ink, 0.28))
        fade.setColorAt(1, _alpha(ink, 0))
        painter.setBrush(fade)
        base = radius * 0.34
        painter.drawPolygon(QPolygonF([
            QPointF(middle.x() + math.cos(angle - wide * 2) * base, middle.y() + math.sin(angle - wide * 2) * base), tip,
            QPointF(middle.x() + math.cos(angle + wide * 2) * base, middle.y() + math.sin(angle + wide * 2) * base)]))


def _shade(painter: QPainter, w: float, h: float, _ink: QColor) -> None:
    night = QLinearGradient(0, 0, w, 0)
    night.setColorAt(0, QColor(255, 255, 255, 46))
    night.setColorAt(0.34, QColor(255, 255, 255, 0))
    night.setColorAt(0.5, QColor(0, 0, 0, 0))
    night.setColorAt(1, QColor(0, 0, 0, 150))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(night)
    painter.drawEllipse(QPointF(w / 2, h / 2), w / 2 - 0.5, h / 2 - 0.5)


def _stars(painter: QPainter, w: float, h: float, ink: QColor) -> None:
    dice = random.Random(42)
    painter.setPen(Qt.PenStyle.NoPen)
    for _star in range(int(w * h / 4200)):
        size = dice.choice((0.5, 0.6, 0.6, 0.8, 0.8, 1.2, 1.7))
        painter.setBrush(_alpha(_mix(QColor("white"), ink, dice.choice((0, 0, 0.3, 0.6))), dice.uniform(0.25, 0.9)))
        painter.drawEllipse(QPointF(dice.uniform(0, w), dice.uniform(0, h)), size, size)


def _nebula(painter: QPainter, w: float, h: float, ink: QColor) -> None:
    """Brazos de bocanadas en espiral: al girar parece que el gas se retuerce."""
    middle, radius = QPointF(w / 2, h / 2), min(w, h) / 2
    dice = random.Random(11)
    painter.setPen(Qt.PenStyle.NoPen)

    def puff(where: QPointF, size: float, tone: QColor, alpha: float) -> None:
        size = min(size, radius - math.hypot(where.x() - middle.x(), where.y() - middle.y()))
        if size <= 0:
            return
        soft = QRadialGradient(where, size)
        soft.setColorAt(0, _alpha(tone, alpha))
        soft.setColorAt(0.5, _alpha(tone, alpha * 0.45))
        soft.setColorAt(1, _alpha(tone, 0))
        painter.setBrush(soft)
        painter.drawEllipse(where, size, size)

    core = QRadialGradient(middle, radius * 0.92)     # denso: tiene que tapar lo que hay detrás
    for place, alpha in ((0, 0.97), (0.5, 0.88), (0.75, 0.4), (1, 0)):
        core.setColorAt(place, _alpha(_mix(ink, QColor("black"), 0.3), alpha))
    painter.setBrush(core)
    painter.drawEllipse(middle, radius * 0.92, radius * 0.92)
    arms, steps = 3, 26
    for step in range(steps):
        part = step / steps
        for arm in range(arms):
            angle = math.tau * arm / arms + part * 4.4 + dice.uniform(-0.12, 0.12)
            far = radius * (0.08 + 0.72 * part)
            where = QPointF(middle.x() + math.cos(angle) * far, middle.y() + math.sin(angle) * far)
            tone = _mix(ink, QColor("white"), 0.62 * (1 - part) * dice.uniform(0.5, 1))
            puff(where, radius * (0.24 - 0.08 * part) * dice.uniform(0.8, 1.2), tone, 0.5 * (1 - part * 0.6))


_DRAW = {"sun": _sun, "glow": _glow, "flash": _flash, "shade": _shade, "stars": _stars, "nebula": _nebula}


class Astros(QQuickImageProvider):
    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, identifier: str | None, requested_size: QSize) -> tuple[QImage, QSize]:
        name, _, query = (identifier or "").partition("?")
        ink = QColor(parse_qs(query).get("ink", [""])[0])
        side = requested_size if requested_size.width() > 0 and requested_size.height() > 0 else QSize(128, 128)
        image = QImage(side, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        draw = _DRAW.get(name)
        if draw is not None:
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            draw(painter, side.width(), side.height(), ink if ink.isValid() else QColor("white"))
            painter.end()
        return image, image.size()
