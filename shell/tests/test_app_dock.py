"""Barrita de apps abiertas: agrupado, foco y apertura por borde / triple clic."""
import json
import os
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from shell.qt.bridge.protocol import validate_message
from shell.qt.host.app_dock import AppDock


def _w(address, app, title="", fullscreen=0):
    return NS(address=address, app_class=app, application_name=app.title(), title=title, icon=app, fullscreen=fullscreen)


def _ws(name, *windows, active=False):
    return NS(name=name, active=active, windows=windows)


def test_groups_windows_and_keeps_order():
    dock = AppDock()
    ws = [_ws("1", _w("1", "kitty", "uno"), _w("2", "zen")), _ws("2", _w("3", "Kitty", "dos"), _w("9", "com.jugoo.Shell"))]
    rows = dock.apps(ws, "2")
    assert [(r["key"], r["count"], r["focused"]) for r in rows] == [("kitty", 2, False), ("zen", 1, True)]
    assert rows[0]["tooltip"] == "Kitty\nuno\ndos"
    # Mover una ventana de espacio no reordena los iconos.
    assert [r["key"] for r in dock.apps([_ws("1", _w("2", "zen"), _w("1", "kitty"))], "2")] == ["kitty", "zen"]


def test_click_goes_to_last_used_then_cycles():
    dock = AppDock()
    ws = [_ws("1", _w("1", "kitty"), _w("2", "kitty"), _w("3", "zen"))]
    dock.apps(ws, "2")
    dock.apps(ws, "3")
    assert dock.target(ws, "kitty") == "2"
    dock.apps(ws, "2")
    assert dock.target(ws, "kitty") == "1"
    assert dock.target(ws, "cerrada") is None


def test_hides_the_workspace_in_view_unless_something_covers_it():
    dock = AppDock()
    here = _ws("2", _w("1", "kitty"), _w("2", "zen"), active=True)
    assert dock.apps([here], "2") == []  # todo está a la vista: no hay barrita
    other = _ws("5", _w("3", "kitty", "lejos"))
    rows = dock.apps([here, other], "2")
    assert [(r["key"], r["count"]) for r in rows] == [("kitty", 1)]
    assert dock.target([here, other], "kitty") == "3"  # va a la de otro espacio, no a la de aquí
    for mode in (1, 2):  # maximizada o pantalla completa: salen las demás de aquí
        covered = _ws("2", _w("1", "kitty"), _w("2", "zen", fullscreen=mode), active=True)
        assert [(r["key"], r["count"]) for r in dock.apps([covered, other], "2")] == [("kitty", 2)]
    # Con el nombre del espacio del monitor de la barra manda ese, no el activo.
    assert [r["key"] for r in dock.apps([here, other], "2", current="5")] == ["kitty", "zen"]


def test_setting_defaults_on_and_protocol():
    from shell import config
    from shell.settings.schema import settings_by_key

    assert config.APP_DOCK_ENABLED is True and settings_by_key()["barra.app_dock_enabled"].default is True
    validate_message({"op": "bar.event", "payload": {"kind": "dock", "target": "kitty"}})


@pytest.fixture
def dock_window():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance

    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.qt.runtime.layer_shell import configure_layer_shell
    from shell.tests.qt_support import gui_application

    qml = Path(__file__).parents[1] / "qt/qml"
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(qml))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    if not configure_layer_shell(engine):
        pytest.skip("sin layer-shell-qt")
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    requests = []
    api._connected = True
    api._safe_request = lambda op, data: requests.append((op, data)) or {"ok": True}
    api._dock_json = "{}"
    engine.load(QUrl.fromLocalFile(str(qml / "AppDockWindow.qml")))
    assert engine.rootObjects(), warnings
    window = engine.rootObjects()[0]
    try:
        yield api, window, requests
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def _state(api, fullscreen):
    apps = [{"key": k, "name": k, "icon": k, "count": n, "focused": k == "kitty", "tooltip": k}
            for k, n in (("kitty", 2), ("firefox", 1), ("obsidian", 1))]
    api._apply_dock({"dock": {"enabled": True, "top": 55, "fullscreen": fullscreen, "apps": apps}})


def _wait(check, timeout_ms=4000):
    from PyQt6.QtTest import QTest

    for _ in range(timeout_ms // 20):
        if check():
            return True
        QTest.qWait(20)
    return bool(check())


def _move(window, x, y=300):
    from PyQt6.QtCore import QPoint
    from PyQt6.QtTest import QTest

    QTest.mouseMove(window, QPoint(x, y))


def test_opens_on_hover_and_focuses_app(dock_window):
    from PyQt6.QtCore import QObject, QPoint, Qt
    from PyQt6.QtTest import QTest

    api, window, requests = dock_window
    assert not window.isVisible()  # desactivada: ni siquiera existe la capa
    _state(api, False)
    region = window.mask().boundingRect()
    assert window.isVisible() and region.width() == 2
    assert (region.top(), region.bottom() + 1) == (55, window.height())  # ni tapa la barra ni se sale
    _move(window, 1)
    assert _wait(lambda: window.property("progress") == 1)
    # Solo el panel y la franja del borde: encima y debajo, los clics son de las ventanas.
    panel = window.findChild(QObject, "dock-panel")
    top, bottom = int(panel.property("y")), int(panel.property("y") + panel.property("height"))
    mask, middle = window.mask(), window.width() // 2
    assert top > 55 and bottom < window.height()
    assert mask.contains(QPoint(middle, top + 1)) and mask.contains(QPoint(4, top + 1))
    assert not mask.contains(QPoint(middle, top - 2)) and not mask.contains(QPoint(middle, bottom + 2))
    assert mask.contains(QPoint(1, top - 2)) and mask.contains(QPoint(1, bottom + 2))
    if os.environ.get("JUGOO_GUARDAR_DOCK"):
        QTest.qWait(200)
        window.grabWindow().save(os.environ["JUGOO_GUARDAR_DOCK"] + "-panel.png")
    # Tres iconos de 44 px centrados: el del medio es firefox.
    QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=QPoint(window.width() // 2, window.height() // 2))
    assert requests[-1] == ("bar.event", {"kind": "dock", "target": "firefox"})
    window.left()
    assert _wait(lambda: window.property("progress") == 0)
    assert window.mask().boundingRect().width() == 2


def test_the_first_trip_to_the_panel_has_more_time(dock_window):
    from PyQt6.QtTest import QTest

    api, window, _requests = dock_window
    _state(api, False)
    _move(window, 1, 100)
    assert _wait(lambda: window.property("progress") == 1)
    window.left()  # cruza la zona libre camino del panel
    QTest.qWait(500)
    assert window.property("opened") and not window.property("reached")
    _move(window, window.width() // 2, window.height() // 2)
    assert _wait(lambda: window.property("reached"))
    window.left()  # y ya de vuelta se recoge como siempre
    QTest.qWait(600)
    assert not window.property("opened") and not window.property("reached")


def test_fullscreen_needs_triple_click(dock_window):
    from PyQt6.QtCore import QPoint, Qt
    from PyQt6.QtTest import QTest

    api, window, _requests = dock_window
    _state(api, True)
    assert window.mask().boundingRect().top() == 0
    _move(window, 1)
    assert _wait(lambda: window.property("armed"))
    QTest.qWait(400)
    assert not window.property("opened")  # solo la luz
    if os.environ.get("JUGOO_GUARDAR_DOCK"):
        window.grabWindow().save(os.environ["JUGOO_GUARDAR_DOCK"] + "-luz.png")
    edge = QPoint(1, 300)
    for _ in range(2):
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=edge)
    assert not window.property("opened") and window.property("clicks") == 2
    assert _wait(lambda: window.property("clicks") == 0)  # dos clics sueltos caducan
    for _ in range(3):
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=edge)
    assert window.property("opened") and not window.property("armed")
    assert window.mask().contains(QPoint(15, 30))  # la franja sigue ancha hasta llegar al panel
    _state(api, False)  # salir de pantalla completa la recoge
    assert not window.property("opened")


def test_clock_ticks_do_not_rebuild_icons():
    from shell.qt.runtime.api import CenterApi
    from shell.tests.qt_support import gui_application

    gui_application()
    api, seen = CenterApi(), []
    api.dockJsonChanged.connect(lambda: seen.append(1))
    for second in range(3):
        api._apply_dock({"clock": second, "dock": {"enabled": True, "apps": []}})
    assert len(seen) == 1 and json.loads(api.dockJson)["enabled"]


def test_dock_travels_alone_without_touching_the_bar():
    from shell.qt.bridge.protocol import Message
    from shell.qt.runtime.api import CenterApi
    from shell.tests.qt_support import gui_application

    gui_application()
    api, seen = CenterApi(), []
    api.dockJsonChanged.connect(lambda: seen.append("dock"))
    api.barLiveJsonChanged.connect(lambda: seen.append("live"))
    api.barJsonChanged.connect(lambda: seen.append("bar"))
    api._handle_push(Message(op="bar.live", payload={"dock": {"enabled": True, "apps": []}}))
    assert seen == ["dock"] and json.loads(api.dockJson)["enabled"]
    api._handle_push(Message(op="bar.live", payload={"dock": {"enabled": False}, "cat": {"typing": True}}))
    assert seen == ["dock", "dock", "live"] and json.loads(api.barLiveJson) == {"cat": {"typing": True}}
