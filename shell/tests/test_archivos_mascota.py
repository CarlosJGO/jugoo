"""Pedirle a la mascota que busque o abra carpetas y archivos."""
import os
import subprocess
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from shell.eventbus import EventBus
from shell.servicios.aplicaciones.applications import APP_ACTIVATE_REQUESTED
from shell.servicios.busqueda import archivos, copiar as modulo_copiar
from shell.servicios.busqueda.archivos import Archivos, abrir, claro, entender, que_hay
from shell.servicios.busqueda.copiar import ARCHIVO, RUTA, copiar
from shell.servicios.busqueda.indice import DESCARGADO, MODIFICADO, RECIENTE, allanar, buscar, poner_al_dia, ultimos
from shell.servicios.notificaciones.notifications import NOTIFICATION_ACTION_INVOKED
from shell.servicios.notificaciones.respuestas import elegir


@pytest.fixture
def home(tmp_path):
    for ruta in ("Descargas/Factura Luz.pdf", "Descargas/factura luz.png", "Documentos/Contrato de arriendo.docx",
                 "Documentos/viejo/Descargas/nada.txt", "Proyectos/app/README.md", "Proyectos/web/README.md",
                 "Proyectos/web/node_modules/factura/x.js", "Música/tema.mp3", ".config/jugoo/a.txt", "otra.config",
                 "Escritorio/instala.sh", ".local/share/waybar-shell/frases-sin-entender.txt",
                 "Documentos/Proyectos Míos/plan.pdf", "Documentos/viejo/cita en bogota.txt", "Documentos/salto\nde línea.txt"):
        (tmp_path / ruta).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / ruta).touch()
    return tmp_path


def en_disco(pedido, home):
    indice = {}
    poner_al_dia(indice, {str(home)}, set())
    return (ultimos if pedido.ultimo else buscar)(pedido, allanar(indice, str(home)), str(home))


@pytest.mark.parametrize("frase, primero, seguro", [
    ("abre descargas", "Descargas", True),
    ("oye, puedes abrirme la carpeta Proyectos porfa", "Proyectos", True),
    ("ábreme la música", "Música", True),
    ("abre la carpeta .config", ".config", True),
    ("busca el pdf de la factura de la luz", "Descargas/Factura Luz.pdf", True),
    ("abre facturas en descargas", "Descargas/Factura Luz.pdf", False),
    ("buscame frases-sin-entender.txt", ".local/share/waybar-shell/frases-sin-entender.txt", True),
    ("busca el pdf de la factura en la carpeta descargas", "Descargas/Factura Luz.pdf", True),
    ("busca en mi carpeta de descargas el pdf de la luz", "Descargas/Factura Luz.pdf", True),
    ("busca los pdf en descargas", "Descargas/Factura Luz.pdf", True),
    ("busca el plan en ~/documentos/proyectos mios.", "Documentos/Proyectos Míos/plan.pdf", True),
    ("busca la cita en bogota", "Documentos/viejo/cita en bogota.txt", True),
    ("busca el archivo readme en la carpeta web", "Proyectos/web/README.md", True),
    ("busca la carpeta web en proyectos", "Proyectos/web", True),
    ("busca el contrato en todo el sistema", "Documentos/Contrato de arriendo.docx", True),
    ("¿dónde está el contrato de arriendo?", "Documentos/Contrato de arriendo.docx", True),
    ("busca el readme de web", "Proyectos/web/README.md", True),
    ("busca el archivo readme", "Proyectos/app/README.md", False),
    ("busca salto de linea", "Documentos/salto\nde línea.txt", True),
])
def test_encuentra_lo_que_se_le_pide(home, frase, primero, seguro):
    pedido = entender(frase, home)
    hallados, _cuantos = en_disco(pedido, home)
    rutas = [h.ruta.removeprefix(f"{home}/") for h in hallados if h.capa == hallados[0].capa]
    if seguro:
        assert rutas[0] == primero
    else:
        assert primero in rutas and len(rutas) == 2
    assert claro(hallados, pedido.lugar or str(home)) == seguro


@pytest.mark.parametrize("frase", ["hola", "busca en google gatos", "cuéntame un chiste", "me abrió la puerta", ""])
def test_lo_que_no_es_para_el(frase, tmp_path):
    assert entender(frase, tmp_path) is None


def test_con_un_lugar_solo_se_mira_ahi(home):
    pedido = entender("busca contrato en descargas", home)
    assert pedido.lugar == f"{home}/Descargas" and en_disco(pedido, home) == ([], 0)
    assert entender(f"busca factura en {home}/descargas", home).lugar == f"{home}/Descargas"
    assert entender("busca factura en ../descargas", home).lugar == ""
    assert entender("busca fstab en /etc", home).lugar == "/etc"
    assert entender("busca x en mi carpeta personal", home).lugar == str(home)


@pytest.fixture
def mascota(home, monkeypatch):
    m = SimpleNamespace(dichos=[], abiertos=[], copiados=[], bus=EventBus(), apps=[])
    monkeypatch.setattr(archivos.threading, "Thread", lambda target, **_k: SimpleNamespace(start=target))
    monkeypatch.setattr(archivos.GLib, "idle_add", lambda f: f())
    monkeypatch.setattr(archivos, "abrir", lambda ruta: m.abiertos.append(str(ruta.relative_to(home))) or "")
    monkeypatch.setattr(archivos, "copiar", lambda ruta, modo: m.copiados.append((ruta, modo)) or True)
    m.buscador = Mock(buscar=lambda pedido: en_disco(pedido, home))
    m.bus.subscribe(APP_ACTIVATE_REQUESTED, m.apps.append)

    def decir(**datos):
        m.dichos.append(datos)
        return SimpleNamespace(id=len(m.dichos))
    apps = SimpleNamespace(snapshot=SimpleNamespace(applications=(SimpleNamespace(name="Steam", id="steam"),
                                                                  SimpleNamespace(name="Editor", id="org.kde.kate"))))
    m.a = Archivos(m.bus, SimpleNamespace(post_assistant=decir, expire=lambda _n: None), apps, home=home,
                   buscador=m.buscador)
    m.a.start()
    m.pulsar = lambda clave, numero=None: m.bus.emit(NOTIFICATION_ACTION_INVOKED, (numero or len(m.dichos), clave))
    m.botones = lambda: {clave: etiqueta for clave, etiqueta, *_imagen in m.dichos[-1]["actions"]}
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


def test_la_misma_carpeta_entre_lo_oculto_se_pregunta(mascota, home):
    (home / "Descargas/jugoo").mkdir()
    mascota.a.pedir("abre la carpeta jugoo")
    assert not mascota.abiertos and sorted(mascota.botones().values()) == [".config · a.txt", "Descargas · vacía"]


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
    mascota.a.pedir("busca videos en descargas")
    assert mascota.dichos[-1]["body"] == "No encontré nada de ese tipo en ~/Descargas."


def test_lo_que_falta_y_lo_que_falla(mascota):
    assert "¿Cuál?" in mascota.a.pedir("abre la carpeta")[1]
    assert mascota.a.pedir("hola") == (False, None)
    mascota.buscador.buscar = Mock(side_effect=OSError("disco"))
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


# ── cuando coinciden los nombres ──
def test_si_hay_dos_que_se_llaman_igual_pregunta_cual(mascota, home):
    """Lo que le pasó al usuario: la de ~/.config ganaba por estar menos profunda."""
    for carpeta in ("Documentos/Mis_Cosas/explorador", ".config/explorador", ".local/share/explorador"):
        (home / carpeta).mkdir(parents=True)
    (home / "Documentos/Mis_Cosas/explorador/Cargo.toml").touch()
    (home / "Documentos/Mis_Cosas/explorador/explorador").mkdir()  # dentro de la otra: no es otra respuesta
    mascota.a.pedir("cópiame la ruta de la carpeta explorador")
    assert not mascota.copiados and mascota.dichos[-1]["body"] == "Hay 3 que se llaman así. ¿Cuál?"
    assert list(mascota.botones().values()) == ["Documentos/Mis_Cosas · proyecto en Rust", ".config · vacía", ".local/share · vacía"]
    acciones = [SimpleNamespace(key=clave, label=etiqueta) for clave, etiqueta in mascota.botones().items()]
    assert elegir("la de mis cosas", acciones) == "0" and elegir("config", acciones) == "1"
    mascota.pulsar("0")
    assert mascota.copiados == [(f"{home}/Documentos/Mis_Cosas/explorador", RUTA)] and "(proyecto en Rust)" in mascota.dichos[-1]["body"]


def test_los_archivos_que_se_llaman_igual_tambien(mascota, home):
    (home / "Documentos/viejo/Factura Luz.pdf").touch()
    mascota.a.pedir("cópiame factura luz.pdf")
    assert not mascota.copiados and sorted(mascota.botones().values()) == ["Factura Luz.pdf · Descargas", "Factura Luz.pdf · viejo"]


def test_dice_que_hay_en_una_carpeta(home):
    carpeta = home / "nueva"
    carpeta.mkdir()
    assert que_hay(str(carpeta)) == "vacía" and que_hay(str(home / "no existe")) == ""
    (carpeta / ".git").mkdir()
    assert que_hay(str(carpeta)) == "solo cosas ocultas"
    (carpeta / "b.txt").touch(); (carpeta / "docs").mkdir()
    assert que_hay(str(carpeta)) == "docs y b.txt"
    (carpeta / "c.txt").touch()
    assert que_hay(str(carpeta)) == "docs, b.txt y 1 más"
    for n in range(8):
        (carpeta / f"{n}.JPG").touch()
    assert que_hay(str(carpeta)) == "8 imágenes"


def test_las_imagenes_se_ven_en_el_globo(mascota, home):
    foto = f"{home}/Descargas/factura luz.png"
    mascota.a.pedir("busca la foto de la factura")
    assert mascota.dichos[-1]["image_path"] == foto
    mascota.a.pedir("busca el pdf de la factura")
    assert mascota.dichos[-1]["image_path"] == ""
    mascota.a.pedir("busca factura luz")  # el pdf y la foto, cada uno con lo suyo
    assert sorted(imagen for _c, _e, imagen in mascota.dichos[-1]["actions"]) == ["", foto]


# ── copiar, y lo último ──
def fechas(home, **cuando):
    """Nombre → hace cuántos segundos se modificó."""
    for ruta, hace in cuando.items():
        os.utime(home / ruta, (time.time() - hace,) * 2)


@pytest.mark.parametrize("frase, modo, palabras", [
    ("copia la ruta del contrato", RUTA, "contrato"), ("cópiame la ruta de la factura al portapapeles", RUTA, "factura"),
    ("me copias por favor la ruta donde está el contrato", RUTA, "contrato"), ("dame la ruta completa del contrato", RUTA, "contrato"),
    ("¿cuál es la ruta del contrato?", RUTA, "contrato"), ("qué ruta tiene el contrato", RUTA, "contrato"), ("la ubicación del contrato", RUTA, "contrato"),
    ("dime dónde está el contrato y cópiame la ruta", RUTA, "contrato"), ("cópiame la factura pero solo la ruta, no el archivo", RUTA, "factura"),
    ("copia el contrato", ARCHIVO, "contrato"), ("busca el contrato y cópialo", ARCHIVO, "contrato"), ("dame el archivo de la factura", ARCHIVO, "factura"),
    ("quiero el archivo en sí de la factura, no la ruta", ARCHIVO, "factura"), ("pon el contrato en el portapapeles", ARCHIVO, "contrato"),
    ("busca la copia del contrato", "", "copia contrato"), ("abre copia de seguridad", "", "copia seguridad"), ("busca copiar.py", "", "copiar py"),
    ("abre la carpeta portapapeles", "", "portapapele"),
])
def test_entiende_si_quiere_la_ruta_o_el_archivo(frase, modo, palabras, home):
    pedido = entender(frase, home)
    assert (pedido.copiar, " ".join(pedido.palabras)) == (modo, palabras)


@pytest.mark.parametrize("frase", ["dame la mano", "pásame la sal", "qué tengo en el portapapeles", "me gusta la ruta del sol", "la última vez que comí",
                                   "el último", "quiero la música", "cuál es la última película de batman"])
def test_lo_que_no_es_copiar_ni_lo_ultimo(frase, home):
    assert entender(frase, home) is None


@pytest.mark.parametrize("frase, cuando, lugar, modo", [
    ("lo último que se descargó cópiamelo", DESCARGADO, "Descargas", ARCHIVO), ("dame la ruta de la última descarga", DESCARGADO, "Descargas", RUTA),
    ("lo que acabo de descargar cópiamelo", DESCARGADO, "Descargas", ARCHIVO), ("abre lo último que bajé", DESCARGADO, "Descargas", ""),
    ("lo último que se modificó en la carpeta proyectos dame la ruta", MODIFICADO, "Proyectos", RUTA),
    ("¿qué fue lo último que modifiqué en documentos?", MODIFICADO, "Documentos", ""), ("el pdf más reciente de documentos", RECIENTE, "Documentos", ""),
    ("lo último de descargas", DESCARGADO, "Descargas", ""), ("el último pdf de descargas", DESCARGADO, "Descargas", ""),
])
def test_entiende_lo_ultimo(frase, cuando, lugar, modo, home):
    pedido = entender(frase, home)
    assert (pedido.ultimo, pedido.lugar, pedido.copiar, pedido.palabras) == (cuando, f"{home}/{lugar}", modo, ())


def test_el_ultimo_de_un_tipo_sin_decir_donde(home):
    pedido = entender("el último pdf", home)
    assert (pedido.ultimo, pedido.lugar, pedido.extensiones) == (RECIENTE, "", {"pdf"})


def test_la_ultima_captura_esta_en_su_carpeta(home, monkeypatch):
    (home / "Imágenes/Capturas").mkdir(parents=True)
    monkeypatch.setattr(archivos, "carpeta_capturas", lambda: home / "Imágenes/Capturas")
    assert entender("cópiame la última captura", home).lugar == f"{home}/Imágenes/Capturas"


def test_copia_y_deja_cambiar_de_idea(mascota, home):
    factura = f"{home}/Descargas/Factura Luz.pdf"
    mascota.a.pedir("cópiame el pdf de la factura")
    assert mascota.copiados == [(factura, ARCHIVO)] and mascota.botones() == {"mejor": "Mejor la ruta"}
    mascota.pulsar("mejor")
    assert mascota.copiados[-1] == (factura, RUTA) and factura in mascota.dichos[-1]["body"]
    mascota.a.pedir("mejor el archivo")
    assert mascota.copiados[-1] == (factura, ARCHIVO)
    mascota.a.pedir("busca el contrato"); mascota.a.pedir("cópiame la ruta")
    assert mascota.copiados[-1] == (f"{home}/Documentos/Contrato de arriendo.docx", RUTA)
    mascota.a.pedir("copia la ruta de la carpeta")
    assert mascota.copiados[-1] == (f"{home}/Documentos", RUTA) and not mascota.abiertos


def test_si_hay_varios_copia_el_que_se_elija(mascota):
    mascota.a.pedir("copia la ruta del readme")
    assert not mascota.copiados
    assert "¿De qué?" in mascota.a.pedir("cópialo")[1]  # todavía no se sabe cuál
    mascota.pulsar("1")
    assert mascota.copiados[0][0].endswith("README.md") and mascota.copiados[0][1] == RUTA and not mascota.abiertos


def test_si_no_se_puede_copiar_lo_dice(mascota, monkeypatch):
    monkeypatch.setattr(archivos, "copiar", lambda *_a: False)
    mascota.a.pedir("copia el contrato")
    assert mascota.dichos[-1]["body"] == "No pude usar el portapapeles."


def test_el_archivo_se_copia_como_en_un_administrador(monkeypatch):
    llamada = Mock(return_value=True)
    monkeypatch.setattr(modulo_copiar, "copy_text", llamada)
    copiar("/tmp/año #1.pdf", ARCHIVO)
    llamada.assert_called_with("file:///tmp/a%C3%B1o%20%231.pdf\r\n", mime="text/uri-list")
    copiar("/tmp/año #1.pdf", RUTA)
    llamada.assert_called_with("/tmp/año #1.pdf")


def test_lo_ultimo_va_por_fecha(mascota, home):
    (home / "Descargas/proyecto").mkdir()
    for ruta in ("Descargas/nuevo.zip", "Descargas/a medias.iso.part", "Descargas/.oculto", "Descargas/proyecto/dentro.txt"):
        time.sleep(0.02)  # la fecha del disco va a saltos
        (home / ruta).touch()
    (home / "Proyectos/web/target").mkdir()
    for ruta in ("CACHEDIR.TAG", "salida.d"):
        (home / "Proyectos/web/target" / ruta).touch()
    fechas(home, **{"Proyectos/app/README.md": 50, "Proyectos/web/README.md": 9, "Proyectos/web/node_modules/factura/x.js": 1})
    mascota.a.pedir("lo último que se descargó cópiamelo")
    assert mascota.copiados[-1][0] == f"{home}/Descargas/nuevo.zip"
    mascota.a.pedir("lo último que se modificó en la carpeta proyectos dame la ruta")
    assert mascota.copiados[-1] == (f"{home}/Proyectos/web/README.md", RUTA)
    mascota.a.pedir("lo último que modifiqué en la carpeta app")  # una que no está a la vista
    assert "README.md, en ~/Proyectos/app" in mascota.dichos[-1]["body"]
    mascota.a.pedir("cópiame la última carpeta de descargas")
    assert mascota.copiados[-1][0] == f"{home}/Descargas/proyecto"
    mascota.a.pedir("los últimos archivos de descargas")
    assert mascota.dichos[-1]["body"] == "Los más recientes:" and next(iter(mascota.botones().values())).startswith("nuevo.zip")
    mascota.a.pedir("el último vídeo de descargas")
    assert mascota.dichos[-1]["body"] == "No encontré nada de ese tipo en ~/Descargas."
