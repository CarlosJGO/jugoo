"""Pedirle a la mascota que busque o abra carpetas y archivos."""
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell.eventbus import EventBus
from shell.servicios.aplicaciones.applications import APP_ACTIVATE_REQUESTED
from shell.servicios.busqueda import archivos
from shell.servicios.busqueda.archivos import Archivos, abrir, buscar, claro, entender
from shell.servicios.notificaciones.notifications import NOTIFICATION_ACTION_INVOKED


@pytest.fixture
def home(tmp_path):
    for ruta in ("Descargas/Factura Luz.pdf", "Descargas/factura luz.png", "Documentos/Contrato de arriendo.docx",
                 "Documentos/viejo/Descargas/nada.txt", "Proyectos/app/README.md", "Proyectos/web/README.md",
                 "Proyectos/web/node_modules/factura/x.js", "Música/tema.mp3", ".config/jugoo/a.txt", "otra.config",
                 "Escritorio/instala.sh", "Documentos/salto\nde línea.txt"):
        (tmp_path / ruta).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / ruta).touch()
    return tmp_path


@pytest.mark.parametrize("frase, primero, seguro", [
    ("abre descargas", "Descargas", True),
    ("oye, puedes abrirme la carpeta Proyectos porfa", "Proyectos", True),
    ("ábreme la música", "Música", True),
    ("abre la carpeta .config", ".config", True),
    ("busca el pdf de la factura de la luz", "Descargas/Factura Luz.pdf", True),
    ("abre facturas en descargas", "Descargas/Factura Luz.pdf", False),
    ("¿dónde está el contrato de arriendo?", "Documentos/Contrato de arriendo.docx", True),
    ("busca el readme de web", "Proyectos/web/README.md", True),
    ("busca el archivo readme", "Proyectos/app/README.md", False),
    ("busca salto de linea", "Documentos/salto\nde línea.txt", True),
])
def test_encuentra_lo_que_se_le_pide(home, frase, primero, seguro):
    hallados = buscar(entender(frase), home)
    if seguro:
        assert hallados[0].ruta == primero
    else:
        assert primero in [h.ruta for h in hallados] and len(hallados) == 2
    assert claro(hallados) == seguro


@pytest.mark.parametrize("frase", ["hola", "busca en google gatos", "cuéntame un chiste", "me abrió la puerta", ""])
def test_lo_que_no_es_para_el(frase):
    assert entender(frase) is None


@pytest.fixture
def mascota(home, monkeypatch):
    m = SimpleNamespace(dichos=[], abiertos=[], bus=EventBus(), apps=[])
    monkeypatch.setattr(archivos.threading, "Thread", lambda target, **_k: SimpleNamespace(start=target))
    monkeypatch.setattr(archivos.GLib, "idle_add", lambda f: f())
    monkeypatch.setattr(archivos, "abrir", lambda ruta: m.abiertos.append(str(ruta.relative_to(home))) or "")
    m.bus.subscribe(APP_ACTIVATE_REQUESTED, m.apps.append)

    def decir(**datos):
        m.dichos.append(datos)
        return SimpleNamespace(id=len(m.dichos))
    apps = SimpleNamespace(snapshot=SimpleNamespace(applications=(SimpleNamespace(name="Steam", id="steam"),
                                                                  SimpleNamespace(name="Editor", id="org.kde.kate"))))
    m.a = Archivos(m.bus, SimpleNamespace(post_assistant=decir, expire=lambda _n: None), apps, home=home)
    m.a.start()
    m.pulsar = lambda clave, numero=None: m.bus.emit(NOTIFICATION_ACTION_INVOKED, (numero or len(m.dichos), clave))
    m.botones = lambda: dict(m.dichos[-1]["actions"])
    return m


def test_abre_lo_claro_y_deja_ver_su_carpeta(mascota):
    assert mascota.a.pedir("abre el pdf de la factura") == (True, None)
    assert mascota.abiertos == ["Descargas/Factura Luz.pdf"]
    assert mascota.dichos[-1]["body"] == "Abriendo Factura Luz.pdf, de ~/Descargas."
    mascota.pulsar("carpeta")
    assert mascota.abiertos[-1] == "Descargas" and mascota.dichos[-1]["body"] == "Abriendo ~/Descargas."


def test_si_hay_varios_da_a_elegir_y_si_solo_se_busca_no_abre(mascota):
    mascota.a.pedir("abre el readme")
    assert not mascota.abiertos and sorted(mascota.botones().values()) == ["README.md · app", "README.md · web"]
    mascota.pulsar("1", numero=99)  # el botón de otro aviso
    assert not mascota.abiertos
    mascota.pulsar("0")
    assert len(mascota.abiertos) == 1 and mascota.abiertos[0].endswith("README.md")
    mascota.a.pedir("busca el contrato")
    assert len(mascota.abiertos) == 1 and mascota.botones() == {"0": "Abrir", "carpeta": "Ver en su carpeta"}


def test_un_programa_no_se_ejecuta_por_parecerse(mascota):
    mascota.a.pedir("abre instala")
    assert mascota.abiertos == ["Escritorio"] and "decides tú" in mascota.dichos[-1]["body"]


def test_las_apps_van_primero_solo_con_su_nombre(mascota):
    mascota.a.pedir("abre steam")
    mascota.a.pedir("abre kate")
    assert mascota.apps == ["steam", "org.kde.kate"] and not mascota.dichos
    mascota.a.pedir("abre la carpeta steam")
    assert len(mascota.apps) == 2 and "No encontré nada que se llame «steam»" in mascota.dichos[-1]["body"]
    mascota.a.pedir("busca el pdf del contrato")
    assert "de ese tipo" in mascota.dichos[-1]["body"]


def test_lo_que_falta_y_lo_que_falla(mascota, monkeypatch):
    assert "¿Cuál?" in mascota.a.pedir("abre la carpeta")[1]
    assert mascota.a.pedir("hola") == (False, None)
    monkeypatch.setattr(archivos, "buscar", Mock(side_effect=OSError("sin find")))
    mascota.a.pedir("abre descargas")
    assert "Algo falló" in mascota.dichos[-1]["body"] and not mascota.a._ocupado
    mascota.a._ocupado = True
    assert "Todavía" in mascota.a.pedir("abre descargas")[1]


def test_abrir_dice_si_no_hay_con_que(home):
    ruta = home / "Descargas/Factura Luz.pdf"
    proceso = Mock()
    run = Mock(return_value=proceso)
    proceso.wait.return_value = 0
    assert abrir(ruta, run=run) == "" and run.call_args.args[0] == ["xdg-open", str(ruta)]
    proceso.wait.side_effect = subprocess.TimeoutExpired("xdg-open", 4)
    assert abrir(ruta, run=run) == ""
    proceso.wait.side_effect, proceso.wait.return_value = None, 3
    assert "No pude abrir" in abrir(ruta, run=run)
    assert "ya no existe" in abrir(home / "nada.txt", run=run)
