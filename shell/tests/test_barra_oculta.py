"""Detrás de una pantalla completa la barra no gasta nada, y al volver está al día."""
import threading
import time
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import QObject
from PyQt6.QtTest import QTest

from shell.eventbus import EventBus
from shell.models import MediaSnapshot
from shell.servicios.audio.audio_visualizer import AudioVisualizerService
from shell.servicios.descargas.servicio import DescargasService
from shell.servicios.teclado.actividad import KEY_RESET, KEYBOARD_ACTIVITY, KeyboardActivityService
from shell.tests.test_entrada_barra import _publicar, barra  # noqa: F401
from shell.tests.test_qt_bar import _sent, bar  # noqa: F401


def _esperar(condicion, segundos=3):
    limite = time.monotonic() + segundos
    while not condicion() and time.monotonic() < limite:
        time.sleep(0.01)
    return condicion()


# ------------------------------------------------------------ quién manda

@pytest.fixture
def servicios(bar):  # noqa: F811
    bar.shell.keyboard_activity = Mock()
    bar.center._theme_payload = lambda: {}
    return [bar.shell.keyboard_activity, bar.shell.audio_visualizer, bar.shell.stats_controller]


def test_oculta_para_todo_y_al_volver_llega_entera(bar, servicios):  # noqa: F811
    bar.publish()
    _sent(bar)
    assert not any(s.pause.called for s in servicios)
    bar.set_retract(bar.height, keep_zone=True, slide_ms=260)
    assert all(s.pause.call_args.args == (True,) for s in servicios)
    bar.shell.keyboard_cat.quieto.assert_called_with(True)
    (op, payload), = _sent(bar)
    assert op == "bar.state" and payload["hidden"] and payload["retract"] == bar.height
    # Lo que pase mientras tanto no rehace ni envía nada.
    entera, bar.snapshot = bar.snapshot, Mock(side_effect=AssertionError)
    bar.shell.notification_service.unread_count = 7
    bar.publish()
    assert _sent(bar) == []
    bar.snapshot = entera
    bar.set_retract(0, keep_zone=True, slide_ms=260)
    (op, payload), = _sent(bar)
    assert op == "bar.state" and not payload["hidden"] and payload["retract"] == 0
    assert payload["sound"]["unread"] == 7
    assert all([c.args for c in s.pause.call_args_list] == [(True,), (False,)] for s in servicios)
    bar.shell.keyboard_cat.quieto.assert_called_with(False)


def test_una_ventana_flotante_que_la_empuja_no_es_estar_oculta(bar, servicios):  # noqa: F811
    bar.publish()
    bar.set_retract(bar.height, keep_zone=False, slide_ms=120)
    assert not bar.hidden and not any(s.pause.called for s in servicios)


def test_oculta_sigue_oyendo_si_bailan_los_gatos_de_las_orbitas(bar, servicios, monkeypatch):  # noqa: F811
    sonido = bar.shell.audio_visualizer
    bar.center.orbit = Mock(visible=True)
    bar.music_for_cats = lambda: True
    bar.shell.hyprland.monitor_has_fullscreen.return_value = True
    bar.publish()
    assert bar.shell.stats_controller.pause.call_args.args == (True,) and not sonido.pause.called
    sonido.request_levels.assert_called_with(True)
    bar.center.orbit.dance.assert_called_with(True)
    bar.center.orbit.visible = False
    bar.publish()
    sonido.pause.assert_called_once_with(True)
    sonido.request_levels.assert_called_with(False)


def test_oculta_el_dock_sigue_al_dia(bar, monkeypatch):  # noqa: F811
    monkeypatch.setattr("shell.config.APP_DOCK_ENABLED", True)
    bar.shell.hyprland.monitor_has_fullscreen.return_value = True
    bar.shell.hyprland.workspace_name_on.return_value = "1"
    bar.publish()
    _sent(bar)
    bar.dock.apps = lambda *_a: [{"id": "zen"}]
    bar.publish()
    (op, payload), = _sent(bar)
    assert op == "bar.live" and payload["dock"]["apps"] == [{"id": "zen"}]


# ------------------------------------------------------------ la barra (QML)

def test_quieta_solo_cuando_ya_se_fue_y_despierta_antes_de_verse(barra):  # noqa: F811
    win, api = barra
    _publicar(api, animations=False)
    fondo = win.findChild(QObject, "bar-theme-surface")
    assert not win.property("away") and not fondo.property("still")
    _publicar(api, animations=False, hidden=True, retract=52, retract_ms=120, retract_keep_zone=True)
    assert not win.property("away")  # aún se está yendo
    QTest.qWait(300)
    assert win.property("away") and fondo.property("still") and not fondo.needs_tick()
    _publicar(api, animations=False, hidden=False, retract=0, retract_ms=120, retract_keep_zone=True)
    assert win.property("retractShown") > 45  # todavía fuera de la vista
    assert not win.property("away") and not fondo.property("still")


# ------------------------------------------------------------ cada servicio

def test_el_teclado_se_cierra_y_se_vuelve_a_abrir():
    bus, avisos = EventBus(), []
    bus.subscribe(KEYBOARD_ACTIVITY, avisos.append)
    servicio = KeyboardActivityService(bus)
    servicio._run = lambda: servicio._stop_event.wait(5)
    servicio.start()
    servicio.pause(True)
    assert servicio._thread is None
    assert _esperar(lambda: avisos == [{"kind": KEY_RESET, "code": -1}])
    servicio.start()  # un ajuste cambiado mientras tanto no lo despierta
    assert servicio._thread is None
    servicio.pause(False)
    assert servicio._thread.is_alive()
    servicio.pause(True)
    servicio.close()  # apagado estando oculta: al volver sigue apagado
    servicio.pause(False)
    assert servicio._thread is None


def test_el_espectro_deja_de_capturar_y_sigue_por_donde_iba(monkeypatch):
    monkeypatch.setattr("shell.config.AUDIO_VISUALIZER_ENABLED", True)
    monkeypatch.setattr("shell.servicios.audio.audio_visualizer.visualizer_should_sample", lambda _m: True)
    visual = AudioVisualizerService(EventBus(), Mock(snapshot=MediaSnapshot.empty()), Mock())
    visual._monitor_target = "sink"
    procesos = []

    def capturar():
        if visual._pwcat_process is None:
            visual._pwcat_process = Mock(stdout=None)
            procesos.append(visual._pwcat_process)
    monkeypatch.setattr(visual, "_ensure_pwcat_process", capturar)
    visual.start()
    assert _esperar(lambda: procesos)
    visual.pause(True)
    assert _esperar(lambda: not visual._sampler_thread.is_alive() and visual._pwcat_process is None)
    procesos[0].terminate.assert_called()
    foto = visual.snapshot
    visual._sync_sampling(force=True)  # cambia la canción sin que nadie la vea
    assert not visual._sampler_enabled and visual.snapshot is foto
    for oculta in (False, True, False):  # entrar y salir deprisa: vale lo último
        visual.pause(oculta)
    assert _esperar(lambda: visual._sampler_enabled and visual._sampler_thread.is_alive() and len(procesos) > 1)
    visual.close()


def test_las_descargas_no_se_sondean_y_al_volver_enseguida():
    fuente = Mock(sondear=Mock(return_value=[]))
    servicio = DescargasService(EventBus(), fuentes=[fuente], launcher=Mock(sondear=Mock(return_value=[])))
    servicio.pause(True)
    servicio.start()
    try:
        time.sleep(0.15)
        fuente.sondear.assert_not_called()
        servicio.pause(False)
        assert _esperar(lambda: fuente.sondear.called, 1)
    finally:
        servicio.close()
    assert not any(h.name == "jugoo-descargas" for h in threading.enumerate())


def test_las_estadisticas_descansan_salvo_con_su_ventana_abierta(monkeypatch):
    from shell.controllers import stats as modulo
    monkeypatch.setattr(modulo.GLib, "timeout_add_seconds", lambda *_a: 0)
    lector = Mock()
    control = modulo.StatsController(lector, object(), object())
    abierta = NS(visible=False)
    control._popup = NS(is_visible=lambda: abierta.visible, get=Mock, maybe=None)
    control._refresh_applications = Mock()
    lector.read.reset_mock()
    control.pause(True)
    assert control._refresh() and not lector.read.called
    abierta.visible = True
    control._refresh()
    assert lector.read.call_count == 1
    control.pause(False)  # al volver, una lectura fresca
    assert lector.read.call_count == 2
