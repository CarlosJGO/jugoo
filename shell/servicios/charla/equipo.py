"""Lo que le pasa al equipo: calor, procesador, memoria y gráfica. Una lectura por minuto.

Un pico de un segundo no es noticia: cuenta lo más bajo de las últimas lecturas.
Cuando puede, dice también qué app es la responsable.
"""
from __future__ import annotations

import os
from collections import deque
from datetime import datetime, timedelta
from typing import Any, Callable, Iterator, Sequence

from ... import config
from ..descargas.procesos import Lector, ancestros, tabla

# tema: minutos que descansa. El orden es el de importancia.
_CRITICOS = {"memoria_critica": 30, "calor_critico": 30, "grafica_critica": 30}
TEMAS_EQUIPO = {**_CRITICOS, "memoria": 90, "calor": 90, "grafica_calor": 120,
                "grafica_memoria": 120, "cpu_llena": 120, "memoria_sube": 180, "calor_sube": 180, "grafica_sube": 180}
_ENTRE_DOS = 20  # minutos entre dos cosas del equipo, que suelen venir juntas; lo crítico no espera

_CPU, _MEMORIA, _VRAM = 90, 85, 90  # % a partir del que está lleno
_MEMORIA_CRITICA = 95
_CPU_CRITICO_C, _GPU_CRITICO_C = 8, 12  # por encima de lo que ya es caliente
_SUBE_C, _SUBE_MEMORIA = 15, 15  # lo que tiene que subir en unos minutos
_SUBE_DESDE_C, _SUBE_DESDE_MEMORIA = 65, 60  # por debajo, que suba no importa
_GIB = 1024**3
_VRAM_MINIMA = 2 * _GIB  # una integrada reserva unos cientos de megas y siempre está llena
_PAGINA = os.sysconf("SC_PAGE_SIZE")


def gigas(cuantos: float) -> str:
    return f"{cuantos / _GIB:.1f} GB".replace(".", ",")


def gastos(apps: Sequence[tuple[str, int, bool]]) -> dict[str, tuple[float, int]]:
    """Segundos de CPU y bytes propios de cada app (nombre, pid, si es una terminal), con sus hijos.

    En una terminal la responsable es la orden que corre dentro, no la ventana.
    """
    raices = {pid: (nombre, terminal) for nombre, pid, terminal in apps}
    procesos, lector, suma = tabla(), Lector(), {}
    for p in procesos.values():
        raiz = next((q.pid for q in (p, *ancestros(p.pid, procesos)) if q.pid in raices), None)
        if raiz is None:
            continue
        nombre, terminal = raices[raiz]
        nombre = p.comm if terminal else nombre
        paginas = lector.bytes(p.pid, "statm").split()
        propias = int(paginas[1]) - int(paginas[2]) if len(paginas) > 2 else 0  # sin lo compartido
        cpu, memoria = suma.get(nombre, (0.0, 0))
        suma[nombre] = cpu + p.cpu, memoria + propias * _PAGINA
    return suma


class Equipo:
    def __init__(self, leer: Callable[[], Any], apps: Callable[[], Sequence[tuple[str, int, bool]]]) -> None:
        self._leer, self._apps = leer, apps
        self._lecturas: deque[dict[str, float | None]] = deque(maxlen=8)
        self._libre = self._vram = 0
        self._cuando: datetime | None = None
        self._cpu_antes: dict[str, float] = {}
        self._culpable: dict[str, Any] = {}

    def mirar(self, ahora: datetime) -> None:
        paso = ahora - self._cuando if self._cuando is not None else timedelta()
        self._cuando = ahora
        if paso > timedelta(minutes=3):  # estuvo suspendido: lo de antes no compara
            self._lecturas.clear()
            self._cpu_antes = {}
        e = self._leer()
        self._libre, self._vram = e.memory.available_bytes or 0, e.gpu.vram_used_bytes or 0
        total = e.gpu.vram_total_bytes or 0
        self._lecturas.append({"cpu": e.cpu.usage_percent, "cpu_c": e.cpu.temperature_c, "memoria": e.memory.usage_percent,
                               "gpu_c": e.gpu.temperature_c, "vram": 100 * self._vram / total if total >= _VRAM_MINIMA else None})
        self._quien_trabaja(e.cpu.usage_percent or 0, paso.total_seconds())

    def _quien_trabaja(self, uso: float, segundos: float) -> None:
        """Recorre los procesos solo si el procesador anda ocupado."""
        cpu = {app: gasto[0] for app, gasto in gastos(self._apps()).items()} if uso >= 50 else {}
        self._culpable = {}
        if cpu and self._cpu_antes and segundos > 0:
            app = max(cpu, key=lambda a: cpu[a] - self._cpu_antes.get(a, cpu[a]))
            parte = 100 * (cpu[app] - self._cpu_antes.get(app, cpu[app])) / (segundos * (os.cpu_count() or 1))
            if parte >= uso / 3:
                self._culpable = {"culpable": True, "app": app}
        self._cpu_antes = cpu

    def _mas_pesada(self) -> dict[str, Any]:
        memoria = {app: gasto[1] for app, gasto in gastos(self._apps()).items()}
        app = max(memoria, key=memoria.__getitem__, default="")
        return {"culpable": True, "app": app, "gigas": gigas(memoria[app])} if app and memoria[app] >= _GIB else {}

    def _sostenido(self, que: str, veces: int = 2) -> float:
        ultimas = [lectura[que] for lectura in list(self._lecturas)[-veces:]]
        return min(ultimas) if len(ultimas) == veces and None not in ultimas else 0

    def _subio(self, que: str, cuanto: float, desde: float) -> dict[str, Any] | None:
        ahora = self._sostenido(que)
        antes = min((lectura[que] for lectura in list(self._lecturas)[:-2] if lectura[que] is not None), default=ahora)
        return {"antes": round(antes), "nivel": round(ahora)} if ahora >= desde and ahora - antes >= cuanto else None

    def _noticias(self) -> Iterator[tuple[str, dict[str, Any] | None]]:
        def entre(que: str, desde: float, hasta: float = 1000, veces: int = 2) -> dict[str, Any] | None:
            nivel = self._sostenido(que, veces)
            return {"nivel": round(nivel)} if desde <= nivel < hasta else None
        # El calor es el mismo que pinta de rojo la barra: se cambia en Configuración → Estadísticas.
        cpu_c, gpu_c = config.STATS_CPU_WARM_C + 1, config.STATS_GPU_NORMAL_C + 1
        yield "memoria_critica", entre("memoria", _MEMORIA_CRITICA)
        yield "calor_critico", entre("cpu_c", cpu_c + _CPU_CRITICO_C)
        yield "grafica_critica", entre("gpu_c", gpu_c + _GPU_CRITICO_C)
        yield "memoria", entre("memoria", _MEMORIA, _MEMORIA_CRITICA)
        yield "calor", entre("cpu_c", cpu_c, cpu_c + _CPU_CRITICO_C)
        yield "grafica_calor", entre("gpu_c", gpu_c, gpu_c + _GPU_CRITICO_C)
        yield "grafica_memoria", entre("vram", _VRAM)
        yield "cpu_llena", entre("cpu", _CPU, veces=3)
        yield "memoria_sube", self._subio("memoria", _SUBE_MEMORIA, _SUBE_DESDE_MEMORIA)
        yield "calor_sube", self._subio("cpu_c", _SUBE_C, _SUBE_DESDE_C)
        yield "grafica_sube", self._subio("gpu_c", _SUBE_C, _SUBE_DESDE_C)

    def noticia(self, descansado: Callable[[str, int], bool]) -> tuple[str, dict[str, Any]] | None:
        """Lo más importante que esté pasando y que no haya dicho hace poco."""
        seguidas = not all(descansado(tema, _ENTRE_DOS) for tema in TEMAS_EQUIPO)
        for tema, datos in self._noticias():
            if datos is None or seguidas and tema not in _CRITICOS or not descansado(tema, TEMAS_EQUIPO[tema]):
                continue
            if tema.startswith("memoria"):
                datos |= {"libre": gigas(self._libre), **self._mas_pesada()}
            elif tema.startswith("calor") or tema == "cpu_llena":
                datos |= self._culpable
            elif tema == "grafica_memoria":
                datos["gigas"] = gigas(self._vram)
            return tema, datos
        return None
