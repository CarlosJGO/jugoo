"""Clima en Qt: botón de la barra, desplegable y buscador de ciudad en Configuración."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QPointF, QUrl, Qt
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest

from shell.qt.bridge.protocol import BridgeError, Message, encode_message
from shell.qt.host.weather import QtWeatherPanel
from shell.qt.runtime.api import CenterApi
from shell.servicios.clima import geocodificacion
from shell.tests.test_qt_bar import bar  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[1] / "qt" / "qml"
PANEL = {
    "hay_datos": True, "mensaje": "", "lugar": "Bogotá", "detalle": "Colombia", "origen": "ciudad",
    "cargando": False, "error": "", "actualizado": "hoy 10:30", "viejo": False, "unidad": "°C",
    "fuente": "Datos: MET Norway · Lugar: © OpenStreetMap",
    "actual": {"temp": "14°", "icon": "weather-few-clouds-symbolic", "texto": "Parcialmente nublado",
               "detalles": "Humedad 80 % · Viento 9 km/h", "max": "21°", "min": "9°"},
    "horas": [{"hora": f"{h}:00", "temp": "15°", "icon": "weather-showers-symbolic"} for h in (12, 14, 16)],
    "dias": [{"nombre": n, "fecha": "22 dic", "max": "21°", "min": "9°", "icon": "weather-showers-symbolic",
              "texto": "Lluvia", "lluvia": "3 mm"} for n in ("Hoy", "Mañana", "Jueves")],
}


@pytest.fixture
def panel():
    host = SimpleNamespace(_show_generation=3, is_visible=True, current_view="weather", hide=Mock())
    service = Mock(payload_panel=Mock(return_value=dict(PANEL)))
    return QtWeatherPanel(host, service, open_settings=Mock())


def test_panel_snapshot_push_and_settings_action(panel):
    assert panel.snapshot()["lugar"] == "Bogotá" and panel.snapshot()["session"] == 3
    panel.host._server = SimpleNamespace(broadcast=Mock())
    panel.changed()
    assert panel.host._server.broadcast.call_args.args[0].op == "weather.changed"
    panel.host.current_view = "network"
    panel.host._server.broadcast.reset_mock()
    panel.changed()
    panel.host._server.broadcast.assert_not_called()
    assert panel.handle({"kind": "settings", "session": 3})["ok"] is False  # otra vista
    panel.host.current_view = "weather"
    assert panel.handle({"kind": "settings", "session": 2})["ok"] is False  # sesión vieja
    assert panel.handle({"kind": "settings", "session": 3}) == {"ok": True}
    panel.open_settings.assert_called_once()


@pytest.mark.parametrize("payload", [{"kind": "borrar", "session": 1}, {"kind": "settings", "session": "1"}])
def test_protocol_rejects_invalid_weather_actions(payload):
    from shell.qt.bridge.protocol import decode_line
    with pytest.raises(BridgeError):
        decode_line(encode_message(Message(op="weather.action", payload=payload)))


def _engine(api, tmp_path):
    from shell.qt.runtime.icons_provider import ThemeIconProvider
    from shell.qt.runtime.layer_shell import configure_layer_shell
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    assert configure_layer_shell(engine)
    root = ROOT
    engine.addImportPath(str(root))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda items: warnings.extend(item.toString() for item in items))
    return engine, warnings, root


def test_qml_weather_panel_shows_forecast_and_opens_settings(tmp_path):
    from shell.qt.runtime.icons_provider import configure_icon_theme
    from shell.tests.qt_support import gui_application
    app = gui_application()
    configure_icon_theme()
    api = CenterApi()
    requests = []
    api._safe_request = lambda op, payload: (dict(PANEL, session=5) if op == "weather.snapshot"
                                             else requests.append((op, payload)) or {"ok": True})
    engine, warnings, root = _engine(api, tmp_path)
    engine.load(QUrl.fromLocalFile(str(root / "WeatherWindow.qml")))
    assert engine.rootObjects(), warnings
    win = engine.rootObjects()[0]
    api._apply_weather(dict(PANEL, session=5))
    api._handle_push(Message(op="show", payload={"view": "weather", "anchor": {"popup_width": 380, "popup_height": 600}}))
    QTest.qWait(60)
    assert win.isVisible() and api.view == "weather"
    assert win.findChild(QObject, "weather-place").property("text") == "Bogotá"
    assert win.findChild(QObject, "weather-temp").property("text") == "14°"
    assert win.findChild(QObject, "weather-days").property("visible")
    QTest.qWait(400)  # PanelSizing anima la altura
    assert win.height() > 300
    assert win.grabWindow().save(str(tmp_path / "clima.png"))
    win.findChild(QObject, "weather-settings").clicked.emit()
    assert requests[-1] == ("weather.action", {"kind": "settings", "session": 5})
    # Sin datos: el mensaje explica qué hacer y no se ven filas vacías.
    api._apply_weather({"hay_datos": False, "mensaje": "Elige tu ciudad en Configuración", "session": 5})
    QTest.qWait(20)
    assert win.findChild(QObject, "weather-warning").property("text").startswith("Elige tu ciudad")
    assert not win.findChild(QObject, "weather-now").property("visible")
    api._handle_push(Message(op="show", payload={"view": "search"}))
    assert not win.isVisible()
    assert not warnings, warnings
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def test_qml_city_editor_searches_on_demand_and_saves_the_choice(monkeypatch, tmp_path):
    from shell.tests.qt_support import gui_application
    app = gui_application()
    api = CenterApi()
    requests = []
    api._safe_request = lambda op, payload: requests.append((op, payload)) or {"ok": True}
    buscados = []

    def buscar(texto):
        buscados.append(texto)
        return [{"nombre": "Medellín", "detalle": "Antioquia, Colombia", "lat": 6.24, "lon": -75.58}]

    monkeypatch.setattr(geocodificacion, "buscar", buscar)
    engine, warnings, root = _engine(api, tmp_path)
    settings = root / "settings"
    engine.loadData(b'import QtQuick\nimport QtQuick.Window\nWindow { width: 420; height: 320; visible: true\n'
                    b'  property alias editor: editor\n'
                    b'  WeatherCityEditor { id: editor; width: 400; definition: ({key: "clima.ciudad_json", label: "Ciudad"}) } }',
                    QUrl.fromLocalFile(str(settings / "Prueba.qml")))
    assert engine.rootObjects(), warnings
    editor = engine.rootObjects()[0].property("editor")
    field = editor.findChild(QObject, "clima-ciudad-buscar")
    field.setProperty("text", "Medellín")
    QTest.qWait(10)
    assert buscados == []  # escribir no consulta nada
    field.accepted.emit()
    for _ in range(50):
        if editor.property("results").toVariant():
            break
        QTest.qWait(20)
    assert buscados == ["Medellín"]
    resultados = editor.property("results").toVariant()
    assert resultados[0]["nombre"] == "Medellín"
    editor.choose(resultados[0])
    op, payload = requests[-1]
    assert op == "settings.set" and payload["key"] == "clima.ciudad_json"
    assert json.loads(payload["value"]) == {"nombre": "Medellín", "detalle": "Antioquia, Colombia", "lat": 6.24, "lon": -75.58}
    editor.setProperty("value", payload["value"])
    QTest.qWait(10)
    assert editor.findChild(QObject, "clima-ciudad-actual").property("text") == "Medellín · Antioquia, Colombia"
    editor.findChild(QObject, "clima-ciudad-quitar").clicked.emit()
    assert requests[-1] == ("settings.set", {"key": "clima.ciudad_json", "value": ""})
    assert not warnings, warnings
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def test_bar_shows_weather_and_click_opens_the_panel(bar, tmp_path):  # noqa: F811
    from shell.qt.runtime.icons_provider import configure_icon_theme
    from shell.tests.qt_support import gui_application
    bar.shell.clima_service = Mock(payload_barra=Mock(return_value={
        "visible": True, "icon": "weather-showers-symbolic", "temp": "18°", "stale": False, "tooltip": "Bogotá · Lluvia"}))
    bar.shell.control_center_controller = Mock()
    assert bar.snapshot()["weather"]["temp"] == "18°"
    app = gui_application()
    configure_icon_theme()
    engine, _warnings, root = _engine(CenterApi(), tmp_path)
    engine.load(QUrl.fromLocalFile(str(root / "BarWindow.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi")
    api._connected = True
    requests = []
    api._safe_request = lambda op, data: requests.append((op, data)) or {}
    try:
        api._handle_push(Message(op="bar.state", payload=bar.snapshot()))
        window.setWidth(1920)
        QTest.qWait(100)
        assert window.findChild(QObject, "bar-weather-temp").property("text") == "18°"
        button = window.findChild(QQuickItem, "bar-button:weather")
        assert button.isVisible() and button.width() > 20
        centro = button.mapToScene(QPointF(button.width() / 2, button.height() / 2)).toPoint()
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centro)
        QTest.qWait(30)
        clicks = [p for op, p in requests if op == "bar.event" and p["kind"] == "click"]
        assert [p["target"] for p in clicks] == ["weather"]
        assert bar.handle(clicks[0]) == {"ok": True}
        anchor = bar.shell.control_center_controller.toggle_weather_panel.call_args.args[0]
        assert set(anchor) == {"x", "y", "width", "height"}
        # Oculto en Configuración: el botón no ocupa sitio.
        bar.shell.clima_service.payload_barra.return_value = {"visible": False}
        api._handle_push(Message(op="bar.state", payload=bar.snapshot()))
        QTest.qWait(30)
        assert not button.isVisible() and button.width() == 0
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
