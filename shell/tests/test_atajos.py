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
    assert 'hl.bind("SUPER + B", hl.dsp.exec_cmd("gtk-launch firefox"), { description = "Firefox" })' in lua
    assert ('hl.bind("SUPER + CONTROL + P", hl.dsp.exec_cmd("python3 \'/home/u/mi script.py\'"), '
            '{ description = "mi script.py" })') in lua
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


def test_catalog_lists_pages_in_menu_order():
    from shell.qt.bridge.serialize import serialize_settings_catalog
    from shell.settings.schema import CATEGORY_META, build_settings_catalog

    ids = [c["id"] for c in serialize_settings_catalog(build_settings_catalog(), {})["categories"]]
    assert ids == [category.value for category in CATEGORY_META] and "atajos" in ids


# ------------------------------------------------------------ descripciones

def test_descripcion_de_atajo_personalizado(store):
    from shell.servicios.atajos.manager import update_user_app_shortcut
    from shell.servicios.atajos.registry import merge_user_app_shortcuts

    item = add_user_app_shortcut(kind="command", command="kitty -e btop", mods=("SUPER", "ALT"), key="b",
                                 description="Monitor\tdel sistema\n", **store)
    assert item.description == "Monitor del sistema"
    lua = store["lua_path"].read_text()
    assert '{ description = "Monitor del sistema" }' in lua
    update_user_app_shortcut(item.id, kind="command", command="kitty -e btop", mods=("SUPER", "ALT"), key="b",
                             description="Ver procesos", **store)
    (loaded,) = load_user_app_shortcuts(store["path"])
    assert loaded.description == "Ver procesos"
    (entry,) = merge_user_app_shortcuts((), user_path=store["path"])
    assert entry.description == "Ver procesos"


def test_descripciones_de_base_cubren_y_se_expanden():
    from shell.servicios.atajos import descripciones as d

    base = d.base()
    assert base["SUPER+Q"].startswith("Cerrar la ventana")
    assert base["SUPER+CTRL+←"] == "Ir al espacio anterior del monitor"
    assert base["SUPER+0"] == "Ir al espacio de trabajo 10" and base["SUPER+3"] == "Ir al espacio de trabajo 3"
    assert d.categorias()["SUPER+3"] == "Navegación"
    assert d.firma("SUPER + period") == "SUPER+." and d.firma("SUPER + Return") == "SUPER+ENTER"


def test_prioridad_de_descripciones(tmp_path):
    from shell.servicios.atajos import descripciones as d
    from shell.servicios.atajos.hyprland import parse_hyprctl_binds, raw_bind_to_entry
    from shell.servicios.atajos.registry import describe_entries

    ruta = tmp_path / "propias.json"
    payload = [
        {"modmask": 64, "key": "Q", "dispatcher": "HL.Dispatcher(exec_cmd)", "arg": "3"},
        {"modmask": 64, "key": "Y", "dispatcher": "HL.Dispatcher(exec_cmd)", "arg": "4",
         "has_description": True, "description": "Lo que dice Hyprland"},
        {"modmask": 65, "key": "F12", "dispatcher": "HL.Dispatcher(focus)", "arg": "5"},
    ]
    entries = tuple(raw_bind_to_entry(b, index=i) for i, b in enumerate(parse_hyprctl_binds(payload)))
    d.guardar("SUPER+Q", "Mi descripción", ruta)
    q, y, f12 = describe_entries(entries, user=d.del_usuario(ruta))
    assert (q.description, q.custom_description) == ("Mi descripción", True)
    assert q.default_description.startswith("Cerrar la ventana") and q.category == "Ventanas"
    assert y.description == "Lo que dice Hyprland" and not y.custom_description
    assert f12.description == "Mover foco"  # sin entrada: la automática
    # Vacía o igual a la de base = quitar la propia.
    d.guardar("SUPER+Q", "", ruta)
    assert d.del_usuario(ruta) == {}
