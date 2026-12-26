"""Task watcher presence for the bar icon, and requests to open the panel."""

from __future__ import annotations

import time

import gi

gi.require_version("GLib", "2.0")

from gi.repository import GLib

from ..config import (
    TASK_WATCHER_POLL_INTERVAL_SEC,
    TASK_WATCHER_QUIET_AFTER_INTERVALS,
    TASK_WATCHER_STALE_AFTER_INTERVALS,
)
from ..eventbus import EventBus
from ..servicios.tareas.presencia import WatcherPresence
from ..servicios.tareas.tasks import TASKS_PANEL_REQUESTED
from ..servicios.tareas.vigilancia.eventos import (
    KIND_HEARTBEAT,
    TASK_WATCHER_AI_REMINDER,
    TASK_WATCHER_HEARTBEAT,
    TASK_WATCHER_REMINDER,
)


class TasksController:
    def __init__(self, event_bus: EventBus, shell_window: object) -> None:
        self._event_bus = event_bus
        self._shell_window = shell_window
        self._presence = WatcherPresence()
        self._quiet_id = 0
        self._inactive_id = 0
        self._subscriptions = [(TASKS_PANEL_REQUESTED, self._on_panel_requested)]
        for event in (TASK_WATCHER_HEARTBEAT, TASK_WATCHER_REMINDER, TASK_WATCHER_AI_REMINDER):
            self._subscriptions.append((event, self._on_watcher_pulse))
        for event, callback in self._subscriptions:
            event_bus.subscribe(event, callback)

    @property
    def watcher_status(self) -> str:
        return self._presence.status

    def close(self) -> None:
        for event, callback in self._subscriptions:
            self._event_bus.unsubscribe(event, callback)
        self._clear_timers()

    def _on_panel_requested(self, _payload: object) -> None:
        GLib.idle_add(self._open_panel)

    def _open_panel(self) -> bool:
        qt = getattr(self._shell_window, "qt_center", None)
        if qt is None or not (qt.is_visible and qt.current_view == "tasks"):
            self._shell_window.control_center_controller.toggle_tasks_panel()
        return False

    def _on_watcher_pulse(self, kind: object) -> None:
        self._presence.note(kind if isinstance(kind, str) else KIND_HEARTBEAT, time.time())
        self._clear_timers()
        interval = max(15, int(TASK_WATCHER_POLL_INTERVAL_SEC))
        self._quiet_id = GLib.timeout_add_seconds(
            interval * max(1, int(TASK_WATCHER_QUIET_AFTER_INTERVALS)), self._on_quiet)
        self._inactive_id = GLib.timeout_add_seconds(
            interval * max(1, int(TASK_WATCHER_STALE_AFTER_INTERVALS)), self._on_inactive)

    def _on_quiet(self) -> bool:
        self._quiet_id = 0
        self._presence.mark_quiet()
        return False

    def _on_inactive(self) -> bool:
        self._inactive_id = 0
        self._presence.mark_inactive()
        return False

    def _clear_timers(self) -> None:
        for source in (self._quiet_id, self._inactive_id):
            if source:
                GLib.source_remove(source)
        self._quiet_id = self._inactive_id = 0
