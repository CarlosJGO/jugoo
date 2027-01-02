"""El índice de todo el sistema: que nunca conteste con algo viejo."""
import os
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell.controllers.ai_prompt import AiPromptController
from shell.servicios.busqueda import indice as modulo
from shell.servicios.busqueda.indice import DESCARGADO, Buscador, Pedido, _montajes, allanar, buscar, cargar, poner_al_dia


@pytest.fixture
def disco(tmp_path):
    for ruta in ("casa/notas/Canción.txt", "casa/.oculta/clave.txt", "casa/web/node_modules/clave.txt", "etc/clave.conf", "red/clave.txt"):
        (tmp_path / "raiz" / ruta).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "raiz" / ruta).touch()
    return tmp_path / "raiz"


@pytest.fixture
def busca(disco):
    indice = {}

    def busca(*palabras, fuera=(), **otros):
        poner_al_dia(indice, {str(disco)}, {str(disco / f) for f in fuera})
        casa = str(disco / "casa")
        hallados, _n = buscar(Pedido(palabras, " ".join(palabras), False, **otros), allanar(indice, casa), casa)
        return [os.path.relpath(h.ruta, disco) for h in hallados]
    busca.indice = indice
    return busca


def test_ve_lo_que_se_crea_se_renombra_y_se_borra(disco, busca):
    assert busca("cancion") == ["casa/notas/Canción.txt"]
    (disco / "casa/notas/Canción.txt").rename(disco / "casa/notas/tema.txt")
    (disco / "nueva/dentro").mkdir(parents=True)
    (disco / "nueva/dentro/cancion.mp3").touch()
    assert busca("cancion") == ["nueva/dentro/cancion.mp3"] and busca("tema") == ["casa/notas/tema.txt"]
    (disco / "nueva").rename(disco / "otra")
    assert busca("cancion") == ["otra/dentro/cancion.mp3"]
    (disco / "otra/dentro/cancion.mp3").unlink()
    assert busca("cancion") == []


def test_solo_relee_lo_que_cambio(disco, busca, monkeypatch):
    monkeypatch.setattr(modulo.time, "time_ns", lambda: 2**62)  # nada está recién tocado
    busca("clave")
    assert poner_al_dia(busca.indice, {str(disco)}, set()) == 0
    (disco / "etc/otro").touch()
    assert poner_al_dia(busca.indice, {str(disco)}, set()) == 1


def test_primero_lo_del_usuario_y_al_final_las_dependencias(busca):
    assert busca("clave", fuera=["red"]) == ["casa/.oculta/clave.txt", "etc/clave.conf", "casa/web/node_modules/clave.txt"]


def test_lo_que_se_monta_fuera_deja_de_verse(disco, busca):
    assert "red/clave.txt" in busca("clave")
    assert "red/clave.txt" not in busca("clave", fuera=["red"])


def test_un_enlace_a_una_carpeta_no_da_vueltas(disco, busca):
    (disco / "casa/notas/bucle").symlink_to(disco)
    assert busca("bucle", clase="d") == ["casa/notas/bucle"] and busca("cancion") == ["casa/notas/Canción.txt"]


def test_que_discos_se_miran():
    discos, fuera = _montajes("""/dev/a / btrfs rw 0 0
/dev/b /home ext4 rw 0 0
/dev/c /run/media/yo/Mi\\040USB exfat rw 0 0
/dev/d /run/timeshift/1 btrfs rw 0 0
tmpfs /tmp tmpfs rw 0 0
tmpfs /run tmpfs rw 0 0
yo@casa:/ /home/yo/nube fuse.sshfs rw 0 0
""")
    assert discos == {"/", "/home", "/run/media/yo/Mi USB", "/tmp"}
    assert fuera == {"/run/timeshift/1", "/run", "/home/yo/nube"}


def test_un_indice_estropeado_se_hace_de_nuevo(disco, tmp_path):
    fichero = tmp_path / "cache/indice.bin"
    for contenido in (None, b"", b"basura"):
        if isinstance(contenido, bytes):
            fichero.write_bytes(contenido)
        assert str(disco / "casa") in cargar(fichero, ({str(disco)}, set()))
    assert fichero.stat().st_mode & 0o777 == 0o600


@pytest.fixture
def buscador(disco, tmp_path, monkeypatch):
    """Con el proceso de verdad, pero sin recorrer el equipo entero."""
    b = Buscador(tmp_path / "indice.bin", disco / "casa")
    codigo = f"from {modulo.__name__} import main; import {modulo.__name__} as m, sys; " \
             f"m._montajes = lambda _t: ({{{str(disco)!r}}}, set()); main(*sys.argv[1:])"
    b._orden = [b._orden[0], "-c", codigo, *b._orden[3:]]
    yield b
    b.close()


def test_el_proceso_contesta_preparado_o_no_y_encuentra_lo_de_hace_un_momento(disco, buscador):
    pedido = Pedido(("cancion",), "cancion", False, extensiones=frozenset({"txt"}))
    hallados, cuantos = buscador.buscar(pedido)
    assert [h.nombre for h in hallados] == ["Canción.txt"] and cuantos == 1
    buscador.preparar()
    primero = buscador._proceso
    buscador.preparar()  # se abre otra vez enseguida: el mismo
    assert buscador._proceso is primero
    assert buscador.buscar(pedido)[0] == hallados and primero.poll() == 0
    buscador.preparar()
    (disco / "casa/recien.txt").touch()
    assert [h.nombre for h in buscador.buscar(Pedido(("recien",), "recien", False))[0]] == ["recien.txt"]
    buscador.preparar()
    time.sleep(1)  # ya leyó el disco; lo que llegue ahora también cuenta
    (disco / "casa/notas/ahora.txt").touch()
    assert [h.nombre for h in buscador.buscar(Pedido((), "", False, lugar=str(disco / "casa/notas"), ultimo=DESCARGADO))[0]] == ["ahora.txt"]
    buscador.preparar()
    buscador._proceso.kill()
    assert buscador.buscar(pedido)[0] == hallados


def test_se_prepara_al_abrir_la_caja_y_no_al_cerrarla():
    archivos, abierta = Mock(), []
    qt = SimpleNamespace(showing=lambda _v: bool(abierta), toggle=lambda view: abierta.append(view))
    caja = AiPromptController(SimpleNamespace(qt_center=qt), Mock(), close_other_overlays=Mock(), files=archivos)
    caja.toggle()
    caja.toggle()
    archivos.preparar.assert_called_once()
