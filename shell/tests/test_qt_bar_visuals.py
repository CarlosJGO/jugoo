"""Visual regressions: actual cat baseline, semantic ink and changing PCM bars."""
import json
import os
from pathlib import Path
from urllib.parse import unquote

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
from PyQt6.QtCore import QObject,QUrl
from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.icons_provider import ThemeIconProvider
from shell.qt.runtime.layer_shell import configure_layer_shell
from shell.qt.bridge.protocol import Message
from shell.tests.qt_support import gui_application

ROOT=Path(__file__).parents[2]
QML=ROOT/'shell/qt/qml'


@pytest.fixture
def visual():
    app=gui_application();api=CenterApi();api._connected=True
    api._safe_request=lambda *args:{}
    qmlRegisterSingletonInstance('Jugoo.Center',1,0,'CenterApi',api)
    engine=QQmlApplicationEngine();engine.addImportPath(str(QML))
    engine.addImageProvider('themeIcon',ThemeIconProvider());configure_layer_shell(engine)
    warnings=[];engine.warnings.connect(lambda rows:warnings.extend(row.toString() for row in rows))
    yield app,api,engine,warnings
    for root in engine.rootObjects():root.setProperty('visible',False)
    engine.deleteLater();app.processEvents()
    assert not [warning for warning in warnings if 'not a wayland window' not in warning]


@pytest.mark.parametrize('folder,filename,typing,floor',[
    ('morado','idle/1.svg',False,1),('morado','teclear/1.svg',True,207/299),('morado','teclear/2.svg',True,207/299),
    ('blanco','idle/1.svg',False,1),('blanco','teclear/1.svg',True,203/299),
])
def test_cat_aligns_the_painted_image_not_its_letterbox(visual,folder,filename,typing,floor):
    _app,_api,engine,_warnings=visual
    engine.loadData(b'''
import QtQuick
import "bar"
Window { width: 51; height: 55; color: "transparent"; visible: true
    KeyboardCat { objectName: "cat"; anchors.fill: parent }
}
''',QUrl.fromLocalFile(str(QML/'CatProbe.qml')))
    window=engine.rootObjects()[0];cat=window.findChild(QObject,'cat')
    cat.setProperty('source',QUrl.fromLocalFile(str(ROOT/'shell/assets/cat/keyboard'/folder/filename)))
    cat.setProperty('typing',typing);cat.setProperty('floor',floor)
    QTest.qWait(40)
    image=window.findChild(QObject,'keyboard-cat-picture')
    painted=image.property('paintedHeight');height=image.property('height')
    assert 0<painted<height  # The panoramic assets do have a letterbox.
    support=image.property('y')+(height-painted)/2+painted*floor
    assert support==pytest.approx(55,abs=.1)
    if not typing:
        frame=window.grabWindow()
        frame.save("/tmp/jugoo-cat-aligned-test.png")
        assert any(frame.pixelColor(x,y).alpha()>0 for x in range(51) for y in (53,54))


def test_another_cat_takes_over_with_its_trick_but_a_new_frame_does_not(visual):
    _app,_api,engine,_warnings=visual
    engine.loadData(b'''
import QtQuick
import Jugoo.Center 1.0
import "bar"
Window { width: 51; height: 55; color: "transparent"; visible: true
    KeyboardCat { objectName: "cat"; anchors.fill: parent; trickOf: folder => CenterApi.catTrick(folder) }
}
''',QUrl.fromLocalFile(str(QML/'CatSwapProbe.qml')))
    window=engine.rootObjects()[0];cat=window.findChild(QObject,'cat')
    picture=window.findChild(QObject,'keyboard-cat-picture');swap=window.findChild(QObject,'keyboard-cat-swap')
    url=lambda folder,name:QUrl.fromLocalFile(str(ROOT/'shell/assets/cat/keyboard'/folder/name))
    def frames(which):
        rows=swap.property(which);rows=rows.toVariant() if hasattr(rows,'toVariant') else rows
        return ['/'.join(str(row.toString() if hasattr(row,'toString') else row).split('/')[-3:]) for row in rows]
    cat.setProperty('source',url('morado','idle/1.svg'));QTest.qWait(20)
    assert not swap.property('running') and picture.property('visible')
    cat.setProperty('typing',True);cat.setProperty('source',url('morado','teclear/1.svg'));QTest.qWait(20)
    assert not swap.property('running')  # same cat, new pose: instant
    cat.setProperty('source',url('serafin','teclear/1.svg'));QTest.qWait(60)
    assert swap.property('running') and not picture.property('visible') and not cat.property('clip')
    assert frames('leaves')==['morado/caminar/1.svg','morado/caminar/2.svg']
    assert frames('arrives')==['serafin/caminar/2.svg','serafin/caminar/1.svg']
    QTest.qWait(900)
    assert not swap.property('running') and picture.property('visible') and swap.property('landing')==1 and cat.property('clip')
    # Out of its other self it leaves with the trick alone: the first frame is the usual one.
    cat.setProperty('source',url('julius','otra/1.svg'));QTest.qWait(900)
    cat.setProperty('source',url('morado','idle/1.svg'));QTest.qWait(20)
    assert frames('leaves')==['julius/caminar/2.svg']
    # A cat without a trick leaves as it is, and shows up straight out of the smoke.
    cat.setProperty('trickOf',engine.evaluate('(function(folder) { return [] })'))
    cat.setProperty('source',url('blanco','idle/1.svg'));QTest.qWait(20)
    assert frames('leaves')==['morado/idle/1.svg'] and frames('arrives')==[]
    QTest.qWait(400)
    assert picture.property('visible')
    QTest.qWait(500)


def test_a_tall_cat_shrinks_to_fit_a_short_bar(visual):
    _app,_api,engine,_warnings=visual
    engine.loadData(b'''
import QtQuick
import "bar"
Window { width: 51; height: 40; visible: true
    KeyboardCat { objectName: "cat"; anchors.fill: parent }
}
''',QUrl.fromLocalFile(str(QML/'CatTallProbe.qml')))
    window=engine.rootObjects()[0];cat=window.findChild(QObject,'cat')
    picture=window.findChild(QObject,'keyboard-cat-picture')
    assert picture.property('width')==51  # a flat cat fits as it is
    cat.setProperty('tall',1.0);QTest.qWait(20)
    assert picture.property('width')==40 and picture.property('height')==40


def test_status_and_inactive_named_workspace_keep_their_colors(visual):
    _app,api,engine,_warnings=visual
    engine.load(QUrl.fromLocalFile(str(QML/'BarWindow.qml')))
    window=engine.rootObjects()[0]
    payload={'enabled':True,'media':{},'cat':{},'clock':{},'tasks':{},'stats':{},'tray':[],
        'sound':{'icon':'audio-speakers-symbolic','muted':False},
        'network':{'icon':'network-wired-symbolic','state':'connected'},
        'bluetooth':{'icon':'bluetooth-disabled-symbolic','state':'disabled'},
        'workspaces':[{'id':-3,'active':False,'icons':[],'accent':'#F5C76B','empty_icon':'view-restore-symbolic'}]}
    api._handle_push(Message(op='bar.state',payload=payload));window.setWidth(1920);QTest.qWait(40)
    network=window.findChild(QObject,'bar-button:network').property('ink')
    sound=window.findChild(QObject,'bar-button:sound').property('ink')
    bluetooth=window.findChild(QObject,'bar-button:bluetooth').property('ink')
    assert network.green()>network.red()  # Connected: green success.
    assert sound.blue()>sound.red()       # Normal audio: theme primary.
    assert bluetooth.blue()>bluetooth.red() and bluetooth.alphaF()<.5
    def descendants(item):
        for child in item.childItems():
            yield child
            yield from descendants(child)
    icon=next(item for item in descendants(window.contentItem()) if item.objectName()=='workspace-empty-icon:-3')
    assert '#f5c76b' in unquote(icon.property('source').toString()).lower()


def test_spectrum_draws_new_audio_frames_and_respects_reduced_motion(visual):
    _app,_api,engine,_warnings=visual
    engine.loadData(b'''
import QtQuick
import "bar"
Window { width: 140; height: 50; visible: true; color: "transparent"
    Spectrum { objectName: "spectrum"; anchors.fill: parent; motion: false }
}
''',QUrl.fromLocalFile(str(QML/'SpectrumProbe.qml')))
    window=engine.rootObjects()[0];spectrum=window.findChild(QObject,'spectrum')
    # Same 0.3 alpha emitted by the real audio sampler. No extra 0.4 attenuation.
    def frame(level):return {'visible':True,'bars':[level]*7,'peaks':[level]*7,'colors':[[.8,.2,.7,.3]]*7}
    spectrum.setProperty('payload',frame(.15));QTest.qWait(40)
    low=window.grabWindow()
    assert spectrum.property('opacity')==1
    assert low.pixelColor(5,47).alphaF()>.25
    spectrum.setProperty('payload',frame(.8));QTest.qWait(40)
    high=window.grabWindow()
    assert high!=low
    assert high.pixelColor(5,25).alphaF()>.25
    assert spectrum.property('progress')==1
    spectrum.setProperty('motion',True)
    spectrum.setProperty('payload',frame(.2));QTest.qWait(25)
    value=spectrum.property('progress')
    assert 0<value<1
    QTest.qWait(80)
    assert spectrum.property('progress')==pytest.approx(1)


def test_waveform_has_a_visible_body_that_follows_audio(visual):
    _app,_api,engine,_warnings=visual
    engine.loadData(b'''
import QtQuick
import "bar"
Window { width: 140; height: 50; visible: true; color: "transparent"
    Spectrum { objectName: "spectrum"; anchors.fill: parent; motion: false; style: "waveform" }
}
''',QUrl.fromLocalFile(str(QML/'WaveProbe.qml')))
    window=engine.rootObjects()[0];spectrum=window.findChild(QObject,'spectrum')
    spectrum.setProperty('payload',{'visible':True,'bars':[.15]*7});QTest.qWait(40)
    low=window.grabWindow()
    spectrum.setProperty('payload',{'visible':True,'bars':[.85]*7});QTest.qWait(40)
    high=window.grabWindow()
    assert high!=low
    assert high.pixelColor(70,25).alphaF()>.4
    assert high.pixelColor(70,12).alpha()>low.pixelColor(70,12).alpha()


def test_special_workspace_capsule_tracks_members_and_disappears(visual):
    _app, api, engine, _warnings = visual
    engine.load(QUrl.fromLocalFile(str(QML/'BarWindow.qml')))
    window = engine.rootObjects()[0]
    def push(ids):
        api._handle_push(Message(op='bar.state', payload={
            'enabled': True, 'workspaces': [
                {'id': wid, 'icons': [], 'active': wid == 1}
                for wid in ids]}))
        QTest.qWait(40)
    push([1, 2, -3, -4])
    capsule = window.findChild(QObject, 'workspace-special-capsule')
    assert capsule.property('visible')
    assert capsule.property('x') > 0
    assert capsule.property('y') > 0
    original_width = capsule.property('width')
    push([1, 2, -3])
    assert 0 < capsule.property('width') < original_width
    push([1, 2])
    assert not capsule.property('visible')
