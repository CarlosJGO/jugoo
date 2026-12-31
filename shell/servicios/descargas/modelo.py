"""Procesos de descarga/actualización y el «ciclo» que los reúne en el círculo.

Cada proveedor (navegador, pacman, apt…) informa en cada sondeo de sus
procesos activos como ``Proceso``. El ``Ciclo`` los junta en UNA sola barra
circular que avanza de 0 a 1:

- Hay una base (``_base``): lo ya cerrado. Lo que queda (``1 - base``) lo
  reparten los procesos activos con progreso conocido; la barra está en
  ``base + (1 - base) * media(avance de cada uno desde la base)``.
- Cuando un proceso termina (deja de aparecer) la barra da su salto, se marca
  un **corte** ahí y ese punto pasa a ser la nueva base: lo de antes del corte
  queda «cerrado» (otro color en la barra) y se sigue cargando desde el corte.
- Si entra un proceso nuevo, se cancela uno o un desconocido pasa a conocido,
  se rebasa sin corte: la barra no retrocede nunca.
- Si entra un proceso nuevo y casi no queda barra (lleno o > 80 %), se
  empieza de nuevo: fuera lo terminado y los cortes, la base vuelve a 0 y la
  barra retrocede hasta lo que lleven los activos (``reinicios`` avisa al QML).
- Cuando todos terminan, la barra queda llena un momento y se vacía.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Tiempo que el círculo se queda al 100 % antes de volver al gato.
FINAL_SEGUNDOS = 1.6
# Si entra un proceso nuevo y queda menos que esto de barra, se empieza un
# ciclo nuevo: la barra retrocede (animada) y lo hecho deja de contar.
HUECO_MINIMO = 0.2


@dataclass(frozen=True)
class Proceso:
    """Algo que descarga o instala. ``progreso`` va de 0 a 1, o None si no se sabe."""

    id: str
    titulo: str
    progreso: float | None = None
    # Un proceso que se fue sin terminar (descarga cancelada) se quita del
    # círculo en vez de contarse como completo.
    cancelado: bool = False


@dataclass
class _Parte:
    titulo: str
    progreso: float | None
    terminado: bool = False
    # Progreso que tenía en la última rebase: su avance cuenta desde aquí.
    desde: float = 0.0


def _limitar(valor: float | None) -> float | None:
    return None if valor is None else max(0.0, min(1.0, valor))


@dataclass
class Ciclo:
    partes: dict[str, _Parte] = field(default_factory=dict)
    cortes: list[float] = field(default_factory=list)
    _base: float = 0.0
    _avance: float = 0.0
    _final_desde: float | None = None
    reinicios: int = 0

    # ------------------------------------------------------------ cálculo

    def _activas(self) -> dict[str, _Parte]:
        return {k: p for k, p in self.partes.items() if not p.terminado and p.progreso is not None}

    def _relleno(self, activas: dict[str, _Parte], completas: frozenset[str] = frozenset()) -> float:
        if not activas:
            return self._base
        total = 0.0
        for id_, parte in activas.items():
            if id_ in completas:
                total += 1.0
                continue
            hueco = 1.0 - parte.desde
            total += 1.0 if hueco <= 1e-9 else max(0.0, (parte.progreso - parte.desde) / hueco)
        return self._base + (1.0 - self._base) * min(1.0, total / len(activas))

    def _rebasar(self, nueva_base: float) -> None:
        self._base = max(self._base, min(1.0, nueva_base))
        for parte in self.partes.values():
            if not parte.terminado and parte.progreso is not None:
                parte.desde = parte.progreso

    # ------------------------------------------------------------ sondeo

    def actualizar(self, procesos: list[Proceso], ahora: float) -> None:
        nuevo_ciclo = not self.partes
        antes = self._activas()
        conjunto_antes = set(antes)
        vistos: dict[str, Proceso] = {}
        cancelados = set()
        for proceso in procesos:
            if proceso.cancelado:
                cancelados.add(proceso.id)
            else:
                vistos[proceso.id] = proceso

        # 1) Los que terminaron: la barra salta con ellos al 100 % y se corta.
        terminados = frozenset(k for k, p in self.partes.items()
                               if k not in vistos and k not in cancelados and not p.terminado)
        if terminados:
            corte = self._relleno(antes, terminados & frozenset(antes))
            for id_ in terminados:
                parte = self.partes[id_]
                parte.terminado = True
                parte.progreso = 1.0
            self._avance = max(self._avance, corte)
            self._rebasar(self._avance)
            if self._avance < 0.999 and (not self.cortes or self._avance - self.cortes[-1] > 1e-3):
                self.cortes.append(round(self._avance, 4))

        # 2) Cancelados fuera (sin corte).
        for id_ in cancelados:
            self.partes.pop(id_, None)

        # 3) Nuevos y progreso de los que siguen. Si llega uno nuevo y no
        #    queda sitio, ciclo nuevo (la barra retrocede).
        llegan = [k for k in vistos if k not in self.partes or self.partes[k].terminado]
        if llegan and not nuevo_ciclo and 1.0 - self._avance < HUECO_MINIMO:
            self._volver_a_empezar()
            nuevo_ciclo = True
            antes, conjunto_antes, terminados = {}, set(), frozenset()
        for id_, proceso in vistos.items():
            progreso = _limitar(proceso.progreso)
            parte = self.partes.get(id_)
            if parte is None:
                # Al empezar el ciclo cuenta todo su progreso; si entra a
                # mitad, solo lo que avance desde ahora (la barra no salta).
                desde = 0.0 if nuevo_ciclo else (progreso or 0.0)
                self.partes[id_] = _Parte(proceso.titulo, progreso, desde=desde)
                self._final_desde = None
                continue
            parte.titulo = proceso.titulo
            if parte.terminado:
                # Volvió a aparecer (p. ej. pacman reintenta): sigue activo.
                parte.terminado = False
                parte.desde = progreso or 0.0
                self._final_desde = None
            elif parte.progreso is None and progreso is not None:
                parte.desde = progreso  # pasó de desconocido a conocido
            parte.progreso = progreso

        # 4) Si cambió quién reparte lo que queda, rebase en el punto actual
        #    para que la barra no salte hacia atrás.
        previas = conjunto_antes - terminados
        actuales = self._activas()
        if set(actuales) != previas and not nuevo_ciclo:
            # Primero lo que avanzaron los que ya estaban, luego la rebase.
            viejas = {k: p for k, p in actuales.items() if k in previas}
            self._avance = max(self._avance, self._relleno(viejas))
            self._rebasar(self._avance)
        self._avance = max(self._avance, self._relleno(self._activas()))

        if self.partes and all(p.terminado for p in self.partes.values()):
            self._avance = 1.0
            if self._final_desde is None:
                self._final_desde = ahora
            elif ahora - self._final_desde >= FINAL_SEGUNDOS:
                self._reiniciar()
        elif not self.partes:
            self._reiniciar()

    def _volver_a_empezar(self) -> None:
        for id_ in [k for k, p in self.partes.items() if p.terminado]:
            del self.partes[id_]
        for parte in self.partes.values():
            parte.desde = 0.0
        self.cortes.clear()
        self._base = 0.0
        self._avance = 0.0
        self._final_desde = None
        self.reinicios += 1

    def _reiniciar(self) -> None:
        self.partes.clear()
        self.cortes.clear()
        self._base = 0.0
        self._avance = 0.0
        self._final_desde = None

    # ------------------------------------------------------------ salida

    @property
    def activo(self) -> bool:
        return bool(self.partes)

    @property
    def avance(self) -> float:
        return self._avance

    @property
    def esperando(self) -> bool:
        """Hay procesos activos y ninguno dice su progreso: la barra late."""
        pendientes = [p for p in self.partes.values() if not p.terminado]
        return bool(pendientes) and all(p.progreso is None for p in pendientes)

    def porcentaje(self) -> int | None:
        if not self.partes:
            return None
        if self._avance <= 0 and self.esperando:
            return None
        return int(self._avance * 100 + 1e-6)

    def payload(self) -> dict:
        filas = []
        for parte in self.partes.values():
            valor = "…" if parte.progreso is None else f"{int(parte.progreso * 100)} %"
            filas.append(f"{parte.titulo}: {'listo' if parte.terminado else valor}")
        return {
            "active": self.activo,
            "percent": self.porcentaje(),
            "progress": round(self._avance, 4),
            "cuts": list(self.cortes),
            "waiting": self.esperando,
            "restarts": self.reinicios,
            "tooltip": "\n".join(filas),
            "doing": [parte.titulo for parte in self.partes.values() if not parte.terminado],
            "done": [parte.titulo for parte in self.partes.values() if parte.terminado],
        }
