"""Every Settings page: all its settings shown, under the right heading, values kept live."""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QObject, QPointF, QUrl
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.qt.bridge.serialize import serialize_settings_catalog
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.icons_provider import ThemeIconProvider
from shell.settings.schema import build_settings_catalog
from shell.tests.qt_support import gui_application

QML = Path(__file__).parents[1] / "qt/qml"
# Edited inside the card of a sibling setting.
COVERED = {"general.avatar_crop", "general.machine_image_crop", "pantalla.lock_wallpaper_path", "sddm.background_path"}


def _items(item):
    yield item
    for child in item.childItems():
        yield from _items(child)


def test_every_page_shows_its_settings_and_survives_value_changes():
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 700; visible: true; color: "#14142a"
    SettingsView { objectName: "view"; anchors.fill: parent }
}''', QUrl.fromLocalFile(str(QML / "PagesProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    api._safe_request = lambda op, data: {}
    catalog = build_settings_catalog()
    values = {item.key: item.default for item in catalog}
    payload = serialize_settings_catalog(catalog, values)
    view = window.findChild(QObject, "view")
    shots = os.environ.get("JUGOO_PAGES_SHOTS")

    def publish():
        api._settings_json = json.dumps(payload)
        api.settingsJsonChanged.emit()

    try:
        publish()
        for page in payload["categories"]:
            view.setProperty("categoryId", page["id"])
            QTest.qWait(30)
            items = list(_items(window.contentItem()))
            cards = {i.objectName()[8:]: i for i in items if i.objectName().startswith("setting-")}
            assert list(cards) == [s["key"] for s in page["settings"] if s["key"] not in COVERED], page["id"]
            for key, card in cards.items():
                inner = card.property("item")
                assert inner is not None and card.height() > 20 and abs(inner.width() - card.width()) < 1, key
            # Cards must not overlap.
            spans = sorted((c.mapToScene(QPointF(0, 0)).y(), c.height()) for c in cards.values())
            assert all(a + h <= b + 0.5 for (a, h), (b, _) in zip(spans, spans[1:])), page["id"]
            headings = [i.property("text") for i in items if i.objectName().startswith("section-") and i.isVisible()]
            assert headings == list(dict.fromkeys(s["section"] for s in page["settings"])), page["id"]
            if shots:
                flick = next(i for i in items if i.property("contentHeight") is not None and i.property("contentY") is not None)
                window.setHeight(int(flick.property("contentHeight")) + 80)
                QTest.qWait(60)
                window.grabWindow().save(f"{shots}/{page['id']}.png")
                window.setHeight(700)

        view.setProperty("categoryId", "multimedia")
        QTest.qWait(30)
        key = "multimedia.startup_sound_path"
        find = lambda: next(i for i in _items(window.contentItem()) if i.objectName() == "setting-" + key)
        before = find()
        payload["values"][key] = "/a/nuevo.ogg"
        publish()
        QTest.qWait(30)
        assert find() is before  # same editor, new value
        name = next(i for i in _items(window.contentItem()) if i.objectName() == key + "-name")
        assert name.property("text") == "nuevo.ogg"
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
