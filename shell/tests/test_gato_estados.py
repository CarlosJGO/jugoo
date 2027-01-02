"""El gato de la barra: carpetas, máquina de estados, señales y controlador."""

from __future__ import annotations

from pathlib import Path
import re
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from gi.repository import GLib

from shell import config
from shell.eventbus import EventBus
from shell.servicios.teclado import gato as modulo_gato
from shell.servicios.teclado import gatos, senales
from shell.servicios.teclado.actividad import BTN_LEFT, KEY_PRESS, KEY_RELEASE, KEY_RESET, KEYBOARD_ACTIVITY
from shell.servicios.teclado.animacion import DESPEDIDA_HASTA, TECLEO_SIGUE, TRANSICION, Animador
from shell.servicios.teclado.gato import GatoTeclado
from shell.servicios.teclado.gatos import (
    BAILAR, CAMINAR, CARICIA, DESPEDIR, ESTADOS, IDLE, PENSAR, SALUDAR, TECLEAR,
    available_cats, cargar_gato, cat_choices, cat_dir, cat_label, cats_root, idle_uri, truco,
)
from shell.servicios.teclado.senales import AvisoDesbloqueo, AvisoSesion, CargaPagina
from shell.servicios.teclado.vigia_ia import VigiaIA, carpetas_de_conversaciones, es_motor_local


def _svg(ruta: Path, ancho: int = 100, alto: int = 100) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}"/>')


def _crear(carpeta: Path, **cuantos: int) -> Path:
    for estado, cantidad in cuantos.items():
        for numero in range(1, cantidad + 1):
            _svg(carpeta / estado / f"{numero}.svg")
    return carpeta


@pytest.fixture
def completo(tmp_path):
    return cargar_gato(_crear(tmp_path / "completo", idle=2, teclear=4, saludar=2, despedir=3,
                              pensar=2, caricia=2, caminar=7, bailar=4))


@pytest.fixture
def simple(tmp_path):
    """Like the first cats: one resting picture and two paws."""
    return cargar_gato(_crear(tmp_path / "simple", idle=1, teclear=2))


def _ver(animador, ahora):
    cuadro, espera = animador.actualizar(ahora)
    return f"{cuadro.parent.name}/{cuadro.stem}", espera


# —— carpetas ——

def test_every_shipped_cat_has_idle_and_typing():
    assert {"blanco", "morado", "mutante", "blackhole_svg"} <= set(available_cats())
    for nombre in available_cats():
        gato = cargar_gato(cat_dir(nombre))
        assert {IDLE, TECLEAR} <= set(gato.estados), nombre
        assert gato.estados[IDLE] and gato.estados[TECLEAR], nombre
    assert cargar_gato(cat_dir("morado")).suelo == pytest.approx(207 / 299)
    assert cargar_gato(cat_dir("blanco")).suelo == pytest.approx(203 / 299)
    assert cargar_gato(cat_dir("morado")).alto == pytest.approx(262 / 360)  # sus estados llevan aire por arriba


def test_frames_go_in_numeric_order_and_other_files_do_not_count(tmp_path):
    for nombre in ("10.svg", "2.png", "1.svg", "notas.txt", "3.txt", "portada.svg"):
        _svg(tmp_path / "pensar" / nombre)
    (tmp_path / "bailar").mkdir()
    assert [p.name for p in gatos.cuadros(tmp_path, PENSAR)] == ["1.svg", "2.png", "10.svg"]
    assert not cargar_gato(tmp_path).tiene(BAILAR)  # empty folder
    assert not cargar_gato(tmp_path).tiene(SALUDAR)  # no folder


def _por_piezas(carpeta: Path, estado: str, ms: int) -> None:
    (carpeta / "fluido" / estado).mkdir(parents=True)
    (carpeta / "fluido" / estado / "escena.json").write_text('{"ms": %d, "suave": 0, "piezas": [{}]}' % ms)


def test_a_state_in_pieces_plays_whole_and_keeps_its_rests(tmp_path):
    carpeta = _crear(tmp_path / "piezas", idle=3, teclear=2, pensar=2, caminar=7, saludar=2)
    for estado, ms in ((IDLE, 3000), (PENSAR, 2000), (CAMINAR, 500)):
        _por_piezas(carpeta, estado, ms)
    a = Animador(cargar_gato(carpeta))
    # Resting: four quiet seconds, one lap, and quiet again.
    assert _ver(a, 0) == ("idle/1", 4000) and a.fluido is None
    assert _ver(a, 4000) == ("idle/1", 3000) and a.fluido == (carpeta / "fluido/idle", 3000)
    assert _ver(a, 7000) == ("idle/1", 4000) and a.fluido is None
    # Out of sight nothing moves, and without animations the frames come back.
    a.quieto = True
    assert _ver(a, 11000) == ("idle/1", None) and a.fluido is None
    a.quieto, a.por_piezas = False, False
    assert _ver(a, 11500)[0] == "idle/2" and a.fluido is None
    a.por_piezas = a.pensando = True
    assert _ver(a, 20000) == ("pensar/1", None) and a.fluido == (carpeta / "fluido/pensar", 2000)
    a.pensando = False
    # A walk: it changes shape in frames, walks in pieces whole laps, and back.
    total = a.viajar(100, 30000)
    vistos, ahora = [], 30000
    while a.viaje:
        cuadro, espera = _ver(a, ahora)
        if a.viaje:
            vistos.append((cuadro, a.fluido and a.fluido[1]))
        ahora += espera
    assert [v for v in vistos if v[1] is None] == [(f"caminar/{n}", None) for n in (1, 2, 3, 3, 2, 1)]
    assert vistos[3] == ("caminar/4", 480) and len(vistos) == 7 and total == 720 + 480 * 3


def test_the_rest_lasts_something_else_each_time(completo):
    a = Animador(completo)
    assert a.descansar(2000, 9000) and not a.descansar(2000, 9000)
    ahora, descansos = 0, []
    while len(descansos) < 20:
        cuadro, espera = _ver(a, ahora)
        if cuadro == "idle/1" and espera > 500:
            descansos.append(espera)
        ahora += espera
    assert all(2000 <= d <= 9000 for d in descansos) and len(set(descansos)) > 10
    # Changed from Settings: the rest under way starts over with the new range.
    a.descansar(1000, 500)
    assert _ver(a, ahora) == ("idle/1", 1000) and _ver(a, ahora + 1000)[0] == "idle/1"
    assert _ver(a, ahora + 1500)[0] == "idle/2"


def test_the_range_of_the_rest_comes_from_settings(control, monkeypatch):
    monkeypatch.setattr(config, "KEYBOARD_CAT_IDLE_SECONDS", 60)
    monkeypatch.setattr(config, "KEYBOARD_CAT_IDLE_SECONDS_MAX", 20)  # upside down by hand
    control.gato.activar(True)
    assert control.gato.animador._descanso == (60_000, 60_000)


def test_a_dance_in_pieces_is_left_to_the_bar(tmp_path):
    carpeta = _crear(tmp_path / "baile", idle=1, teclear=2, bailar=8)
    _por_piezas(carpeta, BAILAR, 2720)
    a = Animador(cargar_gato(carpeta))
    a.musica, a.pulso = True, (0, 500)
    assert _ver(a, 100) == ("bailar/1", None) and a.fluido == (carpeta / "fluido/bailar", 2720)
    a.por_piezas = False
    assert _ver(a, 300) == ("bailar/2", 200) and a.fluido is None


def test_a_caress_in_pieces_is_told_whole(tmp_path):
    carpeta = _crear(tmp_path / "mimo", idle=1, teclear=2, caricia=6, saludar=2)
    _por_piezas(carpeta, CARICIA, 2600)
    a = Animador(cargar_gato(carpeta))
    assert a.disparar(CARICIA, 1000) and a.duracion(CARICIA) == 2600
    assert _ver(a, 1000) == ("caricia/1", 2600) and a.fluido == (carpeta / "fluido/caricia", 2600)
    # Petted again halfway: it goes on, without jumping back to the start.
    assert a.disparar(CARICIA, 2000) and _ver(a, 2000) == ("caricia/1", 1600)
    assert _ver(a, 3600)[0] == "idle/1" and a.fluido is None
    assert a.disparar(CARICIA, 3700) and _ver(a, 3700) == ("caricia/1", 2600)
    assert a.disparar(SALUDAR, 3800) and _ver(a, 3800)[0] == "saludar/1" and a.fluido is None
    # Without animations, its frames.
    a.cancelar()
    a.por_piezas = False
    assert a.disparar(CARICIA, 9000) and _ver(a, 9300) == ("caricia/2", 300) and a.duracion(CARICIA) == 1800


def test_broken_pieces_leave_the_frames(tmp_path):
    carpeta = _crear(tmp_path / "roto", idle=2)
    _por_piezas(carpeta, IDLE, 0)
    _por_piezas(carpeta, PENSAR, 1000)  # without the frames of that state
    assert cargar_gato(carpeta).fluidos == {}


def test_only_the_scenes_of_the_cats_can_be_read(tmp_path):
    _por_piezas(tmp_path, IDLE, 1000)
    assert gatos.escena((tmp_path / "fluido/idle").as_uri()) == "" == gatos.escena("")
    propia = cargar_gato(cat_dir("morado")).fluidos[PENSAR][0]
    assert '"piezas"' in gatos.escena(propia.as_uri())


def test_a_folder_without_idle_is_not_a_cat(tmp_path, monkeypatch):
    monkeypatch.setattr(gatos, "cats_root", lambda: tmp_path)
    _crear(tmp_path / "sin", teclear=2)
    _crear(tmp_path / "con_svg", idle=1)
    assert available_cats() == ("con_svg",)
    assert cat_choices() == (("con_svg", "Con"),)


def test_unknown_or_escaping_cat_falls_back_to_a_real_folder():
    for nombre in ("no-existe", "../../identity", "", None):
        assert cat_dir(nombre) == cats_root() / available_cats()[0]
    assert idle_uri("../blanco") == ""
    assert idle_uri("morado").endswith("/morado/idle/1.svg")


def test_label_comes_from_the_folder_without_the_zip_suffix():
    assert [cat_label(n) for n in ("morado", "demonio_negro_svg", "serafin-svg", "svg")] == [
        "Morado", "Demonio negro", "Serafin", "Svg"]
    assert cat_label("CC") == "CC"  # las siglas no se quedan en «Cc»


def test_capitals_do_not_jump_the_queue(tmp_path, monkeypatch):
    monkeypatch.setattr(gatos, "cats_root", lambda: tmp_path)
    for nombre in ("morado", "CC", "alien"):
        _crear(tmp_path / nombre, idle=1)
    assert available_cats() == ("alien", "CC", "morado")


# —— máquina de estados ——

def test_idle_rests_and_then_plays(completo):
    a = Animador(completo)
    assert _ver(a, 0) == ("idle/1", 4000)
    assert _ver(a, 4000) == ("idle/1", 500)
    assert _ver(a, 4600) == ("idle/2", 400)
    assert _ver(a, 5000)[0] == "idle/1"
    a.quieto = True
    assert _ver(a, 4600) == ("idle/1", None)


def test_one_idle_frame_needs_no_timer(simple):
    assert Animador(simple).actualizar(0)[1] is None


def test_two_paws_go_down_on_press_and_up_on_release(simple):
    a = Animador(simple)
    a.tecla(0)
    assert _ver(a, 0) == ("teclear/1", None)  # held: no timer
    a.soltar(20)
    assert _ver(a, 20) == ("teclear/1", 40)  # a short tap still shows 60 ms
    assert _ver(a, 60)[0] == "idle/1"
    a.tecla(100)
    assert _ver(a, 100)[0] == "teclear/2"
    a.soltar(500)
    assert _ver(a, 500)[0] == "idle/1"


def test_a_typing_animation_stays_between_keys(completo):
    a = Animador(completo)
    a.tecla(0); a.soltar(50)
    assert _ver(a, 60) == ("teclear/1", TECLEO_SIGUE - 10)
    a.tecla(200); a.soltar(250)
    assert _ver(a, 260)[0] == "teclear/2"
    assert _ver(a, 250 + TECLEO_SIGUE)[0] == "idle/1"


def test_priorities(completo):
    a = Animador(completo)
    def estado(ahora):
        a.actualizar(ahora)
        return a.estado
    assert a.disparar(CAMINAR, 0) and estado(0) == CAMINAR
    a.musica = True
    assert estado(10) == BAILAR
    a.pensando = True
    assert estado(20) == PENSAR
    a.tecla(30)
    assert estado(30) == TECLEAR
    assert a.disparar(CARICIA, 40) and estado(40) == CARICIA
    assert a.disparar(SALUDAR, 50) and estado(50) == SALUDAR
    assert not a.disparar(CARICIA, 60)
    assert a.disparar(DESPEDIR, 70) and estado(70) == DESPEDIR
    assert not a.disparar(SALUDAR, 80)
    a.cancelar()
    assert estado(90) == TECLEAR


def test_one_shot_states_repeat_whole_rounds_until_their_minimum(completo):
    a = Animador(completo)
    assert a.duracion(SALUDAR) == 4 * 2 * 280  # two frames, 2.2 s at least
    a.disparar(SALUDAR, 0)
    assert _ver(a, 280)[0] == "saludar/2" and _ver(a, 560)[0] == "saludar/1"
    assert _ver(a, a.duracion(SALUDAR))[0].startswith("idle/")


def test_a_greeting_made_of_pieces_also_leaves_the_door(tmp_path):
    carpeta = _crear(tmp_path / "puerta", idle=1, saludar=8)
    _por_piezas(carpeta, SALUDAR, 2240)
    a = Animador(cargar_gato(carpeta))
    assert a.preparar(SALUDAR, 0) and _ver(a, 5000)[0] == "saludar/1" and a.fluido is None
    assert a.disparar(SALUDAR, 5000) and _ver(a, 5000)[0] == "saludar/1" and a.fluido
    assert a.disparar(SALUDAR, 6000)  # already greeting: it does not start again
    assert _ver(a, 7230)[0] == "saludar/1" and _ver(a, 7240)[0] == "idle/1" and a.fluido is None


def test_it_waits_at_the_door_on_the_first_frame_of_its_greeting(completo, simple):
    a = Animador(completo)
    assert a.preparar(SALUDAR, 0)
    a.tecla(10)  # out of sight: not even a key takes it out of there
    assert _ver(a, 10) == ("saludar/1", None) and _ver(a, 60_000) == ("saludar/1", None)
    assert a.disparar(SALUDAR, 60_000)
    assert _ver(a, 60_000) == ("saludar/1", 280) and _ver(a, 60_280)[0] == "saludar/2"
    # A cat that cannot greet does not wait, nor one that takes its place.
    assert not Animador(simple).preparar(SALUDAR, 0)
    a.cancelar()
    a.olvidar_teclas()
    a.preparar(SALUDAR, 70_000)
    a.cambiar_gato(simple)
    assert _ver(a, 70_000)[0] == "idle/1"


def test_only_the_cats_whose_greeting_is_not_an_entrance_fall_with_the_bar(tmp_path):
    caen = {n for n in available_cats() if cargar_gato(cat_dir(n)).cae}
    assert {"alien_svg", "blanco", "ciborg_svg", "diego", "kira", "luchador_svg", "pollito"} <= caen
    assert not {"cthulhu", "isaac", "morado", "serafin"} & caen
    assert cargar_gato(_crear(tmp_path / "corto", idle=1, saludar=4)).cae
    largo = _crear(tmp_path / "largo", idle=1, saludar=8)
    assert not cargar_gato(largo).cae
    (largo / "saludar" / "ajustes.json").write_text('{"cae": true}')
    assert cargar_gato(largo).cae


def test_goodbye_stays_on_its_last_frame_and_gives_up_in_the_end(completo):
    a = Animador(completo)
    a.disparar(DESPEDIR, 0)
    fin = a.duracion(DESPEDIR)
    assert 1200 <= fin < 4000
    assert _ver(a, fin + 100)[0] == "despedir/3"
    assert _ver(a, DESPEDIDA_HASTA)[0] == "idle/1"


def test_dance_frames_follow_the_beat(completo):
    a = Animador(completo)
    a.musica = True
    assert _ver(a, 0) == ("bailar/1", 340)
    a.pulso = (1000.0, 600.0)
    assert _ver(a, 1000) == ("bailar/1", 300)
    assert _ver(a, 1310) == ("bailar/2", 290)
    assert _ver(a, 2200)[0] == "bailar/1"


def test_idle_starts_from_its_first_frame_whatever_the_clock_says(completo):
    for ahora in range(0, 12_000, 500):
        assert _ver(Animador(completo), ahora)[0] == "idle/1"


def test_a_cat_without_states_ignores_them(simple):
    a = Animador(simple)
    a.musica = a.pensando = True
    assert not any(a.disparar(e, 0) for e in (SALUDAR, DESPEDIR, CARICIA, CAMINAR))
    assert _ver(a, 0) == ("idle/1", None)
    assert a.duracion(DESPEDIR) == 0


# —— otra forma ——

@pytest.fixture
def doble(tmp_path):
    """One that turns into another self: idle is 4 pictures (2 s), and back, 3 (480 ms)."""
    a = Animador(cargar_gato(_crear(tmp_path / "doble", idle=4, teclear=2, saludar=2, despedir=3, caricia=2, caminar=7,
                                    otra=3, otra_caricia=5, volver=3)))
    a.descansar(1000, 1000)
    assert _ver(a, 0) == ("idle/1", 1000)
    return a


def test_its_idle_ends_in_its_other_self_and_stays_there(doble):
    assert _ver(doble, 1500)[0] == "idle/2"
    assert _ver(doble, 3000)[0] == "otra/1" and doble.otra
    # Straight away the first time; then it rests between laps, as in any idle.
    assert [_ver(doble, 3000 + 400 * n) for n in range(1, 4)] == [("otra/2", 400), ("otra/3", 400), ("otra/1", 1000)]
    assert _ver(doble, 5600)[0] == "otra/2"
    assert _ver(doble, 900_000)[0].startswith("otra/")


PALMA = '{"eje": [1, 2], "va": [3, 4, 5], "chispa": [6, 7]}'


def _con_manos(carpeta, palmas=f"[{PALMA}, {PALMA}]"):
    for capa in (*gatos.CAPAS, "chispa"):
        _svg(carpeta / "otra_patas" / f"{capa}.svg")
    (carpeta / "otra_patas/ajustes.json").write_text('{"palmas": %s}' % palmas)
    return cargar_gato(carpeta)


def test_with_hands_of_its_own_it_types_without_coming_back(doble):
    doble.cambiar_gato(_con_manos(doble.gato.carpeta))
    _ver(doble, 0)
    doble.tecla(2500)  # half changed: it finishes first
    assert _ver(doble, 2500)[0] == "idle/4"
    assert _ver(doble, 3000)[0] == "otra/1" and doble.estado == TECLEAR and doble.otra
    doble.soltar(3100)
    assert _ver(doble, 3100) == ("otra/1", 1000) and doble.estado == "otra"


@pytest.mark.parametrize("palmas", ["[]", f"[{PALMA}]", '[{"eje": [1]}, {}]', "3"])
def test_broken_hands_are_no_hands(tmp_path, palmas):
    gato = _con_manos(_crear(tmp_path / "roto", idle=2, teclear=2, otra=2), palmas)
    assert gato.otra_patas is None and gato.palmas == ()


def test_petting_its_other_self_keeps_it(doble):
    _ver(doble, 3000)
    assert doble.disparar(CARICIA, 3100)
    assert _ver(doble, 3100)[0] == "otra_caricia/1"
    assert _ver(doble, 3100 + 1499)[0] == "otra_caricia/5"
    assert _ver(doble, 3100 + 1500)[0].startswith("otra/")


def test_anything_else_brings_the_first_self_back_before(doble):
    _ver(doble, 3000)
    doble.tecla(4000)
    assert _ver(doble, 4000) == ("volver/1", 160)
    assert _ver(doble, 4479)[0] == "volver/3"
    assert _ver(doble, 4480)[0] == "teclear/1" and not doble.otra


def test_what_was_asked_is_seen_whole_after_coming_back(doble):
    _ver(doble, 3000)
    assert doble.disparar(SALUDAR, 4000)
    assert _ver(doble, 4000)[0] == "volver/1"
    assert _ver(doble, 4480)[0] == "saludar/1"
    assert _ver(doble, 4480 + doble.duracion(SALUDAR) - 1)[0] == "saludar/2"
    assert _ver(doble, 4480 + doble.duracion(SALUDAR))[0] == "idle/1"


def test_the_walk_waits_until_it_is_itself_again(doble):
    _ver(doble, 3000)
    total = doble.viajar(500, 4000)
    assert total and _ver(doble, 4000)[0] == "volver/1" and doble.viaje == 0
    assert _ver(doble, 4480)[0] == "caminar/1" and doble.viaje == total
    _ver(doble, 4480 + total)
    assert doble.viaje == 0


def test_half_changed_is_already_its_other_self(doble):
    doble.tecla(1900)
    assert _ver(doble, 1900)[0] == "teclear/1"
    doble.soltar(1950)
    _ver(doble, 2000); _ver(doble, 2100)
    doble.tecla(2100 + 1000 + 1200)
    assert _ver(doble, 2100 + 1000 + 1200)[0] == "volver/1"


def test_unseen_it_starts_again(doble):
    _ver(doble, 3000)
    doble.quieto = True
    assert _ver(doble, 3500) == ("idle/1", None) and not doble.otra
    doble.quieto = False
    assert _ver(doble, 9000) == ("idle/1", 1000)


# —— dos que se turnan ——

@pytest.fixture
def turnos(tmp_path):
    """Two in one body: to the other, 4 pictures (800 ms); back, 3 (480 ms). The other one dances and says goodbye."""
    carpeta = _crear(tmp_path / "turnos", idle=2, teclear=2, saludar=2, despedir=3, pensar=2, caricia=2, caminar=7, bailar=4,
                     hablando=5, otra=2, otra_caricia=2, volver=3, cambio=4, otra_hablando=5)
    for capa in gatos.CAPAS:
        _svg(carpeta / "otra_patas" / f"{capa}.svg")
    (carpeta / "cambio/ajustes.json").write_text('{"suyos": ["bailar", "despedir", "teclear"]}')
    a = Animador(cargar_gato(carpeta))
    assert _ver(a, 0)[0] == "idle/1"
    a._turno = (10**9, 10**9)  # not on its own until a test says so
    return a


def test_who_comes_stays(turnos):
    assert turnos.gato.suyos == {BAILAR, DESPEDIR}  # typing belongs to both
    turnos.musica = True
    assert _ver(turnos, 1000)[0] == "cambio/1" and not turnos.otra
    assert _ver(turnos, 1799)[0] == "cambio/4"
    assert _ver(turnos, 1800)[0].startswith("bailar/") and turnos.otra
    turnos.musica = False
    assert _ver(turnos, 5000)[0].startswith("otra/")
    turnos._turno = (10**9, 10**9)
    assert _ver(turnos, 900_000)[0].startswith("otra/") and turnos.otra


def test_typing_talking_and_petting_are_answered_at_once_by_whoever_is_there(turnos):
    turnos.preparar(DESPEDIR, 0)  # as when it comes in already saying goodbye: nobody sees it change
    assert turnos.otra
    turnos.cancelar()
    turnos._turno = (10**9, 10**9)
    turnos.tecla(200)
    assert _ver(turnos, 200)[0] == "otra/1" and turnos.estado == TECLEAR
    turnos.soltar(300)
    assert turnos.disparar(CARICIA, 5000) and _ver(turnos, 5000)[0] == "otra_caricia/1"
    assert _ver(turnos, 9000)[0].startswith("otra/") and turnos.otra


def test_what_belongs_to_the_first_brings_it_back_and_is_seen_whole(turnos):
    turnos.otra = True
    assert turnos.disparar(SALUDAR, 1000)
    assert _ver(turnos, 1000)[0] == "volver/1"
    assert _ver(turnos, 1480)[0] == "saludar/1" and not turnos.otra
    assert _ver(turnos, 1480 + turnos.duracion(SALUDAR))[0].startswith("idle/") and not turnos.otra


@pytest.mark.parametrize("turno", [(4000, 10**9), (10**9, 3)])
def test_it_changes_on_its_own_after_a_while_or_after_enough_keys(turnos, turno):
    turnos._turno = turno
    for n in range(3):
        turnos.tecla(1000 + n)
        turnos.soltar(1010 + n)
        assert _ver(turnos, 1010 + n)[0].startswith("teclear/")  # never in the middle of a word
    assert _ver(turnos, 4000)[0] == "cambio/1"
    assert _ver(turnos, 4800)[0].startswith("otra/") and turnos.otra
    assert turnos._turno[0] > 4800 and turnos._turno[1] > 3  # drawn again


def test_a_page_loading_is_not_worth_a_change(turnos):
    turnos.otra = True
    turnos.pensando = True
    cuadro, espera = _ver(turnos, 1000)
    assert cuadro.startswith("otra/") and 0 < espera <= 2000
    turnos.pensando = False
    assert _ver(turnos, 2000)[0].startswith("otra/")
    turnos.pensando = True
    _ver(turnos, 3000)
    assert _ver(turnos, 5000)[0] == "volver/1"


def test_nobody_sees_it_change_when_still(turnos):
    turnos.otra = turnos.quieto = True
    assert _ver(turnos, 1000) == ("otra/1", None)
    turnos.disparar(SALUDAR, 2000)
    assert _ver(turnos, 2000)[0] == "saludar/1"


@pytest.mark.parametrize("falta", ["otra", "volver"])
def test_without_the_way_back_there_are_no_turns(tmp_path, falta):
    gato = cargar_gato(_crear(tmp_path / "cojo", **{e: 2 for e in ("idle", "teclear", "otra", "volver", "cambio") if e != falta}))
    assert not gato.tiene(gatos.CAMBIO) and not gato.suyos


def test_saying_goodbye_counts_the_change(control, tmp_path):
    _crear(tmp_path / "turnos", idle=2, teclear=2, despedir=3, otra=2, volver=3, cambio=4)
    (tmp_path / "turnos/cambio/ajustes.json").write_text('{"suyos": ["despedir"]}')
    control.gato.set_style("turnos")
    a = control.gato.animador
    a.otra = False
    assert control.gato.despedir() >= a.duracion(gatos.CAMBIO) + a.duracion(DESPEDIR)


def test_asked_to_change_it_does_so_at_once_and_back(turnos):
    turnos.tecla(900)  # the click on the menu is heard as a key too
    assert turnos.transformar(1000) and _ver(turnos, 1000)[0] == "cambio/1"
    assert not turnos.transformar(1200)  # it is already at it
    turnos.soltar(1300)
    assert _ver(turnos, 1800)[0].startswith("otra/") and turnos.otra
    assert turnos.transformar(3000) and _ver(turnos, 3000)[0] == "volver/1"
    assert _ver(turnos, 3480)[0].startswith("idle/") and not turnos.otra


def test_what_was_asked_outlasts_the_music(turnos):
    turnos.musica = True  # it is the other one who dances
    _ver(turnos, 1000)
    assert _ver(turnos, 1800)[0].startswith("bailar/")
    assert turnos.transformar(3000)
    _ver(turnos, 3000)
    assert _ver(turnos, 3480)[0].startswith("idle/") and _ver(turnos, 60_000)[0].startswith("idle/")
    turnos.musica = False
    _ver(turnos, 61_000)
    turnos.musica = True
    assert _ver(turnos, 62_000)[0] == "cambio/1"


def test_one_that_changes_while_resting_can_be_asked_too(doble):
    doble.descansar(900_000, 900_000)
    _ver(doble, 0)
    assert doble.transformar(5000)
    assert _ver(doble, 5000) == ("idle/1", 500)
    doble.tecla(5100)  # nothing stops it halfway
    doble.soltar(5110)
    assert _ver(doble, 5500)[0] == "idle/2" and not doble.transformar(5600)
    assert _ver(doble, 7000)[0].startswith("otra/") and doble.otra
    assert doble.transformar(8000) and _ver(doble, 8000)[0] == "volver/1"
    assert _ver(doble, 8480)[0] == "idle/1" and not doble.otra


def test_it_does_not_change_on_its_way_out_nor_with_one_soul(turnos, completo):
    assert turnos.disparar(DESPEDIR, 0) and not turnos.transformar(10)
    assert not Animador(completo).transformar(0)


def test_only_who_changes_on_its_own_offers_it():
    assert {n for n in available_cats() if cargar_gato(cat_dir(n)).dos_almas} == {"julius", "santa_y_krampus", "satanas"}


@pytest.fixture
def mimado(tmp_path):
    """One that changes when it is petted: 6 pictures (1.8 s), and back, 3 (480 ms)."""
    carpeta = _crear(tmp_path / "mimado", idle=2, teclear=2, caricia=6, otra=2, volver=3)
    (carpeta / "caricia/ajustes.json").write_text('{"cambia": "caricia"}')
    for capa in gatos.CAPAS:  # without settings: it types with paws, as in its first self
        _svg(carpeta / "otra_patas" / f"{capa}.svg")
    a = Animador(cargar_gato(carpeta))
    a.descansar(1000, 1000)
    _ver(a, 0)
    return a


def test_a_caress_may_be_what_changes_it(mimado):
    assert _ver(mimado, 1500)[0] == "idle/2" and _ver(mimado, 2100)[0] == "idle/1" and not mimado.otra
    mimado.disparar(CARICIA, 2200)
    assert _ver(mimado, 2200)[0] == "caricia/1"
    assert _ver(mimado, 3999)[0] == "caricia/6" and mimado.otra
    assert _ver(mimado, 4000) == ("otra/1", 400)
    mimado.tecla(5000)
    assert mimado.gato.otra_patas and mimado.gato.palmas == ()
    assert _ver(mimado, 5000)[0] == "otra/1" and mimado.estado == TECLEAR
    mimado.soltar(5100)
    # Another caress only brings it back: it does not change again.
    mimado.disparar(CARICIA, 6000)
    assert _ver(mimado, 6000)[0] == "volver/1"
    assert _ver(mimado, 6480)[0] == "idle/1" and not mimado.otra


def test_a_change_cut_before_half_leaves_no_trace(mimado):
    mimado.disparar(CARICIA, 100)
    _ver(mimado, 100)
    mimado.cancelar()
    assert _ver(mimado, 800)[0] == "idle/1" and not mimado.otra


def test_a_cat_may_vanish_slowly_and_cross_the_bar_quickly(tmp_path):
    carpeta = _crear(tmp_path / "rayo", idle=1, caminar=7)
    (carpeta / "caminar/ajustes.json").write_text('{"transicion": 5, "prisa": 5}')
    a = Animador(cargar_gato(carpeta))
    assert a.viajar(960, 0) == 2 * 600 + 2400 and a.pose == 600  # 12 s for the others
    assert [_ver(a, t)[0][-1] for t in range(0, 960, 120)] == list("12345676")
    (carpeta / "caminar/ajustes.json").write_text('{"transicion": "x", "prisa": null}')
    assert (cargar_gato(carpeta).transicion, cargar_gato(carpeta).prisa) == (TRANSICION, 1)


@pytest.mark.parametrize("texto, color", [('{"rayo": "#4FC3FF"}', "#4FC3FF"), ('{"rayo": "x"}', ""), ("[]", ""), ("", "")])
def test_only_a_color_is_a_beam(tmp_path, texto, color):
    (tmp_path / "zarpazo").mkdir()
    (tmp_path / "zarpazo/ajustes.json").write_text(texto)
    assert gatos.rayo(tmp_path) == color


def test_a_cat_may_take_longer_to_start_its_idle(tmp_path):
    carpeta = _crear(tmp_path / "tarda", idle=2)
    assert cargar_gato(carpeta).espera == 1
    (carpeta / "idle/ajustes.json").write_text('{"espera": 2}')
    assert cargar_gato(carpeta).espera == 2


# —— controlador ——

@pytest.fixture
def control(tmp_path, monkeypatch):
    """Two cats, one with every state, and no real D-Bus or browser."""
    monkeypatch.setattr(gatos, "cats_root", lambda: tmp_path)
    monkeypatch.setattr(config, "KEYBOARD_CAT_STYLE", "completo")
    monkeypatch.setattr(config, "KEYBOARD_CAT_WALK_ENABLED", False)
    monkeypatch.setattr(AvisoSesion, "activar", Mock())
    monkeypatch.setattr(VigiaIA, "activar", Mock())
    _crear(tmp_path / "completo", **{estado: 3 for estado in ESTADOS})
    _crear(tmp_path / "simple", idle=1, teclear=2)
    bus = EventBus()
    cuadros = []
    bus.subscribe("keyboard_cat_frame", lambda *_: cuadros.append(1))
    control = GatoTeclado(bus)
    control.activar(True)
    yield NS(gato=control, bus=bus, cuadros=cuadros,
             tecla=lambda tipo, codigo=30: bus.emit(KEYBOARD_ACTIVITY, {"kind": tipo, "code": codigo}))
    control.cerrar()


def test_controller_switches_states_and_reports_each_frame(control):
    gato = control.gato
    assert gato.cuadro.parts[-2:] == ("idle", "1.svg")
    control.cuadros.clear()
    gato.musica(True); gato.musica(True)
    assert gato.cuadro.parent.name == BAILAR and len(control.cuadros) == 1
    gato.caricia()
    assert gato.cuadro.parent.name == CARICIA
    assert gato.despedir() == gato.animador.duracion(DESPEDIR) > 0
    gato._volver_de_suspender()
    assert gato.cuadro.parent.name == SALUDAR


def test_nobody_waits_for_a_goodbye_that_cannot_be_seen(control):
    control.gato.quieto(True)
    assert control.gato.despedir() == 0
    control.gato.quieto(False)
    control.gato.set_style("simple")
    assert control.gato.despedir() == 0


def test_keys_and_clicks_alternate_paws_and_a_reset_forgets_them(control):
    control.gato.set_style("simple")
    vistos = []
    for codigo in (30, 31, BTN_LEFT):  # rollover: pressed before releasing
        control.tecla(KEY_PRESS, codigo)
        control.tecla(KEY_PRESS, codigo)  # repeated without release: ignored
        vistos.append(control.gato.cuadro.stem)
    assert vistos == ["1", "2", "1"]
    control.tecla(KEY_RELEASE, 30)
    assert control.gato.tecleando
    control.tecla(KEY_RESET, -1)
    assert not control.gato.tecleando


def test_keys_and_clicks_keep_its_other_self_and_the_rest_does_not(control, tmp_path):
    _con_manos(_crear(tmp_path / "doble", idle=2, teclear=2, saludar=2, otra=2, volver=2))
    gato = control.gato
    gato.set_style("doble")
    assert gato.patas is None and gato.palmas == ()
    gato.animador.otra, gato.animador.estado = True, "otra"
    for codigo in (BTN_LEFT, 30):
        control.tecla(KEY_PRESS, codigo)
        assert gato.tecleando and gato.cuadro.parent.name == "otra"
        assert gato.patas.name == "otra_patas" and len(gato.palmas) == 2
        control.tecla(KEY_RELEASE, codigo)
    gato.saludar()
    assert gato.cuadro.parent.name == "volver" and gato.patas is None


def test_a_cat_only_listens_to_what_it_can_do(control):
    gato = control.gato
    assert gato._desbloqueo._activo and gato._pagina._activo and gato._paseo_id
    AvisoSesion.activar.assert_called_with(retener=True)
    gato.set_style("simple")
    assert not (gato._desbloqueo._activo or gato._pagina._activo or gato._paseo_id or gato._cuadro_id)
    gato.set_style("completo")
    paseo = gato._paseo_id
    gato.activar(False)
    assert not (gato._desbloqueo._activo or gato._pagina._activo or gato._paseo_id)
    assert GLib.MainContext.default().find_source_by_id(paseo) is None


def test_walks_only_when_nothing_else_happens(control):
    gato = control.gato
    gato.musica(True)
    gato._parar("_paseo_id"); gato._pasear()
    assert gato.animador.estado == BAILAR and gato._paseo_id
    gato.musica(False)
    gato._parar("_paseo_id"); gato._pasear()
    assert gato.animador.estado == CAMINAR


def test_a_walk_along_the_bar_lasts_whole_rounds_and_nothing_else_happens(completo):
    a = Animador(completo)
    a.musica = a.pensando = True
    # 2.5 s at 80 px/s: six rounds of four frames, and three to change shape at each end.
    ms = a.viajar(200, 0)
    assert ms == a.viaje == 360 + 2880 + 360 and a.pose == 360
    a.tecla(10)
    assert not a.disparar(CARICIA, 20) and not a.disparar(SALUDAR, 20) and not a.viajar(50, 20)
    ida, bucle = [1, 2, 3], [4, 5, 6, 7]
    assert [_ver(a, t)[0] for t in range(0, ms, 120)] == [f"caminar/{n}" for n in ida + bucle * 6 + ida[::-1]]
    assert _ver(a, ms - 1) == ("caminar/1", 1)
    assert a.actualizar(ms)[0].parent.name == "teclear" and not a.viaje
    a.viajar(200, 5000)
    assert a.disparar(DESPEDIR, 5100) and not a.viaje


def test_walking_on_the_spot_changes_shape_and_back_too(completo):
    a = Animador(completo)
    a.disparar(CAMINAR, 0)
    vistos = [_ver(a, t)[0][-1] for t in range(0, a.duracion(CAMINAR), 160)]
    assert vistos == list("123" + "4567" * 4 + "321")
    assert _ver(a, a.duracion(CAMINAR))[0] == "idle/1"


def test_a_cat_with_few_walking_frames_has_no_change_of_shape(tmp_path):
    a = Animador(cargar_gato(_crear(tmp_path / "corto", idle=1, caminar=3)))
    assert a.viajar(20, 0) == 360 and a.pose == 0
    assert [_ver(a, t)[0][-1] for t in (0, 120, 240)] == list("123")


def test_it_turns_around_once_it_no_longer_looks_like_resting(control, completo, monkeypatch):
    gato, reloj = control.gato, [0]
    gato.animador.cambiar_gato(completo)
    monkeypatch.setattr(modulo_gato, "_ahora", lambda: reloj[0])
    assert gato.pasear(20) and gato.viaje == 1200
    girado = []
    for reloj[0] in range(0, 1201, 120):
        gato.actualizar()
        girado.append(gato.girado)
    assert girado == [False] + [True] * 8 + [False] * 2


def test_every_shipped_cat_changes_shape_to_walk():
    for nombre in available_cats():
        assert len(cargar_gato(cats_root() / nombre).estados[CAMINAR]) >= TRANSICION + 4, nombre


def test_every_shipped_cat_has_a_trick_to_be_relieved_with(tmp_path):
    for nombre in available_cats():
        carpeta = cats_root() / nombre
        lista, ultimo = cargar_gato(carpeta).estados[CAMINAR], cargar_gato(carpeta).transicion - 2
        assert truco(carpeta.as_uri()) == [lista[0].as_uri(), lista[ultimo].as_uri()], nombre
    assert truco(_crear(tmp_path / "ajeno", idle=1, caminar=8).as_uri()) == []  # only from the cats' own folder


def test_a_walk_needs_someone_watching_and_a_cat_that_knows(control, tmp_path):
    gato = control.gato
    gato.quieto(True)
    assert not gato.pasear(100)
    gato.quieto(False)
    assert gato.pasear(100) and gato.viaje
    gato.activar(False)
    assert not gato.viaje and not gato.pasear(100)
    assert not Animador(cargar_gato(tmp_path / "simple")).viajar(100, 0)


def test_a_reroll_shows_another_cat_and_says_which(control, monkeypatch):
    gato = control.gato
    assert gato.rotar() == "simple" == gato.gato.carpeta.name
    gato.set_style("simple")  # saved as the chosen one: nothing else moves
    assert gato.gato.carpeta.name == "simple"
    monkeypatch.setattr(modulo_gato, "available_cats", lambda: ("simple",))
    assert gato.rotar() == "simple"


def test_the_cat_only_changes_when_it_arrives(control, monkeypatch):
    gato, reloj = control.gato, [0]
    monkeypatch.setattr(modulo_gato, "_ahora", lambda: reloj[0])
    antes = gato.gato.carpeta
    ms = gato.animador.viajar(100, 0)
    gato.actualizar()
    gato.rotar()
    assert gato.gato.carpeta == antes
    reloj[0] = ms
    gato.actualizar()
    assert gato.gato.carpeta != antes and not gato.viaje


def test_the_bar_decides_the_walks_while_they_are_on(control, monkeypatch):
    control = control.gato
    monkeypatch.setattr(config, "KEYBOARD_CAT_WALK_ENABLED", True)
    monkeypatch.setattr(config, "KEYBOARD_CAT_WALK_MINUTES", 7)
    monkeypatch.setattr(config, "KEYBOARD_CAT_WALK_MINUTES_MAX", 12)
    control.activar(True)
    assert control.minutos_paseo == (7, 12) and not control._paseo_id
    monkeypatch.setattr(config, "KEYBOARD_CAT_WALK_MINUTES_MAX", 3)  # saved before there was a maximum
    assert control.minutos_paseo == (7, 7)
    monkeypatch.setattr(config, "KEYBOARD_CAT_WALK_ENABLED", False)
    control.activar(True)
    assert control.minutos_paseo is None and control._paseo_id


def test_thinks_until_every_reason_is_over(control):
    gato = control.gato
    gato._ia._al_cambiar(True)
    gato._pagina._al_cambiar(True)
    gato._pagina._al_cambiar(False)
    assert gato.animador.estado == PENSAR  # the AI is still working
    gato._ia._al_cambiar(False)
    assert gato.animador.estado == IDLE


def test_changing_cat_keeps_what_it_is_doing(control):
    control.gato.set_style("simple")
    control.tecla(KEY_PRESS)
    control.gato.set_style("completo")
    assert control.gato.cuadro.parts[-3:-1] == ("completo", TECLEAR)
    control.cuadros.clear()
    control.gato.set_style("completo")
    assert not control.cuadros


def test_rotation_by_presses_and_back_to_the_base(control):
    gato = control.gato
    gato.configure_rotation("presses", 15, 3)
    for codigo in (30, 31):
        control.tecla(KEY_PRESS, codigo); control.tecla(KEY_RELEASE, codigo)
    assert gato.gato.carpeta.name == "completo"
    control.tecla(KEY_PRESS, BTN_LEFT)
    assert gato.gato.carpeta.name == "simple"
    gato.set_style("completo")  # same base, another setting changed: keep it
    assert gato.gato.carpeta.name == "simple"
    gato.configure_rotation("off", 15, 3)
    assert gato.gato.carpeta.name == "completo"


def test_rotation_by_time_uses_one_timer(control, monkeypatch):
    reloj, quitar = Mock(return_value=4242), Mock()
    monkeypatch.setattr(modulo_gato.GLib, "timeout_add_seconds", reloj)
    gato = control.gato
    gato.configure_rotation("time", 2, 500)
    reloj.assert_called_once_with(120, gato._rotar_por_tiempo)
    antes = gato.gato.carpeta
    assert gato._rotar_por_tiempo() is True and gato.gato.carpeta != antes
    monkeypatch.setattr(modulo_gato.GLib, "source_remove", quitar)
    gato.configure_rotation("off", 2, 500)
    quitar.assert_any_call(4242)
    monkeypatch.undo()


# —— patas sueltas ——

@pytest.fixture
def patas(control, tmp_path):
    """The simple cat with its typing layers, and every paw signal it sends."""
    for capa in gatos.CAPAS:
        (tmp_path / "simple" / gatos.PATAS).mkdir(exist_ok=True)
        (tmp_path / "simple" / gatos.PATAS / f"{capa}.svg").write_text("<svg/>")
    control.gato.set_style("simple")
    avisos = []
    control.bus.subscribe("keyboard_cat_paws", avisos.append)
    return NS(avisos=avisos, **vars(control))


def test_each_key_has_its_paw_and_never_says_which_key(patas):
    a, p = 30, 25
    for paso in ((KEY_PRESS, a), (KEY_PRESS, p), (KEY_RELEASE, a), (KEY_RELEASE, p)):
        patas.tecla(*paso)
    assert patas.avisos == [{"down": [True, False], "hit": 0}, {"down": [True, True], "hit": 1},
                            {"down": [False, True], "hit": -1}, {"down": [False, False], "hit": -1}]


def test_a_busy_paw_leaves_the_key_to_the_other(patas):
    golpes = lambda: [aviso["hit"] for aviso in patas.avisos if aviso["hit"] >= 0]
    patas.tecla(KEY_PRESS, 42)  # Shift held with the left
    for codigo in (30, 31):
        patas.tecla(KEY_PRESS, codigo)
        patas.tecla(KEY_RELEASE, codigo)
    assert golpes() == [0, 1, 1] and patas.avisos[-1]["down"] == [True, False]
    patas.tecla(KEY_RELEASE, 42)
    patas.avisos.clear()
    for _ in range(4):  # the space bar goes to either
        patas.tecla(KEY_PRESS, 57)
        patas.tecla(KEY_RELEASE, 57)
    assert golpes() == [0, 1, 0, 1]


def test_with_layers_the_picture_stays_and_waits_with_its_paws_up(patas):
    patas.tecla(KEY_PRESS, 30)
    patas.cuadros.clear()
    patas.tecla(KEY_PRESS, 25)  # only the paws move: no new picture
    assert not patas.cuadros and patas.gato.cuadro.stem == "1"
    a = Animador(patas.gato.gato)
    a.tecla(0); a.soltar(1000)
    assert _ver(a, 1000) == ("teclear/1", 500) and _ver(a, 1500)[0] == "idle/1"


def test_paws_are_quiet_unseen_and_right_when_seen_again(patas):
    patas.gato.quieto(True)
    patas.tecla(KEY_PRESS, 30)
    assert not patas.avisos
    patas.gato.quieto(False)
    assert patas.avisos == [{"down": [True, False], "hit": -1}]
    patas.tecla(KEY_RESET, -1)
    assert patas.avisos[-1] == {"down": [False, False], "hit": -1}


def test_incomplete_layers_keep_the_two_frames(patas, tmp_path):
    (tmp_path / "simple" / gatos.PATAS / "cuerpo.svg").unlink()
    assert gatos.cargar_gato(tmp_path / "simple").patas is None


# —— vetos ——

@pytest.fixture
def vetos(tmp_path, monkeypatch):
    ruta = tmp_path / "datos" / "gatos-vetados.txt"
    monkeypatch.setattr(gatos, "vetoed_cats_path", lambda: ruta)
    return ruta


def test_a_vetoed_cat_is_gone_even_if_an_update_renames_it(control, vetos, tmp_path):
    _crear(tmp_path / "negro", idle=1)
    assert gatos.vetar("negro") and not gatos.vetar("negro") and not gatos.vetar("no existe")
    assert gatos.available_cats() == ("completo", "simple")
    assert gatos.cat_dir("negro").name == "completo" and gatos.idle_uri("negro") == ""
    (tmp_path / "negro").rename(tmp_path / "negro_svg")
    assert "negro_svg" not in gatos.available_cats()
    # Undone only by hand: comments, blank lines and a missing final newline are fine.
    vetos.write_text("# nota\n\nsimple")
    assert gatos.available_cats() == ("completo", "negro_svg")
    assert gatos.vetar("negro_svg") and gatos.available_cats() == ("completo",)
    assert not gatos.vetar("completo")  # the last one stays


def test_without_any_cat_left_a_vetoed_one_does_not_come_back(control, vetos):
    vetos.parent.mkdir()
    vetos.write_text("completo\nsimple\n")
    assert gatos.available_cats() == ()
    assert not gatos.cargar_gato(gatos.cat_dir("completo")).estados


def test_veto_replaces_the_chosen_cat_and_the_one_on_screen(control, vetos, tmp_path):
    from shell.settings.manager import SettingsManager

    _crear(tmp_path / "tercero", idle=1)
    gato, ajustes = control.gato, SettingsManager(EventBus(), path=tmp_path / "settings.json")
    ajustes.set("barra.keyboard_cat_style", "completo")
    ajustes.set_keyboard_cat_sync_hook(lambda: gato.set_style(ajustes.get("barra.keyboard_cat_style")))
    gato._mostrar(gatos.cat_dir("tercero"))  # the rotation shows another one
    assert ajustes.veto_cat("tercero")
    assert ajustes.get("barra.keyboard_cat_style") == "completo" == gato.gato.carpeta.name
    assert ajustes.veto_cat("completo")
    assert ajustes.get("barra.keyboard_cat_style") == "simple" == gato.gato.carpeta.name
    assert dict(ajustes.choices_for("barra.keyboard_cat_style")) == {"simple": "Simple"}
    assert not ajustes.veto_cat("simple")


# —— señales ——

def _ventana(titulo, clase="zen", direccion="0x1"):
    return NS(address=direccion, title=titulo, app_class=clase)


def test_unlock_is_noticed_and_an_empty_desktop_is_not_a_lock():
    bus, bloqueada, avisos = EventBus(), Mock(return_value=False), Mock()
    aviso = AvisoDesbloqueo(bus, bloqueada, avisos)
    aviso.activar()
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("x"))
    assert not aviso._fuente  # with a window there is nothing to ask
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("", direccion=""))
    assert aviso._fuente and aviso.mirar() and not avisos.called
    bloqueada.return_value = True
    assert aviso.mirar()
    bloqueada.return_value = False
    assert aviso.mirar()
    avisos.assert_called_once_with()
    fuente = aviso._fuente
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("x"))
    assert not aviso.mirar() and avisos.call_count == 1
    GLib.source_remove(fuente)
    aviso.cerrar()


def test_a_page_loads_when_the_title_changes_and_data_arrives():
    bus, cambios, recibidos = EventBus(), [], [0]
    pagina = CargaPagina(bus, cambios.append, lambda: recibidos[0])
    pagina.activar()
    def medir(bajado):
        recibidos[0] += bajado
        return pagina.medir()
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("Inicio"))
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("a", "kitty", "0x2"))
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("b", "kitty", "0x2"))
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("Inicio"))
    assert not pagina._fuente  # another window, or not a browser
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("Noticias"))
    fuente = pagina._fuente
    assert fuente
    assert medir(500_000) and medir(300_000) and medir(100) and cambios == [True]
    assert not medir(100) and cambios == [True, False]
    GLib.source_remove(fuente)
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("Otra pestaña"))
    fuente = pagina._fuente
    assert medir(900) and not medir(900) and len(cambios) == 2  # no data: just a tab
    GLib.source_remove(fuente)
    bus.emit(senales.ACTIVE_WINDOW_CHANGED, _ventana("Vídeo"))
    muestras = 1
    while medir(1_000_000):
        muestras += 1
    assert muestras == CargaPagina.MAXIMO and cambios[-1] is False
    GLib.source_remove(pagina._fuente) if pagina._fuente else None
    pagina.cerrar()


def test_network_counter_ignores_loopback(tmp_path):
    archivo = tmp_path / "dev"
    archivo.write_text("Inter-|\n face |\n    lo: 999 1 0\n  eth0: 100 1 0\n wlan0:50 1 0\n")
    assert senales.bytes_recibidos(archivo) == 150


def test_shutdown_waits_for_the_goodbye_and_waking_up_greets(monkeypatch):
    import os

    volver, sesion = Mock(), None
    sesion = AvisoSesion(lambda: 1300, volver)
    lectura, sesion._fd = os.pipe()
    esperas = []
    monkeypatch.setattr(senales.GLib, "timeout_add", lambda ms, funcion: esperas.append((ms, funcion)) or 7)
    aviso = lambda valor: NS(unpack=lambda: (valor,))
    sesion._on_apagado(None, "", "", "", "", aviso(True))
    assert esperas[0][0] == 1300 and sesion._fd >= 0  # still holding the shutdown
    esperas[0][1]()
    assert sesion._fd == -1 and os.read(lectura, 1) == b""  # released
    sesion._on_suspension(None, "", "", "", "", aviso(True))
    assert not volver.called
    sesion._on_suspension(None, "", "", "", "", aviso(False))
    volver.assert_called_once_with()
    os.close(lectura)


def _esperar(condicion, ms=3000):
    contexto, fin = GLib.MainContext.default(), GLib.get_monotonic_time() + ms * 1000
    while not condicion() and GLib.get_monotonic_time() < fin:
        contexto.iteration(False)
    return condicion()


def test_an_ai_writing_its_conversation_is_working(tmp_path):
    carpeta = tmp_path / ".claude/projects/-home-x"
    carpeta.mkdir(parents=True)
    (tmp_path / "proc").mkdir()
    cambios = []
    vigia = VigiaIA(cambios.append, proc=tmp_path / "proc", home=tmp_path)
    vigia.activar()
    assert carpetas_de_conversaciones(tmp_path) == (carpeta,)
    (carpeta / "notas.txt").write_text("x")
    assert not _esperar(lambda: cambios, 300)
    (carpeta / "sesion.jsonl").write_text("{}")
    assert _esperar(lambda: cambios) and cambios == [True]
    vigia.cerrar()
    assert cambios == [True, False]


def test_a_local_model_counts_only_while_it_uses_cpu(tmp_path):
    assert es_motor_local("ollama_llama_se") and not es_motor_local("firefox")
    proceso = tmp_path / "41"
    proceso.mkdir()
    (proceso / "comm").write_text("ollama\n")
    vigia = VigiaIA(Mock(), proc=tmp_path, home=tmp_path)
    def usar(tics):
        (proceso / "stat").write_text("41 (ollama) S 1" + " 0" * 9 + f" {tics} 0" + " 0" * 10)
        return vigia.medir_cpu(0)
    usar(0)
    vigia._listar()
    assert not usar(100)  # first reading: only the reference
    assert not usar(100 + vigia._hz * 3 // 10)  # 10 %
    assert usar(100 + vigia._hz * 3 // 10 + vigia._hz * 3)  # 100 %


# —— trajes ——

@pytest.fixture
def armario(tmp_path):
    """Two sets of clothes, and a third one that lacks a state."""
    estados = dict(idle=4, teclear=2, saludar=2)
    carpeta = _crear(tmp_path / "ropa", **estados)
    for nombre in ("01_rojo", "02_azul"):
        _crear(carpeta / "trajes" / nombre, **estados)
    _crear(carpeta / "trajes/03_cojo", idle=4)
    a = Animador(cargar_gato(carpeta))
    a.descansar(1000, 1000)
    return a


def _puesto(animador, ahora):
    cuadro, _espera = animador.actualizar(ahora)
    return cuadro.parents[1].name


def test_every_rest_ends_in_the_next_clothes_and_the_last_one_takes_them_off(armario):
    assert [t.estados["idle"][0].parents[1].name for t in armario.gato.trajes] == ["01_rojo", "02_azul"]
    # 1 s still and a lap of 4 frames of 500 ms.
    assert [_puesto(armario, t) for t in (0, 2999, 3000, 5999, 6000, 9000)] == ["ropa", "ropa", "01_rojo", "01_rojo", "02_azul", "ropa"]
    assert armario.gato is armario.armario
    # Whatever it does, it does it in what it wears, and it is still the same pet.
    armario.actualizar(12_000)
    assert armario.disparar(SALUDAR, 12_000) and _puesto(armario, 12_000) == "01_rojo"
    assert armario.gato.carpeta == armario.armario.carpeta


def test_cut_short_it_wears_what_it_had_come_out_with(armario):
    armario.actualizar(0)
    armario.tecla(1900)  # before the half of the lap: not yet
    assert _puesto(armario, 1900) == "ropa"
    armario.soltar(1950)
    armario.actualizar(3000)
    armario.tecla(5100)  # past it
    assert _puesto(armario, 5100) == "01_rojo"


def test_the_clothes_of_tux_are_only_what_changes():
    import json
    tux = cargar_gato(cat_dir("tux"))
    assert len(tux.trajes) == len(list((cats_root() / "tux/trajes").iterdir())) >= 7
    for traje in tux.trajes:
        for carpeta, _ms in traje.fluidos.values():
            escena = (carpeta / "escena.json").read_text()
            suyos = {svg for svg in re.findall(r'"svg":"([^"]+)"', escena)}
            assert json.loads(escena)["piezas"] and all((carpeta / svg).is_file() for svg in suyos)
            assert {p.name for p in carpeta.glob("*.svg")} == {svg for svg in suyos if "/" not in svg}
