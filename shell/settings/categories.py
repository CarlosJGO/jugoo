"""Settings category ordering helpers (UI-toolkit agnostic)."""

from __future__ import annotations

from .manager import SettingsManager
from .schema import CategoryId

SEARCH_DESTINATION = "__search__"


def ordered_categories(manager: SettingsManager) -> tuple[CategoryId, ...]:
    return (CategoryId.GENERAL,) + tuple(
        category
        for category in manager.categories_present()
        if category is not CategoryId.GENERAL
    )
