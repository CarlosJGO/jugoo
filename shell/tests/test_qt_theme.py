"""Complete theme propagation and the original Space/Matrix scenery in Qt."""
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QPalette
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.eventbus import EventBus
from shell.qt.bridge.protocol import Message
from shell.qt.bridge.serialize import serialize_theme_tokens, serialize_settings_catalog
from shell.qt.host.controller import QtCenterHost
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.theme_background import ThemeBackground
from shell.settings.manager import SettingsManager
from shell.tests.qt_support import gui_application
from shell.ui.theme import load_theme

ROOT=Path(__file__).parents[2]
QML=ROOT/'shell/qt/qml'


def payload(name, *, motion=True):
    theme=load_theme(ROOT/'themes'/f'{name}.toml')
    theme=replace(theme,animation=replace(theme.animation,enabled=motion))
    return serialize_theme_tokens(asdict(theme.colors),theme=theme)


def test_theme_bridge_preserves_identity_effects_shape_and_motion():
    for name in ('space','matrix'):
        theme=load_theme(ROOT/'themes'/f'{name}.toml')
        data=serialize_theme_tokens(asdict(theme.colors),theme=theme,starfield=False)
        assert data['key']==name
        assert data['effects']==asdict(theme.effects)
        assert data['shape']==asdict(theme.shape)
        assert data['animation']==asdict(theme.animation)
        assert not data['starfield']
    assert serialize_theme_tokens({'text':'#FFFFFF'})=={'colors':{'text':'#FFFFFF'}}


def test_settings_bridge_exposes_runtime_theme_catalog(tmp_path):
    manager=SettingsManager(EventBus(),path=tmp_path/'settings.json',theme_choices=lambda:(('space','Space'),('matrix','Matrix'),('personal','Personal')))
    data=serialize_settings_catalog(manager.catalog(),{},choices_for=manager.choices_for)
    theme=next(item for category in data['categories'] for item in category['settings'] if item['key']=='tema.active')
    assert [row['value'] for row in theme['choices']]==['space','matrix','personal']
    # Serializing runtime choices must not mutate the settings schema.
    assert manager.definition('tema.active').choices==()
    manager.close()


def test_live_theme_push_is_coalesced_and_independent_of_bar(monkeypatch,tmp_path):
    bus=EventBus()
    manager=SettingsManager(bus,path=tmp_path/'settings.json')
    current=[load_theme(ROOT/'themes/space.toml')]
    monkeypatch.setattr('shell.ui.theme.active_theme',lambda:current[0])
    callbacks=[]
    monkeypatch.setattr('shell.qt.host.controller.GLib.timeout_add',lambda delay,callback:callbacks.append(callback) or len(callbacks))
    host=QtCenterHost(bus,Mock(),manager,theme_colors=lambda:asdict(current[0].colors))
    host._server=Mock(client_count=1)
    bus.emit('theme_changed',current[0])
    current[0]=load_theme(ROOT/'themes/matrix.toml')
    bus.emit('theme_changed',current[0])
    assert len(callbacks)==1
    callbacks[0]()
    sent=host._server.broadcast.call_args.args[0]
    assert sent.op=='theme.changed' and sent.payload['key']=='matrix'
    assert sent.payload['effects']['background']=='matrix'
    assert host._handle(Message(op='theme.snapshot')).get('shape')=={'radius':10}
    # Don't launch or stop the real singleton in this isolated unit test.
    bus.close();manager.close()


@pytest.fixture
def scene():
    app=gui_application()
    old_palette=QPalette(app.palette())
    api=CenterApi()
    qmlRegisterSingletonInstance('Jugoo.Center',1,0,'CenterApi',api)
    engine=QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    warnings=[]
    engine.warnings.connect(lambda rows:warnings.extend(row.toString() for row in rows))
    engine.loadData(b'''
import QtQuick
import QtQuick.Controls
import Jugoo.Center 1.0
import theme 1.0
import "components"
Window {
    id: win; width: 420; height: 160; color: "transparent"
    property string themeKey: Theme.key
    property real themeRadius: Theme.radius
    property real alpha: Theme.surfaceOpacity
    property int duration: Theme.animMs
    ThemeSurface { objectName: "scene"; anchors.fill: parent }
    Rectangle { objectName: "module"; x: 12; y: 100; width: 120; height: 40;
                radius: Theme.r(12); color: Theme.surface("surface") }
    NavButton { objectName: "nav"; x: 280; y: 100; width: 110; height: 35; active: true; text: "Tema" }
    Connections { target: CenterApi; function onThemeJsonChanged() { Theme.applyJson(CenterApi.themeJson) } }
}
''',QUrl.fromLocalFile(str(QML/'ThemeProbe.qml')))
    assert len(engine.rootObjects())==1,warnings
    window=engine.rootObjects()[0]
    yield app,api,window,warnings
    window.hide()
    engine.deleteLater();app.processEvents()
    app.setPalette(old_palette)


def test_qml_theme_switch_updates_background_modules_and_standard_controls(scene,tmp_path):
    app,api,window,warnings=scene
    geometry=(window.width(),window.height())
    api._handle_push(Message(op='theme.changed',payload=payload('space',motion=False)))
    window.show();QTest.qWait(60)
    assert window.property('themeKey')=='space'
    assert window.property('themeRadius')==12
    assert window.property('alpha')==pytest.approx(.94)
    assert window.property('duration')==0
    first=window.grabWindow()
    assert first.save(str(tmp_path/'space.png'))
    background=window.findChild(ThemeBackground,'scene')
    assert background._space.stars and not background.needs_tick()
    initial_time=background._elapsed
    QTest.qWait(100)
    assert background._elapsed==initial_time
    api._handle_push(Message(op='theme.changed',payload=payload('matrix',motion=False)))
    QTest.qWait(60)
    assert window.property('themeKey')=='matrix'
    assert window.property('themeRadius')==10
    assert window.findChild(__import__('PyQt6.QtCore',fromlist=['QObject']).QObject,'module').property('radius')==10
    assert app.palette().color(QPalette.ColorRole.Window).name()=='#020b07'
    assert app.palette().color(QPalette.ColorRole.ButtonText).name()=='#eafbf3'
    from PyQt6.QtCore import QObject
    nav=window.findChild(QObject,'nav')
    assert nav.property('background').property('color').name()=='#9ae66e'
    second=window.grabWindow()
    assert second.save(str(tmp_path/'matrix.png'))
    assert first!=second
    assert (window.width(),window.height())==geometry
    assert not warnings


def test_theme_scenery_animates_only_while_visible_and_enabled(scene):
    _app,api,window,_warnings=scene
    api._handle_push(Message(op='theme.changed',payload=payload('space')))
    window.show();QTest.qWait(120)
    background=window.findChild(ThemeBackground,'scene')
    assert background.needs_tick() and background._elapsed>0
    window.hide();QTest.qWait(60)
    elapsed=background._elapsed
    QTest.qWait(100)
    assert background._elapsed==elapsed
    window.show()
    disabled=payload('space');disabled['starfield']=False
    api._handle_push(Message(op='theme.changed',payload=disabled));QTest.qWait(60)
    assert not background.needs_tick()


def test_all_qml_views_load_and_application_shutdown_is_clean():
    import subprocess
    import sys
    code='''
from pathlib import Path
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtCore import QUrl
from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.layer_shell import configure_layer_shell
from shell.qt.runtime.icons_provider import ThemeIconProvider
app=QGuiApplication([]); api=CenterApi(); engine=QQmlApplicationEngine()
qmlRegisterSingletonInstance('Jugoo.Center',1,0,'CenterApi',api)
configure_layer_shell(engine)
root=Path('shell/qt/qml').resolve();engine.addImportPath(str(root))
engine.addImageProvider('themeIcon',ThemeIconProvider())
warnings=[]
engine.warnings.connect(lambda rows:warnings.extend(row.toString() for row in rows))
for name in ['Main','ClipboardWindow','EmojiWindow','NotificationsWindow','NotificationDeckWindow','NotificationToastWindow','VolumeOsdWindow','RadialLauncherWindow','BarWindow','TrayMenuWindow','NetworkWindow','BluetoothWindow','PowerWindow']:
    engine.load(QUrl.fromLocalFile(str(root/(name+'.qml'))))
assert len(engine.rootObjects())==13,warnings
assert not warnings,warnings
'''
    result=subprocess.run([sys.executable,'-c',code],cwd=ROOT,
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen'),capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stdout+result.stderr


@pytest.mark.parametrize('name', ['space', 'matrix'])
def test_panel_scene_does_not_reseed_or_shift_when_its_clip_height_changes(scene, name):
    _app, api, window, warnings = scene
    api._handle_push(Message(op='theme.changed', payload=payload(name, motion=False)))
    background = window.findChild(ThemeBackground, 'scene')
    background.setProperty('sceneHeight', 620)
    window.show(); QTest.qWait(60)
    first = window.grabWindow().copy(0, 0, 420, 80)
    space, matrix, key = background._space, background._matrix, background._key
    for height in [210, 260, 190, 160]:
        window.setHeight(height); QTest.qWait(30)
        assert background._space is space and background._matrix is matrix
        assert background._key == key == (420, 620)
        assert window.grabWindow().copy(0, 0, 420, 80) == first
    assert not warnings
