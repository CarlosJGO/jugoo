"""Clima de la barra: ubicación, pronóstico de MET Norway y caché en disco.

Sin procesos ni hilos residentes: un temporizador de GLib revisa cada
minuto (sin red) y, cuando toca, un hilo corto hace la consulta. Se
pregunta a MET Norway cada 30 minutos como mucho (o cuando su ``Expires``
lo diga). Sin red, la barra sigue con la caché y su hora.
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Callable

from ...runtime_paths import xdg_cache_dir
from ...settings.manager import SETTINGS_CHANGED
from ..red.network import NETWORK_CHANGED
from . import geocodificacion, geoclue, met, presentacion
from .http import ErrorRed, Http, obtener

EVENTO = "clima_changed"
INTERVALO = 30 * 60
REVISION = 60
UBICACION_VALIDA = 3 * 3600  # GeoClue se consulta cada 3 h como mucho.
REINTENTO_CON_RED = 60
CLAVES = ("clima.mostrar", "clima.ciudad_json", "clima.automatica", "clima.unidad")


def ruta_cache() -> Path:
    return xdg_cache_dir() / "clima.json"


def leer_ciudad(texto: Any) -> dict | None:
    try:
        ciudad = json.loads(texto) if isinstance(texto, str) and texto.strip() else None
        if not isinstance(ciudad, dict):
            return None
        return {"nombre": str(ciudad.get("nombre") or "").strip()[:80] or "Ciudad elegida",
                "detalle": str(ciudad.get("detalle") or "").strip()[:120],
                "lat": met.redondear(ciudad["lat"]), "lon": met.redondear(ciudad["lon"])}
    except (KeyError, TypeError, ValueError):
        return None


def _hilo(trabajo: Callable[[], None]) -> None:
    threading.Thread(target=trabajo, name="jugoo-clima", daemon=True).start()


def _temporizador(segundos: int, funcion: Callable[[], bool]) -> int:
    from gi.repository import GLib
    return GLib.timeout_add_seconds(segundos, funcion)


class ServicioClima:
    def __init__(self, bus, ajuste: Callable[[str], Any], *, http: Http = obtener,
                 ubicar: Callable[[], tuple[float, float]] = geoclue.ubicar,
                 nombrar: Callable[..., dict | None] = geocodificacion.nombre_de,
                 ruta: Path | None = None, reloj: Callable[[], float] = time.time,
                 lanzar: Callable[[Callable[[], None]], None] = _hilo,
                 programar: Callable[[int, Callable[[], bool]], int] = _temporizador) -> None:
        self._bus, self._ajuste = bus, ajuste
        self._http, self._ubicar, self._nombrar = http, ubicar, nombrar
        self._ruta = ruta or ruta_cache()
        self._reloj, self._lanzar, self._programar = reloj, lanzar, programar
        self._candado = threading.Lock()
        self._estado: dict = {}
        self._ocupado = False
        self._proximo = 0.0
        self._ultimo_intento = 0.0
        self._fallo_red = False
        self._minuto = None
        self._intentado = None
        self._fuente = 0
        self._cerrado = False

    # —— ciclo de vida ——
    def start(self) -> None:
        self._estado = self._leer_cache()
        expira = self._estado.get("expira") or 0
        self._proximo = max((self._estado.get("obtenido") or 0) + INTERVALO, expira)
        lugar = self._estado.get("lugar") or {}
        self._intentado = self._clave(lugar.get("origen"), lugar)
        self._bus.subscribe(SETTINGS_CHANGED, self._ajustes_cambiaron)
        self._bus.subscribe(NETWORK_CHANGED, self._red_cambio)
        self._fuente = self._programar(REVISION, self.revisar)
        self._bus.emit(EVENTO)
        self.revisar()

    def close(self) -> None:
        self._cerrado = True
        self._bus.unsubscribe(SETTINGS_CHANGED, self._ajustes_cambiaron)
        self._bus.unsubscribe(NETWORK_CHANGED, self._red_cambio)
        if self._fuente:
            try:
                from gi.repository import GLib
                GLib.source_remove(self._fuente)
            except (ImportError, ValueError):
                pass
            self._fuente = 0

    # —— lo que leen la barra y el panel ——
    def ajustes(self) -> dict:
        return {"mostrar": bool(self._ajuste("clima.mostrar")),
                "unidad": "f" if self._ajuste("clima.unidad") == "f" else "c"}

    def estado(self) -> dict:
        with self._candado:
            return dict(self._estado, cargando=self._ocupado)

    def payload_barra(self) -> dict:
        return presentacion.barra(self.estado(), self.ajustes())

    def payload_panel(self) -> dict:
        datos = presentacion.panel(self.estado(), self.ajustes())
        if not datos["hay_datos"] and not datos["cargando"] and self._deseado()[0] is None:
            datos["mensaje"] = "Elige tu ciudad en Configuración › Barra › Clima"
        return datos

    # —— decisiones ——
    def _deseado(self) -> tuple[str | None, dict | None]:
        ciudad = leer_ciudad(self._ajuste("clima.ciudad_json"))
        if ciudad:
            return "ciudad", ciudad
        if self._ajuste("clima.automatica"):
            return "auto", None
        return None, None

    @staticmethod
    def _clave(origen: str | None, lugar: dict | None):
        """Qué lugar se pidió: cambiarlo pide al momento, repetirlo espera su turno."""
        if origen == "ciudad" and lugar:
            return ("ciudad", lugar.get("lat"), lugar.get("lon"))
        return (origen,) if origen else None

    def revisar(self, *, reintento: bool = False) -> bool:
        if self._cerrado:
            return False
        minuto = int(self._reloj() // 60)
        if minuto != self._minuto:
            # La hora actual del pronóstico cambia con el reloj, no con la red.
            self._minuto = minuto
            self._bus.emit(EVENTO)
        if self._ocupado or not self._ajuste("clima.mostrar"):
            return True
        origen, ciudad = self._deseado()
        if origen is None:
            return True
        ahora = self._reloj()
        clave = self._clave(origen, ciudad)
        toca = (clave != self._intentado or ahora >= self._proximo
                or (reintento and self._fallo_red and ahora - self._ultimo_intento >= REINTENTO_CON_RED))
        if toca:
            with self._candado:
                self._ocupado = True
            self._ultimo_intento, self._intentado = ahora, clave
            self._bus.emit(EVENTO)
            self._lanzar(lambda: self._trabajar(origen, ciudad))
        return True

    def _ajustes_cambiaron(self, cambio) -> None:
        clave = (cambio or {}).get("key", "") if isinstance(cambio, dict) else ""
        if clave in CLAVES:
            self._bus.emit(EVENTO)
            self.revisar()

    def _red_cambio(self, _snapshot=None) -> None:
        if self._fallo_red:
            self.revisar(reintento=True)

    # —— trabajo en el hilo ——
    def _ubicacion_auto(self) -> dict:
        auto = self._estado.get("auto") or {}
        if self._reloj() - (auto.get("cuando") or 0) < UBICACION_VALIDA and "lat" in auto:
            return auto
        lat, lon = self._ubicar()
        lat, lon = met.redondear(lat), met.redondear(lon)
        nombre = {}
        if (auto.get("lat"), auto.get("lon")) == (lat, lon) and auto.get("nombre"):
            nombre = {"nombre": auto["nombre"], "detalle": auto.get("detalle", "")}
        else:
            try:
                nombre = self._nombrar(lat, lon, http=self._http) or {}
            except (geocodificacion.ErrorBusqueda, ErrorRed):
                pass  # Sin nombre también hay clima.
        return {"lat": lat, "lon": lon, "nombre": nombre.get("nombre") or "Tu ubicación",
                "detalle": nombre.get("detalle", ""), "cuando": self._reloj()}

    def _trabajar(self, origen: str, ciudad: dict | None) -> None:
        cambios: dict = {}
        error = ""
        fallo_red = False
        try:
            if origen == "auto":
                auto = self._ubicacion_auto()
                cambios["auto"] = auto
                lugar = {k: auto[k] for k in ("nombre", "detalle", "lat", "lon")}
            else:
                lugar = dict(ciudad)
            lugar["origen"] = origen
            anterior = self._estado.get("lugar") or {}
            mismo = (anterior.get("lat"), anterior.get("lon")) == (lugar["lat"], lugar["lon"])
            resultado = met.pedir(lugar["lat"], lugar["lon"], http=self._http,
                                  ultima_modificacion=self._estado.get("ultima_modificacion", "") if mismo else "")
            if resultado.serie is None and not (mismo and self._estado.get("serie")):
                # 304 sin serie guardada: pedir de nuevo, entera.
                resultado = met.pedir(lugar["lat"], lugar["lon"], http=self._http)
            ahora = self._reloj()
            cambios |= {"lugar": lugar, "obtenido": ahora, "expira": resultado.expira,
                        "ultima_modificacion": resultado.ultima_modificacion}
            if resultado.serie is not None:
                cambios["serie"] = resultado.serie
            self._proximo = max(ahora + INTERVALO, resultado.expira or 0)
        except ErrorRed:
            error, fallo_red = "Sin conexión: se muestra el último dato", True
        except geoclue.ErrorUbicacion as problema:
            error = f"{problema}. Elige tu ciudad en Configuración"
        except (met.ErrorProveedor, geocodificacion.ErrorBusqueda) as problema:
            error = str(problema)
        if error:
            self._proximo = self._reloj() + INTERVALO
        with self._candado:
            self._estado = self._estado | cambios | {"error": error}
            self._ocupado = False
            self._fallo_red = fallo_red
            copia = dict(self._estado)
        self._guardar_cache(copia)
        self._bus.emit(EVENTO)

    # —— caché ——
    def _leer_cache(self) -> dict:
        try:
            datos = json.loads(self._ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(datos, dict) or datos.get("version") != 1 or not isinstance(datos.get("serie", []), list):
            return {}
        datos.pop("version", None)
        datos["error"] = ""
        return datos

    def _guardar_cache(self, estado: dict) -> None:
        datos = {k: v for k, v in estado.items() if k not in {"error", "cargando"}} | {"version": 1}
        try:
            self._ruta.parent.mkdir(parents=True, exist_ok=True)
            temporal = self._ruta.with_suffix(".tmp")
            temporal.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            temporal.replace(self._ruta)
        except OSError:
            pass
