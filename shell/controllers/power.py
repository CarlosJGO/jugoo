"""Runs the power actions; the menu that asks for them lives in Qt."""

from __future__ import annotations

import threading
from typing import Callable

import gi

gi.require_version("GLib", "2.0")

from gi.repository import GLib

from ..runtime_relaunch import relaunch_shell
from ..servicios.energia.menu import ACTION_RELAUNCH_SHELL
from ..servicios.energia.power import (
    ACTION_LOCK,
    ACTION_LOGOUT,
    ACTION_REBOOT,
    ACTION_SHUTDOWN,
    ACTION_SUSPEND,
    PowerService,
)


class PowerController:
    def __init__(self, power_service: PowerService, shell_window: object) -> None:
        self._power_service = power_service
        self._shell_window = shell_window

    def execute(self, action: str) -> None:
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
        self._run_handler(action, handler)

    def _suspend(self, handler: Callable[[], None]) -> bool:
        # Suspend waits for hyprlock; keep the main loop responsive.
        threading.Thread(
            target=self._run_handler,
            args=(ACTION_SUSPEND, handler),
            daemon=True,
            name="jugoo-suspend",
        ).start()
        return False

    def _run_handler(self, action: str, handler: Callable[[], None]) -> None:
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
