"""Nombres de lugar con Nominatim (OpenStreetMap).

Se usa también en productos comerciales si se respeta su política: un
User-Agent propio, una consulta por segundo como mucho y nada de
autocompletar. Por eso solo se busca cuando la persona pulsa Buscar.
https://operations.osmfoundation.org/policies/nominatim/
"""

from __future__ import annotations

import json
import threading
import time
import urllib.parse

from .http import ErrorRed, Http, obtener
from .met import redondear

URL = "https://nominatim.openstreetmap.org"
ATRIBUCION = "© OpenStreetMap"
_INTERVALO = 1.0
_candado = threading.Lock()
_ultima = 0.0


class ErrorBusqueda(Exception):
    pass


def _esperar_turno(dormir=time.sleep, reloj=time.monotonic) -> None:
    global _ultima
    with _candado:
        falta = _ultima + _INTERVALO - reloj()
        if falta > 0:
            dormir(falta)
        _ultima = reloj()


def _pedir(ruta: str, parametros: dict, http: Http):
    _esperar_turno()
    consulta = urllib.parse.urlencode(parametros | {"format": "jsonv2", "accept-language": "es"})
    respuesta = http(f"{URL}/{ruta}?{consulta}", {})
    if respuesta.estado != 200:
        raise ErrorBusqueda(f"El buscador de lugares respondió {respuesta.estado}")
    try:
        return json.loads(respuesta.cuerpo)
    except ValueError as error:
        raise ErrorBusqueda("El buscador de lugares no respondió bien") from error


def _lugar(item: dict) -> dict | None:
    try:
        lat, lon = float(item["lat"]), float(item["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    direccion = item.get("address") or {}
    nombre = (item.get("name") or direccion.get("city") or direccion.get("town")
              or direccion.get("village") or direccion.get("municipality") or "").strip()
    if not nombre:
        nombre = str(item.get("display_name") or "").split(",")[0].strip()
    partes = [direccion.get("state") or direccion.get("region") or "", direccion.get("country") or ""]
    detalle = ", ".join(dict.fromkeys(p for p in partes if p and p != nombre))
    return {"nombre": nombre, "detalle": detalle, "lat": redondear(lat), "lon": redondear(lon)} if nombre else None


def buscar(texto: str, *, http: Http = obtener) -> list[dict]:
    texto = " ".join((texto or "").split())[:120]
    if len(texto) < 2:
        return []
    datos = _pedir("search", {"q": texto, "addressdetails": 1, "limit": 6, "featureType": "settlement"}, http)
    lugares = [_lugar(item) for item in datos if isinstance(item, dict)] if isinstance(datos, list) else []
    vistos, unicos = set(), []
    for lugar in lugares:
        if lugar and (clave := (lugar["nombre"], lugar["detalle"])) not in vistos:
            vistos.add(clave)
            unicos.append(lugar)
    return unicos


def nombre_de(lat: float, lon: float, *, http: Http = obtener) -> dict | None:
    """Ciudad de unas coordenadas (las de GeoClue), con 2 decimales."""
    datos = _pedir("reverse", {"lat": f"{redondear(lat):.2f}", "lon": f"{redondear(lon):.2f}", "zoom": 10,
                               "addressdetails": 1}, http)
    return _lugar(datos) if isinstance(datos, dict) else None


__all__ = ["ATRIBUCION", "ErrorBusqueda", "ErrorRed", "buscar", "nombre_de"]
