"""QML editor for Configuraciones → General → Aplicaciones de inicio."""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.icons_provider import ThemeIconProvider
from shell.tests.qt_support import gui_application

QML = Path(__file__).parents[1] / "qt/qml"


def _item_names(item):
    names = {item.objectName()}
    for child in item.childItems():
        names |= _item_names(child)
    return names


def test_startup_apps_editor_adds_app_file_and_toggles():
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
Window { width: 600; height: 500; visible: true
    StartupAppsEditor { objectName: "editor"; width: 580; value: "[]" }
}''', QUrl.fromLocalFile(str(QML / "StartupProbe.qml")))
    window = engine.rootObjects()[0]
    # Qt keeps the first CenterApi registered in the process.
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    saved = []

    def fake(op, data):
        if op == "apps.snapshot":
            return {"apps": [{"id": "aidyc.desktop", "name": "AidyC", "icon": "aidyc"},
                             {"id": "kitty.desktop", "name": "kitty", "icon": "kitty"}]}
        if op == "settings.pick_file":
            return {"ok": True, "path": "/tmp/x.py", "name": "x.py", "command": "python3 /tmp/x.py"}
        if op == "settings.set":
            saved.append(data)
        return {}

    api._connected = True
    api._safe_request = fake
    editor = window.findChild(QObject, "editor")
    try:
        apps = json.loads(api.allAppsJson())
        assert [a["id"] for a in apps] == ["aidyc.desktop", "kitty.desktop"]
        # Same calls the QML buttons make.
        editor.setProperty("apps", apps)
        editor.add({"type": "app", "id": "aidyc.desktop", "name": "AidyC", "icon": "aidyc", "enabled": True})
        picked = json.loads(api.pickFile("x"))
        editor.add({"type": "command", "command": picked["command"], "name": picked["name"], "enabled": True})
        QTest.qWait(30)
        stored = json.loads(saved[-1]["value"])
        assert saved[-1]["key"] == "general.aplicaciones_inicio_json"
        assert [e.get("id") or e.get("command") for e in stored] == ["aidyc.desktop", "python3 /tmp/x.py"]
        # Already-added apps disappear from the picker.
        assert [a["id"] for a in editor.filteredApps().toVariant()] == ["kitty.desktop"]
        assert {"startup-entry-0", "startup-entry-1"} <= _item_names(window.contentItem())
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
