"""User-managed shortcuts (JSON source of truth in ``$XDG_DATA_HOME``).

Each shortcut launches an installed app (``kind="app"``, via ``gtk-launch``), a
file (``kind="file"``: script/binary, see ``command_for_file``) or a command
(``kind="command"``). They are written to a generated Hyprland Lua file (see
``hypr_sync``) that lives outside any repo. Entries saved by older Jugoo builds
(only ``app_id``) still load as ``kind="app"``.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from ...models import normalize_desktop_id
from ...runtime_paths import user_app_shortcuts_path
from .keys import format_conf_keys, keys_signature

_STORE_VERSION = 1
_MAX_SHORTCUTS = 64
_VALID_MODS = frozenset({"SUPER", "CTRL", "ALT", "SHIFT"})
KINDS = ("app", "file", "command")
# Hyprland conf key token (letters, digits, named keys).
_KEY_TOKEN_RE = re.compile(r"^[A-Za-z0-9_]+$|^[0-9]$|^Return$|^Space$|^Escape$|^Tab$|^period$|^comma$")

# System / Jugoo-critical chords that the manager must never overwrite.
PROTECTED_KEY_SIGNATURES: frozenset[str] = frozenset(
    {
        *(f"SUPER+{n}" for n in range(1, 10)),
        *(f"SUPER+SHIFT+{n}" for n in range(1, 10)),
        "SUPER+F",
        "SUPER+SHIFT+F",
        "SUPER+J",
        "SUPER+SHIFT+J",  # restart the Jugoo shell
        "SUPER+K",
        "SUPER+Q",
        "SUPER+SHIFT+Q",
        "SUPER+W",
        "SUPER+SPACE",
        "SUPER+ENTER",
        "SUPER+E",  # existing file manager bind in the stock conf
        "F1",  # music volume down
        "F2",  # music volume up
        "F3",  # music mute toggle
        "SUPER+F10",  # play/pause music
        "SUPER+SHIFT+F10",  # media popup
    }
)


@dataclass(frozen=True, slots=True)
class UserAppShortcut:
    """One user-defined keybind (app, file or command)."""

    id: str
    app_id: str  # desktop id for kind="app"; "" otherwise
    app_name: str  # display name
    mods: tuple[str, ...]
    key: str  # Hyprland key token (e.g. B, Return, Space)
    kind: str = "app"
    command: str = ""  # shell command for kind="file"/"command"
    description: str = ""  # qué hace, escrito por el usuario (opcional)

    @property
    def target_label(self) -> str:
        return self.app_id if self.kind == "app" else self.command

    @property
    def exec_command(self) -> str:
        """What Hyprland runs (through /bin/sh) when the chord is pressed."""
        if self.kind == "app":
            return f"gtk-launch {normalize_desktop_id(self.app_id)}"
        return self.command

    @property
    def keys_display(self) -> str:
        return format_conf_keys(" ".join(self.mods), self.key)

    @property
    def signature(self) -> str:
        return keys_signature(self.keys_display)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "kind": self.kind,
            "app_id": self.app_id,
            "app_name": self.app_name,
            "command": self.command,
            "mods": list(self.mods),
            "key": self.key,
            "description": self.description,
        }

    def lua_chord(self) -> str:
        """Hyprland Lua chord, e.g. ``SUPER + ALT + B``."""
        names = {"CTRL": "CONTROL"}  # spelling used across the Lua config
        return " + ".join((*(names.get(mod, mod) for mod in self.mods), self.key))


def new_shortcut_id() -> str:
    return uuid.uuid4().hex[:12]


def normalize_mods(mods: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    order = {"SUPER": 0, "CTRL": 1, "ALT": 2, "SHIFT": 3}
    cleaned: list[str] = []
    for item in mods:
        token = str(item or "").strip().upper()
        if token in {"MOD", "MOD4", "WIN", "META"}:
            token = "SUPER"
        elif token in {"CONTROL", "CTL"}:
            token = "CTRL"
        elif token in {"MOD1"}:
            token = "ALT"
        if token in _VALID_MODS and token not in cleaned:
            cleaned.append(token)
    return tuple(sorted(cleaned, key=lambda item: order.get(item, 50)))


def normalize_hypr_key(key: str) -> str:
    raw = (key or "").strip()
    if not raw:
        return ""
    lower = raw.casefold()
    aliases = {
        "enter": "Return",
        "return": "Return",
        "space": "Space",
        "esc": "Escape",
        "escape": "Escape",
        "tab": "Tab",
        ".": "period",
        ",": "comma",
    }
    if lower in aliases:
        return aliases[lower]
    if len(raw) == 1 and raw.isalnum():
        return raw.upper()
    if lower.startswith("f") and lower[1:].isdigit():
        return raw.upper()
    return raw


def shortcut_from_dict(raw: object) -> UserAppShortcut | None:
    if not isinstance(raw, dict):
        return None
    ident = str(raw.get("id") or "").strip()
    kind = str(raw.get("kind") or "app")
    app_id = normalize_desktop_id(str(raw.get("app_id") or "")) if kind == "app" else ""
    command = str(raw.get("command") or "").strip() if kind != "app" else ""
    app_name = str(raw.get("app_name") or "").strip() or app_id or command
    mods = normalize_mods(tuple(raw.get("mods") or ()))
    key = normalize_hypr_key(str(raw.get("key") or ""))
    description = clean_description(str(raw.get("description") or ""))
    if kind not in KINDS or not ident or not mods or not key:
        return None
    if not (app_id if kind == "app" else command) or "\n" in command:
        return None
    if not _KEY_TOKEN_RE.match(key) and len(key) != 1:
        # Allow single printable keys already normalized.
        if not (len(key) == 1 and key.isprintable()):
            return None
    return UserAppShortcut(
        id=ident,
        app_id=app_id,
        app_name=app_name,
        mods=mods,
        key=key,
        kind=kind,
        command=command,
        description=description,
    )


def clean_description(text: str) -> str:
    """Una línea, sin caracteres de control, como mucho 160 caracteres."""
    return " ".join("".join(c if ord(c) >= 32 else " " for c in text).split())[:160]


def load_user_app_shortcuts(path: Path | None = None) -> tuple[UserAppShortcut, ...]:
    store = path if path is not None else user_app_shortcuts_path()
    try:
        text = store.read_text(encoding="utf-8")
    except OSError:
        return ()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return ()
    if not isinstance(payload, dict):
        return ()
    items = payload.get("shortcuts")
    if not isinstance(items, list):
        return ()
    result: list[UserAppShortcut] = []
    seen: set[str] = set()
    for raw in items:
        shortcut = shortcut_from_dict(raw)
        if shortcut is None or shortcut.id in seen:
            continue
        seen.add(shortcut.id)
        result.append(shortcut)
        if len(result) >= _MAX_SHORTCUTS:
            break
    return tuple(result)


def save_user_app_shortcuts(
    shortcuts: tuple[UserAppShortcut, ...],
    path: Path | None = None,
) -> None:
    store = path if path is not None else user_app_shortcuts_path()
    store.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": _STORE_VERSION,
        "shortcuts": [item.to_dict() for item in shortcuts[:_MAX_SHORTCUTS]],
    }
    tmp = store.with_suffix(store.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(store)


def is_protected_signature(signature: str) -> bool:
    return keys_signature(signature) in PROTECTED_KEY_SIGNATURES or (
        signature.replace(" ", "") in PROTECTED_KEY_SIGNATURES
    )


def validate_chord(mods: tuple[str, ...], key: str) -> str | None:
    """Return an error message or ``None`` if the chord is usable."""
    normalized_mods = normalize_mods(mods)
    normalized_key = normalize_hypr_key(key)
    if not normalized_mods:
        return "Se requiere al menos un modificador (p. ej. SUPER)."
    if not normalized_key:
        return "Se requiere una tecla."
    if SUPER_REQUIRED and "SUPER" not in normalized_mods:
        return "Los atajos personalizados deben incluir SUPER."
    display = format_conf_keys(" ".join(normalized_mods), normalized_key)
    signature = keys_signature(display)
    if signature in PROTECTED_KEY_SIGNATURES:
        return f"La combinación {display} está reservada por el sistema."
    return None


# App shortcuts always require SUPER to avoid clobbering plain typing.
SUPER_REQUIRED = True


def occupied_signatures_from_hypr(
    entries_keys: tuple[str, ...],
    *,
    ignore_signatures: frozenset[str] = frozenset(),
) -> set[str]:
    occupied: set[str] = set()
    for keys in entries_keys:
        signature = keys_signature(keys)
        if signature and signature not in ignore_signatures:
            occupied.add(signature)
    return occupied
