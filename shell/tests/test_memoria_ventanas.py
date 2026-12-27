"""Las ventanas cerradas sueltan sus gráficos tras un rato, y solo ellas."""
import os
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest

from shell.qt.runtime import memoria
from shell.tests.qt_support import gui_application


class Ventana(QObject):
    visibleChanged = pyqtSignal(bool)

    def __init__(self, name):
        super().__init__()
        self.setObjectName(name)
        self.pasos = []
        self.contenido = QQuickItem()

    def setPersistentGraphics(self, value): self.pasos.append(value)
    def setPersistentSceneGraph(self, value): pass
    def releaseResources(self): self.pasos.append("suelta")
    def contentItem(self): return self.contenido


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


def test_las_formas_se_vuelven_a_dibujar_tras_soltar(monkeypatch):
    """Sin esto el cañón del radial no volvía: su geometría no cambia nunca."""
    gui_application()
    monkeypatch.setattr(memoria, "_devolver_al_sistema", Mock())
    engine = QQmlApplicationEngine()
    engine.loadData(b"""
import QtQuick
import QtQuick.Shapes
Window {
    property var cambios: []
    property bool igual: curva.preferredRendererType === Shape.CurveRenderer
                         && normal.preferredRendererType === Shape.UnknownRenderer
    Item {
        visible: false
        Shape { id: curva; preferredRendererType: Shape.CurveRenderer
                onPreferredRendererTypeChanged: cambios = cambios.concat("curva") }
    }
    Shape { id: normal; onPreferredRendererTypeChanged: cambios = cambios.concat("normal") }
}""")
    (window,) = engine.rootObjects()
    vigilante = memoria.LiberadorDeVentanas([window], espera_ms=20)
    window.show()
    window.hide()
    QTest.qWait(80)
    cambios = window.property("cambios")
    cambios = cambios.toVariant() if hasattr(cambios, "toVariant") else cambios
    assert cambios == ["curva", "curva", "normal", "normal"]
    assert window.property("igual")
    vigilante.deleteLater()
    engine.deleteLater()
