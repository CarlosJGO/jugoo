"""Clock left click → calendar with the tasks of each day (``QtClockPopup``)."""

from __future__ import annotations


class CalendarController:
    def __init__(self, shell_window: object) -> None:
        self._shell_window = shell_window

    def toggle_popup(self) -> None:
        self._shell_window.control_center_controller.toggle_bar_popup("clock")
