"""Procesos de descarga/actualización y el «ciclo» que los reúne en el círculo.

Cada proveedor (navegador, pacman, apt…) informa en cada sondeo de sus
procesos activos como ``Proceso``. El ``Ciclo`` los junta: cada proceso ocupa
una parte igual del círculo con su color y la rellena según su progreso; el
número del centro es el promedio de todos (la suma de sus partes rellenas).
Un proceso que deja de aparecer se da por terminado y su parte queda llena.
Cuando todos terminan, el círculo se muestra lleno un momento y se vacía.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Tiempo que el círculo se queda al 100 % antes de volver al gato.
FINAL_SEGUNDOS = 1.6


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
    color: int
    terminado: bool = False


@dataclass
class Ciclo:
    partes: dict[str, _Parte] = field(default_factory=dict)
    _siguiente_color: int = 0
    _final_desde: float | None = None

    def actualizar(self, procesos: list[Proceso], ahora: float) -> None:
        vistos = set()
        for proceso in procesos:
            if proceso.cancelado:
                self.partes.pop(proceso.id, None)
                continue
            vistos.add(proceso.id)
            progreso = None if proceso.progreso is None else max(0.0, min(1.0, proceso.progreso))
            parte = self.partes.get(proceso.id)
            if parte is None:
                self.partes[proceso.id] = _Parte(proceso.titulo, progreso, self._siguiente_color)
                self._siguiente_color += 1
                self._final_desde = None
            else:
                parte.titulo = proceso.titulo
                parte.progreso = progreso
                if parte.terminado:
                    # Volvió a aparecer (p. ej. pacman reintenta): sigue activo.
                    parte.terminado = False
                    self._final_desde = None
        for id_, parte in self.partes.items():
            if id_ not in vistos and not parte.terminado:
                parte.terminado = True
                parte.progreso = 1.0
        if self.partes and all(parte.terminado for parte in self.partes.values()):
            if self._final_desde is None:
                self._final_desde = ahora
            elif ahora - self._final_desde >= FINAL_SEGUNDOS:
                self.partes.clear()
                self._siguiente_color = 0
                self._final_desde = None

    @property
    def activo(self) -> bool:
        return bool(self.partes)

    def porcentaje(self) -> int | None:
        conocidos = [p.progreso for p in self.partes.values() if p.progreso is not None]
        if not conocidos:
            return None
        # Las partes sin progreso conocido no cuentan en el número, pero sí
        # tienen su trozo (animado) en el círculo.
        return int(sum(conocidos) / len(conocidos) * 100)

    def payload(self) -> dict:
        partes = list(self.partes.values())
        filas = []
        for parte in partes:
            valor = "…" if parte.progreso is None else f"{int(parte.progreso * 100)} %"
            filas.append(f"{parte.titulo}: {'listo' if parte.terminado else valor}")
        return {
            "active": self.activo,
            "percent": self.porcentaje(),
            "segments": [
                {"label": parte.titulo,
                 "progress": -1 if parte.progreso is None else round(parte.progreso, 4),
                 "color": parte.color, "done": parte.terminado}
                for parte in partes
            ],
            "tooltip": "\n".join(filas),
        }
