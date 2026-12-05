from pathlib import Path
import subprocess

from shell import icons
from shell.models import Window
from shell.servicios.steam.window_identity import game_icon, window_appid


def proc(root, pid, parent, env, started='123'):
    folder = root / str(pid)
    folder.mkdir(exist_ok=True)
    # stat fields 3..22, with a process name that contains spaces/parens.
    fields = ['S', str(parent)] + ['0'] * 17 + [started]
    (folder / 'stat').write_text(f'{pid} (game (proton)) ' + ' '.join(fields))
    (folder / 'environ').write_bytes(env)


def test_steam_class_resolves_game_art_instead_of_fuzzy_steam(tmp_path, monkeypatch):
    root = tmp_path / 'steam'
    image = root / 'appcache/librarycache/620' / ('a' * 40 + '.jpg')
    image.parent.mkdir(parents=True);image.touch()
    from shell.servicios.steam import window_identity
    monkeypatch.setattr(window_identity, 'steam_root_candidates', lambda: [root])
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path))
    desktop = tmp_path / 'applications';desktop.mkdir()
    (desktop / 'steam.desktop').write_text('[Desktop Entry]\nName=Steam\nIcon=steam\n')
    monkeypatch.setattr(icons, '_resolver', icons.DesktopIconResolver([desktop]))
    app = icons.application_for_window(Window('0x1','steam_app_620','Portal 2',1))
    assert app.icon == str(image)
    assert app.name == 'Portal 2'
    assert icons.application_for_window(Window('0x2','steam','Steam',1)).icon == 'steam'


def test_bad_class_uses_process_appid_and_parent_and_handles_pid_reuse(tmp_path):
    proc(tmp_path, 200, 100, b'SteamAppId=620\0')
    proc(tmp_path, 201, 200, b'OTHER=ignored\0')
    window = Window('0x1','game.exe','Game',1,pid=201)
    assert window_appid(window,tmp_path) == '620'
    proc(tmp_path, 200, 100, b'SteamAppId=400\0',started='456')
    assert window_appid(window,tmp_path) == '400'
    assert window_appid(Window('0x1','steam','Steam',1,pid=201),tmp_path) == ''
    assert window_appid(Window('0x1','game.exe','Game',1,pid=999),tmp_path) == ''


def test_local_icon_priority_and_no_art_fallback(tmp_path):
    art = tmp_path / 'icons/hicolor/32x32/apps/steam_icon_620.png'
    art.parent.mkdir(parents=True);art.touch()
    assert game_icon('620', roots=[], data_home=tmp_path) == str(art)
    assert game_icon('999', roots=[], data_home=tmp_path) == 'applications-games-symbolic'


def test_manual_game_override_marks_before_moving_and_is_idempotent():
    result = subprocess.run(['lua','-'], input='''
local calls = {}
local w = { address = "0x123", mapped = true, tags = {} }
local function dispatcher(kind)
    return function(args) return {kind = kind, args = args} end
end
hl = {
    get_active_window = function() return w end,
    dispatch = function(call) table.insert(calls, call) end,
    window_rule = function() end,
    dsp = { window = {} },
}
for _, kind in ipairs({"tag", "set_prop", "move", "fullscreen_state"}) do
    hl.dsp.window[kind] = dispatcher(kind)
end
local module = dofile("packaging/hyprland/jugoo_gaming.lua")
assert(not module.is_game(w))
module.mark_active()
assert(calls[1].kind == "tag" and calls[1].args.tag == "+jugoo-game")
assert(calls[4].kind == "move" and calls[4].args.workspace == "name:gaming")
assert(calls[4].args.follow == true)
assert(calls[5].args.internal == 2 and calls[5].args.client == 2)
w.tags = {"other", "jugoo-game"};assert(module.is_game(w))
w.tags = "other, jugoo-game*";assert(module.is_game(w))
module.mark_active();assert(calls[6].args.tag == "+jugoo-game")
w = nil;module.mark_active();assert(#calls == 10)
''', text=True, capture_output=True)
    assert result.returncode == 0, result.stderr


def test_manually_marked_unknown_window_has_game_icon():
    from shell.servicios.escritorio.hyprland import HyprlandService
    raw = {'address': '0xtest', 'class': 'not-a-desktop-app-9876', 'title': 'Game',
           'tags': ['jugoo-game'], 'workspace': {'id': 7, 'name': 'gaming'}}
    window = HyprlandService._window(raw)
    assert window.is_game
    assert window.icon == 'applications-games-symbolic'
    assert HyprlandService._active_window(raw).icon == window.icon
