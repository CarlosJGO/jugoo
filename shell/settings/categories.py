"""Settings category ordering helpers (UI-toolkit agnostic)."""

from __future__ import annotations

from .manager import SettingsManager
from .schema import CATEGORY_META, CategoryId

SEARCH_DESTINATION = "__search__"


def ordered_categories(manager: SettingsManager) -> tuple[CategoryId, ...]:
    present = set(manager.categories_present())
    return tuple(category for category in CATEGORY_META if category in present)
