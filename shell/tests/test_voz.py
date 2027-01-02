"""La voz de la mascota: suena con su boca, ni antes ni después."""
import json
import time
from array import array
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PyQt6.QtQml import QQmlExpression, qmlContext

from shell.qt.runtime.api import CenterApi
from shell.servicios.audio.voz import VOCES, Voz, silaba, timbre
from shell.servicios.teclado.gatos import NOMBRES, available_cats, cats_root
from shell.tests.test_gato_habla import hablador  # noqa: F401  (fixture)
from shell.tests.test_gato_patas import CUADRO, teclado  # noqa: F401  (fixture)


class Canal:
    """Un canal de audio de mentira que va al paso del de verdad."""
    def __init__(self):
        self.bloques, self.cerrado = [], False

    def write(self, datos):
        time.sleep(.001)
        self.bloques.append(max(map(abs, array("h", datos))))

    def close(self):
        self.cerrado = True


def _espera(que):
    limite = time.monotonic() + 3
    while not que() and time.monotonic() < limite:
        time.sleep(.002)
    assert que()


def test_solo_suena_mientras_habla():
    canales = []
    voz = Voz(lambda: canales.append(Canal()) or canales[-1])
    voz.callar()
    assert not canales
    voz.decir("kira", 0, 300)
    _espera(lambda: canales and len(canales[0].bloques) > 5)
    assert not any(canales[0].bloques)  # la boca callada no suena
    voz.decir("kira", 2, 100)
    _espera(lambda: any(canales[0].bloques))
    _espera(lambda: canales[0].bloques[-1] == 0)
    voz.decir("kira", 1, 60_000)
    _espera(lambda: canales[0].bloques[-1] > 0)
    voz.callar()
    _espera(lambda: canales[0].cerrado)  # a mitad de sílaba: sin corte
    cola = canales[0].bloques[-16:]
    assert cola[-7:] == [0] * 7 and 0 < cola[7] < 1500 and max(cola[:3]) > cola[7]
    voz.decir("kira", 1, 100)
    _espera(lambda: len(canales) == 2)
    voz.close()
    assert canales[1].cerrado


def test_sin_nadie_que_la_mueva_se_cierra_sola():
    canal = Canal()
    voz = Voz(lambda: canal)
    voz.decir("kira", 1, 50)
    _espera(lambda: canal.cerrado)
    voz.close()


def test_cada_una_tiene_la_suya_y_una_nueva_tambien():
    assert {quien.split("/")[0] for quien in VOCES} | set(NOMBRES) <= {c.name for c in cats_root().iterdir()}
    assert timbre("una_nueva") == timbre("una_nueva") != timbre("otra_nueva")
    for quien in (*available_cats(), "satanas/otra", "una_nueva"):
        for vocal in range(7):
            muestras = list(silaba(timbre(quien), vocal, 90, vocal == 6))
            assert .1 < max(map(abs, muestras)) <= 1 and abs(muestras[0]) < .05 and abs(muestras[-1]) < .05, quien


def test_la_boca_pide_cada_silaba(hablador):  # noqa: F811
    expresion = QQmlExpression(qmlContext(hablador.patas), hablador.patas,
                               "(function() { var d = []; utter = (m, ms, s, l) => d.push([m, ms, s, l]); return () => JSON.stringify(d) })()")
    oido = expresion.evaluate()[0]
    def dichas(): return json.loads(oido.call([]).toString())
    bocas = []
    for _ in range(60 * 10):
        hablador.pasar(CUADRO)
        if not bocas or hablador.mouth != bocas[-1]:
            bocas.append(hablador.mouth)
    assert [boca for boca, *_ in dichas()] == [boca for boca in bocas if boca] and len(dichas()) > 20
    assert all(ms > 0 and fuerte == (boca == hablador.mouths - 1) and not ultima for boca, ms, fuerte, ultima in dichas())
    # Sabe cuándo acaba: la última sílaba cabe entera y luego cierra la boca.
    for dura in range(1500, 2600, 90):
        antes, fin = len(dichas()), hablador.ahora + dura
        hablador.patas.setProperty("until", fin)
        acaban = []
        while hablador.ahora < fin:
            cuantas = len(dichas())
            hablador.pasar(CUADRO)
            acaban += [hablador.ahora + ms for _b, ms, *_ in dichas()[cuantas:]]
        ahora = dichas()[antes:]
        assert [ultima for *_, ultima in ahora] == [False] * (len(ahora) - 1) + [True]
        assert ahora[-1][1] >= 130 and fin - 400 < acaban[-1] <= fin and hablador.mouth == 0
    hablador.patas.setProperty("mouths", 0)
    assert dichas()[-1][1] == 0


@pytest.mark.parametrize("carpeta, quien", [
    ("file:///x/cat/keyboard/kira/hablando", "kira"), ("file:///x/cat/keyboard/tux/trajes/arch/hablando", "tux"),
    ("file:///x/cat/keyboard/satanas/otra_hablando", "satanas/otra"),
])
def test_de_quien_es_la_voz(carpeta, quien):
    api = SimpleNamespace(_voz=Mock())
    CenterApi.catVoice(api, carpeta, 2, 90.0, False, True)
    api._voz.decir.assert_called_once_with(quien, 2, 90.0, False, True)
    CenterApi.catVoice(api, carpeta, 0, 0.0, False, False)
    api._voz.callar.assert_called_once_with()
