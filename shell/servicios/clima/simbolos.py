"""Símbolos de MET Norway (``partlycloudy_day``…) → icono del tema y texto.

Los iconos son los ``weather-*-symbolic`` de freedesktop, que trae Adwaita.
"""

from __future__ import annotations

ICONO_DESCONOCIDO = "weather-few-clouds-symbolic"


def _partes(simbolo: str) -> tuple[str, bool]:
    base, _, variante = (simbolo or "").partition("_")
    return base, variante == "night"


def _intensidad(base: str) -> str:
    plural = "showers" in base
    if base.startswith("light"):
        return "s débiles" if plural else " débil"
    if base.startswith("heavy"):
        return "s fuertes" if plural else " fuerte"
    return "s" if plural else ""


def icono(simbolo: str) -> str:
    base, noche = _partes(simbolo)
    if not base:
        return ICONO_DESCONOCIDO
    if "thunder" in base:
        return "weather-storm-symbolic"
    if "snow" in base or "sleet" in base:
        return "weather-snow-symbolic"
    if "rainshowers" in base:
        return "weather-showers-scattered-symbolic"
    if "rain" in base:
        return "weather-showers-symbolic"
    if base == "fog":
        return "weather-fog-symbolic"
    if base == "cloudy":
        return "weather-overcast-symbolic"
    if base in {"fair", "partlycloudy"}:
        return "weather-few-clouds-night-symbolic" if noche else "weather-few-clouds-symbolic"
    if base == "clearsky":
        return "weather-clear-night-symbolic" if noche else "weather-clear-symbolic"
    return ICONO_DESCONOCIDO


def texto(simbolo: str) -> str:
    base, _ = _partes(simbolo)
    if not base:
        return ""
    fijos = {"clearsky": "Despejado", "fair": "Mayormente despejado",
             "partlycloudy": "Parcialmente nublado", "cloudy": "Nublado", "fog": "Niebla"}
    if base in fijos:
        return fijos[base]
    if "thunder" in base:
        return "Tormenta eléctrica"
    intensidad = _intensidad(base)
    if "sleet" in base:
        return ("Chubasco" + intensidad + " de aguanieve") if "showers" in base else "Aguanieve" + intensidad
    if "snow" in base:
        return ("Chubasco" + intensidad + " de nieve") if "showers" in base else "Nieve" + intensidad
    if "rain" in base:
        return ("Chubasco" + intensidad) if "showers" in base else "Lluvia" + intensidad
    return ""
