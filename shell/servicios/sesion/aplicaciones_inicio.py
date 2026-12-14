"""Startup applications: what Jugoo launches once when the session starts.

Stored in the ``general.aplicaciones_inicio_json`` setting as a JSON list::

    [{"type": "app", "id": "aidyc.desktop", "name": "AidyC", "icon": "aidyc", "enabled": true},
     {"type": "command", "command": "python3 '/home/u/bin/x.py'", "name": "x.py", "enabled": true}]

``app`` entries are launched like the launcher does (uwsm/gtk-launch); any
installed app — AidyC included — is just one more entry. ``command`` entries run
through ``/bin/sh``; :func:`command_for_file` turns a picked file into one.
"""

from __future__ import annotations

import json
import os
import shlex
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from . import claim_session

SETTING_KEY = "general.aplicaciones_inicio_json"
MAX_ENTRIES = 32

# Interpreters for files that are usually not marked executable.
_INTERPRETERS = {
    ".py": "python3",
    ".sh": "sh",
    ".bash": "bash",
    ".fish": "fish",
    ".js": "node",
    ".lua": "lua",
    ".rb": "ruby",
    ".pl": "perl",
}


@dataclass(frozen=True)
class StartupEntry:
    kind: str  # "app" | "command"
    target: str  # desktop id or shell command
    name: str
    enabled: bool = True


class _Launcher(Protocol):
    def launch(self, app_id: str) -> None: ...


def command_for_file(path: str | os.PathLike[str]) -> str:
    """Shell command that runs/opens ``path`` (scripts by extension, binaries directly)."""
    file = Path(path).expanduser()
    quoted = shlex.quote(str(file))
    interpreter = _INTERPRETERS.get(file.suffix.lower())
    if interpreter:
        return f"{interpreter} {quoted}"
    if file.suffix.lower() == ".desktop":
        return f"gtk-launch {shlex.quote(file.stem)}"
    if os.access(file, os.X_OK) and file.is_file():
        return quoted
    return f"xdg-open {quoted}"


def parse_entries(raw: Any) -> list[StartupEntry]:
    """Tolerant parser: bad rows are skipped, never raise."""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw or "[]")
        except json.JSONDecodeError:
            return []
    if not isinstance(raw, list):
        return []
    entries: list[StartupEntry] = []
    for item in raw[:MAX_ENTRIES]:
        if not isinstance(item, dict):
            continue
        kind = str(item.get("type") or "app")
        target = str(item.get("id" if kind == "app" else "command") or "").strip()
        if kind not in {"app", "command"} or not target:
            continue
        entries.append(
            StartupEntry(
                kind=kind,
                target=target,
                name=str(item.get("name") or target),
                enabled=bool(item.get("enabled", True)),
            )
        )
    return entries


def launch_entries(entries: list[StartupEntry], applications: _Launcher, run_command) -> int:
    launched = 0
    for entry in entries:
        if not entry.enabled:
            continue
        try:
            if entry.kind == "app":
                applications.launch(entry.target)
            else:
                run_command(entry.target)
            launched += 1
        except Exception as error:  # noqa: BLE001 - one bad entry must not stop the rest
            print(f"shell: aplicaciones de inicio: {entry.name}: {error}")
    return launched


def launch_startup_apps_once(raw: Any, applications: _Launcher, run_command) -> int:
    """Launch enabled entries the first time per session (not on ``shellr``)."""
    if not claim_session("aplicaciones-inicio"):
        return 0
    return launch_entries(parse_entries(raw), applications, run_command)
