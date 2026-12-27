"""Radial parity: immutable open sessions, whole wedges, keyboard and Qt layer."""
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import math
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QPoint, Qt, QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQuick import QQuickWindow
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.eventbus import EventBus
from shell.models import ApplicationsSnapshot, DesktopApplication
from shell.qt.bridge.protocol import Message, BridgeError, encode_message
from shell.qt.host.radial import QtRadialLauncher, animation_duration_ms
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.layer_shell import configure_layer_shell
from shell.widgets.aplicaciones.radial_layout import radial_layout


def snapshot(count):
    apps = tuple(DesktopApplication(id=f"app-{i}", name=f"Aplicación {i}", icon="utilities-terminal") for i in range(count))
    return ApplicationsSnapshot(applications=apps, pinned_ids=tuple(app.id for app in apps))


@pytest.fixture
def session(monkeypatch):
    host = SimpleNamespace(_applications=SimpleNamespace(snapshot=snapshot(14)),
                           _server=Mock(client_count=1), _event_bus=EventBus())
    monkeypatch.setattr("shell.qt.host.radial.GLib.timeout_add", lambda *_: 0)
    radial = QtRadialLauncher(host)
    yield radial, host
    radial.shutdown()


def test_sessions_freeze_pins_preserve_geometry_and_reject_stale_actions(session):
    radial, host = session
    assert radial.show(dict(x=1920, y=0, width=800, height=600), origin=(0, 0))
    payload = radial.snapshot()
    assert payload["layout"] == asdict(radial_layout(14, 800, 600, origin=(0, 0)))
    assert payload["layout"]["ring_count"] == 2
    host._applications.snapshot = snapshot(3)
    assert len(radial.snapshot()["apps"]) == 14
    assert not radial.handle(dict(session=0, kind="activate", id="app-0"))["ok"]
    assert not radial.handle(dict(session=1, kind="activate", id="foreign"))["ok"]
    radial.close(immediate=True)
    radial.show(dict(x=0, y=0, width=800, height=600))
    assert len(radial.snapshot()["apps"]) == 3
    assert not radial.handle(dict(session=1, kind="close"))["ok"]
    assert radial.snapshot()["visible"]


@pytest.mark.parametrize("kind,event", [("activate", "app_activate_requested"), ("new_instance", "app_new_instance_requested")])
def test_selection_launches_once_after_the_overlay_has_unmapped(session, kind, event):
    radial, host = session
    selected = []
    host._event_bus.subscribe(event, selected.append)
    radial.show(dict(x=0, y=0, width=800, height=600))
    assert radial.handle(dict(session=1, kind=kind, id="app-2"))["ok"]
    assert selected == []
    assert not radial.handle(dict(session=1, kind=kind, id="app-2"))["ok"]
    radial.handle(dict(session=1, kind="finished", visible=True))  # old opening ack
    assert selected == []
    radial.handle(dict(session=1, kind="finished", visible=False))
    radial.handle(dict(session=1, kind="finished", visible=False))
    assert selected == ["app-2"]
    assert not radial.visible


def test_empty_and_oversized_layouts(session):
    radial, host = session
    host._applications.snapshot = snapshot(0)
    assert radial.show(dict(x=0, y=0, width=800, height=600))
    assert radial.snapshot()["apps"] == []
    radial.close(immediate=True)
    host._applications.snapshot = snapshot(64)
    assert not radial.show(dict(x=0, y=0, width=320, height=240))
    assert not radial.visible


def test_duration_respects_theme_and_reduced_motion(monkeypatch):
    for enabled, duration, expected in [(False, 190, 0), (True, 80, 140), (True, 300, 240)]:
        monkeypatch.setattr("shell.qt.host.radial.active_theme", lambda: SimpleNamespace(animation=SimpleNamespace(enabled=enabled, duration=duration)))
        assert animation_duration_ms() == expected


@pytest.mark.parametrize("existing", [True, False])
def test_activation_keeps_the_existing_controller_focus_or_launch_route(session, existing):
    from shell.controllers.applications import ApplicationsController
    from shell.models import ActiveWindow, HyprlandSnapshot, Window, Workspace
    radial, host = session
    host.radial = radial
    host._applications.launch = Mock()
    window = Window(address="0xabc", app_class="app-0", title="Aplicación 0", workspace_id=3,
                    application_name="Aplicación 0")
    hyprland = SimpleNamespace(snapshot=HyprlandSnapshot(
        workspaces=(Workspace(id=3, name="3", active=False, windows=(window,) if existing else (),
                              icons=(), focused_window_address=None),),
        active_window=ActiveWindow(address="0xother", app_class="other", title="Other", application_name="Other", icon="")))
    controller = ApplicationsController(host._event_bus, host._applications, hyprland, SimpleNamespace(qt_center=host))
    focused = []
    host._event_bus.subscribe("window_focus_requested", focused.append)
    radial.show(dict(x=0, y=0, width=800, height=600))
    radial.handle(dict(session=1, kind="activate", id="app-0"))
    radial.handle(dict(session=1, kind="finished", visible=False))
    if existing:
        assert focused == ["0xabc"]
        host._applications.launch.assert_not_called()
    else:
        assert focused == []
        host._applications.launch.assert_called_once_with("app-0")
    controller.close()


def test_controller_delegates_monitor_and_origin_to_the_shared_qt_host():
    from shell.controllers.applications import ApplicationsController
    host = SimpleNamespace(radial=Mock(visible=False), hide=Mock(), start_if_needed=Mock())
    controller = ApplicationsController(EventBus(), Mock(), Mock(), SimpleNamespace(qt_center=host))
    monitor = Mock()
    monitor.get_geometry.return_value = SimpleNamespace(x=-1920, y=0, width=1920, height=1080)
    controller.toggle_radial_launcher(monitor, origin=(20, 30))
    host.hide.assert_called_once_with(animate=False)
    host.radial.show.assert_called_once_with(dict(x=-1920, y=0, width=1920, height=1080), origin=(20, 30))
    host.radial.visible = True
    controller.toggle_radial_launcher(monitor)
    host.radial.close.assert_called_once_with()
    controller.close()


def test_radial_protocol_rejects_invalid_events():
    encode_message(Message(op="radial.event", payload=dict(session=1, kind="activate", id="app")))
    for payload in [dict(session="1", kind="close"), dict(session=1, kind="invalid"), dict(session=1, kind="finished"), dict(session=1, kind="activate")]:
        with pytest.raises(BridgeError):
            encode_message(Message(op="radial.event", payload=payload))


def test_qml_wedges_keyboard_clicks_empty_close_and_reverse():
    from shell.tests.qt_support import gui_application
    app = gui_application()
    app.setQuitOnLastWindowClosed(False)
    api = CenterApi()
    requests = []
    api._safe_request = lambda op, data: requests.append((op, data)) or {}
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    if not configure_layer_shell(engine):
        pytest.fail("layer-shell-qt is required for radial QML")
    root = Path(__file__).parents[1] / "qt/qml"
    engine.addImportPath(str(root))
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda values: warnings.extend(v.toString() for v in values))
    engine.load(QUrl.fromLocalFile(str(root / "RadialLauncherWindow.qml")))
    assert len(engine.rootObjects()) == 1, warnings
    window = engine.rootObjects()[0]
    assert not window.isVisible()

    def present(count, session, origin=None, duration=0):
        payload = dict(visible=True, session=session, duration=duration,
            monitor=dict(x=0, y=0, width=800, height=600),
            apps=[dict(id=a.id, name=a.name, icon=a.icon) for a in snapshot(count).pinned_apps()],
            layout=asdict(radial_layout(count, 800, 600, origin=origin)))
        api._handle_push(Message(op="radial.state", payload=payload))
        QTest.qWait(20)
        return payload

    def events(kind):
        return [data for op, data in requests if op == "radial.event" and data["kind"] == kind]

    try:
        payload = present(14, 1)
        assert window.isVisible()
        disc = window.findChild(QObject, "radial-disc")
        outer = max(p["outer_radius"] for p in payload["layout"]["positions"])
        assert disc.property("width") == disc.property("height") == pytest.approx(2 * outer)
        assert disc.property("radius") == pytest.approx(outer)
        middles = [(p["start_angle"] + p["end_angle"]) / 2 for p in payload["layout"]["positions"]]

        def on_the_right(index):
            return math.cos(window.property("spin") + middles[index]) == pytest.approx(1)

        assert on_the_right(0)
        QTest.keyClick(window, Qt.Key.Key_Left)
        assert window.property("selected") == 13 and on_the_right(13)
        QTest.keyClick(window, Qt.Key.Key_Right)
        assert window.property("selected") == 0 and on_the_right(0)
        # Whole outer-ring wedge, away from the icon box.
        position = payload["layout"]["positions"][9]
        angle = (position["start_angle"] + position["end_angle"]) / 2 + window.property("spin")
        radius = position["inner_radius"] + .85 * (position["outer_radius"] - position["inner_radius"])
        point = QPoint(round(400 + radius * math.cos(angle)), round(300 + radius * math.sin(angle)))
        QTest.mouseClick(window, Qt.MouseButton.RightButton, pos=point)
        QTest.mouseClick(window, Qt.MouseButton.RightButton, pos=point)
        assert [e["id"] for e in events("new_instance")] == ["app-9"]
        # The barrel points to where it was clicked, and the app is in front of it.
        assert window.property("aim") == pytest.approx(math.atan2(point.y() - 300, point.x() - 400))
        assert math.cos(window.property("spin") + middles[9] - window.property("aim")) == pytest.approx(1)
        payload = present(8, 2)
        QTest.keyClick(window, Qt.Key.Key_Return)
        QTest.keyClick(window, Qt.Key.Key_Return)
        assert len(events("activate")) == 1
        payload = present(8, 3, origin=(0, 0))
        assert payload["layout"]["origin_x"] == 0
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=QPoint(799, 599))
        assert events("close")
        QTest.keyClick(window, Qt.Key.Key_Escape)
        assert len(events("close")) == 2
        payload = present(0, 4)
        QTest.keyClick(window, Qt.Key.Key_Return)
        assert len(events("activate")) == 1
        api._handle_push(Message(op="radial.state", payload=dict(payload, visible=False)))
        assert not window.isVisible()
        payload = present(8, 5, duration=190)
        api._handle_push(Message(op="radial.state", payload=dict(payload, visible=False)))
        QTest.qWait(10)
        payload = present(8, 6, duration=190)
        QTest.qWait(240)
        assert window.isVisible()
        assert window.property("progress") == 1
        api._handle_push(Message(op="radial.state", payload=dict(payload, visible=False, immediate=True)))
        assert not window.isVisible()
        assert not warnings, warnings
    finally:
        window.hide()
        engine.deleteLater()
        QTest.qWait(10)


# ---- Choosing with the pointer: the cylinder is still and the gun goes round it.

@pytest.fixture
def gun():
    from shell.tests.qt_support import gui_application
    app = gui_application()
    api = CenterApi()
    requests, sounds, warnings = [], [], []
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    if not configure_layer_shell(engine):
        pytest.skip("layer-shell-qt")
    root = Path(__file__).parents[1] / "qt/qml"
    engine.addImportPath(str(root))
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    engine.warnings.connect(lambda values: warnings.extend(v.toString() for v in values))
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or api
    api._safe_request = lambda op, data: requests.append((op, data)) or {}
    api._revolver = SimpleNamespace(play=sounds.append)
    engine.load(QUrl.fromLocalFile(str(root / "RadialLauncherWindow.qml")))
    window = engine.rootObjects()[0]
    session = [0]

    def present(count, duration=0, ring_limit=12):
        session[0] += 1
        layout = asdict(radial_layout(count, 800, 600, ring_limit=ring_limit))
        api._handle_push(Message(op="radial.state", payload=dict(
            visible=True, session=session[0], duration=duration, monitor=dict(x=0, y=0, width=800, height=600),
            apps=[dict(id=a.id, name=a.name, icon=a.icon) for a in snapshot(count).pinned_apps()], layout=layout)))
        QTest.qWait(20)
        gun.positions = layout["positions"]
        sounds.clear()

    def middle(index):
        p = gun.positions[index]
        return (p["start_angle"] + p["end_angle"]) / 2

    def spot(index, off=0.0, depth=0.6):
        """A point of that app on the screen; `off`: 1 is the edge of its wedge."""
        p = gun.positions[index]
        angle = middle(index) + off * (p["end_angle"] - p["start_angle"]) / 2 + window.property("spin")
        radius = p["inner_radius"] + depth * (p["outer_radius"] - p["inner_radius"])
        return 400 + radius * math.cos(angle), 300 + radius * math.sin(angle)

    def move(x, y):
        QTest.mouseMove(window, QPoint(round(x), round(y)))

    def faces(index):
        """The barrel is on that app."""
        return math.cos(window.property("spin") + middle(index) - window.property("aim")) == pytest.approx(1, abs=1e-6)

    def wake():
        move(400, 300); move(402, 300); move(410, 300)
    gun = SimpleNamespace(window=window, present=present, spot=spot, move=move, faces=faces, wake=wake, sounds=sounds,
                          get=window.property, positions=[],
                          events=lambda kind: [d for op, d in requests if op == "radial.event" and d["kind"] == kind])
    try:
        yield gun
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
        QTest.qWait(10)


def test_pointing_brings_the_gun_and_no_app_moves(gun):
    gun.present(8, duration=190)
    QTest.qWait(450)
    gun.wake()
    spin, aim = gun.get("spin"), gun.get("aim")
    gun.move(*gun.spot(3))
    assert gun.get("selected") == 3
    aims = []
    for _ in range(40):
        QTest.qWait(8)
        aims.append(gun.get("aim"))
        assert gun.get("spin") == pytest.approx(spin)
    assert gun.faces(3) and aims[0] != pytest.approx(aims[-1]) and aim != pytest.approx(aims[-1])
    assert gun.sounds.count("change") == 3          # one for each chamber it goes by


@pytest.mark.parametrize("count,limit", [(1, 12), (2, 12), (5, 8), (14, 8), (30, 8)])
def test_every_app_can_be_pointed_at(gun, count, limit):
    gun.present(count, ring_limit=limit)
    gun.wake()
    spin = gun.get("spin")
    for index in [*range(count), *reversed(range(count))]:
        gun.move(*gun.spot(index))
        assert gun.get("selected") == index and gun.faces(index)
    assert gun.get("spin") == pytest.approx(spin)


def test_a_fast_sweep_ends_in_the_last_one_without_jumps(gun):
    gun.present(8, duration=190)
    QTest.qWait(450)
    gun.wake()
    spin, previous, longest = gun.get("spin"), gun.get("aim"), 0
    for index in [1, 2, 3, 4, 5, 4, 3, 6, 7, 2]:
        gun.move(*gun.spot(index))
        assert gun.get("selected") == index
        assert gun.get("aim") == pytest.approx(previous, abs=0.7)   # it goes on from where it was
        QTest.qWait(12)
        previous = gun.get("aim")
        assert gun.get("spin") == pytest.approx(spin)
    QTest.qWait(400)
    assert gun.faces(2) and abs(gun.get("aim")) < 2 * math.pi


def test_on_the_line_between_two_it_does_not_go_back_and_forth(gun):
    gun.present(8)
    gun.wake()
    gun.move(*gun.spot(2))
    gun.sounds.clear()
    x, y = gun.spot(2, off=1)
    for step in range(12):
        gun.move(x + (1.5 if step % 2 else -1.5), y + (1.5 if step % 2 else -1.5))
    assert gun.get("selected") == 2 and not gun.sounds
    gun.move(*gun.spot(3, off=-0.7))
    assert gun.get("selected") == 3


def test_a_tremble_does_not_undo_the_keys(gun):
    gun.present(8)
    gun.wake()
    x, y = gun.spot(4)
    gun.move(x, y)
    QTest.keyClick(gun.window, Qt.Key.Key_Right)
    assert gun.get("selected") == 5 and gun.faces(5)
    gun.move(x + 2, y + 1)
    assert gun.get("selected") == 5
    # The next one came to where the barrel was: under the pointer.
    gun.move(x + 7, y + 3)
    assert gun.get("selected") == 5
    gun.move(*gun.spot(0))
    assert gun.get("selected") == 0


def test_opening_under_the_pointer_does_not_choose(gun):
    gun.present(8)
    x, y = gun.spot(5)
    gun.move(x, y); gun.move(x + 1, y); gun.move(x + 2, y)
    assert gun.get("selected") == 0
    gun.move(x + 8, y)
    assert gun.get("selected") == 5


def test_while_it_spins_in_it_waits_for_the_cylinder_to_stop(gun):
    gun.present(8, duration=190)
    gun.wake()
    gun.move(345, 300)
    assert gun.get("selected") == 0
    QTest.qWait(700)
    chosen = gun.get("selected")
    assert chosen != 0 and gun.faces(chosen)
    assert math.cos(gun.get("aim")) == pytest.approx(-1, abs=0.1)


def test_out_of_the_cylinder_or_on_the_axle_the_last_one_stays(gun):
    gun.present(8)
    gun.wake()
    gun.move(*gun.spot(6))
    gun.move(400, 300)
    gun.move(790, 590)
    assert gun.get("selected") == 6 and gun.faces(6)
    QTest.keyClick(gun.window, Qt.Key.Key_Return)
    assert [e["id"] for e in gun.events("activate")] == ["app-6"]


def test_a_click_halfway_through_the_turn_launches_the_pointed_one_once(gun):
    gun.present(8, duration=190)
    QTest.qWait(450)
    gun.wake()
    x, y = gun.spot(4)
    gun.move(x, y)
    QTest.qWait(30)
    QTest.mouseClick(gun.window, Qt.MouseButton.LeftButton, pos=QPoint(round(x), round(y)))
    gun.move(*gun.spot(1))
    QTest.qWait(250)
    assert gun.get("selected") == 4 and gun.faces(4)
    assert [e["id"] for e in gun.events("activate")] == ["app-4"]
    assert math.cos(gun.get("aim") - math.atan2(y - 300, x - 400)) == pytest.approx(1, abs=1e-3)


def test_the_gun_is_upright_on_both_sides(gun):
    gun.present(8)
    gun.wake()
    for index in range(8):
        gun.move(*gun.spot(index))
        side = math.cos(gun.get("aim"))
        if abs(side) > 0.2:
            assert gun.get("over") == (side < 0)
