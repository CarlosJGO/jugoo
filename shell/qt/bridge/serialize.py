"""Pure serializers from Jugoo domain models to IPC payloads (no GTK/Qt)."""

from __future__ import annotations

import json
import os
import pwd
from pathlib import Path
from typing import Any, Mapping, Callable

from ...icons import FALLBACK_ICON
from ...models import ApplicationsSnapshot, DesktopApplication, filter_applications
from ...settings.profile_model import parse_profile_fields
from ...settings.schema import (
    CATEGORY_META,
    EDITOR_ONLY_CATEGORIES,
    SettingDef,
    settings_for_category,
)
from ...ui.profile_images import (
    AVATAR_SETTING_KEY,
    MACHINE_SETTING_KEY,
    resolve_profile_image,
)


def serialize_application(
    application: DesktopApplication,
    *,
    favorite: bool,
    pinned: bool,
    ignored: bool,
) -> dict[str, Any]:
    icon = (application.icon or "").strip() or FALLBACK_ICON
    return {
        "id": application.id,
        "name": application.name,
        "icon": icon,
        "comment": application.comment,
        "generic_name": application.generic_name,
        "favorite": favorite,
        "pinned": pinned,
        "ignored": ignored,
    }


def serialize_user_profile(
    *,
    settings_get: Any,
    hostname: str = "",
    cpu_model: str | None = None,
    gpu_name: str | None = None,
    ram_label: str | None = None,
) -> dict[str, Any]:
    """Left-rail user + machine pane (paths as file:// URLs for QML Image)."""
    user = pwd.getpwuid(os.getuid())
    gecos = (user.pw_gecos or "").split(",", 1)[0].strip()
    display_name = gecos or user.pw_name

    avatar = _resolve_avatar_path(settings_get)
    machine = _resolve_machine_path(settings_get)
    fields = [
        {"title": field.title, "value": field.value}
        for field in parse_profile_fields(str(settings_get("general.profile_fields_json") or ""))
    ]
    hardware: list[dict[str, str]] = []
    if cpu_model:
        hardware.append({"key": "CPU", "value": cpu_model})
    if gpu_name:
        hardware.append({"key": "GPU", "value": gpu_name})
    if ram_label:
        hardware.append({"key": "RAM", "value": ram_label})

    return {
        "display_name": display_name,
        "username": user.pw_name,
        "avatar_url": _path_to_url(avatar),
        "machine_image_url": _path_to_url(machine),
        "avatar_crop": parse_image_crop(settings_get("general.avatar_crop")),
        "machine_image_crop": parse_image_crop(settings_get("general.machine_image_crop")),
        "hostname": hostname or "PC",
        "fields": fields,
        "hardware": hardware,
    }


def parse_image_crop(raw: Any) -> dict[str, float]:
    """``{"x", "y", "zoom"}`` framing for a circular picture; centred cover by default."""
    data: Any = raw
    if isinstance(raw, str):
        try:
            data = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            data = {}
    if not isinstance(data, dict):
        data = {}

    def number(key: str, default: float, low: float, high: float) -> float:
        try:
            value = float(data.get(key, default))
        except (TypeError, ValueError):
            return default
        if value != value:  # NaN
            return default
        return max(low, min(high, value))

    return {
        "x": number("x", 0.5, 0.0, 1.0),
        "y": number("y", 0.5, 0.0, 1.0),
        "zoom": number("zoom", 1.0, 1.0, 4.0),
    }


def _path_to_url(path: Path | None) -> str:
    if path is None or not path.is_file():
        return ""
    return path.resolve().as_uri()


def _resolve_avatar_path(settings_get: Any) -> Path | None:
    installed = resolve_profile_image(AVATAR_SETTING_KEY)
    if installed is not None:
        return installed
    configured = str(settings_get(AVATAR_SETTING_KEY) or "").strip()
    if configured:
        configured_path = Path(configured).expanduser()
        if configured_path.is_file():
            return configured_path
    for candidate in (Path("~/.face"), Path("~/.face.icon")):
        resolved = candidate.expanduser()
        if resolved.is_file():
            return resolved
    return None


def _resolve_machine_path(settings_get: Any) -> Path | None:
    installed = resolve_profile_image(MACHINE_SETTING_KEY)
    if installed is not None:
        return installed
    configured = str(settings_get(MACHINE_SETTING_KEY) or "").strip()
    if not configured:
        return None
    path = Path(configured).expanduser()
    return path if path.is_file() else None


def serialize_apps_snapshot(
    snapshot: ApplicationsSnapshot,
    *,
    query: str = "",
) -> dict[str, Any]:
    favorite_set = set(snapshot.favorite_ids)
    pinned_set = set(snapshot.pinned_ids)
    ignored_set = set(snapshot.ignored_ids)
    filtered = filter_applications(
        snapshot.applications,
        query,
        favorite_ids=snapshot.favorite_ids,
    )
    apps = [
        serialize_application(
            application,
            favorite=application.id in favorite_set,
            pinned=application.id in pinned_set,
            ignored=application.id in ignored_set,
        )
        for application in filtered
    ]
    return {
        "query": query,
        "include_hidden": snapshot.include_hidden,
        "include_ignored": snapshot.include_ignored,
        "apps": apps,
        "count": len(apps),
    }


def serialize_setting_def(definition: SettingDef, *, choices=None) -> dict[str, Any]:
    return {
        "key": definition.key,
        "category": definition.category.value,
        "label": definition.label,
        "description": definition.description,
        "value_type": definition.value_type,
        "default": definition.default,
        "apply": definition.apply,
        "minimum": definition.minimum,
        "maximum": definition.maximum,
        "step": definition.step,
        "choices": [{"value": value, "label": label} for value, label in (definition.choices if choices is None else choices)],
        "section": definition.section,
        "unit": definition.unit,
        "slider": definition.slider or definition.value_type == "float",
        "tier": definition.tier,
    }


def serialize_settings_catalog(
    catalog: tuple[SettingDef, ...],
    values: Mapping[str, Any],
    *, choices_for: Callable[[str], tuple[tuple[str, str], ...]] | None = None,
) -> dict[str, Any]:
    categories: list[dict[str, Any]] = []
    present = {item.category for item in catalog} | set(EDITOR_ONLY_CATEGORIES)
    for category, (title, subtitle) in CATEGORY_META.items():
        if category not in present:
            continue
        defs = settings_for_category(category, catalog)
        categories.append(
            {
                "id": category.value,
                "title": title,
                "subtitle": subtitle,
                "settings": [serialize_setting_def(item, choices=choices_for(item.key) if choices_for else None) for item in defs],
            }
        )
    return {
        "categories": categories,
        "values": {key: values.get(key) for key in (item.key for item in catalog)},
    }


def serialize_theme_tokens(colors: Mapping[str, str], *, theme: Any = None,
                           starfield: bool = True) -> dict[str, Any]:
    """Complete active theme; legacy color-only callers remain compatible."""
    result = {"colors": dict(colors)}
    if theme is not None:
        from dataclasses import asdict
        result.update(key=theme.key, name=theme.name, effects=asdict(theme.effects),
                      shape=asdict(theme.shape), animation=asdict(theme.animation),
                      starfield=bool(starfield))
    return result


def serialize_clipboard_entry(
    entry: Any,
    *,
    image_path: Path | None = None,
) -> dict[str, Any]:
    """One history row for the Qt clipboard panel (paths as absolute strings)."""
    absolute = ""
    if image_path is not None and image_path.is_file():
        absolute = str(image_path.resolve())
    return {
        "id": str(getattr(entry, "id", "") or ""),
        "kind": str(getattr(entry, "kind", "text") or "text"),
        "text": str(getattr(entry, "text", "") or ""),
        "copied_at": float(getattr(entry, "copied_at", 0.0) or 0.0),
        "mime": str(getattr(entry, "mime", "") or ""),
        "image_path": absolute,
        "is_image": bool(getattr(entry, "is_image", False)),
    }


def serialize_clipboard_snapshot(
    entries: tuple[Any, ...] | list[Any],
    *,
    resolve_image: Any | None = None,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for entry in entries:
        image_path = None
        if resolve_image is not None and bool(getattr(entry, "is_image", False)):
            try:
                image_path = resolve_image(entry)
            except Exception:  # noqa: BLE001 — never break the snapshot on one bad file
                image_path = None
        rows.append(serialize_clipboard_entry(entry, image_path=image_path))
    return {"entries": rows, "count": len(rows)}


def serialize_emoji_record(record: Any) -> dict[str, Any]:
    aliases = getattr(record, "aliases", ()) or ()
    return {
        "glyph": str(getattr(record, "glyph", "") or ""),
        "name": str(getattr(record, "name", "") or ""),
        "aliases": [str(item) for item in aliases if item],
    }


def serialize_emoji_snapshot(
    catalog: tuple[Any, ...] | list[Any],
    recent: tuple[Any, ...] | list[Any],
    *,
    columns: int = 9,
) -> dict[str, Any]:
    return {
        "catalog": [serialize_emoji_record(item) for item in catalog],
        "recent": [serialize_emoji_record(item) for item in recent],
        "columns": int(columns),
        "count": len(catalog),
    }


def serialize_notification(snapshot: Any) -> dict[str, Any]:
    actions = []
    for action in getattr(snapshot, "actions", ()) or ():
        actions.append(
            {
                "key": str(getattr(action, "key", "") or ""),
                "label": str(getattr(action, "label", "") or ""),
                "image_url": _path_to_url(Path(action.image)) if getattr(action, "image", "") else "",
            }
        )
    image = str(getattr(snapshot, "image_path", "") or "")
    image_url = ""
    if image:
        path = Path(image).expanduser()
        if path.is_file():
            image_url = path.resolve().as_uri()
    return {
        "id": int(getattr(snapshot, "id", 0) or 0),
        "app_name": str(getattr(snapshot, "app_name", "") or ""),
        "app_icon": str(getattr(snapshot, "app_icon", "") or ""),
        "icon_name": str(getattr(snapshot, "icon_name", "") or ""),
        "summary": str(getattr(snapshot, "summary", "") or ""),
        "body": str(getattr(snapshot, "body", "") or ""),
        "actions": actions,
        "urgency": int(getattr(snapshot, "urgency", 1) or 0),
        "timestamp": float(getattr(snapshot, "timestamp", 0.0) or 0.0),
        "read": bool(getattr(snapshot, "read", False)),
        "dismissed": bool(getattr(snapshot, "dismissed", False)),
        "expired": bool(getattr(snapshot, "expired", False)),
        "desktop_entry": str(getattr(snapshot, "desktop_entry", "") or ""),
        "image_path": image,
        "image_url": image_url,
        "kind": str(getattr(snapshot, "kind", "normal") or "normal"),
    }


def serialize_app_rules(
    snapshots: tuple[Any, ...] | list[Any],
    applications: ApplicationsSnapshot,
    *,
    muted: tuple[str, ...],
    blocked: tuple[str, ...],
) -> dict[str, Any]:
    """Muted and blocked apps with a name and an icon to show them by.

    Only the keys are stored: the rest comes from the last notification of the
    app that is still in the history, and from the installed applications.
    """
    from ...models import NotificationSnapshot
    from ...servicios.notificaciones.notification_app import UNKNOWN_KEY, UNNAMED_APP, snapshot_app_key
    from ...widgets.notificaciones.notification_activate import resolve_notification_app_id

    last = {snapshot_app_key(item): item for item in snapshots}

    def row(key: str) -> dict[str, str]:
        sample = last.get(key) or NotificationSnapshot(
            id=0, app_name=key, summary="", body="", app_icon="", actions=(),
            urgency=1, timestamp=0, expire_timeout_ms=0, read=True,
        )
        application = None
        if key != UNKNOWN_KEY:
            application = applications.app_by_id(resolve_notification_app_id(sample, applications) or "")
        name = "" if sample.app_name in {UNNAMED_APP, key} else sample.app_name
        if not name:
            name = "Apps sin nombre" if key == UNKNOWN_KEY else application.name if application else key[:1].upper() + key[1:]
        return {"key": key, "name": name, "icon": (application.icon if application else "") or FALLBACK_ICON}

    def rows(keys: tuple[str, ...]) -> list[dict[str, str]]:
        return sorted((row(key) for key in keys), key=lambda item: item["name"].casefold())

    return {"muted": rows(muted), "blocked": rows(blocked)}


def serialize_notifications_snapshot(
    snapshots: tuple[Any, ...] | list[Any],
    *,
    paused: bool = False,
    muted_apps: Mapping[str, Any] | None = None,
    blocked_apps: Mapping[str, Any] | None = None,
    unread_count: int = 0,
    default_mode: str | None = None,
    exceptions: str | None = None,
) -> dict[str, Any]:
    """History + grouped buckets for the Qt notifications popup."""
    from ...widgets.notificaciones.notification_grouping import (
        group_notification_snapshots,
        parse_grouping_exceptions,
        snapshot_app_key,
    )

    active = [item for item in snapshots if not bool(getattr(item, "dismissed", False))]
    exception_set = parse_grouping_exceptions(exceptions)
    grouped = group_notification_snapshots(
        active,
        default_mode=default_mode,
        exceptions=exception_set,
    )
    groups: list[dict[str, Any]] = []
    for bucket in grouped:
        if not bucket:
            continue
        head = bucket[0]
        app_key = snapshot_app_key(head)
        groups.append(
            {
                "ids": [int(item.id) for item in bucket],
                "count": len(bucket),
                "app_key": app_key,
                "title": str(head.summary or head.app_name or "Notificación"),
                "app_name": str(head.app_name or ""),
                "unread": sum(1 for item in bucket if not item.read),
                "latest": serialize_notification(head),
                "items": [serialize_notification(item) for item in bucket],
            }
        )
    def _flag_map(raw: Mapping[str, Any] | tuple[Any, ...] | list[Any] | None) -> dict[str, bool]:
        if raw is None:
            return {}
        if isinstance(raw, Mapping):
            return {str(key): bool(value) for key, value in raw.items()}
        return {str(key): True for key in raw if key}

    muted = _flag_map(muted_apps)
    blocked = _flag_map(blocked_apps)
    return {
        "groups": groups,
        "count": len(active),
        "unread": int(unread_count),
        "paused": bool(paused),
        "muted_apps": muted,
        "blocked_apps": blocked,
    }
