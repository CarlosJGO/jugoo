"""Bar cutover: service snapshots, routing, virtual anchors and actual QML input."""
import json
import os
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from shell.eventbus import EventBus
from shell.models import (ActiveWindow, AudioSnapshot, BluetoothSnapshot, HyprlandSnapshot,
                          MediaSnapshot, NetworkSnapshot, Workspace)
from shell.qt.bridge.protocol import BridgeError, Message, encode_message
from shell.qt.host.bar import QtBarHost
from shell.servicios.teclado.gatos import cargar_gato,cat_dir
from shell.servicios.sistema.system import SystemStats
from shell.window_identity import BarAnchor


@pytest.fixture
def bar(monkeypatch):
    monkeypatch.setattr("shell.qt.host.bar.GLib.timeout_add", lambda *args: 0)
    # The bar whole from the first frame; its entrance is in test_entrada_barra.py.
    monkeypatch.setattr("shell.config.SHELL_ANIMATIONS_ENABLED", False)
    active = ActiveWindow("0x1", "terminal", "Terminal", "Prueba", "utilities-terminal")
    shell = NS(event_bus=EventBus(), bar_anchors=defaultdict(BarAnchor),
               media_service=Mock(display_mode="window", snapshot=MediaSnapshot.empty(), transport_busy=False),
               hyprland=Mock(monitor_has_fullscreen=Mock(return_value=False), visible_special_workspace_names=frozenset(), snapshot=HyprlandSnapshot((Workspace(1,"1",True,(),(),None), Workspace(-3,"special:scratch",False,(),(),None)),active)),
               audio_service=Mock(snapshot=AudioSnapshot(())),audio_visualizer=Mock(),
               network_service=Mock(snapshot=NetworkSnapshot.empty()),
               bluetooth_service=Mock(snapshot=BluetoothSnapshot.empty()),
               stats_controller=Mock(last=SystemStats()),
               keyboard_cat=Mock(tecleando=False,gato=cargar_gato(cat_dir("morado")),cuadro=cat_dir("morado")/"idle/1.svg",viaje=0,pose=0,girado=False,fluido=None,patas=cargar_gato(cat_dir("morado")).patas,palmas=(),posturas=cargar_gato(cat_dir("morado")).posturas[0],habla=(),habla_hasta=0,animador=Mock(otra=False),minutos_paseo=None),
               tray_service=Mock(snapshots=()),
               notification_service=Mock(unread_count=0,paused=False),
               settings_manager=Mock(),
               tasks_service=Mock(snapshot=NS(pending_today_count=2)),
               
               calendar_controller=Mock(), pinned_apps_controller=Mock(), media_controller=Mock(),
               control_center_controller=Mock(), toggle_workspace_panel=Mock(), color_service=Mock(),
               toggle_settings=Mock(),toggle_radial_launcher_from_bar=Mock(),toggle_session=Mock(),toggle_notifications=Mock())
    shell.settings_manager.get.return_value=""
    center=NS(_theme_payload=lambda: {},_server=Mock(client_count=1),_dispatch_main=lambda f:f(),start_if_needed=Mock())
    instance=QtBarHost(shell,center)
    yield instance
    instance.close()


def test_an_open_special_is_painted_without_asking_hyprland(bar):
    snapshot = bar.shell.hyprland.snapshot
    bar.shell.hyprland.snapshot = HyprlandSnapshot(
        (snapshot.workspaces[0], Workspace(-3, "special:scratch", False, (), (), None, is_special=True)), snapshot.active_window)
    assert not bar.snapshot()["workspaces"][1]["special_active"]
    bar.shell.hyprland.visible_special_workspace_names = frozenset({"special:scratch"})
    bar.bus.emit("workspace_changed", None)
    assert bar.snapshot()["workspaces"][1]["special_active"]
    bar.shell.hyprland.get_visible_special_workspace_names.assert_not_called()


def test_snapshot_uses_existing_services_and_keeps_empty_special_workspaces(bar):
    payload=bar.snapshot()
    json.dumps(payload)
    assert payload["media"]["title"] == "Terminal"
    assert [w["id"] for w in payload["workspaces"]] == [1,-3]
    assert payload["workspaces"][1]["empty_icon"] == "view-restore-symbolic"
    assert payload["tasks"]["count"] == 2
    assert payload["stats"]["cpu"] is None
    bar.shell.system_stats = Mock()
    bar.publish();bar.publish()
    bar.shell.system_stats.read.assert_not_called()
    assert len([c for c in bar.center._server.broadcast.call_args_list if c.args[0].op == "bar.state"]) == 1


def _sent(bar):
    """Messages broadcast since the last call, as (op, payload)."""
    calls=[(c.args[0].op,c.args[0].payload) for c in bar.center._server.broadcast.call_args_list]
    bar.center._server.broadcast.reset_mock()
    return calls


def _stats(cpu=10.0,temperature=48.0,available=6*1024**3):
    from shell.servicios.sistema.system import CpuStats,MemoryStats
    return SystemStats(cpu=CpuStats(cpu,temperature),memory=MemoryStats(total_bytes=8*1024**3,available_bytes=available))


def test_invisible_changes_send_nothing_and_stats_travel_alone(bar,monkeypatch):
    battery=dict(visible=True,percent=80,icon="battery",state="",tooltip="2 h 10 min")
    monkeypatch.setattr(QtBarHost,"_battery_payload",staticmethod(lambda: dict(battery)))
    # A clock without minutes, so that the test cannot straddle one.
    monkeypatch.setattr("shell.qt.host.bar.config.CLOCK_TIME_FORMAT","hora")
    stats=bar.shell.stats_controller
    stats.last=_stats(cpu=10.1);bar.publish()
    assert [op for op,_ in _sent(bar)]==["bar.state"]
    stats.last=_stats(cpu=10.4,temperature=48.2,available=6*1024**3-1024);battery["tooltip"]="2 h 9 min"
    bar.publish()
    assert _sent(bar)==[]
    stats.last=_stats(cpu=10.5)
    bar.publish()
    (op,payload),=_sent(bar)
    assert op=="bar.live" and list(payload)==["stats"] and payload["stats"]["cpu"]==11
    battery["percent"]=79
    bar.publish()
    (op,payload),=_sent(bar)
    assert op=="bar.state" and payload["battery"]["tooltip"]=="2 h 9 min" and payload["stats"]["cpu"]==11


def test_background_title_change_does_not_resend_the_bar(bar,monkeypatch):
    from shell.models import Window
    monkeypatch.setattr("shell.qt.host.bar.config.CLOCK_TIME_FORMAT","hora")
    monkeypatch.setattr("shell.qt.host.bar.config.APP_DOCK_ENABLED",True)
    active=bar.shell.hyprland.snapshot.active_window
    def titled(title):
        window=Window("0x2","zen",title,1,application_name="Zen",icon="zen")
        bar.shell.hyprland.snapshot=HyprlandSnapshot((Workspace(1,"1",True,(window,),("zen",),None),),active)
    titled("Uno");bar.publish();_sent(bar)
    titled("Dos");bar.publish()
    (op,payload),=_sent(bar)
    assert op=="bar.live" and list(payload)==["dock"] and payload["dock"]["apps"][0]["tooltip"]=="Zen\nDos"


def test_key_press_moves_the_cat_without_a_snapshot(bar):
    cat=bar.shell.keyboard_cat
    bar.publish();_sent(bar)
    snapshot=bar.snapshot;bar.snapshot=Mock(side_effect=AssertionError)
    cat.tecleando=True;cat.cuadro=cat.gato.estados["teclear"][0]
    bar.bus.emit("keyboard_cat_frame",None)
    bar.bus.emit("keyboard_cat_frame",None)  # same frame again
    (op,payload),=_sent(bar)
    assert op=="bar.live" and payload["cat"]["typing"] and payload["cat"]["source"].endswith("/morado/teclear/1.svg")
    bar.snapshot=snapshot
    bar.publish()
    assert not [p for _op,p in _sent(bar) if "cat" in p and _op=="bar.live"]


def test_the_paws_travel_alone_and_never_say_which_key(bar):
    bar.publish();_sent(bar)
    paws={"down":[True,False],"hit":0}
    bar.bus.emit("keyboard_cat_paws",paws)
    assert _sent(bar)==[("bar.paws",paws)]
    bar.close();_sent(bar)
    bar.bus.emit("keyboard_cat_paws",paws)
    assert not _sent(bar)


def test_native_geometry_drives_the_popup_anchors(bar):
    anchor=bar.shell.bar_anchors["power"]
    payload=dict(kind="layout", monitor="DP-1",geometry=[-1920,0,1920,55],anchors={"power":[-40,8,30,40]})
    bar.handle(payload)
    from shell.window_identity import anchor_button_geometry
    geometry=anchor_button_geometry(anchor)
    assert (geometry.left,geometry.bottom)==(-40,48)
    assert bar.ready
    bar.shell.color_service.set_bar_inset.assert_called_once_with(55)
    bar.center._server.client_count=0
    bar.publish=Mock()
    bar.tick()
    assert anchor_button_geometry(anchor) is None
    assert not bar.ready


def test_each_block_and_button_opens_its_own_thing(bar):
    for target,button in [("radial",1),("radial",3),("power",1),("power",3),("settings",1),("clock",1),("tasks",1),
                          ("memory",1),("memory",3),("sound",1),("network",1),("network",3),("bluetooth",1),
                          ("bluetooth",3),("media",1),("media",3),("workspace:1",3),("workspace:99",3)]:
        bar.handle(dict(kind="click",target=target,button=button))
    bar.shell.toggle_radial_launcher_from_bar.assert_called_once()
    bar.shell.pinned_apps_controller.toggle_popup.assert_called_once()
    bar.shell.toggle_session.assert_called_once()
    bar.shell.toggle_settings.assert_called_once()
    bar.shell.calendar_controller.toggle_popup.assert_called_once()
    bar.shell.stats_controller.toggle_popup.assert_called_once()
    bar.shell.toggle_notifications.assert_called_once()
    panels=bar.shell.control_center_controller
    panels.toggle_tasks_panel.assert_called_once()
    panels.toggle_network_panel.assert_called_once()
    panels.toggle_bluetooth_panel.assert_called_once()
    bar.shell.network_service.toggle_ethernet.assert_called_once()
    bar.shell.bluetooth_service.toggle_powered.assert_called_once()
    assert [c.args for c in bar.shell.media_controller.open_popup_for_mode.call_args_list]==[("window",),("player",)]
    bar.shell.toggle_workspace_panel.assert_called_once_with(1)


def test_a_reroll_is_saved_as_the_chosen_cat(bar):
    bar.shell.keyboard_cat.rotar=Mock(return_value="blanco")
    bar.handle(dict(kind="click",target="cat_reroll",button=1))
    bar.shell.settings_manager.set.assert_called_once_with("barra.keyboard_cat_style","blanco")


def test_the_cat_is_asked_to_change(bar):
    bar.handle(dict(kind="click",target="cat_change",button=1))
    bar.shell.keyboard_cat.transformar.assert_called_once_with()


def test_workspace_click_and_validated_reordering(bar):
    events=[]
    bar.bus.subscribe("workspace_reorder_requested",events.append)
    asked=[]
    bar.bus.subscribe("workspace_requested",asked.append)
    bar.handle(dict(kind="click",target="workspace:-3",button=1))
    bar.handle(dict(kind="click",target="workspace:99",button=1))
    assert asked==[-3]
    bar.handle(dict(kind="reorder",source=1,destination=-3))
    assert events==[]
    ws=Workspace(2,"2",False,(),(),None)
    bar.shell.hyprland.snapshot=HyprlandSnapshot(bar.shell.hyprland.snapshot.workspaces+(ws,),bar.shell.hyprland.snapshot.active_window)
    bar.handle(dict(kind="reorder",source=1,destination=2))
    assert events==[dict(source_workspace=1,target_workspace=2)]


@pytest.mark.parametrize("payload",[
    dict(kind="layout",geometry=[0,0,1920,-1]),dict(kind="layout",geometry=[0,0,1920,55],anchors={"power":[0,0,0,20]}),
    dict(kind="click",target="power",button=True),dict(kind="reorder",source="1",destination=2),
    dict(kind="scroll",target="tray:app",delta=float("nan")),dict(kind="menu_activate",generation=0,id="id"),
])
def test_protocol_rejects_invalid_bar_input(payload):
    with pytest.raises(BridgeError): encode_message(Message(op="bar.event",payload=payload))


def test_tray_tree_keeps_checks_submenus_and_blocks_stale_actions(bar):
    import gi
    gi.require_version("Dbusmenu","0.4")
    from gi.repository import Dbusmenu, GLib
    from shell.qt.host.tray_menu import QtTrayMenu
    root=Dbusmenu.Menuitem.new_with_id(0)
    item=Dbusmenu.Menuitem.new_with_id(3)
    item.property_set("label","_Activado")
    item.property_set("toggle-type","checkmark")
    item.property_set_int("toggle-state",1)
    root.child_append(item)
    tree=QtTrayMenu.serialize(root)
    assert tree[0]["checked"] and tree[0]["enabled"]
    client=Mock();client.get_root.return_value=root
    bar.menu.client=client
    assert not bar.menu.event(dict(kind="menu_activate",generation=-1,id=3))["ok"]
    assert bar.menu.client is client


def test_tray_menu_clients_follow_the_icons(bar,monkeypatch):
    from shell.qt.host import tray_menu
    new=Mock(side_effect=lambda *key: NS(key=key,get_root=lambda: None))
    monkeypatch.setattr(tray_menu.Dbusmenu.Client,"new",new)
    item=lambda address,path="/menu": NS(address=address,menu_bus=":1.9",menu_path=path,item_is_menu=False)
    a,b,plain=item("a"),item("b"),item("c",path="")
    bar.menu.sync((a,b,plain));bar.menu.sync((a,plain))
    assert new.call_count==2 and set(bar.menu._clients)=={"a"}
    bar.shell.tray_service.snapshots=(a,plain)
    bar.handle(dict(kind="click",target="tray:a",button=3,rect=[5,0,20,30]))
    assert bar.menu.client.key==(":1.9","/menu") and bar.menu.address=="a"
    bar.handle(dict(kind="click",target="tray:c",button=3,rect=[30,0,20,30]))
    assert bar.menu.client is None
    bar.shell.tray_service.context_menu.assert_called_once_with("c",30,30)


def test_qml_bar_loads_all_blocks_and_delivers_clicks_without_recreating_workspaces(bar):
    from PyQt6.QtCore import QUrl,QPoint,Qt
    from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.qt.runtime.icons_provider import ThemeIconProvider,configure_icon_theme
    from shell.tests.qt_support import gui_application
    app=gui_application();api=CenterApi();api._connected=True
    requests=[]
    api._safe_request=lambda op,data:requests.append((op,data)) or {}
    qmlRegisterSingletonInstance("Jugoo.Center",1,0,"CenterApi",api)
    engine=QQmlApplicationEngine();assert configure_layer_shell(engine)
    root=Path(__file__).parents[1]/"qt/qml"
    engine.addImportPath(str(root));configure_icon_theme();engine.addImageProvider("themeIcon",ThemeIconProvider())
    warnings=[];engine.warnings.connect(lambda rows:warnings.extend(row.toString() for row in rows))
    engine.load(QUrl.fromLocalFile(str(root/"BarWindow.qml")))
    engine.load(QUrl.fromLocalFile(str(root/"TrayMenuWindow.qml")))
    assert len(engine.rootObjects())==2,warnings
    window=engine.rootObjects()[0]
    api._handle_push(Message(op="bar.state",payload=bar.snapshot()))
    window.setWidth(1920);QTest.qWait(300)  # the first layout takes ~115 ms
    assert window.isVisible()
    layouts=[p for op,p in requests if op=="bar.event" and p["kind"]=="layout"]
    assert layouts and "workspace:-3" in layouts[-1]["anchors"]
    anchors=layouts[-1]["anchors"]
    x,y,w,h=anchors["power"]
    QTest.mouseClick(window,Qt.MouseButton.LeftButton,pos=QPoint(x+w//2,y+h//2))
    assert any(p.get("target")=="power" and p["kind"]=="click" for op,p in requests)
    # Every click on the cat is a caress, however many: nothing else.
    from PyQt6.QtCore import QObject,QPointF
    slot=window.findChild(QObject,"bar-cat-slot");spot=slot.mapToScene(QPointF(slot.property("width")/2,slot.property("height")/2)).toPoint()
    for _ in range(3): QTest.mouseClick(window,Qt.MouseButton.LeftButton,pos=spot)
    assert len([p for _op,p in requests if p.get("target")=="cat_pet"])==3
    assert not [p for _op,p in requests if p.get("target")=="cat"]
    # bar.live touches its own section; state and theme stay as they were.
    api=engine.singletonInstance("Jugoo.Center","CenterApi")
    changes=[];window.stateChanged.connect(lambda: changes.append("state"));window.colorChanged.connect(lambda *_: changes.append("color"))
    frame=bar.snapshot()["cat"]["source"].replace("idle/1","teclear/1")
    api._handle_push(Message(op="bar.live",payload={"cat":{"enabled":True,"typing":True,"source":frame}}))
    cat=window.findChild(QObject,"bar-keyboard-cat")
    assert cat.property("typing") and cat.property("source").toString()==frame
    assert window.property("live").toVariant()["stats"]
    assert changes==[]
    api._handle_push(Message(op="bar.state",payload=bar.snapshot()))
    QTest.qWait(30)
    assert changes==["state"] and not cat.property("typing")
    api._handle_push(Message(op="bar.state",payload=bar.snapshot()|{"theme":{"colors":{"background":"#123456"}}}))
    assert "color" in changes and window.color().name()=="#123456"
    assert not [w for w in warnings if "not a wayland window" not in w]
    window.hide();engine.rootObjects()[1].hide();engine.deleteLater();app.processEvents()


def _cat_bar(bar, width, scales=None, **changes):
    """The real bar with the cat allowed to walk; returns what the test needs."""
    from PyQt6.QtCore import QObject,QPoint,QUrl
    from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.qt.runtime.icons_provider import ThemeIconProvider,configure_icon_theme
    from shell.tests.qt_support import gui_application
    app=gui_application();api=CenterApi();api._connected=True;requests=[]
    api._safe_request=lambda op,data:requests.append((op,data)) or {}
    qmlRegisterSingletonInstance("Jugoo.Center",1,0,"CenterApi",api)
    engine=QQmlApplicationEngine();assert configure_layer_shell(engine)
    root=Path(__file__).parents[1]/"qt/qml"
    engine.addImportPath(str(root));configure_icon_theme();engine.addImageProvider("themeIcon",ThemeIconProvider())
    warnings=[];engine.warnings.connect(lambda rows:warnings.extend(row.toString() for row in rows))
    engine.load(QUrl.fromLocalFile(str(root/"BarWindow.qml")))
    api=engine.singletonInstance("Jugoo.Center","CenterApi")
    window=engine.rootObjects()[0]
    bar.shell.keyboard_cat.minutos_paseo=(5,5)
    state=bar.snapshot()|{"widget_scales":scales or {}}|changes
    api._handle_push(Message(op="bar.state",payload=state));window.setWidth(width);QTest.qWait(300)
    def cat(**changes):
        state["cat"]=state["cat"]|changes
        api._handle_push(Message(op="bar.live",payload={"cat":state["cat"]}))
    def push(section): api._handle_push(Message(op="bar.live",payload=section))
    def close():
        assert not [w for w in warnings if "not a wayland window" not in w],warnings
        window.hide();engine.deleteLater();app.processEvents()
    return NS(window=window,stroll=window.findChild(QObject,"bar-cat-stroll"),cat=cat,push=push,requests=requests,close=close,wait=QTest.qWait,
              find=lambda name:window.findChild(QObject,name),QTest=QTest,QPoint=QPoint)


@pytest.mark.parametrize("width,scales",[(1920,{}),(1366,{"cat":1.3}),(1100,{})])
def test_the_cat_fits_in_its_four_places_without_touching_the_blocks(bar,width,scales):
    from PyQt6.QtCore import QPointF
    many=tuple(Workspace(n,str(n),n==1,(),(),None) for n in range(1,6))
    bar.shell.hyprland.snapshot=HyprlandSnapshot(many,bar.shell.hyprland.snapshot.active_window)
    q=_cat_bar(bar,width,scales)
    slot=q.find("bar-cat-slot");strip={}
    def span(item):
        a=item.mapToScene(QPointF(0,0)).x();return a,item.mapToScene(QPointF(item.property("width"),0)).x()
    def anchors():
        q.wait(60)
        rects=[p for op,p in q.requests if op=="bar.event" and p["kind"]=="layout"][-1]["anchors"]
        return {k:(r[0]-q.window.x(),r[0]-q.window.x()+r[2]) for k,r in rects.items()}
    for place in ("home","before","after","status"):
        q.stroll.setProperty("room",place);q.stroll.setProperty("place",place)
        blocks=anchors();left,right=span(slot);strip[place]=blocks["workspace:1"]
        assert right-left>50 and left>=blocks["radial"][1]-1
        for key,(a,b) in blocks.items():
            assert right<=a+1 or left>=b-1,(place,key,(left,right),(a,b))
        first,last=blocks["workspace:1"][0],blocks["workspace:5"][1]
        assert {"home":right<=first,"before":0<=first-right<=16,"after":0<=left-last<=16,"status":0<=blocks["sound"][0]-right<=16}[place]
    if width==1920:  # room to spare: the workspaces stay where they were
        assert len({round(x[0]) for x in strip.values()})==1
    q.close()


def test_the_voice_of_the_cat_lasts_as_long_as_its_mouth_moves(bar,monkeypatch):
    from shell.tests.qt_support import esperar
    voice=Mock();monkeypatch.setattr("shell.servicios.audio.voz.Voz",lambda:voice)
    q=_cat_bar(bar,1366);kira=cat_dir("kira");sounds=voice.decir.call_args_list
    q.cat(source=(kira/"idle/1.svg").as_uri(),layers=(kira/"patas").as_uri());q.wait(200)
    assert not voice.mock_calls
    q.cat(talk=(kira/"hablando").as_uri(),mouths=len(cargar_gato(kira).estados["hablando"]))
    assert esperar(lambda:len([c for c in sounds if c.args[1]])>4)
    assert {c.args[0] for c in sounds}=={"kira"} and sounds[0].args[1]==0 and not voice.callar.called
    q.cat(talk="",mouths=0);said=len(sounds)
    assert voice.callar.called
    q.wait(400)
    assert len(sounds)==said
    q.close()


@pytest.mark.parametrize("width,scale",[(1920,1),(1366,1.3)])
def test_the_download_ring_sits_beside_the_cat_and_goes_with_it(bar,width,scale):
    from PyQt6.QtCore import QPointF
    downloads={"active":True,"percent":40,"progress":0.4,"cuts":[],"waiting":False,"tooltip":"a"}
    q=_cat_bar(bar,width,{"cat":scale},downloads=downloads);q.wait(900)
    layer,ring,slot=q.find("jugoo-qt-bar-cat"),q.find("bar-download-ring"),q.find("bar-cat-slot")
    assert q.find("bar-keyboard-cat").property("visible") and ring.property("opacity")==1
    def beside():
        end=layer.property("across")+layer.property("spare")+51*scale
        start=layer.property("across")+ring.mapToScene(QPointF(0,0)).x()
        assert 0<start-end<12 and ring.mapToScene(QPointF(ring.property("width"),0)).x()<=layer.width()
        return start,start+ring.property("width")*scale
    for place in ("home","before","after","status"):
        q.stroll.setProperty("room",place);q.stroll.setProperty("place",place);q.wait(60)
        start,end=beside();left=slot.mapToScene(QPointF(0,0)).x()
        rects=[p for op,p in q.requests if op=="bar.event" and p["kind"]=="layout"][-1]["anchors"]
        for key,r in rects.items():
            a=r[0]-q.window.x()
            assert end<=a+1 or left>=a+r[2]-1,(place,key,(left,end),r)
    # Walking it stays at its side, and it does not paint the bar either.
    q.stroll.setProperty("room","home");q.stroll.setProperty("place","home");q.wait(60)
    q.find("bar-theme-surface").setProperty("still",True)
    q.stroll.setProperty("target","status");q.cat(walk=4000);q.wait(1200)
    painted=[];q.window.afterRendering.connect(lambda:painted.append(1))
    before=beside()[0];q.wait(500);assert beside()[0]>before+20 and len(painted)<=1
    q.wait(2700);q.cat(walk=0);q.wait(600)
    # When everything finishes it leaves, and its room closes.
    wide=q.stroll.property("berth")
    q.push({"downloads":downloads|{"active":False}});q.wait(500)
    assert not ring.property("visible") and wide>q.stroll.property("berth")==pytest.approx(51*scale+8)
    # Without a cat it is there on its own.
    q.cat(enabled=False);q.push({"downloads":downloads});q.wait(600)
    assert layer.isVisible() and ring.property("visible") and not q.find("bar-keyboard-cat").property("visible")
    assert layer.property("across")+ring.mapToScene(QPointF(0,0)).x()==pytest.approx(q.stroll.property("at"),abs=1)
    q.close()


def test_the_cat_walks_to_another_place_and_does_not_listen_on_the_way(bar):
    from PyQt6.QtCore import QObject,QPointF
    q=_cat_bar(bar,1920)
    slot,picture=q.find("bar-cat-slot"),q.find("keyboard-cat-picture")
    middle=lambda: slot.mapToScene(QPointF(slot.property("width")/2,slot.property("height")/2)).toPoint()
    click=lambda: q.QTest.mouseClick(q.window,__import__("PyQt6.QtCore",fromlist=["Qt"]).Qt.MouseButton.LeftButton,pos=middle())
    of=lambda kind,target: [p for op,p in q.requests if op=="bar.event" and p["kind"]==kind and p.get("target")==target]
    home=middle().x();begin=q.stroll.property("at");at=lambda: home+q.stroll.property("at")-begin
    from PyQt6.QtCore import QMetaObject
    ask=lambda: QMetaObject.invokeMethod(q.stroll,"ask")
    ask();q.wait(50)
    assert len(of("walk","cat"))==1 and middle().x()==home  # it waits for the host
    q.stroll.setProperty("target","status");q.cat(walk=1000);q.wait(300)
    assert home+20<at() and middle().x()==home and not picture.property("mirror")
    click();ask()
    assert not of("click","cat_pet") and len(of("walk","cat"))==1
    q.wait(800);q.cat(walk=0);q.wait(550)
    assert q.stroll.property("place")=="status" and not q.stroll.property("moving")
    far=middle().x();assert far>home+500
    click();assert len(of("click","cat_pet"))==1
    q.wait(520)
    # Back, looking to the left, and cut short: it stays at the nearest place.
    q.stroll.setProperty("target","home");q.cat(walk=2000);q.wait(200)
    assert at()<far and not picture.property("mirror")
    q.cat(walk_turned=True);q.wait(30);assert picture.property("mirror")
    q.cat(walk=0,walk_turned=False);q.wait(1000)
    assert q.stroll.property("place")=="status" and not picture.property("mirror")
    # It stands still while it changes shape, with its place still open; at the end, only
    # once it no longer looks like walking (the last two thirds).
    q.wait(520);far=middle().x()
    q.stroll.setProperty("target","after");q.cat(walk=1500,walk_pose=400);q.wait(250)
    assert middle().x()==far and q.stroll.property("room")=="status"
    q.wait(350);assert at()<far
    q.wait(500);gliding=q.stroll.property("at");q.wait(140);there=q.stroll.property("at");q.wait(120)
    assert gliding-there>5 and q.stroll.property("moving") and abs(q.stroll.property("at")-there)<=1
    q.wait(300);q.cat(walk=0,walk_pose=0);q.wait(550)
    assert q.stroll.property("place")=="after"
    # Turned off, it goes back to its usual place.
    q.cat(walk_minutes=0);q.wait(1100)
    assert abs(middle().x()-home)<=1
    q.close()


def test_new_clothes_are_not_another_cat(bar):
    q=_cat_bar(bar,1366);swap=q.find("keyboard-cat-swap");tux=cat_dir("tux");dressed=tux/"trajes/01_redhat"
    q.cat(source=(tux/"idle/1.svg").as_uri());q.wait(60)
    assert swap.property("running")
    q.wait(2500);assert not swap.property("running")
    q.cat(source=(dressed/"idle/1.svg").as_uri());q.wait(60)
    assert not swap.property("running") and q.find("keyboard-cat-picture").property("source").toString().endswith("01_redhat/idle/1.svg")
    # And it leaves as it is dressed.
    q.cat(source=(cat_dir("kira")/"idle/1.svg").as_uri());q.wait(60)
    assert swap.property("running")
    q.close()


def test_nothing_the_cat_does_paints_the_bar_again(bar):
    q=_cat_bar(bar,1366);cat=bar.shell.keyboard_cat.gato;layer=q.find("jugoo-qt-bar-cat")
    q.find("bar-theme-surface").setProperty("still",True)
    assert layer.isVisible() and q.find("bar-keyboard-cat").window() is layer
    q.cat(source=cat.estados["idle"][0].as_uri());q.wait(400)
    painted={"bar":0,"cat":0}
    q.window.afterRendering.connect(lambda:painted.__setitem__("bar",painted["bar"]+1))
    layer.afterRendering.connect(lambda:painted.__setitem__("cat",painted["cat"]+1))
    def during(ms,least):
        painted.update(bar=0,cat=0);q.wait(ms)
        assert painted["bar"]<=1 and painted["cat"]>=least,painted
    folder,ms=cat.fluidos["idle"]
    q.cat(rig=folder.as_uri(),rig_ms=ms);during(500,8)
    q.cat(rig="",rig_ms=0);q.cat(source=cat.estados["saludar"][5].as_uri());during(200,1)
    # On its way, once its place has closed behind it.
    folder,ms=cat.fluidos["caminar"]
    q.stroll.setProperty("target","status")
    q.cat(source=cat.estados["caminar"][3].as_uri(),rig=folder.as_uri(),rig_ms=ms,walk=4000);q.wait(900)
    across=layer.property("across");during(700,15);assert layer.property("across")>across+20
    q.close()


@pytest.mark.parametrize("height,scale",[(40,1),(55,1.3)])
def test_no_cat_is_cut_by_the_edges_of_its_layer_when_it_dances(bar,height,scale):
    from PyQt6.QtCore import QMetaObject
    from shell.servicios.teclado.gatos import available_cats
    q=_cat_bar(bar,1366,{"cat":scale},height=height);layer=q.find("jugoo-qt-bar-cat");cat=q.find("bar-keyboard-cat")
    assert layer.property("across")+layer.property("spare")==round(q.stroll.property("at"))
    def edges():
        image=layer.grabWindow();return image.width(),max(image.pixelColor(x,y).alpha() for x in (0,image.width()-1) for y in range(image.height()))
    # Nor the smoke, when one takes over from another in the middle of a dance.
    q.cat(source=cat_dir("kira").as_uri()+"/idle/1.svg");swap=q.find("keyboard-cat-swap");clock=q.find("cat-swap-clock")
    clock.setProperty("paused",True)
    for angle in (-5,5):
        cat.setProperty("danceAngle",angle);cat.setProperty("bounce",1)
        for t in range(150,720,30):
            swap.setProperty("t",t);assert edges()[1]==0,(t,angle)
    for name in available_cats():
        own=cargar_gato(cat_dir(name));moves,ms=own.fluidos.get("bailar",(None,0))
        q.cat(source=own.estados["bailar"][0].as_uri(),rig=moves.as_uri() if moves else "",rig_ms=ms);QMetaObject.invokeMethod(clock,"complete");q.wait(500 if name==available_cats()[0] else 30)
        for angle in (-5,5):
            cat.setProperty("danceAngle",angle);cat.setProperty("bounce",1);q.wait(20)
            width,side=edges();assert not swap.property("running") and width>51*scale+10 and side==0,(name,angle)
    q.close()


def test_the_wait_between_walks_is_drawn_from_the_range(bar):
    q=_cat_bar(bar,1920);wait=lambda: q.stroll.property("wait")/60000
    assert wait()==5
    q.cat(walk_minutes=3,walk_minutes_max=9);q.wait(30)
    waits=[]
    for _ in range(12):  # every walk draws the next wait
        q.cat(walk=1);q.wait(5);waits.append(wait());q.cat(walk=0);q.wait(5)
    assert all(3<=w<=9 for w in waits) and len(set(waits))>6
    before=wait();q.cat(typing=True);q.wait(20)
    assert wait()==before  # other news of the cat do not start it over
    q.close()


def test_right_click_on_the_cat_opens_its_menu(bar):
    from PyQt6.QtCore import QPointF,Qt
    q=_cat_bar(bar,1920);slot=q.find("bar-cat-slot");menu=q.find("jugoo-qt-cat-menu")
    middle=lambda item: item.mapToScene(QPointF(item.property("width")/2,item.property("height")/2)).toPoint()
    right=lambda: q.QTest.mouseClick(q.window,Qt.MouseButton.RightButton,pos=middle(slot))
    def line(key):  # they hang from their item, not from the object tree
        todo=[menu.contentItem()]
        while todo:
            item=todo.pop()
            if item.objectName()=="cat-menu:"+key: return item
            todo+=item.childItems()
    pick=lambda key: q.QTest.mouseClick(menu,Qt.MouseButton.LeftButton,pos=middle(line(key)))
    sent=lambda kind,target="cat": [p for op,p in q.requests if op=="bar.event" and p["kind"]==kind and p.get("target")==target]
    assert not menu.isVisible()
    right();q.wait(300)
    assert menu.isVisible() and menu.property("opened") and not sent("walk") and not sent("click")
    # Under the cat, small, and without the keyboard.
    cat=q.stroll.property("at")+51/2
    assert abs(menu.property("left")+menu.width()/2-cat)<=1 and menu.width()<150 and menu.height()<110
    assert menu.flags()&Qt.WindowType.WindowDoesNotAcceptFocus
    right();q.wait(250);assert not menu.isVisible()  # the same click puts it away
    right();q.wait(300);pick("update");q.wait(250)
    assert len(sent("click"))==1 and not menu.isVisible() and not sent("walk")
    right();q.wait(300);pick("reroll");q.wait(250)
    assert len(sent("click","cat_reroll"))==1 and not menu.isVisible()
    right();q.wait(300);pick("walk");q.wait(30)
    assert len(sent("walk"))==1 and len(sent("click"))==1
    # Only one with two souls can be asked to change.
    assert line("change") is None
    q.cat(two_souls=True);right();q.wait(300);kept=line("change");q.cat(typing=True);q.wait(30)
    assert line("change") is kept  # its news do not build the lines again under the mouse
    pick("change");q.wait(250);q.cat(two_souls=False,typing=False)
    assert len(sent("click","cat_change"))==1 and not menu.isVisible()
    # On its way there is no menu.
    q.stroll.setProperty("target","before");q.cat(walk=400);q.wait(100);right();q.wait(30)
    assert not menu.property("opened")
    q.wait(400);q.cat(walk=0);q.wait(650)
    # The mouse goes elsewhere: it leaves by itself, but not at once.
    q.QTest.mouseMove(q.window,middle(slot));right();q.wait(300);assert menu.property("opened")
    q.QTest.mouseMove(q.window,q.QPoint(1500,20));q.wait(200);assert menu.property("opened")
    q.wait(450);assert not menu.property("opened")
    # A caress puts it away too.
    right();q.wait(60);q.QTest.mouseClick(q.window,Qt.MouseButton.LeftButton,pos=middle(slot))
    assert not menu.property("opened") and len(sent("click","cat_pet"))==1
    # With the walks turned off it still goes, and stays where it went.
    q.cat(walk_minutes=0);q.wait(1100);assert q.stroll.property("place")=="home"
    right();q.wait(300);pick("walk");q.wait(30);assert len(sent("walk"))==2
    q.stroll.setProperty("target","after");q.cat(walk=400);q.wait(500);q.cat(walk=0);q.wait(700)
    assert q.stroll.property("place")=="after" and not q.stroll.property("moving")
    q.close()


def test_walk_requests_are_checked_and_reach_the_cat(bar):
    encode_message(Message(op="bar.event",payload=dict(kind="walk",distance=300)))
    for bad in (0,-3,1.5,"9",None):
        with pytest.raises(BridgeError): encode_message(Message(op="bar.event",payload=dict(kind="walk",distance=bad)))
    bar.handle(dict(kind="walk",distance=300))
    bar.shell.keyboard_cat.pasear.assert_called_once_with(300)


def test_retract_uses_stable_monitor_origin_while_a_layout_ack_is_in_flight(bar):
    from shell.controllers.bar_retract import BarRetractController
    bar.ready=True
    bar.geometry=(-1920,-10,1920,55)
    bar.monitor_geometry=(-1920,0,1920,1080)
    bar.retract=24  # New target, but geometry still contains the previous frame.
    controller=BarRetractController.__new__(BarRetractController)
    controller._shell=NS(qt_bar=bar)
    assert controller._bar_monitor_geometry()==(-1920,0,1920,55)


def test_dead_qt_child_does_not_block_recovery_even_before_it_is_reaped(monkeypatch):
    from shell.qt.host.process import pid_alive
    monkeypatch.setattr("shell.qt.host.process.os.kill",lambda pid,signal:None)
    monkeypatch.setattr("shell.qt.host.process.Path.read_text",lambda self: "123 (python3) Z 10 0 0")
    assert not pid_alive(123)


def test_window_mode_preserves_browser_mpris_while_transport_targets_rustica(bar):
    player=NS(bus_name="org.mpris.MediaPlayer2.browser",identity="Browser",title="Vídeo",artist="Canal",album="",has_track=True,status="playing",is_playing=True,url="",artwork_path="")
    bar.shell.media_service.snapshot=NS(active=player,players=(player,),has_media=True)
    payload=bar.snapshot()["media"]
    assert payload["title"]=="Vídeo"
    assert payload["show_spectrum"]
    assert not payload["playing"]  # The button controls Rustica.
    assert payload["volume"] is None


def test_the_dance_ends_with_the_sound_whatever_the_player_says(bar,monkeypatch):
    from shell.models import AudioVisualizerSnapshot
    now=[100.0];timers=[]
    monkeypatch.setattr("shell.qt.host.bar.time.monotonic",lambda: now[0])
    monkeypatch.setattr("shell.qt.host.bar.suena_musica",lambda *_a: True)  # a browser that never closes its stream
    monkeypatch.setattr("shell.qt.host.bar.GLib",Mock(timeout_add=lambda ms,call: timers.append((ms,call)) or len(timers)))
    frame=lambda level: bar.spectrum_changed(AudioVisualizerSnapshot(False,levels=(level,)*4))
    def fire():
        for _ms,call in [timers.pop(0) for _ in range(len(timers))]: call()
    dances=lambda: bar.shell.keyboard_cat.musica.call_args.args[0]
    bar.publish();assert dances()
    now[0]+=.5;frame(.02);now[0]+=30;frame(.02);bar.publish();assert dances()  # quiet music is music
    frame(0.0);frame(0.0);assert len(timers)==2 and timers[-1][0]>=1000  # one for the frame that came back, one for the silence
    now[0]+=1.1;fire();fire();assert not dances()
    bar.shell.audio_visualizer.request_levels.assert_called_with(True)  # it goes on listening
    now[0]+=60;frame(.3);fire();assert dances()


def test_the_spectrum_steps_aside_while_the_cat_dances(bar,monkeypatch):
    player=NS(bus_name="org.mpris.MediaPlayer2.browser",identity="Browser",title="Canción",artist="Grupo",album="",has_track=True,status="playing",is_playing=True,url="",artwork_path="")
    bar.shell.media_service.snapshot=NS(active=player,players=(player,),has_media=True)
    monkeypatch.setattr(bar,"_cat_dances",lambda: True)  # it only does with music
    payload=bar.snapshot()["media"]
    assert payload["title"]=="Canción" and not payload["show_spectrum"]
    monkeypatch.setattr(bar,"_cat_dances",lambda: False)
    assert bar.snapshot()["media"]["show_spectrum"]


def test_tray_lazy_submenu_is_not_mistaken_for_an_action(bar):
    import gi
    gi.require_version("Dbusmenu","0.4")
    from gi.repository import Dbusmenu
    from shell.qt.host.tray_menu import QtTrayMenu
    root=Dbusmenu.Menuitem.new_with_id(0)
    item=Dbusmenu.Menuitem.new_with_id(5)
    item.property_set("label","Submenú")
    item.property_set("children-display","submenu")
    root.child_append(item)
    result=QtTrayMenu.serialize(root)
    assert result[0]["submenu"] and not result[0]["children"]


def test_session_action_has_a_public_power_presenter_entrypoint():
    from shell.app import ShellApplication
    from shell.controllers.control_center import ControlCenterController
    # This failed in the live cutover: the Gio action referenced a missing API.
    controller=Mock(spec=ControlCenterController)
    ShellApplication.toggle_session(NS(control_center_controller=controller))
    controller.toggle_power_panel.assert_called_once()


def test_sound_right_click_opens_volume_slider_and_drag_sends_volume(bar):
    from PyQt6.QtCore import QObject,QUrl,QPoint,Qt
    from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.qt.runtime.icons_provider import ThemeIconProvider,configure_icon_theme
    from shell.tests.qt_support import gui_application
    app=gui_application();api=CenterApi();api._connected=True
    requests=[]
    api._safe_request=lambda op,data:requests.append((op,data)) or {}
    qmlRegisterSingletonInstance("Jugoo.Center",1,0,"CenterApi",api)
    engine=QQmlApplicationEngine();assert configure_layer_shell(engine)
    root=Path(__file__).parents[1]/"qt/qml"
    engine.addImportPath(str(root));configure_icon_theme();engine.addImageProvider("themeIcon",ThemeIconProvider())
    engine.load(QUrl.fromLocalFile(str(root/"BarWindow.qml")))
    window=engine.rootObjects()[0]
    # Qt keeps the first CenterApi registered in this process: drive that one.
    api=engine.singletonInstance("Jugoo.Center","CenterApi")
    api._connected=True
    api._safe_request=lambda op,data:requests.append((op,data)) or {}
    api._handle_push(Message(op="bar.state",payload=bar.snapshot()))
    window.setWidth(1920);QTest.qWait(100)
    layouts=[p for op,p in requests if op=="bar.event" and p["kind"]=="layout"]
    x,y,w,h=layouts[-1]["anchors"]["sound"]
    request_cleanup=lambda: (window.hide(),engine.deleteLater(),app.processEvents())
    try:
        _drive_volume_slider(window,requests,x,y,w,h)
    finally:
        request_cleanup()


def test_the_power_button_shows_the_battery_and_opens_the_session_menu(bar,monkeypatch):
    from PyQt6.QtCore import QObject,QUrl,QPoint,Qt
    from PyQt6.QtQml import QQmlApplicationEngine,qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.qt.host import bar as bar_host
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.qt.runtime.icons_provider import ThemeIconProvider,configure_icon_theme
    from shell.servicios.sistema.battery import BatteryStatus
    from shell.tests.qt_support import gui_application
    monkeypatch.setattr(bar_host,"read_battery",lambda:BatteryStatus(46,"Discharging",False))
    app=gui_application();api=CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center",1,0,"CenterApi",api)
    engine=QQmlApplicationEngine();assert configure_layer_shell(engine)
    root=Path(__file__).parents[1]/"qt/qml"
    engine.addImportPath(str(root));configure_icon_theme();engine.addImageProvider("themeIcon",ThemeIconProvider())
    engine.load(QUrl.fromLocalFile(str(root/"BarWindow.qml")))
    window=engine.rootObjects()[0]
    api=engine.singletonInstance("Jugoo.Center","CenterApi")
    api._connected=True;requests=[]
    api._safe_request=lambda op,data:requests.append((op,data)) or {}
    try:
        api._handle_push(Message(op="bar.state",payload=bar.snapshot()))
        window.setWidth(1920);QTest.qWait(100)
        x,y,w,h=[p for op,p in requests if op=="bar.event" and p["kind"]=="layout"][-1]["anchors"]["power"]
        gauge=window.findChild(QObject,"bar-power-gauge")
        assert gauge.isVisible() and gauge.property("level")==pytest.approx(.46)
        assert window.findChild(QObject,"bar-battery-percent").property("text")=="46%"
        QTest.mouseClick(window,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,
                         QPoint(x-window.screen().virtualGeometry().x()+w//2,y-window.screen().virtualGeometry().y()+h//2));QTest.qWait(30)
        clicks=[p for op,p in requests if op=="bar.event" and p["kind"]=="click"]
        assert [p["target"] for p in clicks]==["power"]
        assert bar.handle(clicks[0])=={"ok":True}
        bar.shell.toggle_session.assert_called_once()
        monkeypatch.setattr(bar_host,"read_battery",lambda:None)
        api._handle_push(Message(op="bar.state",payload=bar.snapshot()));QTest.qWait(50)
        button=window.findChild(QObject,"bar-button:power")
        assert not gauge.isVisible() and button.property("icon")=="system-shutdown-symbolic" and button.property("width")==30
    finally:
        window.hide();engine.deleteLater();app.processEvents()


def _drive_volume_slider(window,requests,x,y,w,h):
    from PyQt6.QtCore import QObject,QPoint,QPointF,Qt
    from PyQt6.QtTest import QTest
    sound=window.findChild(QObject,"bar-button:sound")
    control=sound.parent()
    assert control.property("width")==26
    requests.clear()
    QTest.mouseClick(window,Qt.MouseButton.RightButton,pos=QPoint(x+w//2,y+h//2))
    QTest.qWait(250)
    assert control.property("volumeOpen") and control.property("width")==150
    # Right click stays local: it must not toggle the notifications panel.
    assert not [p for op,p in requests if op=="bar.event" and p.get("kind")=="click"]
    # The icon must not move away from the pointer when the slider unfolds.
    centre=sound.mapToItem(window.contentItem(),QPointF(sound.property("width")/2,sound.property("height")/2))
    assert abs(centre.x()-(x+w/2))<=1
    # Press the right end of the slider track.
    slider=window.findChild(QObject,"bar-volume-slider")
    end=slider.mapToItem(window.contentItem(),QPointF(slider.property("width")-2,slider.property("height")/2))
    point=QPoint(round(end.x()),round(end.y()))
    QTest.mousePress(window,Qt.MouseButton.LeftButton,pos=point);QTest.qWait(20)
    assert slider.property("pressed")
    QTest.mouseRelease(window,Qt.MouseButton.LeftButton,pos=point);QTest.qWait(20)
    volumes=[p["value"] for op,p in requests if op=="bar.event" and p.get("kind")=="volume"]
    assert volumes and volumes[-1]==100
    # Second right click (the bar reflowed: find the icon again) closes it.
    centre=sound.mapToItem(window.contentItem(),QPointF(sound.property("width")/2,sound.property("height")/2))
    QTest.mouseClick(window,Qt.MouseButton.RightButton,pos=QPoint(round(centre.x()),round(centre.y())))
    QTest.qWait(250)
    assert not control.property("volumeOpen")


def test_bar_volume_event_is_validated_and_reaches_audio_service(bar):
    from shell.qt.bridge.protocol import validate_message
    calls=[]
    bar.shell.audio_service=NS(set_system_volume=calls.append)
    assert bar.handle({"kind":"volume","target":"sound","value":40})=={"ok":True}
    assert calls==[0.4]
    for bad in (-1,101,"50",None):
        with pytest.raises(BridgeError):
            validate_message({"op":"bar.event","payload":{"kind":"volume","target":"sound","value":bad}})
    validate_message({"op":"bar.event","payload":{"kind":"volume","target":"sound","value":55}})


def test_bar_snapshot_carries_stats_display_mode(bar, monkeypatch):
    from shell import config
    monkeypatch.setattr(config, "STATS_DISPLAY_MODE", "icon")
    assert bar.snapshot()["stats"]["display_mode"] == "icon"


def test_dock_follows_setting_and_click_focuses_window(bar, monkeypatch):
    from shell import config
    from shell.models import Window
    window = Window(address="0x7", app_class="kitty", title="uno", workspace_id=1)
    active = bar.shell.hyprland.snapshot.active_window
    bar.shell.hyprland.snapshot = HyprlandSnapshot((Workspace(1, "1", True, (window,), (), None),), active)
    asked = []
    bar.bus.subscribe("window_focus_requested", asked.append)
    assert [app["key"] for app in bar.snapshot()["dock"]["apps"]] == ["kitty"]
    bar.handle({"kind": "dock", "target": "kitty"})
    bar.handle({"kind": "dock", "target": "cerrada"})
    assert asked == ["0x7"]
    monkeypatch.setattr(config, "APP_DOCK_ENABLED", False)
    assert bar.snapshot()["dock"] == {"enabled": False, "fullscreen": False, "apps": []}
