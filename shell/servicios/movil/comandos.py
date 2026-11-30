"""Jugoo actions exposed to the phone through KDE Connect's *Run command* plugin.

kdeconnectd reads the command list from a per-device QSettings file::

    ~/.config/kdeconnect/<device_id>/kdeconnect_runcommand/config

    [General]
    commands="@ByteArray({\\"key\\":{\\"name\\":\\"…\\",\\"command\\":\\"…\\"}})"

Only entries whose key starts with ``jugoo_`` are owned here; commands the user
added from the KDE Connect settings are preserved.
"""

from __future__ import annotations

import json
import logging
import os
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path

RUNCOMMAND_PLUGIN = "kdeconnect_runcommand"
JUGOO_KEY_PREFIX = "jugoo_"

_COMMANDS_KEY = "commands"
_GENERAL_GROUP = "[General]"
_BYTEARRAY_PREFIX = "@ByteArray("

_LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class RemoteCommand:
    key: str
    name: str
    command: str


def jugoo_executable() -> str:
    """Absolute launcher path: kdeconnectd's PATH usually lacks ~/.local/bin."""
    found = shutil.which("jugoo")
    if found:
        return found
    local = Path.home() / ".local" / "bin" / "jugoo"
    return str(local) if local.exists() else "jugoo"


def default_remote_commands(executable: str | None = None) -> tuple[RemoteCommand, ...]:
    jugoo = shlex.quote(executable or jugoo_executable())

    def action(key: str, name: str, action_name: str) -> RemoteCommand:
        return RemoteCommand(f"{JUGOO_KEY_PREFIX}{key}", name, f"{jugoo} action {action_name}")

    return (
        action("lock", "Bloquear PC", "lock"),
        action("suspend", "Suspender PC", "suspend"),
        action("shutdown", "Apagar PC", "shutdown"),
        action("reboot", "Reiniciar PC", "reboot"),
        action("music_toggle", "Música: reproducir / pausar", "playStopMusic"),
        action("music_up", "Música: subir volumen", "musicVolumeUp"),
        action("music_down", "Música: bajar volumen", "musicVolumeDown"),
        action("music_mute", "Música: silenciar", "musicMuteToggle"),
    )


def runcommand_config_path(device_id: str, config_home: Path | None = None) -> Path:
    base = config_home or Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "kdeconnect" / device_id / RUNCOMMAND_PLUGIN / "config"


def sync_remote_commands(
    device_id: str,
    commands: tuple[RemoteCommand, ...],
    *,
    config_home: Path | None = None,
) -> bool:
    """Merge ``commands`` into the device config. Return True when the file changed."""
    path = runcommand_config_path(device_id, config_home)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        text = ""
    except OSError as error:
        _LOG.debug("runcommand config unreadable %s: %s", path, error)
        return False

    raw_value = _read_general_value(text, _COMMANDS_KEY)
    existing = parse_commands_value(raw_value) if raw_value is not None else {}
    if existing is None:
        # Unknown format: never clobber commands the user configured by hand.
        _LOG.warning("runcommand config not understood, leaving it untouched: %s", path)
        return False

    merged = {
        key: value
        for key, value in existing.items()
        if not str(key).startswith(JUGOO_KEY_PREFIX)
    }
    for command in commands:
        merged[command.key] = {"name": command.name, "command": command.command}
    if merged == existing:
        return False

    new_text = _write_general_value(text, _COMMANDS_KEY, format_commands_value(merged))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.tmp")
        tmp.write_text(new_text, encoding="utf-8")
        tmp.replace(path)
    except OSError as error:
        _LOG.debug("runcommand config write failed %s: %s", path, error)
        return False
    return True


def format_commands_value(commands: dict[str, dict[str, str]]) -> str:
    """QSettings-escaped ``@ByteArray(<json>)`` value, always quoted."""
    payload = json.dumps(commands, ensure_ascii=True, separators=(",", ":"))
    inner = f"{_BYTEARRAY_PREFIX}{payload})"
    return '"' + inner.replace("\\", "\\\\").replace('"', '\\"') + '"'


def parse_commands_value(raw: str) -> dict[str, dict[str, str]] | None:
    """Decode a QSettings ``commands`` value; None when it is not a JSON object."""
    value = _qsettings_unescape(raw.strip())
    if value.startswith(_BYTEARRAY_PREFIX) and value.endswith(")"):
        value = value[len(_BYTEARRAY_PREFIX):-1]
    if not value.strip():
        return {}
    try:
        decoded = json.loads(value)
    except ValueError:
        return None
    if not isinstance(decoded, dict):
        return None
    return decoded


def _qsettings_unescape(raw: str) -> str:
    if not raw.startswith('"'):
        return raw
    body = raw[1:-1] if raw.endswith('"') and len(raw) >= 2 else raw[1:]
    out: list[str] = []
    i = 0
    simple = {"\\": "\\", '"': '"', "n": "\n", "t": "\t", "r": "\r", "0": "\0"}
    while i < len(body):
        char = body[i]
        if char != "\\" or i + 1 >= len(body):
            out.append(char)
            i += 1
            continue
        nxt = body[i + 1]
        if nxt == "x":
            j = i + 2
            while j < len(body) and j < i + 6 and body[j] in "0123456789abcdefABCDEF":
                j += 1
            if j > i + 2:
                out.append(chr(int(body[i + 2:j], 16)))
                i = j
                continue
        out.append(simple.get(nxt, nxt))
        i += 2
    return "".join(out)


def _read_general_value(text: str, key: str) -> str | None:
    group = _GENERAL_GROUP
    current = _GENERAL_GROUP
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped
            continue
        if current != group or "=" not in stripped:
            continue
        name, value = stripped.split("=", 1)
        if name.strip() == key:
            return value.strip()
    return None


def _write_general_value(text: str, key: str, value: str) -> str:
    lines = text.splitlines()
    current = _GENERAL_GROUP
    general_index: int | None = None
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped
            if current == _GENERAL_GROUP:
                general_index = index
            continue
        if current == _GENERAL_GROUP and "=" in stripped:
            if stripped.split("=", 1)[0].strip() == key:
                lines[index] = f"{key}={value}"
                return "\n".join(lines) + "\n"
    entry = f"{key}={value}"
    if general_index is not None:
        lines.insert(general_index + 1, entry)
    else:
        lines = [_GENERAL_GROUP, entry, *([""] + lines if lines else [])]
    return "\n".join(lines) + "\n"
