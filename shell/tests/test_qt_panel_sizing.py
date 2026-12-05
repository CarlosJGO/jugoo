"""Content-height panels grow, shrink and keep their top-left compositor anchor."""
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import pytest
from PyQt6.QtCore import QUrl,QObject
from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest
from shell.qt.runtime.api import CenterApi
from shell.qt.bridge.protocol import Message,encode_message,BridgeError
from shell.qt.host.panel_geometry import resize_control_panel
from shell.qt.host.network import network_payload
from shell.qt.host.bluetooth import bluetooth_payload
from shell.qt.host.power import QtPowerMenu
from shell.tests.test_qt_network import snapshot as network_snapshot
from shell.tests.test_qt_bluetooth import snapshot as bluetooth_snapshot
from shell.models import WifiAccessPointSnapshot,BluetoothDeviceSnapshot


@pytest.fixture
def load_panel():
    from shell.tests.qt_support import gui_application
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    app=gui_application();objects=[]
    def load(name,view,payload,limit=620):
        api=CenterApi();engine=QQmlApplicationEngine();warnings=[];requests=[]
        qmlRegisterSingletonInstance('Jugoo.Center',1,0,'CenterApi',api)
        root=Path(__file__).resolve().parents[1]/'qt'/'qml';engine.addImportPath(str(root))
        from shell.qt.runtime.layer_shell import configure_layer_shell
        configure_layer_shell(engine)
        engine.addImageProvider('themeIcon',ThemeIconProvider())
        engine.warnings.connect(lambda rows:warnings.extend(r.toString() for r in rows))
        engine.load(QUrl.fromLocalFile(str(root/(name+'Window.qml'))))
        assert engine.rootObjects(),warnings
        win=engine.rootObjects()[0]
        api._apply_theme_payload({"animation": {"enabled": True, "duration": 160}})
        data=dict(payload,session=11)
        api._safe_request=lambda op,body: data if op==view+'.snapshot' else (requests.append((op,body)) or {'ok':True})
        getattr(api,'_apply_'+view)(data)
        api._handle_push(Message(op='show',payload=dict(view=view,anchor=dict(popup_width=320 if view=='power' else 460,popup_max_height=limit))))
        QTest.qWait(320)
        objects.append((api,engine,win,warnings))
        return api,win,requests,data
    yield load
    for api,engine,win,warnings in objects:
        win.hide();assert not warnings,warnings
        engine.deleteLater();api.deleteLater()
    app.processEvents()


def test_network_tabs_password_and_long_list_follow_content(load_panel):
    api,win,requests,data=load_panel('Network','network',network_payload(network_snapshot()))
    ethernet_height=win.property("cardHeight");assert ethernet_height<620
    win.setProperty('tab',1);QTest.qWait(320)
    wifi_height=win.property("cardHeight");assert wifi_height!=ethernet_height
    win.connect(data['wifi_access_points'][0]);QTest.qWait(320)
    assert win.property("cardHeight")>wifi_height
    snapshot=replace(network_snapshot(),wifi_access_points=tuple(WifiAccessPointSnapshot('/ap/'+str(i),'Red '+str(i),50,False,2412) for i in range(40)))
    api._apply_network(dict(network_payload(snapshot),session=11));QTest.qWait(320)
    assert win.property("cardHeight")==620
    api._apply_network(dict(network_payload(replace(snapshot,wifi_access_points=())),session=11));QTest.qWait(320)
    assert win.property("cardHeight")<wifi_height
    sizes=[p['height'] for op,p in requests if op=='panel.resize']
    assert sizes and sizes[-1]==win.property("cardHeight") and 620 in sizes
    assert all(p['session']==11 for op,p in requests if op=='panel.resize')


def test_bluetooth_off_devices_and_filter_shrink_without_losing_scroll_cap(load_panel):
    api,win,requests,data=load_panel('Bluetooth','bluetooth',bluetooth_payload(replace(bluetooth_snapshot(),powered=False)))
    off_height=win.property("cardHeight");assert off_height<350
    api._apply_bluetooth(dict(bluetooth_payload(bluetooth_snapshot()),session=11));QTest.qWait(320)
    assert off_height<win.property("cardHeight")<620
    snapshot=replace(bluetooth_snapshot(),devices=tuple(BluetoothDeviceSnapshot(f'AA:BB:CC:DD:EE:{i:02X}',f'Equipo {i}','/'+str(i),paired=True) for i in range(40)))
    api._apply_bluetooth(dict(bluetooth_payload(snapshot),session=11));QTest.qWait(320)
    assert win.property("cardHeight")==620
    win.findChild(QObject,'bluetooth-search').setProperty('text','ninguno');QTest.qWait(320)
    assert win.property("cardHeight")<400
    assert [p['height'] for op,p in requests if op=='panel.resize'][-1]==win.property("cardHeight")


def test_power_menu_and_confirmation_use_their_own_heights(load_panel):
    menu=QtPowerMenu(SimpleNamespace(_show_generation=11),None)
    api,win,requests,data=load_panel('Power','power',menu.snapshot(),430)
    menu_height=win.property("cardHeight");assert menu_height<430
    menu.pending='shutdown';menu.token='test'
    api._apply_power(menu.snapshot());QTest.qWait(320)
    assert win.property("cardHeight")<menu_height
    menu.reset();api._apply_power(menu.snapshot());QTest.qWait(320)
    assert win.property("cardHeight")==menu_height
    api._handle_push(Message(op='show',payload=dict(view='power',anchor=dict(popup_width=320,popup_max_height=260))))
    QTest.qWait(320)
    assert win.property("cardHeight")==260


@pytest.mark.parametrize('view',['power','network','bluetooth'])
def test_resize_keeps_top_left_and_ignores_obsolete_session(monkeypatch,view):
    panel=SimpleNamespace(geometry=dict(x=-500,y=55,width=320,height=430),max_height=430)
    host=SimpleNamespace(is_visible=True,current_view=view,_show_generation=4,**{view:panel})
    schedule=Mock();monkeypatch.setattr('shell.window_identity.schedule_hyprland_popup_box',schedule)
    payload=dict(view=view,height=240,session=4)
    encode_message(Message(op='panel.resize',payload=payload))
    assert resize_control_panel(host,payload)==dict(ok=True,height=240)
    assert panel.geometry==dict(x=-500,y=55,width=320,height=240)
    schedule.assert_not_called()
    resize_control_panel(host,payload);schedule.assert_not_called()
    assert not resize_control_panel(host,dict(payload,session=3))['ok']
    resize_control_panel(host,dict(payload,height=900));assert panel.geometry['height']==430


@pytest.mark.parametrize('payload',[dict(view='search',height=300,session=1),dict(view='power',height=True,session=1),dict(view='network',height=99,session=1),dict(view='bluetooth',height=500,session='1')])
def test_resize_protocol_rejects_invalid_requests(payload):
    with pytest.raises(BridgeError):encode_message(Message(op='panel.resize',payload=payload))



def test_place_uses_full_bar_height_during_fullscreen_retraction(monkeypatch):
    from shell.qt.host.panel_geometry import place_control_panel
    from shell.window_identity import MonitorRect
    monkeypatch.setattr('shell.window_identity.monitor_containing_point',lambda *_:MonitorRect(0,0,1920,1080))
    monkeypatch.setattr('shell.popup_spawn.publish_absolute_spawn',Mock())
    monkeypatch.setattr('shell.window_identity.schedule_hyprland_popup_box',Mock())
    host=SimpleNamespace(bar=SimpleNamespace(geometry=(0,-7,1920,55),monitor_geometry=(0,0,1920,1080)),_native_entry_enabled=lambda:False)
    placement,rect=place_control_panel(host,dict(x=1880,y=-7,width=26,height=49),'Test',offset=6)
    assert rect['y']==61


@pytest.mark.parametrize("view", ["power", "bluetooth", "network"])
def test_real_window_height_follows_animation_without_hidden_canvas(load_panel, view):
    if view == "power":
        menu = QtPowerMenu(SimpleNamespace(_show_generation=11), None)
        initial = menu.snapshot()
        menu.pending = "shutdown"
        menu.token = "test"
        shorter = menu.snapshot()
        name, limit = "Power", 430
    elif view == "bluetooth":
        initial = bluetooth_payload(bluetooth_snapshot())
        shorter = bluetooth_payload(replace(bluetooth_snapshot(), powered=False))
        name, limit = "Bluetooth", 620
    else:
        initial = network_payload(replace(network_snapshot(), ethernet=replace(network_snapshot().ethernet, connection_name="Perfil\n" * 12)))
        shorter = network_payload(network_snapshot())
        name, limit = "Network", 620
    api, win, requests, data = load_panel(name, view, initial, limit)
    sizing = win.findChild(QObject, "panel-sizing")
    start = sizing.property("visualHeight")
    requests.clear()
    getattr(api, "_apply_" + view)(dict(shorter, session=11))
    QTest.qWait(60)
    middle = sizing.property("visualHeight")
    target = sizing.property("targetHeight")
    assert target < middle < start
    assert win.height() == win.property("cardHeight")
    assert target < win.height() < start
    QTest.qWait(40)
    assert target < sizing.property("visualHeight") < middle
    painted = win.grabWindow()
    edge = int(sizing.property("visualHeight"))
    assert painted.height() == win.height() == win.property("cardHeight")
    assert painted.pixelColor(win.width() // 2, painted.height() - 8).alpha() > 0
    assert [p for op, p in requests if op == "panel.resize"]
    assert win.mask().isEmpty()
    # A rapid reversal starts at the current edge, without snapping.
    before = sizing.property("visualHeight")
    getattr(api, "_apply_" + view)(dict(initial, session=11))
    QTest.qWait(1)
    # Rebuilding the device model can consume a frame before reversal starts.
    # The edge must remain intermediate, never reset to either endpoint.
    assert target < sizing.property("visualHeight") < start
    QTest.qWait(320)
    assert sizing.property("visualHeight") == start
    assert win.property("cardHeight") == round(start)
    getattr(api, "_apply_" + view)(dict(shorter, session=11))
    QTest.qWait(320)
    assert win.property("cardHeight") == sizing.property("targetHeight")
    assert win.height() == sizing.property("targetHeight")
    assert win.mask().isEmpty()
    assert [p for op, p in requests if op == "panel.resize"][-1]["height"] == win.property("cardHeight")


def test_reduced_motion_snaps_and_stops_an_active_resize(load_panel):
    api, win, requests, data = load_panel("Bluetooth", "bluetooth", bluetooth_payload(bluetooth_snapshot()))
    sizing = win.findChild(QObject, "panel-sizing")
    api._apply_bluetooth(dict(bluetooth_payload(replace(bluetooth_snapshot(), powered=False)), session=11))
    QTest.qWait(50)
    assert sizing.property("animating")
    api._apply_theme_payload({"animation": {"enabled": False, "duration": 160}})
    QTest.qWait(10)
    assert not sizing.property("animating")
    assert sizing.property("visualHeight") == sizing.property("targetHeight") == win.property("cardHeight")
    api._apply_bluetooth(dict(bluetooth_payload(bluetooth_snapshot()), session=11))
    QTest.qWait(20)
    assert not sizing.property("animating")
    assert sizing.property("visualHeight") == sizing.property("targetHeight") == win.property("cardHeight")



def test_transient_card_geometry_is_sent_without_waiting_for_host_ui():
    from shell.qt.runtime.client import BridgeClient
    from shell.qt.bridge.protocol import decode_line
    client = BridgeClient()
    client._sock = Mock()
    payload = dict(view="power", height=304, session=1)
    client.notify("panel.resize", payload)
    message = decode_line(client._sock.sendall.call_args.args[0])
    assert message.op == "panel.resize" and message.payload == payload
    assert not message.id and not client._pending
