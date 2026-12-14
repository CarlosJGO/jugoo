"""Startup applications: parsing, file→command and once-per-session launch."""

from __future__ import annotations

import json
import os

from shell.servicios.sesion import aplicaciones_inicio as inicio
from shell.settings.schema import settings_by_key


def test_command_for_file_picks_interpreter_or_runs_binary(tmp_path):
    script = tmp_path / "mi script.py"
    script.write_text("print(1)")
    assert inicio.command_for_file(script) == f"python3 '{script}'"
    binary = tmp_path / "tool"
    binary.write_text("#!/bin/sh\n")
    binary.chmod(0o755)
    assert inicio.command_for_file(binary) == str(binary)
    document = tmp_path / "notas.pdf"
    document.write_text("")
    assert inicio.command_for_file(document).startswith("xdg-open ")


def test_parse_entries_skips_bad_rows():
    raw = json.dumps([
        {"type": "app", "id": "aidyc.desktop", "name": "AidyC"},
        {"type": "command", "command": "kitty", "enabled": False},
        {"type": "app"},  # no id
        {"type": "weird", "id": "x"},
        "garbage",
    ])
    entries = inicio.parse_entries(raw)
    assert [(e.kind, e.target, e.enabled) for e in entries] == [
        ("app", "aidyc.desktop", True),
        ("command", "kitty", False),
    ]
    assert inicio.parse_entries("not json") == []


def test_launches_enabled_entries_once_per_session(monkeypatch, tmp_path):
    monkeypatch.setattr("shell.servicios.sesion.xdg_runtime_dir", lambda: tmp_path)
    launched, commands = [], []

    class Apps:
        def launch(self, app_id):
            launched.append(app_id)

    raw = [{"type": "app", "id": "aidyc.desktop"},
           {"type": "command", "command": "python3 x.py"},
           {"type": "app", "id": "off.desktop", "enabled": False}]
    assert inicio.launch_startup_apps_once(raw, Apps(), commands.append) == 2
    assert launched == ["aidyc.desktop"] and commands == ["python3 x.py"]
    assert inicio.launch_startup_apps_once(raw, Apps(), commands.append) == 0  # shellr


def test_one_failing_entry_does_not_stop_the_rest():
    class Apps:
        def launch(self, app_id):
            raise RuntimeError("boom")

    commands = []
    entries = inicio.parse_entries([{"type": "app", "id": "a"}, {"type": "command", "command": "b"}])
    assert inicio.launch_entries(entries, Apps(), commands.append) == 1
    assert commands == ["b"]


def test_setting_is_registered_in_general():
    definition = settings_by_key()["general.aplicaciones_inicio_json"]
    assert definition.category.value == "general" and definition.default == "[]"
