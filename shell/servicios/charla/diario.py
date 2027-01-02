"""Lo que la mascota recuerda de cada día: cuánto se usó cada app y a qué horas, qué sonó y cuántas teclas.

Solo cantidades y nombres de apps y artistas; ni títulos de ventana ni qué
teclas. Se queda en este equipo (``charla.json``) y se olvida a las cinco semanas.
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

_DIAS = 35
_USADAS = 900


def dia_de(ahora: datetime) -> str:
    """El día acaba a las 5: la madrugada es la noche de antes."""
    return (ahora - timedelta(hours=5)).date().isoformat()


def duracion(segundos: float) -> str:
    minutos = int(segundos // 60)
    horas, resto = divmod(minutos, 60)
    if minutos >= 240:  # con tantas horas, los minutos sobran
        horas, resto = round(minutos / 60), 0
    partes = [f"{horas} hora{'s' * (horas != 1)}" if horas else "", f"{resto} minuto{'s' * (resto != 1)}" if resto else ""]
    return " y ".join(filter(None, partes)) or "un momento"


def miles(numero: int) -> str:
    return f"{numero:,}".replace(",", ".")


def mayor(cuentas: dict[str, float]) -> tuple[str, float]:
    return max(cuentas.items(), key=lambda par: par[1], default=("", 0.0))


class Diario:
    def __init__(self, path: Path) -> None:
        self._path = path
        self.dias: dict[str, dict[str, Any]] = {}
        self.usadas: list[str] = []
        self.dicho: dict[str, str] = {}  # tema → cuándo
        self.callada_hasta = ""
        self.desde = ""  # el primer día: los de hace cinco semanas ya no están
        self.logros: dict[str, str] = {}  # cuál → qué día
        try:
            datos = json.loads(path.read_text(encoding="utf-8"))
            self.dias = {str(d): {"total": float(v["total"]), "teclas": int(v["teclas"]), "meta": int(v["meta"]),
                                  "apps": {str(a): float(s) for a, s in v["apps"].items()},
                                  "musica": {str(a): float(s) for a, s in v["musica"].items()},
                                  "horas": {str(int(h)): {str(a): float(s) for a, s in apps.items()} for h, apps in v.get("horas", {}).items()}} for d, v in datos["dias"].items()}
            self.usadas = [str(f) for f in datos["usadas"]]
            self.dicho = {str(t): datetime.fromisoformat(c).isoformat() for t, c in datos["dicho"].items()}
            self.callada_hasta = str(datos["callada_hasta"])
            self.logros = {str(l): str(d) for l, d in datos.get("logros", {}).items()}
            self.desde = date.fromisoformat(datos.get("desde") or min(self.dias, default=dia_de(datetime.now()))).isoformat()
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"shell: charla: se empieza de cero: {error}", flush=True)

    def dia(self, ahora: datetime) -> dict[str, Any]:
        return self.dias.setdefault(dia_de(ahora), {"total": 0.0, "teclas": 0, "meta": 0, "apps": {}, "musica": {}, "horas": {}})

    def sumar(self, ahora: datetime, segundos: float, app: str, artista: str, teclas: int) -> None:
        dia = self.dia(ahora)
        dia["total"] += segundos
        dia["teclas"] += teclas
        self.desde = self.desde or dia_de(ahora)
        if app:
            hora = dia["horas"].setdefault(str(ahora.hour), {})
            hora[app] = hora.get(app, 0.0) + segundos
        for cual, nombre in (("apps", app), ("musica", artista)):
            if nombre:
                dia[cual][nombre] = dia[cual].get(nombre, 0.0) + segundos

    def anteriores(self, ahora: datetime, cuantos: int) -> list[dict[str, Any]]:
        """Los días de antes de hoy con algo de uso, del más reciente al más viejo."""
        dias = [dia_de(ahora - timedelta(days=n)) for n in range(1, cuantos + 1)]
        return [self.dias[d] for d in dias if self.dias.get(d, {}).get("total", 0) >= 600]

    def juntos(self, ahora: datetime) -> int:
        """Días desde el primero."""
        return (date.fromisoformat(dia_de(ahora)) - date.fromisoformat(self.desde)).days if self.desde else 0

    def racha(self, ahora: datetime) -> int:
        """Días seguidos, con el de hoy."""
        n = 1
        while self.dias.get(dia_de(ahora - timedelta(days=n)), {}).get("total", 0) >= 600:
            n += 1
        return n

    def semana(self, ahora: datetime, cual: str = "apps") -> dict[str, float]:
        suma: dict[str, float] = {}
        for dia in [self.dia(ahora), *self.anteriores(ahora, 6)]:
            for nombre, segundos in dia[cual].items():
                suma[nombre] = suma.get(nombre, 0.0) + segundos
        return suma

    def guardar(self) -> None:
        self.dias = dict(sorted(self.dias.items())[-_DIAS:])
        del self.usadas[:-_USADAS]
        datos = {"dias": self.dias, "usadas": self.usadas, "dicho": self.dicho, "callada_hasta": self.callada_hasta, "desde": self.desde, "logros": self.logros}
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temporal = self._path.with_suffix(".tmp")
            with open(os.open(temporal, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as archivo:
                json.dump(datos, archivo, ensure_ascii=False)
            temporal.replace(self._path)
        except OSError as error:
            print(f"shell: charla: no se pudo guardar: {error}", flush=True)
