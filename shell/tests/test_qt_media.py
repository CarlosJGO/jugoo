"""El popup multimedia en Qt: Rustica o lo que suena en las demás aplicaciones."""
import math
import os
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PyQt6.QtCore import QPointF, Qt, QUrl
from PyQt6.QtTest import QTest

from shell import config
from shell.controllers.media import MediaController
from shell.models import MediaPlayerSnapshot, MediaSnapshot
from shell.qt.bridge.protocol import BridgeError, Message, decode_line, encode_message
from shell.qt.host.popups import QtMediaPopup
from shell.qt.runtime.api import CenterApi
from shell.tests.test_qt_popups import _act, _buscar, _pulsar, host  # noqa: F401  (fixture)
from shell.tests.test_qt_weather import _engine

RUSTICA, FIREFOX, MPV = (f"org.mpris.MediaPlayer2.{n}" for n in ("rustica", "firefox.instance_1", "mpv"))


def _player(bus, nombre, **mas):
    return MediaPlayerSnapshot(**{**dict(
        bus_name=bus, identity=nombre, title=f"Canción de {nombre}", artist="Artista", album="Disco", art_url="", artwork_path="",
        status="playing", position_usec=30_000_000, duration_usec=200_000_000, can_play=True, can_pause=True, can_go_next=True,
        can_go_previous=True, can_seek=True, volume=0.5), **mas})


@pytest.fixture
def media(host):  # noqa: F811
    host.view = "media"
    service = Mock(display_mode="window", transport_busy=False, manual_player=None)

    def suena(*players, active=None):
        service.snapshot = MediaSnapshot(players, active or (players[0].bus_name if players else None))
    service.suena = suena
    suena(_player(FIREFOX, "Firefox"), _player(MPV, "mpv", status="paused"), _player(RUSTICA, "Rustica", status="paused"))
    return QtMediaPopup(host, service)


def test_window_mode_offers_every_source_but_rustica(media):
    estado = media.state()
    assert [(s["id"], s["chosen"]) for s in estado["sources"]] == [("", True), (FIREFOX, False), (MPV, False)]
    assert estado["track"]["kind"] == "Navegador" and estado["track"]["status"] == "Reproduciendo"
    assert estado["track"]["detail"] == "Artista · Disco"
    media.service.manual_player = MPV
    assert [s["id"] for s in media.state()["sources"] if s["chosen"]] == [MPV]
    media.service.manual_player = RUSTICA  # no es de este lado: vale como automático
    assert [s["id"] for s in media.state()["sources"] if s["chosen"]] == [""]
    media.service.suena()
    vacio = media.state()
    assert vacio["sources"] == [] and vacio["track"]["title"] == "Ninguna fuente activa" and not vacio["track"].get("can_toggle")


def test_player_mode_is_only_rustica_and_play_opens_it(media):
    media.service.display_mode = "player"
    estado = media.state()  # suena Firefox, pero aquí no pinta nada
    assert estado["track"] == {"title": "Rustica", "artist": "No está en ejecución", "album": "Pulsa play para abrirlo", "can_toggle": True}
    assert _act(media, "play")["ok"]
    media.service.play_pause.assert_called_once()
    media.service.suena(_player(RUSTICA, "Rustica", loop_status="Track", can_go_previous=False))
    pista = media.state()["track"]
    assert pista["loop"] == "Track" and pista["next"] and not pista["previous"]


def test_actions_reach_the_service(media):
    servicio = media.service
    for kind, orden in (("previous", "previous_track"), ("next", "next_track"), ("loop", "cycle_loop")):
        assert _act(media, kind)["ok"]
        getattr(servicio, orden).assert_called_once_with()
    _act(media, "mode", id="player")
    servicio.set_display_mode.assert_called_once_with("player")
    _act(media, "source", id=MPV)
    servicio.set_active_player.assert_called_once_with(MPV)
    _act(media, "source", id="")
    servicio.set_auto_player_selection.assert_called_once()
    _act(media, "volume", value=0.25)
    servicio.set_volume.assert_called_once_with(0.25)
    _act(media, "seek", value=0.5)
    servicio.seek_to.assert_called_once_with(100_000_000)
    servicio.suena(_player(FIREFOX, "Firefox", can_seek=False))
    _act(media, "seek", value=0.1)
    servicio.seek_to.assert_called_once()


@pytest.mark.parametrize("value", [-0.1, 1.1, math.nan, True, "0.5"])
def test_protocol_rejects_values_out_of_the_bar(value):
    with pytest.raises(BridgeError):
        encode_message(Message(op="popup.action", payload={"view": "media", "kind": "volume", "session": 1, "value": value}))


def test_the_other_button_of_the_block_only_changes_the_open_window(host):  # noqa: F811
    shell = SimpleNamespace(qt_center=host, control_center_controller=Mock())
    controller = MediaController(Mock(), shell)
    controller.open_popup_for_mode("window")
    shell.control_center_controller.toggle_bar_popup.assert_called_once_with("media")
    host.view = "media"
    controller.open_popup_for_mode("player")
    controller._service.set_display_mode.assert_called_with("player")
    shell.control_center_controller.toggle_bar_popup.assert_called_once()


@pytest.fixture
def ventana(media, tmp_path):
    from PyQt6.QtGui import QImage
    from shell.qt.runtime.icons_provider import ThemeIconProvider, configure_icon_theme
    from shell.tests.qt_support import gui_application
    app = gui_application()
    configure_icon_theme("breeze")
    api = CenterApi()
    api.pedidos = []

    def request(op, payload):
        if op != "popup.action":
            return {"ok": True}
        api.pedidos.append({k: v for k, v in payload.items() if k not in ("view", "session")})
        return media.handle(decode_line(encode_message(Message(op=op, payload=payload))).payload)
    api._safe_request = request
    engine, avisos, root = _engine(api, tmp_path)
    engine.addImageProvider("themeIcon", ThemeIconProvider())
    engine.load(QUrl.fromLocalFile(str(root / "MediaWindow.qml")))
    win = engine.rootObjects()[-1]
    portada = QImage(300, 200, QImage.Format.Format_RGB32)
    portada.fill(0xFF8040)
    portada.save(str(tmp_path / "portada.png"))

    def dice():
        api._apply_popup(media.snapshot())
        QTest.qWait(50)

    def foto(nombre):
        if carpeta := os.environ.get("JUGOO_CAPTURAS"):
            win.grabWindow().save(f"{carpeta}/{nombre}.png")
    dice()
    api._handle_push(Message(op="show", payload={"view": "media", "anchor": {
        "popup_width": media.width, "popup_height": media.height, "popup_max_height": media.height, "popup_x": 100}}))
    QTest.qWait(500)
    yield SimpleNamespace(api=api, win=win, dice=dice, foto=foto, portada=str(tmp_path / "portada.png"),
                          pieza=lambda nombre: _buscar(win.contentItem(), nombre))
    assert not avisos, avisos
    engine.deleteLater()
    api.deleteLater()
    app.processEvents()


def _en(pieza, parte):
    return pieza.mapToScene(QPointF(pieza.width() * parte, pieza.height() / 2)).toPoint()


def test_window_chooses_the_source_in_its_own_window(ventana, media):
    v = ventana
    alto = v.win.height()
    v.foto("media-ventana")
    _pulsar(v.win, "media-source")
    QTest.qWait(400)
    assert v.win.height() > alto
    v.foto("media-fuentes")
    QTest.keyClick(v.win, Qt.Key.Key_Escape)  # primero se pliega
    QTest.qWait(400)
    assert v.win.height() == alto and v.pieza("media-source-" + MPV) is None
    _pulsar(v.win, "media-source")
    QTest.qWait(100)
    _pulsar(v.win, "media-source-" + MPV)
    assert v.api.pedidos == [{"kind": "source", "id": MPV}]
    media.service.suena()
    v.dice()
    assert not v.pieza("media-source").isVisible() and not v.pieza("media-window-play").property("enabled")
    QTest.qWait(300)
    v.foto("media-nada")


def test_player_drags_wait_for_the_hand(ventana, media):
    v = ventana
    media.service.display_mode = "player"
    pista = _player(RUSTICA, "Rustica", artwork_path=v.portada, duration_usec=3_661_000_000, position_usec=65_000_000, loop_status="Playlist")
    media.service.suena(pista)
    v.dice()
    QTest.qWait(500)
    v.foto("media-reproductor")
    tiempo, barra = v.pieza("media-elapsed"), v.pieza("media-progress")
    assert tiempo.property("text") == "1:05"
    QTest.mousePress(v.win, Qt.MouseButton.LeftButton, pos=_en(barra, 0.2))
    QTest.mouseMove(v.win, _en(barra, 0.4))
    QTest.mouseMove(v.win, _en(barra, 0.5))
    media.service.suena(replace(pista, position_usec=66_000_000))  # la canción sigue mientras se arrastra
    v.dice()
    assert barra.property("pressed") and tiempo.property("text").startswith("30:") and v.api.pedidos == []
    QTest.mouseRelease(v.win, Qt.MouseButton.LeftButton, pos=_en(barra, 0.5))
    assert [p["kind"] for p in v.api.pedidos] == ["seek"] and abs(v.api.pedidos[0]["value"] - 0.5) < 0.03
    media.service.suena(replace(pista, position_usec=1_830_000_000))
    v.dice()
    assert tiempo.property("text") == "30:30"
    v.api.pedidos.clear()
    volumen = v.pieza("media-volume")
    assert volumen.property("value") == 0.5
    QTest.mouseClick(v.win, Qt.MouseButton.LeftButton, pos=_en(volumen, 0.9))
    assert v.api.pedidos and v.api.pedidos[-1]["kind"] == "volume" and v.api.pedidos[-1]["value"] > 0.8
    v.dice()  # el reproductor no quiso: dice lo mismo que antes
    assert volumen.property("value") == 0.5
    v.api.pedidos.clear()
    for nombre in ("previous", "play", "next", "loop"):
        _pulsar(v.win, "media-" + nombre)
    _pulsar(v.win, "media-mode-window")
    assert [p["kind"] for p in v.api.pedidos] == ["previous", "play", "next", "loop", "mode"]


def test_the_biggest_cover_still_fits(ventana, media, monkeypatch):
    v = ventana
    monkeypatch.setattr(config, "MEDIA_ARTWORK_SIZE", 256)  # el máximo de Configuración
    media.service.display_mode = "player"
    media.service.suena(_player(RUSTICA, "Rustica"))
    v.dice()
    QTest.qWait(500)
    volumen = v.pieza("media-volume")
    assert volumen.mapToScene(QPointF(0, volumen.height())).y() <= v.win.height() - 10
    media.service.suena()
    v.dice()
    QTest.qWait(400)
    v.foto("media-sin-rustica")
    assert v.pieza("media-play").property("enabled") and not v.pieza("media-next").isVisible()
