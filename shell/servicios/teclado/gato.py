"""El gato de la barra: junta el teclado, las señales y la máquina de estados.

No dibuja nada: la barra Qt lee ``cuadro`` cada vez que se emite
``keyboard_cat_frame``. También cambia de gato cada cierto tiempo o número de
pulsaciones; el elegido en Configuración sigue siendo el de base.
"""

from __future__ import annotations

from pathlib import Path
import random
import time
from typing import Callable

from gi.repository import GLib

from ... import config as shell_config
from ...eventbus import EventBus
from .actividad import KEY_PRESS, KEY_RELEASE, KEY_RESET, KEYBOARD_ACTIVITY, KEYBOARD_LISTENER_STATUS, lado
from .animacion import Animador
from .gatos import CAMBIO, CAMINAR, CARICIA, DESPEDIR, HABLANDO, IDLE, OTRA, OTRA_HABLANDO, PENSAR, SALUDAR, VOLVER, available_cats, cargar_gato, cat_dir, nombres
from .senales import AvisoDesbloqueo, AvisoSesion, CargaPagina
from .vigia_ia import VigiaIA

CUADRO_CAMBIADO = "keyboard_cat_frame"
# {"down": [izquierda, derecha], "hit": pata que golpea o -1}: nunca qué tecla fue.
PATAS_CAMBIADAS = "keyboard_cat_paws"

ROTATION_OFF = "off"
ROTATION_TIME = "time"
ROTATION_PRESSES = "presses"

# Con el paseo por la barra apagado, cada cuánto camina en su sitio: al azar
# entre estos segundos.
PASEO_S = (120, 420)


def _ahora() -> int:
    return GLib.get_monotonic_time() // 1000


class GatoTeclado:
    def __init__(self, bus: EventBus, bloqueada: Callable[[], bool] = lambda: False) -> None:
        self._bus = bus
        self._base = str(shell_config.KEYBOARD_CAT_STYLE or "")
        self.animador = Animador(cargar_gato(cat_dir(self._base)))
        self.cuadro: Path | None = None
        self._pulsadas: dict[int, int] = {}  # tecla -> pata que la pulsa
        self._ultima_pata = 1
        self._cuadro_id = 0
        self._viaje_visto = 0
        self._desfase = 0.0  # del reloj monótono al de pared, al empezar a hablar
        self._paseo_id = 0
        self._activo = False
        self._rotacion: tuple[str, int, int] = (ROTATION_OFF, 0, 0)
        self._rotacion_id = 0
        self._faltan = 0
        self._siguiente_gato: Path | None = None  # el que saldrá al acabar el paseo
        self._golpe: tuple[float, ...] = ()
        self._sesion = AvisoSesion(self.despedir, self._volver_de_suspender)
        self._desbloqueo = AvisoDesbloqueo(bus, bloqueada, self.saludar)
        self._motivos: set[str] = set()  # por qué piensa: puede haber más de uno
        self._pagina = CargaPagina(bus, lambda si: self._pensar("pagina", si))
        self._ia = VigiaIA(lambda si: self._pensar("ia", si))
        self._descansar()
        self.actualizar()
        bus.subscribe(KEYBOARD_ACTIVITY, self._on_actividad)
        bus.subscribe(KEYBOARD_LISTENER_STATUS, self._on_lector)

    # —— lo que lee la barra ——
    @property
    def gato(self):
        return self.animador.gato

    @property
    def nombres(self) -> tuple[str, ...]:
        """Por los que responde; el primero, el de la forma en la que está."""
        return nombres(self.gato.carpeta.name, self.animador.otra)

    @property
    def patas(self) -> Path | None:
        """Las capas con las que teclea la forma en la que está."""
        return self.gato.otra_patas if self.animador.otra else self.gato.patas

    @property
    def posturas(self) -> int:
        return self.gato.posturas[self.animador.otra]

    @property
    def palmas(self) -> tuple[dict[str, list[float]], ...]:
        """Si ahora teclea aplaudiendo, cómo se mueve cada mano."""
        return self.gato.palmas if self.animador.otra else ()

    @property
    def tecleando(self) -> bool:
        return self.animador.tecleando

    @property
    def habla(self) -> tuple[Path, ...]:
        """Mientras habla, sus cuerpos: el callado, las sílabas y el énfasis. La boca la mueve la barra."""
        if self.animador.estado != HABLANDO:
            return ()
        return self.animador.otra and self.gato.estados.get(OTRA_HABLANDO) or self.gato.estados[HABLANDO]

    @property
    def habla_hasta(self) -> int:
        """Cuándo acaba de hablar, en ms de reloj; 0 si no habla."""
        return round(self._desfase + self.animador.habla_hasta) if self.habla else 0

    @property
    def viaje(self) -> int:
        """Los ms que dura el paseo por la barra en curso; 0 si no pasea."""
        return self.animador.viaje

    @property
    def pose(self) -> int:
        """Los ms que tarda en transformarse al empezar y al acabar el paseo."""
        return self.animador.pose

    @property
    def fluido(self) -> tuple[Path, int] | None:
        """(carpeta, ms de una vuelta) del estado que ahora va por piezas."""
        return self.animador.fluido

    @property
    def girado(self) -> bool:
        """Ya mira hacia donde va. Los primeros cuadros aún se parecen al de reposo y
        girarlos se notaría; en el penúltimo de la transformación (de 3, el segundo), no."""
        return bool(self.viaje) and (not self.pose or self.cuadro not in self.gato.estados[CAMINAR][:max(1, self.gato.transicion - 2)])

    @property
    def minutos_paseo(self) -> tuple[int, int] | None:
        """Entre cuántos minutos espera para pasear por la barra; None si está
        apagado o no sabe caminar."""
        if not shell_config.KEYBOARD_CAT_WALK_ENABLED or not self.gato.tiene(CAMINAR):
            return None
        minimo = max(1, int(shell_config.KEYBOARD_CAT_WALK_MINUTES))
        return minimo, max(minimo, int(shell_config.KEYBOARD_CAT_WALK_MINUTES_MAX))

    # —— ciclo de vida ——
    def activar(self, activo: bool) -> None:
        """Con el gato apagado en Configuración no se escucha nada."""
        self._activo = bool(activo)
        cambia = self._descansar()
        if not self._activo and self.viaje:
            self.animador.cancelar()
            cambia = True
        if cambia:
            self.actualizar()
        self._ajustar_senales()

    def _descansar(self) -> bool:
        minimo = max(1, int(shell_config.KEYBOARD_CAT_IDLE_SECONDS))
        maximo = max(minimo, int(shell_config.KEYBOARD_CAT_IDLE_SECONDS_MAX))
        return self.animador.descansar(round(minimo * 1000 * self.gato.espera), round(maximo * 1000 * self.gato.espera))

    def cerrar(self) -> None:
        self._activo = False
        self._ajustar_senales()
        self._parar("_cuadro_id")
        self._parar("_rotacion_id")
        self._bus.unsubscribe(KEYBOARD_ACTIVITY, self._on_actividad)
        self._bus.unsubscribe(KEYBOARD_LISTENER_STATUS, self._on_lector)

    def _parar(self, fuente: str) -> None:
        if getattr(self, fuente):
            GLib.source_remove(getattr(self, fuente))
            setattr(self, fuente, 0)

    def _ajustar_senales(self) -> None:
        """Solo se escucha lo que este gato sabe hacer: uno sin estados no gasta nada."""
        sabe = lambda estado: self._activo and self.gato.tiene(estado)
        if sabe(SALUDAR) or sabe(DESPEDIR):
            self._sesion.activar(retener=sabe(DESPEDIR))
        else:
            self._sesion.cerrar()
        for senal, estado in ((self._desbloqueo, SALUDAR), (self._pagina, PENSAR), (self._ia, PENSAR)):
            senal.activar() if sabe(estado) else senal.cerrar()
        if not sabe(CAMINAR) or self.minutos_paseo:  # la barra decide cuándo y adónde
            self._parar("_paseo_id")
        elif not self._paseo_id:
            self._programar_paseo()

    # —— cuadros ——
    def actualizar(self) -> None:
        self._parar("_cuadro_id")
        antes = (self.cuadro, self.animador.estado, self.tecleando, self._viaje_visto, self.animador.fluido)
        self.animador.por_piezas = bool(shell_config.SHELL_ANIMATIONS_ENABLED)
        self.cuadro, espera = self.animador.actualizar(_ahora())
        if espera is not None:
            self._cuadro_id = GLib.timeout_add(espera, self._siguiente)
        self._viaje_visto = self.viaje
        if (self.cuadro, self.animador.estado, self.tecleando, self._viaje_visto, self.animador.fluido) != antes:
            self._bus.emit(CUADRO_CAMBIADO)
        if self._siguiente_gato is not None and not self.viaje:
            carpeta, self._siguiente_gato = self._siguiente_gato, None
            self._mostrar(carpeta)

    def _siguiente(self) -> bool:
        self._cuadro_id = 0
        self.actualizar()
        return False

    # —— estados ——
    def _disparar(self, estado: str) -> bool:
        if not self._activo or not self.animador.disparar(estado, _ahora()):
            return False
        self.actualizar()
        return True

    def saludar(self) -> None:
        self._disparar(SALUDAR)

    def esperar_entrada(self) -> None:
        """La barra se está armando y él aún no se ve: espera ya en el primer
        cuadro del saludo, que empieza con ``saludar`` cuando le toca llegar."""
        if self._activo and self.animador.preparar(SALUDAR, _ahora()):
            self.actualizar()

    def pasear(self, distancia: float) -> bool:
        """La barra lo lleva a otro sitio, a ``distancia`` px."""
        if not self._activo or self.animador.quieto or not self.animador.viajar(distancia, _ahora()):
            return False
        self.actualizar()
        return True

    def hablar(self, ms: int) -> None:
        """Dice algo que dura ``ms``; con 0 se calla."""
        if self._activo:
            self._desfase = time.time() * 1000 - _ahora()
            self.animador.hablar(ms, _ahora())
            self.actualizar()

    def caricia(self) -> None:
        self._disparar(CARICIA)

    def transformar(self) -> bool:
        """Que cambie ya de forma, si tiene dos y cambia por su cuenta."""
        if not self._activo or not self.animador.transformar(_ahora()):
            return False
        self.actualizar()
        return True

    @property
    def cambiando(self) -> bool:
        """Va de una forma a la otra."""
        return self.animador.estado in (VOLVER, CAMBIO)

    def despedir(self) -> int:
        """Se despide y devuelve los ms que tarda (0 si no sabe o nadie lo ve)."""
        if self.animador.quieto or not self._disparar(DESPEDIR):
            return 0
        antes = self.animador.duracion(self.animador.estado) if self.animador.estado in (VOLVER, CAMBIO) else 0
        return antes + self.animador.duracion(DESPEDIR)

    def _volver_de_suspender(self) -> None:
        self.animador.cancelar()
        self.actualizar()
        self.saludar()

    def _pensar(self, motivo: str, empieza: bool) -> None:
        (self._motivos.add if empieza else self._motivos.discard)(motivo)
        self.animador.pensando = bool(self._motivos)
        self.actualizar()

    def musica(self, suena: bool) -> None:
        if suena != self.animador.musica:
            self.animador.musica = suena
            self.actualizar()

    def quieto(self, quieto: bool) -> None:
        """Nadie lo ve (pantalla completa): se paran los bucles y los paseos."""
        if quieto != self.animador.quieto:
            self.animador.quieto = quieto
            self.actualizar()
            self._avisar_patas()  # lo que pasó mientras no se veía

    def golpe(self, golpe: tuple[float, ...]) -> None:
        """Pulso de la música: (instante de un golpe par, periodo), en segundos de reloj."""
        if golpe == self._golpe:
            return
        self._golpe = golpe
        self.animador.pulso = None
        if len(golpe) == 2 and golpe[1] > 0:
            self.animador.pulso = (_ahora() - (time.time() - golpe[0]) * 1000, golpe[1] * 1000)

    def _programar_paseo(self) -> None:
        self._paseo_id = GLib.timeout_add_seconds(random.randint(*PASEO_S), self._pasear)

    def _pasear(self) -> bool:
        self._paseo_id = 0
        if (self.animador.estado == IDLE or self.animador.estado == OTRA and self.gato.tiene(CAMBIO)) and not self.animador.quieto:
            self._disparar(CAMINAR)
        self._programar_paseo()
        return False

    # —— teclado ——
    def _on_lector(self, estado: object) -> None:
        if estado != "listening":
            self._olvidar_teclas()

    def _olvidar_teclas(self) -> None:
        self._pulsadas.clear()
        self.animador.olvidar_teclas()
        self.actualizar()
        self._avisar_patas()

    def _on_actividad(self, datos: object) -> None:
        if not isinstance(datos, dict):
            return
        clase, codigo = datos.get("kind"), datos.get("code", -1)
        if clase == KEY_RESET:
            # Se (re)abrieron los dispositivos: puede faltar alguna suelta.
            self._olvidar_teclas()
        elif not isinstance(codigo, int) or codigo < 0:
            return
        elif clase == KEY_PRESS and codigo not in self._pulsadas:
            pata = self._pata(codigo)
            self._pulsadas[codigo] = self._ultima_pata = pata
            self._contar_pulsacion()
            self.animador.tecla(_ahora())
            self.actualizar()
            self._avisar_patas(pata)
        elif clase == KEY_RELEASE:
            if self._pulsadas.pop(codigo, None) is None:
                return
            self._avisar_patas()
            if not self._pulsadas:
                self.animador.soltar(_ahora())
                self.actualizar()

    def _pata(self, codigo: int) -> int:
        """0 izquierda, 1 derecha: la de su mitad del teclado; si está ocupada, la otra."""
        pata = lado(codigo)
        if pata is None:
            pata = 1 - self._ultima_pata
        ocupadas = set(self._pulsadas.values())
        return 1 - pata if pata in ocupadas and 1 - pata not in ocupadas else pata

    def _avisar_patas(self, golpea: int = -1) -> None:
        if self.gato.patas and not self.animador.quieto:
            ocupadas = self._pulsadas.values()
            self._bus.emit(PATAS_CAMBIADAS, {"down": [0 in ocupadas, 1 in ocupadas], "hit": golpea})

    # —— qué gato ——
    def set_style(self, nombre: object) -> None:
        """Nuevo gato de base desde Configuración: se ve al momento. La misma
        base otra vez (cambió otro ajuste) conserva el que se esté viendo, salvo
        que lo acaben de vetar."""
        nombre = str(nombre or "")
        if nombre == self._base:
            if self.gato.carpeta.name not in available_cats():
                self._mostrar(cat_dir(nombre))
            return
        self.poner(nombre)

    def poner(self, nombre: str) -> None:
        """Que salga ya esta, aunque la de base fuera ella y se estuviera viendo otra."""
        self._base = nombre
        self._faltan = self._rotacion[2]
        self._mostrar(cat_dir(nombre))

    def configure_rotation(self, modo: object, minutos: object, pulsaciones: object) -> None:
        """Cambia de gato al azar cada ``minutos`` o cada ``pulsaciones``
        (teclas y clics); ``off`` vuelve al de base."""
        modo = str(modo or ROTATION_OFF)
        if modo not in (ROTATION_TIME, ROTATION_PRESSES):
            modo = ROTATION_OFF
        rotacion = (modo, max(1, int(minutos or 1)), max(1, int(pulsaciones or 1)))
        if rotacion == self._rotacion:
            return
        self._rotacion = rotacion
        self._parar("_rotacion_id")
        self._faltan = rotacion[2]
        if modo == ROTATION_TIME:
            self._rotacion_id = GLib.timeout_add_seconds(rotacion[1] * 60, self._rotar_por_tiempo)
        elif modo == ROTATION_OFF:
            self._mostrar(cat_dir(self._base))

    def _rotar_por_tiempo(self) -> bool:
        self.rotar()
        return True

    def rotar(self) -> str:
        """Otro gato al azar, nunca el que se está viendo. Devuelve cuál."""
        otros = [nombre for nombre in available_cats() if nombre != self.gato.carpeta.name]
        if not otros:
            return self.gato.carpeta.name
        nombre = random.choice(otros)
        self._mostrar(cat_dir(nombre))
        return nombre

    def _contar_pulsacion(self) -> None:
        if self._rotacion[0] != ROTATION_PRESSES:
            return
        self._faltan -= 1
        if self._faltan <= 0:
            self._faltan = self._rotacion[2]
            self.rotar()

    def _mostrar(self, carpeta: Path) -> None:
        if self.viaje:  # de paseo no se cambia: espera a que llegue
            self._siguiente_gato = carpeta
            return
        gato = cargar_gato(carpeta)
        if gato == self.animador.armario:
            return
        self.animador.cambiar_gato(gato)
        self._descansar()
        self._ajustar_senales()
        self.actualizar()
