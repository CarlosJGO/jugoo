"""Alarmas del crono y el chip junto al gato mientras cuenta con la ventana cerrada."""
import json
import os
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QMetaObject, QObject, QUrl, Qt
from PyQt6.QtGui import QWindow
from PyQt6.QtQml import QQmlApplicationEngine, QQmlComponent
from PyQt6.QtTest import QTest

from shell.qt.bridge.protocol import BridgeError, Message, decode_line, encode_message
from shell.qt.host.crono import QtCronoWindow
from shell.qt.runtime.crono import Alarmas, CronoApi
from shell.tests.qt_support import esperar, gui_application
from shell.tests.test_crono import ROOT, _centro, _pasar, reloj, ventana  # noqa: F401  (fixtures)
from shell.tests.test_qt_bar import bar  # noqa: F401  (fixture)


class Muro:
    """La hora de la pared, a mano."""

    def __init__(self):
        self.t = datetime(2026, 12, 25, 7, 0, 0)

    def __call__(self):
        return self.t

    def a(self, hora, minuto, segundo=0, dias=0):
        self.t = datetime(2026, 12, 25 + dias, hora, minuto, segundo)


@pytest.fixture
def muro():
    return Muro()


@pytest.fixture
def archivo(tmp_path):
    return tmp_path / "jugoo" / "alarmas.json"


@pytest.fixture
def crono(reloj, muro, archivo):  # noqa: F811  (sustituye al de test_crono: con alarmas a mano)
    api = CronoApi(sounds=Mock(), on_finished=Mock(), on_alarm=Mock(), now=reloj, focus=Mock(),
                   alarms=Alarmas(path=archivo, wall=muro))
    yield api
    api.close()


def _alarma(crono, hora, minuto, repetir=False):
    alarmas = crono.alarms
    alarmas.setDraft(0, hora)
    alarmas.setDraft(1, minuto)
    alarma = alarmas.add()
    if repetir:
        alarmas.setRepeat(alarma, True)
    return alarma


def test_suena_a_su_hora_una_vez_se_guarda_y_se_apaga(crono, muro, archivo):
    alarmas = crono.alarms
    assert not alarmas._timer.isActive()  # sin alarmas no hay temporizador
    _alarma(crono, 7, 30)
    assert alarmas._timer.isActive() and alarmas.nextText == "07:30"
    guardado = json.loads(archivo.read_text(encoding="utf-8"))["alarmas"]
    assert [(a["hora"], a["minuto"], a["activa"], a["repetir"]) for a in guardado] == [(7, 30, True, False)]
    muro.a(7, 29, 59)
    alarmas.check()
    assert not crono.ringing
    muro.a(7, 30, 0)
    alarmas.check()
    assert crono.ringing and crono.ringingAlarm == "07:30" and crono.mode == "alarm"
    crono._on_alarm.assert_called_once_with("07:30")
    crono._sounds.bell.assert_called_once()
    assert alarmas.items[0]["on"] is False and alarmas.nextText == ""
    assert json.loads(archivo.read_text(encoding="utf-8"))["alarmas"][0]["activa"] is False
    assert not alarmas._timer.isActive()
    crono.stopAlarm()
    muro.a(7, 30, 0, dias=1)
    alarmas.check()
    assert not crono.ringing


def test_cada_dia_vuelve_a_sonar(crono, muro):
    _alarma(crono, 7, 30, repetir=True)
    for dia in range(3):
        muro.a(7, 30, 1, dias=dia)
        crono.alarms.check()
        assert crono.ringingAlarm == "07:30"
        crono.stopAlarm()
    assert crono.alarms.items[0]["on"] and crono._on_alarm.call_count == 3


def test_creada_en_su_mismo_minuto_espera_a_manana(crono, muro):
    muro.a(7, 30, 20)
    _alarma(crono, 7, 30)
    muro.a(7, 30, 40)
    crono.alarms.check()
    assert not crono.ringing and crono.alarms.nextText == "07:30"
    muro.a(7, 30, 0, dias=1)
    crono.alarms.check()
    assert crono.ringingAlarm == "07:30"


def test_tras_suspender_suena_si_es_reciente_y_si_no_se_pierde(crono, muro):
    _alarma(crono, 7, 30)
    _alarma(crono, 7, 10)
    muro.a(7, 50)  # el portátil durmió de 7:05 a 7:50
    crono.alarms.check()
    assert crono.ringingAlarm == "07:30"
    # La de 7:10 llegaba 40 minutos tarde: no suena, y como era de una vez, se gasta.
    assert crono._on_alarm.call_count == 1
    assert [item["on"] for item in crono.alarms.items] == [False, False]


def test_posponer_vuelve_en_cinco_minutos(crono, muro):
    _alarma(crono, 7, 30)
    muro.a(7, 30)
    crono.alarms.check()
    crono.snooze()
    assert not crono.ringing and crono.alarms.nextText == "07:35"
    assert crono.alarms._timer.isActive()
    muro.a(7, 34, 59)
    crono.alarms.check()
    assert not crono.ringing
    muro.a(7, 35)
    crono.alarms.check()
    assert crono.ringingAlarm == "07:35"
    crono.stopAlarm()
    assert not crono.alarms._timer.isActive()


def test_un_temporizador_en_marcha_no_calla_la_alarma(crono, muro, reloj):
    timer = crono.timer
    timer.toggle()
    _alarma(crono, 7, 30)
    muro.a(7, 30)
    crono.alarms.check()
    _pasar(timer, reloj, 3)
    assert crono.ringingAlarm == "07:30"
    timer.reset()
    assert crono.ringing
    crono.setWindowVisible(False)  # cerrar la ventana sí la calla
    assert not crono.ringing


def test_misma_hora_dos_veces_es_una_alarma_y_quitar(crono):
    primera = _alarma(crono, 6, 45)
    crono.alarms.setOn(primera, False)
    assert _alarma(crono, 6, 45) == primera
    assert len(crono.alarms.items) == 1 and crono.alarms.items[0]["on"]
    _alarma(crono, 5, 0)
    assert [item["text"] for item in crono.alarms.items] == ["05:00", "06:45"]  # en orden
    crono.alarms.remove(primera)
    assert [item["text"] for item in crono.alarms.items] == ["05:00"]


def test_archivo_roto_o_raro_no_rompe_nada(archivo, muro):
    archivo.parent.mkdir(parents=True)
    archivo.write_text("{roto", encoding="utf-8")
    assert Alarmas(path=archivo, wall=muro).items == []
    archivo.write_text('{"alarmas": null}', encoding="utf-8")
    assert Alarmas(path=archivo, wall=muro).items == []
    archivo.write_text(json.dumps({"alarmas": [
        {"id": "b", "hora": 9, "minuto": 5, "activa": False, "repetir": True},
        {"id": "a", "hora": 6, "minuto": 0},
        {"hora": 25, "minuto": 0}, {"hora": "x"}, "nada",
    ]}), encoding="utf-8")
    alarmas = Alarmas(path=archivo, wall=muro)
    assert [(i["text"], i["on"], i["repeat"]) for i in alarmas.items] == [("06:00", True, False), ("09:05", False, True)]
    alarmas.close()


def test_protocolo_y_aviso_de_la_alarma():
    assert decode_line(encode_message(Message(op="crono.finished", payload={"alarm": "07:30"}))).payload == {"alarm": "07:30"}
    for malo in ("7:30", "24:00", "07:60", 730, "aa:bb"):
        with pytest.raises(BridgeError):
            decode_line(encode_message(Message(op="crono.finished", payload={"alarm": malo})))
    post = Mock()
    assert QtCronoWindow(SimpleNamespace(), post).handle({"alarm": "07:30"}) == {"ok": True}
    assert post.call_args.kwargs["summary"] == "Alarma" and post.call_args.kwargs["body"] == "Son las 07:30"


def test_clic_en_el_chip_del_gato_abre_el_crono(bar):  # noqa: F811
    bar.center.crono = Mock()
    bar.handle(dict(kind="click", target="crono", button=1, rect=[300, 5, 80, 40]))
    bar.center.crono.toggle.assert_called_once_with({"x": 300, "y": 5, "width": 80, "height": 40})


# ── la ventana ──

def test_qml_pestana_de_alarmas(ventana):
    win, crono = ventana.win, ventana.crono
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-tab:alarm"))
    assert crono.mode == "alarm"
    QTest.keyClick(win, Qt.Key.Key_Up)  # las flechas mueven la ruleta de los minutos
    QTest.qWait(300)
    assert crono.alarms.draftMinute == 1
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-alarm-add"))
    assert [item["text"] for item in crono.alarms.items] == ["07:01"]
    QTest.qWait(100)
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-alarm-repeat:07:01"))
    assert crono.alarms.items[0]["repeat"]
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-alarm-on:07:01"))
    assert not crono.alarms.items[0]["on"]
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-alarm-remove:07:01"))
    assert crono.alarms.items == []


def test_qml_la_alarma_abre_la_ventana_y_se_pospone(ventana, muro):
    win, crono = ventana.win, ventana.crono
    _alarma(crono, 7, 30)
    ventana.api._handle_push(Message(op="crono.toggle", payload={}))
    assert not win.isVisible()
    muro.a(7, 30)
    crono.alarms.check()
    assert win.isVisible() and crono.mode == "alarm"
    assert esperar(lambda: win.findChild(QObject, "crono-alarm-ringing").property("visible"))
    QTest.qWait(300)
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-snooze"))
    assert not crono.ringing and crono.alarms.nextText == "07:35"


def test_qml_un_clic_fuera_manda_al_gato_lo_que_cuenta(ventana):
    win, crono = ventana.win, ventana.crono
    vigila = []
    ventana.api._safe_request = lambda op, datos: vigila.append((op, datos["on"])) or {}
    fuera = lambda: ventana.api._handle_push(Message(op="crono.outside", payload={}))
    fuera()  # parado, un clic fuera no la cierra (como siempre)
    assert win.isVisible() and not vigila
    crono.stopwatch.toggle()
    assert vigila == [("crono.watch", True)]
    # Sacar el ratón se lleva el teclado a otra ventana: eso no es un clic.
    otra = QWindow()
    otra.resize(100, 100)
    otra.show()
    otra.requestActivate()
    assert esperar(lambda: not win.isActive())
    QTest.qWait(50)
    assert win.isVisible()
    fuera()
    assert esperar(lambda: not win.isVisible())
    assert not crono.windowVisible and crono.stopwatch.running and vigila[-1] == ("crono.watch", False)
    otra.destroy()


@pytest.mark.parametrize("punto, cierra", [((150, 200), False), ((900, 500), True), ((910, 20), False), (None, False)])
def test_host_solo_un_clic_fuera_de_la_ventana_y_de_la_hora(monkeypatch, punto, cierra):
    monkeypatch.setattr("threading.Thread", lambda **k: SimpleNamespace(start=k["target"]))
    cursor = Mock(return_value=punto)
    monkeypatch.setattr("shell.window_identity.hyprland_cursor_position", cursor)
    monkeypatch.setattr("shell.window_identity.client_rect", lambda titulo: (100, 60, 320, 424))
    server = Mock()
    crono = QtCronoWindow(SimpleNamespace(_server=server, _dispatch_main=lambda f: f(),
                                          _bar_button=lambda vista: (900, 5, 95, 40)), Mock())
    crono.dismiss_outside()
    cursor.assert_not_called()  # sin nada que cerrar, un clic no cuesta nada
    crono.watching = True
    crono.dismiss_outside()
    assert [c.args[0].op for c in server.broadcast.call_args_list] == (["crono.outside"] if cierra else [])


def test_en_la_barra_se_oye_un_solo_reloj_y_escondida_calla(crono, reloj, monkeypatch):
    monkeypatch.setattr("shell.config.CRONO_BAR_CLICKS", True)
    clics = crono._sounds.click
    crono.timer.toggle()
    crono.stopwatch.toggle()
    crono.setBarVisible(True)
    _pasar(crono.stopwatch, reloj, 1)
    clics.assert_not_called()  # cuentan los dos: se oye el de la pestaña abierta
    _pasar(crono.timer, reloj, 1)
    assert clics.call_count == 1
    crono.timer.toggle()
    _pasar(crono.stopwatch, reloj, 2)
    assert clics.call_count == 3
    crono.mode = "alarm"
    _pasar(crono.stopwatch, reloj, 1)
    assert clics.call_count == 4
    crono.setBarVisible(False)
    _pasar(crono.stopwatch, reloj, 1)
    crono.setBarVisible(True)
    monkeypatch.setattr("shell.config.CRONO_BAR_CLICKS", False)
    _pasar(crono.stopwatch, reloj, 1)
    assert clics.call_count == 4


# ── el chip junto al gato ──

_CHIP = b'''
import QtQuick
import "bar"
Item {
    width: 300; height: 40
    property alias chip: chip
    property var sent: []
    Item {
        id: fakeBar
        function send(kind, target, button, rect, extra) { parent.sent = parent.sent.concat([target]) }
        function itemRect(item) { return [1, 2, 3, 4] }
        objectName: "bar"
        property bool onDuty: true
    }
    CronoChip { id: chip; objectName: "chip"; bar: fakeBar }
}
'''


@pytest.fixture
def chip(crono):
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    gui_application()
    configure_icon_theme()
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    componente = QQmlComponent(engine)
    componente.setData(_CHIP, QUrl.fromLocalFile(str(ROOT / "_prueba_chip.qml")))
    raiz = componente.create()
    assert raiz is not None, [e.toString() for e in componente.errors()]
    pieza = raiz.findChild(QObject, "chip")
    pieza.setProperty("crono", crono)
    yield SimpleNamespace(raiz=raiz, pieza=pieza)
    raiz.deleteLater()
    engine.deleteLater()


def _texto(pieza, nombre):
    return pieza.findChild(QObject, nombre).property("text")


def test_chip_solo_mientras_cuenta_con_la_ventana_cerrada(chip, crono, reloj):
    pieza = chip.pieza
    assert not pieza.property("shown")
    crono.stopwatch.toggle()
    assert pieza.property("shown") and crono._bar_visible
    barra = chip.raiz.findChild(QObject, "bar")
    barra.setProperty("onDuty", False)  # escondida tras una ventana a pantalla completa
    assert not crono._bar_visible
    barra.setProperty("onDuty", True)
    _pasar(crono.stopwatch, reloj, 65)
    assert _texto(pieza, "bar-crono-stopwatch") == "01:05"
    crono.timer.setPart(1, 2)
    crono.timer.setPart(2, 0)
    crono.timer.toggle()
    _pasar(crono.timer, reloj, 1)
    assert _texto(pieza, "bar-crono-timer") == "01:59"
    crono.setWindowVisible(True)
    assert not pieza.property("shown") and not crono._bar_visible
    crono.setWindowVisible(False)
    crono.stopwatch.toggle()
    crono.timer.toggle()
    assert not pieza.property("shown")  # en pausa vuelve a la ventana, no al gato


def test_chip_cada_segundo_golpea_los_digitos_que_cambian(chip, crono, reloj):
    crono.stopwatch.toggle()
    digitos = chip.pieza.findChild(QObject, "bar-crono-stopwatch")
    _pasar(crono.stopwatch, reloj, 1)
    minutos, segundos = digitos.property("forces").toVariant()
    assert abs(segundos) == 34 and abs(minutos) == 9
    assert esperar(lambda: abs(digitos.property("wave")) > 0.2)
    assert esperar(lambda: digitos.property("wave") == 0)  # y se queda quieto
    _pasar(crono.stopwatch, reloj, 1)
    assert digitos.property("forces").toVariant()[1] == -segundos  # del otro lado
    chip.raiz.findChild(QObject, "bar").setProperty("onDuty", False)
    _pasar(crono.stopwatch, reloj, 1)
    assert digitos.property("wave") == 0  # escondida no pinta


def test_chip_clic_abre_en_el_reloj_que_cuenta(chip, crono):
    crono.mode = "alarm"
    crono.timer.toggle()
    assert esperar(lambda: chip.pieza.property("width") > 0)
    QMetaObject.invokeMethod(chip.pieza, "open")
    assert crono.mode == "timer" and chip.raiz.property("sent").toVariant() == ["crono"]
