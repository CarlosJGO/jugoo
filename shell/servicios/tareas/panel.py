"""Tasks panel view-model (toolkit-agnostic): sections and rows as plain dicts.

Local and AIDYC tasks share one list; every row carries ``source`` ("local" |
"aidyc") and the UI shows it as a #tag. The Hoy / Completadas / Por fecha tabs
apply to both. ``ORDER_GROUPS`` groups by source (AIDYC split into "Asignadas
a mí" / "Equipo" for managers); ``ORDER_CREATED`` is one list by creation time.
AIDYC tasks come from the local cache only (see ``aidyc_service``).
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
from .logic import meta_label

TAB_TODAY = "hoy"
TAB_DONE = "completadas"
TAB_BY_DATE = "por_fecha"
TABS = (TAB_TODAY, TAB_DONE, TAB_BY_DATE)
SOURCE_LOCAL = "local"
SOURCE_AIDYC = "aidyc"
SOURCES = (SOURCE_LOCAL, SOURCE_AIDYC)
ORDER_GROUPS = "grupos"
ORDER_CREATED = "creacion"
ORDERS = (ORDER_GROUPS, ORDER_CREATED)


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


def is_aidyc_id(task_id: str) -> bool:
    return str(task_id or "").startswith("aidyc:")


def _created_key(row: dict[str, Any]) -> tuple[bool, str]:
    """Comparable creation time (local is ISO ``T``, AIDYC may use a space); unknown last."""
    stamp = str(row.get("created_at") or "").strip().replace(" ", "T")[:19]
    return (not stamp, stamp)


def local_rows(service, taxonomy: Taxonomy, *, tab: str, browse_date: date,
               today: date | None = None) -> list[dict[str, Any]]:
    """Local rows for ``tab``, already in the panel's natural order."""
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
            created = record.created_at if record is not None else item.created_at
            result.append(_row(item, taxonomy, edit=edit, source=SOURCE_LOCAL, created_at=created))
        return result

    if tab == TAB_DONE:
        return rows(service.completed())
    if tab == TAB_BY_DATE:
        return rows(sort_by_priority(list(service.tasks_for_date(browse_date)), taxonomy.weights))
    if not records:
        return []
    board = list(service.snapshot.tasks)
    overdue = sort_by_priority([i for i in board if i.status == TASK_STATUS_OVERDUE], taxonomy.weights)
    today_items = [i for i in board if i.status != TASK_STATUS_OVERDUE]
    open_today = sort_by_priority([i for i in today_items if i.status != TASK_STATUS_COMPLETED], taxonomy.weights)
    done_today = [i for i in today_items if i.status == TASK_STATUS_COMPLETED]
    later = sort_by_priority(
        [i for i in service.upcoming() if i.status != TASK_STATUS_COMPLETED], taxonomy.weights
    )
    return rows(overdue + open_today + later + done_today)


def is_mine(snapshot: dict[str, Any], usuario: str) -> bool:
    """Assigned to me, or unassigned and created by me."""
    me = usuario.strip().casefold()
    if not me:
        return True
    assigned = str(snapshot.get("asignado_a") or "").strip().casefold()
    if assigned:
        return assigned == me
    return str(snapshot.get("creado_por_id") or "").strip().casefold() == me


def aidyc_rows(provider, taxonomy: Taxonomy, *, tab: str, browse_date: date,
               today: date | None = None) -> list[dict[str, Any]]:
    """AIDYC rows for ``tab`` (Hoy = pending, Completadas = done, Por fecha = due that day).

    Each row carries ``mine`` so the grouped view can split a manager's team.
    """
    if provider is None or provider.needs_login:
        return []
    links = {link.local_id: link for link in provider.links()}
    board = list(provider.board(today))
    usuario = provider.identity.usuario
    if tab == TAB_DONE:
        items = [i for i in board if _done(i)]
    elif tab == TAB_BY_DATE:
        items = sort_by_priority([i for i in board if i.due_date == browse_date.isoformat()], taxonomy.weights)
    else:
        items = sort_by_priority([i for i in board if not _done(i)], taxonomy.weights)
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
                           can_delete=False, can_snooze=not _done(item), edit=edit,
                           source=SOURCE_AIDYC, created_at=item.created_at,
                           mine=is_mine(snap, usuario)))
    return result


_EMPTY = {TAB_TODAY: "No hay tareas pendientes", TAB_DONE: "Nada completado todavía",
          TAB_BY_DATE: "Sin tareas este día"}


def task_sections(service, provider, taxonomy: Taxonomy, *, tab: str, browse_date: date,
                  order: str = ORDER_GROUPS, today: date | None = None
                  ) -> tuple[list[dict[str, Any]], str]:
    """Return ``(sections, empty_text)`` with local and AIDYC tasks together.

    ``provider`` is None when AIDYC is off; then only local tasks appear.
    """
    local = local_rows(service, taxonomy, tab=tab, browse_date=browse_date, today=today)
    remote = aidyc_rows(provider, taxonomy, tab=tab, browse_date=browse_date, today=today)
    if not local and not remote:
        return [], _EMPTY.get(tab, _EMPTY[TAB_TODAY])
    if order == ORDER_CREATED:
        rows = sorted(local + remote, key=_created_key)  # stable: ties keep source order
        return [_section("", rows)], ""
    sections = []
    if local:
        sections.append(_section("Local", local))
    if remote:
        if provider.es_gestor and tab != TAB_DONE:
            mine = [r for r in remote if r["mine"]]
            team = [r for r in remote if not r["mine"]]
            if mine:
                sections.append(_section("AIDYC · Asignadas a mí", mine))
            if team:
                sections.append(_section("AIDYC · Equipo", team))
        else:
            sections.append(_section("AIDYC", remote))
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
