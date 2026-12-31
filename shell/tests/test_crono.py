"""Cronómetro y temporizador: el motor, la ventana y el clic derecho en la hora."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QPoint, QPointF, QUrl, Qt
from PyQt6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PyQt6.QtTest import QTest

from shell.qt.bridge.protocol import BridgeError, Message, decode_line, encode_message
from shell.qt.host.crono import QtCronoWindow, duration_text
from shell.qt.runtime.api import CenterApi
from shell.qt.runtime.crono import Alarmas, Contador, CronoApi
from shell.servicios.audio import chasquido
from shell.tests.qt_support import esperar, gui_application
from shell.tests.test_qt_bar import bar  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[1] / "qt" / "qml"


class Reloj:
    ms = 1000

    def __call__(self):
        return self.ms


def _pasar(contador, reloj, segundos):
    """Avanza de segundo en segundo, como hace el QTimer."""
    for _ in range(segundos):
        reloj.ms += 1000
        contador._advance()


@pytest.fixture
def reloj():
    gui_application()
    return Reloj()


@pytest.fixture
def crono(reloj, tmp_path):
    # Las alarmas, en un archivo de la prueba: nunca en ~/.local/share.
    api = CronoApi(sounds=Mock(), on_finished=Mock(), now=reloj, focus=Mock(),
                   alarms=Alarmas(path=tmp_path / "alarmas.json"))
    yield api
    api.close()


def test_temporizador_cuenta_pausa_y_termina_una_vez(reloj):
    contador = Contador(down=True, now=reloj)
    golpes, finales = Mock(), Mock()
    contador.ticked.connect(golpes)
    contador.finished.connect(finales)
    contador.setPart(1, 0)
    contador.setPart(2, 3)
    assert (contador.seconds, contador.total, contador.pristine) == (3, 3, True)
    contador.toggle()
    reloj.ms += 400
    contador._advance()
    assert contador.seconds == 3 and not golpes.called  # el primer segundo se ve entero
    contador.toggle()
    reloj.ms += 60_000
    assert contador.seconds == 3 and not contador.running
    contador.toggle()
    reloj.ms += 600
    contador._advance()
    assert contador.seconds == 2 and golpes.call_count == 1
    _pasar(contador, reloj, 2)
    assert contador.seconds == 0 and not contador.running
    finales.assert_called_once()
    contador.toggle()  # otra vez el mismo tiempo
    assert contador.running and contador.seconds == 3


def test_tras_suspender_el_equipo_el_tiempo_ha_pasado(reloj):
    contador = Contador(down=False, now=reloj)
    contador.toggle()
    reloj.ms += 3_725_400
    contador._advance()
    assert contador.seconds == 3725
    contador.toggle()
    assert contador.hundredths == 40
    contador.reset()
    assert contador.seconds == 0 and contador.pristine


def test_editar_en_marcha_espera_y_sigue_y_a_cero_no_suena(reloj):
    contador = Contador(down=True, now=reloj)
    finales = Mock()
    contador.finished.connect(finales)
    contador.toggle()
    contador.hold()
    contador.setPart(1, 0)
    reloj.ms += 10_000
    contador._advance()
    assert contador.running and contador.seconds == 0  # escribiendo: ni avanza ni termina
    contador.setPart(1, 7)
    contador.release()
    _pasar(contador, reloj, 1)
    assert contador.seconds == 419 and contador.total == 420
    contador.hold()
    contador.setPart(1, 0)
    contador.setPart(2, 0)
    contador.release()
    assert not contador.running and not finales.called


def test_solo_suena_el_que_se_ve_y_la_alarma_se_corta(crono, reloj):
    timer = crono.counter
    timer.setPart(1, 0)
    timer.setPart(2, 3)
    timer.toggle()
    _pasar(timer, reloj, 1)
    crono._sounds.click.assert_not_called()  # ni ventana ni barra: en silencio
    crono.setWindowVisible(True)
    _pasar(timer, reloj, 1)
    crono._sounds.click.assert_called_once_with(1)
    crono.mode = "stopwatch"
    _pasar(timer, reloj, 1)
    crono._sounds.click.assert_called_once()
    assert crono.ringing and crono.mode == "timer"
    crono._sounds.bell.assert_called_once()
    crono._on_finished.assert_called_once_with(3)
    timer.reset()
    assert not crono.ringing and not crono._bell.isActive()


def test_un_solo_canal_de_audio_y_sin_servidor_no_falla(capsys):
    canal = Mock()
    abrir = Mock(return_value=canal)
    sonidos = chasquido.Sonidos(open_stream=abrir)
    sonidos.click(1)
    sonidos.click(2)
    sonidos.close()
    abrir.assert_called_once()
    assert canal.write.call_count == 2 and canal.close.called
    assert canal.write.call_args_list[0] != canal.write.call_args_list[1]  # tic y tac
    mudo = chasquido.Sonidos(open_stream=Mock(side_effect=OSError("no hay")))
    mudo.click(1)
    mudo.click(2)
    mudo.close()
    assert capsys.readouterr().out.count("sin sonido") == 1


def test_clic_derecho_en_la_hora_abre_el_crono_y_el_izquierdo_el_calendario(bar):  # noqa: F811
    bar.center.crono = Mock()
    bar.handle(dict(kind="click", target="clock", button=3, rect=[900, 5, 95, 40]))
    bar.center.crono.toggle.assert_called_once_with({"x": 900, "y": 5, "width": 95, "height": 40})
    bar.shell.calendar_controller.toggle_popup.assert_not_called()
    bar.handle(dict(kind="click", target="clock", button=1, rect=[900, 5, 95, 40]))
    bar.shell.calendar_controller.toggle_popup.assert_called_once()
    bar.center.crono.toggle.assert_called_once()


def test_host_coloca_la_ventana_antes_de_mostrarla_y_avisa_al_terminar(monkeypatch):
    pasos = []
    monkeypatch.setattr("shell.popup_spawn.publish_absolute_spawn", lambda **k: pasos.append(k["title"]))
    monkeypatch.setattr("shell.qt.host.panel_geometry.place_control_panel",
                        lambda *a, **k: ({}, dict(x=10, y=60, width=320, height=424)))
    host = SimpleNamespace(_server=SimpleNamespace(broadcast=lambda m: pasos.append(m.op)))
    post = Mock()
    ventana = QtCronoWindow(host, post)
    ventana.toggle({"x": 1})
    assert pasos == ["Jugoo Qt Crono — Jugoo Qt Center", "crono.toggle"]
    assert ventana.handle({"seconds": 3661}) == {"ok": True}
    assert post.call_args.kwargs["body"] == "Temporizador de 1 h 1 min 1 s"
    assert duration_text(300) == "5 min"
    dicho = Mock(side_effect=[object(), None])
    ventana.speak = dicho
    ventana.handle({"alarm": "7:00"}), ventana.handle({"alarm": "7:05"})  # la segunda no la pudo decir
    assert dicho.call_args_list[0].args == ("alarma", {"que": "7:00"}) and post.call_count == 2


@pytest.mark.parametrize("segundos", [-1, "5", True, 360000])
def test_protocolo_rechaza_duraciones_invalidas(segundos):
    with pytest.raises(BridgeError):
        decode_line(encode_message(Message(op="crono.finished", payload={"seconds": segundos})))


@pytest.fixture
def ventana(crono, reloj):
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    app = gui_application()
    configure_icon_theme()
    api = CenterApi()
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CenterApi", api)
    qmlRegisterSingletonInstance("Jugoo.Center", 1, 0, "CronoApi", crono)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(ROOT))
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    warnings = []
    engine.warnings.connect(lambda items: warnings.extend(item.toString() for item in items))
    engine.load(QUrl.fromLocalFile(str(ROOT / "CronoWindow.qml")))
    assert engine.rootObjects(), warnings
    win = engine.rootObjects()[0]
    api._handle_push(Message(op="crono.toggle", payload={}))
    QTest.qWaitForWindowActive(win)
    salida = win.findChild(QObject, "emerge")
    assert esperar(lambda: not salida.property("busy"), 3000)
    yield SimpleNamespace(win=win, api=api, crono=crono, reloj=reloj)
    assert not warnings, warnings
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def _centro(win, nombre):
    # findChild no ve lo que crea un Repeater: se busca por el árbol visual.
    pendientes = [win.contentItem()]
    while (item := pendientes.pop()).objectName() != nombre:
        pendientes += item.childItems()
    return item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()


def _teclas(win, texto):
    for letra in texto:
        QTest.keyClick(win, letra)


def _guardar(win, nombre):
    carpeta = os.environ.get("JUGOO_CAPTURAS")
    if carpeta:
        assert win.grabWindow().save(str(Path(carpeta) / nombre))


def test_qml_solo_se_cierra_a_proposito(ventana):
    win = ventana.win
    assert win.isVisible()
    # Un clic fuera, en otro panel o en el escritorio, llega como un «hide».
    ventana.api._handle_push(Message(op="hide", payload={"immediate": True}))
    assert win.isVisible()
    ventana.api._handle_push(Message(op="crono.toggle", payload={}))
    assert not win.isVisible() and not ventana.crono._window_visible
    ventana.api._handle_push(Message(op="crono.toggle", payload={}))
    assert win.isVisible()
    assert esperar(lambda: not win.findChild(QObject, "emerge").property("busy"))
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-close"))
    assert not win.isVisible()


def test_qml_abierta_y_parada_no_repinta_el_fondo(ventana):
    from shell.qt.runtime import theme_background
    theme_background._clock.sync()
    assert not theme_background._clock.timer.isActive()


def test_qml_teclado(ventana):
    win, timer = ventana.win, ventana.crono.counter
    _teclas(win, "12")  # empieza en los minutos y pasa solo a los segundos
    assert timer.seconds == 720 and win.property("part") == 2
    _teclas(win, "7")   # no hay segundo 7x: queda 07
    assert timer.seconds == 727
    QTest.keyClick(win, Qt.Key.Key_Left)
    QTest.keyClick(win, Qt.Key.Key_Left)
    QTest.keyClick(win, Qt.Key.Key_Up)
    QTest.qWait(300)
    assert timer.seconds == 3600 + 727
    QTest.keyClick(win, Qt.Key.Key_Backspace)
    assert timer.seconds == 727
    _guardar(win, "quieto.png")
    QTest.keyClick(win, Qt.Key.Key_Space)
    assert timer.running
    _pasar(timer, ventana.reloj, 300)
    QTest.qWait(90)
    assert abs(win.findChild(QObject, "crono-seconds").property("angle")) > 1  # se balancea
    _guardar(win, "balanceo.png")
    QTest.qWait(1000)
    assert abs(win.findChild(QObject, "crono-seconds").property("angle")) < 0.1
    QTest.keyClick(win, Qt.Key.Key_R)
    assert timer.seconds == 727 and not timer.running


def test_qml_arrastrar_como_una_ruleta(ventana):
    win, timer = ventana.win, ventana.crono.counter
    ruleta = win.findChild(QObject, "crono-minutes")
    fila = ruleta.property("rowHeight")
    inicio = _centro(win, "crono-minutes")
    izquierdo = Qt.MouseButton.LeftButton
    timer.toggle()
    _pasar(timer, ventana.reloj, 1)
    assert timer.seconds == 299
    QTest.mousePress(win, izquierdo, pos=inicio)
    for paso in range(1, 16):
        QTest.mouseMove(win, inicio - QPoint(0, 6 + round(paso * fila * 3 / 15)))
        QTest.qWait(8)
    _guardar(win, "ruleta.png")
    assert timer.seconds == 7 * 60 + 59 and timer.running  # hacia arriba suma; los segundos no cambian
    assert ventana.crono._sounds.detent.call_count == 3
    ventana.reloj.ms += 5000
    assert timer.seconds == 479  # mientras se arrastra, el tiempo espera
    QTest.qWait(120)  # soltar parado: sin impulso
    QTest.mouseRelease(win, izquierdo, pos=inicio - QPoint(0, 6 + fila * 3))
    QTest.qWait(500)
    assert timer.seconds == 479 and not ruleta.property("turning")
    _pasar(timer, ventana.reloj, 1)
    assert timer.seconds == 478
    # Hacia abajo resta y da la vuelta: 07 → 58.
    QTest.mousePress(win, izquierdo, pos=inicio)
    for paso in range(1, 41):
        QTest.mouseMove(win, inicio + QPoint(0, 6 + round(paso * fila * 9 / 40)))
        QTest.qWait(3)
    QTest.qWait(120)
    QTest.mouseRelease(win, izquierdo, pos=inicio + QPoint(0, 6 + fila * 9))
    QTest.qWait(500)
    assert timer.seconds // 60 == 58


def test_qml_cronometro_y_alarma(ventana):
    win, crono = ventana.win, ventana.crono
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-tab:stopwatch"))
    assert crono.mode == "stopwatch"
    reloj = crono.counter
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-toggle"))
    _pasar(reloj, ventana.reloj, 83)
    ventana.reloj.ms += 470
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-toggle"))
    assert reloj.seconds == 83 and win.findChild(QObject, "crono-hundredths").property("text") == ",47 s"
    QTest.qWait(1000)
    _guardar(win, "cronometro.png")
    # Con la ventana cerrada, el temporizador la vuelve a abrir al terminar.
    timer = crono._counters["timer"]
    timer.setPart(1, 0)
    timer.setPart(2, 2)
    timer.toggle()
    ventana.api._handle_push(Message(op="crono.toggle", payload={}))
    assert not win.isVisible()
    _pasar(timer, ventana.reloj, 2)
    assert win.isVisible() and crono.ringing and crono.mode == "timer"
    QTest.qWait(400)
    _guardar(win, "alarma.png")
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, pos=_centro(win, "crono-toggle"))
    assert not crono.ringing and timer.seconds == 2 and not timer.running


def test_la_regla_de_hyprland_la_fija_y_no_roba_el_teclado():
    reglas = (ROOT.parents[2] / "packaging/hyprland/jugoo_windowrules.lua").read_text()
    regla = reglas.split('name = "SHELL-QT-CRONO"')[1].split("})")[0]
    assert "pin = true" in regla and "no_initial_focus = true" in regla
