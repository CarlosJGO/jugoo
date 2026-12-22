"""Máquina de estados del gato: qué estado toca y qué cuadro se ve.

No tiene temporizadores ni conoce GTK: quien la usa pregunta
``actualizar(ahora)`` y recibe el cuadro y cuánto falta para el siguiente
cambio (``None`` = quieto). Así hay un solo temporizador, y solo mientras algo
se mueve. Los tiempos son milisegundos de un reloj monótono.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from .gatos import (
    BAILAR,
    CAMINAR,
    CARICIA,
    DESPEDIR,
    IDLE,
    PENSAR,
    SALUDAR,
    TECLEAR,
    Gato,
)

# De mayor a menor. Los estados que un gato no tiene se saltan.
PRIORIDAD = (DESPEDIR, SALUDAR, CARICIA, TECLEAR, PENSAR, BAILAR, CAMINAR, IDLE)
# Se ven una vez al dispararse; los demás duran lo que dure su motivo.
UNA_VEZ = (DESPEDIR, SALUDAR, CARICIA, CAMINAR)


@dataclass(frozen=True)
class Ritmo:
    ms: int  # lo que dura cada cuadro
    # Quieto en el primer cuadro antes de cada vuelta.
    pausa: int = 0
    # Los de una vez repiten vueltas enteras hasta durar al menos esto: así un
    # gato con dos cuadros saluda tanto rato como uno con ocho.
    minimo: int = 0


RITMOS = {
    IDLE: Ritmo(500, pausa=4_000),
    PENSAR: Ritmo(500),
    BAILAR: Ritmo(340),
    CAMINAR: Ritmo(160, minimo=2_500),
    SALUDAR: Ritmo(280, minimo=2_200),
    CARICIA: Ritmo(300, minimo=1_500),
    DESPEDIR: Ritmo(320, minimo=1_200),
}
# Tras despedirse se queda en el último cuadro mientras el equipo se apaga; si
# al final no se apaga, vuelve solo.
DESPEDIDA_HASTA = 15_000

# Con uno o dos cuadros, ``teclear`` son las patas: bajan al pulsar y suben al
# soltar, y una pulsación muy corta se ve al menos esto.
PATAS_MINIMO = 60
# Con tres o más es una animación: sigue ante el teclado entre tecla y tecla.
TECLEO_SIGUE = 1_200


class Animador:
    def __init__(self, gato: Gato) -> None:
        self.gato = gato
        self.musica = False
        self.pensando = False
        # Detrás de una pantalla completa: ni reposo ni bucles.
        self.quieto = False
        # (instante de un golpe par, ms entre golpes) de la música, si se conoce.
        self.pulso: tuple[float, float] | None = None
        self.estado = IDLE
        self._desde: int | None = None  # hasta el primer cuadro
        self._teclas = 0
        self._pulsado = 0
        self._tecleo_hasta: float = -1
        self._puntual = ""
        self._puntual_desde = 0

    def cambiar_gato(self, gato: Gato) -> None:
        """Otro gato en la misma situación: sigue haciendo lo mismo si sabe."""
        self.gato = gato

    # —— lo que pasa ——
    def tecla(self, ahora: int) -> None:
        self._teclas += 1
        self._pulsado = ahora
        self._tecleo_hasta = math.inf

    def soltar(self, ahora: int) -> None:
        """Ya no queda ninguna tecla pulsada."""
        if self._tecleo_hasta != math.inf:
            return
        if len(self.gato.estados.get(TECLEAR, ())) > 2:
            self._tecleo_hasta = ahora + TECLEO_SIGUE
        else:
            self._tecleo_hasta = max(ahora, self._pulsado + PATAS_MINIMO)

    def olvidar_teclas(self) -> None:
        self._tecleo_hasta = -1

    def disparar(self, estado: str, ahora: int) -> bool:
        """Empieza un estado de una vez, salvo que se esté viendo otro más importante."""
        if estado not in UNA_VEZ or not self.gato.tiene(estado):
            return False
        actual = self._puntual_vigente(ahora)
        if actual == DESPEDIR or (actual and PRIORIDAD.index(actual) < PRIORIDAD.index(estado)):
            return False
        self._puntual, self._puntual_desde = estado, ahora
        return True

    def cancelar(self) -> None:
        """Corta el saludo, la despedida, la caricia o el paseo en curso."""
        self._puntual = ""

    def duracion(self, estado: str) -> int:
        """Lo que tarda en verse entero un estado de una vez."""
        ritmo = RITMOS[estado]
        vuelta = len(self.gato.estados.get(estado, ())) * ritmo.ms
        return vuelta * max(1, math.ceil(ritmo.minimo / vuelta)) if vuelta else 0

    # —— lo que se ve ——
    def _puntual_vigente(self, ahora: int) -> str:
        if self._puntual:
            fin = DESPEDIDA_HASTA if self._puntual == DESPEDIR else self.duracion(self._puntual)
            if not self.gato.tiene(self._puntual) or ahora - self._puntual_desde >= fin:
                self._puntual = ""
        return self._puntual

    def _elegir(self, ahora: int) -> str:
        activos = {self._puntual_vigente(ahora), IDLE}
        if ahora < self._tecleo_hasta:
            activos.add(TECLEAR)
        if self.pensando:
            activos.add(PENSAR)
        if self.musica:
            activos.add(BAILAR)
        return next(e for e in PRIORIDAD if e in activos and (e == IDLE or self.gato.tiene(e)))

    def actualizar(self, ahora: int) -> tuple[Path | None, int | None]:
        """(cuadro, ms hasta el próximo cambio o ``None`` si se queda quieto)."""
        estado = self._elegir(ahora)
        if estado != self.estado or self._desde is None:
            self.estado, self._desde = estado, ahora
        lista = self.gato.estados.get(estado, ())
        if not lista:
            return None, None
        if estado == TECLEAR:
            espera = None if self._tecleo_hasta == math.inf else max(1, int(self._tecleo_hasta - ahora))
            return lista[(self._teclas - 1) % len(lista)], espera
        ritmo = RITMOS[estado]
        if estado in UNA_VEZ:
            pasado = ahora - self._puntual_desde
            if estado == DESPEDIR and pasado >= self.duracion(estado):
                return lista[-1], DESPEDIDA_HASTA - pasado
            return lista[pasado // ritmo.ms % len(lista)], ritmo.ms - pasado % ritmo.ms
        if len(lista) == 1 or self.quieto:
            return lista[0], None
        if estado == BAILAR and self.pulso is not None:
            # Dos cuadros por golpe, contados desde el golpe: van con el vaivén.
            instante, periodo = self.pulso
            medios = (ahora - instante) / (periodo / 2)
            falta = (math.floor(medios) + 1 - medios) * periodo / 2
            return lista[math.floor(medios) % len(lista)], max(1, math.ceil(falta))
        pasado = (ahora - self._desde) % (ritmo.pausa + len(lista) * ritmo.ms) - ritmo.pausa
        if pasado < 0:
            return lista[0], -pasado
        return lista[pasado // ritmo.ms], ritmo.ms - pasado % ritmo.ms
