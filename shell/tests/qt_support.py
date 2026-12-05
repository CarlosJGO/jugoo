"""Keep one GUI application alive across QML test modules and animations."""
from PyQt6.QtGui import QGuiApplication

_application = None


def gui_application():
    global _application
    if _application is None:
        _application = QGuiApplication.instance() or QGuiApplication([])
        _application.setQuitOnLastWindowClosed(False)
    return _application
