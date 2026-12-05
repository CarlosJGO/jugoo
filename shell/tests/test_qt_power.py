"""Power UI validation: every executor is simulated, never a system action."""
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
from PyQt6.QtCore import QObject,QUrl,Qt
from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest
from shell.qt.bridge.protocol import Message,BridgeError,encode_message
from shell.qt.host.power import QtPowerMenu
from shell.qt.runtime.api import CenterApi


@pytest.fixture
def menu():
    queued=[]
    host=SimpleNamespace(_show_generation=3,is_visible=True,current_view='power',
        _server=SimpleNamespace(broadcast=Mock()),_dispatch_main=queued.append)
    def hide(**kwargs):
        host.is_visible=False
        host._show_generation+=1
    host.hide=Mock(side_effect=hide)
    menu=QtPowerMenu(host,Mock());menu.queued=queued
    return menu


@pytest.mark.parametrize('action',['logout','reboot','shutdown'])
def test_destructive_actions_require_matching_confirmation_and_execute_once(menu,action):
    select=dict(kind='select',action=action,session=3)
    assert menu.handle(select)==dict(ok=True,confirmation_required=True)
    assert not menu.queued
    menu.execute.assert_not_called()
    token=menu.snapshot()['token'];assert token
    assert not menu.handle(dict(kind='confirm',action=action,token='invalid',session=3))['ok']
    assert not menu.handle(dict(kind='confirm',action='lock',token=token,session=3))['ok']
    assert menu.handle(dict(kind='confirm',action=action,token=token,session=3))['ok']
    assert not menu.handle(dict(kind='confirm',action=action,token=token,session=3))['ok']
    menu.host.hide.assert_called_once_with(animate=False)
    menu.execute.assert_not_called()
    menu.queued.pop()()
    menu.execute.assert_called_once_with(action)


@pytest.mark.parametrize('action',['lock','suspend','relaunch_shell'])
def test_direct_actions_keep_current_confirmation_policy(menu,action):
    assert menu.handle(dict(kind='select',action=action,session=3))['ok']
    menu.queued.pop()();menu.execute.assert_called_once_with(action)
    assert not menu.handle(dict(kind='select',action=action,session=3))['ok']


def test_cancel_or_changed_request_invalidates_confirmation(menu):
    menu.handle(dict(kind='select',action='shutdown',session=3));token=menu.token
    menu.handle(dict(kind='cancel',session=3))
    assert menu.pending==''
    assert not menu.handle(dict(kind='confirm',action='shutdown',token=token,session=3))['ok']
    menu.handle(dict(kind='select',action='shutdown',session=3))
    assert menu.token!=token
    assert not menu.handle(dict(kind='select',action='lock',session=3))['ok']
    menu.host.current_view='network'
    assert not menu.handle(dict(kind='confirm',action='shutdown',token=menu.token,session=3))['ok']
    assert not menu.queued


@pytest.mark.parametrize('payload',[
    dict(kind='select',action='execute',session=3),dict(kind='select',action='reboot',session='3'),
    dict(kind='confirm',action='shutdown',session=3),dict(kind='confirm',action='shutdown',token='',session=3),
    dict(kind='execute',action='reboot',session=3),
])
def test_power_protocol_rejects_invalid_events(payload):
    with pytest.raises(BridgeError):encode_message(Message(op='power.event',payload=payload))


def test_power_widget_delegates_to_qt_controller():
    from shell.widgets.barra.power import PowerWidget
    widget=PowerWidget.__new__(PowerWidget)
    widget._shell_window=SimpleNamespace(control_center_controller=Mock(),qt_center=SimpleNamespace(current_view='power',hide=Mock()))
    widget.toggle_menu()
    widget._shell_window.control_center_controller.toggle_power_panel.assert_called_once()
    widget.close_menu();widget._shell_window.qt_center.hide.assert_called_once()


def test_qml_confirmation_cancel_keyboard_and_lifecycle(tmp_path,menu):
    from shell.tests.qt_support import gui_application
    from shell.qt.runtime.icons_provider import ThemeIconProvider,configure_icon_theme
    app=gui_application();api=CenterApi();engine=QQmlApplicationEngine()
    qmlRegisterSingletonInstance('Jugoo.Center',1,0,'CenterApi',api)
    root=Path(__file__).resolve().parents[1]/'qt'/'qml';engine.addImportPath(str(root))
    from shell.qt.runtime.layer_shell import configure_layer_shell
    configure_layer_shell(engine)
    configure_icon_theme();engine.addImageProvider('themeIcon',ThemeIconProvider())
    warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
    engine.load(QUrl.fromLocalFile(str(root/'PowerWindow.qml')))
    assert engine.rootObjects(),warnings
    win=engine.rootObjects()[0]
    def request(op,data):
        if op=='power.snapshot':return menu.snapshot()
        if op=='power.event':
            reply=menu.handle(data)
            api._apply_power(menu.snapshot())
            return reply
        return {'ok':True}
    api._safe_request=request
    api._apply_power(menu.snapshot())
    api._handle_push(Message(op='show',payload={'view':'power','anchor':{'popup_width':320,'popup_height':430}}))
    QTest.qWait(60);assert win.isVisible()
    actions=win.findChild(QObject,'power-actions');assert actions.property('currentIndex')==-1
    # Enter alone on open cannot trigger the first action.
    QTest.keyClick(win,Qt.Key.Key_Return);assert not menu.queued
    assert win.grabWindow().save(str(tmp_path/'power-menu.png'))
    win.send('select','shutdown','');QTest.qWait(30)
    assert win.property('confirming')
    cancel=win.findChild(QObject,'power-cancel');assert cancel.property('activeFocus')
    assert win.grabWindow().save(str(tmp_path/'power-confirm.png'))
    QTest.keyClick(win,Qt.Key.Key_Return);QTest.qWait(20)
    assert menu.pending=='' and not menu.queued
    win.send('select','reboot','');QTest.qWait(20)
    assert win.property('confirming')
    # Simulate confirm only with the recording executor.
    win.send('confirm','reboot',menu.token)
    assert len(menu.queued)==1
    menu.queued.pop()();menu.execute.assert_called_once_with('reboot')
    api._handle_push(Message(op='hide',payload={'immediate':True}));assert not win.isVisible()
    api._handle_push(Message(op='show',payload={'view':'power'}));QTest.qWait(20);assert win.isVisible()
    api._handle_push(Message(op='show',payload={'view':'bluetooth'}));assert not win.isVisible()
    assert not warnings,warnings
    engine.deleteLater();api.deleteLater();app.processEvents()
