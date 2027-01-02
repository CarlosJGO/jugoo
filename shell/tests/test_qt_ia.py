"""Preguntar a la IA y la mascota hablando, en Qt."""
import os
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QObject, QPoint, QPointF, Qt, QUrl
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest

from shell.controllers.ai_prompt import AiPromptController
from shell.models import ASSISTANT_SOURCE_AI, NOTIFICATION_KIND_ASSISTANT, NotificationAction, NotificationSnapshot
from shell.qt.bridge.protocol import Message, decode_line, encode_message
from shell.qt.host import toasts
from shell.qt.host.assistant import QtAssistant
from shell.qt.host.popups import QtAskPopup
from shell.qt.runtime.api import CenterApi
from shell.tests.test_qt_weather import _engine


@pytest.fixture
def host():
    host = SimpleNamespace(_show_generation=4, view="ask", bar=SimpleNamespace(monitor_geometry=(1920, 0, 1000, 800)))
    host.showing = lambda view: host.view == view
    host.hide = Mock(side_effect=lambda: setattr(host, "view", ""))
    host.toggle = Mock(side_effect=lambda view: setattr(host, "view", view))
    return host


@pytest.fixture
def ia(host, monkeypatch):
    """El controlador sin hilos: la pregunta se queda «pensando» hasta que se diga."""
    hilo = Mock()
    monkeypatch.setattr("shell.controllers.ai_prompt.threading.Thread", hilo)
    control = AiPromptController(SimpleNamespace(qt_center=host), Mock(), close_other_overlays=Mock())
    control.hilo = hilo
    return control


def _enviar(popup, texto):
    mensaje = Message(op="popup.action", payload={"view": "ask", "kind": "send", "session": 4, "text": texto})
    return popup.handle(dict(decode_line(encode_message(mensaje)).payload))


def test_ask_sends_once_and_says_when_it_is_still_thinking(host, ia):
    popup = QtAskPopup(host, ia.ask)
    assert not _enviar(popup, "   ")["ok"]
    assert _enviar(popup, " ¿Qué hora es? ")["ok"]
    host.hide.assert_called_once()
    assert ia.hilo.call_args.kwargs["args"] == ("¿Qué hora es?",)
    host.view = "ask"
    respuesta = _enviar(popup, "¿Y mañana?")
    assert not respuesta["ok"] and "pensando" in respuesta["error"]  # y no se cierra: no se pierde lo escrito
    host.hide.assert_called_once()
    ia._clear_busy()
    assert _enviar(popup, "¿Y mañana?")["ok"]


def test_the_action_opens_and_closes_it(host, ia):
    host.view = ""
    ia.toggle()
    ia._close_other_overlays.assert_called_once()
    host.toggle.assert_called_once_with(view="ask")
    ia.close()
    ia.close()
    host.hide.assert_called_once()


def test_ask_goes_centered_under_the_bar(host, monkeypatch):
    from shell import config
    monkeypatch.setattr("shell.window_identity.monitor_containing_point", lambda *_a: None)
    sitio = QtAskPopup(host, Mock()).place(None)
    assert sitio["popup_x"] + sitio["popup_width"] / 2 == 1920 + 500 and sitio["popup_y"] == config.AI_PROMPT_TOP_MARGIN


def _aviso(numero, texto="Hola", **mas):
    return NotificationSnapshot(**{**dict(id=numero, app_name="Jugoo", app_icon="", summary="Jugoo", body=texto,
                                          actions=(), urgency=1, timestamp=0.0, expire_timeout_ms=-1,
                                          kind=NOTIFICATION_KIND_ASSISTANT, source=ASSISTANT_SOURCE_AI), **mas})


@pytest.fixture
def habla(monkeypatch):
    relojes = {}
    monkeypatch.setattr(toasts.GLib, "timeout_add", lambda ms, f: relojes.setdefault(len(relojes) + 1, f) and len(relojes))
    monkeypatch.setattr(toasts.GLib, "source_remove", lambda n: relojes.__setitem__(n, None))
    servicio = Mock(resolve_display_timeout_ms=Mock(return_value=5000))
    servicio.get = lambda numero: _aviso(numero)
    centro = SimpleNamespace(publish_assistant=Mock())
    return SimpleNamespace(a=QtAssistant(SimpleNamespace(qt_center=centro), servicio), servicio=servicio, centro=centro,
                           vivos=lambda: [f for f in relojes.values() if f])


def test_assistant_waits_while_the_pointer_is_over_it(habla):
    habla.a.present(_aviso(1, "Hola", meta="te responde"))
    datos = habla.a.payload()
    assert datos["visible"] and datos["text"] == "Hola" and datos["subtitle"] == ""
    assert len(habla.vivos()) == 1
    assert habla.a.handle_event({"id": 1, "kind": "hover", "inside": True}) and not habla.vivos()
    habla.a.handle_event({"id": 1, "kind": "hover", "inside": False})
    habla.vivos()[0]()
    habla.servicio.expire.assert_called_once_with(1)
    assert habla.centro.publish_assistant.call_args.args[0] == {"visible": False}
    assert not habla.a.handle_event({"id": 1, "kind": "close"})  # es de los avisos normales


def test_assistant_shows_one_at_a_time_and_a_click_reads_it(habla):
    habla.a.present(_aviso(1))
    habla.a.present(_aviso(2, meta="Buenos días"))
    habla.servicio.expire.assert_called_once_with(1)
    assert habla.a.payload()["id"] == 2 and habla.a.payload()["subtitle"] == "Buenos días"
    habla.a.handle_event({"id": 2, "kind": "close"})
    habla.servicio.mark_read.assert_called_once_with(2)
    habla.a.present(_aviso(3))
    habla.a.clear()  # al abrir el historial: se oculta sin darlo por leído
    habla.servicio.mark_read.assert_called_once()
    habla.servicio.expire.assert_called_once()
    assert habla.a.payload() == {"visible": False} and not habla.vivos()


@pytest.fixture
def ventana(tmp_path):
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.tests.qt_support import gui_application
    app = gui_application()
    configure_icon_theme()
    api = CenterApi()
    api.pedidos = []
    api._safe_request = lambda op, payload: api.pedidos.append((op, payload)) or {"ok": True}
    engine, avisos, root = _engine(api, tmp_path)
    if engine.imageProvider("themeIcon") is None:
        engine.addImageProvider("themeIcon", ThemeIconProvider())

    def abrir(nombre):
        engine.load(QUrl.fromLocalFile(str(root / f"{nombre}.qml")))
        return api, engine.rootObjects()[-1]
    yield abrir
    assert not avisos, avisos
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def _foto(win, nombre):
    if carpeta := os.environ.get("JUGOO_CAPTURAS"):
        win.grabWindow().save(f"{carpeta}/{nombre}.png")


def test_ask_window_writes_at_once_and_keeps_the_text_if_it_fails(ventana):
    api, win = ventana("AskWindow")
    api._apply_popup({"view": "ask", "session": 4})
    abrir = Message(op="show", payload={"view": "ask", "anchor": {"popup_width": 520, "popup_height": 160, "popup_max_height": 160}})
    api._handle_push(abrir)
    for cuadro in range(12):
        _foto(win, f"ask-{cuadro:02}")
        QTest.qWait(20)
    QTest.qWait(400)
    entrada = win.findChild(QQuickItem, "ask-entry")
    assert entrada.hasActiveFocus()
    for letra in "hola":
        QTest.keyClick(win, letra)
    _foto(win, "pregunta")
    normal = api._safe_request
    api._safe_request = lambda op, payload: normal(op, payload) and {"ok": False, "error": "Todavía estoy pensando"}
    QTest.keyClick(win, Qt.Key.Key_Return)
    assert api.pedidos[-1] == ("popup.action", {"text": "hola", "id": "", "view": "ask", "kind": "send", "session": 4})
    assert entrada.property("text") == "hola" and win.findChild(QQuickItem, "ask-hint").property("text") == "Todavía estoy pensando"
    _foto(win, "pregunta-ocupada")
    QTest.keyClick(win, Qt.Key.Key_Escape)
    assert api.pedidos[-1] == ("hide", {})
    api._handle_push(Message(op="hide", payload={}))
    QTest.qWait(900)
    assert not win.isVisible()
    api._handle_push(abrir)
    QTest.qWait(700)
    assert entrada.property("text") == "" and entrada.hasActiveFocus()


@pytest.fixture
def globo(ventana, habla):
    """La barra con su mascota y el globo de lo que dice."""
    from shell.tests.test_entrada_barra import ESTADO
    api, barra = ventana("BarWindow")
    api._connected = True

    def estado(**cambios):
        api._handle_push(Message(op="bar.state", payload=dict(ESTADO, animations=False, **cambios)))

    def dice(numero, texto, **mas):
        habla.a.present(_aviso(numero, texto, **mas))
        api._handle_push(Message(op="assistant.changed", payload=habla.a.payload()))
    estado()
    QTest.qWait(200)
    return SimpleNamespace(api=api, barra=barra, win=barra.findChild(QObject, "jugoo-qt-cat-speech"), estado=estado, dice=dice)


def _bajo_la_mascota(globo):
    """El pico sale del centro de la mascota, aunque el borde de la pantalla aparte el globo."""
    hueco = globo.barra.findChild(QQuickItem, "bar-cat-slot")
    centro = hueco.mapToItem(globo.barra.contentItem(), QPointF(hueco.width() / 2, 0)).x()
    pico = globo.win.property("left") + globo.win.findChild(QQuickItem, "cat-speech-balloon").property("tip")
    assert abs(pico - centro) <= 1 and globo.win.property("below") == globo.barra.height()


def test_the_balloon_grows_with_the_message_and_then_scrolls(globo):
    api, win = globo.api, globo.win
    assert not win.isVisible()
    globo.dice(1, "Son las tres y cuarto.", meta="te responde")
    for cuadro in range(14):
        _foto(win, f"dice-{cuadro:02}")
        QTest.qWait(25)
    QTest.qWait(500)
    ancho, alto = win.width(), win.height()
    assert win.isVisible() and ancho < 250 and alto < 70  # del tamaño de lo que dice
    assert not win.findChild(QQuickItem, "assistant-subtitle").property("text")
    _bajo_la_mascota(globo)
    _foto(win, "respuesta")
    globo.dice(2, "Una respuesta larga, con sus <b>razones</b> y sus pasos. " * 40, meta="2 pendientes")
    QTest.qWait(900)
    rollo = win.findChild(QQuickItem, "assistant-scroll")
    assert win.width() == 420 and alto < win.height() <= 430 and rollo.property("contentHeight") > rollo.height() > 200
    assert win.findChild(QQuickItem, "assistant-subtitle").property("text") == "2 pendientes"
    _bajo_la_mascota(globo)
    _foto(win, "respuesta-larga")
    # El puntero ya estaba encima, quieto: así no lo sujeta.
    assert "hover" not in [p["kind"] for op, p in api.pedidos if op == "notifications.toast_event"]
    QTest.mouseMove(win, QPoint(200, 40))
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(200, 40))
    eventos = [(payload["id"], payload["kind"]) for op, payload in api.pedidos if op == "notifications.toast_event"]
    assert (2, "hover") in eventos and eventos[-1] == (2, "close")
    api._handle_push(Message(op="assistant.changed", payload={"visible": False}))
    assert win.isVisible() and win.findChild(QObject, "say").property("leaving")
    QTest.qWait(900)
    assert not win.isVisible()


def test_the_balloon_goes_with_the_cat_and_lives_without_it(globo):
    globo.dice(1, "Voy contigo.")
    QTest.qWait(800)
    paseo, antes = globo.barra.findChild(QObject, "bar-cat-stroll"), globo.win.property("left")
    for nombre, valor in (("target", "home"), ("from", 600), ("moving", True)):
        paseo.setProperty(nombre, valor)  # a medio paseo
    assert globo.win.property("left") > antes + 100
    _bajo_la_mascota(globo)
    # Escondida la barra (pantalla completa) no se sale por arriba, y sin mascota va centrado y sin pico.
    globo.estado(retract=52)
    assert globo.win.property("below") == 0 and globo.win.isVisible()
    globo.estado(cat={"enabled": False})
    assert globo.win.property("tail") == 0
    assert abs(globo.win.property("left") + globo.win.width() / 2 - globo.barra.width() / 2) <= 1
    _foto(globo.win, "sin-mascota")


def test_the_cat_menu_cuts_the_balloon_short(globo):
    globo.dice(7, "Te decía…")
    QTest.qWait(800)
    globo.barra.findChild(QObject, "jugoo-qt-cat-menu").setProperty("opened", True)
    assert globo.api.pedidos[-1] == ("notifications.toast_event", {"id": 7, "kind": "close", "inside": False, "action": ""})


def test_the_buttons_of_the_balloon_answer_it(globo, habla):
    botones = (NotificationAction("default", "Hecho"), NotificationAction("mas-tarde", "15 min más"))
    globo.dice(5, "Sacar la ropa", meta="Me lo pediste", actions=botones)
    QTest.qWait(900)
    win = globo.win
    _foto(win, "recordatorio")
    pendientes, boton = [win.contentItem()], None  # findChild no ve lo que crea un Repeater
    while boton is None:
        item = pendientes.pop()
        boton = item if item.objectName() == "assistant-action-mas-tarde" else None
        pendientes += item.childItems()
    centro = boton.mapToItem(win.contentItem(), QPointF(boton.width() / 2, boton.height() / 2)).toPoint()
    texto = win.findChild(QQuickItem, "assistant-message")
    assert texto.mapToItem(win.contentItem(), QPointF(0, texto.height())).y() < centro.y() - boton.height() / 2
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centro)
    respuestas = [p for op, p in globo.api.pedidos if op == "notifications.toast_event" and p["kind"] != "hover"]
    assert respuestas == [{"id": 5, "kind": "action", "inside": False, "action": "mas-tarde"}]
    assert habla.a.showing(5) and habla.a.handle_event(respuestas[0])
    habla.servicio.invoke_action.assert_called_once_with(5, "mas-tarde")
    assert not habla.a.showing(5)
    # Un clic en el resto del globo es su acción «default».
    globo.dice(6, "Sacar la ropa", actions=botones)
    QTest.qWait(900)
    QTest.mouseClick(win, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(20, 24))
    assert globo.api.pedidos[-1][1]["kind"] == "activate" and habla.a.handle_event(globo.api.pedidos[-1][1])
    habla.servicio.invoke_action.assert_called_with(6, "default")


def test_a_choice_is_a_list_of_buttons(globo):
    nombres = ("README.md · jugoo", "README.md · aidycos", "Contrato de arriendo de la…o 2.docx · Chambas reales", "a.md · b", "c.md · d")
    globo.dice(8, "Encontré 83; estos son los más parecidos:",
               actions=tuple(NotificationAction(str(n), nombre) for n, nombre in enumerate(nombres)))
    QTest.qWait(900)
    _foto(globo.win, "elegir")
    pendientes, botones = [globo.win.contentItem()], []
    while pendientes:
        item = pendientes.pop()
        pendientes += item.childItems()
        if item.objectName().startswith("assistant-action-"):
            botones.append(item)
    cajas = sorted((b.mapToItem(globo.win.contentItem(), QPointF(0, 0)).y(), b.width(), b.height()) for b in botones)
    assert len(cajas) == 5 and len({ancho for _y, ancho, _h in cajas}) == 1
    assert all(a[0] + a[2] <= b[0] for a, b in zip(cajas, cajas[1:]))
    texto = globo.win.findChild(QQuickItem, "assistant-message")
    assert texto.mapToItem(globo.win.contentItem(), QPointF(0, texto.height())).y() <= cajas[0][0]
    assert cajas[-1][0] + cajas[-1][2] < globo.win.height() and globo.win.width() <= 420


@pytest.mark.parametrize("nombres", [
    ("Descargas · backup, docs y 10 más", ".config · docs, graphify-out y 10 más"),  # las del usuario: se salía la primera
    ("Abrir", "Ver en su carpeta"),
    ("Documentos/Malvados_Asociados · aidycexplorer, icons_de_antes y 10 más", "Chambas reales/AidyC-web_2026 · templates_viejos y static_de_ahora", "Sí"),
])
def test_no_button_is_cut(globo, nombres):
    globo.dice(8, "Hay 2 que se llaman así. ¿Cuál?", actions=tuple(NotificationAction(str(n), nombre) for n, nombre in enumerate(nombres)))
    QTest.qWait(900)
    win = globo.win
    _foto(win, f"botones-{len(nombres)}-{len(nombres[0])}")
    pendientes, vistos = [win.contentItem()], {}
    while pendientes:
        item = pendientes.pop()
        pendientes += item.childItems()
        if item.property("text") in nombres:
            esquina = item.mapToItem(win.contentItem(), QPointF(0, 0))
            assert 14 <= esquina.x() and esquina.x() + item.width() <= win.width() - 14, item.property("text")
            assert esquina.y() + item.height() <= win.height() - 10 and not item.property("truncated")
            if item.property("paintedWidth") is not None:
                assert item.property("paintedWidth") <= item.width() + 1 and item.property("paintedHeight") <= item.parentItem().height()
                vistos[item.property("text")] = esquina
    assert set(vistos) == set(nombres) and win.width() <= 420
    enfila = len({round(v.y()) for v in vistos.values()}) == 1
    assert enfila == (nombres[0] == "Abrir")


def _imagen(ruta, ancho, alto, color):
    from PyQt6.QtGui import QColor, QImage
    imagen = QImage(ancho, alto, QImage.Format.Format_RGB32)
    imagen.fill(QColor(color))
    assert imagen.save(str(ruta))
    return str(ruta)


def test_the_balloon_shows_a_picture(globo, tmp_path):
    win, foto = globo.win, _imagen(tmp_path / "foto.png", 1600, 900, "teal")
    dos = (NotificationAction("0", "Abrir"), NotificationAction("carpeta", "Ver en su carpeta"))
    globo.dice(10, "Aquí está: foto.png", actions=dos, image_path=foto)
    QTest.qWait(900)
    _foto(win, "imagen")
    imagen, texto = (win.findChild(QQuickItem, f"assistant-{que}") for que in ("picture", "message"))
    def arriba(item): return item.mapToItem(win.contentItem(), QPointF(0, 0)).y()
    assert imagen.height() == 200 and abs(imagen.width() - 356) <= 1
    assert arriba(texto) + texto.height() <= arriba(imagen) and arriba(imagen) + imagen.height() + 8 + 30 <= win.height() - 10
    globo.dice(11, "Ya está.")  # el siguiente no la hereda
    QTest.qWait(900)
    assert imagen.height() == 0 and win.height() < 70
    globo.dice(12, "Los más recientes:", actions=tuple(
        NotificationAction(str(n), f"foto{n}.png · Capturas", _imagen(tmp_path / f"{n}.png", 300, 200 + n, c)) for n, c in enumerate(("red", "green", "blue", "gold", "pink"))))
    QTest.qWait(900)
    _foto(win, "elegir-imagen")
    assert win.height() <= 430
    globo.dice(13, "Ya no está", image_path=str(tmp_path / "borrada.png"))  # no deja hueco
    QTest.qWait(900)
    assert win.height() < 70


def test_small_talk_makes_no_sound_and_leaves_nothing_in_the_history(tmp_path, monkeypatch):
    from shell.controllers import notifications as controlador
    from shell.eventbus import EventBus
    from shell.servicios.notificaciones.notifications import NotificationService
    servicio = NotificationService(EventBus())
    sonidos = []
    monkeypatch.setattr(controlador, "play_notification_sound", lambda *_a, **_k: sonidos.append(1))
    globo = QtAssistant(SimpleNamespace(qt_center=None), servicio)
    quien = SimpleNamespace(_service=servicio, _sender_in_view=lambda _s: False, _sound_path=None, assistant=globo)
    recibir = lambda aviso: controlador.NotificationsController._handle_notification_received(quien, aviso)
    charla = servicio.post_assistant(body="Oye, agua", urgency=0)
    recibir(charla)
    assert globo.showing(charla.id) and servicio.unread_count == 0 and not sonidos
    recado = servicio.post_assistant(body="Hora de comer")
    recibir(recado)  # la tapa
    assert servicio.get(charla.id).dismissed and sonidos == [1]
    otra = servicio.post_assistant(body="Otra", urgency=0)
    recibir(otra)
    assert not servicio.get(recado.id).dismissed  # lo que importa sí se queda
    globo._dismissed(otra, "timeout")
    assert servicio.get(otra.id).dismissed


def test_the_help_of_the_cat_fits(globo):
    from shell.servicios.charla.frases import GRUPOS
    globo.dice(9, GRUPOS["ayuda"][0])
    QTest.qWait(900)
    _foto(globo.win, "ayuda")
    texto = globo.win.findChild(QQuickItem, "assistant-message")
    assert texto.height() > 100 and globo.win.width() <= 420
