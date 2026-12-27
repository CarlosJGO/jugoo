"""Las ventanas cerradas sueltan sus gráficos.

Qt guarda el contexto gráfico de cada ventana que se ha abierto alguna vez
(un hilo de dibujo y unos 10 MB cada una). Aquí se suelta cuando lleva un rato
cerrada: reabrirla enseguida es instantáneo, y después cuesta lo mismo que la
primera vez.
"""

from __future__ import annotations

import ctypes

from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtQml import QQmlEngine, QQmlExpression
from PyQt6.QtQuick import QQuickWindow

ESPERA_MS = 30_000
# Anima la salida de los demás: aparece a cada momento y tiene que ser inmediata.
SIEMPRE_LISTAS = frozenset({"jugoo-qt-stage"})
# PyQt no sabe leer este enumerado (1: Shape.GeometryRenderer, 4: Shape.CurveRenderer).
_CAMBIAR_Y_DEVOLVER = """(function(shape) {
    var renderer = shape.preferredRendererType
    shape.preferredRendererType = renderer === 4 ? 1 : 4
    shape.preferredRendererType = renderer
})(this)"""


def _devolver_al_sistema() -> None:
    """glibc se queda la memoria ya libre; esto se la devuelve al sistema."""
    try:
        ctypes.CDLL(None).malloc_trim(0)
    except (AttributeError, OSError):  # musl
        pass


def _redibujar_formas(item) -> None:
    """Un `Shape` con CurveRenderer pierde su dibujo al soltar los gráficos.

    Solo lo repite si cambia su geometría: el que no cambia (el cañón del
    radial) no volvía a verse. Cambiarle el dibujante y devolvérselo marca todos
    sus trazos como pendientes para cuando la ventana se abra.
    """
    if item.inherits("QQuickShape"):
        QQmlExpression(QQmlEngine.contextForObject(item), item, _CAMBIAR_Y_DEVOLVER).evaluate()
    for hijo in item.childItems():
        _redibujar_formas(hijo)


class LiberadorDeVentanas(QObject):
    """Vigila las ventanas y suelta los gráficos de las que siguen cerradas."""

    def __init__(self, windows, espera_ms: int = ESPERA_MS, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._pendientes: list[QQuickWindow] = []
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(espera_ms)
        self._timer.timeout.connect(self._soltar)
        for window in windows:
            if window.objectName() not in SIEMPRE_LISTAS:
                window.visibleChanged.connect(lambda visible, w=window: self._cambio(w, visible))

    def _cambio(self, window: QQuickWindow, visible: bool) -> None:
        if window in self._pendientes:
            self._pendientes.remove(window)
        if not visible:
            self._pendientes.append(window)
            self._timer.start()  # vuelve a contar: se sueltan todas juntas, en reposo

    def _soltar(self) -> None:
        cerradas, self._pendientes = self._pendientes, []
        for window in cerradas:
            window.setPersistentGraphics(False)
            window.setPersistentSceneGraph(False)
            window.releaseResources()
            window.setPersistentGraphics(True)
            window.setPersistentSceneGraph(True)
            _redibujar_formas(window.contentItem())
        _devolver_al_sistema()
