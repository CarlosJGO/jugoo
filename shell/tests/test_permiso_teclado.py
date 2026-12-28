"""Sin permiso para leer /dev/input, el usuario ve el motivo y qué hacer."""
import json
import os
from pathlib import Path
from types import SimpleNamespace as NS

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

from shell.eventbus import EventBus
from shell.servicios.teclado import permiso
from shell.servicios.teclado.actividad import KeyboardActivityService


@pytest.fixture
def grupos(monkeypatch, tmp_path):
    """Ana, con el grupo input (996) según /etc/group y según su sesión."""
    def poner(*, en_etc: bool, en_sesion: bool = False, existe: bool = True):
        def getgrnam(_nombre):
            if not existe:
                raise KeyError(_nombre)
            return NS(gr_gid=996, gr_mem=["ana"] if en_etc else [])
        monkeypatch.setattr(permiso.grp, "getgrnam", getgrnam)
        monkeypatch.setattr(permiso.pwd, "getpwuid", lambda _uid: NS(pw_name="ana", pw_gid=1000))
        monkeypatch.setattr(permiso.os, "getgroups", lambda: [1000, 996] if en_sesion else [1000])
        monkeypatch.setattr(permiso.os, "getegid", lambda: 1000)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    return poner


def _denegar(monkeypatch):
    def abrir(*_args, **_kwargs):
        raise PermissionError
    monkeypatch.setattr("shell.servicios.teclado.actividad.open", abrir, raising=False)


@pytest.mark.parametrize("caso,esperado", [
    (dict(en_etc=True), permiso.REINICIAR),
    (dict(en_etc=False), permiso.SIN_GRUPO),
    (dict(en_etc=True, en_sesion=True), permiso.OTRO),
    (dict(en_etc=False, existe=False), permiso.OTRO),
])
def test_motivo(grupos, monkeypatch, tmp_path, caso, esperado):
    grupos(**caso)
    nodos = [tmp_path / "event0", tmp_path / "event1"]
    assert permiso.motivo(nodos) == ""  # sin teclado no es cosa de permisos
    for nodo in nodos:
        nodo.touch()
    legibles = set()
    monkeypatch.setattr(permiso.os, "access", lambda ruta, _modo: ruta in legibles)
    assert permiso.motivo(nodos) == esperado
    legibles.add(nodos[1])  # con uno basta, como en el lector
    assert permiso.motivo(nodos) == ""


def test_lector_sin_permiso_avisa_una_vez_aunque_la_barra_se_reinicie(grupos, monkeypatch):
    grupos(en_etc=True)
    _denegar(monkeypatch)
    avisos = []
    for _barra in range(2):
        bus = EventBus()
        lector = KeyboardActivityService(bus)
        aviso = permiso.AvisoPermiso(bus, lambda titulo, texto: avisos.append((titulo, texto)))
        aviso.start(lector.status)
        for _reintento in range(2):
            assert lector._open_devices([Path("/dev/input/event0")]) == []
        aviso.close()
    assert len(avisos) == 1 and "Reinicia el equipo" in avisos[0][1]


def test_avisa_si_el_lector_fallo_antes_de_las_notificaciones(grupos, monkeypatch):
    grupos(en_etc=False)
    _denegar(monkeypatch)
    bus, avisos = EventBus(), []
    lector = KeyboardActivityService(bus)
    lector._open_devices([Path("/dev/input/event0")])
    permiso.AvisoPermiso(bus, lambda *aviso: avisos.append(aviso)).start(lector.status)
    assert len(avisos) == 1 and "Configuración" in avisos[0][1]


def test_con_permiso_no_dice_nada(grupos):
    grupos(en_etc=True, en_sesion=True)
    avisos = []
    permiso.AvisoPermiso(EventBus(), lambda *aviso: avisos.append(aviso)).start("listening")
    assert avisos == []


def test_conceder_solo_anade_el_grupo_y_cuenta_el_resultado(grupos):
    grupos(en_etc=False)
    ordenes = []
    pkexec = lambda codigo, error="": lambda argv: ordenes.append(argv) or NS(returncode=codigo, stderr=error)
    assert permiso.conceder(pkexec(0)) == (True, permiso.TEXTOS[permiso.REINICIAR])
    assert ordenes == [["/usr/sbin/usermod", "-aG", "input", "ana"]]
    assert permiso.conceder(pkexec(126))[0] is False
    assert permiso.conceder(pkexec(1, "falló\n")) == (False, "falló")


def test_configuracion_muestra_el_motivo_y_ofrece_el_permiso(monkeypatch):
    from PyQt6.QtCore import QObject, QPointF, Qt, QUrl
    from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
    from PyQt6.QtTest import QTest

    from shell.qt.runtime.api import CenterApi
    from shell.tests.qt_support import gui_application

    qml = Path(__file__).parents[1] / "qt/qml"
    razon = [permiso.SIN_GRUPO]
    monkeypatch.setattr(permiso, "motivo", lambda: razon[0])
    app = gui_application()
    registrado = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", registrado)
    motor = QQmlApplicationEngine()
    motor.addImportPath(str(qml))
    pedidos = []

    def ventana():
        motor.loadData(b'''
import QtQuick
import "settings"
Window { width: 640; height: 500; visible: true; color: "#14142a"
    KeyboardCatEditor { width: parent.width }
}''', QUrl.fromLocalFile(str(qml / "PermisoProbe.qml")))
        QTest.qWait(50)
        return motor.rootObjects()[-1]

    try:
        primera = ventana()
        api = motor.singletonInstance("Jugoo.Center", "CenterApi") or registrado
        api._connected = True
        api._safe_request = lambda op, datos: pedidos.append((op, datos)) or {"ok": True}
        busca = lambda win, nombre: win.findChild(QObject, "keyboard-cat-access" + nombre)
        assert busca(primera, "").isVisible()
        assert "contraseñas" in busca(primera, "-text").property("text")
        boton = busca(primera, "-grant")
        if os.environ.get("JUGOO_PAGES_SHOTS"):
            primera.grabWindow().save(os.environ["JUGOO_PAGES_SHOTS"] + "/permiso.png")
        punto = boton.mapToScene(QPointF(boton.width() / 2, boton.height() / 2)).toPoint()
        QTest.mouseClick(primera, Qt.MouseButton.LeftButton, pos=punto)
        assert pedidos == [("settings.keyboard_access", {})]
        razon[0] = permiso.REINICIAR  # dado: ahora falta reiniciar
        QTest.qWait(2300)
        assert "Reinicia el equipo" in busca(primera, "-text").property("text")
        assert not boton.isVisible()

        razon[0] = ""
        assert json.loads(api.keyboardAccess()) == {}
        segunda = ventana()
        assert not busca(segunda, "").isVisible()
    finally:
        for win in motor.rootObjects():
            win.hide()
        motor.deleteLater()
        app.processEvents()
