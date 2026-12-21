"""Steam cutover contracts and the actual QML view with simulated launch actions."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import pytest
from PyQt6.QtCore import QUrl, Qt, QObject
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest
from shell.models import SteamGame, SteamCatalogSnapshot
from shell.servicios.steam.insights import InsightGame, InsightsSnapshot
from shell.qt.bridge.protocol import Message, encode_message, BridgeError
from shell.qt.host.steam import QtSteamPanel
from shell.qt.runtime.api import CenterApi


@pytest.fixture
def panel():
    panel = QtSteamPanel(Mock(), Mock())
    panel.host = SimpleNamespace(_show_generation=4, current_view='steam', is_visible=True,
                                 _pending_show=None, _server=SimpleNamespace(broadcast=Mock()), hide=Mock())
    panel.catalog = SteamCatalogSnapshot(games=(SteamGame(appid='10', name='Álpha: Test', library_path='/lib'),), scanned=True)
    panel.insights = InsightsSnapshot(recommendations=(InsightGame('20', 'Other', 'A reason'),), scanned=True)
    return panel


def test_actions_validate_session_membership_and_keep_insight_launch(panel):
    for payload in [dict(kind='activate', appid='10', session=3), dict(kind='activate', appid='99', session=4)]:
        assert not panel.handle(payload)['ok']
    panel.on_activate.assert_not_called()
    assert panel.handle(dict(kind='activate', appid='10', session=4))['ok']
    assert panel.on_activate.call_args.args[0] == panel.catalog.games[0]
    assert panel.handle(dict(kind='activate', appid='20', session=4))['ok']
    assert panel.on_activate.call_args.args[0].name == 'Other'
    assert panel.handle(dict(kind='insights', alternative=True, session=4))['ok']
    assert panel.handle(dict(kind='insights', alternative=False, session=4))['ok']
    assert panel.handle(dict(kind='insights_refresh', session=4))['ok']
    assert [call.args[0] for call in panel.on_insights.call_args_list] == ['alternative', 'open', 'refresh']
    panel.host.current_view = 'network'
    assert not panel.handle(dict(kind='activate', appid='10', session=4))['ok']


@pytest.mark.parametrize('payload', [dict(kind='run', session=1), dict(kind='activate', session=1, appid='../2'),
    dict(kind='activate', session=True, appid='10'), dict(kind='insights', session=1, alternative='yes')])
def test_protocol_rejects_invalid_actions(payload):
    with pytest.raises(BridgeError): encode_message(Message(op='steam.action', payload=payload))


def test_artwork_and_snapshot_preserve_catalog(panel):
    from dataclasses import replace
    updated = replace(panel.catalog.games[0], image_path='/tmp/cover.jpg', image_kind='vertical')
    panel.update_game(updated)
    data = panel.snapshot()
    assert data['games'][0]['image_url'] == 'file:///tmp/cover.jpg'
    assert data['summary'] == '1 juego'
    assert data['insights']['recommendations'][0]['appid'] == '20'
    assert data['insights']['recommendations'][0]['installed'] is False
    assert data['insights']['recommendations'][0]['image_url'] == ''
    assert data['session'] == 4


def test_qml_search_navigation_insights_and_reopen(panel, tmp_path):
    from shell.tests.qt_support import gui_application
    from shell.qt.runtime.layer_shell import configure_layer_shell
    app = gui_application()
    api = CenterApi()
    engine = QQmlApplicationEngine()
    qmlRegisterSingletonInstance('Jugoo.Center', 1, 0, 'CenterApi', api)
    root = Path(__file__).resolve().parents[1] / 'qt/qml'
    engine.addImportPath(str(root)); configure_layer_shell(engine)
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.load(QUrl.fromLocalFile(str(root / 'SteamWindow.qml')))
    assert engine.rootObjects(), warnings
    win = engine.rootObjects()[0]
    calls = []
    def request(op, payload):
        calls.append((op, payload))
        if op == 'hide':
            api._handle_push(Message(op='hide', payload={'immediate': True}))
        return {'ok': True}
    api._safe_request = request
    games = [dict(appid=str(i), name=('Álpha: Test' if i == 1 else f'Game {i:02}'), image_url='', image_kind='', image_pending=False) for i in range(1, 18)]
    data = dict(panel.snapshot(), games=games, duration=1)
    api._apply_steam(data)
    api._handle_push(Message(op='show', payload={'view': 'steam'}))
    QTest.qWait(80)
    assert win.isVisible()
    search = win.findChild(QObject, 'steam-search')
    grid = win.findChild(QObject, 'steam-grid')
    search.setProperty('text', 'alpha test'); QTest.qWait(20)
    assert grid.property('count') == 1
    search.setProperty('text', 'missing'); QTest.qWait(20)
    assert grid.property('count') == 0
    search.setProperty('text', ''); QTest.qWait(20)
    QTest.keyClick(win, Qt.Key.Key_Down)
    assert grid.property('currentIndex') > 0
    QTest.keyClick(win, Qt.Key.Key_Return)
    assert any(op == 'steam.action' and payload['kind'] == 'activate' for op, payload in calls)
    QTest.keyClick(win, Qt.Key.Key_Tab, Qt.KeyboardModifier.ShiftModifier)
    QTest.keyClick(win, Qt.Key.Key_Return); QTest.qWait(40)
    assert any(op == 'steam.action' and payload['kind'] == 'insights' for op, payload in calls)
    win.grabWindow().save(str(tmp_path / 'steam-insights.png'))
    win.selectTab(0); QTest.qWait(30)
    win.grabWindow().save('/tmp/jugoo-steam-installed.png')
    win.selectTab(1); QTest.qWait(30)
    win.grabWindow().save('/tmp/jugoo-steam-insights.png')
    QTest.keyClick(win, Qt.Key.Key_Escape); QTest.qWait(20)
    assert not win.isVisible()
    api._handle_push(Message(op='show', payload={'view': 'steam'})); QTest.qWait(30)
    assert win.isVisible()
    api._handle_push(Message(op='hide', payload={'immediate': True})); QTest.qWait(20)
    assert not win.isVisible()
    assert not warnings, warnings
    engine.deleteLater(); app.processEvents()
