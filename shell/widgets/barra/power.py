"""Bar button and existing power execution paths; presentation lives in Qt."""

from __future__ import annotations

import threading
from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gdk, GLib, Gtk

from ...config import POWER_ICON_SIZE
from ...eventbus import EventBus
from ...runtime_relaunch import relaunch_shell
from ...servicios.energia.power import (
    ACTION_LOCK,
    ACTION_LOGOUT,
    ACTION_REBOOT,
    ACTION_SHUTDOWN,
    ACTION_SUSPEND,
    PowerService,
)
from ...ui import ShellModule
from ...servicios.energia.menu import ACTION_RELAUNCH_SHELL, POWER_CONTROL_CENTER_REQUESTED, POWER_MENU_ENTRIES


class PowerWidget(ShellModule):
    """Bar presenter retained for anchors and power dispatch during Qt migration."""

    def __init__(
        self,
        power_service: PowerService,
        shell_window: Gtk.Window,
        event_bus: EventBus,
    ) -> None:
        super().__init__("power-widget", spacing=0)

        self._power_service = power_service
        self._shell_window = shell_window
        self._event_bus = event_bus

        self._button = Gtk.Button(relief=Gtk.ReliefStyle.NONE)
        self._button.get_style_context().add_class("power-button")
        icon = Gtk.Image.new_from_icon_name(
            "system-shutdown-symbolic",
            Gtk.IconSize.MENU,
        )
        self._icon = icon
        icon.set_pixel_size(POWER_ICON_SIZE)
        self._button.add(icon)
        self._button.connect("button-press-event", self._on_button_press)
        self._button.connect("clicked", self._on_button_clicked)
        self.pack_start(self._button, False, False, 0)

    def get_anchor_button(self) -> Gtk.Widget:
        return self._button

    def _on_button_press(self, _widget: Gtk.Widget, event: Gdk.EventButton) -> bool:
        if event.button == 3:
            self._event_bus.emit(POWER_CONTROL_CENTER_REQUESTED, self._button)
            return True
        return False

    def _on_button_clicked(self, *_args) -> None:
        self._toggle_power_menu()

    def toggle_menu(self) -> None:
        """Public entry shared by the bar and the session Gio action."""
        self._toggle_power_menu()

    def _toggle_power_menu(self) -> None:
        self._shell_window.control_center_controller.toggle_power_panel()

    def _execute_action(self, action: str) -> None:
        if action == ACTION_RELAUNCH_SHELL:
            self.close_menu()
            GLib.idle_add(self._relaunch_shell)
            return
        handler = {
            ACTION_LOCK: self._power_service.lock,
            ACTION_SUSPEND: self._power_service.suspend,
            ACTION_LOGOUT: self._power_service.logout,
            ACTION_REBOOT: self._power_service.reboot,
            ACTION_SHUTDOWN: self._power_service.shutdown,
        }.get(action)
        if handler is None:
            return
        if action == ACTION_SUSPEND:
            # The lock screen would hide the cat: let it say goodbye first.
            GLib.timeout_add(max(1, self._shell_window.keyboard_cat.despedir()), self._suspend, handler)
            return
        self._run_power_handler(action, handler)

    def _suspend(self, handler: Callable[[], None]) -> bool:
        # Suspend waits for hyprlock; keep the GTK loop responsive.
        threading.Thread(
            target=self._run_power_handler,
            args=(ACTION_SUSPEND, handler),
            daemon=True,
            name="jugoo-suspend",
        ).start()
        return False

    def _run_power_handler(self, action: str, handler: Callable[[], None]) -> None:
        try:
            handler()
        except Exception as error:
            print(f"shell: power action {action} failed: {error}")

    def _relaunch_shell(self) -> bool:
        self._shell_window.stop_watcher_processes()
        try:
            relaunch_shell()
        except OSError as error:
            print(f"shell: relaunch failed: {error}")
        return False

    def close_menu(self) -> None:
        qt = getattr(self._shell_window, "qt_center", None)
        if qt is not None and qt.current_view == "power":
            qt.hide()
