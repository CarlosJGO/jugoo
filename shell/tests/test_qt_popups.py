"""Popups pequeños de la barra en Qt: calendario, memoria y apps fijadas."""
import json
import os
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QPointF, Qt, QUrl
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest

from shell import config
from shell.eventbus import EventBus
from shell.models import ActiveWindow, DesktopApplication, HyprlandSnapshot, Window, Workspace
from shell.qt.bridge.protocol import POPUP_VIEWS, BridgeError, Message, decode_line, encode_message
from shell.qt.host.popups import QtClockPopup, QtMemoryPopup, QtPinnedPopup
from shell.qt.runtime.api import CenterApi
from shell.servicios.sistema.system import MemoryStats
from shell.servicios.tareas.tasks import TasksService
from shell.tests.test_qt_weather import _engine

HOY = date.today()


@pytest.fixture
def host():
    host = SimpleNamespace(_show_generation=4, view="", _server=SimpleNamespace(broadcast=Mock()))
    host.showing = lambda view: host.view == view
    return host


@pytest.fixture
def clock(host, tmp_path):
    service = TasksService(EventBus(), path=tmp_path / "tasks.json")
    service.add_task("Pagar la luz", notes="antes de las 5", due_date=HOY.isoformat())
    service.add_task("Vieja", due_date=(HOY - timedelta(days=40)).isoformat())
    host.view = "clock"
    return QtClockPopup(host, service)


def _act(popup, kind, **data):
    message = Message(op="popup.action", payload=dict(data, kind=kind, view=popup.view, session=4))
    return popup.handle(dict(decode_line(encode_message(message)).payload))


def test_calendar_marks_days_and_lists_overdue_only_today(clock):
    state = clock.state()
    marked = {day["date"]: day["mark"] for day in state["days"] if day["mark"]}
    assert marked[HOY.isoformat()] == "tasks"
    assert len(state["days"]) % 7 == 0 and sum(day["selected"] for day in state["days"]) == 1
    assert [task["title"] for task in state["tasks"]] == ["Pagar la luz", "Vieja"]
    assert state["tasks"][0]["notes"] == "antes de las 5"
    otro = HOY + timedelta(days=1)
    assert _act(clock, "day", date=otro.isoformat())["ok"]
    assert clock.selected == otro and clock.state()["tasks"] == []
    assert clock.state()["empty"] == "Sin vencimientos este día"


def test_calendar_changes_month_and_never_leaves_its_years(clock):
    clock._pick(date(2026, 12, 30))
    _act(clock, "month", forward=True)
    assert clock.state()["heading"] == "Enero 2027" and clock.selected == date(2026, 12, 30)
    _act(clock, "month", forward=False)
    assert clock.state()["heading"] == "Diciembre 2026"
    clock._pick(date(9998, 12, 1))
    _act(clock, "month", forward=True)
    assert clock.state()["heading"] == "Diciembre 9998"
    assert not _act(clock, "day", date="mañana")["ok"]


def test_calendar_completes_a_task_and_opens_the_panel(clock):
    task = clock.state()["tasks"][0]
    _act(clock, "toggle", id=task["id"])
    assert next(t for t in clock.state()["tasks"] if t["id"] == task["id"])["done"]
    clock.tasks.request_panel = Mock()
    _act(clock, "all")
    clock.tasks.request_panel.assert_called_once()


def test_only_the_open_popup_talks_and_obeys(clock, host):
    clock.changed()
    assert host._server.broadcast.call_args.args[0].op == "popup.changed"
    assert clock.handle({"kind": "all", "session": 3})["ok"] is False  # de otra apertura
    host._server.broadcast.reset_mock()
    host.view = "memory"
    clock.changed()
    host._server.broadcast.assert_not_called()
    assert not _act(clock, "all")["ok"]
    host.view = "clock"
    assert not _act(clock, "borrar_todo")["ok"]


def test_memory_shows_zram_only_when_there_is(host):
    popup = QtMemoryPopup(host)
    assert popup.state() == {"rows": []}
    popup.memory = MemoryStats(total_bytes=8 * 1024**3, available_bytes=512 * 1024**2)
    rows = {row["label"]: row["value"] for row in popup.state()["rows"]}
    assert rows["Total"] == "8.0 GB" and rows["Disponible"] == "512 MB" and rows["Apps"] == "--"
    assert "ZRAM datos" not in rows
    popup.memory = MemoryStats(total_bytes=1, available_bytes=1, zram_data_bytes=2048)
    assert popup.state()["rows"][-3] == {"label": "ZRAM datos", "value": "2 KB"}


APPS = tuple(DesktopApplication(id=f"app{n:02}", name=f"App {n}", icon="folder") for n in range(12))


def _escritorio(*clases, activa=""):
    ventanas = tuple(Window(address=clase, app_class=clase, title="", workspace_id=1) for clase in clases)
    return HyprlandSnapshot((Workspace(1, "1", True, ventanas, (), None),), ActiveWindow(activa, activa, "", "", ""))


@pytest.fixture
def pinned(host):
    """Con el servicio de verdad, sin disco: 11 fijadas, dos de ellas extras."""
    from shell.servicios.aplicaciones.applications import APPLICATIONS_CHANGED, ApplicationsService
    bus = EventBus()
    service = ApplicationsService(bus, path=os.devnull, directories=(), executor=Mock())
    service._persist = Mock()
    service._applications = APPS
    service._pinned_ids = tuple(app.id for app in APPS[:11])
    service.launch = Mock()
    service.launch_new_instance = Mock()
    for event, action in ((e, getattr(service, n)) for e, n in PETICIONES.items()):
        bus.subscribe(event, action)
    host.view = "pinned"
    host.hide = Mock(side_effect=lambda: setattr(host, "view", ""))
    popup = QtPinnedPopup(host, bus, service, SimpleNamespace(snapshot=_escritorio("app01", "app02", activa="app02")))
    bus.subscribe(APPLICATIONS_CHANGED, popup.changed)
    return popup


PETICIONES = {"app_pin_toggle_requested": "_on_pin_toggle", "app_pin_reorder_requested": "_on_pin_reorder",
              "app_pin_send_to_overflow_requested": "_on_send_to_overflow",
              "app_pin_promote_from_overflow_requested": "_on_promote_from_overflow",
              "app_pin_swap_requested": "_on_pin_swap", "app_new_instance_requested": "_on_new_instance"}


def _orden(popup):
    return [app["id"] for app in popup.state()["apps"]]


def test_pinned_apps_say_which_are_open_and_which_are_extras(pinned):
    apps = {app["id"]: app for app in pinned.state()["apps"]}
    assert [i for i in apps if apps[i]["running"]] == ["app01", "app02"]
    assert [i for i in apps if apps[i]["focused"]] == ["app02"]
    assert [i for i in apps if apps[i]["extra"]] == ["app09", "app10"]
    pinned.hyprland.snapshot = None  # Hyprland aún no ha contestado
    assert not any(app["running"] for app in pinned.state()["apps"])


def test_pinned_apps_menu_does_what_it_says(pinned, host):
    limit = config.PINNED_APPS_VISIBLE_LIMIT
    assert _act(pinned, "reorder", id="app00", other="app02")["ok"] and _orden(pinned)[:3] != ["app00", "app01", "app02"]
    assert _act(pinned, "swap", id="app03", other="app10")["ok"] and _orden(pinned)[3] == "app10"
    assert _act(pinned, "to_extras", id="app05")["ok"] and _orden(pinned).index("app05") >= limit
    assert _act(pinned, "to_bar", id="app05")["ok"] and _orden(pinned).index("app05") < limit
    assert host._server.broadcast.call_args.args[0].payload["apps"] == pinned.state()["apps"]
    assert _act(pinned, "unpin", id="app05")["ok"] and "app05" not in _orden(pinned)
    # Lo que ya no está fijado no se vuelve a fijar ni se intercambia.
    before = _orden(pinned)
    assert not _act(pinned, "unpin", id="app05")["ok"] and not _act(pinned, "swap", id="app01", other="app05")["ok"]
    assert not _act(pinned, "unpin")["ok"] and _orden(pinned) == before
    host.hide.assert_not_called()
    assert _act(pinned, "new", id="app01")["ok"]
    pinned.applications.launch_new_instance.assert_called_once_with("app01")
    host.hide.assert_called_once()


def test_pinned_apps_open_one_and_close_when_none_is_left(pinned, host):
    opened = Mock()
    pinned.bus.subscribe("app_activate_requested", opened)
    assert _act(pinned, "open", id="app04")["ok"]
    opened.assert_called_once_with("app04")
    host.hide.assert_called_once()
    host.view = "pinned"
    for app_id in _orden(pinned):
        assert host.view == "pinned" and _act(pinned, "unpin", id=app_id)["ok"]
    assert host.view == ""


def test_the_rocket_only_opens_them_when_there_are(pinned):
    from shell.controllers.pinned_apps import PinnedAppsController
    shell = SimpleNamespace(control_center_controller=Mock())
    controller = PinnedAppsController(pinned.applications, shell)
    controller.toggle_popup()
    shell.control_center_controller.toggle_bar_popup.assert_called_once_with("pinned", "radial")
    pinned.applications._pinned_ids = ()
    controller.toggle_popup()
    shell.control_center_controller.toggle_bar_popup.assert_called_once()


@pytest.mark.parametrize("payload", [
    {"view": "tasks", "kind": "all", "session": 1}, {"view": "clock", "kind": "all", "session": "1"},
    {"view": "clock", "kind": 3, "session": 1}, {"view": "clock", "kind": "day", "date": "x" * 11, "session": 1}])
def test_protocol_rejects_invalid_actions(payload):
    with pytest.raises(BridgeError):
        encode_message(Message(op="popup.action", payload=payload))


def test_hyprland_leaves_every_popup_to_its_own_animation():
    import re
    from pathlib import Path
    rules = (Path(__file__).parents[2] / "packaging/hyprland/jugoo_windowrules.lua").read_text()
    pattern = re.search(r'"SHELL-QT-STAGE",\n\s*match = \{ namespace = "([^"]+)"', rules)[1]
    assert all(re.fullmatch(pattern, "shell-qt-panel-" + view) for view in POPUP_VIEWS)


def _pulsar(win, nombre):
    boton = win.findChild(QQuickItem, nombre) or _buscar(win.contentItem(), nombre)
    boton.clicked.emit()


def _buscar(item, nombre):
    if item.objectName() == nombre:
        return item
    return next((hallado for hijo in item.childItems() if (hallado := _buscar(hijo, nombre))), None)


def test_qml_windows_share_the_channel_without_mixing(clock, host, tmp_path):
    from shell.qt.runtime.icons_provider import configure_icon_theme
    from shell.tests.qt_support import gui_application
    app = gui_application()
    configure_icon_theme()
    api = CenterApi()
    requests = []

    def request(op, payload):
        requests.append((op, payload))
        if op != "popup.action":
            return {"ok": True}
        reply = clock.handle(decode_line(encode_message(Message(op=op, payload=payload))).payload)
        api._apply_popup(clock.snapshot())
        return reply

    api._safe_request = request
    engine, warnings, root = _engine(api, tmp_path)
    for name in ("ClockWindow", "MemoryWindow"):
        engine.load(QUrl.fromLocalFile(str(root / f"{name}.qml")))
    reloj, memoria = engine.rootObjects()

    def abrir(popup):
        host.view = popup.view
        api._apply_popup(popup.snapshot())
        api._handle_push(Message(op="show", payload={"view": popup.view, "anchor": {
            "popup_width": popup.width, "popup_height": 600, "popup_x": 100}}))
        QTest.qWait(400)

    abrir(clock)
    assert reloj.isVisible() and not memoria.isVisible() and reloj.width() == clock.width
    alto = reloj.height()
    assert _buscar(reloj.contentItem(), "clock-heading").property("text") == clock.state()["heading"]
    _pulsar(reloj, "clock-next")
    assert requests[-1] == ("popup.action", {"forward": True, "view": "clock", "kind": "month", "session": 4})
    assert _buscar(reloj.contentItem(), "clock-heading").property("text") == clock.state()["heading"]
    _pulsar(reloj, "clock-previous")
    otro = HOY.replace(day=1 if HOY.day > 1 else 2).isoformat()
    QTest.qWait(20)
    _pulsar(reloj, "clock-day-" + otro)
    assert clock.selected.isoformat() == otro
    QTest.qWait(400)
    assert reloj.height() < alto  # ese día no tiene tareas: la ventana encoge
    if carpeta := os.environ.get("JUGOO_CAPTURAS"):
        reloj.grabWindow().save(f"{carpeta}/calendario.png")

    ram = QtMemoryPopup(host)
    ram.memory = MemoryStats(total_bytes=8 * 1024**3, available_bytes=4 * 1024**3)
    ram.applications = 3 * 1024**3
    abrir(ram)
    assert memoria.isVisible() and not reloj.isVisible()
    assert _buscar(memoria.contentItem(), "memory-Apps").property("text") == "3.0 GB"
    assert reloj.property("state").toVariant()["view"] == "clock"  # no se queda con lo del otro
    if carpeta := os.environ.get("JUGOO_CAPTURAS"):
        memoria.grabWindow().save(f"{carpeta}/memoria.png")
    sent = [json.dumps(payload) for op, payload in requests if op == "panel.resize"]
    assert any('"memory"' in payload for payload in sent)
    assert not warnings, warnings
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def test_pinned_window_sorts_by_dragging_and_unfolds_its_menu(pinned, host, tmp_path):
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.tests.qt_support import gui_application
    app = gui_application()
    configure_icon_theme()
    api = CenterApi()
    acts = []

    def request(op, payload):
        if op != "popup.action":
            return {"ok": True}
        acts.append((payload["kind"], payload["id"], payload.get("other", "")))
        return pinned.handle(dict(decode_line(encode_message(Message(op=op, payload=payload))).payload))

    api._safe_request = request
    host._server.broadcast = lambda message: api._apply_popup(message.payload)
    engine, warnings, root = _engine(api, tmp_path)
    if engine.imageProvider("themeIcon") is None:
        engine.addImageProvider("themeIcon", ThemeIconProvider())
    engine.load(QUrl.fromLocalFile(str(root / "PinnedWindow.qml")))
    win, = engine.rootObjects()
    api._apply_popup(pinned.snapshot())
    api._handle_push(Message(op="show", payload={"view": "pinned", "anchor": {
        "popup_width": 9 * pinned.cell + 24, "popup_height": 600, "popup_x": 100}}))
    QTest.qWait(900)

    def centro(nombre):
        item = _buscar(win.contentItem(), nombre)
        return item.mapToItem(win.contentItem(), QPointF(item.width() / 2, item.height() / 2)).toPoint()

    def foto(nombre):
        if carpeta := os.environ.get("JUGOO_CAPTURAS"):
            win.grabWindow().save(f"{carpeta}/{nombre}.png")

    izquierdo, derecho, nada = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier
    alto = win.height()
    foto("fijadas")
    antes, desde, hasta = _orden(pinned), centro("pinned-app-app00"), centro("pinned-app-app03")
    QTest.mousePress(win, izquierdo, nada, desde)
    for paso in range(1, 6):
        QTest.mouseMove(win, desde + (hasta - desde) * paso / 5)
        QTest.qWait(10)
    assert win.property("target") == "app03"
    foto("fijadas-arrastre")
    QTest.mouseRelease(win, izquierdo, nada, hasta)
    assert acts == [("reorder", "app00", "app03")] and _orden(pinned) != antes  # y no la abre
    # Soltarla fuera no hace nada.
    QTest.mousePress(win, izquierdo, nada, centro("pinned-app-app04"))
    QTest.mouseMove(win, centro("pinned-app-app04") + (hasta - desde))
    QTest.mouseMove(win, QPointF(2, 2).toPoint())
    QTest.mouseRelease(win, izquierdo, nada, QPointF(2, 2).toPoint())
    assert len(acts) == 1 and win.property("dragged") == ""

    QTest.mouseClick(win, derecho, nada, centro("pinned-app-app01"))
    QTest.qWait(500)
    assert win.height() > alto and _buscar(win.contentItem(), "pinned-menu-title").property("text") == "App 1"
    assert _buscar(win.contentItem(), "pinned-choice-to_extras") and not _buscar(win.contentItem(), "pinned-choice-to_bar")
    foto("fijadas-menu")
    QTest.keyClick(win, Qt.Key.Key_Escape)  # primero se pliega el menú
    QTest.qWait(500)
    assert win.property("menuFor") == "" and win.isVisible() and win.height() == alto
    QTest.mouseClick(win, derecho, nada, centro("pinned-app-app09"))
    QTest.qWait(500)
    assert _buscar(win.contentItem(), "pinned-choice-to_bar") and not _buscar(win.contentItem(), "pinned-choice-to_extras")
    _pulsar(win, "pinned-choice-swap-app02")
    assert acts[-1] == ("swap", "app09", "app02") and win.property("menuFor") == ""
    QTest.qWait(500)
    QTest.mouseClick(win, izquierdo, nada, centro("pinned-app-app02"))
    assert acts[-1][:2] == ("open", "app02")
    assert not warnings, warnings
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()
