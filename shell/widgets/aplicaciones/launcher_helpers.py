"""Pure helpers retained after the GTK AppLauncherWindow removal (Task 12)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass

from ...models import DesktopApplication


@dataclass(frozen=True)
class PopoverPageEntry:
    """Legacy menu entry shape kept for unit tests of launcher menu labels."""

    label: str
    callback: Callable[[], object]


def build_launcher_menu_entries(
    application: DesktopApplication,
    *,
    favorite: bool,
    pinned: bool,
    ignored: bool,
    on_open: Callable[[str], None],
    on_new_instance: Callable[[str], None],
    on_favorite_toggle: Callable[[str], None],
    on_pin_toggle: Callable[[str], None],
    on_ignore_toggle: Callable[[str], None],
    on_show_information: Callable[[DesktopApplication], object],
) -> tuple[tuple[str, Callable[[], None]] | PopoverPageEntry | None, ...]:
    favorite_label = "Quitar de favoritos" if favorite else "Marcar como favorito"
    pin_label = "Desfijar del dock" if pinned else "Fijar en dock"
    ignore_label = "No ignorar aplicación" if ignored else "Ignorar aplicación"
    return (
        ("Abrir", lambda: on_open(application.id)),
        ("Nueva instancia", lambda: on_new_instance(application.id)),
        None,
        (favorite_label, lambda: on_favorite_toggle(application.id)),
        (pin_label, lambda: on_pin_toggle(application.id)),
        (ignore_label, lambda: on_ignore_toggle(application.id)),
        None,
        PopoverPageEntry(
            "Información de la aplicación",
            lambda: on_show_information(application),
        ),
    )


def rebuilt_selection_index(
    previous_ids: tuple[str, ...],
    current_ids: tuple[str, ...],
    selected_id: str | None,
) -> int:
    if not current_ids:
        return -1
    if selected_id in current_ids:
        return current_ids.index(selected_id)
    if selected_id in previous_ids:
        return min(previous_ids.index(selected_id), len(current_ids) - 1)
    return 0


def duplicated_application_ids(
    applications: tuple[DesktopApplication, ...],
) -> frozenset[str]:
    normalized_names = {
        application.id: " ".join(application.name.casefold().split())
        for application in applications
    }
    name_counts = Counter(normalized_names.values())
    return frozenset(
        app_id
        for app_id, name in normalized_names.items()
        if name and name_counts[name] > 1
    )


def launcher_application_secondary_text(
    application: DesktopApplication,
    *,
    disambiguate: bool,
) -> str:
    parts = [application.comment] if application.comment else []
    if disambiguate:
        parts.append(f"ID: {application.id}")
    return " · ".join(parts)
