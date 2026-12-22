"""Pronóstico de MET Norway (api.met.no, Locationforecast 2.0 compact).

Condiciones de uso: User-Agent identificable, coordenadas con 4 decimales
como mucho, respetar ``Expires`` y preguntar con ``If-Modified-Since``.
https://api.met.no/doc/TermsOfService
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from .http import ErrorRed, Http, obtener

URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact"


class ErrorProveedor(Exception):
    """El servicio respondió, pero no con un pronóstico usable."""


@dataclass(frozen=True)
class Resultado:
    serie: list[dict] | None  # None: 304, sigue valiendo la serie guardada
    ultima_modificacion: str
    expira: float | None  # epoch


def redondear(valor: float) -> float:
    """Dos decimales (~1 km): basta para el clima y no delata la casa."""
    return round(float(valor), 2)


def _epoch_http(texto: str) -> float | None:
    if not texto:
        return None
    try:
        return parsedate_to_datetime(texto).timestamp()
    except (TypeError, ValueError, IndexError):
        return None


def _epoch_iso(texto: str) -> int:
    return int(datetime.fromisoformat(texto.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp())


def _numero(valor):
    return float(valor) if isinstance(valor, (int, float)) and not isinstance(valor, bool) else None


def interpretar(datos: dict) -> list[dict]:
    try:
        tramos = datos["properties"]["timeseries"]
    except (KeyError, TypeError) as error:
        raise ErrorProveedor("La respuesta no trae pronóstico") from error
    serie = []
    for tramo in tramos if isinstance(tramos, list) else ():
        try:
            datos_tramo = tramo["data"]
            ahora = datos_tramo["instant"]["details"]
            temperatura = _numero(ahora.get("air_temperature"))
            momento = _epoch_iso(tramo["time"])
        except (KeyError, TypeError, ValueError):
            continue
        if temperatura is None:
            continue
        hora1 = datos_tramo.get("next_1_hours") or {}
        hora6 = datos_tramo.get("next_6_hours") or {}
        serie.append({
            "t": momento,
            "temp": temperatura,
            "s1": (hora1.get("summary") or {}).get("symbol_code", ""),
            "s6": (hora6.get("summary") or {}).get("symbol_code", ""),
            "p1": _numero((hora1.get("details") or {}).get("precipitation_amount")),
            "p6": _numero((hora6.get("details") or {}).get("precipitation_amount")),
            "hum": _numero(ahora.get("relative_humidity")),
            "viento": _numero(ahora.get("wind_speed")),
        })
    if not serie:
        raise ErrorProveedor("El pronóstico llegó vacío")
    serie.sort(key=lambda item: item["t"])
    return serie


def pedir(lat: float, lon: float, *, ultima_modificacion: str = "", http: Http = obtener) -> Resultado:
    url = f"{URL}?lat={redondear(lat):.2f}&lon={redondear(lon):.2f}"
    cabeceras = {"If-Modified-Since": ultima_modificacion} if ultima_modificacion else {}
    respuesta = http(url, cabeceras)
    expira = _epoch_http(respuesta.cabecera("Expires"))
    if respuesta.estado == 304:
        return Resultado(None, ultima_modificacion, expira)
    if respuesta.estado == 429:
        raise ErrorProveedor("MET Norway pide esperar (demasiadas consultas)")
    if respuesta.estado == 403:
        raise ErrorProveedor("MET Norway rechazó la consulta")
    if respuesta.estado not in (200, 203):
        raise ErrorProveedor(f"MET Norway respondió {respuesta.estado}")
    try:
        datos = json.loads(respuesta.cuerpo)
    except ValueError as error:
        raise ErrorProveedor("La respuesta no es JSON") from error
    return Resultado(interpretar(datos), respuesta.cabecera("Last-Modified"), expira)


__all__ = ["ErrorProveedor", "ErrorRed", "Resultado", "interpretar", "pedir", "redondear"]
