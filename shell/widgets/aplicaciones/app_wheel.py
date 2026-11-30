"""Quick-access application wheel: pinned apps on a ring around the pointer.

Opened with ``jugoo action app-wheel`` (Super+R). A click on an app launches
it (or focuses its window, same as the dock); Escape or a click outside the
ring dismisses it.
"""

from __future__ import annotations

import json
import subprocess
from typing import Callable, Sequence

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")

from gi.repository import Gdk, Gtk, GtkLayerShell, Pango

from ...identity import TITLE_APP_WHEEL
from ...icons import add_user_icon_search_paths
from ...models import DesktopApplication
from ...window_identity import (
    MonitorRect,
    configure_interactive_popup,
    configure_toplevel,
    monitor_containing_point,
    register_shell_popup,
)
from .app_wheel_layout import (
    APP_WHEEL_ITEM_SIZE,
    APP_WHEEL_MAX_ITEMS,
    clamp_wheel_center,
    item_top_left,
    wheel_slot_centers,
)

WHEEL_WINDOW_NAME = "shell-app-wheel"
_HUB_SIZE = 112
_ICON_SIZE = 36
_DEFAULT_HUB_NAME = "Accesos"
_DEFAULT_HUB_CAPTION = "Elige una app"
_EMPTY_HUB_NAME = "Sin apps fijadas"
_EMPTY_HUB_CAPTION = "Fíjalas en el dock desde el lanzador"


def query_cursor_position() -> tuple[int, int] | None:
    """Global pointer position from Hyprland, or ``None`` when unavailable."""
    try:
        result = subprocess.run(
            ["hyprctl", "-j", "cursorpos"],
            check=False,
            capture_output=True,
            text=True,
            timeout=1.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    try:
        payload = json.loads(result.stdout)
        return int(payload["x"]), int(payload["y"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        return None


def _gdk_monitor_for_rect(rect: MonitorRect) -> Gdk.Monitor | None:
    display = Gdk.Display.get_default()
    if display is None:
        return None
    for index in range(display.get_n_monitors()):
        monitor = display.get_monitor(index)
        geometry = monitor.get_geometry()
        if (geometry.x, geometry.y, geometry.width, geometry.height) == (
            rect.x,
            rect.y,
            rect.width,
            rect.height,
        ):
            return monitor
    return None


def _fallback_monitor_rect() -> MonitorRect | None:
    display = Gdk.Display.get_default()
    if display is None or display.get_n_monitors() <= 0:
        return None
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    geometry = monitor.get_geometry()
    return MonitorRect(geometry.x, geometry.y, geometry.width, geometry.height)


class AppWheelWindow(Gtk.Window):
    """Full-screen transparent overlay that draws the ring at the pointer."""

    def __init__(
        self,
        shell_window: Gtk.Window,
        *,
        on_launch: Callable[[str], None],
    ) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self._on_launch = on_launch
        self._buttons: list[Gtk.Button] = []
        self._applications: tuple[DesktopApplication, ...] = ()

        self.set_name(WHEEL_WINDOW_NAME)
        register_shell_popup(self, shell_window)
        configure_toplevel(self, title=TITLE_APP_WHEEL)
        configure_interactive_popup(self)
        self._configure_layer_shell()
        self.add_events(Gdk.EventMask.KEY_PRESS_MASK)
        self.connect("key-press-event", self._on_key_press)

        backdrop = Gtk.EventBox()
        backdrop.get_style_context().add_class("app-wheel-backdrop")
        backdrop.connect("button-press-event", self._on_backdrop_press)
        self.add(backdrop)

        self._stage = Gtk.Fixed()
        self._stage.get_style_context().add_class("app-wheel-stage")
        backdrop.add(self._stage)

        self._hub_name = Gtk.Label()
        self._hub_name.get_style_context().add_class("app-wheel-hub-name")
        self._hub_name.set_ellipsize(Pango.EllipsizeMode.END)
        self._hub_name.set_max_width_chars(11)
        self._hub_name.set_justify(Gtk.Justification.CENTER)

        self._hub_caption = Gtk.Label()
        self._hub_caption.get_style_context().add_class("app-wheel-hub-caption")
        self._hub_caption.set_line_wrap(True)
        self._hub_caption.set_max_width_chars(14)
        self._hub_caption.set_justify(Gtk.Justification.CENTER)

        hub_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        hub_box.set_valign(Gtk.Align.CENTER)
        hub_box.set_halign(Gtk.Align.CENTER)
        hub_box.pack_start(self._hub_name, False, False, 0)
        hub_box.pack_start(self._hub_caption, False, False, 0)

        self._hub = Gtk.EventBox()
        self._hub.get_style_context().add_class("app-wheel-hub")
        self._hub.set_size_request(_HUB_SIZE, _HUB_SIZE)
        self._hub.add(hub_box)
        # Clicking the hub should not dismiss the wheel.
        self._hub.connect("button-press-event", lambda *_args: True)
        self._stage.put(self._hub, 0, 0)

    # ------------------------------------------------------------------ public

    def is_open(self) -> bool:
        return self.get_visible()

    def open_wheel(
        self,
        applications: Sequence[DesktopApplication],
        *,
        cursor: tuple[int, int] | None,
    ) -> None:
        """Show ``applications`` on a ring centered on ``cursor`` (global px)."""
        self._applications = tuple(applications[:APP_WHEEL_MAX_ITEMS])
        width, height, anchor_x, anchor_y = self._place_on_monitor(cursor)
        self._stage.set_size_request(width, height)
        self._rebuild_items(width, height, anchor_x, anchor_y)
        self._set_hub_default()
        self.show_all()
        self.present()

    def close_wheel(self) -> None:
        if self.get_visible():
            self.hide()

    # ----------------------------------------------------------------- layout

    def _configure_layer_shell(self) -> None:
        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_namespace(self, WHEEL_WINDOW_NAME)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_exclusive_zone(self, -1)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        for edge in (
            GtkLayerShell.Edge.TOP,
            GtkLayerShell.Edge.BOTTOM,
            GtkLayerShell.Edge.LEFT,
            GtkLayerShell.Edge.RIGHT,
        ):
            GtkLayerShell.set_anchor(self, edge, True)

    def _place_on_monitor(
        self,
        cursor: tuple[int, int] | None,
    ) -> tuple[int, int, float, float]:
        """Bind the overlay to the pointer's monitor; return size and ring anchor."""
        rect: MonitorRect | None = None
        if cursor is not None:
            rect = monitor_containing_point(*cursor)
        if rect is None:
            rect = _fallback_monitor_rect()
        if rect is None:
            # No display information at all: keep a sane default size.
            return 1920, 1080, 960.0, 540.0

        monitor = _gdk_monitor_for_rect(rect)
        if monitor is not None:
            GtkLayerShell.set_monitor(self, monitor)

        if cursor is not None:
            anchor_x = float(cursor[0] - rect.x)
            anchor_y = float(cursor[1] - rect.y)
        else:
            anchor_x = rect.width / 2.0
            anchor_y = rect.height / 2.0
        return rect.width, rect.height, anchor_x, anchor_y

    def _rebuild_items(self, width: int, height: int, anchor_x: float, anchor_y: float) -> None:
        for button in self._buttons:
            self._stage.remove(button)
            button.destroy()
        self._buttons = []

        count = len(self._applications)
        center_x, center_y = clamp_wheel_center(
            anchor_x,
            anchor_y,
            width=width,
            height=height,
            count=count,
        )
        for application, slot in zip(
            self._applications,
            wheel_slot_centers(count, center_x, center_y),
        ):
            button = self._make_item(application)
            left, top = item_top_left(slot)
            self._stage.put(button, left, top)
            self._buttons.append(button)

        hub_left = int(round(center_x - _HUB_SIZE / 2))
        hub_top = int(round(center_y - _HUB_SIZE / 2))
        self._stage.move(self._hub, hub_left, hub_top)
        self._stage.show_all()

    def _make_item(self, application: DesktopApplication) -> Gtk.Button:
        add_user_icon_search_paths(Gtk.IconTheme.get_default())
        icon_name = application.icon or "application-x-executable"
        icon = Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.DIALOG)
        icon.set_pixel_size(_ICON_SIZE)

        button = Gtk.Button()
        button.set_relief(Gtk.ReliefStyle.NONE)
        button.set_size_request(APP_WHEEL_ITEM_SIZE, APP_WHEEL_ITEM_SIZE)
        button.set_tooltip_text(application.name)
        button.get_style_context().add_class("app-wheel-item")
        button.add(icon)
        button.connect("clicked", lambda *_args: self._choose(application.id))
        button.connect("enter-notify-event", lambda *_args: self._show_hub_for(application))
        button.connect("leave-notify-event", lambda *_args: self._set_hub_default())
        return button

    # ------------------------------------------------------------------- hub

    def _show_hub_for(self, application: DesktopApplication) -> bool:
        self._hub_name.set_text(application.name)
        self._hub_caption.set_text(application.comment or "")
        return False

    def _set_hub_default(self) -> bool:
        if self._applications:
            self._hub_name.set_text(_DEFAULT_HUB_NAME)
            self._hub_caption.set_text(_DEFAULT_HUB_CAPTION)
        else:
            self._hub_name.set_text(_EMPTY_HUB_NAME)
            self._hub_caption.set_text(_EMPTY_HUB_CAPTION)
        return False

    # ---------------------------------------------------------------- actions

    def _choose(self, app_id: str) -> None:
        self.close_wheel()
        self._on_launch(app_id)

    def _on_backdrop_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        self.close_wheel()
        return True

    def _on_key_press(self, _widget: Gtk.Widget, event: Gdk.EventKey) -> bool:
        if Gdk.keyval_name(event.keyval) == "Escape":
            self.close_wheel()
            return True
        return False
