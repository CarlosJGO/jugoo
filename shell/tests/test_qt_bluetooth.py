"""Bluetooth Qt bridge actions, request identity, chooser and QML regressions."""
import json
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest
from shell.models import (BluetoothSnapshot, BluetoothDeviceSnapshot, BluetoothPairingChallenge,
                          BluetoothIncomingFile, BluetoothTransferSnapshot)
from shell.qt.host.bluetooth import QtBluetoothPanel, bluetooth_payload
from shell.qt.bridge.protocol import Message, BridgeError, encode_message
from shell.qt.runtime.api import CenterApi


def snapshot():
    return BluetoothSnapshot(True, True, False, adapter_name='Jugoo', obex_available=True,
        devices=(BluetoothDeviceSnapshot('AA:BB:CC:DD:EE:01', 'Auriculares <&>', '/1', paired=True,
            connected=True, icon='audio-headphones-symbolic', device_type='Audio', battery_percent=84),
            BluetoothDeviceSnapshot('AA:BB:CC:DD:EE:02', 'Mando', '/2', icon='input-gaming-symbolic')))


@pytest.fixture
def panel():
    queued = []
    host = SimpleNamespace(_show_generation=9, is_visible=True, current_view='bluetooth',
        _server=SimpleNamespace(broadcast=Mock()), _dispatch_main=queued.append,
        _native_dialog_open=False, _outside_dismiss_epoch=0)
    service = Mock(snapshot=snapshot())
    panel = QtBluetoothPanel(host, service)
    panel.queued = queued
    return panel


@pytest.mark.parametrize('kind,data,method,args', [
    ('power', {'enabled':False}, 'set_powered', (False,)),
    ('discovery', {'enabled':True}, 'start_discovery', ()),
    ('discovery', {'enabled':False}, 'stop_discovery', ()),
    ('receiving', {'enabled':True}, 'set_receiving', (True,)),
    ('connect', {'address':'AA:BB:CC:DD:EE:01'}, 'connect_device', ('AA:BB:CC:DD:EE:01',)),
    ('disconnect', {'address':'AA:BB:CC:DD:EE:01'}, 'disconnect_device', ('AA:BB:CC:DD:EE:01',)),
    ('pair', {'address':'AA:BB:CC:DD:EE:02'}, 'pair_device', ('AA:BB:CC:DD:EE:02',)),
    ('remove', {'address':'AA:BB:CC:DD:EE:01'}, 'remove_device', ('AA:BB:CC:DD:EE:01',)),
])
def test_actions_reuse_service(panel, kind, data, method, args):
    payload = dict(data, kind=kind, session=9)
    encode_message(Message(op='bluetooth.action', payload=payload))
    assert panel.handle(payload)['ok']
    getattr(panel.service,method).assert_called_once_with(*args)


@pytest.mark.parametrize('challenge,fields', [('confirmation',{}), ('pin',{'pin':'0012'}), ('passkey',{'passkey':123})])
def test_pairing_requires_current_token_and_preserves_input_type(panel, challenge, fields):
    panel.service.snapshot = replace(snapshot(), pairing=BluetoothPairingChallenge(challenge,'AA:BB:CC:DD:EE:02','Mando'))
    token = panel.snapshot()['tokens']['pairing']
    payload = dict(kind='accept_pairing', session=9, token=token, **fields)
    assert panel.handle(payload)['ok']
    panel.service.accept_pairing.assert_called_once_with(**fields)
    assert not panel.handle(payload)['ok']


def test_request_replacement_invalidates_old_answer_and_transfer_progress_keeps_token(panel):
    panel.service.snapshot=replace(snapshot(),incoming_file=BluetoothIncomingFile('one.txt',5))
    token=panel.snapshot()['tokens']['incoming']
    panel.service.snapshot=replace(snapshot(),incoming_file=BluetoothIncomingFile('two.txt',8))
    assert not panel.handle(dict(kind='accept_incoming',session=9,token=token))['ok']
    new=panel.snapshot()['tokens']['incoming']
    assert panel.handle(dict(kind='reject_incoming',session=9,token=new))['ok']
    panel.service.reject_incoming_file.assert_called_once()
    transfer=BluetoothTransferSnapshot('send','file','active',100,10,'AA:BB:CC:DD:EE:01')
    panel.service.snapshot=replace(snapshot(),transfer=transfer)
    token=panel.snapshot()['tokens']['transfer']
    panel.service.snapshot=replace(snapshot(),transfer=replace(transfer,transferred=80))
    assert panel.snapshot()['tokens']['transfer']==token
    assert panel.snapshot()['transfer']['progress']==.8
    assert panel.handle(dict(kind='cancel_transfer',session=9,token=token))['ok']
    panel.service.cancel_transfer.assert_called_once()


def test_hidden_obsolete_or_missing_device_actions_are_rejected(panel):
    for payload in [dict(kind='power',enabled=False,session=8),dict(kind='connect',address='AA:BB:CC:DD:EE:99',session=9)]:
        assert not panel.handle(payload)['ok']
    panel.host.current_view='network'
    assert not panel.handle(dict(kind='power',enabled=False,session=9))['ok']
    assert not panel.service.mock_calls


@pytest.mark.parametrize('change', ['none','cancel','reopen','device_gone'])
def test_file_chooser_replies_before_open_and_revalidates_destination(panel, monkeypatch, change):
    def choose(*args, **kwargs):
        assert panel.host._native_dialog_open
        if change=='reopen':panel.host._show_generation+=1
        if change=='device_gone':panel.service.snapshot=replace(snapshot(),devices=())
        return None if change=='cancel' else Path('/tmp/example.txt')
    monkeypatch.setattr('shell.ui.image_files.choose_file_path',choose)
    reply=panel.handle(dict(kind='send',address='AA:BB:CC:DD:EE:01',session=9))
    assert reply=={'ok':True,'choosing':True}
    panel.service.send_file.assert_not_called()
    assert len(panel.queued)==1
    panel.queued.pop()()
    assert not panel.host._native_dialog_open and not panel._choosing
    assert panel.host._outside_dismiss_epoch==2
    if change=='none':panel.service.send_file.assert_called_once_with('AA:BB:CC:DD:EE:01','/tmp/example.txt')
    else:panel.service.send_file.assert_not_called()


@pytest.mark.parametrize('payload', [
    dict(kind='power',enabled=1,session=9), dict(kind='power',enabled=True,session='9'),
    dict(kind='pair',address='oops',session=9), dict(kind='accept_pairing',session=9),
    dict(kind='accept_pairing',token='test',passkey=-1,session=9),
    dict(kind='accept_pairing',token='test',passkey=True,session=9),
    dict(kind='accept_pairing',token='test',pin='',session=9),
    dict(kind='execute',session=9),
])
def test_protocol_rejects_bad_bluetooth_requests(payload):
    with pytest.raises(BridgeError):encode_message(Message(op='bluetooth.action',payload=payload))


def test_bluetooth_qml_panel_preserves_state_and_requests(tmp_path):
    from shell.tests.qt_support import gui_application
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    app=gui_application();api=CenterApi();engine=QQmlApplicationEngine()
    qmlRegisterSingletonInstance('Jugoo.Center',1,0,'CenterApi',api)
    root=Path(__file__).resolve().parents[1]/'qt'/'qml';engine.addImportPath(str(root))
    from shell.qt.runtime.layer_shell import configure_layer_shell
    configure_layer_shell(engine)
    engine.addImageProvider('themeIcon',ThemeIconProvider())
    warnings=[];engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
    engine.load(QUrl.fromLocalFile(str(root/'BluetoothWindow.qml')))
    assert engine.rootObjects(),warnings
    win=engine.rootObjects()[0];requests=[]
    data=dict(bluetooth_payload(snapshot()),session=9,tokens={})
    api._safe_request=lambda op,payload: data if op=='bluetooth.snapshot' else (requests.append((op,payload)) or {'ok':True})
    api._apply_bluetooth(data)
    api._handle_push(Message(op='show',payload={'view':'bluetooth'}));QTest.qWait(70)
    assert win.isVisible()
    assert win.property('matchCount')==2
    search=win.findChild(QObject,'bluetooth-search');search.setProperty('text','mando')
    assert win.property('matchCount')==1
    search.setProperty('text','')
    assert win.grabWindow().save(str(tmp_path/'bluetooth-devices.png'))
    challenge=BluetoothPairingChallenge('passkey','AA:BB:CC:DD:EE:02','Mando',hint='Introduce el código')
    data.update(bluetooth_payload(replace(snapshot(),pairing=challenge)),tokens={'pairing':'challenge-1'})
    api._apply_bluetooth(data);QTest.qWait(20)
    code=win.findChild(QObject,'bluetooth-pairing-code');code.setProperty('text','000123')
    api._apply_bluetooth(data)
    assert code.property('text')=='000123'
    win.answerPairing()
    assert requests[-1]==('bluetooth.action',dict(kind='accept_pairing',token='challenge-1',passkey=123,session=9))
    assert code.property('text')==''
    data['tokens']={'pairing':'challenge-2'};api._apply_bluetooth(data)
    code.setProperty('text','nocode');before=len(requests);win.answerPairing()
    assert len(requests)==before
    api._handle_push(Message(op='show',payload={'view':'network'}));assert not win.isVisible()
    api._handle_push(Message(op='show',payload={'view':'bluetooth'}));QTest.qWait(20);assert win.isVisible()
    api._handle_push(Message(op='hide',payload={'immediate':True}));assert not win.isVisible()
    assert not warnings,warnings
    engine.deleteLater();api.deleteLater();app.processEvents()


@pytest.mark.parametrize('kind,field,method', [
    ('accept_incoming','incoming','accept_incoming_file'),
    ('reject_pairing','pairing','reject_pairing'),
])
def test_prompt_buttons_route_once(panel,kind,field,method):
    panel.service.snapshot=replace(snapshot(), pairing=BluetoothPairingChallenge('confirmation','AA:BB:CC:DD:EE:02','Mando'), incoming_file=BluetoothIncomingFile('file.txt'))
    token=panel.snapshot()['tokens'][field]
    payload=dict(kind=kind,session=9,token=token)
    assert panel.handle(payload)['ok']
    getattr(panel.service,method).assert_called_once_with()
    assert not panel.handle(payload)['ok']


def test_file_chooser_releases_dismiss_guard_after_error(panel,monkeypatch):
    def fail(*args,**kwargs):raise OSError('unavailable')
    monkeypatch.setattr('shell.ui.image_files.choose_file_path',fail)
    panel.handle(dict(kind='send',address='AA:BB:CC:DD:EE:01',session=9))
    panel.queued.pop()()
    assert not panel.host._native_dialog_open
    assert not panel._choosing
    assert panel.snapshot()['feedback']
    panel.service.send_file.assert_not_called()
