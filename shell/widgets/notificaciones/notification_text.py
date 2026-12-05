"""Plain-text presentation helpers shared by the Qt notification views."""
from __future__ import annotations

from ...models import NotificationSnapshot


def format_whisper_chip_text(snapshot: NotificationSnapshot) -> tuple[str, str]:
    """Return ``(title, message_snippet)`` for the compact HUD chip.

    Title is summary/app; message is a collapsed body preview when it adds
    information beyond the title.
    """
    summary = " ".join((snapshot.summary or "").split())
    body = " ".join((snapshot.body or "").split())
    app = " ".join((snapshot.app_name or "").split())
    title = summary or app or "Notificación"
    if not body:
        return title, ""
    if body.casefold() == title.casefold():
        return title, ""
    if summary and body.casefold().startswith(summary.casefold()):
        # Body already carries the summary (e.g. "Alice: hola") — show body as message.
        return (app or title), body
    return title, body
