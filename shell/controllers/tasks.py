"""Requests to open the tasks panel."""

from __future__ import annotations

from ..eventbus import EventBus
from ..servicios.tareas.tasks import TASKS_PANEL_REQUESTED


class TasksController:
    def __init__(self, event_bus: EventBus, shell_window: object) -> None:
        self._event_bus = event_bus
        self._shell_window = shell_window
        event_bus.subscribe(TASKS_PANEL_REQUESTED, self._on_panel_requested)

    def close(self) -> None:
        self._event_bus.unsubscribe(TASKS_PANEL_REQUESTED, self._on_panel_requested)

    def _on_panel_requested(self, _payload: object) -> None:
        qt = getattr(self._shell_window, "qt_center", None)
        if qt is None or not (qt.is_visible and qt.current_view == "tasks"):
            self._shell_window.control_center_controller.toggle_tasks_panel()
