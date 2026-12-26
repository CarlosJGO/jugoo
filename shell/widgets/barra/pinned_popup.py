"""Popup with every pinned application; its logic is in controllers/pinned_apps.py."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gdk, Gtk

from ... import config as shell_config
from ...config import (
    PINNED_APP_SPACING,
    PINNED_APPS_VISIBLE_LIMIT,
    PINNED_OVERFLOW_OFFSET,
)
from ...models import DesktopApplication
from ...popup_handle import hide_popup, present_popup
from ...popup_spawn import publish_popup_spawn
from ...ui.starfield import install_starfield, resolve_event_bus
from ...window_identity import (
    TITLE_PINNED_OVERFLOW,
    BarAnchor,
    configure_passive_popup,
    configure_toplevel,
    position_popup_below_anchor,
    register_shell_popup,
    schedule_popup_position,
)


def detach_widget(widget: Gtk.Widget) -> None:
    """Unparent a dock button, including the FlowBoxChild wrapper if present."""
    parent = widget.get_parent()
    if parent is None:
        return
    parent.remove(widget)
    if isinstance(parent, Gtk.FlowBoxChild):
        flowbox = parent.get_parent()
        if flowbox is not None:
            flowbox.remove(parent)


class PinnedAppButton(Gtk.Button):
    """One pinned application; CSS classes reflect Hyprland running/focused state."""

    def __init__(
        self,
        application: DesktopApplication,
        *,
        on_activate: Callable[[str], None],
        on_context_menu: Callable[[str, Gdk.EventButton], None],
        icon_size: int,
    ) -> None:
        super().__init__()
        self.application_id = application.id
        self._on_context_menu = on_context_menu
        self._icon_size = icon_size
        self.get_style_context().add_class("pinned-app-button")
        self.set_relief(Gtk.ReliefStyle.NONE)
        self.set_tooltip_text(application.name)

        self._image = Gtk.Image.new_from_icon_name(application.icon, Gtk.IconSize.MENU)
        self._image.set_pixel_size(icon_size)
        self.add(self._image)

        self.connect("clicked", lambda *_args: on_activate(application.id))
        self.connect("button-press-event", self._on_button_press)
        self.show_all()

    def configure(self, application: DesktopApplication, icon_size: int) -> None:
        self.application_id = application.id
        self._icon_size = icon_size
        self.set_tooltip_text(application.name)
        self._image.set_from_icon_name(application.icon, Gtk.IconSize.MENU)
        self._image.set_pixel_size(icon_size)

    def set_icon_size(self, icon_size: int) -> None:
        if self._icon_size == icon_size:
            return
        self._icon_size = icon_size
        self._image.set_pixel_size(icon_size)

    def update_runtime(self, *, running: bool, focused: bool) -> None:
        context = self.get_style_context()
        if running:
            context.add_class("running")
        else:
            context.remove_class("running")
        if focused:
            context.add_class("focused")
        else:
            context.remove_class("focused")

    def _on_button_press(self, _button: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button != 3:
            return False
        self._on_context_menu(self.application_id, event)
        return True


class PinnedAppsOverflowPopup(Gtk.Window):
    """Mini extension below the dock strip for pinned apps beyond the visible limit."""

    def __init__(self, shell_window: object) -> None:
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self._anchor: BarAnchor | None = None
        self._fixed_top: int | None = None

        self.set_name("shell-pinned-overflow")
        register_shell_popup(self, shell_window)
        configure_toplevel(self, title=TITLE_PINNED_OVERFLOW)
        configure_passive_popup(self)

        self._root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self._root.get_style_context().add_class("pinned-apps-overflow-content")

        self._title = Gtk.Label(label="Aplicaciones fijadas", xalign=0)
        self._title.get_style_context().add_class("pinned-apps-overflow-title")
        self._root.pack_start(self._title, False, False, 0)

        self._scrolled = Gtk.ScrolledWindow()
        self._scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._apply_max_height()
        self._scrolled.set_propagate_natural_height(True)
        self._scrolled.set_propagate_natural_width(True)
        self._scrolled.get_style_context().add_class("pinned-apps-overflow-scroll")

        self._content = Gtk.FlowBox()
        self._content.get_style_context().add_class("pinned-apps-overflow-grid")
        self._content.set_selection_mode(Gtk.SelectionMode.NONE)
        self._content.set_min_children_per_line(1)
        self._content.set_max_children_per_line(PINNED_APPS_VISIBLE_LIMIT)
        self._content.set_column_spacing(PINNED_APP_SPACING)
        self._content.set_row_spacing(PINNED_APP_SPACING)
        self._content.set_homogeneous(True)
        self._scrolled.add(self._content)
        # Natural height only — do not expand into empty vertical space.
        self._root.pack_start(self._scrolled, False, False, 0)

        install_starfield(
            self,
            self._root,
            resolve_event_bus(shell_window),
        )

    def open_for(self, anchor: BarAnchor) -> None:
        self._anchor = anchor
        self._fixed_top = None
        self._apply_max_height()
        publish_popup_spawn(
            self,
            anchor,
            title=TITLE_PINNED_OVERFLOW,
            offset=PINNED_OVERFLOW_OFFSET,
        )
        present_popup(self)
        schedule_popup_position(self._position_after_show)

    def close_popup(self) -> None:
        self._anchor = None
        self._fixed_top = None
        hide_popup(self)

    def host_buttons(
        self,
        buttons: tuple[Gtk.Widget, ...],
        *,
        title: str = "Aplicaciones fijadas",
    ) -> None:
        self._title.set_text(title)
        self._apply_max_height()
        for child in list(self._content.get_children()):
            inner = child.get_child()
            if inner is not None:
                child.remove(inner)
            self._content.remove(child)
        for button in buttons:
            detach_widget(button)
            self._content.insert(button, -1)
            button.show()
        self._content.show_all()
        if self.get_visible():
            schedule_popup_position(self._position_after_show)

    def _apply_max_height(self) -> None:
        height = max(48, int(shell_config.PINNED_OVERFLOW_MAX_HEIGHT))
        self._scrolled.set_max_content_height(height)
        self._scrolled.set_min_content_height(0)

    def _position_after_show(self) -> bool:
        if self._anchor is None:
            return False
        top = position_popup_below_anchor(
            self,
            self._anchor,
            title=TITLE_PINNED_OVERFLOW,
            offset=PINNED_OVERFLOW_OFFSET,
            fixed_top=self._fixed_top,
        )
        if self._fixed_top is None and top is not None:
            self._fixed_top = top
        return False
