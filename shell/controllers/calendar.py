"""Clock left click → calendar popup with the tasks of each day."""

from __future__ import annotations

from ..eventbus import EventBus
from ..popup_handle import PopupHandle, PopupOutsideDismiss
from ..servicios.tareas.tasks import TasksService
from ..widgets.barra.calendar_popup import ClockCalendarPopup
from ..window_identity import BarAnchor


class CalendarController:
    def __init__(
        self,
        event_bus: EventBus,
        tasks_service: TasksService,
        anchor: BarAnchor,
        shell_window: object,
    ) -> None:
        self._anchor = anchor
        self._shell_window = shell_window
        self._outside_click = PopupOutsideDismiss()
        self._popup = PopupHandle(
            lambda: ClockCalendarPopup(shell_window, event_bus=event_bus, tasks_service=tasks_service),
        )

    def toggle_popup(self) -> None:
        if self._popup.is_visible():
            self.close_popup()
            return
        popup = self._popup.get()
        popup.open_for(self._anchor)
        self._outside_click.install(popup, self._shell_window, (self._anchor,), self.close_popup)

    def close_popup(self) -> None:
        self._outside_click.uninstall()
        popup = self._popup.maybe
        if popup is not None:
            popup.close()
