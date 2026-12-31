"""Cuándo cuenta como música lo que suena, y cuándo baila el gato."""
from types import SimpleNamespace as NS
from unittest import mock

import pytest

from shell.eventbus import EventBus
from shell.models import (ActiveWindow, AudioSnapshot, AudioStream, HyprlandSnapshot,
                          MediaPlayerSnapshot, MediaSnapshot, Window, Workspace, WorkspaceAudioState)
from shell.servicios.multimedia.musica import suena_musica

MUSICA_ID = -77


def _media(*players):
    return MediaSnapshot(players=tuple(
        MediaPlayerSnapshot(bus_name=f"org.mpris.MediaPlayer2.{bus}", identity=identity, title="t", artist="",
                            album="", art_url="", artwork_path="", status=status, position_usec=0,
                            duration_usec=0, can_play=True, can_pause=True, can_go_next=False,
                            can_go_previous=False, can_seek=False, url=url)
        for bus, identity, status, url in players))


def _hypr(*windows):
    def of(ws_id):
        return tuple(w for w in windows if w.workspace_id == ws_id)
    active = ActiveWindow("", "", "", "", "")
    return HyprlandSnapshot((Workspace(1, "1", True, of(1), (), None),
                             Workspace(MUSICA_ID, "Musica", False, of(MUSICA_ID), (), None)), active)


def _audio(ws_id, address="0x1", app="Zen", *, playing=True, muted=False, kind="playback"):
    stream = AudioStream(id="5", application_name=app, title="x", icon="", volume=1.0, is_muted=muted,
                         is_playing=playing, stream_kind=kind, device_id="1", device_name="",
                         workspace_id=ws_id, window_address=address)
    return AudioSnapshot((WorkspaceAudioState(ws_id, True, playing, muted, (stream,)),))


SILENCIO = AudioSnapshot(())
VIDEO = Window("0x1", "zen", "Un video - YouTube — Zen Browser", 1)
YTM = Window("0x2", "zen", "Canción - YouTube Music — Zen Browser", 1)


def test_nada_sonando_no_es_musica():
    assert not suena_musica(MediaSnapshot.empty(), SILENCIO, None)
    assert not suena_musica(_media(), SILENCIO, _hypr(YTM))


def test_rustica_solo_reproduciendo():
    assert suena_musica(_media(("rustica", "Rustica", "playing", "")), SILENCIO, _hypr())
    assert not suena_musica(_media(("rustica", "Rustica", "paused", "")), SILENCIO, _hypr())


def test_un_video_en_otro_espacio_no_es_musica():
    media = _media(("firefox.x", "Zen", "playing", "https://www.youtube.com/watch?v=1"))
    assert not suena_musica(media, _audio(1), _hypr(VIDEO))


def test_cualquier_sonido_en_el_espacio_de_musica():
    assert suena_musica(_media(), _audio(MUSICA_ID), _hypr())
    assert not suena_musica(_media(), _audio(MUSICA_ID, playing=False), _hypr())
    assert not suena_musica(_media(), _audio(MUSICA_ID, muted=True), _hypr())
    assert not suena_musica(_media(), _audio(MUSICA_ID, kind="capture"), _hypr())


def test_youtube_music_en_cualquier_espacio():
    # Por la ventana que suena, no por otra ventana abierta del navegador.
    assert suena_musica(_media(), _audio(1, "0x2"), _hypr(VIDEO, YTM))
    assert not suena_musica(_media(), _audio(1, "0x1"), _hypr(VIDEO, YTM))
    # Por la dirección que publica el navegador (pestaña en segundo plano).
    url = "https://music.youtube.com/watch?v=1"
    assert suena_musica(_media(("firefox.x", "Zen", "playing", url)), SILENCIO, _hypr(VIDEO))
    assert not suena_musica(_media(("firefox.x", "Zen", "paused", url)), SILENCIO, _hypr(YTM))
    # Aplicación de escritorio.
    assert suena_musica(_media(), _audio(1, None, "YouTube Music"), _hypr())


# ------------------------------------------------------------ cuándo baila

@pytest.fixture
def barra():
    from shell.qt.host.bar import QtBarHost

    shell = NS(event_bus=EventBus(), hyprland=mock.Mock(snapshot=_hypr()),
               media_service=mock.Mock(snapshot=_media(("rustica", "Rustica", "playing", ""))),
               audio_service=mock.Mock(snapshot=SILENCIO))
    shell.hyprland.monitor_has_fullscreen.return_value = False
    host = NS(shell=shell, monitor_name="eDP-1", _music_until=0.0, _listening=False, _heard=0.0)
    for name in ("music_for_cats", "music_plays", "_cat_seen"):
        setattr(host, name, getattr(QtBarHost, name).__get__(host))
    return NS(shell=shell, orbitas=host.music_for_cats, baila=lambda: QtBarHost._cat_dances(host))


def test_baila_con_musica_y_no_en_pantalla_completa(barra, monkeypatch):
    assert barra.baila()
    barra.shell.hyprland.monitor_has_fullscreen.return_value = True
    assert not barra.baila()
    assert barra.orbitas()  # las órbitas van por encima: ahí sí se les ve
    barra.shell.hyprland.monitor_has_fullscreen.assert_called_with("eDP-1")
    barra.shell.hyprland.monitor_has_fullscreen.return_value = False
    barra.shell.media_service.snapshot = _media()
    assert barra.baila()  # entre dos canciones el reproductor para un momento
    import time
    ahora = time.monotonic()
    monkeypatch.setattr("shell.qt.host.bar.time.monotonic", lambda: ahora + 2)
    assert not barra.baila()


@pytest.mark.parametrize("ajuste", ["KEYBOARD_CAT_DANCE_ENABLED", "KEYBOARD_CAT_ENABLED"])
def test_no_baila_con_el_ajuste_apagado(barra, monkeypatch, ajuste):
    monkeypatch.setattr(f"shell.config.{ajuste}", False)
    assert not barra.baila()


# ------------------------------------------- niveles sin visualizador a la vista

@pytest.fixture
def visualizador():
    from shell.servicios.audio.audio_visualizer import AudioVisualizerService

    service = AudioVisualizerService(EventBus(), mock.Mock(snapshot=MediaSnapshot.empty()),
                                     mock.Mock(snapshot=SILENCIO))
    service._monitor_target = "sink"
    with mock.patch("shell.servicios.audio.audio_visualizer.threading.Thread") as hilo:
        hilo.return_value.is_alive.return_value = False
        service.pedir = lambda wanted: (service.request_levels(wanted), service._sync_sampling(force=True))
        service.hilo = hilo
        yield service


@pytest.mark.parametrize("encendido", [True, False])
def test_niveles_para_el_gato_sin_ensenar_el_espectro(visualizador, monkeypatch, encendido):
    monkeypatch.setattr("shell.config.AUDIO_VISUALIZER_ENABLED", encendido)
    visualizador.pedir(True)
    assert visualizador._sampler_enabled
    visualizador._bars = (0.5,) * 14
    visualizador._publish_snapshot()
    assert visualizador.snapshot.levels == (0.5,) * 14
    assert not visualizador.snapshot.visible and not any(visualizador.snapshot.bars)
    visualizador.pedir(False)
    assert not visualizador._sampler_enabled
    # Al apagarse tampoco se cuela el desvanecido en el visualizador.
    assert not visualizador.snapshot.visible and not any(visualizador.snapshot.bars)


def test_con_reproductor_activo_manda_el_espectro(visualizador):
    media = _media(("firefox.x", "Zen", "playing", ""))
    visualizador._media_service.snapshot = MediaSnapshot(media.players, media.players[0].bus_name)
    visualizador.pedir(True)
    visualizador._bars = (0.5,) * 14
    visualizador._publish_snapshot()
    assert visualizador.snapshot.visible and visualizador.snapshot.bars == (0.5,) * 14


def test_cerrado_no_vuelve_a_capturar(visualizador):
    visualizador.close()
    visualizador.pedir(True)
    assert not visualizador._sampler_enabled
