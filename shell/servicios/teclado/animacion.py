"""Máquina de estados del gato: qué estado toca y qué cuadro se ve.

No tiene temporizadores ni conoce GTK: quien la usa pregunta
``actualizar(ahora)`` y recibe el cuadro y cuánto falta para el siguiente
cambio (``None`` = quieto). Así hay un solo temporizador, y solo mientras algo
se mueve. Los tiempos son milisegundos de un reloj monótono.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from pathlib import Path

from .gatos import (
    BAILAR,
    CAMINAR,
    CARICIA,
    DESPEDIR,
    HABLANDO,
    IDLE,
    PENSAR,
    SALUDAR,
    TECLEAR,
    TRANSICION,  # noqa: F401  (lo leen de aquí)
    CAMBIO, CON_DUENO, OTRA, OTRA_CARICIA, VOLVER, Gato,
)

# De mayor a menor. Los estados que un gato no tiene se saltan.
PRIORIDAD = (DESPEDIR, SALUDAR, CARICIA, HABLANDO, TECLEAR, PENSAR, BAILAR, CAMINAR, IDLE)
# Se ven una vez al dispararse; los demás duran lo que dure su motivo.
UNA_VEZ = (DESPEDIR, SALUDAR, CARICIA, CAMINAR)


@dataclass(frozen=True)
class Ritmo:
    ms: int  # lo que dura cada cuadro
    # Quieto en el primer cuadro antes de cada vuelta. El reposo la cambia por
    # un rango (``descansar``).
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
    OTRA: Ritmo(400),
    OTRA_CARICIA: Ritmo(300, minimo=1_500),
    VOLVER: Ritmo(160),
    CAMBIO: Ritmo(200),
}
# De paseo por la barra va más ligero que caminando en el sitio.
PASO_VIAJE = 120
VELOCIDAD_VIAJE = 80  # px por segundo

# Tras despedirse se queda en el último cuadro mientras el equipo se apaga; si
# al final no se apaga, vuelve solo.
DESPEDIDA_HASTA = 15_000

# Con uno o dos cuadros, ``teclear`` son las patas: bajan al pulsar y suben al
# soltar, y una pulsación muy corta se ve al menos esto.
PATAS_MINIMO = 60
# Con tres o más es una animación: sigue ante el teclado entre tecla y tecla.
TECLEO_SIGUE = 1_200
# Con las patas sueltas espera un poco con ellas en alto antes de descansar.
PATAS_ESPERAN = 500

# Los que son dos y se turnan cambian solos, en reposo, a los tantos ms o a las tantas
# teclas y clics, lo que llegue antes; las dos cosas, al azar entre estos.
TURNO_MS = (180_000, 600_000)
TURNO_TOQUES = (150, 400)
# Pensar es a veces un segundo (cargar una página): por menos de esto no se cambia de forma.
PENSAR_CAMBIA = 2_000


class Animador:
    def __init__(self, gato: Gato) -> None:
        self.gato = self.armario = gato  # ``gato``, con la ropa que lleva; ``armario``, el que tiene los trajes
        self.habla_hasta: float = -1
        self.musica = False
        self.pensando = False
        self._quieto = False
        # Los estados por piezas los mueve la barra; si no puede, van por cuadros.
        self.por_piezas = True
        # (carpeta de las piezas, ms de una vuelta) de lo que se está moviendo así.
        self.fluido: tuple[Path, int] | None = None
        # (instante de un golpe par, ms entre golpes) de la música, si se conoce.
        self.pulso: tuple[float, float] | None = None
        self._descanso = (RITMOS[IDLE].pausa,) * 2  # entre cuántos ms descansa
        self._pausa = RITMOS[IDLE].pausa  # lo que toca esta vez
        self.estado = IDLE
        self._desde: int | None = None  # hasta el primer cuadro
        self._teclas = 0
        self._pulsado = 0
        self._tecleo_hasta: float = -1
        self._visto = 0  # cuándo se miró por última vez
        self._puntual = ""
        self._puntual_desde = 0
        self._en_puerta = False  # espera en su primer cuadro a que lo disparen
        self._viaje = 0  # ms que dura el paseo por la barra en curso
        self.otra = False  # está en su otra forma
        self._vuelve: int | None = None  # desde cuándo vuelve de ella
        self._camino = VOLVER  # hacia dónde cambia: a la otra (``cambio``) o de vuelta
        self._elegida: bool | None = None  # la forma que le pidieron: mientras dure la música o el pensar, no la quitan
        self._piensa_desde: int | None = None
        self._turno = (0, 0)  # (cuándo, a las cuántas teclas) cambia solo; (0, 0), por sortear

    def cambiar_gato(self, gato: Gato) -> None:
        """Otro gato en la misma situación: sigue haciendo lo mismo si sabe."""
        self.gato = self.armario = gato
        self.otra, self._vuelve = False, None
        self._camino, self._turno, self._elegida = VOLVER, (0, 0), None
        if gato.tiene(OTRA):
            self._desde = None  # que no aparezca ya cambiado

    def _vestir(self) -> None:
        """Ha acabado un reposo: lleva puesto el siguiente traje, y tras el último, ninguno."""
        if self.armario.trajes:
            ropa = (self.armario, *self.armario.trajes)
            self.gato = ropa[(next(i for i, g in enumerate(ropa) if g is self.gato) + 1) % len(ropa)]

    def descansar(self, minimo: int, maximo: int) -> bool:
        """En reposo se queda quieto entre estos ms, al azar, antes de cada
        vuelta. Devuelve si cambia algo; el descanso en curso empieza de nuevo."""
        rango = (minimo, max(minimo, maximo))
        if rango == self._descanso:
            return False
        self._descanso = rango
        if self.estado == IDLE:
            self._desde = None
        return True

    @property
    def quieto(self) -> bool:
        """Detrás de una pantalla completa: ni reposo ni bucles."""
        return self._quieto

    @quieto.setter
    def quieto(self, quieto: bool) -> None:
        self._quieto = quieto
        if self.gato.tiene(OTRA):
            self._desde = None  # al volver a verse, el cambio de forma empieza de nuevo

    # —— lo que pasa ——
    def tecla(self, ahora: int) -> None:
        self._teclas += 1
        self._pulsado = ahora
        self._tecleo_hasta = math.inf

    def soltar(self, ahora: int) -> None:
        """Ya no queda ninguna tecla pulsada."""
        if self._tecleo_hasta != math.inf:
            return
        if self.gato.patas:
            self._tecleo_hasta = ahora + PATAS_ESPERAN
        elif len(self.gato.estados.get(TECLEAR, ())) > 2:
            self._tecleo_hasta = ahora + TECLEO_SIGUE
        else:
            self._tecleo_hasta = max(ahora, self._pulsado + PATAS_MINIMO)

    def hablar(self, ms: int, ahora: int) -> None:
        """Mueve la boca durante ``ms``; 0 lo calla. Si está saludando, empieza al acabar."""
        if ms and self._puntual_vigente(ahora) and not self._en_puerta:
            ahora = max(ahora, self._puntual_desde + (self._viaje or self.duracion(self._puntual)))
        self.habla_hasta = ahora + ms if ms else -1

    @property
    def tecleando(self) -> bool:
        """También mientras habla: las patas van por su cuenta."""
        return self.estado == TECLEAR or self.estado == HABLANDO and self._tecleo_hasta > self._visto

    def olvidar_teclas(self) -> None:
        self._tecleo_hasta = -1

    def disparar(self, estado: str, ahora: int) -> bool:
        """Empieza un estado de una vez, salvo que se esté viendo otro más importante."""
        if estado not in UNA_VEZ or not self.gato.tiene(estado):
            return False
        actual = self._puntual_vigente(ahora)
        if self._viaje and estado != DESPEDIR:
            return False
        if actual == DESPEDIR or (actual and PRIORIDAD.index(actual) < PRIORIDAD.index(estado)):
            return False
        if actual == estado and self._piezas(estado) and not self._en_puerta:
            return True  # por piezas acaba lo que está contando: empezar otra vez sería un salto
        # Si está volviendo de su otra forma, empieza al llegar.
        desde = ahora if self._vuelve is None else max(ahora, self._vuelve + self.duracion(self._camino))
        self._puntual, self._puntual_desde, self._viaje = estado, desde, 0
        self._en_puerta = False
        return True

    def preparar(self, estado: str, ahora: int) -> bool:
        """Se queda en el primer cuadro de un estado de una vez hasta que lo
        disparen: así, quien aún no se ve no enseña antes el reposo."""
        if self.gato.tiene(CAMBIO):
            self.otra, self._vuelve = estado in self.gato.suyos, None  # nadie ve el cambio
        self._en_puerta = self.disparar(estado, ahora)
        return self._en_puerta

    def transformar(self, ahora: int) -> bool:
        """Le piden que cambie de forma: ya, haga lo que haga, salvo pasear, despedirse o estar cambiando."""
        gato = self.gato
        if not gato.dos_almas or self.quieto or self._vuelve is not None or self._viaje or self._puntual_vigente(ahora) == DESPEDIR:
            return False
        if not gato.tiene(CAMBIO) and self.estado == IDLE and self._desde is not None and 0 <= self._cambiando(ahora) < 1:
            return False  # ya está cambiando él solo
        self.cancelar()
        self.olvidar_teclas()
        elegida = not self.otra
        self._esperar_forma(ahora, (CAMBIO if gato.tiene(CAMBIO) else IDLE) if elegida else VOLVER)
        self._elegida, self._turno = elegida, (0, 0)
        if not gato.tiene(CAMBIO):
            self.otra = False
            if elegida:  # su cambio es el reposo: que empiece sin descansar
                self.estado, self._desde, self._pausa = IDLE, ahora, 0
        return True

    def viajar(self, distancia: float, ahora: int) -> int:
        """Camina ``distancia`` px por la barra: vueltas enteras, para no acabar
        a media zancada. Hasta que llega no hace otra cosa, salvo despedirse.
        Devuelve lo que tarda, o 0 si ahora no puede."""
        if self._viaje or ahora < self.habla_hasta or not self.disparar(CAMINAR, ahora):
            return 0
        vuelta = len(self._marcha()[1]) * PASO_VIAJE
        self._viaje = 2 * self.pose + vuelta * max(1, math.ceil(distancia * 1000 / VELOCIDAD_VIAJE / self.gato.prisa / vuelta))
        return self._viaje

    @property
    def viaje(self) -> int:
        return self._viaje if self._vuelve is None else 0  # antes de salir recupera su forma

    def _marcha(self) -> tuple[tuple[Path, ...], tuple[Path, ...]]:
        """Los cuadros de transformarse y los de caminar en bucle."""
        lista = self.gato.estados.get(CAMINAR, ())
        corte = self.gato.transicion if len(lista) > self.gato.transicion else 0
        return lista[:corte], lista[corte:]

    @property
    def pose(self) -> int:
        """Los ms que tarda en transformarse al empezar un paseo, y al acabarlo."""
        return len(self._marcha()[0]) * PASO_VIAJE

    def _paso(self, pasado: int, total: int, ms: int) -> int:
        """Qué cuadro de ``caminar`` toca: transformarse, vueltas y destransformarse."""
        ida, bucle = map(len, self._marcha())
        paso, quedan = pasado // ms, (total - 1 - pasado) // ms
        if min(paso, quedan) < ida:
            return min(paso, quedan)
        return ida + (paso - ida) % bucle

    def cancelar(self) -> None:
        """Corta el saludo, la despedida, la caricia o el paseo en curso."""
        self._puntual = ""
        self._viaje = 0
        self._en_puerta = False

    def duracion(self, estado: str) -> int:
        """Lo que tarda en verse entero un estado de una vez."""
        if estado == CARICIA and self.otra and self.gato.tiene(OTRA_CARICIA):
            estado = OTRA_CARICIA
        ritmo = RITMOS[estado]
        extra, cuadros = 0, len(self.gato.estados.get(estado, ()))
        if estado == CAMINAR:
            ida, bucle = self._marcha()
            extra, cuadros = 2 * len(ida) * ritmo.ms, len(bucle)
        vuelta = cuadros * ritmo.ms
        if estado != CAMINAR and (piezas := self._piezas(estado)):
            vuelta = piezas[1]
        return extra + vuelta * max(1, math.ceil(ritmo.minimo / vuelta)) if vuelta else 0

    # —— lo que se ve ——
    def _piezas(self, estado: str) -> tuple[Path, int] | None:
        return self.gato.fluidos.get(estado) if self.por_piezas else None

    def _puntual_vigente(self, ahora: int) -> str:
        if self._puntual:
            fin = DESPEDIDA_HASTA if self._puntual == DESPEDIR else self._viaje or self.duracion(self._puntual)
            if not self.gato.tiene(self._puntual) or not self._en_puerta and ahora - self._puntual_desde >= fin:
                self.cancelar()
        return self._puntual

    def _elegir(self, ahora: int) -> str:
        activos = {self._puntual_vigente(ahora), IDLE}
        if self._viaje:
            return CAMINAR
        if ahora < self.habla_hasta and not self._quieto:
            activos.add(HABLANDO)
        if ahora < self._tecleo_hasta:
            activos.add(TECLEAR)
        if not self.pensando:
            self._piensa_desde = None
        elif not self._aplazado(ahora):
            activos.add(PENSAR)
        if self.musica:
            activos.add(BAILAR)
        if not self.musica and not self.pensando:
            self._elegida = None
        elif self._elegida is not None:
            activos -= {e for e in (PENSAR, BAILAR) if (e in self.gato.suyos) != self._elegida}
        return next(e for e in PRIORIDAD if e in activos and (e == IDLE or self.gato.tiene(e)))

    def _aplazado(self, ahora: int) -> int:
        """Los ms que faltan para que pensar valga un cambio de forma; 0 si ya vale o no hace falta."""
        if self._piensa_desde is None:
            self._piensa_desde = ahora
        if not self.gato.tiene(CAMBIO) or self.quieto or self.otra == (PENSAR in self.gato.suyos):
            return 0
        return max(0, self._piensa_desde + PENSAR_CAMBIA - ahora)

    def _turnarse(self, estado: str, ahora: int) -> str:
        """Lo que toca si son dos que se turnan: cada uno hace lo suyo, y los dos descansan, teclean, hablan y se dejan
        acariciar. Quien llega se queda. Mientras cambia no hace otra cosa."""
        if self._vuelve is not None:
            if ahora - self._vuelve < self.duracion(self._camino) and not self.quieto:
                return self._camino
            self.otra, self._vuelve = self._camino == CAMBIO, None
        if self._turno == (0, 0):
            self._turno = ahora + random.randint(*TURNO_MS), self._teclas + random.randint(*TURNO_TOQUES)
        quiere = self.otra
        if estado in CON_DUENO:
            quiere = estado in self.gato.suyos
        elif estado == IDLE and (ahora >= self._turno[0] or self._teclas >= self._turno[1]):
            quiere = not quiere
        if quiere != self.otra:
            self._turno = (0, 0)
            if self.quieto:
                self.otra = quiere  # nadie lo ve
            else:
                self._esperar_forma(ahora, CAMBIO if quiere else VOLVER)
                return self._camino
        return {IDLE: OTRA, CARICIA: OTRA_CARICIA}.get(estado, estado) if self.otra else estado

    def _esperar_forma(self, ahora: int, camino: str) -> None:
        """Empieza a cambiar: lo que le pidieron espera a que llegue."""
        self._vuelve, self._camino, self._elegida = ahora, camino, None
        tarda = self.duracion(self._camino)
        self._puntual_desde += tarda
        if self.habla_hasta > ahora:
            self.habla_hasta += tarda

    def _en_otra(self, ahora: int) -> bool:
        """Pasada la mitad del cambio ya no hay marcha atrás."""
        if self.estado == self.gato.cambia and self._desde is not None and self.gato.tiene(OTRA) and not self.quieto:
            self.otra = self._cambiando(ahora) >= .5
        return self.otra

    def _cambiando(self, ahora: int) -> float:
        """Cuánto lleva del cambio: 1 es que ya ha acabado."""
        cambia = self.gato.cambia
        pasado = ahora - self._desde - (self._pausa if cambia == IDLE else 0)
        return pasado / max(1, self.duracion(cambia))

    def _descansa(self, estado: str) -> int:
        """Los ms que se queda quieto esta vez; en su otra forma no hay por qué tardar más."""
        ms = random.randint(*self._descanso)
        return round(ms / self.gato.espera) if estado == OTRA else ms

    def _forma(self, estado: str, ahora: int) -> str:
        """Lo que toca de verdad si este gato tiene otra forma: en ella descansa, teclea
        si tiene con qué y se deja acariciar; para lo demás vuelve antes a la suya."""
        if not self.gato.tiene(OTRA):
            return estado
        if self.gato.tiene(CAMBIO):
            return self._turnarse(estado, ahora)
        if self.quieto:
            self.otra, self._vuelve = False, None
            return estado
        if self._vuelve is not None:
            if ahora - self._vuelve < self.duracion(self._camino):
                if self._camino != VOLVER:
                    self._en_otra(ahora)
                return self._camino
            self._vuelve = None
        if not self._en_otra(ahora):
            return estado
        if estado == IDLE or estado == TECLEAR and self.gato.otra_patas:
            if self.estado == IDLE == self.gato.cambia and self._cambiando(ahora) < 1:
                return IDLE  # que acabe de cambiar
            return OTRA if estado == IDLE else TECLEAR
        if estado == CARICIA and self.gato.tiene(OTRA_CARICIA):
            return OTRA_CARICIA
        if estado == CARICIA == self.gato.cambia:
            if self.estado == CARICIA:
                return CARICIA  # que acabe de cambiar
            self.cancelar()  # otra caricia solo lo devuelve
        self.otra = False
        if not self.duracion(VOLVER):
            return estado
        self._esperar_forma(ahora, VOLVER)
        return VOLVER

    def actualizar(self, ahora: int) -> tuple[Path | None, int | None]:
        """(cuadro, ms hasta el próximo cambio o ``None`` si se queda quieto).

        Mientras algo va por piezas (``fluido``) el cuadro no cambia.
        """
        cuadro, espera = self._mirar(ahora)
        if self.pensando and (falta := self._aplazado(ahora)):
            espera = falta if espera is None else min(espera, falta)
        return cuadro, espera

    def _mirar(self, ahora: int) -> tuple[Path | None, int | None]:
        self.fluido = None
        self._visto = ahora
        estado = self._forma(self._elegir(ahora), ahora)
        if estado != self.estado or self._desde is None:
            if self.armario.trajes and self.estado == IDLE and self._desde is not None and not self.quieto and self._cambiando(ahora) >= .5:
                self._vestir()  # lo interrumpen pasada la mitad: ya se había cambiado
            # Recién cambiado se estrena sin esperar.
            self._pausa = 0 if estado == OTRA and self.estado == self.gato.cambia else self._descansa(estado)
            self.estado, self._desde = estado, ahora
        lista = self.gato.estados.get(estado, ())
        if not lista:
            return None, None
        if estado == HABLANDO:
            # La boca la mueve la barra (``habla``). Se despierta también al dejar de teclear.
            fin = self.habla_hasta if self._tecleo_hasta <= ahora else min(self.habla_hasta, self._tecleo_hasta)
            return self.gato.estados[OTRA if self.otra else IDLE][0], max(1, int(fin - ahora))
        if estado == TECLEAR:
            espera = None if self._tecleo_hasta == math.inf else max(1, int(self._tecleo_hasta - ahora))
            if self.otra:
                return self.gato.estados[OTRA][0], espera
            # En capas el cuadro no cambia: las patas las mueve la barra.
            return lista[0 if self.gato.patas else (self._teclas - 1) % len(lista)], espera
        ritmo = RITMOS[estado]
        if estado in UNA_VEZ or estado in (OTRA_CARICIA, VOLVER, CAMBIO):
            if self._en_puerta and estado not in (VOLVER, CAMBIO):
                return lista[0], None
            pasado = ahora - (self._vuelve if estado in (VOLVER, CAMBIO) else self._puntual_desde)
            if estado == DESPEDIR and pasado >= self.duracion(estado):
                return lista[-1], DESPEDIDA_HASTA - pasado
            paso = PASO_VIAJE if self._viaje else ritmo.ms
            if estado == CAMINAR:
                total = self._viaje or self.duracion(estado)
                cual = self._paso(pasado, total, paso)
                ida, bucle = map(len, self._marcha())
                if cual >= ida and (piezas := self._piezas(estado)):
                    # Todo el bucle de un tirón, hasta que toque destransformarse.
                    self.fluido = (piezas[0], bucle * paso)
                    return lista[ida], max(1, total - ida * paso - pasado)
            elif piezas := self._piezas(estado):
                self.fluido = piezas
                return lista[0], max(1, self.duracion(estado) - pasado)
            else:
                cual = pasado // paso % len(lista)
            return lista[cual], paso - pasado % paso
        if len(lista) == 1 or self.quieto:
            return lista[0], None
        piezas = self._piezas(estado)
        if piezas and estado not in (IDLE, OTRA):
            # Un bucle: la barra lo lleva sola, y el baile, con el pulso.
            self.fluido = piezas
            return lista[0], None
        if estado == BAILAR and self.pulso is not None:
            # Dos cuadros por golpe, contados desde el golpe: van con el vaivén.
            instante, periodo = self.pulso
            medios = (ahora - instante) / (periodo / 2)
            falta = (math.floor(medios) + 1 - medios) * periodo / 2
            return lista[math.floor(medios) % len(lista)], max(1, math.ceil(falta))
        if estado not in (IDLE, OTRA):
            pasado = (ahora - self._desde) % (len(lista) * ritmo.ms)
            return lista[pasado // ritmo.ms], ritmo.ms - pasado % ritmo.ms
        # Reposo: quieto un rato, una vuelta, y a sortear el siguiente rato.
        vuelta = piezas[1] if piezas else len(lista) * ritmo.ms
        while ahora - self._desde >= self._pausa + vuelta:
            self._desde += self._pausa + vuelta
            self._pausa = self._descansa(estado)
            self._vestir()
            lista, piezas = self.gato.estados[estado], self._piezas(estado)
        pasado = ahora - self._desde - self._pausa
        if pasado < 0:
            return lista[0], -pasado
        if piezas:
            self.fluido = piezas
            return lista[0], vuelta - pasado
        return lista[pasado // ritmo.ms], ritmo.ms - pasado % ritmo.ms
