"""Small "from device" chip for notifications forwarded by a phone."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Pango", "1.0")

from gi.repository import Gtk, Pango


def origin_device_badge(device_name: str) -> Gtk.Widget:
    badge = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
    badge.get_style_context().add_class("notification-origin-badge")
    badge.set_tooltip_text(f"Desde {device_name}")
    icon = Gtk.Image.new_from_icon_name("phone-symbolic", Gtk.IconSize.MENU)
    icon.set_pixel_size(11)
    badge.pack_start(icon, False, False, 0)
    label = Gtk.Label(label=device_name)
    label.set_ellipsize(Pango.EllipsizeMode.END)
    label.set_max_width_chars(14)
    badge.pack_start(label, False, False, 0)
    return badge
