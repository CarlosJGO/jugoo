"""Which app a notification belongs to: the key for mute, block and grouping.

The same app must get the same key when a notification arrives, once it is
stored and after a restart. Nothing that changes between two notifications of
one app (title, body, cover art) may take part in it.
"""

from __future__ import annotations

from typing import Any

# Stored as the name of a sender that did not give one.
UNNAMED_APP = "Application"
UNKNOWN_KEY = "unknown"


def notification_app_key(*, app_name: str, app_icon: str = "", desktop_entry: str = "") -> str:
    """Return a stable, case-insensitive key for per-app notification settings."""
    name = str(app_name or "").strip()
    if name and name != UNNAMED_APP:
        return name.casefold()

    for candidate in (desktop_entry, app_icon):
        text = str(candidate or "").strip()
        # A path may be the picture of this one notification, not of the app.
        if not text or "/" in text:
            continue
        return text.removesuffix(".desktop").casefold()

    return UNKNOWN_KEY


def snapshot_app_key(snapshot: Any) -> str:
    return notification_app_key(
        app_name=snapshot.app_name,
        app_icon=snapshot.app_icon,
        desktop_entry=snapshot.desktop_entry,
    )
