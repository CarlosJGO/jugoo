"""Tasks panel (local + AIDYC) for the Qt bar popup.

View state (tab, date, order) lives here so the sections are computed in
Python. Local and AIDYC tasks share one list; each action is routed by the
task id (``aidyc:N`` = AIDYC), and a new task by the composer's ``source``.
Nothing in this adapter waits on the network: AIDYC goes through
``AidycTasksService``, which works off the UI thread.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from ...models import TASK_REPEAT_DAILY, TASK_REPEAT_MONTHLY, TASK_REPEAT_NONE
from ...servicios.tareas import panel as model
from ...servicios.tareas.logic import format_day_label, parse_iso_date
from ..bridge.protocol import Message
from .panel_geometry import place_control_panel

_REPEATS = {TASK_REPEAT_NONE, TASK_REPEAT_DAILY, TASK_REPEAT_MONTHLY}


class QtTasksPanel:
    def __init__(self, host, service, aidyc, get_setting):
        self.host = host
        self.service = service  # TasksService (local)
        self.aidyc = aidyc  # AidycTasksService or None
        self._get = get_setting
        self.geometry = None
        self.max_height = None
        self.tab = model.TAB_TODAY
        self.order = model.ORDER_GROUPS
        self.browse_date = date.today()

    # —— presentation ——
    def snapshot(self) -> dict[str, Any]:
        taxonomy = model.Taxonomy(self._get)
        aidyc_on = self._aidyc_on()
        sections, empty = model.task_sections(
            self.service, self.aidyc.provider if aidyc_on else None, taxonomy,
            tab=self.tab, browse_date=self.browse_date, order=self.order)
        return {
            "session": self.host._show_generation,
            "card_geometry": self.geometry,
            "max_height": self.max_height,
            "order": self.order,
            "tab": self.tab,
            "date": self.browse_date.isoformat(),
            "date_label": format_day_label(self.browse_date),
            "today": date.today().isoformat(),
            "sections": sections,
            "empty": empty,
            "aidyc": model.aidyc_payload(self.aidyc) if aidyc_on else {"enabled": False},
            **taxonomy.payload(),
        }

    def place(self, anchor):
        from ...config import TASKS_POPUP_MAX_HEIGHT, TASKS_POPUP_OFFSET, TASKS_POPUP_WIDTH
        from ...identity import TITLE_QT_TASKS

        placement, self.geometry = place_control_panel(
            self.host, anchor, TITLE_QT_TASKS,
            preferred_width=max(360, TASKS_POPUP_WIDTH),
            preferred_height=max(420, TASKS_POPUP_MAX_HEIGHT + 220),
            offset=TASKS_POPUP_OFFSET,
        )
        self.max_height = self.geometry["height"]
        return dict(placement, popup_max_height=self.max_height)

    def changed(self, _payload=None) -> None:
        if self.host.is_visible and self.host.current_view == "tasks":
            self.publish()

    def publish(self) -> None:
        self.host._server.broadcast(Message(op="tasks.changed", payload=self.snapshot()))

    # —— actions ——
    def handle(self, payload: dict[str, Any]) -> dict[str, Any]:
        host = self.host
        if not host.is_visible or host.current_view != "tasks" or payload.get("session") != host._show_generation:
            return {"ok": False, "error": "El panel de tareas ya no está activo"}
        kind = payload.get("kind")
        handler = getattr(self, "_on_" + str(kind), None)
        if handler is None:
            return {"ok": False, "error": "Acción de tareas desconocida"}
        error = handler(payload)
        self.publish()
        return {"ok": not error, "error": error or ""}

    def _on_view(self, payload):
        if payload.get("tab") in model.TABS:
            self.tab = payload["tab"]
        if payload.get("order") in model.ORDERS:
            self.order = payload["order"]
        if "date" in payload:
            parsed = parse_iso_date(str(payload.get("date") or ""))
            if parsed is None:
                return "Fecha no válida (usa AAAA-MM-DD)"
            self.browse_date = parsed
        return ""

    def _aidyc_on(self) -> bool:
        return self.aidyc is not None and self.aidyc.enabled

    def _aidyc_ready(self) -> bool:
        return self._aidyc_on() and not self.aidyc.provider.needs_login

    def _is_aidyc(self, payload) -> bool:
        return model.is_aidyc_id(str(payload.get("id") or ""))

    def _on_toggle(self, payload):
        task_id = str(payload.get("id") or "")
        if self._is_aidyc(payload):
            if not self._aidyc_ready():
                return "AIDYC no está disponible"
            self.aidyc.toggle(task_id)
            return ""
        on_date = parse_iso_date(str(payload.get("date") or "")) or date.today()
        self.service.toggle(task_id, on_date=on_date)
        return ""

    def _on_delete(self, payload):
        if self._is_aidyc(payload):
            return "Las tareas de AIDYC no se borran desde Jugoo"
        self.service.delete(str(payload.get("id") or ""))
        return ""

    def _on_snooze(self, payload):
        if not self._is_aidyc(payload) or not self._aidyc_ready():
            return "Solo las tareas de AIDYC se pueden posponer"
        self.aidyc.snooze(str(payload.get("id") or ""))
        return ""

    def _on_save(self, payload):
        title = str(payload.get("title") or "").strip()
        if not title:
            return "Escribe un título"
        task_id = str(payload.get("id") or "") or None
        due = str(payload.get("due_date") or "").strip() or None
        if due is not None and parse_iso_date(due) is None:
            return "Fecha no válida (usa AAAA-MM-DD)"
        category = str(payload.get("category_id") or "") or None
        priority = str(payload.get("priority_id") or "") or None
        notes = str(payload.get("notes") or "").strip()
        to_aidyc = model.is_aidyc_id(task_id) if task_id else payload.get("source") == model.SOURCE_AIDYC
        if to_aidyc:
            if not self._aidyc_ready():
                return "Inicia sesión en AIDYC para guardar tareas allí"
            body = {"titulo": title, "descripcion": notes, "categoria": category or "general",
                    "prioridad": priority or "media", "fecha_limite": due or ""}
            assignee = str(payload.get("assignee") or "")
            if assignee:
                body["asignado_a"] = assignee
            self.aidyc.save(task_id, body)
            return ""
        repeat = payload.get("repeat") if payload.get("repeat") in _REPEATS else TASK_REPEAT_NONE
        try:
            month_day = max(1, min(31, int(payload.get("month_day") or 1)))
        except (TypeError, ValueError):
            month_day = 1
        common = dict(notes=notes, repeat=repeat, due_date=due, month_day=month_day,
                      category_id=category, priority_id=priority)
        if task_id:
            self.service.update_task(task_id, title, **common)
        else:
            self.service.add_task(title, **common)
        return ""

    def _on_sync(self, _payload):
        if self.aidyc is None or not self.aidyc.sync():
            return "Inicia sesión en AIDYC para sincronizar"
        return ""

    def _on_login(self, payload):
        if self.aidyc is None:
            return "AIDYC no está disponible"
        self.aidyc.login(str(payload.get("username") or ""), str(payload.get("password") or ""),
                         remember=bool(payload.get("remember")))
        return ""

    def _on_logout(self, _payload):
        if self.aidyc is not None:
            self.aidyc.logout()
        return ""
