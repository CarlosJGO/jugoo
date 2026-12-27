"""CatRig: the states of the cat made of loose pieces."""
import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlComponent, QQmlEngine
from PyQt6.QtQuick import QQuickItem  # noqa: F401  (or its items arrive as plain QObject)
from PyQt6.QtTest import QTest

from shell.servicios.teclado.gatos import FLUIDOS, available_cats, cargar_gato, cat_dir, escena
from shell.tests.qt_support import gui_application

QML = Path(__file__).parents[1] / "qt/qml"
CON_PIEZAS = [(n, e) for n in available_cats() for e in FLUIDOS if e in cargar_gato(cat_dir(n)).fluidos]


def _nodos(piezas):
    for pieza in piezas:
        yield pieza
        yield from _nodos(pieza.get("hijos", ()))


@pytest.mark.parametrize("nombre,estado", CON_PIEZAS)
def test_the_pieces_are_there_and_the_lap_closes(nombre, estado):
    carpeta, ms = cargar_gato(cat_dir(nombre)).fluidos[estado]
    datos = json.loads(escena(carpeta.as_uri()))
    nodos = list(_nodos(datos["piezas"]))
    assert {n["svg"] for n in nodos if "svg" in n} == {p.name for p in carpeta.glob("*.svg")}
    assert 500 <= ms <= 8000 and len(nodos) < 60
    for nodo in nodos:
        ve = nodo.get("ve", 1)
        if ve != 1 and (not nodo.get("corta") or isinstance(ve, list) and max(ve[0], ve[-1]) < .5):
            continue  # it may jump while it is not seen
        for clave in ("x", "y", "sx", "sy"):
            if isinstance(nodo.get(clave), list):
                assert nodo[clave][0] == pytest.approx(nodo[clave][-1], abs=.02), (nodo.get("svg"), clave)


@pytest.fixture
def gato():
    app = gui_application()
    engine = QQmlEngine()
    engine.addImportPath(str(QML))
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(QML / "bar/KeyboardCat.qml")))
    item = component.create()
    assert item is not None, component.errorString()
    item.setProperty("height", 40)
    item.setProperty("sceneOf", engine.evaluate("(function(f) { return '' })"))
    yield item
    item.deleteLater()
    app.processEvents()


def test_it_plays_leaves_smoothly_and_other_states_cut_in(gato):
    rig = gato.findChild(QObject, "keyboard-cat-rig")
    picture = gato.findChild(QObject, "keyboard-cat-picture")
    morado = cargar_gato(cat_dir("morado"))
    carpeta, ms = morado.fluidos["pensar"]
    uri = lambda ruta: QUrl(ruta.as_uri())

    def empieza():
        gato.setProperty("source", uri(morado.estados["pensar"][0]))
        gato.setProperty("rigMs", ms)
        gato.setProperty("rig", uri(carpeta))
        if not rig.property("scene"):  # what the bar's `sceneOf` returns
            rig.setProperty("scene", escena(carpeta.as_uri()))
            gato.setProperty("rig", QUrl())
            gato.setProperty("rig", uri(carpeta))

    empieza()
    assert rig.property("shown") and not picture.property("visible")
    QTest.qWait(450)
    assert rig.property("weight") == 1 and rig.property("moving")
    # Back to rest: it eases into the resting pose and only then stops.
    gato.setProperty("source", uri(morado.estados["idle"][0]))
    gato.setProperty("rig", QUrl())
    assert rig.property("shown") and not picture.property("visible")
    QTest.qWait(600)
    assert not rig.property("shown") and not rig.property("moving") and picture.property("visible")
    # Any other state does not wait, and neither does another cat.
    for otro in (morado.estados["saludar"][0], cat_dir("blanco") / "idle/1.svg"):
        empieza()
        gato.setProperty("source", uri(otro))
        gato.setProperty("rig", QUrl())
        assert not rig.property("shown") and picture.property("visible")


def test_the_dance_follows_the_beat_of_the_music(gato):
    rig = gato.findChild(QObject, "keyboard-cat-rig")
    carpeta, _ms = cargar_gato(cat_dir("morado")).fluidos["bailar"]
    rig.setProperty("folder", QUrl(carpeta.as_uri()))
    rig.setProperty("scene", escena(carpeta.as_uri()))
    assert rig.property("beats") == 4 and not rig.property("followsBeat")
    rig.setProperty("driven", True)  # the test gives the time
    rig.setProperty("beat", [1_000_000, 500])
    rig.setProperty("running", True)
    ahora = 1_000_000.0
    rig.setProperty("last", ahora)

    def lejos():
        """How far from the beat, in beats; two of them are a whole swing."""
        inicio, periodo = rig.property("beat")
        lado = (ahora - inicio) / periodo - rig.phase() * 4
        return abs((lado + 1) % 2 - 1)

    def pasar(ms):
        nonlocal ahora
        fin, mayor = ahora + ms, 0
        while ahora < fin:
            ahora += 33
            antes = rig.phase()
            rig.step(ahora)
            mayor = max(mayor, abs((rig.phase() - antes + .5) % 1 - .5) * 4)
        return mayor

    pasar(1500)
    assert lejos() < .02
    assert pasar(4000) < .08 and lejos() < .02  # 33 ms are .066 beats
    # Another song, or the same one better measured: it glides to the new beat.
    rig.setProperty("beat", [1_000_230, 430])
    assert pasar(1500) < .4 and lejos() < .02
    # The beat is lost: it goes on dancing at its own pace.
    rig.setProperty("beat", [])
    assert not rig.property("followsBeat") and 0 < pasar(500) < .1
