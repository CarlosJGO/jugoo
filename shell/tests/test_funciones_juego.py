"""Interruptor «Funciones de juego»: Hyprland, panel de Steam y recarga semanal."""
import shutil
import subprocess
from pathlib import Path

import pytest

from shell import config
from shell.eventbus import EventBus
from shell.servicios.escritorio import juegos_hypr
from shell.settings.schema import GAMING_FEATURES_KEY, settings_by_key


def test_setting_is_on_by_default_in_games():
    definition = settings_by_key()[GAMING_FEATURES_KEY]
    assert definition.default is True and definition.config_attr == "GAMING_FEATURES_ENABLED"
    assert definition.category.value == "juegos"


def test_hypr_file_only_reloads_when_it_matters(tmp_path):
    path, reloads = tmp_path / "jugoo_juegos.lua", []
    reload = lambda: reloads.append(1)
    # Sin archivo Hyprland ya va como "encendido": se escribe sin recargar.
    assert juegos_hypr.sync(True, path=path, reload=reload) and reloads == []
    assert "enabled = true" in path.read_text()
    assert not juegos_hypr.sync(True, path=path, reload=reload)  # igual: nada
    assert juegos_hypr.sync(False, path=path, reload=reload) and reloads == [1]
    assert juegos_hypr.sync(True, path=path, reload=reload) and reloads == [1, 1]


@pytest.mark.skipif(not shutil.which("lua"), reason="sin lua")
@pytest.mark.parametrize("contents, expected", [(None, "true"), ("return { enabled = true }", "true"),
                                                ("return { enabled = false }", "false")])
def test_lua_module_reads_the_switch(tmp_path, contents, expected):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    module = Path(__file__).parents[2] / "packaging/hyprland/jugoo_gaming.lua"
    shutil.copy(module, config_dir / "jugoo_gaming.lua")
    if contents:
        (config_dir / "jugoo_juegos.lua").write_text(contents)
    script = ("hl = {window_rule = function() end}\n"
              f"package.path = '{tmp_path}/?.lua;' .. package.path\n"
              "print(require('config.jugoo_gaming').enabled)\n")
    result = subprocess.run(["lua", "-e", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == expected


class _Panel:
    def __init__(self):
        self.opened = self.closed = 0
        self.open = False

    def is_effectively_open(self):
        return self.open

    def open_panel(self):
        self.opened += 1
        self.open = True

    def close_panel(self):
        self.closed += 1
        self.open = False

    def set_snapshot(self, _snapshot):
        pass

    def dismiss_immediately(self):
        pass


def test_switch_blocks_panel_and_weekly_refresh(monkeypatch):
    from shell.controllers import steam as module

    synced = []
    monkeypatch.setattr(module.SteamController, "_sync_hyprland", staticmethod(lambda: synced.append(config.GAMING_FEATURES_ENABLED)))
    bus = EventBus()
    steam = type("S", (), {"snapshot": None, "refresh_async": lambda self: None})()
    controller = module.SteamController(bus, steam, None, close_other_overlays=lambda: None)
    panel, requests = _Panel(), []
    controller._panel = panel
    controller._insights.request = lambda *a: requests.append(1)
    try:
        monkeypatch.setattr(config, "GAMING_FEATURES_ENABLED", True)
        controller.toggle()
        controller._weekly_check()
        assert panel.opened == 1 and requests == [1]
        monkeypatch.setattr(config, "GAMING_FEATURES_ENABLED", False)
        bus.emit("settings_changed", {"key": GAMING_FEATURES_KEY, "value": False})
        assert not panel.open and synced == [False]  # se cierra y avisa a Hyprland
        controller.toggle()
        controller._weekly_check()
        assert panel.opened == 1 and requests == [1]
        bus.emit("settings_changed", {"key": "otra.cosa", "value": 1})
        assert synced == [False]
    finally:
        controller.close()


def test_bar_drops_gaming_workspace_when_off(monkeypatch):
    from unittest import mock

    from shell.servicios.escritorio.hyprland import HyprlandService

    service = HyprlandService(EventBus(), persistent_workspaces=None)
    service._configured_workspace_names = ("gaming", "special:scratch")
    payloads = {"clients": [], "workspaces": [], "activeworkspace": {"id": 1}, "activewindow": {}, "monitors": []}
    names = lambda: [w.name for w in service._refresh_full().workspaces]
    with mock.patch.object(service, "_json", side_effect=lambda command: payloads[command]):
        monkeypatch.setattr(config, "GAMING_FEATURES_ENABLED", True)
        assert names() == ["gaming", "special:scratch"]
        monkeypatch.setattr(config, "GAMING_FEATURES_ENABLED", False)
        assert names() == ["special:scratch"]
        # Si aun así tiene ventanas (Hyprland lo lista), se ve.
        payloads["workspaces"] = [{"id": -98, "name": "gaming", "windows": 1}]
        assert "gaming" in names()
