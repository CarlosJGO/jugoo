"""Small windows under a block of the bar, all through one channel (``popup.*``).

Only one is open at a time. Each class says what its window shows (``state``)
and what its buttons do (``on_<kind>``, which returns an error or nothing).
"""
from __future__ import annotations

from calendar import Calendar
from datetime import date
from typing import Any

from ...servicios.tareas.logic import calendar_day_mark, format_day_label, parse_iso_date
from ..bridge.protocol import Message
from .panel_geometry import place_control_panel

_MONTH_LABELS = ("", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
                 "Septiembre", "Octubre", "Noviembre", "Diciembre")
_MONTH_GRID = Calendar(firstweekday=0)
_KIB, _MIB, _GIB = 1024, 1024**2, 1024**3


class QtPopup:
    view = ""
    width = 260
    height = 620
    offset = 8

    def __init__(self, host) -> None:
        self.host = host
        self.geometry = None
        self.max_height = None

    @property
    def open(self) -> bool:
        return self.host.showing(self.view)

    def state(self) -> dict[str, Any]:
        raise NotImplementedError

    def snapshot(self) -> dict[str, Any]:
        return dict(self.state(), view=self.view, session=self.host._show_generation,
                    card_geometry=self.geometry, max_height=self.max_height)

    def place(self, anchor):
        placement, self.geometry = place_control_panel(
            self.host, anchor, self.view, preferred_width=self.width,
            preferred_height=self.height, offset=self.offset)
        self.max_height = self.geometry["height"]
        return dict(placement, popup_max_height=self.max_height)

    def changed(self, _payload=None) -> None:
        if self.open:
            self.host._server.broadcast(Message(op="popup.changed", payload=self.snapshot()))

    def handle(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.open or payload.get("session") != self.host._show_generation:
            return {"ok": False, "error": "La ventana ya no está activa"}
        action = getattr(self, "on_" + str(payload.get("kind")), None)
        error = "Acción desconocida" if action is None else action(payload)
        return {"ok": not error, "error": error or ""}


def _format_bytes(value: int | None) -> str:
    if value is None:
        return "--"
    if value < _MIB:
        return f"{value / _KIB:.0f} KB"
    if value < _GIB:
        return f"{value / _MIB:.0f} MB"
    return f"{value / _GIB:.1f} GB"


class QtMemoryPopup(QtPopup):
    """Read-only breakdown of the RAM block; ``StatsController`` feeds it."""

    view = "memory"
    width = 240
    offset = 6

    def __init__(self, host) -> None:
        super().__init__(host)
        self.memory = None
        self.applications: int | None = None

    def state(self) -> dict[str, Any]:
        memory = self.memory
        if memory is None:
            return {"rows": []}
        rows = [("Apps", self.applications), ("Caché", memory.cache_bytes), ("Libre", memory.free_bytes),
                ("Disponible", memory.available_bytes), ("Total", memory.total_bytes)]
        if memory.zram_data_bytes is not None:
            rows += [("ZRAM datos", memory.zram_data_bytes), ("Comprimida", memory.zram_compressed_bytes),
                     ("Física", memory.zram_physical_bytes)]
        return {"rows": [{"label": label, "value": _format_bytes(value)} for label, value in rows]}


class QtClockPopup(QtPopup):
    """Month grid, with the tasks of the chosen day."""

    view = "clock"
    width = 270

    def __init__(self, host, tasks) -> None:
        super().__init__(host)
        self.tasks = tasks
        self._pick(date.today())

    def _pick(self, day: date) -> None:
        self.selected = day
        self.year, self.month = day.year, day.month

    def place(self, anchor):
        self._pick(date.today())
        return super().place(anchor)

    def state(self) -> dict[str, Any]:
        return {
            "heading": f"{_MONTH_LABELS[self.month]} {self.year}",
            "days": self._days(),
            "tasks_heading": f"Tareas · {format_day_label(self.selected)}",
            "tasks": [{"id": item.id, "title": item.title, "notes": item.notes.strip(), "status": item.status,
                       "done": item.status == "completed", "can_toggle": item.status != "missed"}
                      for item in self._day_tasks()],
            "empty": "Sin tareas este día" if self.selected == date.today() else "Sin vencimientos este día",
        }

    def _days(self) -> list[dict[str, Any]]:
        today, records, days = date.today(), self.tasks.records(), []
        for day in _MONTH_GRID.itermonthdates(self.year, self.month):
            in_month = day.month == self.month
            mark = calendar_day_mark(records, day, today=today) if in_month else None
            days.append({"date": day.isoformat(), "day": day.day, "in_month": in_month,
                         "selected": day == self.selected,
                         "mark": "" if mark is None else "overdue" if mark[1] else "tasks"})
        return days

    def _day_tasks(self) -> list:
        items = list(self.tasks.tasks_for_date(self.selected))
        if self.selected == date.today():
            seen = {item.id for item in items}
            items += [item for item in self.tasks.snapshot.tasks
                      if item.status == "overdue" and item.id not in seen]
        return items

    def on_month(self, payload) -> None:
        months = self.year * 12 + self.month - 1 + (1 if payload.get("forward") else -1)
        # The calendar only knows years 1 to 9999, and draws days of the months around.
        if 24 <= months < 9999 * 12:
            self.year, self.month = months // 12, months % 12 + 1
        self.changed()

    def on_day(self, payload) -> str | None:
        day = parse_iso_date(payload.get("date", ""))
        if day is None:
            return "Fecha no válida"
        self._pick(day)
        self.changed()

    def on_toggle(self, payload) -> None:
        self.tasks.toggle(payload.get("id", ""), on_date=self.selected)

    def on_all(self, _payload) -> None:
        self.tasks.request_panel()
