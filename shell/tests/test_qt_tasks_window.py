"""TasksWindow.qml driven by the real QtTasksPanel (local + AIDYC in one list)."""
import os
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.eventbus import EventBus
from shell.qt.bridge.protocol import Message
from shell.qt.host.tasks import QtTasksPanel
from shell.qt.runtime.api import CenterApi
from shell.servicios.tareas.tasks import TasksService
from shell.tests.test_tasks_panel import FakeProvider, _service


def _names(item):
    names = {item.objectName()}
    for child in item.childItems():
        names |= _names(child)
    return names


def test_tasks_window_lists_local_and_aidyc_together(tmp_path):
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.tests.qt_support import gui_application

    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    root = Path(__file__).resolve().parents[1] / "qt" / "qml"
    engine.addImportPath(str(root))
    configure_layer_shell(engine)
    configure_icon_theme()
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(r.toString() for r in rows))
    engine.load(QUrl.fromLocalFile(str(root / "TasksWindow.qml")))
    assert engine.rootObjects(), warnings
    win = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered

    host = SimpleNamespace(_show_generation=2, is_visible=True, current_view="tasks",
                           _server=SimpleNamespace(broadcast=Mock()))
    provider = FakeProvider(gestor=True, usuario="yo")
    provider.add(7, "Revisar factura", asignado="yo")
    provider.add(8, "Llamar proveedor", asignado="ana")
    aidyc, _ = _service(provider)
    panel = QtTasksPanel(host, TasksService(EventBus(), path=tmp_path / "t.json"), aidyc, lambda _k: None)

    def request(op, data):
        if op == "tasks.snapshot":
            return panel.snapshot()
        if op == "tasks.action":
            reply = panel.handle(data)
            api._apply_tasks(panel.snapshot())
            return reply
        return {"ok": True}

    api._safe_request = request
    try:
        api._apply_tasks(panel.snapshot())
        api._handle_push(Message(op="show", payload={"view": "tasks", "anchor": {"popup_width": 380, "popup_height": 560}}))
        QTest.qWait(60)
        assert win.isVisible()
        # New local task through the composer.
        win.openComposer(None)
        win.findChild(QObject, "tasks-title").setProperty("text", "Comprar pan")
        win.saveComposer()
        QTest.qWait(30)
        assert win.property("feedback") == "" and win.property("editing") == ""
        titles = [r.title for r in panel.service.snapshot.tasks]
        assert titles == ["Comprar pan"]
        assert panel.service.records()[0].due_date == date.today().isoformat()
        # One list: local + AIDYC (from the cache, no network call), tagged by source.
        state = win.property("state").toVariant()
        assert [s["title"] for s in state["sections"]] == ["Local", "AIDYC · Asignadas a mí", "AIDYC · Equipo"]
        assert provider.calls == []
        names = _names(win.contentItem())
        assert {"task-row-aidyc:7", "task-row-aidyc:8", "task-tag", "tasks-order"} <= names
        assert "tasks-sources" not in names
        # Order by creation: a single untitled section.
        win.act("view", {"order": "creacion"})
        QTest.qWait(30)
        state = win.property("state").toVariant()
        assert [s["title"] for s in state["sections"]] == [""] and len(state["sections"][0]["rows"]) == 3
        # New AIDYC task from the composer's source picker.
        win.openComposer(None)
        win.setProperty("composerSource", "aidyc")
        win.findChild(QObject, "tasks-title").setProperty("text", "Enviar informe")
        win.saveComposer()
        assert "create" in provider.calls
        provider.calls.clear()
        win.act("sync", {})
        assert provider.calls[:1] == ["pull"]
        QTest.qWait(500)
        shot = os.environ.get("JUGOO_TASKS_SHOT") or str(tmp_path / "tasks.png")
        assert win.grabWindow().save(shot)
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        api._handle_push(Message(op="hide", payload={"immediate": True}))
        engine.deleteLater()
        app.processEvents()
