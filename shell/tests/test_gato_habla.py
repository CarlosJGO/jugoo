"""``hablando``: a body that talks, with the paws of typing (libreto/GATOS.md)."""
import os
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtTest import QTest

from shell.qt.host.assistant import QtAssistant, _speech_ms
from shell.servicios.teclado.animacion import Animador
from shell.servicios.teclado.gatos import CAPAS, CARICIA, HABLANDO, IDLE, SALUDAR, TECLEAR, available_cats, cargar_gato, cat_dir
from shell.tests.test_gato_estados import _crear, _svg
from shell.tests.test_gato_patas import CUADRO, Teclado, teclado  # noqa: F401  (fixture)

SVG = QUrl.fromLocalFile


@pytest.mark.parametrize("nombre", available_cats())
def test_every_cat_talks(nombre):
    """The standard: silent, at least three syllables and the emphasis, on the floor of the typing layers."""
    from PyQt6.QtSvg import QSvgRenderer
    from shell.tests.qt_support import gui_application

    gui_application()
    gato = cargar_gato(cat_dir(nombre))
    cuadros = gato.estados.get(HABLANDO, ())
    assert len(cuadros) >= 5, f"{nombre}: hablando(self) in its script"
    assert [int(c.stem) for c in cuadros] == list(range(1, len(cuadros) + 1))
    assert len({c.read_bytes() for c in cuadros}) == len(cuadros)
    dibujos = [QSvgRenderer(str(c)) for c in cuadros]
    assert all(d.isValid() for d in dibujos)
    (ancho, alto), = {(d.defaultSize().width(), d.defaultSize().height()) for d in dibujos}
    assert ancho == 360 and alto >= 207 + 92 and gato.alto <= 1


@pytest.fixture
def gato(tmp_path):
    carpeta = _crear(tmp_path / "habla", idle=1, teclear=2, saludar=2, caricia=2, bailar=4, caminar=7, hablando=5)
    for capa in CAPAS:
        _svg(carpeta / "patas" / f"{capa}.svg")
    return cargar_gato(carpeta)


def test_it_goes_on_typing_while_it_talks(gato):
    a = Animador(gato)
    a.musica = True
    a.hablar(2000, 1000)
    cuadro, espera = a.actualizar(1000)
    assert a.estado == HABLANDO and cuadro == gato.estados[IDLE][0] and espera == 2000 and not a.tecleando
    a.tecla(1100)
    assert a.actualizar(1100)[1] == 1900 and a.estado == HABLANDO and a.tecleando
    a.soltar(1200)
    assert a.actualizar(1200)[1] == 500  # when the paws come down
    assert a.actualizar(1700)[1] == 1300 and not a.tecleando
    a.tecla(2900)
    a.actualizar(3000)
    assert a.estado == TECLEAR and a.tecleando


def test_what_goes_before_and_what_waits(gato):
    a = Animador(gato)
    a.disparar(SALUDAR, 0)
    a.hablar(1000, 100)
    dura = a.duracion(SALUDAR)
    assert (a.actualizar(dura - 1), a.estado)[1] == SALUDAR
    assert a.actualizar(dura)[1] == 1000 and a.estado == HABLANDO  # nothing of it is lost
    assert a.viajar(300, dura + 10) == 0  # it does not leave in the middle of a sentence
    a.disparar(CARICIA, dura + 20); a.actualizar(dura + 20)
    assert a.estado == CARICIA
    a.cancelar(); a.quieto = True; a.actualizar(dura + 30)
    assert a.estado == IDLE  # nobody sees it
    a.quieto = False; a.hablar(0, dura + 40); a.actualizar(dura + 40)
    assert a.estado == IDLE


def test_without_loose_paws_it_does_not_talk(tmp_path):
    assert HABLANDO not in cargar_gato(_crear(tmp_path / "simple", idle=1, teclear=2, hablando=5)).estados


def test_with_another_self_it_comes_back_first(gato, tmp_path):
    _crear(tmp_path / "habla", otra=2, volver=2)
    a = Animador(cargar_gato(tmp_path / "habla"))
    a.actualizar(0); a.otra = True; a.estado = "otra"
    a.hablar(1000, 50)
    a.actualizar(50)
    assert a.estado == "volver"
    vuelta = a.duracion("volver")
    assert a.actualizar(50 + vuelta)[1] == 1000 and a.estado == HABLANDO


@pytest.fixture
def hablador(teclado):  # noqa: F811
    p = teclado.patas
    p.setProperty("height", 52); p.setProperty("typing", False)
    p.setProperty("shown", False)
    p.setProperty("mouths", 6); p.setProperty("voice", SVG(str(cat_dir("explorador") / "hablando")))
    for _ in range(100):
        if teclado.speaking:
            break
        QTest.qWait(10)
    return teclado


def test_the_mouth_never_repeats_and_each_syllable_bounces(hablador):
    assert hablador.speaking and hablador.shown
    bocas, alturas = [], []
    for _ in range(60 * 40):
        hablador.pasar(CUADRO)
        alturas.append(hablador.stretch)
        if not bocas or hablador.mouth != bocas[-1]:
            bocas.append(hablador.mouth)
    veces = Counter(bocas)
    assert set(veces) == set(range(6)) and 0 < veces[5] < .3 * len(bocas)  # the emphasis, now and then
    assert 4 < len(bocas) / 40 < 12  # changes a second
    assert .05 < max(alturas) < .25 and -.12 < min(alturas) < -.01  # up, and back past its size


def test_the_paws_type_meanwhile_and_it_all_ends_still(hablador):
    p = hablador.patas
    hablador.pasar(500)
    assert hablador.leftUp == hablador.rightUp == 0  # resting on the bar
    p.setProperty("typing", True); hablador.pasar(400)
    hablador.tecla(0, True); hablador.pasar(50)
    assert hablador.leftUp < .1 and hablador.rightUp > .8 and hablador.speaking
    hablador.tecla(0, False); p.setProperty("typing", False); hablador.pasar(600)
    p.setProperty("voice", QUrl()); hablador.pasar(1500)
    assert not hablador.shown and hablador.stretch == 0 and hablador.uttered == 0


def test_every_body_stands_where_the_typing_one_does(hablador):
    cuerpo = hablador.patas.findChild(QObject, "keyboard-cat-body")
    bocas = [i for i in cuerpo.parentItem().childItems() if i.objectName() == "keyboard-cat-mouth"]
    suelo = lambda i: i.y() + (i.height() + i.property("paintedHeight")) / 2
    assert hablador.speaking and len(bocas) == 6 and all(suelo(b) == pytest.approx(suelo(cuerpo), abs=.1) for b in bocas)


def test_when_the_paws_are_whole_characters_they_are_the_ones_that_talk(teclado, tmp_path):  # noqa: F811
    carpeta = cat_dir("pulpitos")
    assert cargar_gato(carpeta).enteras and not cargar_gato(cat_dir("kira")).enteras
    coja = _crear(tmp_path / "coja", idle=1, teclear=2, hablando=5)  # says so, but its faces are missing
    for capa in CAPAS:
        _svg(coja / "patas" / f"{capa}.svg")
    (coja / "patas/ajustes.json").write_text('{"enteras": true}')
    assert not cargar_gato(coja).enteras

    p = teclado.patas
    p.setProperty("height", 52); p.setProperty("typing", False); p.setProperty("shown", False)
    p.setProperty("folder", SVG(str(carpeta / "patas"))); p.setProperty("whole", True)
    p.setProperty("mouths", 6); p.setProperty("voice", SVG(str(carpeta / "hablando")))
    figura = p.findChild(QObject, "keyboard-cat-body").parentItem().parentItem()
    assert teclado.holding and not figura.isVisible()  # the idle picture stays until they are ready
    for _ in range(200):
        if teclado.speaking:
            break
        QTest.qWait(10)
    assert teclado.uttered == 18 and not teclado.holding and figura.isVisible()
    for _ in range(300):
        teclado.pasar(CUADRO)
        for lado, pata in (("izquierda", "left"), ("derecha", "right")):
            vistas = [i.property("source").fileName() for i in p.findChild(QObject, f"keyboard-cat-paw-{pata}").childItems()
                      if i.isVisible() and i.property("source")]
            assert vistas == [f"{lado}-{teclado.mouth + 1}.svg"]
    p.setProperty("voice", QUrl()); teclado.pasar(1500)
    assert teclado.uttered == 0 and not teclado.shown


def test_the_message_moves_its_mouth_until_it_goes(monkeypatch):
    from shell.qt.host import toasts
    from shell.tests.test_qt_ia import _aviso

    monkeypatch.setattr(toasts.GLib, "timeout_add", lambda *_a: 1)
    monkeypatch.setattr(toasts.GLib, "source_remove", lambda *_a: None)
    gato = Mock()
    globo = QtAssistant(NS(qt_center=None, keyboard_cat=gato), Mock(resolve_display_timeout_ms=Mock(return_value=5000)))
    globo.present(_aviso(1, "Hora de tomar agua, que ya van dos horas"))
    gato.hablar.assert_called_once_with(_speech_ms("Hora de tomar agua, que ya van dos horas"))
    globo.clear()
    gato.hablar.assert_called_with(0)
    assert _speech_ms("") == 1500 and _speech_ms("a" * 999) == 8000
