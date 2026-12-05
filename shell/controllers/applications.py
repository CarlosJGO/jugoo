"""Coordinates dock clicks, radial launcher, and Hyprland window focus.

The unified central menu (search + settings) is owned by ``QtCenterHost``.
"""

from __future__ import annotations

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")

from gi.repository import Gdk, Gtk

from ..eventbus import EventBus
from ..models import (
    next_window_to_focus,
    snapshot_windows,
    windows_for_application,
)
from ..servicios.aplicaciones.applications import (
    APP_ACTIVATE_REQUESTED,
    APP_NEW_INSTANCE_REQUESTED,
    ApplicationsService,
)
from ..servicios.escritorio.hyprland import WINDOW_FOCUS_REQUESTED, HyprlandService


class ApplicationsController:
    """Dock/radial share ApplicationsService; Hyprland owns window focus."""

    def __init__(
        self,
        event_bus: EventBus,
        applications: ApplicationsService,
        hyprland: HyprlandService,
        shell_window: Gtk.Window,
        settings_manager=None,
        system_stats=None,
    ) -> None:
        self._event_bus = event_bus
        self._applications = applications
        self._hyprland = hyprland
        self._shell_window = shell_window

        event_bus.subscribe(APP_ACTIVATE_REQUESTED, self._on_activate_requested)

    def close_launcher(self) -> None:
        """Close radial launcher (name kept for overlay closers)."""
        self.close_radial_launcher()

    def close_radial_launcher(self) -> None:
        host = getattr(self._shell_window, "qt_center", None)
        if host is not None:
            host.radial.close()

    @property
    def radial_launcher_visible(self) -> bool:
        host = getattr(self._shell_window, "qt_center", None)
        return host.radial.visible if host is not None else False

    def toggle_radial_launcher(
        self,
        monitor: Gdk.Monitor,
        *,
        origin: tuple[float, float] | None = None,
    ) -> None:
        host = getattr(self._shell_window, "qt_center", None)
        if host is None:
            return
        if host.radial.visible:
            host.radial.close()
            return
        host.hide(animate=False)
        host.start_if_needed()
        geometry = monitor.get_geometry()
        host.radial.show(dict(x=geometry.x, y=geometry.y,
                             width=geometry.width, height=geometry.height), origin=origin)

    def close(self) -> None:
        host = getattr(self._shell_window, "qt_center", None)
        if host is not None:
            host.radial.close(immediate=True)
        self._event_bus.unsubscribe(APP_ACTIVATE_REQUESTED, self._on_activate_requested)

    def close_control_center(self) -> None:
        # Historical alias used by overlay closers; central menu is Qt now.
        self.close_radial_launcher()

    def warm(self) -> bool:
        return False

    def _on_activate_requested(self, app_id: object) -> None:
        if isinstance(app_id, str):
            self._activate_application(app_id)

    def _new_instance(self, app_id: str) -> None:
        self._event_bus.emit(APP_NEW_INSTANCE_REQUESTED, app_id)

    def _activate_application(self, app_id: str) -> None:
        snapshot = self._applications.snapshot
        application = snapshot.app_by_id(app_id)
        if application is None:
            self._applications.launch(app_id)
            return
        matches = windows_for_application(application, snapshot_windows(self._hyprland.snapshot))
        target = next_window_to_focus(
            matches,
            self._hyprland.snapshot.active_window.address if self._hyprland.snapshot else "",
        )
        if target is not None and target.address:
            self._event_bus.emit(WINDOW_FOCUS_REQUESTED, target.address)
            return
        self._applications.launch(app_id)
