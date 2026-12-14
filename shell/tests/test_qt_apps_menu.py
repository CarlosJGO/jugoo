"""Apps launcher right-click menu follows the Jugoo theme and the app's state."""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QMetaObject, QObject, QUrl
from PyQt6.QtGui import QColor
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.icons_provider import ThemeIconProvider
from shell.tests.qt_support import gui_application

QML = Path(__file__).parents[1] / "qt/qml"


def test_apps_context_menu_is_themed_and_contextual():
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(r.toString() for r in rows))
    engine.loadData(b'''
import QtQuick
import "apps"
Window { width: 500; height: 420; visible: true; color: "black"
    AppsView { objectName: "apps"; anchors.fill: parent }
}''', QUrl.fromLocalFile(str(QML / "AppsMenuProbe.qml")))
    window = engine.rootObjects()[0]
    shot = os.environ.get("JUGOO_MENU_SHOT")
    try:
        menu = window.findChild(QObject, "apps-context-menu")
        menu.setProperty("app", {"id": "kitty", "favorite": True, "pinned": False, "ignored": False})
        QMetaObject.invokeMethod(menu, "open")
        QTest.qWait(250)
        labels = [menu.itemAt(i).property("text") for i in range(menu.property("count"))]
        assert "Quitar de favoritos" in labels and "Fijar en el radial" in labels and "Ignorar" in labels
        background = menu.property("background")
        assert QColor(background.property("color")).lightness() < 128  # dark surface, not Qt's default
        if shot:
            window.grabWindow().save(shot)
        assert not [w for w in warnings if "not a wayland window" not in w], warnings
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
