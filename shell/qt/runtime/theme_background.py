"""Qt presentation of Jugoo's original shared Space/Matrix Cairo scenery."""
from __future__ import annotations

import json
import math
from types import SimpleNamespace
import weakref

import cairo
from PyQt6 import sip
from PyQt6.QtCore import QObject, QTimer, QPointF, pyqtProperty, pyqtSignal
from PyQt6.QtGui import QImage
from PyQt6.QtQuick import QQuickPaintedItem
from PyQt6.QtQml import qmlRegisterType

from ...ui.background_paint import (
    _path_rounded_rect, _paint_flat_background, _rim_rgb, _theme_background_name,
)
from ...ui import escenas

_TICK_MS = 48
# The scenery drifts slowly: half the frames look the same, at half the cost.
_CALM_TICKS = 2


class _SceneClock(QObject):
    """One timer for all visible themed surfaces; no idle window repaint loop."""
    def __init__(self):
        super().__init__()
        self.items = weakref.WeakSet()
        self.elapsed = 0
        self.timer = QTimer(self)
        self.timer.setInterval(_TICK_MS)
        self.timer.timeout.connect(self.tick)

    def sync(self):
        # Window detach signals can arrive after Qt has deleted the clock's
        # child timer during application/interpreter teardown.
        if sip.isdeleted(self.timer):
            return
        moving = False
        for item in tuple(self.items):
            if item.needs_tick():
                moving = True
                # Up to date before its first frame, so planets do not jump.
                item._elapsed = self.elapsed
            else:
                item.release_if_hidden()
        if moving:
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()

    def tick(self):
        self.elapsed += _TICK_MS
        calm = self.elapsed // _TICK_MS % _CALM_TICKS
        moving = False
        for item in tuple(self.items):
            if not item.needs_tick():
                continue
            moving = True
            if calm and not item.lively(self.elapsed):
                continue
            item._elapsed = self.elapsed
            item.update()
        if not moving:
            self.sync()


_clock = None
_registered = False


class ThemeBackground(QQuickPaintedItem):
    themeJsonChanged = pyqtSignal()
    radiusChanged = pyqtSignal()
    drawRimChanged = pyqtSignal()
    sceneHeightChanged = pyqtSignal()
    stillChanged = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        global _clock
        if _clock is None:
            _clock = _SceneClock()
        _clock.items.add(self)
        self._json = "{}"
        self._theme = None
        self._starfield = True
        self._scene_height = 0.0
        self._radius = 0.0
        self._rim = False
        self._still = False
        self._elapsed = 0
        self._key = None
        self._scene = None
        self._window = None
        self.setAntialiasing(True)
        self.widthChanged.connect(self.update)
        self.heightChanged.connect(self.update)
        self.visibleChanged.connect(_clock.sync)
        self.windowChanged.connect(self._on_window)

    def _on_window(self, window):
        if self._window is not None:
            try:
                self._window.visibleChanged.disconnect(_clock.sync)
            except (RuntimeError, TypeError):
                pass
        self._window = window
        if window is not None:
            window.visibleChanged.connect(_clock.sync)
        _clock.sync()

    def needs_tick(self):
        try:
            window = self.window()
            return bool(not self._still and self._starfield and self._theme and self._theme.animation.enabled
                        and self.isVisible() and window and window.isVisible())
        except RuntimeError:  # QML may delete a surface between animation ticks.
            return False

    def lively(self, elapsed):
        """Something fast is crossing the scene and needs every frame."""
        return self._scene is not None and self._scene.lively(elapsed)

    def release_if_hidden(self):
        """A closed panel keeps no canvas in memory; it is redrawn on opening."""
        try:
            window = self.window()
            if self._scene is not None and not (window and window.isVisible()):
                self._scene.release()
        except RuntimeError:
            pass

    @pyqtProperty(str, notify=themeJsonChanged)
    def themeJson(self):
        return self._json

    @themeJson.setter
    def themeJson(self, value):
        if value == self._json:
            return
        try:
            data = json.loads(value)
            colors = data.get("colors", {})
            # Theme.qml supplies the complete validated palette, including fallbacks.
            if not all(isinstance(colors.get(key), str) and len(colors[key]) == 7
                       for key in ("background", "primary", "border_active")):
                return
            theme = SimpleNamespace(colors=SimpleNamespace(**colors),
                    effects=SimpleNamespace(**data.get("effects", {})),
                    animation=SimpleNamespace(**data.get("animation", {})))
            theme.animation.enabled = bool(data.get("animation", {}).get("enabled", True))
            self._starfield = bool(data.get("starfield", True))
        except (ValueError, TypeError):
            return
        self._json, self._theme = value, theme
        self.themeJsonChanged.emit()
        self.update()
        _clock.sync()

    @pyqtProperty(float, notify=sceneHeightChanged)
    def sceneHeight(self):
        return self._scene_height

    @sceneHeight.setter
    def sceneHeight(self, value):
        value = max(0.0, value)
        if value != self._scene_height:
            self._scene_height = value
            self.sceneHeightChanged.emit()
            self.update()

    @pyqtProperty(float, notify=radiusChanged)
    def radius(self):
        return self._radius

    @radius.setter
    def radius(self, value):
        value = max(0, value)
        if value != self._radius:
            self._radius = value
            self.radiusChanged.emit()
            self.update()

    @pyqtProperty(bool, notify=drawRimChanged)
    def drawRim(self):
        return self._rim

    @drawRim.setter
    def drawRim(self, value):
        if value != self._rim:
            self._rim = value
            self.drawRimChanged.emit()
            self.update()

    @pyqtProperty(bool, notify=stillChanged)
    def still(self):
        """The scene is painted once: for windows that stay open for hours."""
        return self._still

    @still.setter
    def still(self, value):
        if value != self._still:
            self._still = value
            self.stillChanged.emit()
            _clock.sync()

    def paint(self, painter):
        width, height = self.width(), self.height()
        if width < 1 or height < 1 or self._theme is None:
            return
        scene_height = self._scene_height or height
        key = (_theme_background_name(self._theme), max(1, math.ceil(width)), max(1, math.ceil(scene_height)))
        if key != self._key:
            self._key = key
            self._scene = escenas.crear(*key)
        dpr = self.window().devicePixelRatio() if self.window() else 1.0
        pw, ph = math.ceil(width * dpr), math.ceil(height * dpr)
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, pw, ph)
        context = cairo.Context(surface)
        context.scale(dpr, dpr)
        _path_rounded_rect(context, 0, 0, width, height, (self._radius,) * 4)
        context.clip()
        if not self._starfield:
            _paint_flat_background(context, width, scene_height, self._theme)
        else:
            self._scene.paint(context, self._theme, self._elapsed)
        if self._rim:
            context.set_source_rgba(*_rim_rgb(self._theme), 0.9)
            context.set_line_width(2)
            context.move_to(0, height - 1)
            context.line_to(width - 1, height - 1)
            context.line_to(width - 1, 0)
            context.stroke()
        surface.flush()
        image = QImage(surface.get_data(), pw, ph, surface.get_stride(), QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(dpr)
        painter.save()
        painter.setOpacity(float(getattr(self._theme.effects, "opacity", 1.0)))
        painter.drawImage(QPointF(0, 0), image)
        painter.restore()


def register_theme_background():
    global _registered
    if not _registered:
        qmlRegisterType(ThemeBackground, "Jugoo.Theme", 1, 0, "NativeThemeBackground")
        _registered = True
