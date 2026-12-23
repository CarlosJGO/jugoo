"""Deep-space starfield painted behind shell surfaces (bar, popups, layers)."""

from __future__ import annotations


import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import GLib, Gtk

from .. import config as shell_config
from ..eventbus import EventBus
from .theme import THEME_CHANGED, Theme, active_theme
from .background_paint import (
    _MatrixGlyph, _generate_matrix,
    _normalize_radii, _path_rounded_rect, _theme_background_name,
    _paint_flat_background, _paint_matrix_background, _rim_rgb,
)
from .space_scene import SpaceScene

_TICK_MS = 48

CornerRadii = float | tuple[float, float, float, float]


class _BackgroundAnimationScheduler:
    """One shared GTK tick drives all starfield hosts instead of one timer per host."""

    _instance: "_BackgroundAnimationScheduler | None" = None

    def __init__(self) -> None:
        self._targets: set["StarfieldBackground"] = set()
        self._source_id = 0
        self._time_ms = 0

    @classmethod
    def instance(cls) -> "_BackgroundAnimationScheduler":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def attach(self, target: "StarfieldBackground") -> None:
        self._targets.add(target)
        if self._source_id == 0 and GLib is not None:
            self._source_id = GLib.timeout_add(_TICK_MS, self._tick)

    def detach(self, target: "StarfieldBackground") -> None:
        self._targets.discard(target)
        if not self._targets and self._source_id and GLib is not None:
            GLib.source_remove(self._source_id)
            self._source_id = 0

    def _tick(self) -> bool:
        self._time_ms += _TICK_MS
        for target in tuple(self._targets):
            if target.get_mapped():
                target._on_animated_frame(self._time_ms)
        if not self._targets and GLib is not None:
            GLib.source_remove(self._source_id)
            self._source_id = 0
        return True


def resolve_event_bus(widget: Gtk.Widget | None) -> EventBus | None:
    """Find the shell EventBus from a window or nested widget."""
    current: Gtk.Widget | None = widget
    while current is not None:
        bus = getattr(current, "event_bus", None)
        if isinstance(bus, EventBus):
            return bus
        bus = getattr(current, "_event_bus", None)
        if isinstance(bus, EventBus):
            return bus
        shell = getattr(current, "_shell_window", None)
        if shell is not None and shell is not current:
            nested = resolve_event_bus(shell)
            if nested is not None:
                return nested
        parent = current.get_parent()
        if parent is None and isinstance(current, Gtk.Window):
            break
        current = parent
    return None


def install_starfield(
    parent: Gtk.Container,
    child: Gtk.Widget,
    event_bus: EventBus | None = None,
    *,
    corner_radius: CornerRadii = 0.0,
    draw_rim: bool = False,
    glass: bool = True,
) -> "StarfieldBackground":
    """Wrap ``child`` in a starfield host and attach it to ``parent``."""
    host = StarfieldBackground(
        event_bus if event_bus is not None else resolve_event_bus(parent),
        corner_radius=corner_radius,
        draw_rim=draw_rim,
    )
    host.get_style_context().add_class("shell-starfield-host")
    if glass:
        child.get_style_context().add_class("shell-starfield-glass")
    host.add(child)
    if isinstance(parent, Gtk.Box):
        parent.pack_start(host, False, False, 0)
    else:
        parent.add(host)
    return host


class StarfieldBackground(Gtk.EventBox):
    """Cold void + twinkling stars; hosts layout/content as its child."""

    def __init__(
        self,
        event_bus: EventBus | None = None,
        *,
        corner_radius: CornerRadii = 0.0,
        draw_rim: bool = True,
    ) -> None:
        super().__init__()
        self._event_bus = event_bus
        self._corner_radii = _normalize_radii(corner_radius)
        self._draw_rim = draw_rim
        self._space: SpaceScene | None = None
        self._matrix: tuple[_MatrixGlyph, ...] = ()
        self._layout_key = (0, 0)
        self._elapsed_ms = 0
        self._animation_registered = False
        self.set_app_paintable(True)
        self.set_above_child(False)
        self.set_visible_window(True)
        self.get_style_context().add_class("shell-starfield")
        self.connect("draw", self._on_draw)
        self.connect("size-allocate", self._on_size_allocate)
        self.connect("map", self._on_map)
        self.connect("unmap", self._on_unmap)
        self.connect("destroy", self._on_destroy)
        if event_bus is not None:
            event_bus.subscribe(THEME_CHANGED, self._on_theme_changed)

    def _on_theme_changed(self, _theme: object) -> None:
        self.queue_draw()

    def _on_map(self, *_args) -> None:
        self._register_animation()

    def _on_unmap(self, *_args) -> None:
        self._unregister_animation()
        if self._space is not None:
            self._space.release()

    def _on_destroy(self, *_args) -> None:
        self._unregister_animation()
        if self._event_bus is not None:
            self._event_bus.unsubscribe(THEME_CHANGED, self._on_theme_changed)

    def _register_animation(self) -> None:
        if not shell_config.STARFIELD_ENABLED:
            self._unregister_animation()
            self.queue_draw()
            return
        theme = active_theme()
        if theme is not None and not theme.animation.enabled:
            self._unregister_animation()
            self.queue_draw()
            return
        if self._animation_registered:
            return
        scheduler = _BackgroundAnimationScheduler.instance()
        # Al día antes del primer cuadro: si no, los planetas saltarían de sitio.
        self._elapsed_ms = scheduler._time_ms
        scheduler.attach(self)
        self._animation_registered = True

    def _unregister_animation(self) -> None:
        if not self._animation_registered:
            return
        _BackgroundAnimationScheduler.instance().detach(self)
        self._animation_registered = False

    def _on_animated_frame(self, time_ms: int) -> None:
        if not shell_config.STARFIELD_ENABLED:
            self.queue_draw()
            return
        theme = active_theme()
        if theme is not None and not theme.animation.enabled:
            self.queue_draw()
            return
        self._elapsed_ms = time_ms
        self.queue_draw()

    def _on_size_allocate(self, _widget: Gtk.Widget, allocation) -> None:
        key = (max(0, int(allocation.width)), max(0, int(allocation.height)))
        if key == self._layout_key or key[0] < 8 or key[1] < 4:
            return
        self._layout_key = key
        self._space = SpaceScene(key[0], key[1])
        self._matrix = _generate_matrix(key[0], key[1])
        self._ensure_tick()

    def _ensure_tick(self) -> None:
        if not shell_config.STARFIELD_ENABLED:
            self._unregister_animation()
            return
        theme = active_theme()
        if theme is not None and not theme.animation.enabled:
            self._unregister_animation()
            return
        self._register_animation()

    def _on_draw(self, _widget: Gtk.Widget, cr: cairo.Context) -> bool:
        width = float(self.get_allocated_width())
        height = float(self.get_allocated_height())
        if width <= 0 or height <= 0:
            return False

        theme = active_theme()
        _path_rounded_rect(cr, 0.0, 0.0, width, height, self._corner_radii)
        cr.clip()

        if not shell_config.STARFIELD_ENABLED:
            _paint_flat_background(cr, width, height, theme)
        else:
            background_name = _theme_background_name(theme)
            if background_name == "matrix":
                _paint_matrix_background(cr, width, height, theme, self._matrix, self._elapsed_ms)
            elif self._space is not None:
                self._space.paint(cr, theme, self._elapsed_ms)
            else:
                _paint_flat_background(cr, width, height, theme)

        if self._draw_rim:
            rim_r, rim_g, rim_b = _rim_rgb(theme)
            cr.set_line_width(2.0)
            cr.set_source_rgba(rim_r, rim_g, rim_b, 0.9)
            cr.move_to(0.0, height - 1.0)
            cr.line_to(width - 1.0, height - 1.0)
            cr.line_to(width - 1.0, 0.0)
            cr.stroke()

        return False
