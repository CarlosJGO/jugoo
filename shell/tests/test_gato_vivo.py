"""CatLife: what the cats do between one trick and the next (bar/catlife.js)."""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlComponent, QQmlEngine
from PyQt6.QtQuick import QQuickItem  # noqa: F401  (or its items arrive as plain QObject)
from PyQt6.QtTest import QTest

from shell.servicios.teclado.gatos import available_cats, cat_dir
from shell.tests.qt_support import gui_application

BARRA = Path(__file__).parents[1] / "qt/qml/bar"
FORMAS = [n + forma for n in available_cats() for forma in ("", "/otra") if not forma or (cat_dir(n) / "otra").is_dir()]
PRUEBA = b"""import QtQuick
import "catlife.js" as Life
QtObject {
    function named(url) { return Life.nameOf(url) }
    // Two minutes of a cat: [region, turn, sx, sy, x, y, light] of each part, ten times a second.
    function watch(name, weight) {
        if (!Life.CATS[name]) return ""
        var parts = Life.wake(name), seen = []
        for (var t = 1e6; t < 1e6 + 120000; t += 100)
            seen.push(Life.pose(parts, m => Life.value(m, t), weight).slice(0, parts.length).map(
                m => [[m.m11, m.m21, m.m31, m.m41], m.m13, m.m23, m.m33, m.m32, m.m42, m.m43]))
        return JSON.stringify(seen)
    }
}"""


@pytest.fixture(scope="module")
def vida():
    gui_application()
    engine = QQmlEngine()
    component = QQmlComponent(engine)
    component.setData(PRUEBA, QUrl.fromLocalFile(str(BARRA / "prueba.qml")))
    item = component.create()
    assert item is not None, component.errorString()
    yield item
    item.deleteLater()


@pytest.mark.parametrize("nombre", FORMAS)
def test_every_cat_has_a_life_of_its_own_and_it_is_a_quiet_one(vida, nombre):
    visto = vida.watch(nombre, 1)
    assert visto, f"{nombre} no está en catlife.js: ver «Vida en reposo» en libreto/GATOS.md"
    visto = json.loads(visto)
    assert 2 <= len(visto[0]) <= 8  # the shader has room for eight
    for parte in zip(*visto):
        (x, y, ancho, alto), *_ = parte[0]
        assert ancho > 0 and alto > 0 and -20 <= x <= 380
        poses = [p[1:] for p in parte]
        assert len({tuple(p) for p in poses}) > 1, f"{nombre}: la parte de ({x}, {y}) no se mueve"
        for _giro, sx, sy, dx, dy, _luz in poses:
            assert max(abs(dx), abs(dy)) <= 15 and .6 < sx < 1.6 and .6 < sy < 1.6
    for pose in json.loads(vida.watch(nombre, 0))[:50]:  # on its way out it ends as it is drawn
        assert all(abs(v - q) < 1e-6 for p in pose for v, q in zip(p[1:], (0, 1, 1, 0, 0, 0)))


def test_it_knows_who_is_on_screen(vida):
    assert vida.named("file:///x/keyboard/tux/idle/1.svg") == "tux"
    assert vida.named("file:///x/keyboard/tux/trajes/01_arch/idle/3.svg") == "tux"
    assert vida.named("file:///x/keyboard/goku/otra/1.svg") == "goku/otra"
    assert vida.named("file:///x/keyboard/goku/saludar/1.svg") == ""


def test_it_lives_only_while_it_rests_and_somebody_sees_it():
    app = gui_application()
    engine = QQmlEngine()
    engine.addImportPath(str(BARRA.parent))
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(BARRA / "KeyboardCat.qml")))
    gato = component.create()
    assert gato is not None, component.errorString()
    vivo = gato.findChild(QObject, "keyboard-cat-life")
    cuadro = lambda estado: QUrl((cat_dir("morado") / estado / "1.svg").as_uri())
    gato.setProperty("source", cuadro("idle"))
    assert not vivo.property("wanted")  # the orbits and the settings do not ask for it
    gato.setProperty("alive", True)
    assert vivo.property("wanted")
    for propiedad, valor, nada in (("typing", True, False), ("talk", QUrl("file:///x"), QUrl()), ("source", cuadro("pensar"), cuadro("idle"))):
        gato.setProperty(propiedad, valor)
        assert not vivo.property("wanted"), propiedad
        gato.setProperty(propiedad, nada)
        assert vivo.property("wanted"), propiedad
    # Painted by software there is no shader: the picture stays as it was, in sight.
    QTest.qWait(80)
    assert not vivo.property("moving") and gato.findChild(QObject, "keyboard-cat-picture").property("visible")
    gato.deleteLater()
    app.processEvents()
