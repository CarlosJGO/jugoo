"""Las ventanas cerradas sueltan sus gráficos tras un rato, y solo ellas."""
import os
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtTest import QTest

from shell.qt.runtime import memoria
from shell.tests.qt_support import gui_application


class Ventana(QObject):
    visibleChanged = pyqtSignal(bool)

    def __init__(self, name):
        super().__init__()
        self.setObjectName(name)
        self.pasos = []

    def setPersistentGraphics(self, value): self.pasos.append(value)
    def setPersistentSceneGraph(self, value): pass
    def releaseResources(self): self.pasos.append("suelta")


def test_solo_se_suelta_la_que_sigue_cerrada(monkeypatch):
    gui_application()
    devolver = Mock()
    monkeypatch.setattr(memoria, "_devolver_al_sistema", devolver)
    cerrada, reabierta, animaciones = Ventana("a"), Ventana("b"), Ventana("jugoo-qt-stage")
    vigilante = memoria.LiberadorDeVentanas([cerrada, reabierta, animaciones], espera_ms=40)
    for ventana in (cerrada, reabierta, animaciones):
        ventana.visibleChanged.emit(True)
        ventana.visibleChanged.emit(False)
    reabierta.visibleChanged.emit(True)
    assert cerrada.pasos == []
    QTest.qWait(120)
    assert cerrada.pasos == [False, "suelta", True]
    assert reabierta.pasos == [] and animaciones.pasos == []
    devolver.assert_called_once()
    reabierta.visibleChanged.emit(False)
    QTest.qWait(120)
    assert reabierta.pasos == [False, "suelta", True] and cerrada.pasos == [False, "suelta", True]
    vigilante.deleteLater()
