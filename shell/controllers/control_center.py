"""The Qt panels that hang from the bar: network, bluetooth, tasks, power, weather and the popups."""

from __future__ import annotations

from typing import Mapping

from ..qt.bridge.protocol import PANEL_VIEWS
from ..window_identity import BarAnchor, anchor_button_geometry


class ControlCenterController:
    def __init__(self, anchors: Mapping[str, BarAnchor], shell_window: object) -> None:
        self._anchors = anchors
        self._shell_window = shell_window

    def close_popup(self) -> None:
        qt = getattr(self._shell_window, "qt_center", None)
        if qt is not None and qt.current_view in PANEL_VIEWS:
            qt.hide()

    def toggle_network_panel(self) -> None:
        self._toggle_qt_panel("network")

    def toggle_bluetooth_panel(self) -> None:
        self._toggle_qt_panel("bluetooth")

    def toggle_tasks_panel(self) -> None:
        self._toggle_qt_panel("tasks")

    def toggle_power_panel(self) -> None:
        self._toggle_qt_panel("power")

    def toggle_weather_panel(self, anchor: dict | None) -> None:
        """The weather button lives only in the Qt bar: it sends its own rect."""
        self._toggle_qt_panel("weather", anchor)

    def toggle_bar_popup(self, view: str, block: str = "") -> None:
        """``block``: the one of the bar it hangs from, if it is not called the same."""
        self._toggle_qt_panel(view, block=block)

    def _toggle_qt_panel(self, view: str, anchor: dict | None = None, *, block: str = "") -> None:
        shell = self._shell_window
        qt = getattr(shell, "qt_center", None)
        if qt is None:
            return
        if qt.is_visible and qt.current_view == view:
            qt.hide()
            return
        self.close_popup()
        shell.ai_prompt_controller.close()
        shell.pickers_controller.close_pickers()
        shell.steam_controller.close_panel()
        shell.applications_controller.close_launcher()
        if anchor is None:
            rect = anchor_button_geometry(self._anchors[block or view])
            anchor = dict(x=rect.left, y=rect.top, width=rect.width, height=rect.height) if rect else None
        qt.toggle(view=view, anchor=anchor)
