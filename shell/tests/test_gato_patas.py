"""CatPaws: the paws follow the keys, whatever the typing speed."""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtQml import QQmlComponent, QQmlEngine
from PyQt6.QtQuick import QQuickItem  # noqa: F401  (or its items arrive as plain QObject)

from shell.tests.qt_support import gui_application

QML = Path(__file__).parents[1] / "qt/qml"
GATOS = Path(__file__).parents[1] / "assets/cat/keyboard"
PATAS = GATOS / "blackhole_svg/patas"
CUADRO = 1000 / 60


class Teclado:
    """Drives the paws by hand, one 60 Hz frame at a time."""

    def __init__(self, patas):
        self.patas, self.ahora = patas, 1_000_000.0
        self.abajo = [False, False]

    def __getattr__(self, nombre):
        return self.patas.property(nombre)

    def tecla(self, lado, abajo):
        self.abajo[lado] = abajo
        self.patas.hear(self.abajo, lado if abajo else -1, self.ahora)

    def pasar(self, ms):
        alturas = []
        for _ in range(round(ms / CUADRO)):
            self.ahora += CUADRO
            self.viva = self.patas.step(CUADRO, self.ahora)
            alturas.append((self.leftUp, self.rightUp))
        return alturas


@pytest.fixture
def teclado():
    app = gui_application()
    engine = QQmlEngine()
    engine.addImportPath(str(QML))
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(QML / "bar/CatPaws.qml")))
    patas = component.create()
    assert patas is not None, component.errorString()
    patas.setProperty("folder", QUrl.fromLocalFile(str(PATAS)))
    patas.setProperty("resting", True)
    patas.setProperty("typing", True)
    yield Teclado(patas)
    patas.deleteLater()
    app.processEvents()


def test_a_key_lowers_its_paw_at_once_and_the_other_waits_up(teclado):
    teclado.pasar(400)
    assert teclado.shown and teclado.leftUp == teclado.rightUp > 0.85 and not teclado.viva
    teclado.tecla(0, True)
    alturas = teclado.pasar(34)
    assert alturas[0][0] < 0.3 and alturas[1][0] < 0.05 and alturas[1][1] > 0.85


def test_it_stays_down_while_held_pushes_and_then_rests(teclado):
    teclado.pasar(400)
    teclado.tecla(1, True)
    assert teclado.pasar(130)[-1][1] == pytest.approx(0, abs=0.02)
    assert teclado.pasar(700)[-1][1] == pytest.approx(-0.14, abs=0.011)
    assert not teclado.viva and teclado.lean > 3  # nothing left to paint
    teclado.tecla(1, False)
    subida = [derecha for _izquierda, derecha in teclado.pasar(400)]
    assert max(subida[:8]) > 0.85 and teclado.ready < max(subida) < teclado.ready * 1.2
    assert not teclado.viva and teclado.lean == 0


def test_a_tap_too_short_for_a_frame_is_still_seen(teclado):
    teclado.pasar(400)
    teclado.tecla(0, True)
    teclado.tecla(0, False)
    assert min(izquierda for izquierda, _ in teclado.pasar(60)) < 0.05


@pytest.mark.parametrize("cada,pulsada", [(200, 90), (120, 80), (70, 60), (45, 40)])
def test_no_speed_leaves_the_paws_behind(teclado, cada, pulsada):
    """Every key shows its own stroke, and the last one ends when it ends."""
    teclado.pasar(400)
    for _ in range(30):
        antes = teclado.leftUp
        teclado.tecla(0, True)
        golpe = [teclado.leftUp] + [izquierda for izquierda, _ in teclado.pasar(pulsada)]
        assert max(antes, *golpe) - min(golpe) > 0.3 and min(golpe) < 0.1
        teclado.tecla(0, False)
        teclado.pasar(cada - pulsada)
    teclado.pasar(500)
    assert teclado.leftUp == pytest.approx(teclado.ready, abs=0.01) and not teclado.viva


def test_from_rest_the_hand_rises_and_falls_without_teleporting(teclado):
    teclado.tecla(0, True)
    assert teclado.leftUp == 0  # the key alone moves nothing: the next frames do
    for fotograma in (1000 / 144, CUADRO):
        alturas = [teclado.leftUp]
        for _ in range(round(90 / fotograma)):
            teclado.ahora += fotograma
            teclado.patas.step(fotograma, teclado.ahora)
            alturas.append(teclado.leftUp)
        assert max(alturas) > 0.3 and alturas[-1] < 0.02
        assert max(abs(b - a) for a, b in zip(alturas, alturas[1:])) < 0.4
        teclado.tecla(0, True)


def test_each_height_has_its_drawing_of_the_arm_and_the_shoulder_stays(teclado):
    from shell.servicios.teclado.gatos import posturas

    patas = teclado.patas
    patas.setProperty("folder", QUrl.fromLocalFile(str(GATOS / "kira/patas")))
    patas.setProperty("poses", posturas(GATOS / "kira/patas"))
    brazo = patas.findChild(QObject, "keyboard-cat-paw-left")
    lado, vistas = brazo.property("width"), []
    for altura in (0, .1, .3, .5, .7, .9, 1.25):
        patas.setProperty("leftUp", altura)
        (vista,) = [h.property("source").fileName() for h in brazo.childItems() if h.property("source") and h.isVisible()]
        vistas.append(vista)
        assert abs(brazo.y()) < lado * .157 * .066  # what is between two drawings, never the whole arm
    assert vistas == ["izquierda.svg", *(f"izquierda-{n}.svg" for n in (1, 2, 4, 5, 7, 10))]


def test_rhythm_raises_the_paws_and_a_slow_hand_does_not(teclado):
    def escribir(cada, teclas):
        for i in range(teclas):
            teclado.tecla(i % 2, True); teclado.pasar(cada / 2)
            teclado.tecla(i % 2, False); teclado.pasar(cada / 2)
    escribir(350, 12)
    assert teclado.ready == pytest.approx(0.9) and not teclado.wild
    escribir(130, 20)
    assert teclado.ready > 1.1 and teclado.wild
    escribir(500, 6)
    assert not teclado.wild


def test_it_lands_before_the_idle_picture_returns(teclado):
    teclado.pasar(400)
    teclado.patas.setProperty("typing", False)
    assert teclado.shown
    teclado.pasar(400)
    assert not teclado.shown and abs(teclado.leftUp) < 0.02
    teclado.patas.setProperty("typing", True)
    teclado.patas.setProperty("resting", False)  # another state, not idle: at once
    teclado.patas.setProperty("typing", False)
    assert not teclado.shown


def test_in_its_other_self_the_hand_that_strikes_closes_the_clap(teclado):
    mano = {"eje": [0, 200], "va": [100, 0, 0], "chispa": [0, 0]}
    teclado.patas.setProperty("clap", [mano, mano])
    for quieto, teclea in ((False, False), (True, True)):  # it comes from another state
        teclado.patas.setProperty("resting", quieto); teclado.patas.setProperty("typing", teclea)
    lee = lambda: (teclado.leftGone, teclado.rightGone)
    assert max(map(abs, lee())) < .02  # open, as in the idle picture
    teclado.tecla(0, True); teclado.pasar(120)
    izquierda, derecha = lee()
    assert izquierda == pytest.approx(1, abs=.02) and abs(derecha) < .05  # the other waits still
    teclado.tecla(1, True); teclado.pasar(120)
    assert lee() == (pytest.approx(.55, abs=.02),) * 2  # both: they meet in the middle
    teclado.tecla(0, False); teclado.tecla(1, False)
    teclado.patas.setProperty("typing", False); teclado.pasar(1500)
    assert max(map(abs, lee())) < .02 and not teclado.shown


@pytest.mark.parametrize("carpeta", sorted(p.name for p in GATOS.iterdir() if p.is_dir()))
def test_every_cat_types_with_loose_paws_on_the_edge_of_the_bar(carpeta):
    """The standard: a new cat needs its layers (libreto/GATOS.md)."""
    from PyQt6.QtSvg import QSvgRenderer
    from shell.servicios.teclado.gatos import CAPAS, cargar_gato

    gui_application()
    gato = cargar_gato(GATOS / carpeta)
    patas = gato.patas
    assert patas, f"{carpeta}: python3 libreto/<gato>.py {GATOS / carpeta} patas"
    # Each arm in several poses, or its hand changes at once: a blink.
    assert gato.posturas[0] > 1 and not list(patas.glob("palma-*"))
    dibujos = [QSvgRenderer(str(patas / f"{capa}.svg")) for capa in (*CAPAS, *(f"{lado}-{n}" for lado in CAPAS[2:] for n in range(1, gato.posturas[0])))]
    assert all(dibujo.isValid() for dibujo in dibujos)
    (medida,) = {(d.defaultSize().width(), d.defaultSize().height()) for d in dibujos}
    # Same height above the floor as the idle picture, 92 below.
    reposo = GATOS / carpeta / "idle/1.svg"
    if reposo.read_bytes()[:4] != b"\x89PNG":
        assert medida == (360, QSvgRenderer(str(reposo)).defaultSize().height() + 92)


@pytest.mark.parametrize("carpeta", ["blackhole_svg", "explorador"])
def test_the_body_stands_on_the_floor_whatever_its_canvas(teclado, carpeta):
    patas = teclado.patas
    patas.setProperty("height", 52)
    patas.setProperty("folder", QUrl.fromLocalFile(str(GATOS / carpeta / "patas")))
    cuerpo = patas.findChild(QObject, "keyboard-cat-body")
    pintado, lado = cuerpo.property("paintedHeight"), cuerpo.property("height")
    figura = cuerpo.parentItem().parentItem()
    suelo = figura.y() + (lado + pintado) / 2 - lado * 92 / 360
    assert pintado > 0 and suelo == pytest.approx(52, abs=0.1)


def test_each_cat_leans_its_own_way(tmp_path):
    from shell.servicios.teclado.gatos import cargar_gato

    assert cargar_gato(GATOS / "CC").inclina == 10 and cargar_gato(GATOS / "blanco").recorre == 0.6 and cargar_gato(GATOS / "morado").inclina == 3.5
    (tmp_path / "patas").mkdir()
    for texto, grados in (("{", 3.5), ('{"inclina": "x"}', 3.5), ("[]", 3.5), ('{"inclina": 90}', 20)):
        (tmp_path / "patas/ajustes.json").write_text(texto)
        gato = cargar_gato(tmp_path)
        assert (gato.inclina, gato.recorre) == (grados, 1)
