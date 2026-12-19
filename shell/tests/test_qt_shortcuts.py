"""QML editor for Configuraciones → Atajos."""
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


def test_shortcut_editor_saves_file_shortcut_and_lists_it():
    app = gui_application()
    registered = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registered)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda rows: warnings.extend(row.toString() for row in rows))
    api = None
    stored = []
    requests = []

    def fake(op, data):
        requests.append((op, data))
        if op == "shortcuts.snapshot":
            return {"shortcuts": stored, "active_binds": [
                {"keys": "SUPER + Q", "signature": "SUPER+Q", "description": "Cerrar", "default_description": "Cerrar",
                 "custom": False, "category": "Ventanas"}]}
        if op == "shortcuts.describe":
            return {"ok": True}
        if op == "settings.pick_file":
            return {"ok": True, "path": "/tmp/x.sh", "name": "x.sh", "command": "sh /tmp/x.sh"}
        if op == "shortcuts.add":
            stored.append(dict(data, id="n1", keys_display="SUPER + ALT + X", target=data["command"],
                               mods=data["mods"].split()))
            return {"ok": True}
        return {}

    # Hook the bridge before QML's Component.onCompleted runs reload().
    registered._safe_request = fake
    engine.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 600; visible: true
    ShortcutSettings { objectName: "editor"; width: 620 }
}''', QUrl.fromLocalFile(str(QML / "ShortcutsProbe.qml")))
    window = engine.rootObjects()[0]
    api = engine.singletonInstance("Jugoo.Center", "CenterApi") or registered
    api._safe_request = fake
    editor = window.findChild(QObject, "editor")
    try:
        editor.reload()
        assert len(editor.property("activeBinds").toVariant()) == 1
        editor.beginEdit(None)
        # Same steps as the "Archivo" button.
        picked = json.loads(api.pickFile("x"))
        editor.setProperty("kind", "file")
        editor.setProperty("command", picked["command"])
        editor.setProperty("appName", picked["name"])
        window.findChild(QObject, "shortcut-key").setProperty("text", "x")
        window.findChild(QObject, "shortcut-description").setProperty("text", "  Lanza mi script ")
        editor.save()
        QTest.qWait(30)
        op, payload = [r for r in requests if r[0] == "shortcuts.add"][-1]
        assert payload["kind"] == "file" and payload["command"] == "sh /tmp/x.sh"
        assert payload["mods"] == "SUPER" and payload["key"] == "x"
        assert payload["description"] == "Lanza mi script"
        assert editor.property("message") == "Atajo guardado y aplicado."
        assert editor.property("editing") == ""
        assert "shortcut-entry-0" in _item_names(window.contentItem())

        # Base binds: listed with their description; editing sends it to the bridge.
        editor.setProperty("showActive", True)
        QTest.qWait(30)
        assert "shortcut-base-0" in _item_names(window.contentItem())
        bind = editor.property("activeBinds").toVariant()[0]
        editor.saveDescription(bind, "Cerrar la ventana")
        assert ("shortcuts.describe", {"signature": "SUPER+Q", "description": "Cerrar la ventana"}) in requests
        assert not [w for w in warnings if "not a wayland window" not in w]
    finally:
        window.hide()
        engine.deleteLater()
        app.processEvents()
