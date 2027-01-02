"""Qué botón del globo quiso decir quien contesta escribiendo: «hecho», «luego», «el segundo», «la de jugoo»."""
from __future__ import annotations

import re
from typing import Any, Iterable

from ..recordatorios.entender import llano

_SI = {"si", "listo", "lista", "ya", "hecho", "hecha", "ya esta", "ya lo hice", "ya la hice", "ya quedo", "ok", "dale", "vale",
       "claro", "de una", "abrelo", "abrela", "abre"}
_LUEGO = {"no", "luego", "despues", "mas tarde", "ahorita", "ahora no", "todavia no", "aun no", "ya voy", "en un rato"}
_APLAZAN = {"mas-tarde", "luego"}
_CUAL = (("1", "uno", "una", "primero", "primera", "primer"), ("2", "dos", "segundo", "segunda"),
         ("3", "tres", "tercero", "tercera", "tercer"), ("4", "cuatro", "cuarto", "cuarta"), ("5", "cinco", "quinto", "quinta"))
_SOBRAN = {"el", "la", "los", "las", "lo", "de", "del", "en", "que", "numero", "opcion", "esta", "y", "a", "su"}


def elegir(texto: str, acciones: Iterable[Any]) -> str:
    """La clave del botón, o "" si no es una respuesta clara: que se entienda como cualquier otra frase."""
    plano = " ".join(re.findall(r"[^\W_]+", llano(texto)))
    etiquetas = [(accion.key, " ".join(re.findall(r"[^\W_]+", llano(accion.label)))) for accion in acciones]
    if not plano or not etiquetas:
        return ""
    for clave, etiqueta in etiquetas:
        if etiqueta == plano:
            return clave
    palabras = set(plano.split()) - _SOBRAN
    caben = [clave for clave, etiqueta in etiquetas if palabras and palabras <= set(etiqueta.split())
             or len(plano) >= 3 and etiqueta.startswith(plano)]
    if len(caben) == 1:
        return caben[0]
    if len(etiquetas) == 2 or any(clave in _APLAZAN for clave, _e in etiquetas):
        if plano in _LUEGO:
            return next((clave for clave, _e in etiquetas if clave in _APLAZAN), "")
        if plano in _SI:
            return etiquetas[0][0]
    if len(palabras) == 1:
        dicho, = palabras
        if dicho in {"ultimo", "ultima"}:
            return etiquetas[-1][0]
        return next((clave for (clave, _e), nombres in zip(etiquetas, _CUAL) if dicho in nombres), "")
    return ""
