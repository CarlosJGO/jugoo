"""GET pequeño con urllib. Las pruebas lo cambian por respuestas simuladas."""

from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Mapping

# MET Norway y Nominatim exigen un User-Agent que identifique la app y un
# contacto. El repositorio público sirve de contacto.
USER_AGENT = "Jugoo/1.0 (+https://github.com/CarlosJGO/jugoo)"
TIEMPO_LIMITE = 10.0
TAMANO_MAXIMO = 2 * 1024 * 1024


@dataclass(frozen=True)
class Respuesta:
    estado: int
    cuerpo: bytes = b""
    cabeceras: Mapping[str, str] = field(default_factory=dict)

    def cabecera(self, nombre: str) -> str:
        nombre = nombre.lower()
        return next((v for k, v in self.cabeceras.items() if k.lower() == nombre), "")


class ErrorRed(Exception):
    """Sin red, DNS, tiempo agotado o respuesta ilegible."""


Http = Callable[[str, Mapping[str, str]], Respuesta]


def obtener(url: str, cabeceras: Mapping[str, str] | None = None) -> Respuesta:
    todas = {"User-Agent": USER_AGENT, "Accept": "application/json"} | dict(cabeceras or {})
    peticion = urllib.request.Request(url, headers=todas)
    try:
        with urllib.request.urlopen(peticion, timeout=TIEMPO_LIMITE) as respuesta:
            return Respuesta(respuesta.status, respuesta.read(TAMANO_MAXIMO), dict(respuesta.headers.items()))
    except urllib.error.HTTPError as error:
        # 304, 429, 5xx…: quien llama decide qué hacer con cada estado.
        return Respuesta(error.code, b"", dict(error.headers.items()) if error.headers else {})
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise ErrorRed(str(getattr(error, "reason", error))) from error
