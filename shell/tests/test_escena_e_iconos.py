"""La escena del tema Space y los iconos propios de Jugoo."""
import os
from types import SimpleNamespace as NS

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import cairo
import pytest

from shell.ui.escenas.space import Escena as SpaceScene, _METEOR_PERIOD

THEME = NS(colors=NS(background='#04060E', primary='#7C8CFF', accent='#D946EF'), animation=NS(enabled=True))
STILL = NS(colors=THEME.colors, animation=NS(enabled=False))


def frame(scene, elapsed, theme=THEME, scale=1):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, scene.width * scale, scene.height * scale)
    cr = cairo.Context(surface)
    cr.scale(scale, scale)
    scene.paint(cr, theme, elapsed)
    surface.flush()
    return bytes(surface.get_data())


def test_same_size_and_time_always_show_the_same_sky():
    assert frame(SpaceScene(600, 55), 9000) == frame(SpaceScene(600, 55), 9000)


def test_scene_moves_and_stays_still_without_animations():
    scene = SpaceScene(600, 55)
    assert frame(scene, 0) != frame(scene, 60_000)
    assert frame(scene, 0, STILL) == frame(scene, 60_000, STILL)


def test_the_bar_has_planets_and_asteroids_and_tiny_windows_do_not():
    bar = SpaceScene(1366, 55)
    assert 'anillado' in [planet.kind for planet in bar.planets] and bar.asteroids
    assert not SpaceScene(100, 20).planets and not SpaceScene(100, 20).asteroids
    frame(SpaceScene(1, 1), 0)


def test_bodies_leave_one_side_and_come_back_hidden_on_the_other():
    for body in SpaceScene(1366, 55).planets + SpaceScene(1366, 55).asteroids:
        places = [body.place(t / 5, 1366)[0] for t in range(0, 6000)]
        assert min(places) >= -body.reach and max(places) <= 1366 + body.reach
        jumps = [(a, b) for a, b in zip(places, places[1:]) if abs(b - a) > 100]
        # Salta solo cuando está fuera de la vista por ambos lados.
        assert all(min(pair) < 0 and max(pair) > 1366 for pair in jumps), body


def test_meteors_are_brief_and_ask_for_every_frame():
    scene = SpaceScene(1366, 55)
    lively = [t for t in range(0, int(_METEOR_PERIOD * 1000), 48) if scene.lively(t)]
    assert 0 < len(lively) * 48 < 1100


def test_canvases_are_kept_between_frames_and_released():
    scene = SpaceScene(600, 400)
    first = frame(scene, 0)
    canvas = scene._backdrop
    frame(scene, 5000)
    assert scene._backdrop is canvas
    frame(scene, 0, scale=2)
    assert scene._backdrop is not canvas
    scene.release()
    assert scene._backdrop is None and not scene._sprites
    assert frame(scene, 0) == first


@pytest.fixture(scope='module')
def provider():
    from PyQt6.QtGui import QGuiApplication
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    app = QGuiApplication.instance() or QGuiApplication([])
    yield ThemeIconProvider()
    del app


def test_own_icons_draw_in_two_tones_of_the_theme_color(provider):
    from PyQt6.QtCore import QSize
    from shell.qt.runtime.icons_provider import OWN_ICONS
    names = sorted(path.stem for path in OWN_ICONS.glob('*.svg'))
    assert names
    for name in names:
        image = provider.requestPixmap(name + '?tint=%23ff0000', QSize(24, 24))[0].toImage()
        solid = [image.pixelColor(x, y) for x in range(24) for y in range(24) if image.pixelColor(x, y).alpha() > 90]
        assert solid, name
        assert all(color.red() > 240 and color.green() < 12 for color in solid), name


def test_every_state_of_the_bar_has_its_own_icon():
    from shell.qt.runtime.icons_provider import own_icon
    from shell.servicios.bluetooth.bluetooth import bluetooth_icon_name
    from shell.servicios.clima import simbolos
    from shell.servicios.energia.menu import POWER_MENU_ENTRIES
    from shell.servicios.red import network
    from shell.servicios.sistema.battery import BatteryStatus, battery_icon_name
    names = {'jugoo-settings-symbolic', 'jugoo-launcher-symbolic', 'jugoo-fan-symbolic', 'view-list-symbolic',
             'network-wireless-offline-symbolic', *network._WIFI_ICONS,
             *(entry[2] for entry in POWER_MENU_ENTRIES)}
    names |= {battery_icon_name(BatteryStatus(percent=percent, status=status, plugged=plugged, minutes_left=None, health=None))
              for percent in range(101) for status, plugged in
              (('Discharging', False), ('Charging', True), ('Not charging', True), ('Full', True))}
    names |= {bluetooth_icon_name(NS(available=a, powered=p, discovering=d, connected_devices=c))
              for a in (0, 1) for p in (0, 1) for d in (0, 1) for c in ((), (1,))}
    names |= {simbolos.icono(base + when) for base in ('clearsky', 'fair', 'cloudy', 'fog', 'rain', 'rainshowers', 'snow', 'rainandthunder', '')
              for when in ('_day', '_night')}
    assert not [name for name in sorted(names) if own_icon(name) is None]


def test_workspace_icons_and_app_icons_keep_the_system_theme(provider):
    from shell.qt.runtime.icons_provider import own_icon
    from shell.widgets.barra.workspace import _NAMED_WORKSPACE_PRESENTATION, workspace_presentation
    names = {icon for _label, icon in _NAMED_WORKSPACE_PRESENTATION.values()}
    names |= {workspace_presentation('1')[1], workspace_presentation('special:otro')[1], 'applications-games-symbolic'}
    assert not [name for name in names if own_icon(name)]
