"""El audio de un escritorio en Qt: volumen, silencio y dispositivo de lo que suena o escucha en él."""
import os
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtTest import QTest

from shell.controllers.workspace_interaction import WorkspaceInteractionController
from shell.models import AudioDevice, AudioSnapshot, AudioStream, WorkspaceAudioState
from shell.qt.bridge.protocol import Message, decode_line, encode_message
from shell.qt.host.popups import QtWorkspacePopup
from shell.qt.runtime.api import CenterApi
from shell.tests.test_qt_media import _en
from shell.tests.test_qt_popups import _act, _buscar, _pulsar, host  # noqa: F401  (fixture)
from shell.tests.test_qt_weather import _engine


def _suena(ident, app="Firefox", ventana="0xa", **mas):
    return AudioStream(**{**dict(id=ident, application_name=app, title="Vídeo", icon="firefox", volume=0.5, is_muted=False,
                                 is_playing=True, stream_kind="playback", device_id="1", device_name="Altavoces",
                                 workspace_id=2, window_address=ventana), **mas})


VIDEO = _suena("10")
MICRO = _suena("11", title="Firefox", stream_kind="capture", device_id="5", device_name="Micro")
JUEGO = _suena("12", "Juego", "0xb", title="Juego", volume=1.2)


@pytest.fixture
def audio(host):  # noqa: F811
    host.view = "workspace"
    servicio = Mock()

    def suenan(*streams):
        servicio.snapshot = AudioSnapshot(
            (WorkspaceAudioState(2, bool(streams), True, False, streams),),
            (AudioDevice("1", "a", "Altavoces", "output"), AudioDevice("2", "b", "Cascos", "output")),
            (AudioDevice("5", "c", "Micro", "input"),))
    servicio.suenan = suenan
    suenan(MICRO, VIDEO, JUEGO)
    popup = QtWorkspacePopup(host, servicio)
    popup.workspace_id = 2
    return popup


def test_each_window_is_one_card_with_what_sounds_before_what_listens(audio):
    firefox, juego = audio.state()["apps"]
    assert [(s["id"], s["capture"], s["title"]) for s in firefox["streams"]] == [("10", False, "Vídeo"), ("11", True, "")]
    assert juego["name"] == "Juego" and [s["id"] for s in juego["streams"]] == ["12"]
    audio.workspace_id = 7
    assert audio.state()["apps"] == []


def test_actions_only_reach_what_is_there(audio):
    servicio = audio.audio
    assert _act(audio, "volume", id="10", value=0.3)["ok"] and _act(audio, "mute", id="11")["ok"]
    servicio.set_stream_volume.assert_called_once_with("10", 0.3)
    servicio.toggle_stream_mute.assert_called_once_with("11")
    assert _act(audio, "device", id="10", other="2")["ok"] and _act(audio, "device", id="11", other="5")["ok"]
    servicio.set_playback_sink.assert_called_once_with("10", "2")
    servicio.set_capture_source.assert_called_once_with("11", "5")
    for kind, datos in (("volume", {"id": "99", "value": 1}), ("mute", {"id": "99"}), ("mute", {}),
                        ("device", {"id": "11", "other": "2"}), ("device", {"id": "10"})):
        assert not _act(audio, kind, **datos)["ok"]
    assert servicio.set_stream_volume.call_count == servicio.toggle_stream_mute.call_count == 1


def test_the_same_workspace_closes_it_and_another_one_moves_it():
    qt = Mock(workspace=SimpleNamespace(workspace_id=0))
    qt.showing.return_value = False
    shell, servicio = Mock(qt_center=qt), Mock()
    controller, abrir = WorkspaceInteractionController(servicio, shell), shell.control_center_controller.toggle_bar_popup
    controller.toggle_workspace_panel(2)
    abrir.assert_called_once_with("workspace", "workspace:2")
    servicio.refresh.assert_called_once()
    qt.showing.return_value = True
    controller.toggle_workspace_panel(-99)
    qt.hide.assert_called_once_with(animate=False)
    assert abrir.call_args.args == ("workspace", "workspace:-99") and qt.workspace.workspace_id == -99
    controller.toggle_workspace_panel(-99)
    qt.hide.assert_called_with(animate=True)
    assert abrir.call_count == 2


def test_the_window_drags_mutes_and_changes_the_device(audio, tmp_path):
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.tests.qt_support import gui_application
    app = gui_application()
    configure_icon_theme("breeze")
    api, pedidos = CenterApi(), []

    def request(op, payload):
        if op == "popup.action":
            pedidos.append({k: v for k, v in payload.items() if k not in ("view", "session")})
            return audio.handle(decode_line(encode_message(Message(op=op, payload=payload))).payload)
        return {"ok": True}
    api._safe_request = request
    engine, avisos, root = _engine(api, tmp_path)
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    engine.load(QUrl.fromLocalFile(str(root / "WorkspaceWindow.qml")))
    win = engine.rootObjects()[-1]

    def dice(*streams):
        audio.audio.suenan(*streams)
        api._apply_popup(audio.snapshot())
        QTest.qWait(400)

    def pieza(nombre):
        return _buscar(win.contentItem(), nombre)

    def foto(nombre):
        if carpeta := os.environ.get("JUGOO_CAPTURAS"):
            win.grabWindow().save(f"{carpeta}/{nombre}.png")
    dice(MICRO, VIDEO, JUEGO)
    api._handle_push(Message(op="show", payload={"view": "workspace", "anchor": {
        "popup_width": audio.width, "popup_height": audio.height, "popup_max_height": audio.height, "popup_x": 100}}))
    QTest.qWait(500)
    foto("audio")
    assert pieza("workspace-heading").property("text") == "Audio · workspace 2"
    assert pieza("workspace-volume-12").property("value") == 1 and pedidos == []  # más del 100 % no se toca solo

    barra = pieza("workspace-volume-10")
    QTest.mousePress(win, Qt.MouseButton.LeftButton, pos=_en(barra, 0.5))
    QTest.mouseMove(win, _en(barra, 0.7))
    QTest.mouseMove(win, _en(barra, 0.8))
    dice(JUEGO)  # deja de sonar mientras se arrastra: la lista espera a la mano
    QTest.mouseMove(win, _en(barra, 0.9))
    QTest.mouseRelease(win, Qt.MouseButton.LeftButton, pos=_en(barra, 0.9))
    assert {p["id"] for p in pedidos} == {"10"} and pedidos[-1]["value"] > 0.8
    assert pieza("workspace-volume-10") is not None
    QTest.qWait(300)
    assert pieza("workspace-volume-10") is None  # y al soltar ya no está
    dice(MICRO, replace(VIDEO, volume=0.9), JUEGO)
    assert pieza("workspace-percent-10").property("text") == "90%"

    pedidos.clear()
    _pulsar(win, "workspace-mute-11")
    alto = win.height()
    _pulsar(win, "workspace-device-10")
    QTest.qWait(400)
    foto("audio-dispositivos")
    assert win.height() > alto
    QTest.keyClick(win, Qt.Key.Key_Escape)  # primero se pliega
    QTest.qWait(400)
    assert win.height() == alto and pieza("workspace-choice-2") is None
    _pulsar(win, "workspace-device-10")
    QTest.qWait(100)
    _pulsar(win, "workspace-choice-2")
    assert pedidos == [{"kind": "mute", "id": "11"}, {"kind": "device", "id": "10", "other": "2"}]
    dice()
    assert pieza("workspace-empty").isVisible()
    foto("audio-nada")
    assert not avisos, avisos
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()
