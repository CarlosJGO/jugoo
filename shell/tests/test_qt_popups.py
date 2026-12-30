"""Popups pequeños de la barra en Qt: calendario y memoria."""
import json
import os
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest

from shell.eventbus import EventBus
from shell.qt.bridge.protocol import POPUP_VIEWS, BridgeError, Message, decode_line, encode_message
from shell.qt.host.popups import QtClockPopup, QtMemoryPopup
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
