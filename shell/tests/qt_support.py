"""Keep one GUI application alive across QML test modules and animations."""
from PyQt6.QtGui import QGuiApplication

_application = None


def gui_application():
    global _application
    if _application is None:
        _application = QGuiApplication.instance() or QGuiApplication([])
        _application.setQuitOnLastWindowClosed(False)
    return _application


def esperar(condicion, ms=3000):
    """Da vueltas al bucle de Qt hasta que se cumpla (PyQt6 no trae qWaitFor)."""
    from PyQt6.QtTest import QTest
    for _ in range(ms // 5):
        if condicion():
            return True
        QTest.qWait(5)
    return bool(condicion())
