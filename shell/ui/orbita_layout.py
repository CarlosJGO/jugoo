"""Reparto de la pantalla entre los soles de la vista de órbitas (sin interfaz).

Cada espacio de trabajo es un sol y sus ventanas, planetas. Un sistema mide lo
que piden sus planetas, así que el que tiene más se lleva más sitio; a partir de
unos cuantos, sus planetas encogen para que no se quede con toda la pantalla.
Los sistemas van en filas y en orden, a la mayor escala con la que caben todos.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import asin, ceil, pi, sin
from typing import Sequence

SOL = 30.0  # radio, a escala 1
PLANETA = 42.0  # diámetro, a escala 1
PLANETA_MINIMO = 28.0  # menos ya cuesta agarrarlo
CON_NOMBRE = 8  # hasta estos planetas, cada uno lleva su nombre debajo
_ESCALA_COMODA = 0.35  # por debajo, los planetas bajan del mínimo
HOLGURA = 14.0  # entre un sistema y otro
_ESCALAS = tuple(round(1.35 - 0.05 * paso, 2) for paso in range(26))  # 1.35 … 0.10


@dataclass(frozen=True, slots=True)
class Sistema:
    x: float
    y: float
    radio: float  # todo lo que ocupa
    sol: float  # radio del sol
    planeta: float  # diámetro de cada planeta
    anillos: tuple[tuple[float, int], ...]  # (radio, planetas), del interior al exterior
    nombres: bool

    def lugar(self, indice: int) -> tuple[int, int, int]:
        """Anillo, puesto en él y cuántos lo comparten, del planeta ``indice``."""
        for anillo, (_radio, cuantos) in enumerate(self.anillos):
            if indice < cuantos:
                return anillo, indice, cuantos
            indice -= cuantos
        raise IndexError("no hay tantos planetas")


def _orbitas(planetas: int, primera: float, paso: float, vecino: float) -> tuple[tuple[float, int], ...]:
    """Automático: en cada órbita, los que caben en ella."""
    radios: list[float] = []
    caben: list[int] = []
    while sum(caben) < planetas:
        radios.append(primera + paso * len(radios))
        caben.append(max(1, int(pi / asin(min(1.0, vecino / 2 / radios[-1])))))
    # Repartidos según lo que cabe en cada una: ninguna queda con uno solo de más.
    total = sum(caben)
    cuantos = [planetas * caben_aqui // total for caben_aqui in caben]
    for anillo in reversed(range(len(caben))):
        cuantos[anillo] += min(planetas - sum(cuantos), caben[anillo] - cuantos[anillo])
    return tuple((r, n) for r, n in zip(radios, cuantos) if n)


def _orbitas_de(tope: int, planetas: int, primera: float, paso: float, vecino: float) -> tuple[tuple[float, int], ...]:
    """Hasta ``tope`` por órbita: son ellas las que se ensanchan para que quepan."""
    cuantas = ceil(planetas / tope)
    base, sobran = divmod(planetas, cuantas)
    anillos: list[tuple[float, int]] = []
    for anillo in range(cuantas):
        n = base + (anillo >= cuantas - sobran)  # los que sobran, fuera, que hay más sitio
        radio = anillos[-1][0] + paso if anillos else primera
        anillos.append((max(radio, vecino / 2 / sin(pi / n)) if n > 1 else radio, n))
    return tuple(anillos)


def _medir(planetas: int, escala: float, tope: int = 0) -> Sistema:
    compacto = min(1.0, max(0.6, (5 / planetas) ** 0.3)) if planetas else 1.0
    minimo = PLANETA_MINIMO * min(1.0, escala / _ESCALA_COMODA)  # solo cede si no hay otra forma
    planeta = max(minimo, PLANETA * escala * compacto)
    sol = max(16.0 * min(1.0, escala / _ESCALA_COMODA), SOL * escala)
    nombres = planetas <= CON_NOMBRE
    if not planetas:
        return Sistema(0, 0, sol * 1.35, sol, planeta, (), nombres)

    radio = sol + planeta / 2 + max(18.0 if nombres else 9.0, 20 * escala * compacto)
    paso = planeta + (20.0 if nombres else 7.0)
    aire = 1.65 if nombres else 1.25  # entre vecinos de una misma órbita
    medidas = (planetas, radio, paso, planeta * aire)
    anillos = _orbitas_de(tope, *medidas) if tope else _orbitas(*medidas)
    ocupa = anillos[-1][0] + planeta / 2 + (16.0 if nombres else 4.0)
    return Sistema(0, 0, ocupa, sol, planeta, anillos, nombres)


def _filas(sistemas: Sequence[Sistema], limite: float) -> list[list[Sistema]]:
    filas: list[list[Sistema]] = [[]]
    ancho = 0.0
    for sistema in sistemas:
        pide = 2 * sistema.radio + HOLGURA
        if filas[-1] and ancho + pide > limite:
            filas.append([])
            ancho = 0.0
        filas[-1].append(sistema)
        ancho += pide
    return filas


def _aire(filas: list[list[Sistema]], ancho: float, alto: float) -> tuple[float, float]:
    """Lo que sobra entre sistemas, a lo ancho (en la fila más llena) y a lo alto."""
    a_lo_ancho = min((ancho - sum(2 * s.radio for s in fila)) / (len(fila) + 1) for fila in filas)
    a_lo_alto = (alto - sum(2 * max(s.radio for s in fila) for fila in filas)) / (len(filas) + 1)
    return a_lo_ancho, a_lo_alto


def repartir(planetas: Sequence[int], ancho: float, alto: float, por_orbita: int = 0) -> tuple[Sistema, ...]:
    """Un sistema por número de ``planetas``, en su orden y sin pisarse.

    ``por_orbita``: cuántos comparten órbita como mucho; 0, los que quepan bien.
    Si con ese tope los planetas quedaran demasiado pequeños, manda lo automático.
    """
    if not planetas:
        return ()
    minima = HOLGURA / 2
    filas: list[list[Sistema]] = []
    for escala in _ESCALAS:
        if por_orbita and escala < _ESCALA_COMODA:
            return repartir(planetas, ancho, alto)
        sistemas = [_medir(cuantos, escala, por_orbita) for cuantos in planetas]
        opciones = [_filas(sistemas, ancho * parte / 20) for parte in range(20, 2, -1)]
        filas = max(opciones, key=lambda opcion: min(_aire(opcion, ancho, alto)))
        if min(_aire(filas, ancho, alto)) >= minima:
            break

    _ancho, entre_filas = _aire(filas, ancho, alto)
    colocados: list[Sistema] = []
    arriba = entre_filas
    for fila in filas:
        alto_fila = 2 * max(s.radio for s in fila)
        hueco = (ancho - sum(2 * s.radio for s in fila)) / (len(fila) + 1)
        izquierda = hueco
        for indice, s in enumerate(fila):
            # Los pequeños suben y bajan un poco dentro de su fila: un cielo, no una tabla.
            baile = (alto_fila / 2 - s.radio) * 0.5 + max(0.0, min(16.0, entre_filas / 2 - minima))
            colocados.append(Sistema(
                izquierda + s.radio, arriba + alto_fila / 2 + (baile if indice % 2 else -baile),
                s.radio, s.sol, s.planeta, s.anillos, s.nombres))
            izquierda += 2 * s.radio + hueco
        arriba += alto_fila + entre_filas
    return tuple(colocados)
