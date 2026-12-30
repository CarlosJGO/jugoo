"""Right click on the radial block → the pinned applications (``QtPinnedPopup``)."""

from __future__ import annotations


class PinnedAppsController:
    def __init__(self, applications: object, shell_window: object) -> None:
        self._applications = applications
        self._shell_window = shell_window

    def toggle_popup(self) -> None:
        if self._applications.snapshot.pinned_ids:
            self._shell_window.control_center_controller.toggle_bar_popup("pinned", "radial")
