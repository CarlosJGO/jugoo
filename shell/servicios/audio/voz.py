"""La voz de las mascotas: un balbuceo sin palabras, una sílaba por cada boca que se ve.

La boca la mueve ``CatPaws.qml`` y es ella la que pide cada sílaba, así que van a la vez. El canal
de audio solo está abierto mientras habla. Si acaba lo que decía, la última sílaba cae sola; si la interrumpen, se desvanece.
Cada mascota tiene su voz en ``VOCES``; una que no esté saca la suya, siempre la misma, de su nombre.
"""
from __future__ import annotations

from array import array
from itertools import islice
import math
import queue
import random
import threading
from typing import Iterator, NamedTuple

from .chasquido import RATE, _Stream

_RITMO = RATE // 2  # a esto se calcula; cada muestra se escribe dos veces
_BLOQUE = _RITMO // 200  # 5 ms: lo que tarda en enterarse de la siguiente sílaba o de que se calla
_DESVANECE, _VACIA = 14, 8  # bloques: lo que tarda en apagarse y lo que el canal aún guarda sin sonar
_OLVIDADA = 200  # bloques (1 s) sin que le pidan nada: la mascota ya no está y nadie avisó
_VOLUMEN = 0.2
# Dónde resuena cada vocal en una garganta de persona: a, e, i, o, u.
_VOCALES = ((800, 1250), (480, 1900), (310, 2300), (500, 900), (340, 750))


class Timbre(NamedTuple):
    tono: float  # Hz
    garganta: float = 1.0  # más de 1, pequeña y aguda; menos, grande y cavernosa
    ronca: float = 0.1  # de 0, limpia, a 1, puro gruñido
    silba: bool = False


VOCES = {
    "alien_svg": Timbre(390, 1.45, .05), "atropos": Timbre(105, .9, .6), "batman": Timbre(82, .82, .7),
    "bauhaus": Timbre(220, 1.1, 0), "bills": Timbre(175, .95, .3), "biter": Timbre(70, 1.2, .95),
    "blackhole_svg": Timbre(58, .65, .25), "blanco": Timbre(430, 1.25, .05), "camaleon": Timbre(260, 1.15, .3),
    "capibara": Timbre(125, .85, .1), "CC": Timbre(330, 1.1, .45), "ciborg_svg": Timbre(150, 1.0, .35),
    "cthulhu": Timbre(50, .6, .75), "cuter": Timbre(300, 1.3, .5), "dave": Timbre(165, .95, .55),
    "demonio_negro": Timbre(75, .72, .7), "diego": Timbre(140, .95, .15), "explorador": Timbre(240, 1.1, .1),
    "garou": Timbre(110, .88, .45), "goku": Timbre(250, 1.05, .15), "iride": Timbre(350, 1.2, 0),
    "isaac": Timbre(460, 1.3, .2), "jesus": Timbre(130, .95, .03), "julius": Timbre(145, .95, .08),
    "kira": Timbre(118, .92, .1), "kobeni": Timbre(370, 1.18, .2), "lobo_oveja": Timbre(85, .78, .6),
    "luchador_svg": Timbre(115, .85, .5), "luffy": Timbre(290, 1.1, .2), "mago": Timbre(155, .8, .35),
    "makima": Timbre(215, 1.1, 0), "morado": Timbre(400, 1.2, .03), "mutante": Timbre(190, 1.25, .6),
    "pollito": Timbre(620, 1.6, .05), "pulpitos": Timbre(520, 1.4, .05), "rizos": Timbre(310, 1.15, .1),
    "santa_y_krampus": Timbre(100, .85, .2), "santa_y_krampus/otra": Timbre(56, .66, .9),
    "satanas": Timbre(160, .98, .03), "satanas/otra": Timbre(48, .58, .85), "serafin": Timbre(340, 1.05, .02),
    "silbon": Timbre(1150, silba=True), "simio": Timbre(205, .9, .5), "tux": Timbre(270, 1.25, .3),
    "yoruichi": Timbre(200, 1.05, .12),
}


def timbre(quien: str) -> Timbre:
    """La voz de una mascota por su carpeta (``…/otra``, la de su otra forma)."""
    azar = random.Random(quien)
    return VOCES.get(quien) or Timbre(110 * 4 ** azar.random(), azar.uniform(.85, 1.3), azar.uniform(0, .4))


def _resuena(hz: float, radio: float) -> tuple[float, float]:
    """Lo que se realimenta un filtro que resuena ahí, y la entrada con la que no se pasa de 1."""
    giro = 2 * math.pi * hz / _RITMO
    return 2 * radio * math.cos(giro), (1 - radio) * math.sqrt(1 - 2 * radio * math.cos(2 * giro) + radio * radio)


def silaba(voz: Timbre, vocal: int, ms: float, fuerte: bool = False, final: bool = False) -> Iterator[float]:
    """Una consonante cualquiera y la vocal, de -1 a 1. Nunca suena dos veces igual."""
    total = max(1, int(_RITMO * ms / 1000))
    tono = voz.tono * random.uniform(.87, 1.15) * (1.25 if fuerte else 1)
    cae = random.uniform(.18, .3) if final else random.uniform(-.12, .2)  # sube o baja mientras la dice
    golpe = random.choice((0, .25, .6))  # lo que tiene de consonante
    vocales = [f * voz.garganta for f in _VOCALES[vocal % len(_VOCALES)]]
    radios = [math.exp(-math.pi * ancho / _RITMO) for ancho in (90 * voz.garganta, 130 * voz.garganta)]
    entrada, salida = .008 * _RITMO, total * .65 if final else min(.03 * _RITMO, total / 3)
    fase, vuelta, flojo = 0.0, 0, 1.0
    a1 = a2 = b1 = b2 = ca = cb = ga = gb = 0.0
    for n in range(total):
        if n % 48 == 0:  # la boca se abre hacia la vocal
            abre = min(1.0, n / (.035 * _RITMO))
            (ca, ga), (cb, gb) = (_resuena(desde + (f - desde) * abre, r)
                                  for r, f, desde in zip(radios, vocales, (250 * voz.garganta, 1500 * voz.garganta)))
            paso = tono * (1 - cae * n / total) / _RITMO
        fase += paso
        if fase >= 1:
            fase -= 1
            vuelta += 1
            # Las cuerdas de una voz ronca no dan dos golpes seguidos iguales.
            flojo = 1 - voz.ronca * (.55 if vuelta % 2 else random.uniform(0, .3))
        volumen = min(1.0, n / entrada, (total - n) / salida)
        if final:
            volumen *= math.sqrt(volumen)  # se apaga sin escalón
        aire = random.uniform(-1, 1)
        if voz.silba:
            yield volumen * (.5 * math.sin(2 * math.pi * fase) + .03 * aire)
            continue
        fuente = (1 - 2 * fase) * flojo + aire * (.25 * voz.ronca + golpe * max(0.0, 1 - n / (.022 * _RITMO)))
        a1, a2 = fuente * ga + ca * a1 - radios[0] ** 2 * a2, a1
        b1, b2 = fuente * gb + cb * b1 - radios[1] ** 2 * b2, b1
        yield volumen * math.tanh(3 * (a1 + .8 * b1 + .05 * fuente)) * (1 if fuerte else .8)


class Voz:
    """Suena desde su propio hilo: la barra nunca espera al audio."""

    def __init__(self, open_stream=None) -> None:
        self._abrir = open_stream or (lambda: _Stream("Mascota", latency_ms=30))
        self._cola: queue.Queue[Iterator[float] | None | bool] = queue.Queue()
        self._hilo: threading.Thread | None = None
        self._avisado = False

    def decir(self, quien: str, boca: int, ms: float, fuerte: bool = False, final: bool = False) -> None:
        """La sílaba de esa boca, en vez de la que estuviera sonando. Con la 0, la callada, solo abre el canal."""
        if self._hilo is None:
            self._hilo = threading.Thread(target=self._run, name="jugoo-voz", daemon=True)
            self._hilo.start()
        self._cola.put(silaba(timbre(quien), boca - 1, ms, fuerte, final) if boca else iter(()))

    def callar(self) -> None:
        """Lo que esté sonando se desvanece en 70 ms."""
        if self._hilo is not None:
            self._cola.put(None)

    def close(self) -> None:
        if self._hilo is not None:
            self._cola.put(False)
            self._hilo.join(timeout=2.0)
            self._hilo = None

    def _run(self) -> None:
        canal, suena, callado, quedan = None, iter(()), 0, 0  # ``quedan``: bloques hasta cerrar, si la han callado
        while True:
            try:
                orden = self._cola.get(block=canal is None)
                callado, quedan = 0, 0
                if orden is None and canal is not None:
                    orden, quedan = suena, _DESVANECE + _VACIA
            except queue.Empty:
                orden = suena
                callado += 1
                quedan -= quedan > 0
            if not orden or callado > _OLVIDADA or callado and quedan == 1:
                if canal is not None:
                    canal.close()
                    canal = None
                if orden is False:
                    return
                continue
            suena = orden
            try:
                canal = canal or self._abrir()
                if not self._cola.empty():
                    continue  # se abrió tarde: lo atrasado ya no va con su boca
                fuerza, baja = 32767 * _VOLUMEN, 0.0
                if quedan:
                    fuerza, baja = (max(0, q - _VACIA) / _DESVANECE * fuerza for q in (quedan, quedan - 1))
                    baja = (fuerza - baja) / _BLOQUE
                bloque = array("h", (round((fuerza - baja * n) * m) for n, m in enumerate(islice(suena, _BLOQUE)) for _ in (0, 1)))
                bloque.extend([0] * (2 * _BLOQUE - len(bloque)))
                canal.write(bloque.tobytes())  # espera a que haya sitio: es lo que marca el paso
            except OSError as error:
                if canal is not None:
                    canal.close()
                    canal = None
                if not self._avisado:
                    self._avisado = True
                    print(f"shell: mascota sin voz: {error}")
