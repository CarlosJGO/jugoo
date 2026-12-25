"""El oído directo a Hyprland: qué workspace con animación propia se abre o se cierra."""
import json
import re

import pytest

from shell.identity import project_root
from shell.qt.runtime import espacios
from shell.servicios.teclado.gatos import available_cats, cats_root, cuadros, zarpa
from shell.tests.qt_support import gui_application


@pytest.fixture
def oido(monkeypatch):
    gui_application()
    ordenes = []
    monkeypatch.setattr(espacios.Espacios, "_send", lambda _self, orden: ordenes.append(orden))
    oido = espacios.Espacios()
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


def test_gaming_es_un_workspace_normal_de_su_monitor(oido):
    oido.feed(b"focusedmon>>eDP-1,1\nworkspace>>gaming\nworkspacev2>>gaming,gaming\nworkspace>>2\nworkspace>>3\n")
    # Mirar otro monitor no saca de gaming.
    oido.feed(b"workspace>>gaming\nfocusedmon>>HDMI-A-1,4\nworkspace>>5\nfocusedmon>>eDP-1,gaming\nworkspace>>1\n")
    assert oido.vistos == [("gaming", "eDP-1", True), ("gaming", "eDP-1", False)] * 2


def test_de_gaming_a_musica_solo_hace_lo_suyo_la_que_llega(oido):
    oido.feed(b"workspace>>gaming\nworkspace>>Musica\nworkspace>>1\n")
    assert oido.vistos == [("gaming", "", True), ("Musica", "", True), ("Musica", "", False)]


def test_hyprland_retrasa_los_mismos_que_se_dibujan():
    reglas = (project_root() / "packaging/hyprland/jugoo_windowrules.lua").read_text()
    propios = re.search(r"local own = \{(.*?)\}", reglas)[1]
    assert sorted(re.findall(r"(\w+) = true", propios)) == sorted(espacios.OWN)
    ventana = (project_root() / "shell/qt/qml/SpaceWindow.qml").read_text()
    actos = re.search(r"acts: \(\{(.*?)\}\)", ventana)[1]
    assert set(re.findall(r"(\w+):", actos)) == {*espacios.OWN, "scratch"}


def test_las_ventanas_minimizadas_dicen_de_donde_y_a_donde(oido):
    vistas = []
    oido.capsules.connect(lambda monitor, datos: vistas.append((monitor, json.loads(datos))))
    oido.feed(b"custom>>jugoo-capsules,eDP-1,0xa1 2:54:679:712 -;0xb2 - 1:2:3:4;roto;0xzz - -\ncustom>>otro,cosa\n")
    assert vistas == [("eDP-1", [{"address": "0xa1", "from": [2, 54, 679, 712], "to": None},
                                 {"address": "0xb2", "from": None, "to": [1, 2, 3, 4]}])]


def test_solo_pide_ensenar_direcciones_de_verdad(oido, monkeypatch):
    pedidos = []
    monkeypatch.setattr(oido, "_eval", pedidos.append)
    oido.show_window('0xa1") os.exit() ("')
    oido.show_window("0xa1")
    assert pedidos == ['if JUGOO_CAPSULE_OPEN then JUGOO_CAPSULE_OPEN("0xa1") end']


def test_lo_que_no_cambia_nada_no_avisa(oido):
    oido.feed(b"activespecial>>,eDP-1\nactivewindow>>kitty,activespecial>>x\n")
    assert oido.vistos == []


def test_sin_conectar_no_toca_hyprland(oido):
    oido.drawn(True)
    oido.change_now()
    oido.feed(b"configreloaded>>\n")
    assert oido.ordenes == []


def test_cada_gato_tiene_su_zarpa(tmp_path):
    for gato in available_cats():
        assert cuadros(cats_root() / gato, "zarpazo"), gato
    assert zarpa(tmp_path).endswith("explorador/zarpazo/1.svg")  # uno nuevo, mientras no tenga la suya
