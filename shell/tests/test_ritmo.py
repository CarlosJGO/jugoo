"""El pulso de la música: tempo, momento de cada golpe y cuándo no hay."""
from unittest import mock

import numpy as np
import pytest

from shell.servicios.audio.ritmo import Ritmo

RELOJ = 1000.0


def _bombo(bpm, segundos=12, desde=0.0):
    t = np.arange(int(16000 * segundos)) / 16000
    fase = (t - desde) % (60 / bpm)
    return (20000 * np.exp(-20 * fase) * np.sin(2 * np.pi * 70 * fase)).astype("<i2").tobytes()


def _oir(ritmo, pcm, inicio=RELOJ, trozo=1024):
    for i in range(0, len(pcm), trozo):
        ritmo.feed(pcm[i:i + trozo], inicio + (i + trozo) / 32000)
    return ritmo.pulso


def _error(pulso, golpe, cada=None):
    cada = cada or pulso.period
    return (golpe - pulso.at + cada / 2) % cada - cada / 2


@pytest.mark.parametrize("bpm", [70, 90, 120, 150])
def test_encuentra_el_tempo_y_clava_el_golpe(bpm):
    pulso = _oir(Ritmo(), _bombo(bpm, desde=0.13))
    # A golpe sí, golpe no también vale: los golpes rápidos se bailan así.
    veces = pulso.period / (60 / bpm)
    assert veces == pytest.approx(round(veces), rel=0.01) and round(veces) in (1, 2)
    # También un golpe que aún no ha sonado.
    assert abs(_error(pulso, RELOJ + 0.13 + 60 / bpm * 40, 60 / bpm)) < 0.03


def test_no_cambia_de_lado_al_corregirse():
    ritmo, pcm = Ritmo(), _bombo(100, 20)
    lados = set()
    for i in range(0, len(pcm), 1024):
        pulso = ritmo.feed(pcm[i:i + 1024], RELOJ + (i + 1024) / 32000)
        if pulso is not None:
            lados.add(round((RELOJ + 6.0 - pulso.at) / pulso.period) % 2)
    assert len(lados) == 1


def test_sin_sonido_no_hay_pulso_y_se_suelta_al_callar():
    assert _oir(Ritmo(), bytes(32000 * 6)) is None
    ritmo = Ritmo()
    assert _oir(ritmo, _bombo(100)) is not None
    assert _oir(ritmo, bytes(32000 * 14), RELOJ + 12) is None


def test_la_confianza_no_se_dispara_con_poca_historia():
    ritmo = Ritmo()
    ruido = (3000 * np.random.default_rng(1).standard_normal(16000 * 4)).astype("<i2").tobytes()
    assert _oir(ritmo, ruido) is None


def test_un_corte_en_la_captura_empieza_de_nuevo():
    ritmo = Ritmo()
    _oir(ritmo, _bombo(100))
    ritmo.feed(bytes(1024), RELOJ + 20)
    assert ritmo.pulso is not None  # sigue con el de antes
    pulso = _oir(ritmo, _bombo(130, 5), RELOJ + 20.032)
    assert 60 / pulso.period == pytest.approx(130, rel=0.01)
    assert abs(_error(pulso, RELOJ + 20.032)) < 0.03


def test_otra_cancion_no_deja_al_gato_sin_pulso():
    from types import SimpleNamespace as NS

    from shell.eventbus import EventBus
    from shell.models import AudioSnapshot, MediaSnapshot
    from shell.servicios.audio.audio_visualizer import AudioVisualizerService

    servicio = AudioVisualizerService(EventBus(), mock.Mock(snapshot=MediaSnapshot.empty()),
                                      mock.Mock(snapshot=AudioSnapshot(())))
    servicio._handle_target_or_sampling_changed = mock.Mock()
    servicio._levels_requested = True

    def suena(titulo):
        servicio._on_media_changed(NS(players=(NS(title=titulo, is_playing=True),)))

    suena("A")
    _oir(servicio._ritmo, _bombo(100))
    suena("A")  # solo avanzó la posición
    servicio._publish_snapshot(force=True)
    at, periodo = servicio.snapshot.beat
    assert periodo == pytest.approx(0.6, abs=0.01) and at > RELOJ
    suena("B")
    # Escucha de cero, pero el gato sigue con lo que llevaba mientras tanto.
    assert len(servicio._ritmo._onsets) == 0
    servicio._publish_snapshot(force=True)
    assert servicio.snapshot.beat[1] == periodo
