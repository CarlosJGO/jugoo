"""High-level API for managing user shortcuts (apps, files and commands)."""

from __future__ import annotations

from pathlib import Path

from ...models import normalize_desktop_id
from .hypr_sync import sync_user_app_shortcuts_to_hypr
from .hyprland import (
    fetch_hyprctl_binds_json,
    parse_hyprctl_binds,
    raw_bind_to_entry,
)
from .keys import keys_signature
from .user_apps import (
    KINDS,
    PROTECTED_KEY_SIGNATURES,
    UserAppShortcut,
    clean_description,
    load_user_app_shortcuts,
    new_shortcut_id,
    normalize_hypr_key,
    normalize_mods,
    save_user_app_shortcuts,
    validate_chord,
)


class UserAppShortcutError(ValueError):
    """Validation / conflict error for the manager UI."""


def list_user_app_shortcuts(path: Path | None = None) -> tuple[UserAppShortcut, ...]:
    return load_user_app_shortcuts(path)


def _build(
    ident: str,
    *,
    kind: str,
    app_id: str,
    app_name: str,
    command: str,
    mods: tuple[str, ...],
    key: str,
    description: str = "",
) -> UserAppShortcut:
    kind = kind if kind in KINDS else "app"
    app_id = normalize_desktop_id(app_id) if kind == "app" else ""
    command = command.strip() if kind != "app" else ""
    return UserAppShortcut(
        id=ident,
        app_id=app_id,
        app_name=(app_name or app_id or command).strip(),
        mods=normalize_mods(mods),
        key=normalize_hypr_key(key),
        kind=kind,
        command=command,
        description=clean_description(description),
    )


def add_user_app_shortcut(
    *,
    mods: tuple[str, ...],
    key: str,
    kind: str = "app",
    app_id: str = "",
    app_name: str = "",
    command: str = "",
    description: str = "",
    path: Path | None = None,
    lua_path: Path | None = None,
    sync: bool = True,
    reload: bool = True,
    live_chords=None,
) -> UserAppShortcut:
    shortcut = _build(new_shortcut_id(), kind=kind, app_id=app_id, app_name=app_name,
                      command=command, mods=mods, key=key, description=description)
    _assert_valid(shortcut)
    current = list(load_user_app_shortcuts(path))
    _assert_no_conflict(shortcut, current, ignore_id=None, live_chords=live_chords)
    current.append(shortcut)
    save_user_app_shortcuts(tuple(current), path)
    if sync:
        sync_user_app_shortcuts_to_hypr(tuple(current), lua_path=lua_path, reload=reload)
    return shortcut


def update_user_app_shortcut(
    shortcut_id: str,
    *,
    mods: tuple[str, ...],
    key: str,
    kind: str = "app",
    app_id: str = "",
    app_name: str = "",
    command: str = "",
    description: str = "",
    path: Path | None = None,
    lua_path: Path | None = None,
    sync: bool = True,
    reload: bool = True,
    live_chords=None,
) -> UserAppShortcut:
    current = list(load_user_app_shortcuts(path))
    index = next((i for i, item in enumerate(current) if item.id == shortcut_id), -1)
    if index < 0:
        raise UserAppShortcutError("Atajo no encontrado.")
    updated = _build(shortcut_id, kind=kind, app_id=app_id, app_name=app_name,
                     command=command, mods=mods, key=key, description=description)
    _assert_valid(updated)
    _assert_no_conflict(updated, current, ignore_id=shortcut_id, live_chords=live_chords)
    current[index] = updated
    save_user_app_shortcuts(tuple(current), path)
    if sync:
        sync_user_app_shortcuts_to_hypr(tuple(current), lua_path=lua_path, reload=reload)
    return updated


def remove_user_app_shortcut(
    shortcut_id: str,
    *,
    path: Path | None = None,
    lua_path: Path | None = None,
    sync: bool = True,
    reload: bool = True,
) -> bool:
    current = list(load_user_app_shortcuts(path))
    next_items = tuple(item for item in current if item.id != shortcut_id)
    if len(next_items) == len(current):
        return False
    save_user_app_shortcuts(next_items, path)
    if sync:
        sync_user_app_shortcuts_to_hypr(next_items, lua_path=lua_path, reload=reload)
    return True


def _assert_valid(shortcut: UserAppShortcut) -> None:
    if shortcut.kind == "app" and not shortcut.app_id:
        raise UserAppShortcutError("Selecciona una aplicación.")
    if shortcut.kind != "app" and not shortcut.command:
        raise UserAppShortcutError("Elige un archivo o escribe un comando.")
    if any(ord(char) < 32 for char in shortcut.command):
        raise UserAppShortcutError("El comando no puede tener saltos de línea.")
    error = validate_chord(shortcut.mods, shortcut.key)
    if error:
        raise UserAppShortcutError(error)


def _assert_no_conflict(
    shortcut: UserAppShortcut,
    existing: list[UserAppShortcut],
    *,
    ignore_id: str | None,
    live_chords=None,
) -> None:
    signature = shortcut.signature
    if signature in PROTECTED_KEY_SIGNATURES:
        raise UserAppShortcutError(
            f"La combinación {shortcut.keys_display} está reservada por el sistema."
        )
    managed = [item for item in existing if not (ignore_id and item.id == ignore_id)]
    for item in managed:
        if item.signature == signature:
            raise UserAppShortcutError(f"Ya tienes un atajo en {shortcut.keys_display}.")

    # Chords Jugoo already owns (this list, including the one being edited)
    # are rewritten on sync, so they never count as conflicts.
    owned = {item.signature for item in existing}
    chords = live_chords() if live_chords is not None else _live_hypr_chords()
    for keys, description in chords:
        other = keys_signature(keys)
        if other == signature and other not in owned:
            raise UserAppShortcutError(f"Conflicto con un atajo existente: {keys} ({description}).")


def _live_hypr_chords() -> tuple[tuple[str, str], ...]:
    payload = fetch_hyprctl_binds_json()
    if payload is None:
        return ()
    result: list[tuple[str, str]] = []
    for index, bind in enumerate(parse_hyprctl_binds(payload)):
        entry = raw_bind_to_entry(bind, index=index)
        if entry is not None:
            result.append((entry.keys, entry.description))
    return tuple(result)
