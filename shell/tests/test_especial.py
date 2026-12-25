"""El oído directo a Hyprland: qué workspace especial se abre o se cierra."""
import pytest

from shell.qt.runtime import especial
from shell.servicios.teclado.gatos import available_cats, cats_root, cuadros, zarpa
from shell.tests.qt_support import gui_application


@pytest.fixture
def oido(monkeypatch):
    gui_application()
    ordenes = []
    monkeypatch.setattr(especial, "hyprctl", lambda *a: ordenes.append(a))
    oido = especial.Especial()
    oido.vistos, oido.ordenes = [], ordenes
    oido.changed.connect(lambda *a: oido.vistos.append(a))
    yield oido
    oido.close()


def test_abrir_cerrar_y_pasar_de_uno_a_otro(oido):
    oido.feed(b"workspace>>2\nactivespecial>>special:scratch,eDP-1\nactivesp")
    oido.feed(b"ecial>>,eDP-1\n")  # partido por la mitad
    oido.feed(b"activespecial>>special:scratch,HDMI-A-1\nactivespecial>>special:minimizados,HDMI-A-1\n")
    assert oido.vistos == [("scratch", "eDP-1", True), ("scratch", "eDP-1", False),
                           ("scratch", "HDMI-A-1", True), ("minimizados", "HDMI-A-1", True)]


def test_lo_que_no_cambia_nada_no_avisa(oido):
    oido.feed(b"activespecial>>,eDP-1\nactivewindow>>kitty,activespecial>>x\n")
    assert oido.vistos == []


def test_sin_conectar_no_toca_hyprland(oido):
    oido.claw(True)
    oido.feed(b"configreloaded>>\n")
    assert oido.ordenes == []


def test_cada_gato_tiene_su_zarpa(tmp_path):
    for gato in available_cats():
        assert cuadros(cats_root() / gato, "zarpazo"), gato
    assert zarpa(tmp_path).endswith("explorador/zarpazo/1.svg")  # uno nuevo, mientras no tenga la suya
