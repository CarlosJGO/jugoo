"""Arma frases con trozos. Cada grupo es una lista de opciones, y en una opción:

- ``[grupo]`` se cambia por una opción de ese grupo; ``[grupo?]``, solo a veces.
- ``{campo}`` se rellena con lo que se sabe. Si no se sabe, la opción no sale.
- ``<noche,!finde>`` al principio: solo si se cumple.
"""
from __future__ import annotations

import random
import re
from typing import Any, Mapping, Sequence

_CAMPO = re.compile(r"\{(\w+)\}")
_GRUPO = re.compile(r"\[(\w+)(\??)\]")
_SI = re.compile(r"<([\w,!]+)>\s*")
# Un nombre (app, archivo, canción) se deja como es, aunque abra la frase; estos no son nombres.
_NORMALES = {"dia", "cuando", "tiempo", "ayer", "eso", "mio"}
_NOMBRE = "\0"
_INICIO = re.compile(r"((?:^|[.!?]\s+|\n)[¡¿«]*)([a-záéíóúñ])")


def lineas(texto: str) -> tuple[str, ...]:
    """Una opción por línea. «\\n» es un salto dentro de la frase."""
    return tuple(linea.strip().replace("\\n", "\n") for linea in texto.strip().splitlines() if linea.strip())


def elegir(opciones: Sequence[str], usadas: list[str]) -> str:
    """Una que no haya salido, al azar; si ya salieron todas, la de hace más tiempo. La apunta."""
    cual = min(random.sample(opciones, len(opciones)), key=lambda o: usadas.index(o) if o in usadas else -1)
    if cual in usadas:
        usadas.remove(cual)
    usadas.append(cual)
    return cual


class Gramatica:
    def __init__(self, grupos: Mapping[str, Sequence[str]]) -> None:
        self.grupos = grupos

    def armar(self, clave: str, datos: Mapping[str, Any], usadas: list[str]) -> str:
        # Un [grupo?] que no salió deja dos espacios.
        texto = re.sub(r" {2,}", " ", self._armar(clave, datos, usadas)).strip()
        return _INICIO.sub(lambda m: m[1] + m[2].upper(), texto).replace(_NOMBRE, "")

    def sirve(self, opcion: str, datos: Mapping[str, Any]) -> bool:
        if si := _SI.match(opcion):
            if not all(bool(datos.get(c.lstrip("!"))) != c.startswith("!") for c in si[1].split(",")):
                return False
        return (all(datos.get(campo) not in (None, "") for campo in _CAMPO.findall(opcion))
                and all(quiza or any(self.sirve(o, datos) for o in self.grupos[grupo]) for grupo, quiza in _GRUPO.findall(opcion)))

    def _armar(self, clave: str, datos: Mapping[str, Any], usadas: list[str]) -> str:
        opciones = [o for o in self.grupos[clave] if self.sirve(o, datos)]
        if not opciones:
            return ""  # un [grupo?] sin nada que decir ahora
        # Las que piden algo del momento son las que muestran que sabe: la mitad de las veces, una de esas.
        propias = [o for o in opciones if _SI.match(o) and o not in usadas]
        opcion = elegir(propias if propias and random.random() < 0.5 else opciones, usadas)
        # Primero los trozos y al final los datos: el título de una canción puede traer corchetes o llaves.
        partes, hasta = [], 0
        opcion = _SI.sub("", opcion, count=1)
        for hueco in re.finditer(r"\[(\w+)(\??)\]|\{(\w+)\}", opcion):
            partes.append(opcion[hasta:hueco.start()])
            if hueco[3]:
                partes.append(("" if hueco[3] in _NORMALES else _NOMBRE) + str(datos[hueco[3]]))
            elif not hueco[2] or random.random() < 0.5:
                partes.append(self._armar(hueco[1], datos, usadas))
            hasta = hueco.end()
        return "".join([*partes, opcion[hasta:]])

    def cuantas(self, clave: str) -> int:
        """Cuántas frases distintas salen de un grupo, sin contar los datos."""
        total = 0
        for opcion in self.grupos[clave]:
            formas = 1
            for grupo, quiza in _GRUPO.findall(opcion):
                formas *= self.cuantas(grupo) + bool(quiza)
            total += formas
        return total
