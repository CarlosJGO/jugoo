"""Bar widget sizes: the general one, the ones set by hand and how the bar draws them."""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QPoint, QPointF, Qt, QUrl
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell import config
from shell.qt.bridge.protocol import Message
from shell.qt.bridge.serialize import serialize_settings_catalog
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
from shell.qt.runtime.layer_shell import configure_layer_shell
from shell.settings.schema import build_settings_catalog
from shell.settings.widget_sizes import WIDGETS, bar_height, manual_sizes, widget_scales
from shell.tests.qt_support import gui_application
from shell.tests.test_qt_bar import bar  # noqa: F401  (fixture)

QML = Path(__file__).parents[1] / "qt/qml"
SHOTS = os.environ.get("JUGOO_PAGES_SHOTS")


def _items(item):
    yield item
    for child in item.childItems():
        yield from _items(child)


def test_a_widget_set_by_hand_ignores_the_general_size():
    scales = widget_scales(80, '{"tray": 110}')
    assert scales["tray"] == 1.1
    assert {value for key, value in scales.items() if key != "tray"} == {0.8}
    assert set(widget_scales(80, "{}").values()) == {0.8}


@pytest.mark.parametrize("raw", ["", None, "no", "[1]", '{"tray": "x", "otro": 90, "date": true, "cat": NaN}'])
def test_bad_manual_sizes_are_ignored(raw):
    assert manual_sizes(raw) == {}


def test_manual_sizes_stay_in_range():
    assert manual_sizes('{"tray": 5, "date": 900}') == {"tray": 60, "date": 130}


def test_bar_height_is_the_chosen_one_unless_widgets_do_not_fit():
    assert bar_height(55, widget_scales(130, "{}")) == 55
    assert bar_height(44, widget_scales(100, '{"cat": 130}')) == 44  # the cat has air above
    assert bar_height(30, widget_scales(100, "{}")) == 40
    assert bar_height(30, widget_scales(80, "{}")) == 32
    assert bar_height(30, widget_scales(110, "{}")) == 44
    assert bar_height(80, widget_scales(60, "{}")) == 80


def test_bar_state_carries_sizes_and_height(bar, monkeypatch):  # noqa: F811
    monkeypatch.setattr(config, "BAR_WIDGET_SCALE", 130)
    monkeypatch.setattr(config, "BAR_WIDGET_SCALES_JSON", '{"date": 70}')
    payload = bar.snapshot()
    assert payload["height"] == 55 and payload["widget_scales"]["date"] == 0.7
    monkeypatch.setattr(config, "BAR_HEIGHT", 71)
    assert bar.snapshot()["height"] == 71
    assert payload["widget_scales"]["media"] == 1.3
    bar.set_retract(200)
    assert bar.retract == 71  # hides the whole bar, not just 55 px


def _engine():
    app = gui_application()
    api = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    configure_layer_shell(engine)
    configure_icon_theme()
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    return app, engine, warnings, api


def test_bar_draws_each_size_and_reports_where_things_are(bar, monkeypatch):  # noqa: F811
    app, engine, warnings, registered = _engine()
    engine.load(QUrl.fromLocalFile(str(QML / "BarWindow.qml")))
    assert engine.rootObjects(), warnings
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    sent = []
    api._safe_request = lambda op, data: sent.append(data) or {}

    def show(general, manual="{}", height=55):
        monkeypatch.setattr(config, "BAR_HEIGHT", height)
        monkeypatch.setattr(config, "BAR_WIDGET_SCALE", general)
        monkeypatch.setattr(config, "BAR_WIDGET_SCALES_JSON", manual)
        sent.clear()
        api._handle_push(Message(op="bar.state", payload=bar.snapshot()))
        QTest.qWait(300)
        if SHOTS:
            window.grabWindow().save(f"{SHOTS}/barra-{general}-{len(manual)}-{height}.png")
        return [p for p in sent if p["kind"] == "layout"][-1]["anchors"]

    try:
        window.setWidth(1366)
        normal = show(100)
        small = show(80)
        for key in ("power", "settings", "clock", "tasks", "sound", "memory", "media", "workspace:1"):
            assert small[key][2] == pytest.approx(normal[key][2] * 0.8, abs=1.5), key
            # Popups open under the anchor: they must not move up.
            assert small[key][1] + small[key][3] == pytest.approx(normal[key][1] + normal[key][3], abs=1.5), key
        mixed = show(80, '{"power": 100}')
        assert mixed["power"][2] == normal["power"][2] and mixed["settings"][2] == small["settings"][2]

        for size, asked, real in ((100, 44, 44), (100, 30, 40), (80, 30, 32), (130, 55, 55)):
            short = show(size, height=asked)
            assert window.height() == real
            for key, (_x, y, _w, h) in short.items():
                drawn = h if size >= 100 else h * size / 100
                middle = y + h / 2
                if key.startswith("workspace:"):  # overhang their clipped strip
                    drawn -= 7 * size / 100
                assert middle - drawn / 2 >= -1 and middle + drawn / 2 <= real + 1, (size, key, y, h)
            slot = window.findChild(QObject, "bar-cat-slot")
            assert slot.mapToScene(QPointF(0, slot.property("height"))).y() == pytest.approx(real)

        big = show(130, height=71)
        assert window.height() == 71
        assert all(y >= 0 and y + h <= 71 for _x, y, _w, h in big.values()), big
        # The cat still stands on the lower edge of the bar.
        slot = window.findChild(QObject, "bar-cat-slot")
        assert slot.mapToScene(QPointF(0, slot.property("height"))).y() == pytest.approx(71)
        x, y, w, h = big["power"]
        sent.clear()
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=QPoint(x + w - 2, y + h - 2))
        assert any(p.get("target") == "power" for p in sent)
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def test_media_block_is_wide_only_while_something_sounds(bar):  # noqa: F811
    app, engine, warnings, registered = _engine()
    engine.load(QUrl.fromLocalFile(str(QML / "BarWindow.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    api._safe_request = lambda op, data: {}
    media = window.findChild(QObject, "bar-media")

    def spectrum(visible):
        api._handle_push(Message(op="bar.spectrum", payload={"visible": visible, "bars": [0.5] * 8}))

    try:
        window.setWidth(1366)
        payload = bar.snapshot()
        payload["media"]["show_spectrum"] = True
        api._handle_push(Message(op="bar.state", payload=payload))
        spectrum(False)
        QTest.qWait(50)
        assert media.property("width") == 168
        spectrum(True)
        QTest.qWait(80)
        assert 168 < media.property("width") < 280  # on its way, no jump
        QTest.qWait(500)
        assert media.property("width") == 280
        # Between two songs it stays open; after a while in silence it folds.
        spectrum(False)
        QTest.qWait(600)
        spectrum(True)
        QTest.qWait(1200)
        assert media.property("width") == 280
        spectrum(False)
        QTest.qWait(2200)
        assert media.property("width") == 168
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def test_settings_card_moves_all_one_or_levels_them():
    app, engine, warnings, registered = _engine()
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 700; visible: true; color: "#14142a"
    SettingsView { objectName: "view"; anchors.fill: parent }
}''', QUrl.fromLocalFile(str(QML / "WidgetSizesProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    catalog = build_settings_catalog()
    payload = serialize_settings_catalog(catalog, {item.key: item.default for item in catalog})
    sent = []

    def request(op, data):
        if op == "settings.set":
            sent.append((data["key"], data["value"]))
            payload["values"][data["key"]] = data["value"]
            api._settings_json = json.dumps(payload)
            api.settingsJsonChanged.emit()
        return {}

    api._safe_request = request
    find = lambda name: next(i for i in _items(window.contentItem()) if i.objectName() == name)
    size = lambda name: round(find("widget-size-" + name).property("value"))

    def press(name, key):
        find("widget-size-" + name).forceActiveFocus()
        QTest.keyClick(window, key)
        QTest.qWait(20)

    try:
        api._settings_json = json.dumps(payload)
        api.settingsJsonChanged.emit()
        window.findChild(QObject, "view").setProperty("categoryId", "barra")
        window.requestActivate()
        QTest.qWait(100)
        assert not find("widget-size-level").isEnabled()
        press("general", Qt.Key.Key_Left)
        assert sent == [("barra.widget_scale", 95)]
        assert {size(key) for key, _name, _height in WIDGETS} == {95}

        press("tray", Qt.Key.Key_Left)
        press("tray", Qt.Key.Key_Left)
        assert json.loads(sent[-1][1]) == {"tray": 85}
        assert find("widget-size-manual-tray").isVisible()
        press("general", Qt.Key.Key_Left)
        assert size("general") == 90 and size("date") == 90 and size("tray") == 85
        if SHOTS:
            window.grabWindow().save(f"{SHOTS}/tamanos.png")

        button = find("widget-size-level")
        spot = button.mapToScene(QPointF(button.width() / 2, button.height() / 2)).toPoint()
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=spot)
        QTest.qWait(20)
        assert sent[-1] == ("barra.widget_scales_json", "{}")
        assert size("tray") == 90 and not find("widget-size-manual-tray").isVisible()
        press("general", Qt.Key.Key_Right)
        assert size("tray") == 95  # follows again
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
