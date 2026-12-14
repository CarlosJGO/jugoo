"""Atajos personalizados: store, Lua generation, conflicts and bridge."""
import json

import pytest

from shell.qt.bridge.protocol import BridgeError, validate_message
from shell.servicios.atajos import hypr_sync
from shell.servicios.atajos.labels import classify_bind
from shell.servicios.atajos.manager import (
    UserAppShortcutError,
    add_user_app_shortcut,
    remove_user_app_shortcut,
    update_user_app_shortcut,
)
from shell.servicios.atajos.user_apps import load_user_app_shortcuts


@pytest.fixture
def store(tmp_path):
    kwargs = {"path": tmp_path / "s.json", "lua_path": tmp_path / "hypr/config/jugoo_atajos.lua",
              "reload": False, "live_chords": lambda: ()}
    return kwargs


def test_add_app_file_and_command_write_lua(store):
    add_user_app_shortcut(kind="app", app_id="firefox", app_name="Firefox", mods=("SUPER",), key="b", **store)
    add_user_app_shortcut(kind="file", command="python3 '/home/u/mi script.py'", app_name="mi script.py",
                          mods=("SUPER", "CTRL"), key="p", **store)
    add_user_app_shortcut(kind="command", command='notify-send "hola"', mods=("SUPER", "ALT"), key="F5", **store)
    items = load_user_app_shortcuts(store["path"])
    assert [i.kind for i in items] == ["app", "file", "command"]
    assert items[0].app_id == "firefox" and items[0].key == "B"
    lua = store["lua_path"].read_text()
    assert 'hl.bind("SUPER + B", hl.dsp.exec_cmd("gtk-launch firefox"))' in lua
    assert 'hl.bind("SUPER + CONTROL + P", hl.dsp.exec_cmd("python3 \'/home/u/mi script.py\'"))' in lua
    assert 'hl.dsp.exec_cmd("notify-send \\"hola\\"")' in lua


def test_legacy_fork_entries_still_load(tmp_path):
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"version": 1, "shortcuts": [
        {"id": "a1", "app_id": "kitty", "app_name": "kitty", "mods": ["SUPER"], "key": "K"}]}))
    (item,) = load_user_app_shortcuts(path)
    assert item.kind == "app" and item.exec_command == "gtk-launch kitty"


def test_rejects_protected_duplicate_live_conflict_and_newlines(store):
    with pytest.raises(UserAppShortcutError, match="reservada"):
        add_user_app_shortcut(app_id="kitty", mods=("SUPER",), key="Q", **store)
    add_user_app_shortcut(app_id="kitty", mods=("SUPER",), key="T", **store)
    with pytest.raises(UserAppShortcutError, match="Ya tienes"):
        add_user_app_shortcut(app_id="foot", mods=("SUPER",), key="T", **store)
    with pytest.raises(UserAppShortcutError, match="Conflicto"):
        add_user_app_shortcut(app_id="foot", mods=("SUPER",), key="R",
                              **(store | {"live_chords": lambda: (("SUPER + R", "Lanzador"),)}))
    with pytest.raises(UserAppShortcutError, match="saltos"):
        add_user_app_shortcut(kind="command", command="a\nrm -rf ~", mods=("SUPER",), key="Y", **store)
    with pytest.raises(UserAppShortcutError, match="SUPER"):
        add_user_app_shortcut(app_id="foot", mods=("CTRL",), key="Y", **store)


def test_update_keeps_own_chord_and_remove_rewrites_lua(store):
    item = add_user_app_shortcut(app_id="kitty", mods=("SUPER",), key="T", **store)
    # The live bind for SUPER+T is our own generated one: not a conflict.
    own = store | {"live_chords": lambda: (("SUPER + T", "Ejecutar comando"),)}
    update_user_app_shortcut(item.id, kind="command", command="kitty -e btop", mods=("SUPER",), key="T", **own)
    assert "kitty -e btop" in store["lua_path"].read_text()
    kwargs = {k: store[k] for k in ("path", "lua_path", "reload")}
    assert remove_user_app_shortcut(item.id, **kwargs)
    assert "hl.bind" not in store["lua_path"].read_text()


def test_lua_string_rejects_control_characters():
    with pytest.raises(ValueError):
        hypr_sync.lua_string("a\rb")


def test_lua_dispatchers_get_readable_labels():
    assert classify_bind("HL.Dispatcher(focus)", "41")[0] == "Mover foco"
    assert classify_bind("HL.Dispatcher(exec_cmd)", "13")[0] == "Ejecutar comando"
    assert classify_bind("function: 0x55", "")[0] == "Función de la configuración"


def _msg(op, payload):
    return {"type": "request", "id": "1", "op": op, "payload": payload}


def test_bridge_validates_shortcut_ops():
    validate_message(_msg("shortcuts.snapshot", {}))
    validate_message(_msg("shortcuts.add", {"kind": "file", "command": "sh x.sh", "mods": "SUPER", "key": "X"}))
    with pytest.raises(BridgeError):
        validate_message(_msg("shortcuts.add", {"kind": "rm", "mods": "SUPER", "key": "X"}))
    with pytest.raises(BridgeError):
        validate_message(_msg("shortcuts.remove", {"id": 3}))


def test_catalog_lists_atajos_before_avanzado():
    from shell.qt.bridge.serialize import serialize_settings_catalog
    from shell.settings.schema import build_settings_catalog

    ids = [c["id"] for c in serialize_settings_catalog(build_settings_catalog(), {})["categories"]]
    assert ids.index("atajos") == ids.index("avanzado") - 1
