"""Render Qt power menu/confirmations with simulated actions, without starting services."""
from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def main() -> None:
    from PyQt6.QtCore import QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest
    from shell.tests.qt_support import gui_application
    from shell.qt.runtime.api import CenterApi
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.qt.host.power import QtPowerMenu
    from shell.qt.bridge.protocol import Message
    from shell.qt.bridge.serialize import serialize_theme_tokens
    from shell.ui.theme import load_theme

    app = gui_application()
    api = CenterApi()
    host = SimpleNamespace(_show_generation=1, is_visible=True, current_view="power",
                           _server=SimpleNamespace(broadcast=lambda *_: None))
    # No executor is attached; this preview never dispatches a system action.
    menu = QtPowerMenu(host, None)
    api._safe_request = lambda *_: menu.snapshot()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    engine = QQmlApplicationEngine()
    from shell.qt.runtime.layer_shell import configure_layer_shell
    configure_layer_shell(engine)
    root = Path(__file__).resolve().parents[1] / "qt" / "qml"
    engine.addImportPath(str(root))
    configure_icon_theme()
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    engine.load(QUrl.fromLocalFile(str(root / "PowerWindow.qml")))
    assert engine.rootObjects()
    window = engine.rootObjects()[0]
    api._handle_push(Message(op="show", payload={"view": "power"}))
    for key in ("space", "matrix"):
        theme = load_theme(root.parents[2] / "themes" / f"{key}.toml")
        api._apply_theme_payload(serialize_theme_tokens({}, theme=theme, starfield=True))
        for action in ("menu", "logout", "reboot", "shutdown"):
            menu.reset()
            if action != "menu":
                menu.handle(dict(kind="select", action=action, session=1))
            api._apply_power(menu.snapshot())
            QTest.qWait(320)
            path = f"/tmp/jugoo-power-{key}-{action}.png"
            assert window.grabWindow().copy(0, 0, window.width(), window.property("cardHeight")).save(path)
            print(path)
    window.hide()
    app.processEvents()


if __name__ == "__main__":
    main()
