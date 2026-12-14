"""Tasks panel view-model (toolkit-agnostic): sections and rows as plain dicts.

Local tasks keep the Hoy / Completadas / Por fecha views. AIDYC tasks come from
the local cache only (see ``aidyc_service``) and are split into "Asignadas a
mí" and "Equipo" so a manager sees both scopes the server returns.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from ...models import TASK_STATUS_COMPLETED, TASK_STATUS_MISSED, TASK_STATUS_OVERDUE, TaskSnapshot
from ...settings.task_taxonomy import (
    category_label_map,
    parse_categories,
    parse_priorities,
    priority_label_map,
    priority_weight_map,
    sort_by_priority,
)
from .aidyc_mapping import assignee_label
from .logic import format_day_label, meta_label

TAB_TODAY = "hoy"
TAB_DONE = "completadas"
TAB_BY_DATE = "por_fecha"
TABS = (TAB_TODAY, TAB_DONE, TAB_BY_DATE)
SOURCE_LOCAL = "local"
SOURCE_AIDYC = "aidyc"


class Taxonomy:
    def __init__(self, get_setting) -> None:
        self.categories = parse_categories(str(get_setting("widgets.task_categories_json") or "") or None)
        self.priorities = parse_priorities(str(get_setting("widgets.task_priorities_json") or "") or None)
        self.category_labels = category_label_map(self.categories)
        self.priority_labels = priority_label_map(self.priorities)
        self.weights = priority_weight_map(self.priorities)

    def payload(self) -> dict[str, Any]:
        return {
            "categories": [{"id": item.id, "label": item.label} for item in self.categories],
            "priorities": [{"id": item.id, "label": item.label} for item in self.priorities],
        }


def _row(snapshot: TaskSnapshot, taxonomy: Taxonomy, **extra: Any) -> dict[str, Any]:
    return {
        "id": snapshot.id,
        "title": snapshot.title,
        "notes": snapshot.notes.strip(),
        "meta": meta_label(snapshot),
        "status": snapshot.status,
        "done": snapshot.status == TASK_STATUS_COMPLETED,
        "can_toggle": snapshot.status != TASK_STATUS_MISSED,
        "date": snapshot.occurrence_date,
        "category": taxonomy.category_labels.get(snapshot.category_id or "") or (snapshot.category_id or ""),
        "priority": taxonomy.priority_labels.get(snapshot.priority_id or "") or (snapshot.priority_id or ""),
        "can_delete": True,
        "can_snooze": False,
        **extra,
    }


def _section(title: str, rows: list[dict[str, Any]], empty: str = "") -> dict[str, Any]:
    return {"title": title, "rows": rows, "empty": empty}


def local_sections(service, taxonomy: Taxonomy, *, tab: str, browse_date: date,
                   today: date | None = None) -> tuple[list[dict[str, Any]], str]:
    """Return ``(sections, empty_text)`` for the local source."""
    today = today or date.today()
    records = {record.id: record for record in service.records()}

    def rows(items) -> list[dict[str, Any]]:
        result = []
        for item in items:
            record = records.get(item.id)
            edit = {
                "title": record.title, "notes": record.notes, "repeat": record.repeat,
                "due_date": record.due_date or "", "month_day": record.month_day,
                "category_id": record.category_id or "", "priority_id": record.priority_id or "",
            } if record is not None else None
            result.append(_row(item, taxonomy, edit=edit))
        return result

    if tab == TAB_DONE:
        items = list(service.completed())
        if not items:
            return [_section("Completadas", [], "Nada completado todavía")], ""
        return [_section("Completadas", rows(items))], ""

    if tab == TAB_BY_DATE:
        heading = format_day_label(browse_date)
        if browse_date == today:
            heading = f"Hoy · {heading}"
        items = sort_by_priority(list(service.tasks_for_date(browse_date)), taxonomy.weights)
        return [_section(heading, rows(items), "Sin tareas este día")], ""

    if not records:
        return [], "No hay tareas todavía"
    board = list(service.snapshot.tasks)
    overdue = sort_by_priority([i for i in board if i.status == TASK_STATUS_OVERDUE], taxonomy.weights)
    today_items = [i for i in board if i.status != TASK_STATUS_OVERDUE]
    open_today = sort_by_priority([i for i in today_items if i.status != TASK_STATUS_COMPLETED], taxonomy.weights)
    done_today = [i for i in today_items if i.status == TASK_STATUS_COMPLETED]
    later = sort_by_priority(
        [i for i in service.upcoming() if i.status != TASK_STATUS_COMPLETED], taxonomy.weights
    )
    sections = []
    if overdue:
        sections.append(_section("Vencidas", rows(overdue)))
    sections.append(_section(f"Hoy · {format_day_label(today)}", rows(open_today + done_today),
                             "Nada pendiente hoy"))
    if later:
        sections.append(_section("Próximas", rows(later)))
    return sections, ""


def is_mine(snapshot: dict[str, Any], usuario: str) -> bool:
    """Assigned to me, or unassigned and created by me."""
    me = usuario.strip().casefold()
    if not me:
        return True
    assigned = str(snapshot.get("asignado_a") or "").strip().casefold()
    if assigned:
        return assigned == me
    return str(snapshot.get("creado_por_id") or "").strip().casefold() == me


def aidyc_sections(provider, taxonomy: Taxonomy, *, today: date | None = None
                   ) -> tuple[list[dict[str, Any]], str]:
    if provider is None:
        return [], "Configura AIDYC en Ajustes → Avanzado"
    links = {link.local_id: link for link in provider.links()}
    board = list(provider.board(today))
    if not board:
        if not provider.connected and provider.last_error:
            return [], f"Desconectado: {provider.last_error}"
        return [], "No hay tareas AIDYC. Pulsa Sync para traerlas."

    usuario = provider.identity.usuario

    def rows(items) -> list[dict[str, Any]]:
        result = []
        for item in items:
            snap = links[item.id].snapshot if item.id in links else {}
            parts = [meta_label(item), assignee_label(snap)]
            updated = str(snap.get("fecha_actualizacion") or "").strip()
            if updated:
                parts.append(f"act. {updated}")
            edit = {
                "title": str(snap.get("titulo") or item.title), "notes": str(snap.get("descripcion") or ""),
                "repeat": "none", "due_date": str(snap.get("fecha_limite") or "")[:10], "month_day": 1,
                "category_id": str(snap.get("categoria") or ""), "priority_id": str(snap.get("prioridad") or ""),
                "assignee": str(snap.get("asignado_a") or ""),
            }
            result.append(_row(item, taxonomy, meta=" · ".join(p for p in parts if p),
                               can_delete=False, can_snooze=not _done(item), edit=edit))
        return result

    pending = sort_by_priority([i for i in board if not _done(i)], taxonomy.weights)
    done = [i for i in board if _done(i)]
    sections = []
    if provider.es_gestor:
        mine = [i for i in pending if is_mine(links[i.id].snapshot if i.id in links else {}, usuario)]
        team = [i for i in pending if i not in mine]
        sections.append(_section("Asignadas a mí", rows(mine), "Nada asignado a ti"))
        if team:
            sections.append(_section("Equipo", rows(team)))
    else:
        sections.append(_section("Pendientes", rows(pending), "Nada pendiente"))
    if done:
        sections.append(_section("Completadas", rows(done)))
    return sections, ""


def aidyc_status(service) -> str:
    provider = service.provider
    if provider is None:
        return "AIDYC desactivado en Ajustes"
    if provider.needs_login:
        return "Entra con tu usuario de AidyC"
    if service.busy:
        return "Sincronizando…"
    if provider.connected:
        who = provider.identity_label
        scope = "equipo" if provider.es_gestor else "tus tareas"
        prefix = f"{who} · {scope}" if who else scope
        return f"Conectado · {prefix} · sync {provider.last_sync or '—'}"
    return f"Desconectado · {provider.last_error or 'sin conexión'}"


def aidyc_payload(service) -> dict[str, Any]:
    provider = service.provider
    users = [{"id": "", "label": "Sin asignar / yo"}]
    for user in service.users:
        usuario = str(user.get("usuario") or "").strip()
        if usuario:
            nombre = str(user.get("nombre") or usuario).strip()
            users.append({"id": usuario, "label": f"{nombre} ({usuario})"})
    return {
        "enabled": provider is not None,
        "needs_login": bool(provider is not None and provider.needs_login),
        "session": bool(provider is not None and provider.session_active),
        "busy": service.busy,
        "status": aidyc_status(service),
        "login_error": service.login_error,
        "notice": service.notice,
        "users": users,
    }


def _done(item: TaskSnapshot) -> bool:
    return item.status == TASK_STATUS_COMPLETED
