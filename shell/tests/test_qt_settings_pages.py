"""Every Settings page: all its settings shown, under the right heading, values kept live."""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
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
COVERED = {"general.avatar_crop", "general.machine_image_crop", "pantalla.lock_wallpaper_path", "sddm.background_path",
           "barra.keyboard_cat_rotation", "barra.keyboard_cat_rotation_minutes", "barra.keyboard_cat_rotation_presses",
           "barra.keyboard_cat_walk_minutes_max", "barra.keyboard_cat_idle_seconds_max", "barra.widget_scales_json",
           "apariencia.window_border_base"}


def _items(item):
    yield item
    for child in item.childItems():
        yield from _items(child)


def _until(ready, ms):
    for _ in range(ms // 10):
        if ready():
            return True
        QTest.qWait(10)
    return ready()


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


def test_keyboard_cat_picker_shows_each_idle_sprite_and_saves_the_click():
    from PyQt6.QtCore import Qt
    from shell.servicios.teclado.gatos import cat_choices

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
}''', QUrl.fromLocalFile(str(QML / "CatPickerProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    sent = []
    api._safe_request = lambda op, data: sent.append((op, data)) or {}
    catalog = build_settings_catalog()
    values = {item.key: item.default for item in catalog}
    choices = lambda key: cat_choices() if key == "barra.keyboard_cat_style" else None
    payload = serialize_settings_catalog(catalog, values, choices_for=choices)
    try:
        api._settings_json = json.dumps(payload)
        api.settingsJsonChanged.emit()
        window.findChild(QObject, "view").setProperty("categoryId", "gatos")
        QTest.qWait(60)
        items = list(_items(window.contentItem()))
        cards = {i.objectName()[len("keyboard-cat-choice-"):]: i for i in items
                 if i.objectName().startswith("keyboard-cat-choice-")}
        assert set(cards) == {name for name, _label in cat_choices()}
        assert cards["morado"].property("current") and not cards["blanco"].property("current")
        for card in cards.values():
            sprite = next(i for i in _items(card) if i.objectName() == "keyboard-cat-sprite")
            assert sprite.property("source").toString().endswith("/idle/1.svg")
            assert sprite.property("paintedHeight") > 0
        # Only three rows show; the rest scroll inside their bubble, opened at the chosen cat.
        bubble = lambda: next(i for i in _items(window.contentItem()) if i.objectName() == "keyboard-cat-list")

        def in_sight(name):
            top = cards[name].mapToItem(bubble(), QPointF(0, 0)).y()
            return -0.5 <= top and top + cards[name].height() <= bubble().height() + 0.5
        assert bubble().height() == 3 * 96 + 2 * 8 < bubble().property("contentHeight")
        assert in_sight("morado") and not all(map(in_sight, cards))
        spot_y = cards["blanco"].mapToItem(bubble().property("contentItem"), QPointF(0, 0)).y()
        bubble().setProperty("contentY", min(spot_y, bubble().property("contentHeight") - bubble().height()))
        assert in_sight("blanco")
        page = next(i for i in items if i.property("contentY") is not None and i.property("contentHeight") is not None)
        page.setProperty("contentY", max(0, bubble().mapToItem(page.property("contentItem"), QPointF(0, 0)).y() - 100))
        QTest.qWait(30)
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            window.grabWindow().save(os.environ["JUGOO_PAGES_SHOTS"] + "/gatos.png")
        # Under the mouse it greets, again and again; without it, it ends the greeting first.
        middle = cards["blanco"].mapToScene(QPointF(58, 48)).toPoint()
        inside = lambda name: next(i for i in _items(cards["blanco"]) if i.objectName() == name)
        rig, sprite = inside("keyboard-cat-greeting"), inside("keyboard-cat-sprite")
        laps = []
        rig.lapped.connect(lambda: laps.append(1))
        assert sprite.isVisible() and not rig.isVisible()
        QTest.mouseMove(window, middle)
        assert _until(rig.isVisible, 2000) and not sprite.isVisible()
        rig.setProperty("clock", 2100)
        assert _until(lambda: len(laps) == 1, 1000) and rig.property("running")  # tells it again
        QTest.mouseMove(window, middle.__class__(2, 2))
        QTest.qWait(200)
        assert rig.property("running") and rig.isVisible()  # not cut short
        rig.setProperty("clock", 2 * 2240 - 140)
        assert _until(sprite.isVisible, 1000) and not rig.isVisible() and len(laps) == 2

        # The pixel art one goes frame by frame, with the same manners and always at its own size.
        frames, widths = [], set()
        isaac = next(i for i in _items(cards["isaac"]) if i.objectName() == "keyboard-cat-sprite")

        def seen():
            frames.append("/".join(isaac.property("source").toString().split("/")[-2:]))
            widths.add(round(isaac.property("paintedWidth")))
        isaac.sourceChanged.connect(seen)
        seen()
        cards["isaac"].greet()  # the mouse is not on it: once and back
        assert _until(lambda: len(frames) == 10, 4000)
        assert frames == ["idle/1.svg", *(f"saludar/{n}.svg" for n in range(1, 9)), "idle/1.svg"] and widths == {90}
        row = lambda key: next(i for i in _items(window.contentItem()) if i.objectName() == "keyboard-cat-row-" + key)
        assert row("barra.keyboard_cat_rotation").isVisible()
        assert not row("barra.keyboard_cat_rotation_minutes").isVisible()
        assert not row("barra.keyboard_cat_rotation_presses").isVisible()
        payload["values"]["barra.keyboard_cat_rotation"] = "time"
        api._settings_json = json.dumps(payload)
        api.settingsJsonChanged.emit()
        QTest.qWait(30)
        assert row("barra.keyboard_cat_rotation_minutes").isVisible()
        assert not row("barra.keyboard_cat_rotation_presses").isVisible()
        assert row("barra.keyboard_cat_rotation_minutes").property("definition").toVariant()["unit"] == "min"
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            window.grabWindow().save(os.environ["JUGOO_PAGES_SHOTS"] + "/gatos-tiempo.png")
        spot = cards["blanco"].mapToScene(QPointF(cards["blanco"].width() / 2, cards["blanco"].height() / 2)).toPoint()
        QTest.mouseClick(window, Qt.MouseButton.LeftButton, pos=spot)
        assert ("settings.set", {"key": "barra.keyboard_cat_style", "value": "blanco"}) in sent

        # Veto: asks first, never picks the cat, and the answer takes its card away.
        sent.clear()
        left = [{"value": name, "label": label} for name, label in cat_choices() if name != "blanco"]
        api._safe_request = lambda op, data: sent.append((op, data)) or {"ok": True, "choices": left}
        part = lambda name: next(i for i in _items(cards["blanco"]) if i.objectName() == "keyboard-cat-" + name)

        def click(item):
            QTest.mouseClick(window, Qt.MouseButton.LeftButton,
                             pos=item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint())
            QTest.qWait(30)
        click(part("veto"))
        cat_seen = lambda: part("sprite").isVisible() or part("greeting").isVisible()  # the mouse is on it
        assert part("veto-yes").isVisible() and not cat_seen()
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            window.grabWindow().save(os.environ["JUGOO_PAGES_SHOTS"] + "/gatos-veto.png")
        click(part("veto-no"))
        assert cat_seen() and not sent
        click(part("veto"))
        before = bubble().property("contentY")
        click(part("veto-yes"))
        assert sent == [("settings.veto_cat", {"name": "blanco"})]
        shown = {i.objectName() for i in _items(window.contentItem()) if i.objectName().startswith("keyboard-cat-choice-")}
        assert shown == {"keyboard-cat-choice-" + cat["value"] for cat in left}
        limit = bubble().property("contentHeight") - bubble().height()
        assert before > 0 and bubble().property("contentY") == min(before, limit)  # stays where it was
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


@pytest.mark.parametrize("key,card", [("barra.keyboard_cat_walk_minutes", "cat-walk"), ("barra.keyboard_cat_idle_seconds", "cat-idle")])
def test_cat_walk_range_ends_push_each_other(key, card):
    from PyQt6.QtCore import QMetaObject

    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 700; visible: true; color: "#14142a"
    SettingsView { objectName: "view"; anchors.fill: parent }
}''', QUrl.fromLocalFile(str(QML / "RangeProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    catalog = build_settings_catalog()
    low, high = key, key + "_max"
    payload = serialize_settings_catalog(catalog, {item.key: item.default for item in catalog} | {low: 30, high: 10})
    sent = []

    def publish():
        api._settings_json = json.dumps(payload)
        api.settingsJsonChanged.emit()

    def request(_op, data):
        sent.append((data["key"], data["value"]))
        payload["values"][data["key"]] = data["value"]
        publish()
        return {}
    api._safe_request = request
    try:
        publish()
        window.findChild(QObject, "view").setProperty("categoryId", "gatos")
        QTest.qWait(60)
        spin = lambda name: next(i for i in _items(window.contentItem()) if i.objectName() == card + "-" + name)

        def change(name, value):
            sent.clear()
            spin(name).setProperty("value", value)
            QMetaObject.invokeMethod(spin(name), "valueModified")
            return spin("from").property("value"), spin("to").property("value")
        # Saved before there was a maximum: the wait stays as it was.
        assert (spin("from").property("value"), spin("to").property("value")) == (30, 30)
        assert change("from", 4) == (4, 30) and sent == [(low, 4), (high, 30)]
        assert change("to", 8) == (4, 8) and sent == [(high, 8)]
        assert change("from", 12) == (12, 12) and sent == [(high, 12), (low, 12)]
        assert change("to", 6) == (6, 6) and sent == [(low, 6), (high, 6)]
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            change("to", 15)
            QTest.qWait(60)
            window.grabWindow().save(os.environ["JUGOO_PAGES_SHOTS"] + "/gatos-paseo.png")
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()


def test_window_border_card_saves_own_colors_and_goes_back_to_the_theme():
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 200; visible: true; color: "#14142a"
    WindowBorderEditor { objectName: "card"; width: 600; definition: ({ label: "Bordes", description: "Foco y base" }) }
}''', QUrl.fromLocalFile(str(QML / "BorderProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._connected = True
    sent = []
    api._safe_request = lambda op, data: sent.append((data["key"], data["value"])) or {}
    focus, base = "apariencia.window_border_focus", "apariencia.window_border_base"
    try:
        card = window.findChild(QObject, "card")
        color = lambda key: window.findChild(QObject, key + "-color")
        button = window.findChild(QObject, "window-border-theme")
        assert not button.property("visible")
        color(focus).edited.emit(color(focus).property("value"))
        assert sent == []  # untouched: still the theme's
        color(focus).edited.emit("#808080")
        color(base).edited.emit("#000000")
        assert sent == [(focus, "#808080"), (base, "#000000")]
        card.setProperty("values", {focus: "#808080", base: "#000000"})
        assert color(focus).property("value") == "#808080" and color(base).property("value") == "#000000"
        assert button.property("visible")
        QTest.qWait(60)
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            window.grabWindow().save(os.environ["JUGOO_PAGES_SHOTS"] + "/bordes.png")
        sent.clear()
        button.clicked.emit()
        assert sent == [(focus, ""), (base, "")]
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
