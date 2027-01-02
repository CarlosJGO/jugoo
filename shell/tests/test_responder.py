"""El globo se va solo y lo que preguntó se contesta escribiendo."""
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest

from shell.controllers.ai_prompt import AiPromptController
from shell.eventbus import EventBus
from shell.qt.bridge.protocol import Message
from shell.qt.host import toasts
from shell.qt.host.assistant import QtAssistant
from shell.qt.host.popups import QtAskPopup
from shell.servicios.notificaciones.notifications import (
    NOTIFICATION_ACTION_INVOKED, NOTIFICATION_RECEIVED, NotificationService)
from shell.servicios.notificaciones.respuestas import elegir
from shell.tests.test_qt_ia import _foto, ventana  # noqa: F401  (fixture)

RECORDATORIO = (("default", "Hecho"), ("mas-tarde", "15 min más"))
INSISTE = (*RECORDATORIO, ("terminar", "Deja de avisarme"))
ARCHIVOS = (("0", "README.md · jugoo"), ("1", "README.md · aidycos"), ("2", "Contrato de arriendo · Chambas"))


@pytest.mark.parametrize("dicho, acciones, clave", [
    ("Hecho", RECORDATORIO, "default"), ("hech", RECORDATORIO, "default"), ("¡Sí!", RECORDATORIO, "default"),
    ("ya lo hice", RECORDATORIO, "default"), ("luego", RECORDATORIO, "mas-tarde"), ("no", RECORDATORIO, "mas-tarde"),
    ("15", RECORDATORIO, "mas-tarde"), ("en una hora", (("hecha", "Ya la hice"), ("luego", "En una hora")), "luego"),
    ("ábrelo", (("0", "Abrir"), ("carpeta", "Ver en su carpeta")), "0"), ("la carpeta", (("0", "Abrir"), ("carpeta", "Ver en su carpeta")), "carpeta"),
    ("luego", (("0", "Abrir"), ("carpeta", "Ver en su carpeta")), ""),
    ("sí", INSISTE, "default"), ("no", INSISTE, "mas-tarde"), ("luego", INSISTE, "mas-tarde"), ("deja de avisarme", INSISTE, "terminar"), ("ya me pagó", INSISTE, ""),
    ("el de aidycos", ARCHIVOS, "1"), ("la segunda", ARCHIVOS, "1"), ("3", ARCHIVOS, "2"), ("el último", ARCHIVOS, "2"),
    ("readme", ARCHIVOS, ""), ("sí", ARCHIVOS, ""), ("4", ARCHIVOS, ""),
    ("recuérdame en 20 comer", RECORDATORIO, ""), ("un chiste", RECORDATORIO, ""), ("abre descargas", ARCHIVOS, ""), ("?", RECORDATORIO, ""),
])
def test_que_boton_quiso_decir(dicho, acciones, clave):
    assert elegir(dicho, [NS(key=k, label=e) for k, e in acciones]) == clave


@pytest.fixture
def m(monkeypatch):
    """El servicio de avisos de verdad, con su globo y su caja, y relojes de mentira."""
    relojes = {}
    monkeypatch.setattr(toasts.GLib, "timeout_add", lambda ms, f: relojes.setdefault(len(relojes) + 1, (ms, f)) and len(relojes))
    monkeypatch.setattr(toasts.GLib, "source_remove", lambda n: relojes.__setitem__(n, None))
    monkeypatch.setattr("shell.config.TASK_WATCHER_AI_ENABLED", False)
    bus = EventBus()
    avisos = NotificationService(bus)
    monkeypatch.setattr(avisos, "_schedule_expiration", lambda _s: None)
    globo = QtAssistant(NS(qt_center=None), avisos)
    contestado = []
    bus.subscribe(NOTIFICATION_RECEIVED, globo.present)
    bus.subscribe(NOTIFICATION_ACTION_INVOKED, contestado.append)
    bus.subscribe(NOTIFICATION_ACTION_INVOKED, globo.answered)
    skill = NS(pedir=Mock(return_value=(False, None)), no_entendida=Mock())
    caja = AiPromptController(Mock(), avisos, close_other_overlays=Mock(), reminders=skill, assistant=globo)

    def pasa():
        ms, irse = next(r for r in relojes.values() if r)
        relojes.clear(); irse()
        return ms
    return NS(avisos=avisos, globo=globo, caja=caja, skill=skill, contestado=contestado, pasa=pasa, bus=bus)


def test_todos_los_globos_se_van_solos_y_la_pregunta_queda(m):
    aviso = m.avisos.post_assistant(body="¡Hora de comer!", urgency=2, expire_timeout_ms=0, actions=RECORDATORIO)
    assert m.pasa() == 15_000 and not m.globo.speaking
    pregunta = m.globo.question()
    assert pregunta == {"id": str(aviso.id), "text": "¡Hora de comer!", "options": ["Hecho", "15 min más"]}
    m.avisos.post_assistant(body="Apuntado.", actions=(("deshacer", "Deshacer"),))
    assert m.pasa() == 6000 and m.globo.question() == pregunta  # un botón solo no espera respuesta
    m.avisos.post_assistant(body="a" * 5000, expire_timeout_ms=120_000)
    assert m.pasa() == 60_000
    assert m.caja.ask("ya lo hice", pregunta["id"]) is None
    assert m.contestado == [(aviso.id, "default")] and m.globo.question() is None


def test_contestar_escribiendo_quita_el_globo_y_lo_demas_sigue_valiendo(m):
    uno = m.avisos.post_assistant(body="Uno", expire_timeout_ms=0, actions=RECORDATORIO)
    dos = m.avisos.post_assistant(body="Dos", expire_timeout_ms=0, actions=RECORDATORIO)
    assert m.globo.question()["text"] == "Dos"
    assert "Elige una" in m.caja.ask("gato", str(dos.id)) and not m.skill.no_entendida.called
    m.skill.pedir.return_value = (True, "¿Te lo recuerdo a las 3?")
    assert m.caja.ask("en 20 llega el domicilio", str(dos.id)).startswith("¿Te lo")
    m.skill.pedir.return_value = (True, None)
    assert m.caja.ask("sí", str(dos.id)) is None and not m.contestado  # ese «sí» era para la caja
    assert m.caja.ask("luego", str(dos.id)) is None and m.contestado == [(dos.id, "mas-tarde")] and not m.globo.speaking
    assert m.globo.question()["text"] == "Uno"  # queda la de antes
    m.avisos.invoke_action(uno.id, "default")  # desde el historial
    assert m.globo.question() is None


def test_la_que_caduca_o_se_borra_ya_no_espera(m):
    for quitar in (m.avisos.expire, m.avisos.dismiss):
        aviso = m.avisos.post_assistant(body="¿Cuál?", actions=ARCHIVOS)
        assert m.globo.question()
        quitar(aviso.id)
        assert m.globo.question() is None


def test_lo_que_dice_al_pulsar_un_boton_no_se_borra(m):
    m.bus.subscribe(NOTIFICATION_ACTION_INVOKED, lambda p: m.avisos.post_assistant(body="¡Una menos!") if p[1] == "default" else None)
    aviso = m.avisos.post_assistant(body="Uno", actions=RECORDATORIO)
    m.globo.handle_event({"id": aviso.id, "kind": "action", "action": "default"})
    assert m.globo.payload()["text"] == "¡Una menos!" and m.globo.question() is None


def test_la_caja_sugiere_la_respuesta(ventana):  # noqa: F811
    api, win = ventana("AskWindow")
    pregunta = {"id": "7", "text": "¡Hora de sacar la ropa!", "options": ["Hecho", "15 min más"]}
    abrir = Message(op="show", payload={"view": "ask", "anchor": {"popup_width": 520, "popup_height": 380, "popup_max_height": 380}})
    api._apply_popup({"view": "ask", "session": 4, "question": pregunta})
    api._handle_push(abrir)
    QTest.qWait(600)
    entrada, fantasma = win.findChild(QQuickItem, "ask-entry"), win.findChild(QQuickItem, "ask-suggestion")
    assert win.findChild(QQuickItem, "ask-question").property("text") == pregunta["text"] and entrada.hasActiveFocus()
    assert fantasma.property("text") == "Hecho" and not entrada.property("placeholderText")
    _foto(win, "responder")
    QTest.keyClick(win, Qt.Key.Key_Down)
    assert fantasma.property("text") == "15 min más"
    QTest.keyClick(win, Qt.Key.Key_H)
    assert fantasma.property("text") == "echo"
    _foto(win, "responder-escribiendo")
    QTest.keyClick(win, Qt.Key.Key_Right)
    assert entrada.property("text") == "Hecho" and fantasma.property("text") == ""
    QTest.keyClick(win, Qt.Key.Key_Return)
    assert api.pedidos[-1] == ("popup.action", {"text": "Hecho", "id": "7", "view": "ask", "kind": "send", "session": 4})
    alto = win.height()
    # Contestada, la caja vuelve a ser la de siempre.
    api._apply_popup({"view": "ask", "session": 5, "question": None})
    entrada.setProperty("text", "")
    QTest.qWait(500)
    assert win.height() < alto and entrada.property("placeholderText") and fantasma.property("text") == ""
    api._apply_popup({"view": "ask", "session": 6, "question": {"id": "8", "text": "¿Cuál de estos?", "options": [
        "README.md · jugoo", "README.md · aidycos", "Contrato de arriendo de la…o 2.docx · Chambas reales", "a.md · b", "c.md · d"]}})
    QTest.qWait(500)
    _foto(win, "responder-lista")
    assert win.height() <= 380


def test_la_caja_lleva_la_pregunta_del_globo(m):
    host = NS(_show_generation=1, showing=lambda _v: True, hide=Mock())
    popup = QtAskPopup(host, m.caja.ask, m.globo.question)
    assert popup.state()["question"] is None
    aviso = m.avisos.post_assistant(body="Uno", expire_timeout_ms=0, actions=RECORDATORIO)
    assert popup.state()["question"]["id"] == str(aviso.id)
    assert popup.handle({"session": 1, "kind": "send", "text": "hecho", "id": str(aviso.id)})["ok"] and m.contestado
