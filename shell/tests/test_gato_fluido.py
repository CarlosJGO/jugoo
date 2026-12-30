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


def _a_la_vista(piezas):
    """Those seen at both ends of the lap: the others may jump."""
    for pieza in piezas:
        ve = pieza.get("ve", 1)
        if min(ve[0], ve[-1]) >= .5 if isinstance(ve, list) else ve >= .5:
            yield pieza
            yield from _a_la_vista(pieza.get("hijos", ()))


@pytest.mark.parametrize("nombre,estado", CON_PIEZAS)
def test_the_pieces_are_there_and_the_lap_closes(nombre, estado):
    carpeta, ms = cargar_gato(cat_dir(nombre)).fluidos[estado]
    datos = json.loads(escena(carpeta.as_uri()))
    nodos = list(_nodos(datos["piezas"]))
    assert {n["svg"] for n in nodos if "svg" in n} == {p.name for p in carpeta.glob("*.svg")}
    # A greeting is seen once in a while: it may be heavier.
    assert 400 <= ms <= 8000 and len(nodos) <= (300 if estado == "saludar" else 200)
    if datos.get("una"):
        return  # a story: it does not go back to where it started
    for nodo in _a_la_vista(datos["piezas"]):
        for clave in ("x", "y", "sx", "sy"):
            if isinstance(nodo.get(clave), list):
                assert nodo[clave][0] == pytest.approx(nodo[clave][-1], abs=.02), (nodo.get("svg"), clave)


def test_these_states_move_and_the_rest_are_frames():
    """GATOS.md: every cat but the pixel art one, which would lose its pixels,
    and the one made of video pictures, which has no strokes to move."""
    for nombre in available_cats():
        gato = cargar_gato(cat_dir(nombre))
        assert set(gato.fluidos) == (set() if nombre in ("isaac", "pollito") else {e for e in FLUIDOS if e in gato.estados}), nombre
        assert not {"despedir", "teclear"} & set(gato.fluidos)


def test_a_greeting_stays_at_its_end_unless_it_is_told_again(gato):
    rig = gato.findChild(QObject, "keyboard-cat-rig")
    carpeta, ms = cargar_gato(cat_dir("morado")).fluidos["saludar"]
    rig.setProperty("folder", QUrl(carpeta.as_uri()))
    rig.setProperty("scene", escena(carpeta.as_uri()))
    laps = []
    rig.lapped.connect(lambda: laps.append(rig.property("clock")))
    rig.setProperty("running", True)
    rig.setProperty("clock", ms - 100)
    QTest.qWait(250)
    # The bar may be late to change of state: the first frame must not flash.
    assert rig.property("once") and rig.phase() == 1 and len(laps) == 1
    rig.setProperty("again", True)
    assert 0 < rig.phase() < .5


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
        assert not rig.property("shown")
        assert picture.property("visible") or otro.parts[-3] == "blanco"  # still behind the smoke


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


def test_a_loose_eye_looks_somewhere_else_every_lap(gato):
    rig = gato.findChild(QObject, "keyboard-cat-rig")
    ojo = {"svg": "1.svg", "caja": [0, 0, 10, 10], "azar": [15, 14], "x": 0, "y": 0}
    rig.setProperty("scene", json.dumps({"ms": 7000, "suave": 0, "piezas": [ojo, ojo]}))
    QQmlEngine.setObjectOwnership(rig, QQmlEngine.ObjectOwnership.CppOwnership)
    motor = QQmlEngine.contextForObject(rig).engine()
    lee = motor.evaluate("(function(r) { r.wander(); return r.nodes.map(n => [n.data.x, n.data.y]) })")
    vistas = []
    for _ in range(20):
        for xs, ys in lee.call([motor.newQObject(rig)]).toVariant():
            assert len(xs) == len(ys) > 50 and xs[0] == ys[0] == xs[-1] == ys[-1] == 0
            assert max(map(abs, xs)) <= 15 and max(map(abs, ys)) <= 14
            assert max((x / 15) ** 2 + (y / 14) ** 2 for x, y in zip(xs, ys)) > .3  # far enough to be seen
            vistas.append((tuple(xs), tuple(ys)))
    assert len(set(vistas)) == len(vistas)  # neither eye repeats itself, nor copies the other


def test_a_piece_rests_where_it_says_and_hides_what_it_carries(gato):
    rig = gato.findChild(QObject, "keyboard-cat-rig")
    caja = [0, 0, 10, 10]
    hijo = {"svg": "2.svg", "caja": caja, "x": [0, 8, 0]}
    rig.setProperty("scene", json.dumps({"ms": 1000, "suave": 350, "piezas": [
        {"svg": "1.svg", "caja": caja, "x": [20, 40, 20], "reposo": {"x": 5}},
        {"corta": 1, "ve": [1, 0, 1], "hijos": [hijo]}]}))
    motor = QQmlEngine.contextForObject(rig).engine()
    pose = motor.evaluate("(function(r, f, w) { r.pose(f, w); return [r.nodes[0].item.x, r.nodes[1].item.visible, r.nodes[2].item.x] })")
    en = lambda f, w: pose.call([motor.newQObject(rig), motor.toScriptValue(f), motor.toScriptValue(w)]).toVariant()
    QQmlEngine.setObjectOwnership(rig, QQmlEngine.ObjectOwnership.CppOwnership)
    assert en(0.25, 0)[0] == 5 and en(0.25, 1)[0] == 30
    assert en(0.25, 1)[2] == 4
    assert not rig.property("shown")
    assert en(0.5, 1)[2] == 4  # its parent is gone: nothing to work out
